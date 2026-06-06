"""Compact planner skill packs derived from Study TechniqueCards."""

from __future__ import annotations

import re
from typing import Any

from amara_local.knowledge.refs import technique_refs_from_cards


UE_BACKEND_CANDIDATES = ["official_ue58_mcp", "vibeue"]

_TEMPLATES_BY_TAG = {
    "fx.ink_burst": ["niagara.ink_impact"],
    "fx.ink_impact": ["niagara.ink_impact"],
    "fx.water_attack": ["niagara.water_attack"],
    "camera.push_in": ["camera.push_in"],
}


def skill_packs_from_cards(
    cards: list[dict[str, Any]],
    *,
    retrieval_query: str = "",
) -> list[dict[str, Any]]:
    """Build compact lazy-loaded planner skill packs from retrieved cards."""
    packs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for card in cards:
        if not isinstance(card, dict):
            continue
        key = str(card.get("card_id") or "")
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        packs.append(
            _skill_pack_from_card(card, retrieval_query=retrieval_query)
        )
    return packs


def _skill_pack_from_card(
    card: dict[str, Any],
    *,
    retrieval_query: str,
) -> dict[str, Any]:
    technique_ref = technique_refs_from_cards([card])[0]
    tags = _string_list(card.get("technique_tags"))
    templates = _template_candidates(card, tags)
    capabilities = _backend_capabilities(tags, templates)

    pack = {
        "pack_id": _pack_id(card.get("card_id")),
        "load_mode": "lazy_retrieved",
        "loader": "study.query_cards",
        "card_id": str(card.get("card_id") or ""),
        "technique_ref": technique_ref,
        "technique_tags": tags,
        "template_candidates": templates,
        "backend_capabilities": capabilities,
        "backend_candidates": _backend_candidates(capabilities),
        "provenance": _provenance(card, technique_ref),
    }
    _set_if_present(pack, "retrieval_query", retrieval_query)
    _set_if_present(pack, "title", card.get("title"))
    _set_if_present(pack, "tools", _string_list(card.get("tools")))
    _set_if_present(pack, "executable_confidence", card.get("executable_confidence"))
    _set_if_present(pack, "retrieval", _retrieval_metadata(card))
    return pack


def _template_candidates(
    card: dict[str, Any],
    tags: list[str],
) -> list[str]:
    candidates = _string_list(card.get("maps_to_templates"))
    for tag in tags:
        candidates.extend(_TEMPLATES_BY_TAG.get(tag, []))
    return _dedupe(candidates)


def _backend_capabilities(
    tags: list[str],
    templates: list[str],
) -> list[str]:
    capabilities: list[str] = []
    if any(template.startswith("niagara.") for template in templates) or (
        "ue.niagara" in tags
    ):
        capabilities.append("niagara")
    if any(template.startswith("camera.") for template in templates) or any(
        tag.startswith("camera.") for tag in tags
    ):
        capabilities.append("sequencer")
    if any(template.startswith("ue.material") for template in templates) or (
        "ue.materials" in tags
    ):
        capabilities.append("materials")
    if "ue.maps" in tags or "ue.level_map_setup" in templates:
        capabilities.append("maps")
    if "ue.blueprints" in tags or "ue.blueprint_setup" in templates:
        capabilities.append("blueprints")
    if "ue.textures" in tags or "ue.texture_material_pipeline" in templates:
        capabilities.append("textures")
    if "ue.audio" in tags or "ue.audio_cue_setup" in templates:
        capabilities.append("audio")
    if "ue.pcg" in tags or "ue.pcg_scatter" in templates:
        capabilities.append("pcg")
    if any(template.startswith("houdini.") for template in templates):
        capabilities.append("external_dcc")
    return _dedupe(capabilities)


def _backend_candidates(capabilities: list[str]) -> list[str]:
    ue_capabilities = {
        "niagara",
        "sequencer",
        "materials",
        "maps",
        "blueprints",
        "textures",
        "audio",
        "pcg",
    }
    if any(capability in ue_capabilities for capability in capabilities):
        return list(UE_BACKEND_CANDIDATES)
    return []


def _provenance(
    card: dict[str, Any],
    technique_ref: str,
) -> dict[str, Any]:
    provenance = {
        "kind": "study.technique_card",
        "card_id": str(card.get("card_id") or ""),
        "source": card.get("source") if isinstance(card.get("source"), dict) else {},
        "technique_ref": technique_ref,
    }
    _set_if_present(provenance, "review_status", card.get("review_status"))
    _set_if_present(provenance, "embedding_ref", card.get("embedding_ref"))
    return provenance


def _retrieval_metadata(card: dict[str, Any]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    score = card.get("score")
    if isinstance(score, int | float):
        metadata["score"] = score
    matched_fields = _string_list(card.get("matched_fields"))
    if matched_fields:
        metadata["matched_fields"] = matched_fields
    return metadata


def _pack_id(card_id: Any) -> str:
    text = str(card_id or "").strip()
    slug = re.sub(r"[^A-Za-z0-9_]+", ".", text).strip(".")
    return f"study.{slug}" if slug else "study.unknown_card"


def _set_if_present(target: dict[str, Any], key: str, value: Any) -> None:
    if value in ("", None, [], {}):
        return
    target[key] = value


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return _dedupe(str(item) for item in value if str(item))


def _dedupe(values: Any) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value)
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result
