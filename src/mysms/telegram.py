from __future__ import annotations

import asyncio
import json
import os
import random
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .aggregator import collect_numbers
from .models import Message, normalize_number
from .platforms import discover
from .util import extract_code

DEFAULT_API_ID = 2040
DEFAULT_API_HASH = "b18441a1ff607e10a989891a5462e627"

_TELEGRAM = re.compile(r"telegram", re.IGNORECASE)


class TelegramError(RuntimeError):
    pass


@dataclass(slots=True)
class ProbeOutcome:
    results: list[dict[str, Any]] = field(default_factory=list)
    stopped: str = ""


@dataclass(slots=True)
class _ProxyState:
    proxy: tuple[str, str, int] | None
    dead: bool = False
    cooldown_until: float = 0.0


def default_state_path() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "mysms" / "telegram.jsonl"


def parse_proxy(value: str) -> tuple[str, str, int]:
    text = value.strip()
    scheme = "socks5"
    if "://" in text:
        scheme, _, text = text.partition("://")
        scheme = scheme.lower()
    if scheme in ("socks5", "socks5h", "socks"):
        scheme = "socks5"
    elif scheme not in ("socks4", "http"):
        raise ValueError(f"不支持的代理协议：{scheme}")
    host, sep, port = text.rpartition(":")
    host = host.strip("[]")
    if not sep or not host or not port.isdigit():
        raise ValueError(f"无效代理地址：{value}")
    return scheme, host, int(port)


def load_proxies(cli_proxies: list[str] | None = None, proxy_file: str | None = None) -> list[tuple[str, str, int]]:
    raw: list[str] = [chunk.strip() for chunk in (os.environ.get("MYSMS_TG_PROXY") or "").split(",") if chunk.strip()]
    raw.extend(cli_proxies or [])
    if proxy_file:
        for line in Path(proxy_file).read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                raw.append(line)
    proxies: list[tuple[str, str, int]] = []
    seen: set[tuple[str, str, int]] = set()
    for item in raw:
        proxy = parse_proxy(item)
        if proxy not in seen:
            seen.add(proxy)
            proxies.append(proxy)
    return proxies


def load_results(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    results: list[dict[str, Any]] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            results.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return results


def tested_numbers(path: Path) -> set[tuple[str, str]]:
    return {(str(item.get("platform", "")), str(item.get("number", ""))) for item in load_results(path)}


def default_platforms() -> list[str]:
    registry, _ = discover()
    return sorted(pid for pid, cls in registry.items() if getattr(cls, "messages_available", True))


def pick_candidates(
    count: int,
    platforms: list[str] | None = None,
    *,
    countries: list[str] | None = None,
    seed: int | None = None,
    state_path: Path | None = None,
) -> list[dict[str, str]]:
    if platforms is None:
        platforms = default_platforms()
    wanted = {item.upper() for item in countries} if countries else None
    numbers, _ = collect_numbers(list(platforms))
    seen: set[str] = set()
    pool: list[dict[str, str]] = []
    for item in numbers:
        number = normalize_number(item.number)
        if not number or number in seen:
            continue
        if wanted is not None and item.country.upper() not in wanted:
            continue
        seen.add(number)
        pool.append({"platform": item.platform, "number": number, "country": item.country})
    if state_path is not None:
        tested = tested_numbers(state_path)
        pool = [item for item in pool if (item["platform"], item["number"]) not in tested]
    rng = random.Random(seed)
    return rng.sample(pool, min(count, len(pool)))


def looks_like_telegram(message: Message) -> bool:
    return bool(_TELEGRAM.search(f"{message.sender} {message.text}"))


def _message_key(message: Message) -> tuple[Any, ...]:
    return (message.id, message.received_at, message.sender, message.text)


async def _disconnect(client: Any) -> None:
    if client is None:
        return
    try:
        await client.disconnect()
    except Exception:
        pass


async def _acquire_client(entries: list[_ProxyState], api_id: int, api_hash: str) -> tuple[Any, _ProxyState | None]:
    from telethon import TelegramClient
    from telethon.sessions import StringSession

    now = time.monotonic()
    for entry in entries:
        if entry.dead or entry.cooldown_until > now:
            continue
        client = TelegramClient(
            StringSession(),
            api_id,
            api_hash,
            proxy=entry.proxy,
            timeout=8,
            connection_retries=0,
            retry_delay=0,
            device_model="Desktop",
            system_version="Windows 10",
            app_version="3.4.3 x64",
            lang_code="en",
            system_lang_code="en-US",
        )
        try:
            await asyncio.wait_for(client.connect(), timeout=10)
            if not client.is_connected():
                raise ConnectionError("连接失败")
            return client, entry
        except Exception:
            await _disconnect(client)
            entry.dead = True
    return None, None


async def _poll_messages(cls: type | None, number: str, before: set[tuple[Any, ...]], wait: float, poll: float) -> list[dict[str, Any]]:
    if cls is None:
        return []
    deadline = time.monotonic() + wait
    found: list[dict[str, Any]] = []
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        await asyncio.sleep(min(poll, remaining))
        try:
            messages = await asyncio.to_thread(cls().messages, number)
        except Exception:
            continue
        for message in reversed(messages):
            key = _message_key(message)
            if key in before:
                continue
            before.add(key)
            found.append(
                {
                    "sender": message.sender,
                    "text": message.text,
                    "received_at": message.received_at,
                    "telegram": looks_like_telegram(message),
                    "code": extract_code(message.text),
                }
            )
        if any(item["telegram"] for item in found):
            break
    return found


async def probe(
    *,
    candidates: list[dict[str, str]],
    proxies: list[tuple[str, str, int]] | None = None,
    api_id: int = DEFAULT_API_ID,
    api_hash: str = DEFAULT_API_HASH,
    interval: float = 3.0,
    wait: float = 45.0,
    poll: float = 4.0,
    state_path: Path | None = None,
    on_result: Callable[[dict[str, Any]], None] | None = None,
) -> ProbeOutcome:
    try:
        from telethon import errors
    except ImportError as exc:
        raise TelegramError("缺少 telethon 依赖：pip install telethon 'python-socks[asyncio]'（或 pip install -e '.[telegram]'）") from exc

    registry, _ = discover()
    entries = [_ProxyState(proxy=proxy) for proxy in (proxies or [None])]
    outcome = ProbeOutcome()
    client: Any = None
    entry: _ProxyState | None = None
    try:
        for index, candidate in enumerate(candidates):
            if client is None or not client.is_connected():
                client, entry = await _acquire_client(entries, api_id, api_hash)
                if client is None or entry is None:
                    remaining = [e.cooldown_until - time.monotonic() for e in entries if not e.dead and e.cooldown_until > time.monotonic()]
                    if remaining:
                        outcome.stopped = f"所有代理都在限流冷却中，最早 {int(min(remaining))} 秒后可重试"
                    else:
                        outcome.stopped = "没有可用的代理连接 Telegram"
                    break

            number = candidate["number"]
            platform = candidate["platform"]
            cls = registry.get(platform)
            before: set[tuple[Any, ...]] = set()
            if cls is not None:
                try:
                    before = {_message_key(message) for message in await asyncio.to_thread(cls().messages, number)}
                except Exception:
                    before = set()

            record: dict[str, Any] = {
                "platform": platform,
                "number": number,
                "country": candidate.get("country", ""),
                "at": int(time.time()),
                "proxy": f"{entry.proxy[1]}:{entry.proxy[2]}" if entry and entry.proxy else "direct",
            }
            try:
                sent = await asyncio.wait_for(client.send_code_request(number), timeout=25)
                record["code_type"] = type(sent.type).__name__
                record["code_length"] = getattr(sent.type, "length", None)
                record["timeout"] = getattr(sent, "timeout", None)
            except errors.FloodWaitError as exc:
                seconds = int(getattr(exc, "seconds", 0) or 0)
                record["error"] = f"FloodWaitError: {seconds}s"
                entry.cooldown_until = time.monotonic() + max(seconds, 1)
                await _disconnect(client)
                client = None
            except Exception as exc:
                record["error"] = f"{type(exc).__name__}: {exc}"
                name = type(exc).__name__
                if isinstance(exc, (ConnectionError, TimeoutError, OSError)) or "Connection" in name or "IncompleteRead" in name:
                    entry.dead = True
                    await _disconnect(client)
                    client = None

            if record.get("code_type") == "SentCodeTypeSms":
                record["messages"] = await _poll_messages(cls, number, before, wait, poll)
                record["received"] = any(item["telegram"] for item in record["messages"])

            outcome.results.append(record)
            if on_result is not None:
                on_result(record)
            if state_path is not None:
                state_path.parent.mkdir(parents=True, exist_ok=True)
                with state_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            if index + 1 < len(candidates):
                await asyncio.sleep(interval)
    finally:
        await _disconnect(client)
    return outcome
