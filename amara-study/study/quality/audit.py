"""Local quality/IP audit for Study evidence and runtime safety."""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from study.config import StudySettings
from study.quality.optional_dependencies import scan_optional_dependency_boundaries

_HEAVY_TYPED_ASSET_RESULT_FIELDS = {"assets", "project_graph"}
_HEAVY_SCRIPT_REFERENCE_RESULT_FIELDS = {"assets", "asset_details", "project_graph"}
_HEAVY_ASSET_CATALOG_QUERY_RESULT_FIELDS = {"assets", "project_graph"}
_SCRIPT_REFERENCE_SOURCES = {"config", "source_code"}
_STORE_STATS_INT_FIELDS = {
    "cards_total",
    "asset_details_total",
    "cards_with_asset_details",
    "embedding_refs_total",
    "persisted_embeddings_total",
    "cards_missing_embedding_ref",
    "cards_missing_persisted_embedding",
}
_STORE_STATS_COUNT_MAP_FIELDS = {
    "by_source_kind",
    "by_executable_confidence",
    "by_review_status",
    "by_tool",
    "by_template",
    "by_asset_detail_source",
    "by_asset_detail_content_source",
    "by_asset_detail_plugin_name",
    "by_asset_detail_inferred_type",
    "by_embedding_ref_provider",
    "by_persisted_embedding_ref_provider",
}
_STORE_STATS_CARD_TOTAL_MAP_FIELDS = {
    "by_source_kind",
    "by_executable_confidence",
    "by_review_status",
}
_STORE_STATS_ASSET_DETAIL_TOTAL_MAP_FIELDS = {
    "by_asset_detail_source",
    "by_asset_detail_inferred_type",
}
_STORE_STATS_CONTENT_SOURCE_MAP_FIELDS = {"by_asset_detail_content_source"}
_STORE_STATS_PLUGIN_NAME_MAP_FIELDS = {"by_asset_detail_plugin_name"}
_STORE_STATS_EMBEDDING_REF_TOTAL_MAP_FIELDS = {"by_embedding_ref_provider"}
_STORE_STATS_PERSISTED_EMBEDDING_TOTAL_MAP_FIELDS = {"by_persisted_embedding_ref_provider"}
_STORE_STATS_SCRIPT_INT_FIELDS = {
    "script_reference_details_total",
    "cards_with_script_reference_details",
}
_STORE_STATS_SCRIPT_COUNT_MAP_FIELDS = {
    "by_script_reference_source",
    "by_script_reference_module",
    "by_script_reference_domain",
}
_STORE_STATS_FEEDBACK_INT_FIELDS = {
    "cards_with_feedback",
    "uses",
    "review_passes",
    "review_failures",
}
_STORE_REFRESH_INT_FIELDS = {
    "cards_total",
    "cards_refreshed",
    "cards_skipped",
    "cards_pruned",
}
_INCREMENTAL_SUMMARY_INT_FIELDS = {
    "scanned_files",
    "queue_count",
    "new_items",
    "skipped_existing",
    "cards_written",
    "assets_cataloged",
    "archives_done",
    "archives_blocked",
}
_ARCHIVE_SUMMARY_INT_FIELDS = {
    "archives_total",
    "archives_done",
    "archives_blocked",
    "cards_written",
    "assets_cataloged",
}
_VIDEO_V2_BATCH_INT_FIELDS = {
    "jobs_total",
    "jobs_selected",
    "max_jobs",
}
_VIDEO_V2_BATCH_COST_FIELDS = {
    "video_minutes",
    "frames_sampled",
    "ocr_entries",
    "vlm_calls",
}
_VIDEO_V2_REQUIRED_BVSG_GATES = tuple(f"BVSG{index}" for index in range(1, 8))
_LIGHTWEIGHT_QUEUE_ALLOWED_KINDS = {"asset", "doc", "pdf", "project_file", "project_zip"}
_LIGHTWEIGHT_QUEUE_REQUIRED_FIELDS = ("item_id", "kind", "content_hash")
@dataclass(frozen=True)
class AuditCheck:
    name: str
    status: str
    detail: str
    evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class QualityAuditReport:
    status: str
    checks: list[AuditCheck]
    project_root: str

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "project_root": self.project_root,
            "checks": [check.to_dict() for check in self.checks],
        }

    def to_markdown(self) -> str:
        lines = [
            "# Study Quality/IP Audit",
            "",
            f"- status: `{self.status}`",
            f"- project_root: `{self.project_root}`",
            "",
            "| Check | Status | Detail |",
            "| --- | --- | --- |",
        ]
        for check in self.checks:
            detail = check.detail.replace("|", "\\|").replace("\n", " ")
            lines.append(f"| `{check.name}` | `{check.status}` | {detail} |")
        return "\n".join(lines) + "\n"


def run_quality_audit(
    settings: StudySettings,
    *,
    expected_evidence: list[str | Path] | tuple[str | Path, ...] | None = None,
) -> QualityAuditReport:
    checks = [
        _check_bool("local_first_enabled", settings.local_first, "Study is configured local-first."),
        _check_bool("external_api_disabled", not settings.allow_external_api, "External API use is disabled."),
        _check_bool("vlm_disabled", not settings.enable_vlm, "VLM is disabled by default."),
        _check_optional_dependency_boundaries(settings.work_dir.parent),
        _check_runtime_paths(settings),
        _check_gitignore(settings.project_root, settings.work_dir.parent),
        _check_sources(settings),
        _check_blocker_reports(settings.outputs_dir / "blockers"),
        _check_sensitive_evidence_redacted(settings.outputs_dir),
        _check_all_sources_queue_scope(settings.outputs_dir / "lightweight" / "all_sources_queue.json"),
        _check_all_sources_queue_integrity(settings.outputs_dir / "lightweight" / "all_sources_queue.json"),
        _check_all_sources_queue_summary_consistency(
            settings.outputs_dir / "lightweight" / "all_sources_summary.json",
            settings.outputs_dir / "lightweight" / "all_sources_queue.json",
        ),
        _check_all_sources_archive_summary(
            settings.outputs_dir / "lightweight" / "all_sources_archive_reports" / "summary.json",
            settings,
        ),
        _check_all_sources_archive_reports_rollup(
            settings.outputs_dir / "lightweight" / "all_sources_archive_reports" / "summary.json",
            settings.outputs_dir / "lightweight" / "all_sources_archive_reports",
            settings,
        ),
        _check_archive_blocker_reports_current(
            settings.outputs_dir / "lightweight",
            settings.outputs_dir / "blockers",
            settings,
        ),
        _check_combined_asset_catalog_query(
            settings.outputs_dir / "lightweight" / "amara_local_all_sources_asset_query.json",
            settings,
        ),
        _check_incremental_summary_pair(
            settings.outputs_dir / "lightweight" / "g_liquigen_incremental_summary_first.json",
            settings.outputs_dir / "lightweight" / "g_liquigen_incremental_summary_second.json",
        ),
        _check_store_refresh_summary(settings.outputs_dir / "lightweight" / "store_refresh_cards_summary.json"),
        _check_store_stats_payload(settings.outputs_dir / "lightweight" / "store_stats_summary.json"),
        _check_typed_asset_query_payload(settings.outputs_dir / "lightweight" / "typed_asset_details_query.json"),
        _check_typed_asset_query_matches_store_stats(
            settings.outputs_dir / "lightweight" / "typed_asset_details_query.json",
            settings.outputs_dir / "lightweight" / "store_stats_summary.json",
        ),
        _check_script_reference_query_payload(
            settings.outputs_dir / "lightweight" / "g_liquigen_script_reference_details_query.json"
        ),
        _check_script_reference_query_matches_store_stats(
            settings.outputs_dir / "lightweight" / "g_liquigen_script_reference_details_query.json",
            settings.outputs_dir / "lightweight" / "store_stats_summary.json",
        ),
        _check_uproject_manifest_content_origin(
            settings.outputs_dir / "lightweight" / "g_liquigen_azielarts_uproject_manifest.json"
        ),
        _check_store_content_origin_within_manifest(
            settings.outputs_dir / "lightweight" / "store_stats_summary.json",
            settings.outputs_dir / "lightweight" / "g_liquigen_azielarts_uproject_manifest.json",
        ),
        _check_plugin_asset_query_fixture(
            settings.outputs_dir / "lightweight" / "plugin_asset_details_query_fixture.json"
        ),
        _check_video_v2_batch_summary(settings.outputs_dir / "video" / "phase_v2_batch_process_mixed_summary.json"),
        _check_video_v2_batch_acceptance_pack(
            settings.outputs_dir / "video" / "VIDEO-V2-batch-acceptance-pack.md",
            settings.outputs_dir / "video" / "phase_v2_batch_process_mixed_summary.json",
        ),
        _check_expected_evidence(expected_evidence or _default_expected_evidence(settings.project_root)),
    ]
    return QualityAuditReport(
        status=_overall_status(checks),
        checks=checks,
        project_root=str(settings.project_root),
    )


def _check_bool(name: str, passed: bool, pass_detail: str) -> AuditCheck:
    return AuditCheck(
        name=name,
        status="pass" if passed else "fail",
        detail=pass_detail if passed else f"{name} policy is not satisfied.",
    )


def _check_runtime_paths(settings: StudySettings) -> AuditCheck:
    study_root = settings.work_dir.parent.resolve()
    paths = [settings.work_dir, settings.outputs_dir, settings.store_dir]
    escaped = [str(path) for path in paths if not _is_relative_to(path.resolve(), study_root)]
    if escaped:
        return AuditCheck(
            name="runtime_paths_under_study",
            status="fail",
            detail=f"Runtime paths must stay under {study_root}: " + ", ".join(escaped),
            evidence=[str(path) for path in paths],
        )
    return AuditCheck(
        name="runtime_paths_under_study",
        status="pass",
        detail=f"Runtime paths stay under {study_root}.",
        evidence=[str(path) for path in paths],
    )


def _check_gitignore(project_root: Path, study_root: Path) -> AuditCheck:
    gitignore = project_root / ".gitignore"
    try:
        study_prefix = study_root.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        study_prefix = "study"
    required_patterns = {
        "outputs/",
        f"{study_prefix}/work/",
        f"{study_prefix}/store/*.sqlite",
        f"{study_prefix}/store/*.sqlite-*",
        f"{study_prefix}/cache/",
        f"{study_prefix}/frames/",
    }
    if not gitignore.exists():
        return AuditCheck(
            name="gitignore_runtime_ip_patterns",
            status="fail",
            detail=".gitignore is missing; runtime/IP-sensitive outputs are not protected.",
        )
    patterns = {
        line.strip()
        for line in gitignore.read_text(encoding="utf-8", errors="replace").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    missing = sorted(required_patterns - patterns)
    if missing:
        return AuditCheck(
            name="gitignore_runtime_ip_patterns",
            status="fail",
            detail="Missing runtime/IP gitignore patterns: " + ", ".join(missing),
            evidence=[str(gitignore)],
        )
    return AuditCheck(
        name="gitignore_runtime_ip_patterns",
        status="pass",
        detail="Runtime/IP-sensitive output patterns are ignored by git.",
        evidence=[str(gitignore)],
    )


def _check_sources(settings: StudySettings) -> AuditCheck:
    missing = [str(path) for path in settings.source_dirs if not path.exists()]
    unreadable = [str(path) for path in settings.source_dirs if path.exists() and not path.is_dir()]
    if unreadable:
        return AuditCheck(
            name="source_dirs_readable",
            status="fail",
            detail="Configured source paths are not directories: " + ", ".join(unreadable),
            evidence=[str(path) for path in settings.source_dirs],
        )
    if missing:
        return AuditCheck(
            name="source_dirs_readable",
            status="warn",
            detail="Some configured sources are missing in this environment: " + ", ".join(missing),
            evidence=[str(path) for path in settings.source_dirs],
        )
    return AuditCheck(
        name="source_dirs_readable",
        status="pass",
        detail="Configured source directories exist. Policy remains read-only/must_not_modify.",
        evidence=[str(path) for path in settings.source_dirs],
    )


def _check_optional_dependency_boundaries(study_root: Path) -> AuditCheck:
    scan = scan_optional_dependency_boundaries(study_root)
    if scan.issues:
        return AuditCheck(
            name="optional_dependency_boundaries",
            status="fail",
            detail="Heavy optional dependency boundary violation(s): " + "; ".join(scan.issues),
            evidence=[str(study_root)],
        )
    return AuditCheck(
        name="optional_dependency_boundaries",
        status="pass",
        detail=(
            f"{scan.checked_files} Python source file(s) checked; "
            "heavy optional static/dynamic imports are not loaded at module import time."
        ),
        evidence=[str(study_root)],
    )


def _relative_source_path(path: Path, study_root: Path) -> str:
    try:
        return path.relative_to(study_root).as_posix()
    except ValueError:
        return path.as_posix()


def _check_blocker_reports(blockers_dir: Path) -> AuditCheck:
    if not blockers_dir.exists():
        return AuditCheck(
            name="blocker_reports_complete",
            status="pass",
            detail="No blocker directory exists yet.",
            evidence=[str(blockers_dir)],
        )
    blocker_files = sorted(path for path in blockers_dir.glob("*.md") if path.name != ".gitkeep")
    if not blocker_files:
        return AuditCheck(
            name="blocker_reports_complete",
            status="pass",
            detail="No blocker reports found.",
            evidence=[str(blockers_dir)],
        )

    unhealthy: list[str] = []
    for blocker in blocker_files:
        issues = _blocker_report_issues(blocker)
        if issues:
            unhealthy.append(f"{blocker}: {'; '.join(issues)}")

    if unhealthy:
        return AuditCheck(
            name="blocker_reports_complete",
            status="fail",
            detail="Incomplete or invalid blocker report(s): " + "; ".join(unhealthy),
            evidence=[str(path) for path in blocker_files],
        )
    return AuditCheck(
        name="blocker_reports_complete",
        status="pass",
        detail=f"{len(blocker_files)} blocker report(s) include source, kind, content_hash, and reason.",
        evidence=[str(path) for path in blocker_files],
    )


def _blocker_report_issues(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [f"invalid_text: {path}: invalid UTF-8 at byte {exc.start}"]
    missing: list[str] = []
    required_markers = {
        "title": "# Blocker:",
        "source": "- source:",
        "kind": "- kind:",
        "content_hash": "- content_hash:",
        "reason_heading": "## Reason",
    }
    for field, marker in required_markers.items():
        if marker not in text:
            missing.append(field)
    if "## Reason" in text:
        reason = text.split("## Reason", 1)[1].strip()
        if not reason:
            missing.append("reason")
    else:
        missing.append("reason")
    if missing:
        return ["missing " + ", ".join(missing)]
    return []


def _check_sensitive_evidence_redacted(outputs_dir: Path) -> AuditCheck:
    if not outputs_dir.exists():
        return AuditCheck(
            name="sensitive_evidence_redacted",
            status="pass",
            detail="No outputs directory exists yet.",
            evidence=[str(outputs_dir)],
        )
    json_files = sorted(outputs_dir.rglob("*.json"))
    leaks: list[str] = []
    invalid_json: list[str] = []
    for path in json_files:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            invalid_json.append(f"invalid_json: {path}: invalid UTF-8 at byte {exc.start}")
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            invalid_json.append(f"invalid_json: {path}: {exc.msg}")
            continue
        for key_path in _unredacted_sensitive_paths(payload):
            leaks.append(f"{path}: {key_path}")
    if invalid_json or leaks:
        issues = [*invalid_json, *[f"unredacted_sensitive_value: {item}" for item in leaks]]
        return AuditCheck(
            name="sensitive_evidence_redacted",
            status="fail",
            detail="Sensitive evidence scan failed: " + "; ".join(issues),
            evidence=[str(path) for path in json_files],
        )
    return AuditCheck(
        name="sensitive_evidence_redacted",
        status="pass",
        detail=f"{len(json_files)} JSON evidence file(s) checked for sensitive value redaction.",
        evidence=[str(path) for path in json_files],
    )


def _unredacted_sensitive_paths(payload: object, *, path: str = "$") -> list[str]:
    leaks: list[str] = []
    if isinstance(payload, dict):
        if _is_sensitive_key_marker(payload.get("key")) and _is_unredacted_value(payload.get("value")):
            leaks.append(f"{path}.{payload.get('key')}")
        for key, value in payload.items():
            child_path = f"{path}.{key}"
            if _is_sensitive_key_marker(key) and _is_unredacted_value(value):
                leaks.append(child_path)
            leaks.extend(_unredacted_sensitive_paths(value, path=child_path))
    elif isinstance(payload, list):
        for index, item in enumerate(payload):
            leaks.extend(_unredacted_sensitive_paths(item, path=f"{path}[{index}]"))
    return leaks


def _is_sensitive_key_marker(value: object) -> bool:
    if not isinstance(value, str):
        return False
    normalized = value.lower().lstrip("+-")
    return any(term in normalized for term in ("token", "secret", "password", "credential", "api_key", "apikey"))


def _is_unredacted_value(value: object) -> bool:
    if value in (None, "", "<redacted>"):
        return False
    if isinstance(value, str) and value.strip() == "<redacted>":
        return False
    return True


def _check_expected_evidence(paths: list[str | Path] | tuple[str | Path, ...]) -> AuditCheck:
    expected = [Path(path) for path in paths]
    issues: list[str] = []
    for path in expected:
        issue = _expected_evidence_issue(path)
        if issue:
            issues.append(issue)
    if issues:
        return AuditCheck(
            name="expected_evidence_present",
            status="warn",
            detail="Some expected evidence artifacts are missing or unhealthy: " + "; ".join(issues),
            evidence=[str(path) for path in expected],
        )
    return AuditCheck(
        name="expected_evidence_present",
        status="pass",
        detail=f"{len(expected)} expected evidence artifact(s) are present and valid for their file types.",
        evidence=[str(path) for path in expected],
    )


def _expected_evidence_issue(path: Path) -> str | None:
    if not path.exists():
        return f"missing: {path}"
    if path.suffix.lower() in {".md", ".txt"}:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            return f"invalid_text: {path}: invalid UTF-8 at byte {exc.start}"
        if not text.strip():
            return f"empty: {path}"
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        return f"invalid_json: {path}: invalid UTF-8 at byte {exc.start}"
    if not text.strip():
        return f"empty: {path}"
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return f"invalid_json: {path}: {exc.msg}"
    expected_type = _expected_evidence_json_root_type(path)
    if not isinstance(payload, expected_type):
        expected_name = "array" if expected_type is list else "object"
        return f"non_{expected_name}: {path}"
    return None


def _expected_evidence_json_root_type(path: Path) -> type:
    if path.name == "all_sources_queue.json":
        return list
    return dict


def _format_count_map(value: dict[str, int]) -> str:
    if not value:
        return "missing"
    return ", ".join(f"{key}={value[key]}" for key in sorted(value))


def _format_preferred_count_map(value: dict[str, int], preferred_keys: list[str]) -> str:
    if not value:
        return "missing"
    keys = [key for key in preferred_keys if key in value]
    keys.extend(key for key in sorted(value) if key not in keys)
    return ", ".join(f"{key}={value[key]}" for key in keys)


def _check_all_sources_queue_scope(path: Path) -> AuditCheck:
    name = "all_sources_queue_lightweight_scope"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="All-source lightweight queue is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_array(path, "All-source lightweight queue")
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None
    by_kind: dict[str, int] = {}
    heavy_media_items: list[str] = []
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            heavy_media_items.append(f"index {index}: non-object item")
            continue
        kind = item.get("kind")
        if not isinstance(kind, str) or not kind:
            heavy_media_items.append(f"index {index}: missing kind")
            continue
        by_kind[kind] = by_kind.get(kind, 0) + 1
        if kind in {"audio", "video"}:
            item_id = item.get("item_id", f"index {index}")
            heavy_media_items.append(f"{item_id}: {kind}")
    if heavy_media_items:
        return AuditCheck(
            name=name,
            status="fail",
            detail="All-source lightweight queue must exclude default-deferred heavy media: "
            + ", ".join(str(item) for item in heavy_media_items),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=f"All-source lightweight queue excludes heavy media: {len(payload)} item(s); kinds: {_format_count_map(by_kind)}.",
        evidence=[str(path)],
    )


def _check_all_sources_queue_integrity(path: Path) -> AuditCheck:
    name = "all_sources_queue_integrity"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="All-source lightweight queue is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_array(path, "All-source lightweight queue")
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None

    issues: list[str] = []
    seen_item_ids: set[str] = set()
    by_kind: dict[str, int] = {}
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            issues.append(f"items[{index}] must be an object")
            continue
        for field_name in _LIGHTWEIGHT_QUEUE_REQUIRED_FIELDS:
            if not isinstance(item.get(field_name), str) or not item.get(field_name):
                issues.append(f"items[{index}].{field_name} must be a non-empty string")
        item_id = item.get("item_id")
        if isinstance(item_id, str) and item_id:
            if item_id in seen_item_ids:
                issues.append(f"duplicate item_id: {item_id}")
            else:
                seen_item_ids.add(item_id)
        kind = item.get("kind")
        if isinstance(kind, str) and kind:
            by_kind[kind] = by_kind.get(kind, 0) + 1
            if kind not in _LIGHTWEIGHT_QUEUE_ALLOWED_KINDS:
                issues.append(f"items[{index}].kind is unsupported: {kind}")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="All-source lightweight queue items must be well-formed: " + "; ".join(issues),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"All-source lightweight queue items are well-formed: {len(payload)} item(s); "
            f"unique item_id={len(seen_item_ids)}; kinds: {_format_count_map(by_kind)}."
        ),
        evidence=[str(path)],
    )


def _check_all_sources_queue_summary_consistency(summary_path: Path, queue_path: Path) -> AuditCheck:
    name = "all_sources_queue_summary_consistent"
    if not summary_path.exists() or not queue_path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="All-source summary or queue is not present; expected evidence handles required coverage.",
            evidence=[str(summary_path), str(queue_path)],
        )
    summary, summary_issue = _read_json_object(summary_path, "all_sources_summary")
    queue, queue_issue = _read_json_array(queue_path, "all_sources_queue")
    issues = [issue for issue in [summary_issue, queue_issue] if issue]
    if summary is not None and queue is not None:
        total_files = summary.get("total_files")
        by_kind = summary.get("by_kind")
        if not _is_non_negative_int(total_files):
            issues.append("summary.total_files must be a non-negative integer")
        if not isinstance(by_kind, dict):
            issues.append("summary.by_kind must be an object")
        elif not all(isinstance(key, str) and key and _is_non_negative_int(value) for key, value in by_kind.items()):
            issues.append("summary.by_kind must be a count map")
        else:
            queue_by_kind = _queue_kind_counts(queue, issues)
            for kind, count in sorted(queue_by_kind.items()):
                summary_count = int(by_kind.get(kind, 0))
                if count > summary_count:
                    issues.append(f"queue {kind}={count} exceeds summary {kind}={summary_count}")
            if _is_non_negative_int(total_files) and len(queue) > total_files:
                issues.append(f"queue item count {len(queue)} exceeds summary total_files {total_files}")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="All-source queue must be consistent with inventory summary: " + "; ".join(issues),
            evidence=[str(summary_path), str(queue_path)],
        )
    queue_by_kind = _queue_kind_counts(queue or [], [])
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"All-source queue is consistent with inventory summary: queue_items={len(queue or [])}/"
            f"{summary['total_files']}; queue kinds: {_format_count_map(queue_by_kind)}."
        ),
        evidence=[str(summary_path), str(queue_path)],
    )


def _read_json_array(path: Path, label: str) -> tuple[list[Any] | None, str | None]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        return None, f"{label} is invalid JSON: invalid UTF-8 at byte {exc.start}"
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, f"{label} is invalid JSON: {exc.msg}"
    if not isinstance(payload, list):
        return None, f"{label} must be a JSON array"
    return payload, None


def _queue_kind_counts(queue: list[Any], issues: list[str]) -> dict[str, int]:
    by_kind: dict[str, int] = {}
    for index, item in enumerate(queue):
        if not isinstance(item, dict):
            issues.append(f"queue[{index}] must be an object")
            continue
        kind = item.get("kind")
        if not isinstance(kind, str) or not kind:
            issues.append(f"queue[{index}].kind must be a non-empty string")
            continue
        by_kind[kind] = by_kind.get(kind, 0) + 1
    return by_kind


def _check_all_sources_archive_summary(path: Path, settings: StudySettings) -> AuditCheck:
    name = "all_sources_archive_summary_consistent"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="All-source archive summary is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_object(path, "All-source archive summary")
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None

    issues: list[str] = []
    for field in sorted(_ARCHIVE_SUMMARY_INT_FIELDS):
        _require_non_negative_int(payload, field, issues)
    blocker_paths = payload.get("blocker_paths")
    resolved_blockers: list[Path] = []
    if not isinstance(blocker_paths, list):
        issues.append("blocker_paths must be a list")
    else:
        for index, item in enumerate(blocker_paths):
            if not isinstance(item, str) or not item:
                issues.append(f"blocker_paths[{index}] must be a non-empty string")
                continue
            blocker_path = _resolve_study_output_reference(settings, item)
            if blocker_path is None or not _is_non_empty_file(blocker_path):
                issues.append(f"blocker_paths[{index}] does not resolve to a non-empty blocker report")
            else:
                resolved_blockers.append(blocker_path)

    archives_total = payload.get("archives_total")
    archives_done = payload.get("archives_done")
    archives_blocked = payload.get("archives_blocked")
    cards_written = payload.get("cards_written")
    if (
        _is_non_negative_int(archives_total)
        and _is_non_negative_int(archives_done)
        and _is_non_negative_int(archives_blocked)
        and archives_done + archives_blocked != archives_total
    ):
        issues.append("archives_done + archives_blocked must equal archives_total")
    if _is_non_negative_int(cards_written) and _is_non_negative_int(archives_done) and cards_written > archives_done:
        issues.append("cards_written cannot exceed archives_done")
    if (
        _is_non_negative_int(archives_blocked)
        and isinstance(blocker_paths, list)
        and len(resolved_blockers) < archives_blocked
    ):
        issues.append("resolved blocker report count cannot be less than archives_blocked")

    evidence = [str(path), *(str(item) for item in resolved_blockers)]
    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="All-source archive summary must be internally consistent: " + "; ".join(issues),
            evidence=evidence,
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            "All-source archive summary is consistent: "
            f"{archives_done}/{archives_total} done; {archives_blocked} blocked; "
            f"{cards_written} cards; {payload['assets_cataloged']} assets; "
            f"blocker reports={len(resolved_blockers)}."
        ),
        evidence=evidence,
    )


def _check_all_sources_archive_reports_rollup(summary_path: Path, reports_dir: Path, settings: StudySettings) -> AuditCheck:
    name = "all_sources_archive_reports_rollup_consistent"
    if not summary_path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="All-source archive summary is not present; expected evidence handles required coverage.",
            evidence=[str(summary_path), str(reports_dir)],
        )
    summary, issue = _read_json_object(summary_path, "All-source archive summary")
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(summary_path), str(reports_dir)],
        )
    assert summary is not None
    report_paths = sorted(reports_dir.glob("*.archive_report.json")) if reports_dir.exists() else []
    issues: list[str] = []
    if not reports_dir.exists():
        issues.append("all_sources_archive_reports directory must exist")

    reports_total = 0
    effective_done = 0
    cards_written = 0
    assets_cataloged = 0
    report_blocker_refs: list[str] = []
    resolved_report_blockers: list[Path] = []

    for report_path in report_paths:
        payload, report_issue = _read_json_object(report_path, f"All-source archive report {report_path.name}")
        if report_issue:
            issues.append(report_issue)
            continue
        assert payload is not None
        reports_total += 1
        item = payload.get("item")
        item_id = item.get("item_id") if isinstance(item, dict) else None
        if item_id != report_path.name.removesuffix(".archive_report.json"):
            issues.append(f"{report_path.name} item.item_id must match report filename")
        if not isinstance(item, dict) or item.get("kind") != "project_zip":
            issues.append(f"{report_path.name} item.kind must be project_zip")
        if not isinstance(item, dict) or not isinstance(item.get("content_hash"), str) or not item.get("content_hash"):
            issues.append(f"{report_path.name} item.content_hash must be a non-empty string")
        status = payload.get("status")
        if status not in {"done", "blocked"}:
            issues.append(f"{report_path.name} status must be done or blocked")
        card_ids = payload.get("card_ids")
        assets = payload.get("assets")
        blockers = payload.get("blockers")
        if not isinstance(card_ids, list):
            issues.append(f"{report_path.name} card_ids must be a list")
            card_ids = []
        if not isinstance(assets, list):
            issues.append(f"{report_path.name} assets must be a list")
            assets = []
        if not isinstance(blockers, list):
            issues.append(f"{report_path.name} blockers must be a list")
            blockers = []
        for index, card_id in enumerate(card_ids):
            if not isinstance(card_id, str) or not card_id:
                issues.append(f"{report_path.name} card_ids[{index}] must be a non-empty string")
        cards_written += len(card_ids)
        assets_cataloged += len(assets)
        if status == "done" and (card_ids or assets):
            effective_done += 1
        for index, blocker_ref in enumerate(blockers):
            if not isinstance(blocker_ref, str) or not blocker_ref:
                issues.append(f"{report_path.name} blockers[{index}] must be a non-empty string")
                continue
            report_blocker_refs.append(blocker_ref)
            blocker_path = _resolve_study_output_reference(settings, blocker_ref)
            if blocker_path is None or not _is_non_empty_file(blocker_path):
                issues.append(f"{report_path.name} blockers[{index}] does not resolve to a non-empty blocker report")
            else:
                resolved_report_blockers.append(blocker_path)

    effective_blocked = reports_total - effective_done
    _compare_rollup_int(summary, "archives_total", reports_total, issues)
    _compare_rollup_int(summary, "archives_done", effective_done, issues)
    _compare_rollup_int(summary, "archives_blocked", effective_blocked, issues)
    _compare_rollup_int(summary, "cards_written", cards_written, issues)
    _compare_rollup_int(summary, "assets_cataloged", assets_cataloged, issues)
    summary_blocker_paths = summary.get("blocker_paths")
    if not isinstance(summary_blocker_paths, list):
        issues.append("summary blocker_paths must be a list")
    else:
        summary_refs = [item for item in summary_blocker_paths if isinstance(item, str) and item]
        if len(summary_refs) != len(summary_blocker_paths):
            issues.append("summary blocker_paths must contain only non-empty strings")
        if Counter(_normalize_evidence_ref(item) for item in report_blocker_refs) != Counter(
            _normalize_evidence_ref(item) for item in summary_refs
        ):
            issues.append("report blocker refs do not match summary blocker_paths")

    evidence = [str(summary_path), str(reports_dir), *(str(item) for item in resolved_report_blockers)]
    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="All-source archive reports must roll up to summary: " + "; ".join(issues),
            evidence=evidence,
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            "All-source archive reports roll up to summary: "
            f"reports={reports_total}; effective_done={effective_done}; effective_blocked={effective_blocked}; "
            f"cards={cards_written}; assets={assets_cataloged}; blocker refs={len(report_blocker_refs)}."
        ),
        evidence=evidence,
    )


def _compare_rollup_int(summary: dict[str, Any], field: str, actual: int, issues: list[str]) -> None:
    expected = summary.get(field)
    if not _is_non_negative_int(expected):
        issues.append(f"summary {field} must be a non-negative integer")
    elif actual != expected:
        issues.append(f"rollup {field} {actual} != summary {field} {expected}")


def _normalize_evidence_ref(value: str) -> str:
    return value.replace("\\", "/").lstrip("./")


def _check_archive_blocker_reports_current(lightweight_dir: Path, blockers_dir: Path, settings: StudySettings) -> AuditCheck:
    name = "archive_blocker_reports_current"
    report_paths = sorted(
        path
        for path in lightweight_dir.rglob("*.archive_report.json")
        if path.parent.name.endswith("archive_reports") or path.parent.name.endswith("incremental_reports")
    )
    report_dirs = sorted({path.parent for path in report_paths})
    if not report_paths:
        return AuditCheck(
            name=name,
            status="pass",
            detail="No archive reports are present; expected evidence handles required coverage.",
            evidence=[str(lightweight_dir), str(blockers_dir)],
        )

    issues: list[str] = []
    current_reports_by_key: dict[tuple[str, str], list[Path]] = {}
    current_blockers_by_key: dict[tuple[str, str], set[Path]] = {}

    for report_path in report_paths:
        payload, issue = _read_json_object(report_path, f"Archive report {report_path.name}")
        if issue:
            issues.append(issue)
            continue
        assert payload is not None
        item = payload.get("item")
        if not isinstance(item, dict) or item.get("kind") != "project_zip":
            continue
        source = item.get("path") or payload.get("source_path")
        content_hash = item.get("content_hash")
        if not isinstance(source, str) or not isinstance(content_hash, str):
            continue
        key = (_normalize_source_ref(source), content_hash)
        current_reports_by_key.setdefault(key, []).append(report_path)
        current_blockers_by_key.setdefault(key, set())
        blockers = payload.get("blockers")
        if not isinstance(blockers, list):
            continue
        for blocker_ref in blockers:
            if not isinstance(blocker_ref, str) or not blocker_ref:
                continue
            blocker_path = _resolve_study_output_reference(settings, blocker_ref)
            if blocker_path is not None:
                current_blockers_by_key[key].add(blocker_path.resolve())

    blocker_files = sorted(blockers_dir.glob("*.md")) if blockers_dir.exists() else []
    for blocker_file in blocker_files:
        metadata, metadata_issue = _read_blocker_metadata(blocker_file)
        if metadata_issue:
            issues.append(metadata_issue)
            continue
        if metadata.get("kind") != "project_zip":
            continue
        source = metadata.get("source")
        content_hash = metadata.get("content_hash")
        if not source or not content_hash:
            continue
        key = (_normalize_source_ref(source), content_hash)
        matching_reports = current_reports_by_key.get(key)
        if not matching_reports:
            continue
        if blocker_file.resolve() not in current_blockers_by_key.get(key, set()):
            report_names = ", ".join(report.name for report in matching_reports)
            issues.append(f"{blocker_file.name} is stale for current archive report {report_names}")

    evidence = [str(lightweight_dir), str(blockers_dir), *(str(path) for path in report_paths), *(str(path) for path in blocker_files)]
    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Archive blocker reports must match current lightweight archive report directories: " + "; ".join(issues),
            evidence=evidence,
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            "Archive blocker reports match current lightweight archive report directories: "
            f"report_dirs={len(report_dirs)}; reports={len(report_paths)}; blocker_files={len(blocker_files)}."
        ),
        evidence=evidence,
    )


def _read_blocker_metadata(path: Path) -> tuple[dict[str, str], str | None]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return {}, f"invalid_text: {path}: invalid UTF-8 at byte {exc.start}"
    metadata: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("- "):
            continue
        key_value = line[2:].split(":", 1)
        if len(key_value) != 2:
            continue
        key = key_value[0].strip()
        value = key_value[1].strip().strip("`").strip()
        if key in {"source", "kind", "content_hash"}:
            metadata[key] = value
    return metadata, None


def _normalize_source_ref(value: str) -> str:
    return value.replace("\\", "/").casefold()


def _check_combined_asset_catalog_query(query_path: Path, settings: StudySettings) -> AuditCheck:
    name = "combined_asset_catalog_query_consistent"
    if not query_path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Combined asset catalog query is not present; expected evidence handles required coverage.",
            evidence=[str(query_path)],
        )
    query, query_issue = _read_json_object(query_path, "Combined asset catalog query")
    if query_issue:
        return AuditCheck(name=name, status="fail", detail=query_issue, evidence=[str(query_path)])
    assert query is not None

    issues: list[str] = []
    catalog_paths = query.get("catalog_paths")
    resolved_catalogs: list[Path] = []
    resolved_catalog_keys: set[str] = set()
    catalog_records_by_hash: dict[str, dict[str, set[str]]] = {}
    if not isinstance(catalog_paths, list) or not catalog_paths:
        issues.append("catalog_paths must be a non-empty list")
        catalog_paths = []
    for index, catalog_ref in enumerate(catalog_paths):
        if not isinstance(catalog_ref, str) or not catalog_ref:
            issues.append(f"catalog_paths[{index}] must be a non-empty string")
            continue
        catalog_path = _resolve_study_output_reference(settings, catalog_ref)
        if catalog_path is None or not catalog_path.exists():
            issues.append(f"catalog_paths[{index}] does not resolve to a Study output catalog")
            continue
        catalog_key = str(catalog_path.resolve())
        if catalog_key in resolved_catalog_keys:
            issues.append(f"catalog_paths[{index}] duplicates referenced catalog")
            continue
        resolved_catalog_keys.add(catalog_key)
        catalog, catalog_issue = _read_json_array(catalog_path, f"Asset catalog {catalog_path.name}")
        resolved_catalogs.append(catalog_path)
        if catalog_issue:
            issues.append(catalog_issue)
            continue
        assert catalog is not None
        _collect_asset_catalog_records(catalog, catalog_path.name, catalog_records_by_hash, issues)

    deduped_catalog_records = _count_catalog_path_hash_records(catalog_records_by_hash)
    records_total = query.get("records_total")
    if not _is_non_negative_int(records_total):
        issues.append("records_total must be a non-negative integer")
    elif records_total != deduped_catalog_records:
        issues.append(f"records_total {records_total} != deduped catalog records {deduped_catalog_records}")

    query_text = query.get("query")
    if not isinstance(query_text, str) or not query_text.strip():
        issues.append("query must be a non-empty string")
        query_text = "missing"
    results = query.get("results")
    if not isinstance(results, list) or not results:
        issues.append("results must be a non-empty list")
        results = []
    for index, result in enumerate(results):
        if not isinstance(result, dict):
            issues.append(f"results[{index}] must be an object")
            continue
        heavy_fields = sorted(_HEAVY_ASSET_CATALOG_QUERY_RESULT_FIELDS.intersection(result))
        if heavy_fields:
            issues.append(f"results[{index}] contains heavyweight fields: {', '.join(heavy_fields)}")
        asset_path = result.get("asset_path")
        if not isinstance(asset_path, str) or not asset_path:
            issues.append(f"results[{index}].asset_path must be a non-empty string")
        result_type = result.get("type")
        if not isinstance(result_type, str) or not result_type:
            issues.append(f"results[{index}].type must be a non-empty string")
        source = result.get("source")
        content_hash = source.get("content_hash") if isinstance(source, dict) else None
        if not isinstance(content_hash, str) or not content_hash:
            issues.append(f"results[{index}].source.content_hash must be a non-empty string")
        elif content_hash not in catalog_records_by_hash:
            issues.append(f"results[{index}].source.content_hash is not present in referenced catalogs")
        elif isinstance(asset_path, str) and asset_path:
            catalog_types = catalog_records_by_hash[content_hash].get(asset_path)
            if catalog_types is None:
                issues.append(f"results[{index}].asset_path is not present for source.content_hash in referenced catalogs")
            elif isinstance(result_type, str) and result_type and result_type not in catalog_types:
                issues.append(f"results[{index}].type does not match referenced catalog record")

    evidence = [str(query_path), *(str(path) for path in resolved_catalogs)]
    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Combined asset catalog query must match referenced catalogs: " + "; ".join(issues),
            evidence=evidence,
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            "Combined asset catalog query matches referenced catalogs: "
            f"catalog_paths={len(resolved_catalogs)}; unique_catalog_paths={len(resolved_catalogs)}; "
            f"deduped_records={deduped_catalog_records} path/hash record(s); "
            f"results={len(results)} path/hash/type record(s); query={query_text}."
        ),
        evidence=evidence,
    )


def _count_catalog_path_hash_records(catalog_records_by_hash: dict[str, dict[str, set[str]]]) -> int:
    return sum(len(paths_by_hash) for paths_by_hash in catalog_records_by_hash.values())


def _collect_asset_catalog_records(
    records: list[Any],
    label: str,
    catalog_records_by_hash: dict[str, dict[str, set[str]]],
    issues: list[str],
) -> None:
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            issues.append(f"{label}[{index}] must be an object")
            continue
        asset_path = record.get("asset_path")
        if not isinstance(asset_path, str) or not asset_path:
            issues.append(f"{label}[{index}].asset_path must be a non-empty string")
        record_type = record.get("type")
        if not isinstance(record_type, str) or not record_type:
            issues.append(f"{label}[{index}].type must be a non-empty string")
        source = record.get("source")
        content_hash = source.get("content_hash") if isinstance(source, dict) else None
        if not isinstance(content_hash, str) or not content_hash:
            issues.append(f"{label}[{index}].source.content_hash must be a non-empty string")
            continue
        if isinstance(asset_path, str) and asset_path and isinstance(record_type, str) and record_type:
            catalog_paths_by_hash = catalog_records_by_hash.setdefault(content_hash, {})
            catalog_types = catalog_paths_by_hash.setdefault(asset_path, set())
            if catalog_types and record_type not in catalog_types:
                existing_types = ", ".join(sorted(catalog_types))
                issues.append(
                    "referenced catalogs disagree on type for source.content_hash "
                    f"{content_hash} and asset_path {asset_path}: {existing_types} != {record_type}"
                )
            catalog_types.add(record_type)


def _resolve_study_output_reference(settings: StudySettings, value: str) -> Path | None:
    ref = Path(value)
    study_root = settings.outputs_dir.parent
    candidates = [
        ref,
        settings.project_root / ref,
        study_root / ref,
        study_root.parent / ref,
        settings.outputs_dir / ref,
    ]
    outputs_root = settings.outputs_dir.resolve()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if not candidate.exists():
            continue
        try:
            resolved.relative_to(outputs_root)
        except ValueError:
            continue
        return candidate
    return None


def _is_non_empty_file(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def _check_typed_asset_query_payload(path: Path) -> AuditCheck:
    return _check_asset_query_payload_compact(
        path,
        name="typed_asset_query_payload_compact",
        label="Typed asset query artifact",
    )


def _check_plugin_asset_query_fixture(path: Path) -> AuditCheck:
    return _check_asset_query_payload_compact(
        path,
        name="plugin_asset_query_fixture_compact",
        label="Plugin asset query fixture",
        require_plugin_content=True,
    )


def _check_script_reference_query_payload(path: Path) -> AuditCheck:
    name = "script_reference_query_payload_compact"
    label = "Script reference query artifact"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail=f"{label} is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_object(path, label)
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None
    results = payload.get("results")
    if not isinstance(results, list) or not results:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"{label} must include a non-empty results list.",
            evidence=[str(path)],
        )

    issues: list[str] = []
    details_count = 0
    module_counts: dict[str, int] = {}
    for index, result in enumerate(results):
        if not isinstance(result, dict):
            issues.append(f"results[{index}] is not an object")
            continue
        heavy_fields = sorted(_HEAVY_SCRIPT_REFERENCE_RESULT_FIELDS & set(result))
        if heavy_fields:
            issues.append(f"results[{index}] includes heavyweight fields: {', '.join(heavy_fields)}")
        matched_fields = result.get("matched_fields")
        if not isinstance(matched_fields, list) or "script_reference_details" not in matched_fields:
            issues.append(f"results[{index}].matched_fields must include script_reference_details")
        details = result.get("script_reference_details")
        if not isinstance(details, list) or not details:
            issues.append(f"results[{index}] must include non-empty script_reference_details")
            continue
        details_count += len(details)
        for detail_index, detail in enumerate(details):
            if not isinstance(detail, dict):
                issues.append(f"results[{index}].script_reference_details[{detail_index}] is not an object")
                continue
            for required_field in ("reference", "source", "module"):
                if not isinstance(detail.get(required_field), str) or not detail.get(required_field):
                    issues.append(
                        f"results[{index}].script_reference_details[{detail_index}].{required_field} must be a non-empty string"
                    )
            reference = detail.get("reference")
            if isinstance(reference, str) and reference and not reference.startswith("/Script/"):
                issues.append(
                    f"results[{index}].script_reference_details[{detail_index}].reference must start with /Script/"
                )
            source = detail.get("source")
            if isinstance(source, str) and source and source not in _SCRIPT_REFERENCE_SOURCES:
                issues.append(
                    f"results[{index}].script_reference_details[{detail_index}].source must be config or source_code"
                )
            module = detail.get("module")
            if isinstance(module, str) and module:
                module_counts[module] = module_counts.get(module, 0) + 1

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"{label} must stay compact and script-reference focused: " + "; ".join(issues),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"{label} is compact: {len(results)} result(s), {details_count} script reference detail(s), "
            f"modules: {_format_count_map(module_counts)}; no heavyweight result fields."
        ),
        evidence=[str(path)],
    )


def _check_script_reference_query_matches_store_stats(query_path: Path, stats_path: Path) -> AuditCheck:
    name = "script_reference_query_matches_store_stats"
    if not query_path.exists() or not stats_path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Script reference query/store stats pair is not fully present; expected evidence handles required coverage.",
            evidence=[str(query_path), str(stats_path)],
        )

    query, query_issue = _read_json_object(query_path, "Script reference query artifact")
    stats, stats_issue = _read_json_object(stats_path, "Store stats artifact")
    issues = [issue for issue in [query_issue, stats_issue] if issue]
    if query is None or stats is None:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Script reference query/store stats pair must be valid JSON objects: " + "; ".join(issues),
            evidence=[str(query_path), str(stats_path)],
        )

    query_counts = _script_reference_query_counts(query, issues)
    if query_counts is not None:
        total, source_counts, module_counts, domain_counts = query_counts
        stats_total = stats.get("script_reference_details_total")
        if not _is_non_negative_int(stats_total):
            issues.append("store stats script_reference_details_total must be a non-negative integer")
        elif total != stats_total:
            issues.append(
                f"query script_reference_details count {total} != store stats script_reference_details_total {stats_total}"
            )
        _compare_script_reference_count_map(
            "by_script_reference_source",
            source_counts,
            stats,
            issues,
        )
        _compare_script_reference_count_map(
            "by_script_reference_module",
            module_counts,
            stats,
            issues,
        )
        _compare_script_reference_count_map(
            "by_script_reference_domain",
            domain_counts,
            stats,
            issues,
        )

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Script reference query must reconcile with store stats: " + "; ".join(issues),
            evidence=[str(query_path), str(stats_path)],
        )
    assert query_counts is not None
    total, source_counts, module_counts, domain_counts = query_counts
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"Script reference query matches store stats: {total} script reference detail(s); "
            f"sources: {_format_count_map(source_counts)}; modules: {_format_count_map(module_counts)}; "
            f"domains: {_format_count_map(domain_counts)}."
        ),
        evidence=[str(query_path), str(stats_path)],
    )


def _script_reference_query_counts(
    payload: dict[str, Any],
    issues: list[str],
) -> tuple[int, dict[str, int], dict[str, int], dict[str, int]] | None:
    results = payload.get("results")
    if not isinstance(results, list) or not results:
        issues.append("query results must be a non-empty list")
        return None

    total = 0
    source_counts: dict[str, int] = {}
    module_counts: dict[str, int] = {}
    domain_counts: dict[str, int] = {}
    for result_index, result in enumerate(results):
        if not isinstance(result, dict):
            issues.append(f"query results[{result_index}] must be an object")
            continue
        details = result.get("script_reference_details")
        if not isinstance(details, list) or not details:
            issues.append(f"query results[{result_index}] must include non-empty script_reference_details")
            continue
        for detail_index, detail in enumerate(details):
            if not isinstance(detail, dict):
                issues.append(f"query results[{result_index}].script_reference_details[{detail_index}] must be an object")
                continue
            source = detail.get("source")
            module = detail.get("module")
            if not isinstance(source, str) or not source:
                issues.append(
                    f"query results[{result_index}].script_reference_details[{detail_index}].source must be a non-empty string"
                )
                continue
            if not isinstance(module, str) or not module:
                issues.append(
                    f"query results[{result_index}].script_reference_details[{detail_index}].module must be a non-empty string"
                )
                continue
            domain = detail.get("domain")
            domain_key = domain if isinstance(domain, str) and domain else "unknown"
            total += 1
            source_counts[source] = source_counts.get(source, 0) + 1
            module_counts[module] = module_counts.get(module, 0) + 1
            domain_counts[domain_key] = domain_counts.get(domain_key, 0) + 1
    return total, source_counts, module_counts, domain_counts


def _compare_script_reference_count_map(
    field: str,
    query_counts: dict[str, int],
    stats: dict[str, Any],
    issues: list[str],
) -> None:
    stats_counts = stats.get(field)
    if not _is_count_map(stats_counts):
        issues.append(f"store stats {field} must be a count map")
        return
    if query_counts != stats_counts:
        issues.append(
            f"query {field} counts {_format_count_map(query_counts)} != store stats {field} counts "
            f"{_format_count_map(stats_counts)}"
        )


def _check_uproject_manifest_content_origin(path: Path) -> AuditCheck:
    name = "ue_manifest_content_origin_summary"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="UE manifest is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_object(path, "UE manifest")
    if issue:
        return AuditCheck(name=name, status="fail", detail=issue, evidence=[str(path)])
    assert payload is not None
    metadata = payload.get("metadata")
    if not isinstance(metadata, dict):
        return AuditCheck(
            name=name,
            status="fail",
            detail="UE manifest must expose a metadata object.",
            evidence=[str(path)],
        )

    issues: list[str] = []
    _require_non_negative_int(metadata, "ue_assets_count", issues)
    _require_count_map(metadata, "ue_asset_content_source_summary", issues)
    _require_count_map(metadata, "ue_asset_plugin_name_summary", issues)
    content_type_summary = _nested_count_map(metadata, "ue_asset_type_by_content_source", issues)
    plugin_type_summary = _nested_count_map(metadata, "ue_asset_type_by_plugin_name", issues)

    ue_assets_count = metadata.get("ue_assets_count")
    content_summary = metadata.get("ue_asset_content_source_summary")
    plugin_summary = metadata.get("ue_asset_plugin_name_summary")
    if _is_non_negative_int(ue_assets_count) and _is_count_map(content_summary):
        if sum(content_summary.values()) != ue_assets_count:
            issues.append("ue_asset_content_source_summary counts must sum to ue_assets_count")
    plugin_count = content_summary.get("plugin", 0) if _is_count_map(content_summary) else 0
    if _is_non_negative_int(plugin_count) and _is_count_map(plugin_summary):
        if sum(plugin_summary.values()) != plugin_count:
            issues.append("ue_asset_plugin_name_summary counts must sum to plugin content count")
    if _is_count_map(content_summary) and content_type_summary is not None:
        for content_source, type_counts in content_type_summary.items():
            expected = content_summary.get(content_source)
            if _is_non_negative_int(expected) and sum(type_counts.values()) != expected:
                issues.append(f"ue_asset_type_by_content_source.{content_source} counts must sum to content source count")
    if _is_count_map(plugin_summary) and plugin_type_summary is not None:
        for plugin_name, type_counts in plugin_type_summary.items():
            expected = plugin_summary.get(plugin_name)
            if _is_non_negative_int(expected) and sum(type_counts.values()) != expected:
                issues.append(f"ue_asset_type_by_plugin_name.{plugin_name} counts must sum to plugin name count")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="UE manifest content-origin summaries must be consistent: " + "; ".join(issues),
            evidence=[str(path)],
        )
    content_detail = _format_count_map(content_summary if isinstance(content_summary, dict) else {})
    plugin_detail = _format_count_map(plugin_summary if isinstance(plugin_summary, dict) else {})
    if plugin_detail == "missing":
        plugin_detail = "none"
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            "UE manifest content-origin summaries are consistent: "
            f"{content_detail}; "
            f"plugin content: {plugin_detail}."
        ),
        evidence=[str(path)],
    )


def _check_store_content_origin_within_manifest(stats_path: Path, manifest_path: Path) -> AuditCheck:
    name = "store_content_origin_within_manifest"
    if not stats_path.exists() or not manifest_path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Store stats/UE manifest pair is not fully present; expected evidence handles required coverage.",
            evidence=[str(stats_path), str(manifest_path)],
        )

    stats, stats_issue = _read_json_object(stats_path, "Store stats artifact")
    manifest, manifest_issue = _read_json_object(manifest_path, "UE manifest")
    issues = [issue for issue in [stats_issue, manifest_issue] if issue]
    if stats is None or manifest is None:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Store stats/UE manifest pair must be valid JSON objects: " + "; ".join(issues),
            evidence=[str(stats_path), str(manifest_path)],
        )

    metadata = manifest.get("metadata")
    if not isinstance(metadata, dict):
        issues.append("UE manifest must expose a metadata object")
        metadata = {}
    store_content_sources = stats.get("by_asset_detail_content_source")
    if not _is_count_map(store_content_sources):
        issues.append("store stats by_asset_detail_content_source must be a count map")
        store_content_sources = {}
    store_plugin_names = stats.get("by_asset_detail_plugin_name")
    if not _is_count_map(store_plugin_names):
        issues.append("store stats by_asset_detail_plugin_name must be a count map")
        store_plugin_names = {}
    manifest_content_sources = metadata.get("ue_asset_content_source_summary")
    if not _is_count_map(manifest_content_sources):
        issues.append("UE manifest ue_asset_content_source_summary must be a count map")
        manifest_content_sources = {}
    manifest_plugin_names = metadata.get("ue_asset_plugin_name_summary")
    if not _is_count_map(manifest_plugin_names):
        issues.append("UE manifest ue_asset_plugin_name_summary must be a count map")
        manifest_plugin_names = {}

    if not issues:
        assert isinstance(store_content_sources, dict)
        assert isinstance(store_plugin_names, dict)
        assert isinstance(manifest_content_sources, dict)
        assert isinstance(manifest_plugin_names, dict)
        _require_sample_counts_within_manifest(
            store_content_sources,
            manifest_content_sources,
            "store content source",
            issues,
        )
        _require_sample_counts_within_manifest(
            store_plugin_names,
            manifest_plugin_names,
            "store plugin content",
            issues,
        )

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Store content-origin stats must be bounded by UE manifest: " + "; ".join(issues),
            evidence=[str(stats_path), str(manifest_path)],
        )

    assert isinstance(store_content_sources, dict)
    assert isinstance(store_plugin_names, dict)
    assert isinstance(manifest_content_sources, dict)
    assert isinstance(manifest_plugin_names, dict)
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            "Store content-origin sample is bounded by UE manifest: "
            f"content sources: {_format_bound_count_map(store_content_sources, manifest_content_sources)}; "
            f"plugin names: {_format_bound_count_map(store_plugin_names, manifest_plugin_names)}."
        ),
        evidence=[str(stats_path), str(manifest_path)],
    )


def _require_sample_counts_within_manifest(
    sample_counts: dict[str, int],
    manifest_counts: dict[str, int],
    label: str,
    issues: list[str],
) -> None:
    for key, count in sorted(sample_counts.items()):
        expected = manifest_counts.get(key)
        if not _is_non_negative_int(expected):
            issues.append(f"{label} {key} has no UE manifest count")
        elif count > expected:
            issues.append(f"{label} {key} count {count} exceeds UE manifest count {expected}")


def _format_bound_count_map(sample_counts: dict[str, int], manifest_counts: dict[str, int]) -> str:
    if not sample_counts:
        return "none"
    return ", ".join(
        f"{key}={sample_counts[key]}/{manifest_counts[key]}"
        for key in sorted(sample_counts)
        if _is_non_negative_int(manifest_counts.get(key))
    )


def _nested_count_map(
    payload: dict[str, Any],
    field: str,
    issues: list[str],
) -> dict[str, dict[str, int]] | None:
    value = payload.get(field)
    if not isinstance(value, dict):
        issues.append(f"{field} must be an object")
        return None
    normalized: dict[str, dict[str, int]] = {}
    for key, child in value.items():
        if not isinstance(key, str) or not key:
            issues.append(f"{field} keys must be non-empty strings")
            continue
        if not isinstance(child, dict):
            issues.append(f"{field}.{key} must be an object")
            continue
        normalized[key] = {}
        for child_key, count in child.items():
            if not isinstance(child_key, str) or not child_key:
                issues.append(f"{field}.{key} keys must be non-empty strings")
            if not _is_non_negative_int(count):
                issues.append(f"{field}.{key}.{child_key} must be a non-negative integer")
                continue
            normalized[key][child_key] = count
    return normalized


def _is_count_map(value: Any) -> bool:
    return isinstance(value, dict) and all(
        isinstance(key, str) and key and _is_non_negative_int(count) for key, count in value.items()
    )


def _check_asset_query_payload_compact(
    path: Path,
    *,
    name: str,
    label: str,
    require_plugin_content: bool = False,
) -> AuditCheck:
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail=f"{label} is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_object(path, label)
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None
    results = payload.get("results")
    if not isinstance(results, list) or not results:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"{label} must include a non-empty results list.",
            evidence=[str(path)],
        )

    issues: list[str] = []
    details_count = 0
    content_origin_details_count = 0
    content_origin_filtered_results_count = 0
    plugin_origin_details_count = 0
    for index, result in enumerate(results):
        if not isinstance(result, dict):
            issues.append(f"results[{index}] is not an object")
            continue
        heavy_fields = sorted(_HEAVY_TYPED_ASSET_RESULT_FIELDS & set(result))
        if heavy_fields:
            issues.append(f"results[{index}] includes heavyweight fields: {', '.join(heavy_fields)}")
        details = result.get("asset_details")
        if not isinstance(details, list) or not details:
            issues.append(f"results[{index}] must include non-empty asset_details")
            continue
        details_count += len(details)
        total = result.get("asset_details_total")
        if not _is_non_negative_int(total):
            issues.append(f"results[{index}].asset_details_total must be a non-negative integer")
        elif total < len(details):
            issues.append(f"results[{index}].asset_details_total is smaller than returned asset_details")
        filtered_total = result.get("asset_details_filtered_total")
        if filtered_total is not None:
            if not _is_non_negative_int(filtered_total):
                issues.append(f"results[{index}].asset_details_filtered_total must be a non-negative integer")
            elif filtered_total < len(details):
                issues.append(
                    f"results[{index}].asset_details_filtered_total is smaller than returned asset_details"
                )
        if not isinstance(result.get("asset_details_truncated"), bool):
            issues.append(f"results[{index}].asset_details_truncated must be a boolean")
        result_has_content_origin = False
        for detail_index, detail in enumerate(details):
            if not isinstance(detail, dict):
                issues.append(f"results[{index}].asset_details[{detail_index}] is not an object")
                continue
            for required_field in ("reference", "source", "inferred_type"):
                if not isinstance(detail.get(required_field), str) or not detail.get(required_field):
                    issues.append(
                        f"results[{index}].asset_details[{detail_index}].{required_field} must be a non-empty string"
                    )
            if detail.get("source") == "content":
                content_source = detail.get("content_source")
                if content_source not in {"project", "plugin"}:
                    issues.append(
                        f"results[{index}].asset_details[{detail_index}].content_source must be project or plugin"
                    )
                else:
                    content_origin_details_count += 1
                    result_has_content_origin = True
                    plugin_name = detail.get("plugin_name")
                    if content_source == "plugin":
                        plugin_origin_details_count += 1
                    if content_source == "plugin" and (not isinstance(plugin_name, str) or not plugin_name):
                        issues.append(
                            f"results[{index}].asset_details[{detail_index}].plugin_name must be present for plugin content"
                        )
        if result_has_content_origin and filtered_total is not None:
            content_origin_filtered_results_count += 1

    if content_origin_details_count == 0:
        issues.append("artifact must include at least one content asset detail with content_source=project or plugin")
    elif content_origin_filtered_results_count == 0:
        issues.append("artifact must demonstrate content_source filtering via asset_details_filtered_total")
    if require_plugin_content and plugin_origin_details_count == 0:
        issues.append("artifact must include at least one plugin content asset detail with content_source=plugin")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"{label} must stay compact and filterable: " + "; ".join(issues),
            evidence=[str(path)],
        )
    if require_plugin_content:
        detail = (
            f"{label} is compact: {len(results)} result(s), {details_count} asset detail(s), "
            f"{plugin_origin_details_count} plugin-origin detail(s), no heavyweight result fields."
        )
    else:
        detail = (
            f"{label} is compact: {len(results)} result(s), {details_count} asset detail(s), "
            f"{content_origin_details_count} content-origin detail(s), no heavyweight result fields."
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=detail,
        evidence=[str(path)],
    )


def _check_typed_asset_query_matches_store_stats(query_path: Path, stats_path: Path) -> AuditCheck:
    name = "typed_asset_query_matches_store_stats"
    if not query_path.exists() or not stats_path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Typed asset query/store stats pair is not fully present; expected evidence handles required coverage.",
            evidence=[str(query_path), str(stats_path)],
        )

    query, query_issue = _read_json_object(query_path, "Typed asset query artifact")
    stats, stats_issue = _read_json_object(stats_path, "Store stats artifact")
    issues = [issue for issue in [query_issue, stats_issue] if issue]
    if query is None or stats is None:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Typed asset query/store stats pair must be valid JSON objects: " + "; ".join(issues),
            evidence=[str(query_path), str(stats_path)],
        )

    match = _typed_asset_query_store_match(query, stats, issues)
    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Typed asset query must reconcile with store stats: " + "; ".join(issues),
            evidence=[str(query_path), str(stats_path)],
        )
    assert match is not None
    total, filtered_type_counts, returned_count, content_origin_counts = match
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"Typed asset query matches store stats: total={total}; "
            f"filtered {_format_count_map(filtered_type_counts)}; returned={returned_count}; "
            f"content origins: {_format_count_map(content_origin_counts)}."
        ),
        evidence=[str(query_path), str(stats_path)],
    )


def _typed_asset_query_store_match(
    query: dict[str, Any],
    stats: dict[str, Any],
    issues: list[str],
) -> tuple[int, dict[str, int], int, dict[str, int]] | None:
    stats_total = stats.get("asset_details_total")
    if not _is_non_negative_int(stats_total):
        issues.append("store stats asset_details_total must be a non-negative integer")
    stats_types = stats.get("by_asset_detail_inferred_type")
    if not _is_count_map(stats_types):
        issues.append("store stats by_asset_detail_inferred_type must be a count map")

    results = query.get("results")
    if not isinstance(results, list) or not results:
        issues.append("query results must be a non-empty list")
        return None

    returned_count = 0
    filtered_type_counts: dict[str, int] = {}
    content_origin_counts: dict[str, int] = {}
    for index, result in enumerate(results):
        if not isinstance(result, dict):
            issues.append(f"results[{index}] must be an object")
            continue
        result_total = result.get("asset_details_total")
        if not _is_non_negative_int(result_total):
            issues.append(f"results[{index}].asset_details_total must be a non-negative integer")
        elif _is_non_negative_int(stats_total) and result_total != stats_total:
            issues.append(
                f"results[{index}].asset_details_total {result_total} != store stats asset_details_total {stats_total}"
            )
        filtered_total = result.get("asset_details_filtered_total")
        if not _is_non_negative_int(filtered_total):
            issues.append(f"results[{index}].asset_details_filtered_total must be a non-negative integer")

        details = result.get("asset_details")
        if not isinstance(details, list) or not details:
            issues.append(f"results[{index}] must include non-empty asset_details")
            continue
        returned_count += len(details)

        inferred_types: set[str] = set()
        for detail_index, detail in enumerate(details):
            if not isinstance(detail, dict):
                issues.append(f"results[{index}].asset_details[{detail_index}] must be an object")
                continue
            inferred_type = detail.get("inferred_type")
            if not isinstance(inferred_type, str) or not inferred_type:
                issues.append(f"results[{index}].asset_details[{detail_index}].inferred_type must be a non-empty string")
            else:
                inferred_types.add(inferred_type)
            if detail.get("source") == "content":
                content_source = detail.get("content_source")
                if isinstance(content_source, str) and content_source:
                    content_origin_counts[content_source] = content_origin_counts.get(content_source, 0) + 1

        if len(inferred_types) != 1:
            issues.append(f"results[{index}] returned asset_details must share one inferred_type")
            continue
        inferred_type = next(iter(inferred_types))
        if _is_non_negative_int(filtered_total) and _is_count_map(stats_types):
            expected_filtered_total = stats_types.get(inferred_type)
            if not _is_non_negative_int(expected_filtered_total):
                issues.append(f"store stats by_asset_detail_inferred_type.{inferred_type} must be present")
            elif filtered_total != expected_filtered_total:
                issues.append(
                    f"results[{index}].asset_details_filtered_total {filtered_total} != store stats "
                    f"by_asset_detail_inferred_type.{inferred_type} {expected_filtered_total}"
                )
            else:
                filtered_type_counts[inferred_type] = filtered_total

    if issues:
        return None
    assert _is_non_negative_int(stats_total)
    return stats_total, filtered_type_counts, returned_count, content_origin_counts


def _is_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _check_store_refresh_summary(path: Path) -> AuditCheck:
    name = "store_refresh_summary_consistent"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Store refresh summary is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_object(path, "Store refresh")
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None

    issues: list[str] = []
    for field in sorted(_STORE_REFRESH_INT_FIELDS):
        _require_non_negative_int(payload, field, issues)
    refreshed_ids = _list_field(payload, "refreshed_card_ids", issues)
    pruned_ids = _list_field(payload, "pruned_card_ids", issues)
    skipped = _list_field(payload, "skipped", issues)

    cards_total = payload.get("cards_total")
    cards_refreshed = payload.get("cards_refreshed")
    cards_skipped = payload.get("cards_skipped")
    cards_pruned = payload.get("cards_pruned")
    if all(_is_non_negative_int(value) for value in [cards_total, cards_refreshed, cards_skipped, cards_pruned]):
        if cards_refreshed + cards_skipped + cards_pruned != cards_total:
            issues.append("cards_refreshed + cards_skipped + cards_pruned must equal cards_total")
    if refreshed_ids is not None and _is_non_negative_int(cards_refreshed) and len(refreshed_ids) != cards_refreshed:
        issues.append("refreshed_card_ids length must equal cards_refreshed")
    if pruned_ids is not None and _is_non_negative_int(cards_pruned) and len(pruned_ids) != cards_pruned:
        issues.append("pruned_card_ids length must equal cards_pruned")
    if skipped is not None and _is_non_negative_int(cards_skipped) and len(skipped) != cards_skipped:
        issues.append("skipped length must equal cards_skipped")
    if skipped is not None:
        for index, item in enumerate(skipped):
            if not isinstance(item, dict):
                issues.append(f"skipped[{index}] must be an object")
                continue
            if not isinstance(item.get("card_id"), str) or not item.get("card_id"):
                issues.append(f"skipped[{index}].card_id must be a non-empty string")
            if not isinstance(item.get("reason"), str) or not item.get("reason"):
                issues.append(f"skipped[{index}].reason must be a non-empty string")
    for field_name, values in [("refreshed_card_ids", refreshed_ids), ("pruned_card_ids", pruned_ids)]:
        if values is None:
            continue
        for index, value in enumerate(values):
            if not isinstance(value, str) or not value:
                issues.append(f"{field_name}[{index}] must be a non-empty string")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Store refresh summary must be internally consistent: " + "; ".join(issues),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"Store refresh summary is consistent: refreshed={payload['cards_refreshed']}/"
            f"{payload['cards_total']}, skipped={payload['cards_skipped']}, pruned={payload['cards_pruned']}."
        ),
        evidence=[str(path)],
    )


def _list_field(payload: dict[str, Any], field: str, issues: list[str]) -> list[Any] | None:
    value = payload.get(field)
    if not isinstance(value, list):
        issues.append(f"{field} must be a list")
        return None
    return value


def _check_incremental_summary_pair(first_path: Path, second_path: Path) -> AuditCheck:
    name = "incremental_summary_pair_consistent"
    if not first_path.exists() and not second_path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Incremental summary pair is not present; expected evidence handles required coverage.",
            evidence=[str(first_path), str(second_path)],
        )
    missing = [str(path) for path in (first_path, second_path) if not path.exists()]
    if missing:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Incremental summary pair is incomplete: missing " + ", ".join(missing),
            evidence=[str(first_path), str(second_path)],
        )

    first, first_issue = _read_json_object(first_path, "first")
    second, second_issue = _read_json_object(second_path, "second")
    issues = [issue for issue in [first_issue, second_issue] if issue]
    if first is not None:
        _validate_incremental_summary(first, "first", issues)
    if second is not None:
        _validate_incremental_summary(second, "second", issues)

    if first is not None and second is not None and _incremental_pair_fields_are_typed(first, second):
        if first["new_items"] <= 0:
            issues.append("first.new_items must be greater than 0 for first-run evidence")
        if second["new_items"] != 0:
            issues.append("second.new_items must be 0 for no-op rerun evidence")
        if second["skipped_existing"] != first["queue_count"]:
            issues.append("second.skipped_existing must equal first.queue_count")
        if first["scanned_files"] != second["scanned_files"]:
            issues.append("first.scanned_files and second.scanned_files must match")
        if first["queue_count"] != second["queue_count"]:
            issues.append("first.queue_count and second.queue_count must match")
        if first["state_path"] != second["state_path"]:
            issues.append("first.state_path and second.state_path must match")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Incremental summary pair must prove first-run plus no-op rerun behavior: " + "; ".join(issues),
            evidence=[str(first_path), str(second_path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"Incremental summary pair is consistent: first new_items={first['new_items']}, "
            f"second skipped_existing={second['skipped_existing']}."
        ),
        evidence=[str(first_path), str(second_path)],
    )


def _read_json_object(path: Path, label: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        return None, f"{label} summary is invalid JSON: invalid UTF-8 at byte {exc.start}"
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, f"{label} summary is invalid JSON: {exc.msg}"
    if not isinstance(payload, dict):
        return None, f"{label} summary must be a JSON object"
    return payload, None


def _validate_incremental_summary(payload: dict[str, Any], label: str, issues: list[str]) -> None:
    for field in sorted(_INCREMENTAL_SUMMARY_INT_FIELDS):
        value = payload.get(field)
        if not _is_non_negative_int(value):
            issues.append(f"{label}.{field} must be a non-negative integer")
    blocker_paths = payload.get("blocker_paths")
    if not isinstance(blocker_paths, list):
        issues.append(f"{label}.blocker_paths must be a list")
    else:
        for index, value in enumerate(blocker_paths):
            if not isinstance(value, str) or not value:
                issues.append(f"{label}.blocker_paths[{index}] must be a non-empty string")
    for field in ("state_path", "queue_output"):
        value = payload.get(field)
        if not isinstance(value, str) or not value:
            issues.append(f"{label}.{field} must be a non-empty string")

    required_values = [payload.get(field) for field in _INCREMENTAL_SUMMARY_INT_FIELDS]
    if not all(_is_non_negative_int(value) for value in required_values):
        return
    if payload["queue_count"] > payload["scanned_files"]:
        issues.append(f"{label}.queue_count cannot exceed {label}.scanned_files")
    if payload["new_items"] + payload["skipped_existing"] != payload["queue_count"]:
        issues.append(f"{label}.new_items + {label}.skipped_existing must equal {label}.queue_count")
    if payload["cards_written"] > payload["new_items"]:
        issues.append(f"{label}.cards_written cannot exceed {label}.new_items")
    if payload["archives_done"] + payload["archives_blocked"] > payload["new_items"]:
        issues.append(f"{label}.archives_done + {label}.archives_blocked cannot exceed {label}.new_items")


def _incremental_pair_fields_are_typed(first: dict[str, Any], second: dict[str, Any]) -> bool:
    first_ints = all(_is_non_negative_int(first.get(field)) for field in _INCREMENTAL_SUMMARY_INT_FIELDS)
    second_ints = all(_is_non_negative_int(second.get(field)) for field in _INCREMENTAL_SUMMARY_INT_FIELDS)
    state_paths = isinstance(first.get("state_path"), str) and isinstance(second.get("state_path"), str)
    return first_ints and second_ints and state_paths


def _check_store_stats_payload(path: Path) -> AuditCheck:
    name = "store_stats_observability_payload"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Store stats artifact is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_object(path, "Store stats artifact")
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None

    issues: list[str] = []
    for field in sorted(_STORE_STATS_INT_FIELDS):
        _require_non_negative_int(payload, field, issues)
    for field in sorted(_STORE_STATS_COUNT_MAP_FIELDS):
        _require_count_map(payload, field, issues)
    has_script_reference_stats = any(
        field in payload for field in _STORE_STATS_SCRIPT_INT_FIELDS | _STORE_STATS_SCRIPT_COUNT_MAP_FIELDS
    )
    if has_script_reference_stats:
        for field in sorted(_STORE_STATS_SCRIPT_INT_FIELDS):
            _require_non_negative_int(payload, field, issues)
        for field in sorted(_STORE_STATS_SCRIPT_COUNT_MAP_FIELDS):
            _require_count_map(payload, field, issues)

    feedback = payload.get("feedback")
    if not isinstance(feedback, dict):
        issues.append("feedback must be an object")
    else:
        for field in sorted(_STORE_STATS_FEEDBACK_INT_FIELDS):
            value = feedback.get(field)
            if not _is_non_negative_int(value):
                issues.append(f"feedback.{field} must be a non-negative integer")

    cards_total = payload.get("cards_total")
    asset_details_total = payload.get("asset_details_total")
    if _is_non_negative_int(cards_total):
        card_total_fields = ["cards_with_asset_details", "embedding_refs_total", "persisted_embeddings_total"]
        if has_script_reference_stats:
            card_total_fields.append("cards_with_script_reference_details")
        for field in card_total_fields:
            value = payload.get(field)
            if _is_non_negative_int(value) and value > cards_total:
                issues.append(f"{field} cannot exceed cards_total")
        if isinstance(feedback, dict):
            feedback_cards = feedback.get("cards_with_feedback")
            if _is_non_negative_int(feedback_cards) and feedback_cards > cards_total:
                issues.append("feedback.cards_with_feedback cannot exceed cards_total")
        _require_map_total(payload, _STORE_STATS_CARD_TOTAL_MAP_FIELDS, cards_total, "cards_total", issues)
        _require_complement_total(
            payload,
            "embedding_refs_total",
            "cards_missing_embedding_ref",
            cards_total,
            "cards_total",
            issues,
        )
        embedding_refs_total = payload.get("embedding_refs_total")
        if _is_non_negative_int(embedding_refs_total):
            _require_map_total(
                payload,
                _STORE_STATS_EMBEDDING_REF_TOTAL_MAP_FIELDS,
                embedding_refs_total,
                "embedding_refs_total",
                issues,
            )
        _require_complement_total(
            payload,
            "persisted_embeddings_total",
            "cards_missing_persisted_embedding",
            cards_total,
            "cards_total",
            issues,
        )
        persisted_embeddings_total = payload.get("persisted_embeddings_total")
        if _is_non_negative_int(persisted_embeddings_total):
            _require_map_total(
                payload,
                _STORE_STATS_PERSISTED_EMBEDDING_TOTAL_MAP_FIELDS,
                persisted_embeddings_total,
                "persisted_embeddings_total",
                issues,
            )
    if _is_non_negative_int(asset_details_total):
        _require_map_total(
            payload,
            _STORE_STATS_ASSET_DETAIL_TOTAL_MAP_FIELDS,
            asset_details_total,
            "asset_details_total",
            issues,
        )
        asset_detail_sources = payload.get("by_asset_detail_source")
        if isinstance(asset_detail_sources, dict):
            content_details_total = asset_detail_sources.get("content", 0)
            if _is_non_negative_int(content_details_total):
                _require_map_total(
                    payload,
                    _STORE_STATS_CONTENT_SOURCE_MAP_FIELDS,
                    content_details_total,
                    "by_asset_detail_source.content",
                    issues,
                )
                content_sources = payload.get("by_asset_detail_content_source")
                if isinstance(content_sources, dict):
                    plugin_details_total = content_sources.get("plugin", 0)
                    if _is_non_negative_int(plugin_details_total):
                        _require_map_total(
                            payload,
                            _STORE_STATS_PLUGIN_NAME_MAP_FIELDS,
                            plugin_details_total,
                            "by_asset_detail_content_source.plugin",
                            issues,
                        )

    script_reference_details_total = payload.get("script_reference_details_total")
    if has_script_reference_stats and _is_non_negative_int(script_reference_details_total):
        _require_map_total(
            payload,
            _STORE_STATS_SCRIPT_COUNT_MAP_FIELDS,
            script_reference_details_total,
            "script_reference_details_total",
            issues,
        )

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Store stats artifact must expose consistent observability fields: " + "; ".join(issues),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"Store stats artifact is observable: {payload['cards_total']} card(s), "
            f"{payload['asset_details_total']} asset detail(s), "
            f"{payload.get('script_reference_details_total', 0)} script reference detail(s), "
            f"{payload['embedding_refs_total']} embedding ref(s), "
            f"{payload['persisted_embeddings_total']} persisted embedding(s)."
        ),
        evidence=[str(path)],
    )


def _check_video_v2_batch_summary(path: Path) -> AuditCheck:
    name = "video_v2_batch_summary_consistent"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Video V2 batch summary is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    payload, issue = _read_json_object(path, "Video V2 batch")
    if issue:
        return AuditCheck(
            name=name,
            status="fail",
            detail=issue,
            evidence=[str(path)],
        )
    assert payload is not None

    issues: list[str] = []
    for field in sorted(_VIDEO_V2_BATCH_INT_FIELDS):
        _require_non_negative_int(payload, field, issues)
    if not isinstance(payload.get("status"), str) or not payload.get("status"):
        issues.append("status must be a non-empty string")

    jobs_total = payload.get("jobs_total")
    jobs_selected = payload.get("jobs_selected")
    max_jobs = payload.get("max_jobs")
    if all(_is_non_negative_int(value) for value in [jobs_total, jobs_selected, max_jobs]):
        if jobs_selected > max_jobs:
            issues.append("jobs_selected cannot exceed max_jobs")
        if jobs_selected > jobs_total:
            issues.append("jobs_selected cannot exceed jobs_total")

    job_summaries = _list_field(payload, "job_summaries", issues)
    status_counts = payload.get("status_counts")
    if not isinstance(status_counts, dict):
        issues.append("status_counts must be an object")
    else:
        for key, count in status_counts.items():
            if not isinstance(key, str) or not key:
                issues.append("status_counts keys must be non-empty strings")
            if not _is_non_negative_int(count):
                issues.append(f"status_counts.{key} must be a non-negative integer")

    aggregate_cost = _cost_field(payload, "cost", issues)
    per_job_costs: list[dict[str, Any]] = []
    actual_status_counts: dict[str, int] = {}

    if job_summaries is not None:
        if _is_non_negative_int(jobs_selected) and len(job_summaries) != jobs_selected:
            issues.append("job_summaries length must equal jobs_selected")
        for index, job in enumerate(job_summaries):
            if not isinstance(job, dict):
                issues.append(f"job_summaries[{index}] must be an object")
                continue
            for field in ("job_id", "status", "summary_path"):
                if not isinstance(job.get(field), str) or not job.get(field):
                    issues.append(f"job_summaries[{index}].{field} must be a non-empty string")
            status = job.get("status")
            if isinstance(status, str) and status:
                actual_status_counts[status] = actual_status_counts.get(status, 0) + 1
                if status == "done" and (not isinstance(job.get("card_id"), str) or not job.get("card_id")):
                    issues.append(f"done job_summaries[{index}].card_id must be a non-empty string")
                if status == "blocked":
                    for field in ("blocker", "blocker_path"):
                        if not isinstance(job.get(field), str) or not job.get(field):
                            issues.append(f"blocked job_summaries[{index}].{field} must be a non-empty string")
            job_cost = _cost_field(job, f"job_summaries[{index}].cost", issues)
            if job_cost is not None:
                per_job_costs.append(job_cost)
                if job_cost.get("vlm_calls") != 0:
                    issues.append(f"job_summaries[{index}].cost.vlm_calls must be 0")

    if isinstance(status_counts, dict) and all(
        isinstance(key, str) and key and _is_non_negative_int(count) for key, count in status_counts.items()
    ):
        if status_counts != actual_status_counts:
            issues.append("status_counts must match job_summaries statuses")

    if aggregate_cost is not None:
        if aggregate_cost.get("vlm_calls") != 0:
            issues.append("cost.vlm_calls must be 0")
        if job_summaries is not None and len(per_job_costs) == len(job_summaries):
            for field in sorted(_VIDEO_V2_BATCH_COST_FIELDS):
                expected = sum(float(cost[field]) for cost in per_job_costs)
                actual = float(aggregate_cost[field])
                if abs(actual - expected) > 0.000001:
                    issues.append(f"cost.{field} must equal sum of job_summaries cost.{field}")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Video V2 batch summary must be internally consistent: " + "; ".join(issues),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"Video V2 batch summary is consistent: jobs selected {payload['jobs_selected']}/"
            f"{payload['jobs_total']}; "
            f"done={actual_status_counts.get('done', 0)}; "
            f"blocked={actual_status_counts.get('blocked', 0)}; "
            f"vlm_calls={payload['cost']['vlm_calls']}."
        ),
        evidence=[str(path)],
    )


def _check_video_v2_batch_acceptance_pack(path: Path, summary_path: Path) -> AuditCheck:
    name = "video_v2_batch_acceptance_pack_complete"
    if not path.exists():
        if summary_path.exists():
            return AuditCheck(
                name=name,
                status="fail",
                detail=f"Video V2 batch acceptance pack is required when batch summary exists: {path}",
                evidence=[str(path), str(summary_path)],
            )
        return AuditCheck(
            name=name,
            status="pass",
            detail="Video V2 batch acceptance pack is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"invalid_text: {path}: invalid UTF-8 at byte {exc.start}",
            evidence=[str(path)],
        )
    if not text.strip():
        return AuditCheck(
            name=name,
            status="fail",
            detail="Video V2 batch acceptance pack must be non-empty.",
            evidence=[str(path)],
        )

    evidence_paths = [str(path)]
    if summary_path.exists():
        evidence_paths.append(str(summary_path))
    rows, duplicate_gates, malformed_gates, unsupported_gates = _parse_bvsg_rows(text)
    issues: list[str] = []
    if unsupported_gates:
        issues.append("unsupported BVSG rows: " + ", ".join(unsupported_gates))
    if malformed_gates:
        issues.append("malformed BVSG rows: " + ", ".join(malformed_gates))
    if duplicate_gates:
        issues.append("duplicate BVSG rows: " + ", ".join(duplicate_gates))
    missing = [gate for gate in _VIDEO_V2_REQUIRED_BVSG_GATES if gate not in rows]
    if missing:
        issues.append("missing gates: " + ", ".join(missing))
    for gate in _VIDEO_V2_REQUIRED_BVSG_GATES:
        if gate not in rows:
            continue
        status, evidence = rows[gate]
        if status != "pass":
            issues.append(f"{gate} status must be pass")
        if not evidence:
            issues.append(f"{gate} evidence must be non-empty")
    bvsg7 = rows.get("BVSG7")
    if bvsg7 is not None and "vlm_calls=0" not in bvsg7[1]:
        issues.append("BVSG7 evidence must include vlm_calls=0")
    if summary_path.exists():
        summary, summary_issue = _read_json_object(summary_path, "Video V2 batch summary")
        if summary_issue:
            issues.append(f"batch summary cannot be used for BVSG comparison: {summary_issue}")
        elif summary is not None:
            _validate_bvsg_pack_matches_summary(rows, summary, issues)
            _validate_bvsg_pack_cost_boundary(text, summary, issues)
    else:
        issues.append(f"batch summary is required for BVSG comparison: {summary_path}")
    if "OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack." not in text:
        issues.append("pack must state OCR entries are read from explicit local OCR JSON evidence")

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Video V2 batch acceptance pack must prove all BVSG gates: " + "; ".join(issues),
            evidence=evidence_paths,
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            "Video V2 batch acceptance pack is complete and matches summary: "
            "BVSG1-BVSG7 pass; summary-matched evidence; vlm_calls=0; supplied_ocr_entries rendered."
        ),
        evidence=evidence_paths,
    )


def _parse_bvsg_rows(
    markdown: str,
) -> tuple[dict[str, tuple[str, str]], list[str], list[str], list[str]]:
    rows: dict[str, tuple[str, str]] = {}
    duplicate_gates: list[str] = []
    malformed_gates: list[str] = []
    unsupported_gates: list[str] = []
    for line in markdown.splitlines():
        if "BVSG" not in line or "|" not in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        gate = cells[0].strip("`")
        if not re.fullmatch(r"BVSG[1-7]", gate):
            if re.fullmatch(r"BVSG\d+", gate) and gate not in unsupported_gates:
                unsupported_gates.append(gate)
            continue
        if len(cells) != 3:
            if gate not in malformed_gates:
                malformed_gates.append(gate)
            continue
        status = cells[1].strip("`")
        evidence = cells[2].strip()
        if gate in rows and gate not in duplicate_gates:
            duplicate_gates.append(gate)
        rows[gate] = (status, evidence)
    return rows, duplicate_gates, malformed_gates, unsupported_gates


def _validate_bvsg_pack_matches_summary(
    rows: dict[str, tuple[str, str]],
    summary: dict[str, Any],
    issues: list[str],
) -> None:
    jobs_total = summary.get("jobs_total")
    jobs_selected = summary.get("jobs_selected")
    max_jobs = summary.get("max_jobs")
    status_counts = summary.get("status_counts")
    cost = summary.get("cost")
    if _is_non_negative_int(jobs_total):
        expected = f"summary jobs_total={jobs_total} queue_items={jobs_total}"
        if rows.get("BVSG1", ("", ""))[1] != expected:
            issues.append(f"BVSG1 evidence must match jobs_total={jobs_total} and queue_items={jobs_total}")
    if _is_non_negative_int(jobs_selected) and _is_non_negative_int(max_jobs):
        expected = f"jobs_selected={jobs_selected} max_jobs={max_jobs}"
        if rows.get("BVSG2", ("", ""))[1] != expected:
            issues.append(f"BVSG2 evidence must match jobs_selected={jobs_selected} and max_jobs={max_jobs}")
    job_summary_count = _summary_job_summaries_count(summary)
    if job_summary_count is not None:
        expected = f"per-job summaries found={job_summary_count}/{job_summary_count}"
        if rows.get("BVSG3", ("", ""))[1] != expected:
            issues.append(f"BVSG3 evidence must match {expected}")
    done_jobs = _summary_done_jobs_count(summary)
    if done_jobs is not None:
        expected = f"done cards found in store={done_jobs}/{done_jobs}"
        if rows.get("BVSG4", ("", ""))[1] != expected:
            issues.append(f"BVSG4 evidence must match {expected}")
    if isinstance(status_counts, dict) and all(_is_non_negative_int(value) for value in status_counts.values()):
        expected_counts = json.dumps(status_counts, ensure_ascii=False, sort_keys=True)
        expected = f"status_counts={expected_counts}"
        if rows.get("BVSG5", ("", ""))[1] != expected:
            issues.append(f"BVSG5 evidence must match status_counts={expected_counts}")
    blocked_jobs = _summary_blocked_jobs_count(summary)
    if blocked_jobs is not None:
        expected = f"blocked jobs with blocker files={blocked_jobs}/{blocked_jobs}"
        if rows.get("BVSG6", ("", ""))[1] != expected:
            issues.append(f"BVSG6 evidence must match {expected}")
    if isinstance(cost, dict) and _is_non_negative_int(cost.get("vlm_calls")):
        expected = f"vlm_calls={cost['vlm_calls']}"
        if rows.get("BVSG7", ("", ""))[1] != expected:
            issues.append(f"BVSG7 evidence must match {expected}")


def _summary_job_summaries_count(summary: dict[str, Any]) -> int | None:
    job_summaries = summary.get("job_summaries")
    if isinstance(job_summaries, list) and all(isinstance(job, dict) for job in job_summaries):
        return len(job_summaries)
    return None


def _summary_done_jobs_count(summary: dict[str, Any]) -> int | None:
    job_summaries = summary.get("job_summaries")
    if isinstance(job_summaries, list) and all(isinstance(job, dict) for job in job_summaries):
        return sum(1 for job in job_summaries if job.get("status") == "done")
    status_counts = summary.get("status_counts")
    if isinstance(status_counts, dict) and _is_non_negative_int(status_counts.get("done")):
        return int(status_counts["done"])
    return None


def _summary_blocked_jobs_count(summary: dict[str, Any]) -> int | None:
    job_summaries = summary.get("job_summaries")
    if isinstance(job_summaries, list) and all(isinstance(job, dict) for job in job_summaries):
        return sum(1 for job in job_summaries if job.get("status") == "blocked")
    status_counts = summary.get("status_counts")
    if isinstance(status_counts, dict) and _is_non_negative_int(status_counts.get("blocked")):
        return int(status_counts["blocked"])
    return None


def _validate_bvsg_pack_cost_boundary(text: str, summary: dict[str, Any], issues: list[str]) -> None:
    cost = summary.get("cost")
    if not isinstance(cost, dict):
        return
    if not all(key in cost for key in ("video_minutes", "ocr_entries", "vlm_calls")):
        return
    expected = (
        f"Batch cost: video_minutes={cost['video_minutes']}, "
        f"supplied_ocr_entries={cost['ocr_entries']}, "
        f"vlm_calls={cost['vlm_calls']}."
    )
    if expected not in text:
        issues.append(f"Batch cost must render supplied_ocr_entries={cost['ocr_entries']}")


def _cost_field(payload: dict[str, Any], field: str, issues: list[str]) -> dict[str, Any] | None:
    value = payload.get(field.rsplit(".", 1)[-1])
    if not isinstance(value, dict):
        issues.append(f"{field} must be an object")
        return None
    for cost_field in sorted(_VIDEO_V2_BATCH_COST_FIELDS):
        if not _is_non_negative_number(value.get(cost_field)):
            issues.append(f"{field}.{cost_field} must be a non-negative number")
    if not all(_is_non_negative_number(value.get(cost_field)) for cost_field in _VIDEO_V2_BATCH_COST_FIELDS):
        return None
    return value


def _is_non_negative_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def _require_non_negative_int(payload: dict[str, Any], field: str, issues: list[str]) -> None:
    value: Any = payload
    for part in field.split("."):
        if not isinstance(value, dict) or part not in value:
            issues.append(f"{field} must be a non-negative integer")
            return
        value = value[part]
    if not _is_non_negative_int(value):
        issues.append(f"{field} must be a non-negative integer")


def _require_count_map(payload: dict[str, Any], field: str, issues: list[str]) -> None:
    value = payload.get(field)
    if not isinstance(value, dict):
        issues.append(f"{field} must be an object")
        return
    for key, count in value.items():
        if not isinstance(key, str) or not key:
            issues.append(f"{field} keys must be non-empty strings")
        if not _is_non_negative_int(count):
            issues.append(f"{field}.{key} must be a non-negative integer")


def _require_map_total(
    payload: dict[str, Any],
    fields: set[str],
    expected_total: int,
    total_field: str,
    issues: list[str],
) -> None:
    for field in sorted(fields):
        value = payload.get(field)
        if isinstance(value, dict) and all(_is_non_negative_int(count) for count in value.values()):
            actual_total = sum(value.values())
            if actual_total != expected_total:
                issues.append(f"{field} counts must sum to {total_field}")


def _require_complement_total(
    payload: dict[str, Any],
    present_field: str,
    missing_field: str,
    expected_total: int,
    total_field: str,
    issues: list[str],
) -> None:
    present = payload.get(present_field)
    missing = payload.get(missing_field)
    if _is_non_negative_int(present) and _is_non_negative_int(missing) and present + missing != expected_total:
        issues.append(f"{present_field} + {missing_field} must equal {total_field}")


def _default_expected_evidence(project_root: Path) -> list[Path]:
    outputs_dir = StudySettings.from_project_root(project_root).outputs_dir
    base = outputs_dir / "lightweight"
    video_base = outputs_dir / "video"
    return [
        base / "all_sources_summary.json",
        base / "all_sources_queue.json",
        base / "amara_local_integration_evidence.json",
        base / "amara_local_all_sources_asset_query.json",
        base / "g_liquigen_azielarts_payload_query.json",
        base / "ark_pdf_text_layer_learning_evidence.json",
        base / "ark_pdf_template_query_vat_houdini.json",
        base / "redefinefx_template_query_water_attack.json",
        base / "redefinefx_embedding_fallback_query.json",
        base / "g_liquigen_template_query_material_lookdev.json",
        base / "g_liquigen_azielarts_uproject_learning_evidence.json",
        base / "g_liquigen_azielarts_uproject_manifest.json",
        base / "houdini_best_effort_inspection_evidence.json",
        base / "houdini_duplicate_layout_report.json",
        base / "redefinefx_archive_reports" / "summary.json",
        base / "moon_archive_reports" / "summary.json",
        base / "ark_archive_reports" / "summary.json",
        base / "all_sources_archive_reports" / "summary.json",
        base / "g_liquigen_incremental_summary_first.json",
        base / "g_liquigen_incremental_summary_second.json",
        base / "store_refresh_cards_summary.json",
        base / "store_stats_summary.json",
        base / "typed_asset_details_query.json",
        base / "g_liquigen_script_reference_details_query.json",
        base / "plugin_asset_details_query_fixture.json",
        video_base / "phase_v2_batch_process_mixed_summary.json",
        video_base / "VIDEO-V2-batch-acceptance-pack.md",
    ]


def _overall_status(checks: list[AuditCheck]) -> str:
    if any(check.status == "fail" for check in checks):
        return "fail"
    if any(check.status == "warn" for check in checks):
        return "warn"
    return "pass"


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def write_audit_json(path: str | Path, report: QualityAuditReport) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")


def write_audit_markdown(path: str | Path, report: QualityAuditReport) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report.to_markdown(), encoding="utf-8")
