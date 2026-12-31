from __future__ import annotations

import html
import json
import re
import time
import urllib.parse
from datetime import datetime, timezone

from ..http import Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

BASE = "https://receive-sms-online.info"

_COUNTRY_BY_SLUG = {
    "unitedkingdom": "GB",
    "uk": "GB",
    "netherlands": "NL",
    "finland": "FI",
    "usa": "US",
    "unitedstates": "US",
    "spain": "ES",
    "romania": "RO",
    "france": "FR",
    "germany": "DE",
    "russia": "RU",
}

_NUMBER_LINK = re.compile(
    r'<a\s+href="(\d+)-([A-Za-z]+)"[^>]*>\s*\+?(\d+)', re.IGNORECASE
)
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")


def _clean_text(fragment: str) -> str:
    text = _TAG.sub(" ", fragment or "")
    return _SPACE.sub(" ", html.unescape(text)).strip()


def _parse_time(raw: str) -> float | None:
    value = (raw or "").strip()
    if not value:
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def parse_numbers(page: str) -> list[Number]:
    seen: set[str] = set()
    numbers: list[Number] = []
    for _digits, slug, displayed in _NUMBER_LINK.findall(page or ""):
        number = normalize_number(displayed)
        if not number or number in seen:
            continue
        seen.add(number)
        country = _COUNTRY_BY_SLUG.get(slug.lower(), "")
        numbers.append(Number(ReceiveSmsOnlineInfo.id, number, country))
    return numbers


def parse_messages(payload: str, number: str) -> list[Message]:
    target = normalize_number(number)
    if not target:
        return []
    try:
        rows = json.loads(payload)
    except (TypeError, ValueError) as exc:
        raise PlatformError(f"短信接口返回非 JSON: {exc}") from None
    if not isinstance(rows, list):
        raise PlatformError("短信接口响应不是数组")
    messages: list[Message] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        msg_id = str(row.get("mesaje_id") or "").strip()
        text = _clean_text(str(row.get("mesaj") or ""))
        if msg_id == "0" and text.lower() == "no result":
            continue
        if msg_id and msg_id in seen:
            continue
        if msg_id:
            seen.add(msg_id)
        messages.append(
            Message(
                platform=ReceiveSmsOnlineInfo.id,
                number=target,
                sender=str(row.get("telefon") or "").strip(),
                text=text,
                received_at=_parse_time(str(row.get("data") or "")),
                id=msg_id,
            )
        )
    messages.sort(
        key=lambda item: (
            item.received_at or 0.0,
            int(item.id) if item.id.isdigit() else 0,
        ),
        reverse=True,
    )
    return messages


class ReceiveSmsOnlineInfo(Platform):
    id = "receive_sms_online_info"
    name = "Receive-SMS-online.info"
    url = BASE
    countries = ("FI", "GB", "NL")
    messages_available = False

    def __init__(self, session: Session | None = None):
        self._session = session or Session()
        self._last_request = 0.0

    def _text(self, path: str, params: dict[str, str] | None = None) -> str:
        wait = 0.3 - (time.monotonic() - self._last_request)
        if wait > 0:
            time.sleep(wait)
        self._last_request = time.monotonic()
        url = f"{BASE}/{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        return self._session.text(
            url,
            headers={
                "Referer": f"{BASE}/",
                "X-Requested-With": "XMLHttpRequest",
            },
        )

    def numbers(self) -> list[Number]:
        return parse_numbers(self._text(""))

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        if not target:
            return []
        payload = self._text(
            "get_sms_register.php",
            {"phone": target.lstrip("+"), "alt_x": str(int(time.time()))},
        )
        return parse_messages(payload, target)
