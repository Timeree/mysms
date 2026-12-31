from __future__ import annotations

import html
import re
import time
from datetime import datetime, timezone

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_BASE = "https://sms24.me"
_RATE_LIMIT = 0.3

_SITEMAP_ENTRY = re.compile(
    r"<loc>https://sms24\.me/[a-z]{2}/numbers/(\d+)</loc>\s*<lastmod>([^<]+)</lastmod>"
)
_MESSAGE = re.compile(
    r"(?:<dt\b[^>]*>(.*?)</dt>\s*)?<dd\b([^>]*)>(.*?)</dd>",
    re.S | re.I,
)
_SENDER_LINK = re.compile(r"<a\b[^>]*>(.*?)</a>", re.S | re.I)
_MESSAGE_SPAN = re.compile(r"<span\b[^>]*>(.*?)</span>", re.S | re.I)
_MESSAGE_ID = re.compile(r'data-message-id=["\']([^"\']+)["\']', re.I)
_FROM_PREFIX = re.compile(r"^\s*(?:From|Von|De|Da|От)\s*:\s*", re.I)
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")
_RELATIVE = re.compile(
    r"(?:(\d+)|a|an)\s*(second|minute|hour|day|week|month|year)s?\s+ago",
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


def _timestamp(raw: str) -> float | None:
    value = raw.strip()
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def _clean(fragment: str) -> str:
    return _SPACE.sub(" ", html.unescape(_TAG.sub("", fragment))).strip()


def _relative_time(raw: str, now: float) -> float | None:
    text = _clean(raw).lower()
    if not text:
        return None
    if text in ("just now", "now", "a moment ago", "moments ago"):
        return now
    match = _RELATIVE.search(text)
    if match:
        amount = int(match.group(1) or 1)
        return now - amount * _UNITS[match.group(2).lower()]
    return _timestamp(text)


def parse_numbers(xml: str) -> list[Number]:
    numbers: list[Number] = []
    seen: set[str] = set()
    for match in _SITEMAP_ENTRY.finditer(xml):
        digits, lastmod = match.groups()
        if digits in seen:
            continue
        seen.add(digits)
        numbers.append(
            Number(
                platform="sms24",
                number=f"+{digits}",
                updated_at=_timestamp(lastmod),
            )
        )
    return numbers


def parse_messages(page: str, number: str, now: float | None = None) -> list[Message]:
    target = normalize_number(number)
    current = time.time() if now is None else now
    messages: list[Message] = []
    for match in _MESSAGE.finditer(page):
        time_raw, attrs, body = match.groups()
        sender_match = _SENDER_LINK.search(body)
        sender = _clean(sender_match.group(1)) if sender_match else ""
        sender = _FROM_PREFIX.sub("", sender)
        span_match = _MESSAGE_SPAN.search(body)
        raw_text = span_match.group(1) if span_match else _SENDER_LINK.sub("", body)
        text = _clean(raw_text)
        if not text:
            continue
        id_match = _MESSAGE_ID.search(attrs or "")
        messages.append(
            Message(
                platform="sms24",
                number=target,
                sender=sender,
                text=text,
                received_at=_relative_time(time_raw or "", current),
                id=id_match.group(1) if id_match else "",
            )
        )
    messages.sort(key=lambda item: item.received_at or 0.0, reverse=True)
    return messages


class SMS24(Platform):
    id = "sms24"
    name = "SMS24.me"
    url = "https://sms24.me"
    messages_available = False
    countries = (
        "AR", "AT", "AU", "BD", "BE", "BG", "BR", "CA", "CH", "CL", "CN",
        "CO", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GB", "GE", "HK",
        "HR", "ID", "IL", "IN", "IT", "JP", "KR", "KZ", "LT", "LV", "MM",
        "MX", "MY", "NG", "NL", "NO", "NZ", "PH", "PL", "PR", "PT", "RO",
        "RS", "RU", "SE", "TH", "UA", "US", "UZ", "VN", "ZA",
    )

    def __init__(self) -> None:
        self._session = Session()
        self._last_request = 0.0

    def _get(self, url: str) -> str:
        delay = _RATE_LIMIT - (time.monotonic() - self._last_request)
        if delay > 0:
            time.sleep(delay)
        try:
            return self._session.text(url)
        finally:
            self._last_request = time.monotonic()

    def numbers(self) -> list[Number]:
        try:
            xml = self._get(f"{_BASE}/sitemap-numbers.xml")
        except HttpError as exc:
            raise PlatformError(f"sms24 号码列表请求失败: {exc}") from exc
        return parse_numbers(xml)

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        digits = target.lstrip("+")
        if not digits:
            return []
        try:
            page = self._get(f"{_BASE}/en/numbers/{digits}")
        except HttpError as exc:
            if exc.status == 404:
                return []
            raise PlatformError(f"sms24 短信请求失败: {exc}") from exc
        return parse_messages(page, target)
