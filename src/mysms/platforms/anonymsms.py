from __future__ import annotations

import html
import re
import time
from datetime import datetime, timezone

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_BASE = "https://asms.ai"
_RATE_LIMIT = 0.3

_CALLING_CODES = (
    ("358", "FI"),
    ("386", "SI"),
    ("44", "GB"),
    ("31", "NL"),
    ("33", "FR"),
    ("32", "BE"),
)

_SITEMAP_ENTRY = re.compile(
    r"<loc>https://asms\.ai/number/(\d+)</loc>\s*<lastmod>([^<]+)</lastmod>"
)
_CARD = re.compile(
    r'<div class="ring-gradient rounded-2xl bg-white/\[0\.03\] p-5">'
    r'<div class="flex items-center justify-between text-xs text-zinc-500">(.*?)</div>'
    r'<p class="[^"]*">(.*?)</p>',
    re.S,
)
_TIME_ATTR = re.compile(r'<time\b[^>]*\bdateTime="([^"]+)"')
_SENDER_LINK = re.compile(r"<a\b[^>]*>(.*?)</a>", re.S)
_SENDER_SPAN = re.compile(r"<span\b[^>]*>(.*?)</span>", re.S)
_TAG = re.compile(r"<[^>]+>")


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


def _country(digits: str) -> str:
    for prefix, code in _CALLING_CODES:
        if digits.startswith(prefix):
            return code
    return ""


def _clean(fragment: str) -> str:
    return html.unescape(_TAG.sub("", fragment)).strip()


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
                platform="anonymsms",
                number=f"+{digits}",
                country=_country(digits),
                updated_at=_timestamp(lastmod),
            )
        )
    return numbers


def parse_messages(page: str, number: str) -> list[Message]:
    target = normalize_number(number)
    messages: list[Message] = []
    for match in _CARD.finditer(page):
        header, body = match.groups()
        time_match = _TIME_ATTR.search(header)
        received = _timestamp(time_match.group(1)) if time_match else None
        sender_match = _SENDER_LINK.search(header) or _SENDER_SPAN.search(header)
        sender = _clean(sender_match.group(1)) if sender_match else ""
        text = _clean(body)
        if not text:
            continue
        messages.append(
            Message(
                platform="anonymsms",
                number=target,
                sender=sender,
                text=text,
                received_at=received,
            )
        )
    messages.sort(key=lambda item: item.received_at or 0.0, reverse=True)
    return messages


class AnonymSMS(Platform):
    id = "anonymsms"
    name = "AnonymSMS"
    url = "https://anonymsms.com"
    countries = ("BE", "FI", "FR", "GB", "NL", "SI")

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
            xml = self._get(f"{_BASE}/sitemaps/numbers.xml")
        except HttpError as exc:
            raise PlatformError(f"anonymsms 号码列表请求失败: {exc}") from exc
        return parse_numbers(xml)

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        digits = target.lstrip("+")
        if not digits:
            return []
        try:
            page = self._get(f"{_BASE}/number/{digits}")
        except HttpError as exc:
            if exc.status == 404:
                return []
            raise PlatformError(f"anonymsms 短信请求失败: {exc}") from exc
        return parse_messages(page, target)
