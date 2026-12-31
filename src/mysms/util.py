from __future__ import annotations

import re
import time

_KEYWORD = r"(?:code|otp|verification|verify|passcode|pin|验证码|校验码|动态码|确认码)"
_KEYWORD_BEFORE = re.compile(rf"{_KEYWORD}[^\d]{{0,24}}(\d{{4,8}})(?!\d)", re.IGNORECASE)
_KEYWORD_AFTER = re.compile(rf"(?<!\d)(\d{{4,8}})[^\d]{{0,24}}{_KEYWORD}", re.IGNORECASE)
_CODE = re.compile(r"(?<!\d)(\d{4,8})(?!\d)")


def extract_code(text: str) -> str | None:
    for pattern in (_KEYWORD_BEFORE, _KEYWORD_AFTER):
        match = pattern.search(text)
        if match:
            return match.group(1)
    for match in _CODE.finditer(text):
        value = match.group(1)
        if len(value) == 4 and 1900 <= int(value) <= 2099:
            continue
        return value
    return None


def format_time(timestamp: float | None) -> str:
    if timestamp is None:
        return "-"
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))
