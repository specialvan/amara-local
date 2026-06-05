"""Fixture-friendly hybrid ranking for Study asset catalog records."""

from __future__ import annotations

import json
import re
from typing import Any, Iterable


MANUAL_WEIGHT = 100.0
VISUAL_WEIGHT = 10.0
TEXT_WEIGHT = 1.0

MANUAL_TAG_FIELDS = ("manual_tags", "tags")
VISUAL_TAG_FIELDS = ("vision_tags", "visual_tags", "candidate_tags")
TEXT_FIELDS = ("asset_path", "type", "description", "source", "use")


def hybrid_rank_assets(
    query: str,
    records: Iterable[dict[str, Any]],
    *,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Rank assets by manual tag, visual signal, then text signal matches."""
    tokens = _tokens(query)
    if not tokens:
        return []

    ranked: list[tuple[float, str, dict[str, Any]]] = []
    for record in records:
        channel_matches = _channel_matches(record, tokens)
        matched_tokens = set().union(*channel_matches.values())
        if not all(token in matched_tokens for token in tokens):
            continue

        score = (
            len(channel_matches["manual"]) * MANUAL_WEIGHT
            + len(channel_matches["visual"]) * VISUAL_WEIGHT
            + len(channel_matches["text"]) * TEXT_WEIGHT
        )
        ranked.append((score, str(record.get("asset_path", "")), _result(record, channel_matches)))

    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [result for _score, _asset_path, result in ranked[:limit]]


def _channel_matches(
    record: dict[str, Any],
    tokens: list[str],
) -> dict[str, set[str]]:
    return {
        "manual": _matches(tokens, _field_text(record, MANUAL_TAG_FIELDS)),
        "visual": _matches(tokens, _field_text(record, VISUAL_TAG_FIELDS)),
        "text": _matches(tokens, _field_text(record, TEXT_FIELDS)),
    }


def _result(
    record: dict[str, Any],
    channel_matches: dict[str, set[str]],
) -> dict[str, Any]:
    result = {
        "asset_path": record.get("asset_path"),
        "type": record.get("type"),
        "thumbnail_path": record.get("thumbnail_path"),
        "bounds": record.get("bounds"),
        "use": record.get("use"),
        "score_breakdown": {
            "manual": sorted(channel_matches["manual"]),
            "visual": sorted(channel_matches["visual"]),
            "text": sorted(channel_matches["text"]),
        },
        "reason": _reason(record, channel_matches),
    }
    return {key: value for key, value in result.items() if value is not None}


def _reason(
    record: dict[str, Any],
    channel_matches: dict[str, set[str]],
) -> str:
    if channel_matches["manual"]:
        reason = f"manual tag matched {_format_matches(channel_matches['manual'])}"
    elif channel_matches["visual"]:
        reason = f"visual signal matched {_format_matches(channel_matches['visual'])}"
    else:
        reason = f"text signal matched {_format_matches(channel_matches['text'])}"

    use = record.get("use")
    if use:
        reason = f"{reason}; recommended as {use}"
    return reason


def _matches(tokens: list[str], haystack: str) -> set[str]:
    return {token for token in tokens if token in haystack}


def _field_text(record: dict[str, Any], fields: tuple[str, ...]) -> str:
    values = [record.get(field) for field in fields]
    return json.dumps(values, ensure_ascii=False).lower()


def _format_matches(matches: set[str]) -> str:
    return ", ".join(sorted(matches))


def _tokens(query: str) -> list[str]:
    tokens: list[str] = []
    for chunk in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", query.lower()):
        if re.fullmatch(r"[\u4e00-\u9fff]+", chunk):
            tokens.extend(_cjk_tokens(chunk))
        else:
            tokens.append(chunk)
    return _dedupe(tokens)


def _cjk_tokens(chunk: str) -> list[str]:
    tokens: list[str] = []
    for part in re.split(r"[的地得之]+", chunk):
        if len(part) <= 2:
            if part:
                tokens.append(part)
            continue
        tokens.extend(part[index : index + 2] for index in range(len(part) - 1))
    return tokens


def _dedupe(tokens: list[str]) -> list[str]:
    seen: set[str] = set()
    deduped: list[str] = []
    for token in tokens:
        if token in seen:
            continue
        seen.add(token)
        deduped.append(token)
    return deduped
