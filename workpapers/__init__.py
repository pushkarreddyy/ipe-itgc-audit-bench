"""Layer 1 ITGC & IPE Audit Workpaper Generator package."""

from __future__ import annotations

from typing import Any

__all__ = ["generate_workpapers", "load_manifest"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from workpapers import generate

        return getattr(generate, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
