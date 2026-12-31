from __future__ import annotations

import re
import time
from datetime import datetime
from html import unescape

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_ROW = re.compile(r'<div\s+class="fn-row"\s+data-code="([A-Z]{2})"[^>]*>(.*?)(?=<a class="fn-view")', re.S)
_NUMBER = re.compile(r'href="(/free-phone-numbers/[a-z-]+/([1-9][0-9]{1,14}))"')
_ARTICLE = re.compile(r'<article class="fn-message( fn-blocked)?"[^>]*>(.*?)</article>', re.S)
_TIME = re.compile(r'<time\s+datetime="([^"]+)"', re.I)


def _timestamp(html: str) -> float | None:
    match = _TIME.search(html)
    if match:
        try:
            dt = datetime.fromisoformat(match[1].replace("Z", "+00:00"))
            return dt.timestamp() if dt.tzinfo else None
        except ValueError:
            pass
    return None


def _field(html: str, tag: str) -> str:
    match = re.search(rf'<{tag}\b[^>]*>(.*?)</{tag}>', html, re.S)
    if not match:
        return ""
    body = re.sub(r'<br\s*/?>', '\n', match[1], flags=re.I)
    return unescape(re.sub(r'<[^>]*>', '', body)).strip()


class SmsPva(Platform):
    id = "smspva"
    name = "SMSPVA"
    url = "https://smspva.com"
    countries = tuple("AT AU CH DE DK ES FI FR GE HR HU IE IT LT LV NZ PL PT SE SI SK UA".split())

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
        html = self._get("/free-phone-numbers")
        if 'id="fn-list"' not in html:
            raise PlatformError("SMSPVA: 未找到公开号码列表")
        paths: dict[str, str] = {}
        results: list[Number] = []
        for country, row in _ROW.findall(html):
            match = _NUMBER.search(row)
            if match and (number := "+" + match[2]) not in paths:
                paths[number] = match[1]
                results.append(Number(self.id, number, "GB" if country == "UK" else country, _timestamp(row)))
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
        if 'id="fn-messages"' not in html:
            if 'id="fn-list"' in html:
                return []
            raise PlatformError("SMSPVA: 未找到短信收件箱")
        results = [
            Message(self.id, number, _field(article, "strong"), body, _timestamp(article))
            for blocked, article in _ARTICLE.findall(html)
            if not blocked and (body := _field(article, "p"))
        ]
        return sorted(results, key=lambda item: item.received_at or 0, reverse=True)
