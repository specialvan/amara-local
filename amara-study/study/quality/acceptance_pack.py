"""Generate the local Study SG1-SG9 acceptance evidence pack."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AcceptancePackResult:
    output: str
    sg_statuses: dict[str, str]
    evidence_files: list[str] = field(default_factory=list)
    evidence_issues: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def build_acceptance_pack(
    project_root: str | Path,
    output_path: str | Path,
    *,
    pytest_result: str = "not supplied",
    coverage_result: str = "not supplied",
) -> AcceptancePackResult:
    root = _repo_root(Path(project_root))
    output = Path(output_path)
    evidence = _load_evidence(root)
    sg_statuses = {
        "SG1": "partial",
        "SG2": "partial",
        "SG3": "deferred",
        "SG4": "deferred",
        "SG5": "not_yet_satisfied",
        "SG6": "lightweight_pass",
        "SG7": "lightweight_pass",
        "SG8": "lightweight_pass",
        "SG9": "lightweight_pass" if evidence["audit"].get("status") == "pass" else "partial",
    }
    markdown = _render_markdown(
        evidence,
        sg_statuses,
        pytest_result=pytest_result,
        coverage_result=coverage_result,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(markdown, encoding="utf-8")
    return AcceptancePackResult(
        output=str(output),
        sg_statuses=sg_statuses,
        evidence_files=[str(path) for path in evidence["paths"]],
        evidence_issues=list(evidence["issues"]),
    )


def _repo_root(path: Path) -> Path:
    if path.name == "study" and (path / "TASK-BACKLOG.md").exists():
        return path.parent
    return path


def _load_evidence(root: Path) -> dict[str, Any]:
    study_root = _study_root(root)
    lightweight = study_root / "outputs" / "lightweight"
    video_outputs = study_root / "outputs" / "video"
    json_paths = {
        "all_sources_summary": lightweight / "all_sources_summary.json",
        "amara_local_integration": lightweight / "amara_local_integration_evidence.json",
        "amara_local_all_sources_asset_query": lightweight / "amara_local_all_sources_asset_query.json",
        "ue_payload_query": lightweight / "g_liquigen_azielarts_payload_query.json",
        "ark_pdf_text": lightweight / "ark_pdf_text_layer_learning_evidence.json",
        "ark_pdf_template_query": lightweight / "ark_pdf_template_query_vat_houdini.json",
        "redefinefx_template_query": lightweight / "redefinefx_template_query_water_attack.json",
        "redefinefx_embedding_fallback_query": lightweight / "redefinefx_embedding_fallback_query.json",
        "ue_template_query": lightweight / "g_liquigen_template_query_material_lookdev.json",
        "ue_learning": lightweight / "g_liquigen_azielarts_uproject_learning_evidence.json",
        "ue_manifest": lightweight / "g_liquigen_azielarts_uproject_manifest.json",
        "houdini_best_effort": lightweight / "houdini_best_effort_inspection_evidence.json",
        "redefinefx_archive": lightweight / "redefinefx_archive_reports" / "summary.json",
        "moon_archive": lightweight / "moon_archive_reports" / "summary.json",
        "ark_archive": lightweight / "ark_archive_reports" / "summary.json",
        "all_sources_archive": lightweight / "all_sources_archive_reports" / "summary.json",
        "g_incremental_first": lightweight / "g_liquigen_incremental_summary_first.json",
        "g_incremental_second": lightweight / "g_liquigen_incremental_summary_second.json",
        "store_refresh": lightweight / "store_refresh_cards_summary.json",
        "video_v2_batch_summary": video_outputs / "phase_v2_batch_process_mixed_summary.json",
        "audit": study_root / "outputs" / "STUDY-audit.json",
    }
    text_paths = {
        "video_v2_batch_pack": video_outputs / "VIDEO-V2-batch-acceptance-pack.md",
    }
    evidence: dict[str, Any] = {}
    issues: list[str] = []
    for name, path in json_paths.items():
        payload, issue = _read_json_evidence(path, label=_evidence_label(root, path))
        evidence[name] = payload
        if issue:
            issues.append(issue)
    for name, path in text_paths.items():
        text, issue = _read_text_evidence(path, label=_evidence_label(root, path))
        evidence[name] = text
        if issue:
            issues.append(issue)
    evidence["paths"] = [*json_paths.values(), *text_paths.values()]
    evidence["issues"] = issues
    return evidence


def _render_markdown(
    evidence: dict[str, Any],
    sg_statuses: dict[str, str],
    *,
    pytest_result: str,
    coverage_result: str,
) -> str:
    summary = evidence["all_sources_summary"]
    amara = evidence["amara_local_integration"]
    amara_all_sources_asset_query = evidence["amara_local_all_sources_asset_query"]
    ue_payload_query = evidence["ue_payload_query"]
    pdf = evidence["ark_pdf_text"]
    ark_pdf_template_query = evidence["ark_pdf_template_query"]
    redefinefx_template_query = evidence["redefinefx_template_query"]
    redefinefx_embedding_fallback_query = evidence["redefinefx_embedding_fallback_query"]
    ue_template_query = evidence["ue_template_query"]
    ue_learning = evidence["ue_learning"]
    ue_manifest = evidence["ue_manifest"]
    houdini_best_effort = evidence["houdini_best_effort"]
    redefinefx = evidence["redefinefx_archive"]
    moon_archive = evidence["moon_archive"]
    ark_archive = evidence["ark_archive"]
    all_sources_archive = evidence["all_sources_archive"]
    inc_first = evidence["g_incremental_first"]
    inc_second = evidence["g_incremental_second"]
    store_refresh = evidence["store_refresh"]
    video_v2_batch_summary = evidence["video_v2_batch_summary"]
    video_v2_batch_pack = evidence["video_v2_batch_pack"]
    audit = evidence["audit"]

    total_files = _number(summary, "total_files")
    duplicates = _number(summary, "duplicates")
    by_kind = summary.get("by_kind", {}) if isinstance(summary, dict) else {}
    project_zips = _number(by_kind, "project_zip")
    videos = _number(by_kind, "video")
    pdf_count = _number(by_kind, "pdf")
    technique_card = _first_nested(amara, ["technique_query", "results", 0, "card_id"], "missing")
    payload_card = _first_nested(ue_payload_query, ["results", 0, "card_id"], "missing")
    payload_config_entries = _first_nested(
        ue_payload_query,
        ["results", 0, "project_graph", "metadata", "config_summary", "entries_count"],
        0,
    )
    payload_map_references = _first_nested(
        ue_payload_query,
        ["results", 0, "project_graph", "metadata", "map_references"],
        [],
        expected=list,
    )
    asset_path = _first_nested(amara, ["asset_query", "results", 0, "asset_path"], "missing")
    combined_asset_records = _number(amara_all_sources_asset_query, "records_total")
    combined_asset_query = _string(amara_all_sources_asset_query.get("query", "missing"))
    combined_asset_path = _first_nested(
        amara_all_sources_asset_query,
        ["results", 0, "asset_path"],
        "missing",
    )
    pdf_cards = len(pdf.get("pdfs_learned", [])) if isinstance(pdf, dict) and isinstance(pdf.get("pdfs_learned"), list) else 0
    template_card = _first_nested(redefinefx_template_query, ["results", 0, "card_id"], "missing")
    template_candidates = _first_nested(
        redefinefx_template_query,
        ["results", 0, "maps_to_templates"],
        [],
        expected=list,
    )
    doc_template_card = _first_nested(ark_pdf_template_query, ["results", 0, "card_id"], "missing")
    doc_template_candidates = _first_nested(
        ark_pdf_template_query,
        ["results", 0, "maps_to_templates"],
        [],
        expected=list,
    )
    doc_template_tools = _first_nested(ark_pdf_template_query, ["results", 0, "tools"], [], expected=list)
    ue_template_card = _first_nested(ue_template_query, ["results", 0, "card_id"], "missing")
    ue_template_candidates = _first_nested(
        ue_template_query,
        ["results", 0, "maps_to_templates"],
        [],
        expected=list,
    )
    ue_template_assets = _first_nested(ue_template_query, ["results", 0, "assets"], [], expected=list)
    embedding_fallback_card = _first_nested(redefinefx_embedding_fallback_query, ["results", 0, "card_id"], "missing")
    embedding_fallback_fields = _first_nested(
        redefinefx_embedding_fallback_query,
        ["results", 0, "matched_fields"],
        [],
        expected=list,
    )
    template_embedding_refs = [
        value
        for value in [
            _first_nested(redefinefx_template_query, ["results", 0, "embedding_ref"], ""),
            _first_nested(ark_pdf_template_query, ["results", 0, "embedding_ref"], ""),
            _first_nested(ue_template_query, ["results", 0, "embedding_ref"], ""),
        ]
        if value
    ]
    ue_card = _string(ue_learning.get("card_id", "missing")) if isinstance(ue_learning, dict) else "missing"
    ue_metadata = _first_nested(ue_manifest, ["metadata"], {}, expected=dict)
    if not ue_metadata:
        ue_metadata = _first_nested(ue_learning, ["inspection", "metadata"], {}, expected=dict)
    ue_assets = _number(ue_metadata, "ue_assets_count")
    if ue_assets == 0 and isinstance(ue_metadata.get("ue_assets"), list):
        ue_assets = len(ue_metadata["ue_assets"])
    ue_asset_type_summary = _format_count_map(ue_metadata.get("ue_asset_type_summary", {}))
    plugins = ", ".join(str(item) for item in ue_metadata.get("plugins_enabled", [])) if isinstance(ue_metadata, dict) else ""
    config_summary = ue_metadata.get("config_summary", {}) if isinstance(ue_metadata, dict) else {}
    config_entries = _number(config_summary, "entries_count")
    config_truncated = bool(config_summary.get("entries_truncated")) if isinstance(config_summary, dict) else False
    map_references = ue_metadata.get("map_references", []) if isinstance(ue_metadata, dict) else []
    map_reference_count = len(map_references) if isinstance(map_references, list) else 0
    houdini_summary = _houdini_best_effort_summary(houdini_best_effort)
    blockers_detail = _audit_detail(audit, "blocker_reports_complete")
    sensitive_detail = _audit_detail(audit, "sensitive_evidence_redacted")
    video_v2_status = _string(video_v2_batch_summary.get("status", "missing")) if isinstance(video_v2_batch_summary, dict) else "missing"
    video_v2_jobs_total = _number(video_v2_batch_summary, "jobs_total")
    video_v2_jobs_selected = _number(video_v2_batch_summary, "jobs_selected")
    video_v2_status_counts = _format_count_map(video_v2_batch_summary.get("status_counts", {}) if isinstance(video_v2_batch_summary, dict) else {})
    video_v2_cost = video_v2_batch_summary.get("cost", {}) if isinstance(video_v2_batch_summary, dict) else {}
    video_v2_bvsg = _extract_bvsg_statuses(video_v2_batch_pack)

    lines = [
        "# Study Acceptance Pack",
        "",
        f"- generated: {date.today().isoformat()}",
        "- scope: lightweight engineering files, text-layer documents, existing subtitles, asset catalogs, local retrieval, incremental ingest, quality/IP audit",
        "- explicit deferral: no Whisper/video transcription, no frame sampling, no OCR, no VLM",
        "- overall status: partial evidence pack, not a final SG1-SG9 pass",
        "",
        "## Verification Snapshot",
        "",
        f"- `python -m pytest -q`: {pytest_result}",
        f"- coverage command: {coverage_result}",
        f"- `study audit`: {audit.get('status', 'missing') if isinstance(audit, dict) else 'missing'}",
        f"- blocker audit: {blockers_detail}",
        "",
        "## Evidence Health",
        "",
        *_render_evidence_issues(evidence.get("issues", [])),
        "",
        "## SG1 Inventory",
        "",
        f"Status: {sg_statuses['SG1']}.",
        "",
        "Evidence:",
        f"- `all_sources_summary.json`: {total_files} files; {duplicates} duplicates; {project_zips} project_zip; {pdf_count} pdf; {videos} video.",
        "- `all_sources_queue.json`: lightweight queue excludes video/audio by default.",
        "- `houdini_duplicate_layout_report.json`: duplicate layout evidence is relative path, extension, and size, not full heavy-media hashing.",
        "",
        "Remaining:",
        "- Full SG1 still needs a separately approved heavy-media hashing strategy.",
        "",
        "## SG2 Project Parsing",
        "",
        f"Status: {sg_statuses['SG2']}.",
        "",
        "Evidence:",
        f"- RedefineFX archives: {_number(redefinefx, 'archives_done')}/{_number(redefinefx, 'archives_total')} done; {_number(redefinefx, 'cards_written')} cards; {_number(redefinefx, 'assets_cataloged')} assets.",
        f"- Moon lightweight archives: {_number(moon_archive, 'archives_done')}/{_number(moon_archive, 'archives_total')} done; {_number(moon_archive, 'archives_blocked')} blocked; {_number(moon_archive, 'cards_written')} cards; {_number(moon_archive, 'assets_cataloged')} assets.",
        f"- Ark lightweight archives: {_number(ark_archive, 'archives_done')}/{_number(ark_archive, 'archives_total')} done; {_number(ark_archive, 'archives_blocked')} blocked; {_number(ark_archive, 'cards_written')} cards; {_number(ark_archive, 'assets_cataloged')} assets.",
        f"- All-source lightweight archives: {_number(all_sources_archive, 'archives_done')}/{_number(all_sources_archive, 'archives_total')} done; {_number(all_sources_archive, 'archives_blocked')} blocked; {_number(all_sources_archive, 'cards_written')} cards; {_number(all_sources_archive, 'assets_cataloged')} assets.",
        f"- UE manifest card: `{ue_card}`; plugins: {plugins or 'missing'}; UE asset filenames sampled/count: {ue_assets}.",
        f"- UE asset type summary: {ue_asset_type_summary}.",
        f"- UE config entries: {config_entries}; truncated: {str(config_truncated).lower()}; map references: {map_reference_count}.",
        f"- Houdini best-effort inspection: {houdini_summary}.",
        "",
        "Remaining:",
        "- Houdini `.hip/.hiplc` node graph export remains blocked without hython; best-effort strings are low-confidence hints only.",
        "- Full UE asset registry/Niagara/material detail still needs headless UE/MCP or approved live bridge.",
        "",
        "## SG3 Transcription",
        "",
        "Status: deferred by user instruction.",
        "",
        "Evidence:",
        "- Existing subtitle reuse path has been validated on `.srt` evidence.",
        "- No Whisper/video transcription evidence is claimed.",
        "",
        "## SG4 OCR",
        "",
        "Status: deferred by user instruction.",
        "",
        "Evidence:",
        "- No OCR evidence is claimed.",
        "- Text-layer PDF extraction is separate from OCR.",
        "",
        "## SG5 Multimodal Card",
        "",
        "Status: not yet satisfied.",
        "",
        "Evidence:",
        f"- Existing lightweight PDF/document evidence includes {pdf_cards} learned PDF card(s).",
        f"- Template candidate query hit: `{template_card}` -> {_format_code_list(template_candidates)}.",
        f"- Document template candidate query hit: `{doc_template_card}` -> {_format_code_list(doc_template_candidates)}; tools: {_format_code_list(doc_template_tools)}.",
        f"- UE template candidate query hit: `{ue_template_card}` -> {_format_code_list(ue_template_candidates)}; payload assets: {len(ue_template_assets)}.",
        f"- Local embedding refs: {_format_code_list(template_embedding_refs)}.",
        "- Existing cards are not full narration/OCR/VLM timeline-aligned multimodal cards.",
        "",
        "## SG6 Asset Feed",
        "",
        f"Status: {sg_statuses['SG6']}.",
        "",
        "Evidence:",
        f"- amara_local asset query hit: `{asset_path}`.",
        f"- Combined asset catalog query: {combined_asset_records} records; `{combined_asset_query}` -> `{combined_asset_path}`.",
        "",
        "## SG7 Retrieval API",
        "",
        f"Status: {sg_statuses['SG7']}.",
        "",
        "Evidence:",
        f"- amara_local technique query hit: `{technique_card}`.",
        f"- amara_local payload query hit: `{payload_card}`; payload config entries: {payload_config_entries}; payload map references: {len(payload_map_references)}.",
        f"- Local embedding fallback query hit: `{embedding_fallback_card}`; matched fields: {_format_code_list(embedding_fallback_fields)}.",
        "- PDF retrieval evidence includes fragmented text matching such as `VAT Houdini`.",
        "",
        "## SG8 Incremental Learning",
        "",
        f"Status: {sg_statuses['SG8']}.",
        "",
        "Evidence:",
        f"- G-drive first run: new_items={_number(inc_first, 'new_items')}, cards_written={_number(inc_first, 'cards_written')}, archives_done={_number(inc_first, 'archives_done')}.",
        f"- G-drive second run: new_items={_number(inc_second, 'new_items')}, skipped_existing={_number(inc_second, 'skipped_existing')}.",
        f"- Derived card refresh: refreshed={_number(store_refresh, 'cards_refreshed')}/{_number(store_refresh, 'cards_total')}, skipped={_number(store_refresh, 'cards_skipped')}.",
        "",
        "## SG9 Quality/IP",
        "",
        f"Status: {sg_statuses['SG9']}.",
        "",
        "Evidence:",
        "- `study audit` checks local-first, external API disabled, VLM disabled, runtime paths, gitignore runtime/IP protection, source dirs, expected evidence, and blocker reports.",
        f"- Blocker report completeness: {blockers_detail}",
        f"- Sensitive evidence redaction: {sensitive_detail}",
        "",
        "## Video Phase V2 Batch Evidence",
        "",
        f"- Batch status: {video_v2_status}; jobs selected: {video_v2_jobs_selected}/{video_v2_jobs_total}; counts: {video_v2_status_counts}.",
        f"- Batch cost: video_minutes={_cost_value(video_v2_cost, 'video_minutes')}, ocr_entries={_cost_value(video_v2_cost, 'ocr_entries')}, vlm_calls={_cost_value(video_v2_cost, 'vlm_calls')}.",
        f"- BVSG pack: {_format_bvsg_statuses(video_v2_bvsg)}.",
        "- This remains fixture/authorized-evidence scope unless the user explicitly authorizes real-course clips.",
        "",
        "## Current Deferrals",
        "",
        "- Video transcription remains deferred.",
        "- Frame sampling, OCR, and VLM remain deferred.",
        "- `.hip/.hiplc` parsing writes blockers when hython is unavailable.",
        "- Heavy-media full hashing remains deferred.",
        "",
    ]
    return "\n".join(lines)


def _read_json_evidence(path: Path, *, label: str) -> tuple[dict[str, Any], str | None]:
    if not path.exists():
        return {}, f"missing: {label}"
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        return {}, f"empty: {label}"
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return {}, f"invalid_json: {label}: {exc.msg}"
    if not isinstance(payload, dict):
        return {}, f"non_object: {label}"
    return payload, None


def _read_text_evidence(path: Path, *, label: str) -> tuple[str, str | None]:
    if not path.exists():
        return "", f"missing: {label}"
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if not text.strip():
        return "", f"empty: {label}"
    return text, None


def _evidence_label(root: Path, path: Path) -> str:
    study_root = _study_root(root)
    for base in [study_root / "outputs" / "lightweight", study_root / "outputs"]:
        try:
            return path.relative_to(base).as_posix()
        except ValueError:
            continue
    return path.name


def _study_root(root: Path) -> Path:
    packaged_study_root = root / "amara-study" / "study"
    if packaged_study_root.exists():
        return packaged_study_root
    return root / "study"


def _render_evidence_issues(issues: Any) -> list[str]:
    if not isinstance(issues, list) or not issues:
        return ["- No missing, empty, invalid, or non-object required evidence files detected."]
    lines: list[str] = []
    for issue in issues:
        status, label = _split_evidence_issue(str(issue))
        lines.append(f"- `{status}`: `{label}`")
    return lines


def _split_evidence_issue(issue: str) -> tuple[str, str]:
    parts = issue.split(":", 2)
    if len(parts) < 2:
        return "issue", issue
    return parts[0].strip(), parts[1].strip()


def _number(payload: Any, key: str) -> int:
    if not isinstance(payload, dict):
        return 0
    value = payload.get(key, 0)
    return int(value) if isinstance(value, int | float) else 0


def _format_code_list(values: list[Any]) -> str:
    if not values:
        return "`missing`"
    return ", ".join(f"`{_string(value)}`" for value in values)


def _format_count_map(value: Any) -> str:
    if not isinstance(value, dict) or not value:
        return "missing"
    pairs: list[str] = []
    for key in sorted(value):
        count = value[key]
        if isinstance(key, str) and isinstance(count, int | float):
            pairs.append(f"{key}={int(count)}")
    return ", ".join(pairs) if pairs else "missing"


def _extract_bvsg_statuses(markdown: Any) -> dict[str, str]:
    if not isinstance(markdown, str):
        return {}
    statuses: dict[str, str] = {}
    for match in re.finditer(r"\|\s*`(BVSG\d+)`\s*\|\s*`([^`]+)`\s*\|", markdown):
        statuses[match.group(1)] = match.group(2)
    return statuses


def _format_bvsg_statuses(statuses: dict[str, str]) -> str:
    if not statuses:
        return "missing"
    return "; ".join(f"{key}={statuses[key]}" for key in sorted(statuses))


def _cost_value(cost: Any, key: str) -> str:
    if not isinstance(cost, dict):
        return "0"
    return str(cost.get(key, 0))


def _houdini_best_effort_summary(payload: Any) -> str:
    if not isinstance(payload, dict):
        return "missing"
    inspections = payload.get("inspections", [])
    first = inspections[0] if isinstance(inspections, list) and inspections and isinstance(inspections[0], dict) else {}
    return (
        f"discovered={_number(payload, 'files_discovered')}, "
        f"sampled={_number(payload, 'files_sampled')}, "
        f"first_status={_string(first.get('status', 'missing'))}, "
        f"hython={_houdini_hython_status(first)}, "
        f"trusted_graph={_string(first.get('trusted_node_graph_available', 'missing'))}, "
        f"best_effort_confidence={_string(first.get('best_effort_confidence', first.get('inspection_confidence', 'missing')))}, "
        f"strings={_number(first, 'best_effort_strings_count')}"
    )


def _houdini_hython_status(inspection: dict[str, Any]) -> str:
    hython_status = inspection.get("hython_status")
    if isinstance(hython_status, str) and hython_status:
        return hython_status
    if "hython_available" in inspection:
        return "available" if bool(inspection.get("hython_available")) else "unavailable"
    return "missing"


def _string(value: Any) -> str:
    return value if isinstance(value, str) else str(value)


def _first_nested(payload: Any, path: list[str | int], default: Any, *, expected: type | None = None) -> Any:
    value = payload
    for part in path:
        if isinstance(part, int):
            if not isinstance(value, list) or len(value) <= part:
                return default
            value = value[part]
        else:
            if not isinstance(value, dict) or part not in value:
                return default
            value = value[part]
    if expected is not None and not isinstance(value, expected):
        return default
    return value


def _audit_detail(audit: Any, name: str) -> str:
    if not isinstance(audit, dict):
        return "missing"
    checks = audit.get("checks", [])
    if not isinstance(checks, list):
        return "missing"
    for check in checks:
        if isinstance(check, dict) and check.get("name") == name:
            return str(check.get("detail", "missing"))
    return "missing"
