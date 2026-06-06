"""Compact references for retrieved Study technique cards."""

from __future__ import annotations

from pathlib import PurePosixPath, PureWindowsPath
from typing import Any


def technique_refs_from_cards(cards: list[dict[str, Any]]) -> list[str]:
    refs: list[str] = []
    seen: set[str] = set()
    for card in cards:
        ref = _technique_ref(card)
        if ref in seen:
            continue
        seen.add(ref)
        refs.append(ref)
    return refs


def _technique_ref(card: dict[str, Any]) -> str:
    tag = _primary_fx_tag(card)
    if not tag:
        return str(card.get("card_id", ""))

    source = card.get("source")
    source_path = source.get("path", "") if isinstance(source, dict) else ""
    label = _source_stem(str(source_path))
    if not label:
        return str(card.get("card_id", tag))

    fragment = _source_fragment(source)
    return f"{tag}@{label}#{fragment}"


def _primary_fx_tag(card: dict[str, Any]) -> str:
    raw_tags = card.get("technique_tags", [])
    if not isinstance(raw_tags, list):
        return ""
    for tag in raw_tags:
        text = str(tag)
        if text.startswith("fx."):
            return text
    return ""


def _source_stem(path: str) -> str:
    if not path:
        return ""
    normalized = path.replace("\\", "/")
    return PureWindowsPath(path).stem if "\\" in path else PurePosixPath(normalized).stem


def _source_fragment(source: Any) -> str:
    if not isinstance(source, dict):
        return "source"
    time_range = str(source.get("time_range") or "")
    if time_range:
        return time_range
    kind = str(source.get("kind") or "")
    return kind or "source"
