from __future__ import annotations

import re
import time

from ..http import Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

BASE = "https://receivesms24.com"
PLATFORM_ID = "receivesms24"

_CARD = re.compile(
    r'<span class="flag-icon flag-icon-([a-z]{2})[^"]*"></span>.*?'
    r'<span class="font-bold text-2xl">\s*(\+\d+)\s*</span>.*?'
    r'href="(?:https?://[^"/]+)?/number/(\d+)"',
    re.S,
)


def parse_cards(page: str) -> list[tuple[Number, str]]:
    result: list[tuple[Number, str]] = []
    seen: set[str] = set()
    for match in _CARD.finditer(page):
        if "Expired" in match.group(0):
            continue
        flag, raw_number, number_id = match.groups()
        number = normalize_number(raw_number)
        if not number or number in seen:
            continue
        seen.add(number)
        result.append((Number(PLATFORM_ID, number, flag.upper()), number_id))
    return result


def parse_numbers(page: str) -> list[Number]:
    return [item for item, _ in parse_cards(page)]


class Receivesms24(Platform):
    id = PLATFORM_ID
    name = "Receive SMS 24"
    url = BASE
    countries = ("US",)
    messages_available = False

    def __init__(self, session: Session | None = None):
        self._session = session or Session()
        self._last_request = 0.0
        self._cards: list[tuple[Number, str]] = []
        self._cards_at = 0.0

    def _get(self, url: str) -> str:
        elapsed = time.monotonic() - self._last_request
        if self._last_request and elapsed < 0.3:
            time.sleep(0.3 - elapsed)
        self._last_request = time.monotonic()
        return self._session.text(url)

    def _load_cards(self, *, force: bool = False) -> list[tuple[Number, str]]:
        if not force and self._cards and time.monotonic() - self._cards_at < 60:
            return self._cards
        page = self._get(f"{BASE}/numbers")
        cards = parse_cards(page)
        if not cards and "Available Phone Numbers" not in page:
            raise PlatformError("receivesms24: 未解析到号码列表")
        self._cards = cards
        self._cards_at = time.monotonic()
        return cards

    def numbers(self) -> list[Number]:
        return [item for item, _ in self._load_cards(force=True)]

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        if not target:
            return []
        cards = self._load_cards()
        number_id = next((item_id for item, item_id in cards if item.number == target), None)
        if number_id is None:
            return []
        page = self._get(f"{BASE}/number/{number_id}")
        if "App Only Phone Number" in page:
            raise PlatformError(f"receivesms24: {target} 为 App Only 号码，短信仅在 Android App 内可见")
        messages_page = self._get(f"{BASE}/number/{number_id}/messages")
        if "Available Phone Numbers" in messages_page or "App Only Phone Number" in messages_page:
            raise PlatformError(
                f"receivesms24: 网页端 /number/{number_id}/messages 重定向到首页，未提供短信列表"
            )
        raise PlatformError(f"receivesms24: 未解析到 {target} 的短信内容")
