from __future__ import annotations

import html
import re
import time
import urllib.parse
from urllib.parse import urljoin

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_BASE = "https://freephonenum.com"
_LISTING = f"{_BASE}/receive-sms"

_PREFIXES = {
    "be": ("BE", "32"),
    "bg": ("BE", "32"),
    "ca": ("CA", "1"),
    "ee": ("EE", "372"),
    "es": ("ES", "34"),
    "gb": ("GB", "44"),
    "lv": ("LV", "371"),
    "nz": ("NZ", "64"),
    "pl": ("PL", "48"),
    "po": ("PL", "48"),
    "pr": ("PR", "1"),
    "ro": ("RO", "40"),
    "se": ("SE", "46"),
    "us": ("US", "1"),
    "za": ("ZA", "27"),
}

_ENTRY = re.compile(r'<a href="(/[a-z]{2}/receive-sms/(\d+))"[^>]*>')
_MESSAGE = re.compile(r'<div class="msg"[^>]*>')
_SENDER = re.compile(r'<a href="[^"]*receive-sms-from/[^"]*"[^>]*>(.*?)</a>', re.S)
_TEXT = re.compile(r'<div[^>]*class="[^"]*js-msgtext[^"]*"[^>]*>(.*?)</div>', re.S)


def _clean(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", value)).strip()


class FreePhoneNum(Platform):
    id = "freephonenum"
    name = "FreePhoneNum"
    url = _BASE
    countries = ("BE", "CA", "EE", "ES", "GB", "LV", "NZ", "PL", "PR", "RO", "SE", "US", "ZA")

    def __init__(self) -> None:
        self._session = Session()
        self._last_request = 0.0

    def _get(self, url: str) -> str:
        delay = 0.3 - (time.monotonic() - self._last_request)
        if delay > 0:
            time.sleep(delay)
        self._last_request = time.monotonic()
        return self._session.text(url)

    @staticmethod
    def _entries(page: str) -> list[tuple[str, str]]:
        seen: set[tuple[str, str]] = set()
        entries: list[tuple[str, str]] = []
        for href, local in _ENTRY.findall(page):
            prefix = href.split("/")[1]
            info = _PREFIXES.get(prefix)
            if not info:
                continue
            country, dial = info
            digits = f"{dial}{local}"
            if len(digits) > 15:
                continue
            number = f"+{digits}"
            key = (country, number)
            if key in seen:
                continue
            seen.add(key)
            entries.append((number, href))
        return entries

    def numbers(self) -> list[Number]:
        try:
            page = self._get(_LISTING)
        except HttpError as exc:
            raise PlatformError(f"freephonenum 号码列表请求失败：{exc}") from None
        result: list[Number] = []
        for number, href in self._entries(page):
            prefix = href.split("/")[1]
            result.append(Number(self.id, number, _PREFIXES[prefix][0]))
        return result

    def messages(self, number: str) -> list[Message]:
        target = normalize_number(number)
        if not target:
            return []
        try:
            listing = self._get(_LISTING)
        except HttpError as exc:
            raise PlatformError(f"freephonenum 号码列表请求失败：{exc}") from None
        href = next((path for num, path in self._entries(listing) if num == target), None)
        if not href:
            return []
        try:
            page = self._get(urljoin(_BASE, href))
        except HttpError as exc:
            if exc.status == 404:
                return []
            raise PlatformError(f"freephonenum 短信请求失败：{exc}") from None
        return self._parse_messages(page, target)

    def _parse_messages(self, page: str, number: str) -> list[Message]:
        chunks = _MESSAGE.split(page)[1:]
        messages: list[Message] = []
        for chunk in chunks:
            text_match = _TEXT.search(chunk)
            if not text_match:
                continue
            text = _clean(text_match.group(1))
            if not text:
                continue
            sender_match = _SENDER.search(chunk)
            sender = _clean(sender_match.group(1)) if sender_match else ""
            messages.append(Message(self.id, number, sender, text))
        return messages
