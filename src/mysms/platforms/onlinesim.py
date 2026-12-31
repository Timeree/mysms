from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from html import unescape

from ..http import HttpError, Session
from ..models import Message, Number, normalize_number
from .base import Platform, PlatformError

_ISO = {
    "argentina": "AR", "austria": "AT", "belgium": "BE", "bulgaria": "BG",
    "colombia": "CO", "croatia": "HR", "cyprus": "CY", "czech": "CZ",
    "denmark": "DK", "estonia": "EE", "france": "FR", "georgia": "GE",
    "germany": "DE", "hongkong": "HK", "hungary": "HU", "indonesia": "ID",
    "ireland": "IE", "italy": "IT", "moldova": "MD", "netherlands": "NL",
    "new-zealand": "NZ", "poland": "PL", "portugal": "PT", "slovakia": "SK",
    "spain": "ES", "sweden": "SE", "switzerland": "CH", "united-kingdom": "GB",
    "usa": "US",
}


def _rows(payload: dict, key: str) -> list[dict]:
    rows = payload.get(key)
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise PlatformError(f"OnlineSim 响应缺少有效的 {key} 列表")
    return rows


def _timestamp(value: object) -> float | None:
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        return None


class OnlineSim(Platform):
    id = "onlinesim"
    name = "OnlineSim"
    url = "https://onlinesim.io/"
    countries = tuple(sorted(_ISO.values()))
    _endpoint = url + "api/v1/free_numbers_content/countries"

    def __init__(self, session: Session | None = None):
        self._session = session if session is not None else Session()
        self._next_request = 0.0
        self._online: list[tuple[str, str]] | None = None

    def _request(self, path: str) -> object:
        delay = self._next_request - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        try:
            return self._session.json(self._endpoint + path)
        finally:
            self._next_request = time.monotonic() + 0.3

    def _get(self, path: str = "", *, allow_unknown: bool = False) -> dict:
        try:
            payload = self._request(path)
        except HttpError as exc:
            if exc.status != 0 or exc.detail.startswith("JSON 解析失败"):
                raise
            payload = self._request(path)
        status = str(payload.get("response")) if isinstance(payload, dict) else ""
        if status == "1" or (allow_unknown and status.startswith("BAD_NUMBER:")):
            return payload
        raise PlatformError(f"OnlineSim 响应异常：{status[:80] or '缺少 response 字段'}")

    def _online_countries(self) -> list[tuple[str, str]]:
        result = {}
        for row in _rows(self._get(), "counties"):
            if row.get("online") is not True:
                continue
            slug = row.get("slug")
            dial = str(row.get("country"))
            if (
                not isinstance(slug, str)
                or not re.fullmatch(r"[a-z0-9-]+", slug)
                or not re.fullmatch(r"[1-9][0-9]{0,3}", dial)
            ):
                raise PlatformError("OnlineSim 在线国家代码无效")
            result[slug] = dial
        return list(result.items())

    def numbers(self) -> list[Number]:
        self._online = self._online_countries()
        found = {}
        for slug, dial in self._online:
            for row in _rows(self._get(f"/{slug}"), "numbers"):
                if row.get("is_archive") is not False:
                    continue
                digits = str(row.get("full_number"))
                if re.fullmatch(r"[1-9][0-9]{1,14}", digits) and digits.startswith(dial):
                    country = _ISO.get(slug, "")
                    found[country, digits] = Number(self.id, "+" + digits, country)
        return list(found.values())

    def messages(self, number: str) -> list[Message]:
        normalized = normalize_number(number)
        digits = normalized[1:]
        if not re.fullmatch(r"[1-9][0-9]{1,14}", digits):
            return []
        if self._online is None:
            self._online = self._online_countries()
        for slug, dial in sorted(self._online, key=lambda item: -len(item[1])):
            if not digits.startswith(dial) or digits == dial:
                continue
            payload = self._get(f"/{slug}/{digits}", allow_unknown=True)
            if str(payload["response"]).startswith("BAD_NUMBER:") or payload.get("online") is False:
                continue
            messages = payload.get("messages")
            if not isinstance(messages, dict):
                raise PlatformError("OnlineSim 响应缺少短信分页对象")
            rows = _rows(messages, "data")
            recipients = {digits, digits[len(dial):]}
            result = []
            for row in rows:
                text = row.get("text")
                if str(row.get("my_number")) not in recipients or not isinstance(text, str):
                    continue
                result.append(Message(
                    self.id, normalized, str(row.get("in_number") or ""), unescape(text),
                    _timestamp(row.get("created_at")), str(row.get("id") or ""),
                ))
            if result or not rows:
                return sorted(result, key=lambda item: item.received_at or 0.0, reverse=True)
        return []
