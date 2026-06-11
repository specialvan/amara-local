"""Build minimal cards from lightweight project and document inspections."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from study.cards.embeddings import local_embedding_ref
from study.parse.documents import DocumentExtraction
from study.parse.project_files import ProjectFileInspection
from study.store.models import TechniqueCard

_LIQUIGEN_TECHNIQUE_RULES: tuple[tuple[str, tuple[tuple[str, ...], ...]], ...] = (
    ("fx.water_attack", (("water", "attack"),)),
    ("fx.water_portal", (("portal",),)),
    ("fx.bubbles", (("bubble",),)),
    ("fx.gravity", (("gravity",),)),
    ("fx.water_wake", (("boat",), ("wake",))),
    ("fx.water_fountain", (("fountain",),)),
    ("fx.pipe_flow", (("pipe",), ("pipeline",))),
)

_PROJECT_TEMPLATE_BY_TAG: dict[str, str] = {
    "fx.water_attack": "niagara.water_attack",
    "fx.water_portal": "niagara.water_portal",
    "fx.bubbles": "niagara.bubbles_underwater",
    "fx.gravity": "niagara.gravity_field",
    "fx.water_wake": "niagara.water_wake",
    "fx.water_fountain": "niagara.water_fountain",
    "fx.pipe_flow": "niagara.pipe_flow",
    "ue.niagara": "niagara.fx_system",
    "ue.materials": "ue.material_lookdev",
    "ue.maps": "ue.level_map_setup",
    "ue.ray_tracing": "ue.render_ray_tracing",
    "ue.blueprints": "ue.blueprint_setup",
    "ue.textures": "ue.texture_material_pipeline",
    "ue.audio": "ue.audio_cue_setup",
    "ue.pcg": "ue.pcg_scatter",
}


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
        asset_details=_project_asset_details(inspection),
        script_reference_details=_project_script_reference_details(inspection),
        maps_to_templates=_project_template_candidates(inspection, technique_tags),
        executable_confidence="high" if inspection.status == "done" else "low",
        review_status="auto",
        embedding_ref=local_embedding_ref(card_id),
    )


def build_document_card(extraction: DocumentExtraction, *, content_hash: str) -> TechniqueCard:
    card_id = _card_id("doc", extraction.path, content_hash)
    is_subtitle = extraction.kind == "subtitle"
    tools = _document_tools(extraction)
    technique_tags = _document_technique_tags(extraction, base_tag="subtitle.reuse" if is_subtitle else "doc.lightweight")
    return TechniqueCard(
        card_id=card_id,
        title=extraction.title,
        source={"path": str(extraction.path), "kind": extraction.kind},
        content_hash=content_hash,
        tools=tools,
        technique_tags=technique_tags,
        narration=extraction.segments if extraction.segments else [{"t": "doc", "text": extraction.text}],
        maps_to_templates=_document_template_candidates(technique_tags),
        executable_confidence=_document_executable_confidence(extraction),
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
        tags.extend(_liquigen_technique_tags(text))
    if inspection.project_type == "ue_project":
        asset_types = _ue_asset_type_counts(inspection)
        script_domains = _ue_script_domain_counts(inspection)
        if "niagara" in text or _has_any_asset_type(
            asset_types,
            {
                "niagara_system",
                "niagara_emitter",
                "niagara_module_script",
                "niagara_function_script",
                "niagara_parameter_collection",
                "niagara_dynamic_input_script",
            },
        ) or _script_domain_count(script_domains, "niagara") > 0:
            tags.append("ue.niagara")
        if "material" in text or _has_any_asset_type(
            asset_types,
            {"material", "material_instance", "material_function", "material_parameter_collection"},
        ) or _script_domain_count(script_domains, "material") > 0:
            tags.append("ue.materials")
        if _asset_type_count(asset_types, "map") > 0 or _map_reference_count(inspection) > 0:
            tags.append("ue.maps")
        if "raytracing" in text or "ray tracing" in text:
            tags.append("ue.ray_tracing")
        if (
            "pcg" in text
            or _asset_type_count(asset_types, "pcg_graph") > 0
            or _script_domain_count(script_domains, "pcg") > 0
        ):
            tags.append("ue.pcg")
        if _asset_type_count(asset_types, "blueprint") > 0 or _script_domain_count(script_domains, "blueprint") > 0:
            tags.append("ue.blueprints")
        if _asset_type_count(asset_types, "texture") > 0 or _script_domain_count(script_domains, "texture") > 0:
            tags.append("ue.textures")
        if _asset_type_count(asset_types, "audio") > 0 or _script_domain_count(script_domains, "audio") > 0:
            tags.append("ue.audio")
        if _asset_type_count(asset_types, "static_mesh") > 0 or _script_domain_count(script_domains, "static_mesh") > 0:
            tags.append("ue.static_meshes")
        if (
            _asset_type_count(asset_types, "skeletal_mesh") > 0
            or _script_domain_count(script_domains, "skeletal_mesh") > 0
        ):
            tags.append("ue.skeletal_meshes")
    if inspection.project_type == "usd":
        tags.append("scene.usd")
    return _dedupe(tags)


def _project_template_candidates(inspection: ProjectFileInspection, technique_tags: list[str]) -> list[str]:
    candidates: list[str] = []
    tag_set = set(technique_tags)
    for tag, template in _PROJECT_TEMPLATE_BY_TAG.items():
        if tag in tag_set:
            candidates.append(template)
    return _dedupe(candidates)


def _liquigen_technique_tags(text: str) -> list[str]:
    tags: list[str] = []
    for tag, term_groups in _LIQUIGEN_TECHNIQUE_RULES:
        if _matches_any_term_group(text, term_groups):
            tags.append(tag)
    return tags


def _matches_any_term_group(text: str, term_groups: tuple[tuple[str, ...], ...]) -> bool:
    return any(all(term in text for term in term_group) for term_group in term_groups)


def _project_assets(inspection: ProjectFileInspection) -> list[str]:
    relative_paths: list[str] = []
    assets = inspection.metadata.get("ue_assets", [])
    if isinstance(assets, list):
        for asset in assets:
            if isinstance(asset, dict) and isinstance(asset.get("relative_path"), str):
                relative_paths.append(asset["relative_path"])
    config_references = inspection.metadata.get("config_asset_references", [])
    if isinstance(config_references, list):
        for reference in config_references:
            if isinstance(reference, dict) and isinstance(reference.get("reference"), str):
                relative_paths.append(reference["reference"])
    source_details = inspection.metadata.get("source_code_details", [])
    if isinstance(source_details, list):
        for detail in source_details:
            if not isinstance(detail, dict):
                continue
            asset_references = detail.get("asset_references", [])
            if not isinstance(asset_references, list):
                continue
            relative_paths.extend(reference for reference in asset_references if isinstance(reference, str))
    return _dedupe(relative_paths)


def _project_asset_details(inspection: ProjectFileInspection) -> list[dict[str, str]]:
    details: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str, str]] = set()

    assets = inspection.metadata.get("ue_assets", [])
    if isinstance(assets, list):
        for asset in assets:
            if not isinstance(asset, dict) or not isinstance(asset.get("relative_path"), str):
                continue
            detail = {
                "reference": asset["relative_path"],
                "source": "content",
            }
            if isinstance(asset.get("inferred_type"), str):
                detail["inferred_type"] = asset["inferred_type"]
            detail.update(_content_asset_origin(asset["relative_path"]))
            _append_asset_detail(details, seen, detail)

    config_references = inspection.metadata.get("config_asset_references", [])
    if isinstance(config_references, list):
        for reference in config_references:
            if not isinstance(reference, dict) or not isinstance(reference.get("reference"), str):
                continue
            detail = {
                "reference": reference["reference"],
                "source": "config",
            }
            for key in ("inferred_type", "file", "section", "key"):
                if isinstance(reference.get(key), str):
                    detail[key] = reference[key]
            _append_asset_detail(details, seen, detail)

    source_details = inspection.metadata.get("source_code_details", [])
    if isinstance(source_details, list):
        for source_detail in source_details:
            if not isinstance(source_detail, dict):
                continue
            source_file = source_detail.get("relative_path")
            asset_reference_details = source_detail.get("asset_reference_details", [])
            if isinstance(asset_reference_details, list) and asset_reference_details:
                for reference_detail in asset_reference_details:
                    if not isinstance(reference_detail, dict) or not isinstance(reference_detail.get("reference"), str):
                        continue
                    detail = {
                        "reference": reference_detail["reference"],
                        "source": "source_code",
                    }
                    if isinstance(reference_detail.get("inferred_type"), str):
                        detail["inferred_type"] = reference_detail["inferred_type"]
                    if isinstance(source_file, str):
                        detail["file"] = source_file
                    _append_asset_detail(details, seen, detail)
                continue
            asset_references = source_detail.get("asset_references", [])
            if not isinstance(asset_references, list):
                continue
            for reference in asset_references:
                if not isinstance(reference, str):
                    continue
                detail = {
                    "reference": reference,
                    "source": "source_code",
                }
                if isinstance(source_file, str):
                    detail["file"] = source_file
                _append_asset_detail(details, seen, detail)
    return details


def _project_script_reference_details(inspection: ProjectFileInspection) -> list[dict[str, str]]:
    details: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str, str]] = set()

    config_references = inspection.metadata.get("config_script_references", [])
    if isinstance(config_references, list):
        for reference in config_references:
            if not isinstance(reference, dict) or not isinstance(reference.get("reference"), str):
                continue
            detail = {
                "reference": reference["reference"],
                "source": "config",
            }
            for key in ("module", "symbol", "file", "section", "key", "context"):
                if isinstance(reference.get(key), str):
                    detail[key] = reference[key]
            _append_script_reference_detail(details, seen, detail)

    source_details = inspection.metadata.get("source_code_details", [])
    if isinstance(source_details, list):
        for source_detail in source_details:
            if not isinstance(source_detail, dict):
                continue
            source_file = source_detail.get("relative_path")
            script_reference_details = source_detail.get("script_reference_details", [])
            if isinstance(script_reference_details, list) and script_reference_details:
                for reference_detail in script_reference_details:
                    if not isinstance(reference_detail, dict) or not isinstance(reference_detail.get("reference"), str):
                        continue
                    detail = {
                        "reference": reference_detail["reference"],
                        "source": "source_code",
                    }
                    for key in ("module", "symbol"):
                        if isinstance(reference_detail.get(key), str):
                            detail[key] = reference_detail[key]
                    if isinstance(source_file, str):
                        detail["file"] = source_file
                    _append_script_reference_detail(details, seen, detail)
                continue
            script_references = source_detail.get("script_references", [])
            if not isinstance(script_references, list):
                continue
            for reference in script_references:
                if not isinstance(reference, str):
                    continue
                module, symbol = _script_reference_parts(reference)
                detail = {
                    "reference": reference,
                    "source": "source_code",
                    "module": module,
                    "symbol": symbol,
                }
                if isinstance(source_file, str):
                    detail["file"] = source_file
                _append_script_reference_detail(details, seen, detail)
    return details


def _append_script_reference_detail(
    details: list[dict[str, str]],
    seen: set[tuple[str, str, str, str, str]],
    detail: dict[str, str],
) -> None:
    module = detail.get("module", "")
    symbol = detail.get("symbol", "")
    domain = _script_reference_domain(module, symbol)
    if domain:
        detail["domain"] = domain
    key = (
        detail.get("reference", ""),
        detail.get("source", ""),
        detail.get("file", ""),
        detail.get("section", ""),
        detail.get("key", ""),
    )
    if key in seen:
        return
    seen.add(key)
    details.append(detail)


def _script_reference_parts(reference: str) -> tuple[str, str]:
    match = re.fullmatch(r"/Script/([A-Za-z0-9_]+)(?:\.([A-Za-z0-9_]+))?", reference)
    if not match:
        return "", ""
    return match.group(1), match.group(2) or ""


def _script_reference_domain(module: str, symbol: str) -> str:
    text = f"{module}.{symbol}".lower().replace("_", "")
    if "niagara" in text:
        return "niagara"
    if "material" in text:
        return "material"
    if "skeletalmesh" in text:
        return "skeletal_mesh"
    if "staticmesh" in text:
        return "static_mesh"
    if "blueprint" in text:
        return "blueprint"
    if "texture" in text:
        return "texture"
    if "pcg" in text:
        return "pcg"
    if "audio" in text or "sound" in text:
        return "audio"
    return ""


def _content_asset_origin(relative_path: str) -> dict[str, str]:
    parts = relative_path.replace("\\", "/").split("/")
    if len(parts) >= 4 and parts[0] == "Plugins" and parts[2] == "Content":
        return {"content_source": "plugin", "plugin_name": parts[1]}
    if parts and parts[0] == "Content":
        return {"content_source": "project"}
    return {}


def _append_asset_detail(
    details: list[dict[str, str]],
    seen: set[tuple[str, str, str, str, str]],
    detail: dict[str, str],
) -> None:
    key = (
        detail.get("reference", ""),
        detail.get("source", ""),
        detail.get("file", ""),
        detail.get("section", ""),
        detail.get("key", ""),
    )
    if key in seen:
        return
    seen.add(key)
    details.append(detail)


def _document_tools(extraction: DocumentExtraction) -> list[str]:
    text, compact = _document_search_text(extraction)
    tools: list[str] = []
    if "houdini" in text or "sidefx" in text:
        tools.append("Houdini")
    if "niagara" in text:
        tools.append("Niagara")
    if "liquigen" in text:
        tools.append("LiquiGen")
    if "ue5" in compact or "unrealengine" in compact:
        tools.append("UE5")
    return _dedupe(tools)


def _document_technique_tags(extraction: DocumentExtraction, *, base_tag: str) -> list[str]:
    text, compact = _document_search_text(extraction)
    tags = [base_tag]
    if "houdini" in text or "sidefx" in text:
        tags.append("doc.houdini")
    if "niagara" in text:
        tags.append("ue.niagara")
    if "liquigen" in text:
        tags.append("project.liquigen")
    if "vertexanimationtexture" in compact or "vat" in compact or "vat" in _word_tokens(text):
        tags.append("fx.vertex_animation_texture")
    if "noise" in text or "curlnoise" in compact:
        tags.append("fx.noise_controls")
    if "waterattack" in compact or ("water" in text and "attack" in text):
        tags.append("fx.water_attack")
    if "material" in text:
        tags.append("ue.materials")
    return _dedupe(tags)


def _document_template_candidates(technique_tags: list[str]) -> list[str]:
    candidates: list[str] = []
    if "fx.vertex_animation_texture" in technique_tags:
        candidates.append("houdini.vertex_animation_texture")
    if "fx.noise_controls" in technique_tags:
        candidates.append("houdini.noise_controls")
    if "fx.water_attack" in technique_tags:
        candidates.append("niagara.water_attack")
    if "ue.niagara" in technique_tags:
        candidates.append("niagara.fx_system")
    if "ue.materials" in technique_tags:
        candidates.append("ue.material_lookdev")
    return _dedupe(candidates)


def _document_executable_confidence(extraction: DocumentExtraction) -> str:
    if extraction.kind == "pdf" and _pdf_has_parameter_table_signal(extraction.text):
        return "mid"
    return "low"


def _pdf_has_parameter_table_signal(text: str) -> bool:
    normalized = _searchable_text(text)
    has_header = ("parameter" in normalized and "value" in normalized) or ("参数" in text and "值" in text)
    if not has_header:
        return False
    rows = [
        line
        for line in text.splitlines()
        if line.strip() and not {"parameter", "value"}.issubset(set(_word_tokens(line)))
    ]
    return sum(1 for line in rows if _looks_like_parameter_table_row(line)) >= 2


def _looks_like_parameter_table_row(line: str) -> bool:
    normalized = _searchable_text(line)
    if re.search(r"\b[-+]?\d+(?:\.\d+)?\b", normalized):
        return True
    if re.search(r"\b[\w.-]+\.(?:exr|png|jpg|jpeg|tga|fbx|uasset|umap|usd)\b", normalized):
        return True
    if re.search(r"\b(?:true|false|on|off)\b", normalized):
        return True
    return False


def _document_search_text(extraction: DocumentExtraction) -> tuple[str, str]:
    text = _searchable_text(extraction.text)
    compact = re.sub(r"[\W_]+", "", text)
    return text, compact


def _searchable_text(value: str) -> str:
    return value.lower().replace("_", " ")


def _word_tokens(value: str) -> set[str]:
    return set(re.findall(r"[\w\u4e00-\u9fff]+", value.lower()))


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


def _ue_asset_type_counts(inspection: ProjectFileInspection) -> dict[str, int]:
    counts: dict[str, int] = {}
    for summary_key in ("ue_asset_type_summary", "config_asset_type_summary", "source_asset_type_summary"):
        summary = inspection.metadata.get(summary_key, {})
        if not isinstance(summary, dict):
            continue
        for key, value in summary.items():
            if isinstance(key, str) and isinstance(value, int):
                counts[key] = counts.get(key, 0) + value
    return counts


def _ue_script_domain_counts(inspection: ProjectFileInspection) -> dict[str, int]:
    counts: dict[str, int] = {}
    for summary_key in ("config_script_domain_summary", "source_script_domain_summary"):
        summary = inspection.metadata.get(summary_key, {})
        if not isinstance(summary, dict):
            continue
        for key, value in summary.items():
            if isinstance(key, str) and isinstance(value, int):
                counts[key] = counts.get(key, 0) + value
    return counts


def _asset_type_count(asset_types: dict[str, int], asset_type: str) -> int:
    return asset_types.get(asset_type, 0)


def _script_domain_count(script_domains: dict[str, int], domain: str) -> int:
    return script_domains.get(domain, 0)


def _has_any_asset_type(asset_types: dict[str, int], asset_type_names: set[str]) -> bool:
    return any(_asset_type_count(asset_types, asset_type) > 0 for asset_type in asset_type_names)


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
