from __future__ import annotations

import html
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlencode

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_BASE = "https://sms-receive.net"
_NUMBERS_URL = f"{_BASE}/"
_SMS_URL = f"{_BASE}/get_sms_register.php"

_COUNTRIES = {
    "netherlands": "NL",
    "finland": "FI",
    "unitedkingdom": "GB",
    "unitedstates": "US",
    "canada": "CA",
    "germany": "DE",
    "france": "FR",
    "poland": "PL",
    "sweden": "SE",
    "spain": "ES",
    "belgium": "BE",
    "romania": "RO",
    "estonia": "EE",
    "latvia": "LV",
    "newzealand": "NZ",
    "puertorico": "PR",
    "southafrica": "ZA",
}

_CARD = re.compile(r'<a href="([^"]+)" class="bg-white[^"]*">(.*?)</a>', re.S)
_NUMBER = re.compile(r'<div class="text-lg[^>]*>\s*\+(\d+)\s*</div>')
_COUNTRY = re.compile(r'alt="([^"]+)"')


def _country_code(name: str) -> str:
    key = re.sub(r"[^a-z]", "", name.lower())
    return _COUNTRIES.get(key, "")


def _clean_text(raw: object) -> str:
    if not isinstance(raw, str):
        return ""
    text = re.sub(r"<br\s*/?>", "\n", raw, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def _parse_timestamp(raw: object) -> float | None:
    if not isinstance(raw, str):
        return None
    try:
        value = datetime.strptime(raw.strip(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return value.timestamp()


class SmsReceive(Platform):
    id = "sms_receive"
    name = "SMS-Receive.net"
    url = _BASE
    countries = ("FI", "GB", "NL")
    messages_available = False

    def __init__(self) -> None:
        self._session = Session()
        self._last_request = 0.0

    def _get(self, url: str, headers: dict[str, str] | None = None) -> str:
        delay = 0.3 - (time.monotonic() - self._last_request)
        if delay > 0:
            time.sleep(delay)
        self._last_request = time.monotonic()
        return self._session.text(url, headers=headers)

    def numbers(self) -> list[Number]:
        try:
            page = self._get(_NUMBERS_URL)
        except HttpError as exc:
            raise PlatformError(f"sms-receive.net 号码列表请求失败：{exc}") from None
        seen: set[tuple[str, str]] = set()
        result: list[Number] = []
        for _, card in _CARD.findall(page):
            number_match = _NUMBER.search(card)
            if not number_match:
                continue
            number = f"+{number_match.group(1)}"
            country_match = _COUNTRY.search(card)
            country = _country_code(country_match.group(1)) if country_match else ""
            key = (country, number)
            if key in seen:
                continue
            seen.add(key)
            result.append(Number(self.id, number, country))
        return result

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        digits = target.lstrip("+")
        if not digits:
            return []
        url = f"{_SMS_URL}?{urlencode({'phone': digits})}"
        try:
            body = self._get(url, headers={"Referer": f"{_BASE}/"})
        except HttpError as exc:
            raise PlatformError(f"sms-receive.net 短信请求失败：{exc}") from None
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as exc:
            raise PlatformError(f"sms-receive.net 响应不是合法 JSON：{exc}") from None
        if not isinstance(payload, list):
            raise PlatformError("sms-receive.net 响应格式异常")
        messages: list[Message] = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            text = _clean_text(item.get("mesaj"))
            if not text or text == "no result":
                continue
            raw_id = item.get("mesaje_id")
            msg_id = "" if raw_id in (None, "", 0, "0") else str(raw_id)
            if not msg_id:
                continue
            sender = _clean_text(item.get("telefon"))
            messages.append(
                Message(
                    self.id,
                    target,
                    sender,
                    text,
                    _parse_timestamp(item.get("data")),
                    msg_id,
                )
            )
        messages.sort(key=lambda item: (item.received_at or 0.0, item.id), reverse=True)
        return messages
