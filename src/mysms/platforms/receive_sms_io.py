from __future__ import annotations

import re
import time
from html import unescape

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_COUNTRIES = {"australia": "AU", "canada": "CA", "china": "CN", "finland": "FI", "france": "FR", "germany": "DE",
              "hong-kong": "HK", "india": "IN", "indonesia": "ID", "philippines": "PH",
              "singapore": "SG", "south-korea": "KR", "uk": "GB", "usa": "US"}
_COUNTRY = re.compile(r'href="(?:https://receive-sms\.io)?/temporary-numbers/([a-z-]+)/"')
_NUMBER = re.compile(r'href="(?:https://receive-sms\.io)?(/temporary-numbers/([a-z-]+)/([1-9][0-9]{1,14})/)"')
_ITEM = re.compile(r'<div class="sms-item"[^>]*data-time="([0-9]+)"[^>]*>(.*?)(?=<div class="sms-item"|</section>)', re.S)


def _field(html: str, name: str) -> str:
    match = re.search(rf'<div[^>]*data-title="{name}"[^>]*>(.*?)</div>', html, re.S)
    if not match:
        return ""
    body = re.sub(r'<br\s*/?>', '\n', match[1], flags=re.I)
    return unescape(re.sub(r'<[^>]*>', '', body)).strip()


class ReceiveSmsIo(Platform):
    id = "receive_sms_io"
    name = "Receive SMS IO"
    url = "https://receive-sms.io"
    countries = tuple(sorted(_COUNTRIES.values()))

    def __init__(self, session: Session | None = None):
        self.session = session or Session()
        self._last_request = -float("inf")
        self._paths: dict[str, str] = {}

    def _get(self, path: str) -> str:
        time.sleep(max(0, 0.3 - (time.monotonic() - self._last_request)))
        try:
            return self.session.text(self.url + path)
        finally:
            self._last_request = time.monotonic()

    def numbers(self) -> list[Number]:
        home = self._get("/")
        countries = dict.fromkeys(_COUNTRY.findall(home))
        if not countries:
            raise PlatformError("Receive SMS IO: 未找到公开国家目录")
        paths: dict[str, str] = {}
        results: list[Number] = []
        for slug in countries:
            path = f"/temporary-numbers/{slug}/"
            html = self._get(path)
            for inbox, country, digits in _NUMBER.findall(html):
                if country == slug and (number := "+" + digits) not in paths:
                    paths[number] = inbox
                    results.append(Number(self.id, number, _COUNTRIES.get(country, "")))
        self._paths = paths
        return results

    def messages(self, number: str) -> list[Message]:
        number = normalize_number(number)
        if not re.fullmatch(r"\+[1-9][0-9]{1,14}", number):
            return []
        if number not in self._paths:
            self.numbers()
        path = self._paths.get(number)
        if not path:
            return []
        try:
            html = self._get(path)
        except HttpError as exc:
            if exc.status == 404:
                return []
            raise
        if '<section class="sms"' not in html and 'class="sms-item"' not in html:
            raise PlatformError("Receive SMS IO: 未找到短信收件箱")
        results = [
            Message(self.id, number, _field(item, "From"), body, float(stamp))
            for stamp, item in _ITEM.findall(html)
            if (body := _field(item, "Message"))
        ]
        return sorted(results, key=lambda item: item.received_at or 0, reverse=True)
