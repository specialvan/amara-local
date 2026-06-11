"""Acceptance-pack validation for Study audit evidence health."""

from __future__ import annotations

from pathlib import Path
from typing import Any

REQUIRED_AUDIT_CHECKS = (
    "local_first_enabled",
    "external_api_disabled",
    "vlm_disabled",
    "optional_dependency_boundaries",
    "runtime_paths_under_study",
    "gitignore_runtime_ip_patterns",
    "source_dirs_readable",
    "blocker_reports_complete",
    "all_sources_queue_lightweight_scope",
    "all_sources_queue_integrity",
    "all_sources_queue_summary_consistent",
    "all_sources_archive_summary_consistent",
    "all_sources_archive_reports_rollup_consistent",
    "archive_blocker_reports_current",
    "combined_asset_catalog_query_consistent",
    "expected_evidence_present",
    "sensitive_evidence_redacted",
    "incremental_summary_pair_consistent",
    "store_refresh_summary_consistent",
    "store_stats_observability_payload",
    "typed_asset_query_payload_compact",
    "typed_asset_query_matches_store_stats",
    "script_reference_query_payload_compact",
    "script_reference_query_matches_store_stats",
    "ue_manifest_content_origin_summary",
    "store_content_origin_within_manifest",
    "plugin_asset_query_fixture_compact",
    "video_v2_batch_summary_consistent",
    "video_v2_batch_acceptance_pack_complete",
)
AUDIT_CHECKS_ALLOW_EMPTY_EVIDENCE = {
    "local_first_enabled",
    "external_api_disabled",
    "vlm_disabled",
}
AUDIT_CHECKS_ALLOW_NON_OUTPUT_EVIDENCE = {
    "runtime_paths_under_study",
    "gitignore_runtime_ip_patterns",
    "source_dirs_readable",
    "optional_dependency_boundaries",
}
REQUIRED_AUDIT_EVIDENCE_REFS = {
    "all_sources_queue_summary_consistent": (
        "study/outputs/lightweight/all_sources_summary.json",
        "study/outputs/lightweight/all_sources_queue.json",
    ),
    "all_sources_archive_summary_consistent": (
        "study/outputs/lightweight/all_sources_archive_reports/summary.json",
    ),
    "all_sources_archive_reports_rollup_consistent": (
        "study/outputs/lightweight/all_sources_archive_reports/summary.json",
        "study/outputs/lightweight/all_sources_archive_reports",
    ),
    "archive_blocker_reports_current": (
        "study/outputs/lightweight",
        "study/outputs/blockers",
    ),
    "combined_asset_catalog_query_consistent": (
        "study/outputs/lightweight/amara_local_all_sources_asset_query.json",
        "study/outputs/lightweight/asteroids_asset_catalog.json",
        "study/outputs/lightweight/all_sources_asset_catalog.json",
    ),
    "incremental_summary_pair_consistent": (
        "study/outputs/lightweight/g_liquigen_incremental_summary_first.json",
        "study/outputs/lightweight/g_liquigen_incremental_summary_second.json",
    ),
    "typed_asset_query_matches_store_stats": (
        "study/outputs/lightweight/typed_asset_details_query.json",
        "study/outputs/lightweight/store_stats_summary.json",
    ),
    "script_reference_query_matches_store_stats": (
        "study/outputs/lightweight/g_liquigen_script_reference_details_query.json",
        "study/outputs/lightweight/store_stats_summary.json",
    ),
    "store_content_origin_within_manifest": (
        "study/outputs/lightweight/store_stats_summary.json",
        "study/outputs/lightweight/g_liquigen_azielarts_uproject_manifest.json",
    ),
    "video_v2_batch_acceptance_pack_complete": (
        "study/outputs/video/VIDEO-V2-batch-acceptance-pack.md",
        "study/outputs/video/phase_v2_batch_process_mixed_summary.json",
    ),
}


def audit_evidence_issues(audit: Any, *, known_paths: set[str] | None = None) -> list[str]:
    if not isinstance(audit, dict) or not audit:
        return []
    known_paths = known_paths or set()
    issues: list[str] = []
    if audit.get("status") != "pass":
        issues.append(f"audit_status_not_pass: {audit.get('status', 'missing')}")
    checks = audit.get("checks")
    if not isinstance(checks, list):
        issues.append("audit_missing_checks: checks")
        return issues

    by_name: dict[str, list[dict[str, Any]]] = {}
    for index, check in enumerate(checks):
        if not isinstance(check, dict):
            issues.append(f"audit_malformed_check: checks[{index}] non-object")
            continue
        name = check.get("name")
        if not isinstance(name, str) or not name:
            issues.append(f"audit_malformed_check: checks[{index}] missing name")
            continue
        by_name.setdefault(name, []).append(check)

    required_names = set(REQUIRED_AUDIT_CHECKS)
    issues.extend(
        f"audit_duplicate_check: {name}"
        for name in REQUIRED_AUDIT_CHECKS
        if len(by_name.get(name, [])) > 1
    )
    issues.extend(f"audit_missing_check: {name}" for name in REQUIRED_AUDIT_CHECKS if name not in by_name)
    for name in REQUIRED_AUDIT_CHECKS:
        for check in by_name.get(name, []):
            _extend_required_check_issues(name, check, known_paths, issues)
    for name in sorted(by_name):
        if name in required_names:
            continue
        for check in by_name[name]:
            if check.get("status") != "pass":
                issues.append(f"audit_check_not_pass: {name}={check.get('status', 'missing')}")
    return issues


def known_evidence_refs(root: Path, paths: list[Path]) -> set[str]:
    refs: set[str] = set()
    study_root = _study_root(root)
    for path in paths:
        refs.add(_normalize_evidence_ref(path.as_posix()))
        refs.add(_normalize_evidence_ref(str(path)))
        refs.add(_normalize_evidence_ref(_evidence_label(root, path)))
        for base in (root, study_root.parent, study_root):
            try:
                refs.add(_normalize_evidence_ref(path.relative_to(base).as_posix()))
            except ValueError:
                continue
        for prefix in ("study/outputs/", "amara-study/study/outputs/"):
            refs.add(_normalize_evidence_ref(prefix + _evidence_label(root, path)))
    return refs


def existing_required_audit_evidence_paths(root: Path, audit: Any) -> list[Path]:
    if not isinstance(audit, dict):
        return []
    checks = audit.get("checks")
    if not isinstance(checks, list):
        return []
    paths: list[Path] = []
    seen: set[str] = set()
    for check in checks:
        if not isinstance(check, dict) or check.get("name") not in REQUIRED_AUDIT_CHECKS:
            continue
        evidence = check.get("evidence")
        if not isinstance(evidence, list):
            continue
        for item in evidence:
            if not isinstance(item, str) or not item:
                continue
            path = _existing_study_output_ref(root, item)
            if path is None:
                continue
            key = str(path.resolve())
            if key in seen:
                continue
            seen.add(key)
            paths.append(path)
    return paths


def _extend_required_check_issues(
    name: str,
    check: dict[str, Any],
    known_paths: set[str],
    issues: list[str],
) -> None:
    if check.get("status") != "pass":
        issues.append(f"audit_check_not_pass: {name}={check.get('status', 'missing')}")
    detail = check.get("detail")
    if not isinstance(detail, str) or not detail.strip():
        issues.append(f"audit_missing_detail: {name}")
    evidence = check.get("evidence")
    if not isinstance(evidence, list) or any(not isinstance(item, str) or not item for item in evidence):
        issues.append(f"audit_missing_evidence: {name}")
        return
    if not evidence and name not in AUDIT_CHECKS_ALLOW_EMPTY_EVIDENCE:
        issues.append(f"audit_missing_evidence: {name}")
        return
    for required_ref in REQUIRED_AUDIT_EVIDENCE_REFS.get(name, ()):
        if not _evidence_refs_include(evidence, required_ref):
            issues.append(f"audit_missing_required_evidence_ref: {name}={required_ref}")
    if known_paths and name not in AUDIT_CHECKS_ALLOW_NON_OUTPUT_EVIDENCE:
        for item in evidence:
            if _normalize_evidence_ref(item) not in known_paths:
                issues.append(f"audit_unknown_evidence: {name}={item}")


def _existing_study_output_ref(root: Path, value: str) -> Path | None:
    ref = Path(value)
    study_root = _study_root(root)
    candidates = [
        ref,
        root / ref,
        study_root.parent / ref,
        study_root / ref,
        study_root / "outputs" / ref,
    ]
    outputs_root = (study_root / "outputs").resolve()
    for candidate in candidates:
        if not candidate.exists():
            continue
        resolved = candidate.resolve()
        try:
            resolved.relative_to(outputs_root)
        except ValueError:
            continue
        return candidate
    return None


def _study_root(root: Path) -> Path:
    packaged_study_root = root / "amara-study" / "study"
    if packaged_study_root.exists():
        return packaged_study_root
    return root / "study"


def _evidence_label(root: Path, path: Path) -> str:
    study_root = _study_root(root)
    for base in [study_root / "outputs" / "lightweight", study_root / "outputs"]:
        try:
            return path.relative_to(base).as_posix()
        except ValueError:
            continue
    return path.name


def _normalize_evidence_ref(value: str) -> str:
    return value.replace("\\", "/").lstrip("./")


def _evidence_refs_include(evidence: list[Any], required_ref: str) -> bool:
    normalized_required = _normalize_evidence_ref(required_ref)
    return any(
        isinstance(item, str)
        and (
            _normalize_evidence_ref(item) == normalized_required
            or _normalize_evidence_ref(item).endswith(f"/{normalized_required}")
        )
        for item in evidence
    )
