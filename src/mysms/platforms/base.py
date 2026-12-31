from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from ..models import Message, Number


class PlatformError(RuntimeError):
    """Raised when a platform is unreachable or its response cannot be parsed."""


class Platform(ABC):
    id: ClassVar[str]
    name: ClassVar[str]
    url: ClassVar[str]
    countries: ClassVar[tuple[str, ...]] = ()
    messages_available: ClassVar[bool] = True

    @abstractmethod
    def numbers(self) -> list[Number]:
        """Return every public number currently offered by the platform."""

    @abstractmethod
    def messages(self, number: str) -> list[Message]:
        """Return messages for one number, newest first; [] when unknown."""
