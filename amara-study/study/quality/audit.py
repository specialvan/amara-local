"""Local quality/IP audit for Study evidence and runtime safety."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from study.config import StudySettings

_HEAVY_TYPED_ASSET_RESULT_FIELDS = {"assets", "project_graph"}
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
_STORE_STATS_EMBEDDING_REF_TOTAL_MAP_FIELDS = {"by_embedding_ref_provider"}
_STORE_STATS_PERSISTED_EMBEDDING_TOTAL_MAP_FIELDS = {"by_persisted_embedding_ref_provider"}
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
        _check_incremental_summary_pair(
            settings.outputs_dir / "lightweight" / "g_liquigen_incremental_summary_first.json",
            settings.outputs_dir / "lightweight" / "g_liquigen_incremental_summary_second.json",
        ),
        _check_store_refresh_summary(settings.outputs_dir / "lightweight" / "store_refresh_cards_summary.json"),
        _check_store_stats_payload(settings.outputs_dir / "lightweight" / "store_stats_summary.json"),
        _check_typed_asset_query_payload(settings.outputs_dir / "lightweight" / "typed_asset_details_query.json"),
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

    incomplete: list[str] = []
    for blocker in blocker_files:
        missing = _missing_blocker_fields(blocker)
        if missing:
            incomplete.append(f"{blocker}: missing {', '.join(missing)}")

    if incomplete:
        return AuditCheck(
            name="blocker_reports_complete",
            status="fail",
            detail="Incomplete blocker report(s): " + "; ".join(incomplete),
            evidence=[str(path) for path in blocker_files],
        )
    return AuditCheck(
        name="blocker_reports_complete",
        status="pass",
        detail=f"{len(blocker_files)} blocker report(s) include source, kind, content_hash, and reason.",
        evidence=[str(path) for path in blocker_files],
    )


def _missing_blocker_fields(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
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
    return missing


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
    for path in json_files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError:
            continue
        for key_path in _unredacted_sensitive_paths(payload):
            leaks.append(f"{path}: {key_path}")
    if leaks:
        return AuditCheck(
            name="sensitive_evidence_redacted",
            status="fail",
            detail="Unredacted sensitive value(s) in evidence: " + "; ".join(leaks),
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
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if not text.strip():
        return f"empty: {path}"
    if path.suffix.lower() in {".md", ".txt"}:
        return None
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


def _check_all_sources_queue_scope(path: Path) -> AuditCheck:
    name = "all_sources_queue_lightweight_scope"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="All-source lightweight queue is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"All-source lightweight queue must be valid JSON: {exc.msg}.",
            evidence=[str(path)],
        )
    if not isinstance(payload, list):
        return AuditCheck(
            name=name,
            status="fail",
            detail="All-source lightweight queue must be a JSON array.",
            evidence=[str(path)],
        )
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
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"All-source lightweight queue must be valid JSON: {exc.msg}.",
            evidence=[str(path)],
        )
    if not isinstance(payload, list):
        return AuditCheck(
            name=name,
            status="fail",
            detail="All-source lightweight queue must be a JSON array.",
            evidence=[str(path)],
        )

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
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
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


def _check_typed_asset_query_payload(path: Path) -> AuditCheck:
    name = "typed_asset_query_payload_compact"
    if not path.exists():
        return AuditCheck(
            name=name,
            status="pass",
            detail="Typed asset query artifact is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"Typed asset query artifact is invalid JSON: {exc.msg}.",
            evidence=[str(path)],
        )
    if not isinstance(payload, dict):
        return AuditCheck(
            name=name,
            status="fail",
            detail="Typed asset query artifact must be a JSON object.",
            evidence=[str(path)],
        )
    results = payload.get("results")
    if not isinstance(results, list) or not results:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Typed asset query artifact must include a non-empty results list.",
            evidence=[str(path)],
        )

    issues: list[str] = []
    details_count = 0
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
        for detail_index, detail in enumerate(details):
            if not isinstance(detail, dict):
                issues.append(f"results[{index}].asset_details[{detail_index}] is not an object")
                continue
            for required_field in ("reference", "source", "inferred_type"):
                if not isinstance(detail.get(required_field), str) or not detail.get(required_field):
                    issues.append(
                        f"results[{index}].asset_details[{detail_index}].{required_field} must be a non-empty string"
                    )

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Typed asset query artifact must stay compact and filterable: " + "; ".join(issues),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail=(
            f"Typed asset query artifact is compact: {len(results)} result(s), {details_count} asset detail(s), "
            "no heavyweight result fields."
        ),
        evidence=[str(path)],
    )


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
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"Store refresh summary is invalid JSON: {exc.msg}.",
            evidence=[str(path)],
        )
    if not isinstance(payload, dict):
        return AuditCheck(
            name=name,
            status="fail",
            detail="Store refresh summary must be a JSON object.",
            evidence=[str(path)],
        )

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
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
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
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"Store stats artifact is invalid JSON: {exc.msg}.",
            evidence=[str(path)],
        )
    if not isinstance(payload, dict):
        return AuditCheck(
            name=name,
            status="fail",
            detail="Store stats artifact must be a JSON object.",
            evidence=[str(path)],
        )

    issues: list[str] = []
    for field in sorted(_STORE_STATS_INT_FIELDS):
        _require_non_negative_int(payload, field, issues)
    for field in sorted(_STORE_STATS_COUNT_MAP_FIELDS):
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
        for field in ("cards_with_asset_details", "embedding_refs_total", "persisted_embeddings_total"):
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
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        return AuditCheck(
            name=name,
            status="fail",
            detail=f"Video V2 batch summary is invalid JSON: {exc.msg}.",
            evidence=[str(path)],
        )
    if not isinstance(payload, dict):
        return AuditCheck(
            name=name,
            status="fail",
            detail="Video V2 batch summary must be a JSON object.",
            evidence=[str(path)],
        )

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
        return AuditCheck(
            name=name,
            status="pass",
            detail="Video V2 batch acceptance pack is not present; expected evidence handles required coverage.",
            evidence=[str(path)],
        )
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if not text.strip():
        return AuditCheck(
            name=name,
            status="fail",
            detail="Video V2 batch acceptance pack must be non-empty.",
            evidence=[str(path)],
        )

    rows = _parse_bvsg_rows(text)
    issues: list[str] = []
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

    if issues:
        return AuditCheck(
            name=name,
            status="fail",
            detail="Video V2 batch acceptance pack must prove all BVSG gates: " + "; ".join(issues),
            evidence=[str(path)],
        )
    return AuditCheck(
        name=name,
        status="pass",
        detail="Video V2 batch acceptance pack is complete and matches summary: BVSG1-BVSG7 pass; vlm_calls=0.",
        evidence=[str(path)],
    )


def _parse_bvsg_rows(markdown: str) -> dict[str, tuple[str, str]]:
    rows: dict[str, tuple[str, str]] = {}
    for line in markdown.splitlines():
        if "BVSG" not in line or "|" not in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        gate = cells[0].strip("`")
        if not re.fullmatch(r"BVSG[1-7]", gate):
            continue
        status = cells[1].strip("`")
        evidence = cells[2].strip()
        rows[gate] = (status, evidence)
    return rows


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
    if isinstance(status_counts, dict) and all(_is_non_negative_int(value) for value in status_counts.values()):
        expected_counts = json.dumps(status_counts, ensure_ascii=False, sort_keys=True)
        expected = f"status_counts={expected_counts}"
        if rows.get("BVSG5", ("", ""))[1] != expected:
            issues.append(f"BVSG5 evidence must match status_counts={expected_counts}")
    if isinstance(cost, dict) and _is_non_negative_int(cost.get("vlm_calls")):
        expected = f"vlm_calls={cost['vlm_calls']}"
        if rows.get("BVSG7", ("", ""))[1] != expected:
            issues.append(f"BVSG7 evidence must match {expected}")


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
