"""Safety guards for local Amara plans."""

from collections.abc import Iterator
from typing import Any

from amara_local.config import PROTECTED_ASSETS, WRITE_SCOPE


def assert_write_scope(path: str) -> None:
    if not path.startswith(WRITE_SCOPE):
        raise ValueError(f"Path must be under {WRITE_SCOPE}: {path}")


def assert_not_protected(path: str) -> None:
    if path in PROTECTED_ASSETS:
        raise ValueError(f"Protected asset cannot be modified: {path}")


def validate_plan(plan: dict) -> None:
    if plan is None:
        raise ValueError("Plan cannot be None")

    for path in _iter_game_paths(plan):
        assert_not_protected(path)
        assert_write_scope(path)


def _iter_game_paths(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        if value.startswith("/Game/"):
            yield value
        return

    if isinstance(value, dict):
        for item in value.values():
            yield from _iter_game_paths(item)
        return

    if isinstance(value, list | tuple | set):
        for item in value:
            yield from _iter_game_paths(item)
