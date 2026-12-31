from __future__ import annotations

import time
from datetime import datetime, timezone
from urllib.parse import urlencode

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

BASE = "https://getvirtualphonenumber.com"


def _timestamp(value: object) -> float | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


class GetVirtualPhoneNumber(Platform):
    id = "getvirtualphonenumber"
    name = "Get Virtual Phone Number"
    url = BASE
    countries = ("CA", "GB", "US")

    def __init__(self, session: Session | None = None):
        self._session = session or Session()
        self._last_request = -float("inf")

    def _json(self, path: str, params: dict[str, str] | None = None):
        delay = 0.3 - (time.monotonic() - self._last_request)
        if delay > 0:
            time.sleep(delay)
        url = BASE + path + ("?" + urlencode(params) if params else "")
        try:
            return self._session.json(url)
        finally:
            self._last_request = time.monotonic()

    def numbers(self) -> list[Number]:
        payload = self._json("/api/v1/numbers", {"limit": "500"})
        rows = payload.get("numbers") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            raise PlatformError("Get Virtual Phone Number 响应缺少 numbers 列表")
        result: dict[str, Number] = {}
        for row in rows:
            if not isinstance(row, dict) or row.get("online") is not True:
                continue
            number = normalize_number(str(row.get("number", "")))
            if not number or number in result:
                continue
            country = str(row.get("country_code", "")).upper()
            updated = _timestamp(row.get("last_sms")) or _timestamp(row.get("added"))
            result[number] = Number(self.id, number, country, updated)
        return list(result.values())

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        if not target:
            return []
        try:
            payload = self._json("/api/v1/sms", {"number": target, "limit": "100"})
        except HttpError as exc:
            if exc.status == 404:
                return []
            raise
        rows = payload.get("messages") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            raise PlatformError("Get Virtual Phone Number 响应缺少 messages 列表")
        result: list[Message] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            text = str(row.get("text") or "").strip()
            if not text:
                continue
            sender = row.get("service") or row.get("from") or ""
            result.append(Message(self.id, target, str(sender), text, _timestamp(row.get("received"))))
        result.sort(key=lambda item: item.received_at or 0.0, reverse=True)
        return result
