from __future__ import annotations

import importlib
import pkgutil

from .base import Platform, PlatformError


def discover() -> tuple[dict[str, type[Platform]], dict[str, str]]:
    """Import adapter modules; return (registry, import_errors).

    One broken adapter never breaks discovery for the rest.
    """
    registry: dict[str, type[Platform]] = {}
    errors: dict[str, str] = {}
    for module_info in pkgutil.iter_modules(__path__):
        if module_info.name.startswith("_") or module_info.name == "base":
            continue
        try:
            module = importlib.import_module(f"{__name__}.{module_info.name}")
        except Exception as exc:
            errors[module_info.name] = f"{type(exc).__name__}: {exc}"
            continue
        for value in vars(module).values():
            if (
                isinstance(value, type)
                and issubclass(value, Platform)
                and value is not Platform
                and getattr(value, "id", "")
            ):
                registry[value.id] = value
    return registry, errors


__all__ = ["Platform", "PlatformError", "discover"]
