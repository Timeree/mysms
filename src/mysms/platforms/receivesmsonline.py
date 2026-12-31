from __future__ import annotations

import html
import re
import time

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

BASE = "https://www.receivesmsonline.net"
PLATFORM_ID = "receivesmsonline"

_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
_NUMBER_LINK = re.compile(r'receive-sms-online-(\d+)\.html"[^>]*>\s*(\+?\d+)', re.I)
_IMG = re.compile(r'<img[^>]*src="[^"]*/images/([a-z0-9]+)\.png"[^>]*>', re.I)
_TITLE = re.compile(r'title="([^"]+)"', re.I)
_PAGE_NUMBER = re.compile(r"Number\s*\+(\d+)", re.I)
_MESSAGE_ROW = re.compile(
    r'<tr[^>]*>\s*<td[^>]*data-title="From Number"[^>]*>(.*?)</td>\s*'
    r'<td[^>]*data-title="Time"[^>]*>(.*?)</td>\s*'
    r'<td[^>]*data-title="Message"[^>]*>(.*?)</td>\s*</tr>',
    re.S | re.I,
)
_RELATIVE_TIME = re.compile(
    r"(\d+|an?)\s*(second|minute|hour|day|week|month|year)s?\s+ago",
    re.I,
)
_UNITS = {
    "second": 1,
    "minute": 60,
    "hour": 3600,
    "day": 86400,
    "week": 604800,
    "month": 2592000,
    "year": 31536000,
}
_COUNTRIES = {
    "usa": "US",
    "us": "US",
    "united states": "US",
    "uk": "GB",
    "gb": "GB",
    "united kingdom": "GB",
    "ca": "CA",
    "canada": "CA",
}


def _unescape(value: str) -> str:
    for _ in range(3):
        decoded = html.unescape(value)
        if decoded == value:
            break
        value = decoded
    return value


def _clean(value: str) -> str:
    value = re.sub(r"<br\s*/?>\s*", "\n", value, flags=re.I)
    value = re.sub(r"<[^>]+>", "", value)
    value = _unescape(value).replace("\r\n", "\n").replace("\r", "\n")
    return value.strip()


def _country(flag: str, title: str = "") -> str:
    code = flag.lower()
    if code in _COUNTRIES:
        return _COUNTRIES[code]
    name = title.strip().lower()
    if name in _COUNTRIES:
        return _COUNTRIES[name]
    return code.upper() if len(code) == 2 else ""


def parse_relative_time(raw: str, now: float | None = None) -> float | None:
    text = raw.strip().lower()
    if not text:
        return None
    current = time.time() if now is None else now
    if text in {"just now", "now", "moments ago"}:
        return float(current)
    match = _RELATIVE_TIME.search(text)
    if not match:
        return None
    raw_amount, unit = match.groups()
    amount = 1 if raw_amount in {"a", "an"} else int(raw_amount)
    return float(current - amount * _UNITS[unit.lower()])


def parse_numbers(page: str) -> list[Number]:
    result: list[Number] = []
    seen: set[str] = set()
    for row in _ROW.findall(page):
        match = _NUMBER_LINK.search(row)
        if not match:
            continue
        number = normalize_number(match.group(2) or match.group(1))
        if not number or number in seen:
            continue
        image = _IMG.search(row)
        flag = image.group(1) if image else ""
        title_match = _TITLE.search(image.group(0)) if image else None
        title = title_match.group(1) if title_match else ""
        seen.add(number)
        result.append(Number(PLATFORM_ID, number, _country(flag, title)))
    return result


def parse_messages(page: str, number: str, now: float | None = None) -> list[Message]:
    target = normalize_number(number)
    if not target:
        return []
    page_match = _PAGE_NUMBER.search(page)
    if page_match and page_match.group(1) != target.lstrip("+"):
        return []
    messages: list[Message] = []
    for sender_raw, time_raw, text_raw in _MESSAGE_ROW.findall(page):
        text = _clean(text_raw)
        sender = _clean(sender_raw)
        if not text and not sender:
            continue
        messages.append(
            Message(
                platform=PLATFORM_ID,
                number=target,
                sender=sender,
                text=text,
                received_at=parse_relative_time(_clean(time_raw), now),
            )
        )
    messages.sort(
        key=lambda item: (item.received_at is not None, item.received_at or 0.0),
        reverse=True,
    )
    return messages


class Receivesmsonline(Platform):
    id = PLATFORM_ID
    name = "Receive SMS Online"
    url = BASE
    countries = ("CA", "GB", "US")

    def __init__(self, session: Session | None = None):
        self._session = session or Session()
        self._last_request = 0.0

    def _get(self, url: str) -> str:
        elapsed = time.monotonic() - self._last_request
        if self._last_request and elapsed < 0.3:
            time.sleep(0.3 - elapsed)
        self._last_request = time.monotonic()
        return self._session.text(url)

    def numbers(self) -> list[Number]:
        page = self._get(f"{BASE}/")
        result = parse_numbers(page)
        if not result and "receive-sms-online-" not in page:
            raise PlatformError("receivesmsonline: 未解析到号码列表")
        return result

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        if not target:
            return []
        url = f"{BASE}/receive-sms-online-{target.lstrip('+')}.html"
        try:
            page = self._get(url)
        except HttpError as exc:
            if exc.status == 404:
                return []
            raise
        if not _PAGE_NUMBER.search(page):
            return []
        return parse_messages(page, target, now=time.time())
