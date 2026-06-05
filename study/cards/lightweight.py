"""Build minimal cards from lightweight project and document inspections."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from study.cards.embeddings import local_embedding_ref
from study.parse.documents import DocumentExtraction
from study.parse.project_files import ProjectFileInspection
from study.store.models import TechniqueCard


def build_project_card(inspection: ProjectFileInspection, *, content_hash: str) -> TechniqueCard:
    card_id = _card_id("project", inspection.path, content_hash)
    technique_tags = _project_technique_tags(inspection)
    return TechniqueCard(
        card_id=card_id,
        title=inspection.path.stem,
        source={"path": str(inspection.path), "kind": "project_file"},
        content_hash=content_hash,
        tools=inspection.tools,
        technique_tags=technique_tags,
        project_graph={
            "project_type": inspection.project_type,
            "status": inspection.status,
            "metadata": inspection.metadata,
            "blocker": inspection.blocker,
        },
        assets=_project_assets(inspection),
        maps_to_templates=_project_template_candidates(inspection, technique_tags),
        executable_confidence="high" if inspection.status == "done" else "low",
        review_status="auto",
        embedding_ref=local_embedding_ref(card_id),
    )


def build_document_card(extraction: DocumentExtraction, *, content_hash: str) -> TechniqueCard:
    card_id = _card_id("doc", extraction.path, content_hash)
    is_subtitle = extraction.kind == "subtitle"
    return TechniqueCard(
        card_id=card_id,
        title=extraction.title,
        source={"path": str(extraction.path), "kind": extraction.kind},
        content_hash=content_hash,
        technique_tags=["subtitle.reuse"] if is_subtitle else ["doc.lightweight"],
        narration=extraction.segments if extraction.segments else [{"t": "doc", "text": extraction.text}],
        executable_confidence="low",
        review_status="auto",
        embedding_ref=local_embedding_ref(card_id),
    )


def _card_id(prefix: str, path: Path, content_hash: str) -> str:
    digest = hashlib.sha1(f"{path.name}|{content_hash}".encode("utf-8")).hexdigest()[:12]
    return f"{prefix}/{path.stem}/{digest}"


def _project_technique_tags(inspection: ProjectFileInspection) -> list[str]:
    tags = [f"project.{inspection.project_type}"]
    text = _inspection_text(inspection)
    if inspection.project_type == "liquigen":
        if "water" in text and "attack" in text:
            tags.append("fx.water_attack")
        if "portal" in text:
            tags.append("fx.water_portal")
        if "bubble" in text:
            tags.append("fx.bubbles")
        if "gravity" in text:
            tags.append("fx.gravity")
        if "boat" in text:
            tags.append("fx.water_wake")
    if inspection.project_type == "ue_project":
        if "niagara" in text:
            tags.append("ue.niagara")
        if "material" in text or "content/materials" in text:
            tags.append("ue.materials")
        if "map" in text or _map_reference_count(inspection) > 0:
            tags.append("ue.maps")
        if "raytracing" in text or "ray tracing" in text:
            tags.append("ue.ray_tracing")
        if "pcg" in text:
            tags.append("ue.pcg")
    if inspection.project_type == "usd":
        tags.append("scene.usd")
    return _dedupe(tags)


def _project_template_candidates(inspection: ProjectFileInspection, technique_tags: list[str]) -> list[str]:
    candidates: list[str] = []
    if "fx.water_attack" in technique_tags:
        candidates.append("niagara.water_attack")
    if "fx.water_portal" in technique_tags:
        candidates.append("niagara.water_portal")
    if "fx.bubbles" in technique_tags:
        candidates.append("niagara.bubbles_underwater")
    if "fx.gravity" in technique_tags:
        candidates.append("niagara.gravity_field")
    if "fx.water_wake" in technique_tags:
        candidates.append("niagara.water_wake")
    if "ue.niagara" in technique_tags:
        candidates.append("niagara.fx_system")
    if "ue.materials" in technique_tags:
        candidates.append("ue.material_lookdev")
    if "ue.maps" in technique_tags:
        candidates.append("ue.level_map_setup")
    if "ue.ray_tracing" in technique_tags:
        candidates.append("ue.render_ray_tracing")
    return _dedupe(candidates)


def _project_assets(inspection: ProjectFileInspection) -> list[str]:
    assets = inspection.metadata.get("ue_assets", [])
    if not isinstance(assets, list):
        return []
    relative_paths: list[str] = []
    for asset in assets:
        if isinstance(asset, dict) and isinstance(asset.get("relative_path"), str):
            relative_paths.append(asset["relative_path"])
    return relative_paths


def _inspection_text(inspection: ProjectFileInspection) -> str:
    payload = {
        "path": inspection.path.as_posix(),
        "project_type": inspection.project_type,
        "tools": inspection.tools,
        "metadata": inspection.metadata,
    }
    return json.dumps(payload, ensure_ascii=False, default=str).lower().replace("_", " ")


def _map_reference_count(inspection: ProjectFileInspection) -> int:
    references = inspection.metadata.get("map_references", [])
    return len(references) if isinstance(references, list) else 0


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
