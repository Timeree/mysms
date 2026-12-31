from __future__ import annotations

from dataclasses import asdict, dataclass


def normalize_number(raw: str) -> str:
    digits = "".join(ch for ch in raw if ch.isdigit())
    return f"+{digits}" if digits else ""


@dataclass(frozen=True, slots=True)
class Number:
    platform: str
    number: str
    country: str = ""
    updated_at: float | None = None

    def to_dict(self) -> dict:
        return {key: value for key, value in asdict(self).items() if value not in (None, "")}


@dataclass(frozen=True, slots=True)
class Message:
    platform: str
    number: str
    sender: str
    text: str
    received_at: float | None = None
    id: str = ""

    def to_dict(self) -> dict:
        return {key: value for key, value in asdict(self).items() if value not in (None, "")}
