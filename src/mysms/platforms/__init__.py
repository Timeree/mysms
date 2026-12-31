from __future__ import annotations

import importlib
import pkgutil

from .base import Platform, PlatformError


def discover() -> dict[str, type[Platform]]:
    registry: dict[str, type[Platform]] = {}
    for module_info in pkgutil.iter_modules(__path__):
        if module_info.name.startswith("_") or module_info.name == "base":
            continue
        module = importlib.import_module(f"{__name__}.{module_info.name}")
        for value in vars(module).values():
            if (
                isinstance(value, type)
                and issubclass(value, Platform)
                and value is not Platform
                and getattr(value, "id", "")
            ):
                registry[value.id] = value
    return registry


__all__ = ["Platform", "PlatformError", "discover"]
