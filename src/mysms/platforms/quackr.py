from __future__ import annotations

import json
import re
import time
from urllib.parse import quote

from ..http import Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError


_NUMBER_URL = "https://quackr.io/numbers.json?v=e2dbf243af4f"
_MESSAGE_URL = "https://quackr.io/api/messages/{number}?limit=20&timeFilter=86400000"
_COUNTRIES = {
    "am": "AM", "at": "AT", "au": "AU", "be": "BE", "br": "BR",
    "cn": "CN", "de": "DE", "dk": "DK", "es": "ES", "fi": "FI",
    "fr": "FR", "hu": "HU", "id": "ID", "il": "IL", "in": "IN",
    "it": "IT", "kr": "KR", "lt": "LT", "lv": "LV", "ma": "MA",
    "mx": "MX", "nl": "NL", "no": "NO", "pk": "PK", "pl": "PL",
    "pt": "PT", "ru": "RU", "rs": "RS", "se": "SE", "si": "SI",
    "sw": "CH", "th": "TH", "ua": "UA", "uk": "GB", "us": "US",
    "za": "ZA",
}


def _timestamp(value: object) -> float | None:
    try:
        timestamp = float(value)
    except (TypeError, ValueError):
        return None
    if timestamp > 10_000_000_000:
        timestamp /= 1000
    return timestamp if timestamp > 0 else None


def _parse_numbers(payload: object, updated_at: float) -> list[Number]:
    if not isinstance(payload, list):
        raise PlatformError("Quackr number list has an unexpected shape")
    numbers: dict[str, Number] = {}
    for item in payload:
        if not isinstance(item, dict) or item.get("status") != "Online":
            continue
        number = normalize_number(str(item.get("number", "")))
        if not number:
            continue
        locale = str(item.get("locale", "")).lower()
        added = _timestamp(item.get("added"))
        numbers.setdefault(number, Number("quackr", number, _COUNTRIES.get(locale, ""), added or updated_at))
    return sorted(numbers.values(), key=lambda item: (item.country, item.number))


def _parse_messages(payload: object, number: str) -> list[Message]:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        payload = payload["data"].get("messages", [])
    if isinstance(payload, dict) and payload.get("error"):
        raise PlatformError(f"Quackr message request rejected: {payload['error']}")
    if not isinstance(payload, list):
        raise PlatformError("Quackr message list has an unexpected shape")

    messages = []
    normalized = normalize_number(number)
    for item in payload:
        if not isinstance(item, dict):
            continue
        text = item.get("message", item.get("text", ""))
        if not isinstance(text, str) or not text.strip():
            continue
        timestamp = _timestamp(item.get("timestamp", item.get("received")))
        messages.append(Message(
            "quackr",
            normalized,
            str(item.get("sender", "")),
            text,
            timestamp,
            str(item.get("id", "")),
        ))
    messages.sort(key=lambda item: item.received_at or 0, reverse=True)
    return messages


class Quackr(Platform):
    id = "quackr"
    name = "Quackr"
    url = "https://quackr.io"
    countries = tuple(sorted(set(_COUNTRIES.values())))
    messages_available = False

    def __init__(self, session: Session | None = None):
        self.session = session or Session()
        self._last_request = 0.0

    def _get_json(self, url: str) -> object:
        delay = 0.3 - (time.monotonic() - self._last_request)
        if delay > 0:
            time.sleep(delay)
        self._last_request = time.monotonic()
        body = self.session.request(url, headers={"Referer": self.url + "/"})
        try:
            return json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise PlatformError(f"Quackr returned invalid JSON from {url}") from None

    def numbers(self) -> list[Number]:
        return _parse_numbers(self._get_json(_NUMBER_URL), time.time())

    def messages(self, number: str) -> list[Message]:
        normalized = normalize_number(number)
        digits = re.sub(r"\D", "", normalized)
        if not 6 <= len(digits) <= 15:
            return []
        payload = self._get_json(_MESSAGE_URL.format(number=quote(digits)))
        return _parse_messages(payload, normalized)
