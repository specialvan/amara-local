"""Generate the local Study SG1-SG9 acceptance evidence pack."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from study.quality.audit_evidence import (
    audit_evidence_issues,
    existing_required_audit_evidence_paths,
    known_evidence_refs,
)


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
    audit_passed = evidence["audit"].get("status") == "pass"
    evidence_complete = not evidence["issues"]
    sg_statuses = {
        "SG1": "partial",
        "SG2": "partial",
        "SG3": "deferred",
        "SG4": "deferred",
        "SG5": "not_yet_satisfied",
        "SG6": "lightweight_pass",
        "SG7": "lightweight_pass",
        "SG8": "lightweight_pass",
        "SG9": "lightweight_pass" if audit_passed and evidence_complete else "partial",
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
        "all_sources_queue": lightweight / "all_sources_queue.json",
        "houdini_duplicate_layout": lightweight / "houdini_duplicate_layout_report.json",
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
        "store_stats": lightweight / "store_stats_summary.json",
        "typed_asset_query": lightweight / "typed_asset_details_query.json",
        "script_reference_query": lightweight / "g_liquigen_script_reference_details_query.json",
        "plugin_asset_query_fixture": lightweight / "plugin_asset_details_query_fixture.json",
        "video_v2_batch_summary": video_outputs / "phase_v2_batch_process_mixed_summary.json",
        "audit": study_root / "outputs" / "STUDY-audit.json",
    }
    text_paths = {
        "video_v2_batch_pack": video_outputs / "VIDEO-V2-batch-acceptance-pack.md",
    }
    evidence: dict[str, Any] = {}
    issues: list[str] = []
    for name, path in json_paths.items():
        expected_type = list if name == "all_sources_queue" else dict
        payload, issue = _read_json_evidence(path, label=_evidence_label(root, path), expected=expected_type)
        evidence[name] = payload
        if issue:
            issues.append(issue)
    for name, path in text_paths.items():
        text, issue = _read_text_evidence(path, label=_evidence_label(root, path))
        evidence[name] = text
        if issue:
            issues.append(issue)
    paths = [
        *json_paths.values(),
        *text_paths.values(),
        *existing_required_audit_evidence_paths(root, evidence["audit"]),
    ]
    issues.extend(audit_evidence_issues(evidence["audit"], known_paths=known_evidence_refs(root, paths)))
    evidence["paths"] = paths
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
    all_sources_queue = evidence["all_sources_queue"]
    houdini_duplicate_layout = evidence["houdini_duplicate_layout"]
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
    store_stats = evidence["store_stats"]
    typed_asset_query = evidence["typed_asset_query"]
    script_reference_query = evidence["script_reference_query"]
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
    asset_detail_sources = _format_count_map(store_stats.get("by_asset_detail_source", {}) if isinstance(store_stats, dict) else {})
    asset_detail_content_sources = _format_count_map(
        store_stats.get("by_asset_detail_content_source", {}) if isinstance(store_stats, dict) else {}
    )
    asset_detail_plugin_names = _format_count_map(
        store_stats.get("by_asset_detail_plugin_name", {}) if isinstance(store_stats, dict) else {}
    )
    if asset_detail_plugin_names == "missing":
        asset_detail_plugin_names = "none"
    asset_detail_types = _format_count_map(
        store_stats.get("by_asset_detail_inferred_type", {}) if isinstance(store_stats, dict) else {}
    )
    embedding_ref_providers = _format_count_map(
        store_stats.get("by_embedding_ref_provider", {}) if isinstance(store_stats, dict) else {}
    )
    persisted_embedding_ref_providers = _format_count_map(
        store_stats.get("by_persisted_embedding_ref_provider", {}) if isinstance(store_stats, dict) else {}
    )
    ue_card = _string(ue_learning.get("card_id", "missing")) if isinstance(ue_learning, dict) else "missing"
    ue_metadata = _first_nested(ue_manifest, ["metadata"], {}, expected=dict)
    if not ue_metadata:
        ue_metadata = _first_nested(ue_learning, ["inspection", "metadata"], {}, expected=dict)
    ue_assets = _number(ue_metadata, "ue_assets_count")
    if ue_assets == 0 and isinstance(ue_metadata.get("ue_assets"), list):
        ue_assets = len(ue_metadata["ue_assets"])
    ue_asset_type_summary = _format_count_map(ue_metadata.get("ue_asset_type_summary", {}))
    ue_asset_content_sources = _format_count_map(ue_metadata.get("ue_asset_content_source_summary", {}))
    ue_asset_plugin_names = _format_count_map(ue_metadata.get("ue_asset_plugin_name_summary", {}))
    if ue_asset_plugin_names == "missing":
        ue_asset_plugin_names = "none"
    plugins = ", ".join(str(item) for item in ue_metadata.get("plugins_enabled", [])) if isinstance(ue_metadata, dict) else ""
    config_summary = ue_metadata.get("config_summary", {}) if isinstance(ue_metadata, dict) else {}
    config_entries = _number(config_summary, "entries_count")
    config_truncated = bool(config_summary.get("entries_truncated")) if isinstance(config_summary, dict) else False
    map_references = ue_metadata.get("map_references", []) if isinstance(ue_metadata, dict) else []
    map_reference_count = len(map_references) if isinstance(map_references, list) else 0
    houdini_summary = _houdini_best_effort_summary(houdini_best_effort)
    local_first_detail = _audit_detail(audit, "local_first_enabled")
    external_api_detail = _audit_detail(audit, "external_api_disabled")
    vlm_detail = _audit_detail(audit, "vlm_disabled")
    optional_dependency_detail = _audit_detail(audit, "optional_dependency_boundaries")
    runtime_paths_detail = _audit_detail(audit, "runtime_paths_under_study")
    gitignore_detail = _audit_detail(audit, "gitignore_runtime_ip_patterns")
    source_dirs_detail = _audit_detail(audit, "source_dirs_readable")
    blockers_detail = _audit_detail(audit, "blocker_reports_complete")
    queue_scope_detail = _audit_detail(audit, "all_sources_queue_lightweight_scope")
    queue_integrity_detail = _audit_detail(audit, "all_sources_queue_integrity")
    queue_summary_detail = _audit_detail(audit, "all_sources_queue_summary_consistent")
    archive_summary_detail = _audit_detail(audit, "all_sources_archive_summary_consistent")
    archive_rollup_detail = _audit_detail(audit, "all_sources_archive_reports_rollup_consistent")
    archive_blocker_current_detail = _audit_detail(audit, "archive_blocker_reports_current")
    combined_asset_query_detail = _audit_detail(audit, "combined_asset_catalog_query_consistent")
    expected_evidence_detail = _audit_detail(audit, "expected_evidence_present")
    sensitive_detail = _audit_detail(audit, "sensitive_evidence_redacted")
    incremental_detail = _audit_detail(audit, "incremental_summary_pair_consistent")
    refresh_detail = _audit_detail(audit, "store_refresh_summary_consistent")
    store_stats_detail = _audit_detail(audit, "store_stats_observability_payload")
    typed_asset_compact_detail = _audit_detail(audit, "typed_asset_query_payload_compact")
    typed_asset_stats_detail = _audit_detail(audit, "typed_asset_query_matches_store_stats")
    script_reference_compact_detail = _audit_detail(audit, "script_reference_query_payload_compact")
    script_reference_stats_detail = _audit_detail(audit, "script_reference_query_matches_store_stats")
    ue_manifest_origin_detail = _audit_detail(audit, "ue_manifest_content_origin_summary")
    store_manifest_bound_detail = _audit_detail(audit, "store_content_origin_within_manifest")
    plugin_asset_fixture_detail = _audit_detail(audit, "plugin_asset_query_fixture_compact")
    video_v2_consistency_detail = _audit_detail(audit, "video_v2_batch_summary_consistent")
    video_v2_pack_detail = _audit_detail(audit, "video_v2_batch_acceptance_pack_complete")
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
        f"- Study package pytest: {pytest_result}",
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
        f"- `all_sources_queue.json`: {_queue_summary(all_sources_queue)}.",
        f"- Queue lightweight scope: {queue_scope_detail}",
        f"- Queue integrity: {queue_integrity_detail}",
        f"- Queue summary consistency: {queue_summary_detail}",
        f"- `houdini_duplicate_layout_report.json`: {_duplicate_layout_summary(houdini_duplicate_layout)}",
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
        f"- All-source archive summary consistency: {archive_summary_detail}",
        f"- All-source archive reports rollup: {archive_rollup_detail}",
        f"- Archive blocker freshness: {archive_blocker_current_detail}",
        f"- UE manifest card: `{ue_card}`; plugins: {plugins or 'missing'}; UE asset filenames sampled/count: {ue_assets}.",
        f"- UE asset type summary: {ue_asset_type_summary}.",
        f"- UE asset content origins: {ue_asset_content_sources}; plugin content: {ue_asset_plugin_names}.",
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
        (
            f"- Store typed asset details: total={_number(store_stats, 'asset_details_total')}; "
            f"sources: {asset_detail_sources}; content sources: {asset_detail_content_sources}; "
            f"plugin names: {asset_detail_plugin_names}; inferred types: {asset_detail_types}."
        ),
        f"- Embedding provider coverage: refs: {embedding_ref_providers}; persisted: {persisted_embedding_ref_providers}.",
        f"- Local embedding refs: {_format_code_list(template_embedding_refs)}.",
        "- Existing cards are not full narration/OCR/VLM timeline-aligned multimodal cards.",
        "",
        "## SG6 Asset Feed",
        "",
        f"Status: {sg_statuses['SG6']}.",
        "",
        "Evidence:",
        f"- amara_local asset query hit: `{asset_path}`.",
        f"- Combined asset catalog query: {combined_asset_records} path/hash records; "
        f"`{combined_asset_query}` -> `{combined_asset_path}`.",
        f"- Combined asset catalog consistency: {combined_asset_query_detail}",
        "",
        "## SG7 Retrieval API",
        "",
        f"Status: {sg_statuses['SG7']}.",
        "",
        "Evidence:",
        f"- amara_local technique query hit: `{technique_card}`.",
        f"- amara_local payload query hit: `{payload_card}`; payload config entries: {payload_config_entries}; payload map references: {len(payload_map_references)}.",
        f"- Typed asset payload query: {_typed_asset_query_summary(typed_asset_query)}.",
        f"- Script reference payload query: {_script_reference_query_summary(script_reference_query)}.",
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
        f"- Incremental pair consistency: {incremental_detail}",
        f"- Derived card refresh: refreshed={_number(store_refresh, 'cards_refreshed')}/{_number(store_refresh, 'cards_total')}, skipped={_number(store_refresh, 'cards_skipped')}.",
        f"- Refresh summary consistency: {refresh_detail}",
        "",
        "## SG9 Quality/IP",
        "",
        f"Status: {sg_statuses['SG9']}.",
        "",
        "Evidence:",
        "- `study audit` checks local-first, external API disabled, VLM disabled, optional heavy dependency boundaries, runtime paths, gitignore runtime/IP protection, source dirs, queue scope/integrity, all-source archive summary consistency, all-source archive report rollup consistency, archive blocker freshness, combined asset catalog query consistency, expected evidence, store refresh consistency, `.uproject` manifest content-origin summaries, store stats observability, store/manifest content-origin bounds, typed query compactness/stats match, script-reference query compactness/stats match, plugin asset fixture compactness, Video V2 batch evidence, and blocker reports.",
        f"- Local-first policy: {local_first_detail}",
        f"- External API policy: {external_api_detail}",
        f"- VLM policy: {vlm_detail}",
        f"- Optional dependency boundary: {optional_dependency_detail}",
        f"- Runtime path boundary: {runtime_paths_detail}",
        f"- Runtime/IP gitignore protection: {gitignore_detail}",
        f"- Source directory policy: {source_dirs_detail}",
        f"- Blocker report completeness: {blockers_detail}",
        f"- Queue lightweight scope: {queue_scope_detail}",
        f"- Queue integrity: {queue_integrity_detail}",
        f"- Queue summary consistency: {queue_summary_detail}",
        f"- All-source archive summary consistency: {archive_summary_detail}",
        f"- All-source archive reports rollup: {archive_rollup_detail}",
        f"- Archive blocker freshness: {archive_blocker_current_detail}",
        f"- Combined asset catalog consistency: {combined_asset_query_detail}",
        f"- Expected evidence health: {expected_evidence_detail}",
        f"- Sensitive evidence redaction: {sensitive_detail}",
        f"- Store stats observability: {store_stats_detail}",
        f"- Typed asset query compactness: {typed_asset_compact_detail}",
        f"- Typed asset stats match: {typed_asset_stats_detail}",
        f"- Script reference query compactness: {script_reference_compact_detail}",
        f"- Script reference stats match: {script_reference_stats_detail}",
        f"- UE manifest content origins: {ue_manifest_origin_detail}",
        f"- Store content-origin manifest bounds: {store_manifest_bound_detail}",
        f"- Plugin asset fixture compactness: {plugin_asset_fixture_detail}",
        "",
        "## Video Phase V2 Batch Evidence",
        "",
        f"- Batch status: {video_v2_status}; jobs selected: {video_v2_jobs_selected}/{video_v2_jobs_total}; counts: {video_v2_status_counts}.",
        f"- Video batch consistency: {video_v2_consistency_detail}",
        f"- BVSG pack audit: {video_v2_pack_detail}",
        f"- Batch cost: video_minutes={_cost_value(video_v2_cost, 'video_minutes')}, supplied_ocr_entries={_cost_value(video_v2_cost, 'ocr_entries')}, vlm_calls={_cost_value(video_v2_cost, 'vlm_calls')}.",
        "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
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


def _read_json_evidence(path: Path, *, label: str, expected: type = dict) -> tuple[Any, str | None]:
    if not path.exists():
        return _empty_json_value(expected), f"missing: {label}"
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        return _empty_json_value(expected), f"invalid_json: {label}: invalid UTF-8 at byte {exc.start}"
    if not text.strip():
        return _empty_json_value(expected), f"empty: {label}"
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return _empty_json_value(expected), f"invalid_json: {label}: {exc.msg}"
    if not isinstance(payload, expected):
        expected_name = "array" if expected is list else "object"
        return _empty_json_value(expected), f"non_{expected_name}: {label}"
    return payload, None


def _empty_json_value(expected: type) -> Any:
    return [] if expected is list else {}


def _read_text_evidence(path: Path, *, label: str) -> tuple[str, str | None]:
    if not path.exists():
        return "", f"missing: {label}"
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        return "", f"invalid_text: {label}: invalid UTF-8 at byte {exc.start}"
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
        return ["- No missing, empty, invalid, non-object, or audit health issues detected."]
    lines: list[str] = []
    for issue in issues:
        status, label = _split_evidence_issue(str(issue))
        lines.append(f"- `{status}`: `{label}`")
    return lines


def _split_evidence_issue(issue: str) -> tuple[str, str]:
    parts = issue.split(":", 1)
    if len(parts) != 2:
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


def _queue_summary(payload: Any) -> str:
    if not isinstance(payload, list):
        return "missing"
    by_kind: dict[str, int] = {}
    for item in payload:
        if not isinstance(item, dict):
            continue
        kind = item.get("kind")
        if isinstance(kind, str) and kind:
            by_kind[kind] = by_kind.get(kind, 0) + 1
    return f"{len(payload)} lightweight item(s); kinds: {_format_count_map(by_kind)}"


def _duplicate_layout_summary(payload: Any) -> str:
    if not isinstance(payload, dict) or not payload:
        return "missing."
    return (
        f"status={_string(payload.get('status', 'missing'))}; "
        f"evidence={_string(payload.get('evidence_level', 'missing'))}; "
        f"left/right/common={_number(payload, 'left_count')}/{_number(payload, 'right_count')}/"
        f"{_number(payload, 'common_count')}; "
        f"bytes={_number(payload, 'left_bytes')}/{_number(payload, 'right_bytes')}. "
        "This is relative-path/ext/size evidence, not full heavy-media hashing."
    )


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


def _typed_asset_query_summary(payload: Any) -> str:
    if not isinstance(payload, dict):
        return "`missing`"
    query = _string(payload.get("query", "missing"))
    result = _first_nested(payload, ["results", 0], {}, expected=dict)
    if not result:
        return f"`{query}` -> `missing`"
    details = result.get("asset_details", [])
    details_returned = len(details) if isinstance(details, list) else 0
    details_total = _number(result, "asset_details_total")
    if details_total == 0:
        details_total = details_returned
    filtered_total = _number(result, "asset_details_filtered_total")
    returned_summary = (
        f"{details_returned}/{filtered_total} filtered from {details_total}"
        if filtered_total
        else f"{details_returned}/{details_total}"
    )
    detail_summary = ""
    if isinstance(details, list) and details and isinstance(details[0], dict):
        detail_summary = _typed_asset_detail_summary(details[0])
    detail_clause = f"; first detail: {detail_summary}" if detail_summary else ""
    truncated = str(bool(result.get("asset_details_truncated"))).lower()
    return (
        f"`{query}` -> `{_string(result.get('card_id', 'missing'))}`; "
        f"asset details returned {returned_summary}{detail_clause}; truncated: {truncated}"
    )


def _script_reference_query_summary(payload: Any) -> str:
    if not isinstance(payload, dict):
        return "`missing`"
    query = _string(payload.get("query", "missing"))
    result = _first_nested(payload, ["results", 0], {}, expected=dict)
    if not result:
        return f"`{query}` -> `missing`"
    details = result.get("script_reference_details", [])
    details_returned = len(details) if isinstance(details, list) else 0
    detail_summary = ""
    if isinstance(details, list) and details and isinstance(details[0], dict):
        detail_summary = _script_reference_detail_summary(details[0])
    detail_clause = f"; first detail: {detail_summary}" if detail_summary else ""
    return (
        f"`{query}` -> `{_string(result.get('card_id', 'missing'))}`; "
        f"script references returned {details_returned}{detail_clause}"
    )


def _script_reference_detail_summary(detail: Any) -> str:
    reference = _string(detail.get("reference", "missing"))
    source = _string(detail.get("source", "missing"))
    module = _string(detail.get("module", "missing"))
    domain = detail.get("domain")
    source_label = f"{source}/{module}"
    if isinstance(domain, str) and domain:
        source_label = f"{source_label}/{domain}"
    return f"{source_label} `{reference}`"


def _typed_asset_detail_summary(detail: Any) -> str:
    reference = _string(detail.get("reference", "missing"))
    source = _string(detail.get("source", "missing"))
    inferred_type = _string(detail.get("inferred_type", "missing"))
    content_source = detail.get("content_source")
    plugin_name = detail.get("plugin_name")
    key = detail.get("key")
    key_prefix = f"`{key}` " if isinstance(key, str) and key else ""
    if source == "content" and isinstance(content_source, str) and content_source:
        source = f"{source}/{content_source}"
        if content_source == "plugin" and isinstance(plugin_name, str) and plugin_name:
            source = f"{source}:{plugin_name}"
    return f"{key_prefix}{source}/{inferred_type} `{reference}`"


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
