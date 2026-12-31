from __future__ import annotations

import gzip
import json
import urllib.error
import urllib.parse
import urllib.request
import zlib
from http.cookiejar import CookieJar
from typing import Any

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


class HttpError(RuntimeError):
    def __init__(self, url: str, status: int, detail: str = ""):
        self.url = url
        self.status = status
        self.detail = detail
        message = f"HTTP {status} {url}" if status else f"请求失败 {url}"
        if detail:
            message = f"{message}: {detail[:200]}"
        super().__init__(message)


class Session:
    """urllib session with cookies, gzip/deflate and browser-like defaults."""

    def __init__(self, headers: dict[str, str] | None = None, timeout: float = 15.0):
        self.headers = {**DEFAULT_HEADERS, **(headers or {})}
        self.timeout = timeout
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def request(
        self,
        url: str,
        *,
        method: str | None = None,
        headers: dict[str, str] | None = None,
        data: dict[str, Any] | bytes | None = None,
    ) -> bytes:
        body: bytes | None = None
        merged = {**self.headers, **(headers or {})}
        if isinstance(data, dict):
            body = urllib.parse.urlencode(data).encode()
            merged.setdefault("Content-Type", "application/x-www-form-urlencoded")
        elif data is not None:
            body = data
        request = urllib.request.Request(url, data=body, headers=merged, method=method)
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                payload = response.read()
                encoding = response.headers.get("Content-Encoding", "").lower()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace") if exc.fp else str(exc)
            raise HttpError(url, exc.code, detail) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise HttpError(url, 0, str(reason)) from None
        if encoding == "gzip":
            payload = gzip.decompress(payload)
        elif encoding == "deflate":
            try:
                payload = zlib.decompress(payload)
            except zlib.error:
                payload = zlib.decompress(payload, -zlib.MAX_WBITS)
        return payload

    def text(self, url: str, **kwargs: Any) -> str:
        return self.request(url, **kwargs).decode("utf-8", "replace")

    def json(self, url: str, **kwargs: Any) -> Any:
        text = self.text(url, **kwargs)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise HttpError(url, 0, f"JSON 解析失败: {exc}") from None
