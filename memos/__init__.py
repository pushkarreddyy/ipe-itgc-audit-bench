"""Layer 1 GAO Yellow Book (GAGAS) CCCER Memo Generator package."""

from __future__ import annotations

from typing import Any

__all__ = ["generate_memos"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from memos import generate

        return getattr(generate, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
