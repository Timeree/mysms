from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable, TypeVar

from .models import Message, Number, normalize_number
from .platforms import discover
from .platforms.base import Platform

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Failure:
    platform: str
    error: str

    def to_dict(self) -> dict[str, str]:
        return {"platform": self.platform, "error": self.error}


def _select(platform_ids: list[str] | None) -> dict[str, type[Platform]]:
    registry = discover()
    if not platform_ids:
        return dict(sorted(registry.items()))
    unknown = [item for item in platform_ids if item not in registry]
    if unknown:
        available = ", ".join(sorted(registry)) or "无"
        raise ValueError(f"未知平台 {', '.join(unknown)}；可用平台：{available}")
    return {item: registry[item] for item in platform_ids}


def _gather(jobs: dict[str, Callable[[], list[T]]]) -> tuple[list[T], list[Failure]]:
    results: list[T] = []
    failures: list[Failure] = []
    if not jobs:
        return results, failures
    with ThreadPoolExecutor(max_workers=min(8, len(jobs))) as pool:
        futures = {pool.submit(job): name for name, job in jobs.items()}
        for future, name in futures.items():
            try:
                results.extend(future.result())
            except Exception as exc:
                failures.append(Failure(name, str(exc)))
    return results, failures


def collect_numbers(platform_ids: list[str] | None = None) -> tuple[list[Number], list[Failure]]:
    selected = _select(platform_ids)
    jobs = {pid: (lambda cls=cls: cls().numbers()) for pid, cls in selected.items()}
    raw, failures = _gather(jobs)
    seen: set[tuple[str, str]] = set()
    numbers: list[Number] = []
    for item in raw:
        number = normalize_number(item.number)
        if not number:
            continue
        key = (item.platform, number)
        if key in seen:
            continue
        seen.add(key)
        numbers.append(Number(item.platform, number, item.country.upper(), item.updated_at))
    numbers.sort(key=lambda item: (item.country, item.number, item.platform))
    return numbers, failures


def locate(number: str) -> tuple[list[str], list[Failure]]:
    target = normalize_number(number)
    numbers, failures = collect_numbers()
    platforms = sorted({item.platform for item in numbers if item.number == target})
    return platforms, failures


def fetch_messages(number: str, platform_ids: list[str] | None = None) -> tuple[list[Message], list[Failure]]:
    target = normalize_number(number)
    failures: list[Failure] = []
    if platform_ids:
        selected = _select(platform_ids)
    else:
        platform_ids, failures = locate(target)
        if not platform_ids and not failures:
            raise LookupError(f"没有平台列出号码 {target}")
        selected = _select(platform_ids) if platform_ids else {}
    jobs = {pid: (lambda cls=cls: cls().messages(target)) for pid, cls in selected.items()}
    raw, errors = _gather(jobs)
    failures.extend(errors)
    merged: dict[tuple[str, str], Message] = {}
    for item in raw:
        text = item.text.strip()
        if not text:
            continue
        key = (item.platform, item.id or f"{item.received_at}|{item.sender}|{text}")
        merged.setdefault(
            key,
            Message(
                platform=item.platform,
                number=normalize_number(item.number) or target,
                sender=item.sender.strip(),
                text=text,
                received_at=item.received_at,
                id=item.id,
            ),
        )
    messages = sorted(merged.values(), key=lambda item: item.received_at or 0.0, reverse=True)
    return messages, failures
