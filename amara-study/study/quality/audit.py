"""Local quality/IP audit for Study evidence and runtime safety."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from study.config import StudySettings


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
    if not isinstance(payload, dict):
        return f"non_object: {path}"
    return None


def _default_expected_evidence(project_root: Path) -> list[Path]:
    outputs_dir = StudySettings.from_project_root(project_root).outputs_dir
    base = outputs_dir / "lightweight"
    video_base = outputs_dir / "video"
    return [
        base / "all_sources_summary.json",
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
