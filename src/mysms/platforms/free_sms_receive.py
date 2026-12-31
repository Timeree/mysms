from __future__ import annotations

import re
import time
from datetime import datetime
from html import unescape

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_COUNTRIES = {"usa": "US", "united_states": "US", "united_kingdom": "GB", "china": "CN",
              "hong_kong": "HK", "canada": "CA", "australia": "AU", "netherlands": "NL",
              "sweden": "SE", "finland": "FI", "slovenia": "SI", "belgium": "BE"}
_CARD = re.compile(r'<div class="number-boxes-item\s[^>]*>(.*?)(?=<div class="number-boxes-item\s|<ul class="pagination|$)', re.S)
_PAGE = re.compile(r'href="/phone/([1-9][0-9]*)\.html"')
_INBOX = re.compile(r'href="/message/([1-9][0-9]{1,14})\.html"')
_FLAG = re.compile(r'src="/static/img/flags/([a-z_]+)\.png"')
_ROW = re.compile(
    r'<div class="row border-bottom table-hover[^>]*>\s*'
    r'<div class="col-xs-12 col-md-2"[^>]*>\s*<div class="mobile_hide"[^>]*>(.*?)</div>\s*'
    r'<div class="mobile_show message_head"[^>]*>.*?</div>\s*</div>\s*'
    r'<div class="col-xs-0 col-md-2"[^>]*>(.*?)</div>\s*'
    r'<div class="col-xs-12 col-md-8"[^>]*>(.*?)</div>', re.S,
)


def _text(html: str) -> str:
    html = re.sub(r'<br\s*/?>', '\n', html, flags=re.I)
    return unescape(re.sub(r'<[^>]*>', '', html)).strip()


def _wall_time(value: str) -> datetime:
    try:
        return datetime.strptime(value.strip(), "%m/%d/%Y, %I:%M:%S %p")
    except ValueError:
        return datetime.min


class FreeSmsReceive(Platform):
    id = "free_sms_receive"
    name = "Free SMS Receive"
    url = "https://free-sms-receive.com"
    countries = tuple(sorted(set(_COUNTRIES.values())))

    def __init__(self, session: Session | None = None):
        self.session = session or Session()
        self._last_request = -float("inf")

    def _get(self, path: str) -> str:
        time.sleep(max(0, 0.3 - (time.monotonic() - self._last_request)))
        try:
            return self.session.text(self.url + path)
        finally:
            self._last_request = time.monotonic()

    def numbers(self) -> list[Number]:
        seen: set[int] = set()
        pending = {1}
        results: dict[str, Number] = {}
        while pending:
            page = min(pending)
            pending.remove(page)
            seen.add(page)
            html = self._get("/" if page == 1 else f"/phone/{page}.html")
            if 'class="number-boxes"' not in html:
                raise PlatformError(f"Free SMS Receive: 未找到号码列表（第 {page} 页）")
            pending.update({int(value) for value in _PAGE.findall(html)} - seen)
            for card in _CARD.findall(html):
                match, flag = _INBOX.search(card), _FLAG.search(card)
                if match:
                    number = "+" + match[1]
                    country = _COUNTRIES.get(flag[1], "") if flag else ""
                    results.setdefault(number, Number(self.id, number, country))
        return list(results.values())

    def messages(self, number: str) -> list[Message]:
        number = normalize_number(number)
        if not re.fullmatch(r"\+[1-9][0-9]{1,14}", number):
            return []
        try:
            html = self._get(f"/message/{number[1:]}.html")
        except HttpError as exc:
            if exc.status == 404:
                return []
            raise
        if 'class="number-boxes"' in html and "table-primary mobile_hide" not in html:
            return []
        if "table-primary mobile_hide" not in html:
            raise PlatformError("Free SMS Receive: 未找到短信收件箱")
        rows = sorted(_ROW.findall(html), key=lambda row: _wall_time(row[1]), reverse=True)
        return [Message(self.id, number, _text(sender), body) for sender, _, text in rows if (body := _text(text))]
