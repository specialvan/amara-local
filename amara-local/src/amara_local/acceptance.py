"""Acceptance pack generation for amara_local V1 review evidence."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Iterable

from amara_local.backends.risk_registry import (
    DEFAULT_RISK_ONLY_BACKEND_IDS,
    risk_only_backend_ids,
    validate_backend_risk_register,
)
from amara_local.backends.types import classify_tool
from amara_local.orchestrate.planner import build_operation_plan
from amara_local.orchestrate.solver import compute_placement
from amara_local.safety import assert_plan_safe


PASS = "pass"
PARTIAL = "partial"
MISSING = "missing"
NOT_PASSED = "not_passed"


def build_acceptance_pack(
    *,
    pytest_result: str = "",
    coverage_result: str = "",
    manifest_path: str | Path | None = None,
    screenshot_paths: Iterable[str | Path] | None = None,
    blocker_report_paths: Iterable[str | Path] | None = None,
    retrieval_demo_path: str | Path | None = None,
    kb_query_path: str | Path | None = None,
    plan_path: str | Path | None = None,
    dry_run_report_path: str | Path | None = None,
    seed_comparison_path: str | Path | None = None,
    safety_checklist_path: str | Path | None = None,
    live_execution: bool = False,
) -> dict[str, Any]:
    """Build a conservative PRD G1-G8 acceptance pack summary."""
    evidence = _evidence(
        manifest_path=manifest_path,
        screenshot_paths=screenshot_paths,
        blocker_report_paths=blocker_report_paths,
        retrieval_demo_path=retrieval_demo_path,
        kb_query_path=kb_query_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_comparison_path,
        safety_checklist_path=safety_checklist_path,
    )
    gates = _gates(
        pytest_result=pytest_result,
        coverage_result=coverage_result,
        evidence=evidence,
        live_execution=live_execution,
    )
    summary = {
        "overall_status": (
            "ready" if all(gate["status"] == PASS for gate in gates) else "not_ready"
        ),
        "passed_gates": sum(1 for gate in gates if gate["status"] == PASS),
        "total_gates": len(gates),
    }
    pack = {
        "pack_type": "amara_local.v1_acceptance_pack",
        "summary": summary,
        "gates": gates,
        "evidence": evidence,
    }
    pack["markdown"] = _markdown(pack)
    return pack


def write_acceptance_pack(pack: dict[str, Any], output_path: str | Path) -> Path:
    """Write the pack markdown to disk and return the destination path."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(pack["markdown"]), encoding="utf-8")
    return path


def build_seed_comparison(
    shot_spec: dict[str, Any],
    *,
    anchor: Any = (0.0, 0.0, 0.0),
    seed: int = 0,
    run_count: int = 2,
) -> dict[str, Any]:
    """Generate deterministic same-seed plan evidence for G7 reproducibility."""
    if run_count < 2:
        raise ValueError("run_count must be at least 2")

    runs = [
        _seed_comparison_run(
            shot_spec,
            anchor=anchor,
            seed=seed,
            run_index=run_index,
        )
        for run_index in range(1, run_count + 1)
    ]
    operation_plan_match = len(
        {run["operation_plan_hash"] for run in runs}
    ) == 1
    placement_match = len({run["placement_hash"] for run in runs}) == 1

    return {
        "evidence_type": "amara_local.v1_seed_comparison",
        "status": "passed" if operation_plan_match and placement_match else "failed",
        "shot_id": shot_spec.get("shot_id"),
        "seed": seed,
        "anchor": _location(anchor),
        "run_count": run_count,
        "matching": {
            "operation_plan": operation_plan_match,
            "placements": placement_match,
        },
        "runs": runs,
    }


def write_seed_comparison(
    comparison: dict[str, Any],
    output_path: str | Path,
) -> Path:
    """Write seed comparison JSON to disk and return the destination path."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def build_v2_readiness_pack(
    *,
    backend_inventory_paths: Iterable[str | Path] | None = None,
    backend_parity_report_path: str | Path | None = None,
    escape_hatch_report_path: str | Path | None = None,
    enabled_backend_ids: Iterable[str] | None = None,
    planner_evidence_paths: Iterable[str | Path] | None = None,
    context_evidence_paths: Iterable[str | Path] | None = None,
    risk_register_paths: Iterable[str | Path] | None = None,
) -> dict[str, Any]:
    """Build a conservative PRD-v2 G9-G11 readiness summary."""
    evidence = _v2_evidence(
        backend_inventory_paths=backend_inventory_paths,
        backend_parity_report_path=backend_parity_report_path,
        escape_hatch_report_path=escape_hatch_report_path,
        enabled_backend_ids=enabled_backend_ids,
        planner_evidence_paths=planner_evidence_paths,
        context_evidence_paths=context_evidence_paths,
        risk_register_paths=risk_register_paths,
    )
    gates = _v2_gates(evidence)
    policy_gaps = _v2_policy_gaps(evidence)
    summary = {
        "overall_status": (
            "ready"
            if all(gate["status"] == PASS for gate in gates) and not policy_gaps
            else "not_ready"
        ),
        "passed_gates": sum(1 for gate in gates if gate["status"] == PASS),
        "total_gates": len(gates),
    }
    if policy_gaps:
        summary["policy_gaps"] = policy_gaps
    pack = {
        "pack_type": "amara_local.v2_readiness_pack",
        "summary": summary,
        "gates": gates,
        "evidence": evidence,
    }
    pack["markdown"] = _v2_markdown(pack)
    return pack


def write_v2_readiness_pack(pack: dict[str, Any], output_path: str | Path) -> Path:
    """Write the V2 readiness pack markdown to disk."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(pack["markdown"]), encoding="utf-8")
    return path


def build_v2_escape_hatch_probe_plan(
    *,
    shot_id: str = "V2_G11_ESCAPE_HATCH_CONTROL",
) -> dict[str, Any]:
    """Build a plan that must be blocked by execute preflight for G11 evidence."""
    plan = {
        "plan_type": "amara_local.operation_plan",
        "mode": "dry_run",
        "shot_id": shot_id,
        "writes": [
            {
                "path": f"/Game/AI_Drafts/Reports/{shot_id}",
                "asserted_scope": True,
            }
        ],
        "operations": [
            {
                "kind": "run_python_escape_hatch_probe",
                "tool": "execute_python_code",
                "arguments": {"code": "print('must not execute')"},
            }
        ],
        "rollback": {
            "new_actors": [],
            "assets": [],
            "transform_snapshots": [],
        },
        "requires_human_review": ["escape_hatch_control"],
    }
    assert_plan_safe(plan)
    return plan


def discover_v2_readiness_evidence(
    evidence_root: str | Path,
) -> dict[str, Any]:
    """Find V2 readiness evidence artifacts under an outputs-style root."""
    root = Path(evidence_root)
    inventory_paths = sorted(root.glob("mcp-backends/*/inventory.json"))
    json_paths = sorted(root.rglob("*.json"))
    reports = sorted(root.rglob("report.json"))
    return {
        "backend_inventory_paths": inventory_paths,
        "backend_parity_report_path": _first_matching_report(
            reports,
            _is_official_backend_parity_report,
        ),
        "escape_hatch_report_path": _first_matching_report(
            reports,
            _is_escape_hatch_blocker_report,
        ),
        "planner_evidence_paths": _matching_json_paths(
            json_paths,
            _is_r3_planner_evidence,
        ),
        "context_evidence_paths": _matching_json_paths(
            json_paths,
            _is_r3_context_evidence,
        ),
        "risk_register_paths": _matching_json_paths(
            json_paths,
            _is_backend_risk_register,
        ),
    }


def discover_acceptance_evidence(
    evidence_root: str | Path,
) -> dict[str, Any]:
    """Find V1 acceptance evidence artifacts under an outputs-style root."""
    root = Path(evidence_root)
    manifest_path = _first_v1_manifest(root)
    json_paths = sorted(root.rglob("*.json"))
    reports = sorted(root.rglob("report.json"))
    kb_query_path, plan_path = _v1_kb_plan_paths(root, manifest_path, json_paths)
    return {
        "manifest_path": manifest_path,
        "screenshot_paths": _v1_screenshot_paths(root, manifest_path),
        "blocker_report_paths": _v1_blocker_report_paths(root),
        "retrieval_demo_path": _first_valid_named_json(
            json_paths,
            ["retrieval"],
            _retrieval_demo_passed,
        ),
        "kb_query_path": kb_query_path,
        "plan_path": plan_path,
        "dry_run_report_path": _first_v1_dry_run_report(reports),
        "seed_comparison_path": _first_valid_named_json(
            json_paths,
            ["seed_compare", "seed-comparison"],
            _seed_comparison_passed,
        ),
        "safety_checklist_path": _first_valid_named_json(
            json_paths,
            ["safety_checklist", "safety-checklist"],
            _safety_checklist_passed,
        ),
    }


def _first_v1_manifest(root: Path) -> Path | None:
    manifests = sorted(root.rglob("manifest.json"))
    if not manifests:
        return None
    ranked = sorted(
        manifests,
        key=lambda path: _v1_manifest_rank(path, root),
        reverse=True,
    )
    return ranked[0]


def _v1_manifest_rank(path: Path, root: Path) -> tuple[int, int, int]:
    payload = _load_json(path)
    if not isinstance(payload, dict):
        return (0, 0, 0)
    execute_score = 1 if payload.get("mode") == "execute" else 0
    blocker_free_score = 1 if _manifest_blocker_free(payload) else 0
    screenshot_score = sum(
        1
        for value in _string_list(payload.get("screenshots"))
        if _resolve_v1_evidence_path(value, root, path.parent).exists()
    )
    return (execute_score, blocker_free_score, screenshot_score)


def _v1_kb_plan_paths(
    root: Path,
    manifest_path: Path | None,
    json_paths: list[Path],
) -> tuple[Path | None, Path | None]:
    kb_paths = _valid_named_json_paths(
        json_paths,
        ["kb_query", "kb-query"],
        _kb_query_passed,
    )
    plan_paths = _v1_plan_candidates(root, manifest_path, json_paths)
    for plan_path in plan_paths:
        plan_evidence = _path_evidence(plan_path)
        for kb_path in kb_paths:
            if _knowledge_card_link_passed(_path_evidence(kb_path), plan_evidence):
                return kb_path, plan_path

    return (
        _first_valid_named_json(json_paths, ["kb_query", "kb-query"], _kb_query_passed),
        plan_paths[0] if plan_paths else _first_v1_plan_match(root, manifest_path, json_paths),
    )


def _v1_plan_candidates(
    root: Path,
    manifest_path: Path | None,
    json_paths: list[Path],
) -> list[Path]:
    candidates: list[Path] = []
    manifest_plan_path = _first_v1_manifest_plan_match(root, manifest_path)
    if manifest_plan_path is not None:
        candidates.append(manifest_plan_path)
    candidates.extend(
        _valid_named_json_paths(
            json_paths,
            ["plan"],
            _plan_technique_provenance_passed,
        )
    )
    return _dedupe_paths(candidates)


def _first_v1_plan_match(
    root: Path,
    manifest_path: Path | None,
    json_paths: list[Path],
) -> Path | None:
    return _first_v1_manifest_plan_match(root, manifest_path) or _first_valid_named_json(
        json_paths,
        ["plan"],
        _plan_technique_provenance_passed,
    )


def _first_v1_manifest_plan_match(
    root: Path,
    manifest_path: Path | None,
) -> Path | None:
    if manifest_path is not None:
        payload = _load_json(manifest_path)
        if isinstance(payload, dict):
            plan_path_text = str(payload.get("plan_path") or "")
            if plan_path_text:
                plan_path = _resolve_v1_evidence_path(
                    plan_path_text,
                    root,
                    manifest_path.parent,
                )
                if plan_path.exists() and _plan_technique_provenance_passed(
                    _path_evidence(plan_path)
                ):
                    return plan_path
    return None


def _v1_screenshot_paths(root: Path, manifest_path: Path | None) -> list[Path]:
    paths: list[Path] = []
    if manifest_path is not None:
        payload = _load_json(manifest_path)
        if isinstance(payload, dict):
            for value in _string_list(payload.get("screenshots")):
                paths.append(
                    _resolve_v1_evidence_path(
                        value,
                        root,
                        manifest_path.parent,
                    )
                )
            return _dedupe_paths(path for path in paths if path.exists())

    paths.extend(
        path
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    return _dedupe_paths(path for path in paths if path.exists())


def _v1_blocker_report_paths(root: Path) -> list[Path]:
    return _dedupe_paths(
        path
        for path in sorted(root.rglob("*.md"))
        if path.parent.name.lower() == "blockers"
        or "blocker" in path.name.lower()
    )


def _first_named_json(paths: list[Path], tokens: list[str]) -> Path | None:
    for path in paths:
        normalized = path.name.lower()
        if any(token in normalized for token in tokens):
            return path
    return None


def _first_valid_named_json(
    paths: list[Path],
    tokens: list[str],
    validator: Any,
) -> Path | None:
    first_match = _first_named_json(paths, tokens)
    for path in paths:
        normalized = path.name.lower()
        if any(token in normalized for token in tokens) and validator(
            _path_evidence(path)
        ):
            return path
    return first_match


def _valid_named_json_paths(
    paths: list[Path],
    tokens: list[str],
    validator: Any,
) -> list[Path]:
    return [
        path
        for path in paths
        if any(token in path.name.lower() for token in tokens)
        and validator(_path_evidence(path))
    ]


def _resolve_v1_evidence_path(value: str, root: Path, base: Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    for candidate in (base / path, root / path, path):
        if candidate.exists():
            return candidate
    return base / path


def _dedupe_paths(paths: Iterable[Path]) -> list[Path]:
    result: list[Path] = []
    seen: set[str] = set()
    for path in paths:
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        result.append(path)
    return result


def _evidence(
    *,
    manifest_path: str | Path | None,
    screenshot_paths: Iterable[str | Path] | None,
    blocker_report_paths: Iterable[str | Path] | None,
    retrieval_demo_path: str | Path | None,
    kb_query_path: str | Path | None,
    plan_path: str | Path | None,
    dry_run_report_path: str | Path | None,
    seed_comparison_path: str | Path | None,
    safety_checklist_path: str | Path | None,
) -> dict[str, Any]:
    manifest = _path_evidence(manifest_path)
    screenshots = [_path_evidence(path) for path in (screenshot_paths or [])]
    blockers = [_path_evidence(path) for path in (blocker_report_paths or [])]
    return {
        "manifest": manifest,
        "screenshots": screenshots,
        "blocker_reports": blockers,
        "retrieval_demo": _path_evidence(retrieval_demo_path),
        "kb_query": _path_evidence(kb_query_path),
        "plan": _path_evidence(plan_path),
        "dry_run_report": _path_evidence(dry_run_report_path),
        "seed_comparison": _path_evidence(seed_comparison_path),
        "safety_checklist": _path_evidence(safety_checklist_path),
    }


def _path_evidence(path: str | Path | None) -> dict[str, Any]:
    if path is None or str(path) == "":
        return {"path": "", "exists": False}
    evidence_path = Path(path)
    return {
        "path": str(evidence_path),
        "exists": evidence_path.exists(),
    }


def _gates(
    *,
    pytest_result: str,
    coverage_result: str,
    evidence: dict[str, Any],
    live_execution: bool,
) -> list[dict[str, str]]:
    manifest_exists = evidence["manifest"]["exists"]
    execute_manifest_mode_passed = _execute_manifest_mode_passed(
        evidence["manifest"]
    )
    manifest_blocker_free = _execute_manifest_blocker_free(evidence["manifest"])
    execute_manifest_passed = (
        execute_manifest_mode_passed and manifest_blocker_free
    )
    manifest_screenshot_passed = _manifest_screenshot_passed(evidence["manifest"])
    screenshot_exists = any(item["exists"] for item in evidence["screenshots"])
    blocker_exists = any(item["exists"] for item in evidence["blocker_reports"])
    blocker_passed = any(
        _blocker_report_passed(item)
        for item in evidence["blocker_reports"]
    )
    retrieval_exists = evidence["retrieval_demo"]["exists"]
    retrieval_passed = _retrieval_demo_passed(evidence["retrieval_demo"])
    kb_exists = evidence["kb_query"]["exists"]
    kb_passed = _kb_query_passed(evidence["kb_query"])
    plan_exists = evidence["plan"]["exists"]
    plan_passed = _plan_technique_provenance_passed(evidence["plan"])
    knowledge_link_passed = _knowledge_card_link_passed(
        evidence["kb_query"],
        evidence["plan"],
    )
    plan_boundary_passed = _plan_boundary_passed(evidence["plan"])
    unsafe_plan = plan_exists and not plan_boundary_passed
    dry_run_report_exists = evidence["dry_run_report"]["exists"]
    dry_run_report_passed = _dry_run_report_passed(evidence["dry_run_report"])
    seed_exists = evidence["seed_comparison"]["exists"]
    seed_passed = _seed_comparison_passed(evidence["seed_comparison"])
    safety_checklist_exists = evidence["safety_checklist"]["exists"]
    safety_checklist_passed = _safety_checklist_passed(
        evidence["safety_checklist"]
    )
    pytest_passed = _pytest_result_passed(pytest_result)
    coverage_passed = _coverage_result_passed(coverage_result)
    quality_passed = pytest_passed and coverage_passed and safety_checklist_passed
    quality_failed = (
        (bool(pytest_result) and not pytest_passed)
        or (bool(coverage_result) and not coverage_passed)
        or (safety_checklist_exists and not safety_checklist_passed)
    )
    invalid_manifest = manifest_exists and not execute_manifest_mode_passed
    blocked_manifest = execute_manifest_mode_passed and not manifest_blocker_free
    invalid_manifest_screenshot = (
        execute_manifest_passed and screenshot_exists and not manifest_screenshot_passed
    )
    live_ready = (
        live_execution
        and execute_manifest_passed
        and screenshot_exists
        and manifest_screenshot_passed
    )

    return [
        {
            "gate": "G1 Boundary",
            "status": (
                PASS
                if pytest_passed and not unsafe_plan
                else NOT_PASSED
                if pytest_result or unsafe_plan
                else MISSING
            ),
            "evidence": "; ".join(
                item
                for item in (pytest_result, evidence["plan"]["path"])
                if item
            ),
            "gap": (
                ""
                if pytest_passed and not unsafe_plan
                else "plan boundary evidence did not pass"
                if unsafe_plan
                else "pytest evidence did not pass"
                if pytest_result
                else "scoped safety test evidence is required"
            ),
        },
        {
            "gate": "G2 Evidence",
            "status": (
                PASS
                if live_ready and dry_run_report_passed
                else NOT_PASSED
                if invalid_manifest
                else NOT_PASSED
                if blocked_manifest
                else NOT_PASSED
                if invalid_manifest_screenshot
                else NOT_PASSED
                if dry_run_report_exists and not dry_run_report_passed
                else MISSING
                if not dry_run_report_exists
                else (PARTIAL if manifest_exists and screenshot_exists else MISSING)
            ),
            "evidence": _paths(
                [
                    evidence["dry_run_report"],
                    evidence["manifest"],
                    *evidence["screenshots"],
                ]
            ),
            "gap": (
                ""
                if live_ready and dry_run_report_passed
                else "execute-mode manifest evidence is required"
                if invalid_manifest
                else "execute manifest contains blockers"
                if blocked_manifest
                else "manifest screenshot evidence is required"
                if invalid_manifest_screenshot
                else "dry-run report evidence did not pass"
                if dry_run_report_exists and not dry_run_report_passed
                else "dry-run report evidence is required"
                if not dry_run_report_exists and manifest_exists and screenshot_exists
                else "live execution flag is required"
                if manifest_exists and screenshot_exists
                else "manifest, dry-run report, and screenshot evidence are required"
            ),
        },
        {
            "gate": "G3 Retrieval",
            "status": (
                PASS
                if retrieval_passed
                else (NOT_PASSED if retrieval_exists else MISSING)
            ),
            "evidence": evidence["retrieval_demo"]["path"],
            "gap": (
                ""
                if retrieval_passed
                else "retrieval demo evidence did not include visual asset results"
                if retrieval_exists
                else "retrieval demo output is required"
            ),
        },
        {
            "gate": "G4 Knowledge",
            "status": (
                PASS
                if kb_passed and plan_passed and knowledge_link_passed
                else MISSING
                if kb_passed and not plan_exists
                else NOT_PASSED
                if kb_passed and plan_exists
                else (NOT_PASSED if kb_exists else MISSING)
            ),
            "evidence": _paths([evidence["kb_query"], evidence["plan"]]),
            "gap": (
                ""
                if kb_passed and plan_passed and knowledge_link_passed
                else "plan technique provenance evidence is required"
                if kb_passed and not plan_exists
                else "plan technique provenance evidence did not pass"
                if kb_passed and plan_exists and not plan_passed
                else "plan technique provenance did not match KB query evidence"
                if kb_passed and plan_exists
                else "KB query evidence did not include technique cards"
                if kb_exists
                else "KB query output is required"
            ),
        },
        {
            "gate": "G5 End-to-end",
            "status": PASS if live_ready else NOT_PASSED,
            "evidence": _paths([evidence["manifest"], *evidence["screenshots"]]),
            "gap": (
                ""
                if live_ready
                else "execute-mode manifest evidence is required"
                if invalid_manifest
                else "execute manifest contains blockers"
                if blocked_manifest
                else "manifest screenshot evidence is required"
                if invalid_manifest_screenshot
                else "live UE execution evidence is required"
            ),
        },
        {
            "gate": "G6 Quality",
            "status": (
                PASS
                if quality_passed
                else (NOT_PASSED if quality_failed else MISSING)
            ),
            "evidence": "; ".join(
                item
                for item in (
                    pytest_result,
                    coverage_result,
                    evidence["safety_checklist"]["path"],
                )
                if item
            ),
            "gap": _quality_gap(
                pytest_result=pytest_result,
                coverage_result=coverage_result,
                safety_checklist_exists=safety_checklist_exists,
                safety_checklist_passed=safety_checklist_passed,
                pytest_passed=pytest_passed,
                coverage_passed=coverage_passed,
            ),
        },
        {
            "gate": "G7 Reproducibility",
            "status": (
                PASS
                if seed_passed
                else (NOT_PASSED if seed_exists else MISSING)
            ),
            "evidence": evidence["seed_comparison"]["path"],
            "gap": (
                ""
                if seed_passed
                else "seed comparison evidence did not pass"
                if seed_exists
                else "two-seed comparison evidence is required"
            ),
        },
        {
            "gate": "G8 Resilience",
            "status": PASS if blocker_passed else (NOT_PASSED if blocker_exists else MISSING),
            "evidence": _paths(evidence["blocker_reports"]),
            "gap": (
                ""
                if blocker_passed
                else "blocker report evidence did not describe failure handling"
                if blocker_exists
                else "blocker/failure-injection report is required"
            ),
        },
    ]


def _execute_manifest_mode_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False
    payload = _load_json(Path(str(evidence.get("path") or "")))
    return isinstance(payload, dict) and payload.get("mode") == "execute"


def _execute_manifest_blocker_free(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False
    payload = _load_json(Path(str(evidence.get("path") or "")))
    return isinstance(payload, dict) and _manifest_blocker_free(payload)


def _manifest_blocker_free(payload: dict[str, Any]) -> bool:
    blockers = payload.get("blockers")
    return isinstance(blockers, list) and not blockers


def _manifest_screenshot_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False

    manifest_path = Path(str(evidence.get("path") or ""))
    payload = _load_json(manifest_path)
    if not isinstance(payload, dict):
        return False

    return any(
        _resolve_v1_evidence_path(
            value,
            manifest_path.parent,
            manifest_path.parent,
        ).exists()
        for value in _string_list(payload.get("screenshots"))
    )


def _dry_run_report_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False
    report_path = Path(str(evidence.get("path") or ""))
    payload = _load_json(report_path)
    return _dry_run_report_payload_passed(payload, report_path)


def _dry_run_report_payload_passed(
    payload: Any,
    report_path: Path | None = None,
) -> bool:
    if not isinstance(payload, dict):
        return False

    planned_writes = payload.get("planned_writes")
    operations = payload.get("operations")
    manifest = payload.get("manifest")
    blockers = payload.get("blockers")
    if not _dry_run_manifest_file_passed(payload, report_path):
        return False
    if "manifest" in payload and manifest is not None and not isinstance(manifest, dict):
        return False
    if isinstance(manifest, dict) and manifest.get("mode") != "dry_run":
        return False

    return (
        payload.get("status") == "dry_run"
        and payload.get("execute") is False
        and isinstance(planned_writes, list)
        and len(planned_writes) > 0
        and _planned_writes_safe(planned_writes)
        and isinstance(operations, list)
        and len(operations) > 0
        and isinstance(blockers, list)
        and len(blockers) == 0
    )


def _dry_run_manifest_file_passed(
    payload: dict[str, Any],
    report_path: Path | None,
) -> bool:
    manifest_path_text = payload.get("manifest_path")
    if not isinstance(manifest_path_text, str) or not manifest_path_text.strip():
        return False

    manifest_path = _resolve_dry_run_manifest_path(manifest_path_text, report_path)
    if not manifest_path.exists() or not manifest_path.is_file():
        return False

    manifest = _load_json(manifest_path)
    return (
        isinstance(manifest, dict)
        and manifest.get("mode") == "dry_run"
        and _manifest_blocker_free(manifest)
    )


def _resolve_dry_run_manifest_path(
    value: str,
    report_path: Path | None,
) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path

    bases: list[Path] = []
    if report_path is not None:
        report_base = report_path.parent
        bases.append(report_base)
        bases.extend(report_base.parents)
    bases.extend([Path.cwd(), Path.cwd().parent])

    for base in _dedupe_paths(bases):
        candidate = base / path
        if candidate.exists():
            return candidate
    if path.exists():
        return path
    return (report_path.parent if report_path is not None else Path.cwd()) / path


def _planned_writes_safe(planned_writes: list[Any]) -> bool:
    try:
        assert_plan_safe({"writes": planned_writes})
    except (TypeError, ValueError):
        return False
    return True


def _retrieval_demo_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False

    retrieval_path = Path(str(evidence.get("path") or ""))
    payload = _load_json(retrieval_path)
    if not isinstance(payload, list):
        return False

    return any(
        isinstance(item, dict) and _retrieval_item_passed(item, retrieval_path.parent)
        for item in payload
    )


def _retrieval_item_passed(item: dict[str, Any], evidence_root: Path) -> bool:
    return (
        _item_has_any_field(item, {"asset_path", "path", "name"})
        and _retrieval_item_has_visual_reason(item)
        and _retrieval_item_has_visual_score(item)
        and _retrieval_item_has_thumbnail(item, evidence_root)
        and _retrieval_item_has_bounds(item)
    )


def _retrieval_item_has_visual_reason(item: dict[str, Any]) -> bool:
    for field in ("reason", "rationale", "recommendation_reason"):
        reason = str(item.get(field) or "").strip().lower()
        if reason and ("visual" in reason or "视觉" in reason):
            return True
    return False


def _retrieval_item_has_visual_score(item: dict[str, Any]) -> bool:
    score_breakdown = item.get("score_breakdown")
    if not isinstance(score_breakdown, dict):
        return False
    return bool(_string_list(score_breakdown.get("visual")))


def _retrieval_item_has_thumbnail(item: dict[str, Any], evidence_root: Path) -> bool:
    thumbnail_path = str(item.get("thumbnail_path") or "").strip()
    if not thumbnail_path:
        return False
    return _resolve_v1_evidence_path(
        thumbnail_path,
        evidence_root,
        evidence_root,
    ).is_file()


def _retrieval_item_has_bounds(item: dict[str, Any]) -> bool:
    bounds = item.get("bounds")
    if isinstance(bounds, dict):
        return all(_is_positive_number(bounds.get(axis)) for axis in ("x", "y", "z"))
    if isinstance(bounds, list) and len(bounds) >= 3:
        return all(_is_positive_number(value) for value in bounds[:3])
    return False


def _is_positive_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value)) and float(value) > 0


def _kb_query_passed(evidence: dict[str, Any]) -> bool:
    return bool(_kb_query_card_ids(evidence))


def _kb_query_card_ids(evidence: dict[str, Any]) -> list[str]:
    if not evidence.get("exists"):
        return []
    payload = _load_json(Path(str(evidence.get("path") or "")))
    if not isinstance(payload, list):
        return []
    return _dedupe_strings(
        str(item.get("card_id") or "")
        for item in payload
        if isinstance(item, dict)
    )


def _plan_technique_provenance_passed(evidence: dict[str, Any]) -> bool:
    return bool(_plan_technique_provenance_card_ids(evidence))


def _plan_technique_provenance_card_ids(evidence: dict[str, Any]) -> list[str]:
    if not evidence.get("exists"):
        return []

    payload = _load_json(Path(str(evidence.get("path") or "")))
    if not isinstance(payload, dict):
        return []

    technique_refs = _string_list(payload.get("technique_refs"))
    skill_packs = payload.get("skill_packs")
    if not isinstance(skill_packs, list):
        skill_packs = []

    return _dedupe_strings(
        _plan_skill_pack_provenance_card_id(pack, technique_refs)
        for pack in skill_packs
        if isinstance(pack, dict)
    )


def _plan_skill_pack_provenance_card_id(
    pack: dict[str, Any],
    operation_plan_technique_refs: list[str],
) -> str:
    card_id = str(pack.get("card_id") or "")
    technique_ref = str(pack.get("technique_ref") or "")
    provenance = pack.get("provenance")
    if (
        not card_id
        or not _technique_ref_has_provenance(technique_ref)
        or technique_ref not in operation_plan_technique_refs
        or not isinstance(provenance, dict)
        or provenance.get("kind") != "study.technique_card"
        or str(provenance.get("card_id") or "") != card_id
        or not _plan_skill_pack_source_passed(provenance.get("source"))
    ):
        return ""
    return card_id


def _plan_skill_pack_source_passed(source: Any) -> bool:
    if not isinstance(source, dict):
        return False
    return bool(
        str(source.get("path") or "").strip()
        and (
            str(source.get("time_range") or "").strip()
            or str(source.get("kind") or "").strip()
        )
    )


def _knowledge_card_link_passed(
    kb_evidence: dict[str, Any],
    plan_evidence: dict[str, Any],
) -> bool:
    kb_card_ids = set(_kb_query_card_ids(kb_evidence))
    plan_card_ids = set(_plan_technique_provenance_card_ids(plan_evidence))
    return bool(
        kb_card_ids
        and plan_card_ids
        and kb_card_ids.intersection(plan_card_ids)
    )


def _plan_boundary_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False
    payload = _load_json(Path(str(evidence.get("path") or "")))
    if not isinstance(payload, dict):
        return False
    try:
        assert_plan_safe(payload)
    except (TypeError, ValueError):
        return False
    return True


def _technique_ref_has_provenance(ref: str) -> bool:
    return bool(ref and "@" in ref and "#" in ref)


def _json_list_has_any_field(evidence: dict[str, Any], fields: set[str]) -> bool:
    if not evidence.get("exists"):
        return False
    payload = _load_json(Path(str(evidence.get("path") or "")))
    if not isinstance(payload, list):
        return False
    return any(
        isinstance(item, dict) and _item_has_any_field(item, fields)
        for item in payload
    )


def _item_has_any_field(item: dict[str, Any], fields: set[str]) -> bool:
    return any(str(item.get(field) or "") for field in fields)


def _pytest_result_passed(pytest_result: str) -> bool:
    normalized = pytest_result.lower()
    return bool(re.search(r"\b\d+\s+passed\b", normalized)) and not re.search(
        r"\b\d+\s+(failed|error|errors)\b",
        normalized,
    )


def _coverage_result_passed(coverage_result: str) -> bool:
    percent = _coverage_percent(coverage_result)
    return percent is not None and percent >= 80.0


def _coverage_percent(coverage_result: str) -> float | None:
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*%", coverage_result)
    if not matches:
        return None
    return float(matches[-1])


def _safety_checklist_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False
    payload = _load_json(Path(str(evidence.get("path") or "")))
    if not isinstance(payload, dict):
        return False
    if payload.get("evidence_type") != "amara_local.v1_safety_checklist":
        return False
    if payload.get("status") != "passed":
        return False
    checks = payload.get("checks")
    if not isinstance(checks, dict):
        return False
    return all(checks.get(key) is True for key in _REQUIRED_SAFETY_CHECKS)


_REQUIRED_SAFETY_CHECKS = {
    "write_scope_assertions",
    "protected_asset_guard",
    "dry_run_default",
    "local_embedding_default",
    "no_hardcoded_secrets",
    "local_mode_no_external_egress",
}


def _quality_gap(
    *,
    pytest_result: str,
    coverage_result: str,
    safety_checklist_exists: bool,
    safety_checklist_passed: bool,
    pytest_passed: bool,
    coverage_passed: bool,
) -> str:
    if pytest_passed and coverage_passed and safety_checklist_passed:
        return ""
    if not pytest_result or not coverage_result:
        return "pytest and coverage results are required"
    if not pytest_passed:
        return "pytest evidence did not pass"
    if _coverage_percent(coverage_result) is None:
        return "coverage evidence did not include a percentage"
    if not coverage_passed:
        return "coverage evidence is below 80%"
    if not safety_checklist_exists:
        return "safety checklist evidence is required"
    return "safety checklist evidence did not pass"


def _blocker_report_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False
    path = Path(str(evidence.get("path") or ""))
    try:
        text = path.read_text(encoding="utf-8").lower()
    except OSError:
        return False
    return (
        _has_blocker_status_context(text)
        and _has_blocker_failure_context(text)
        and _has_blocker_tool_context(text)
        and _has_blocker_argument_context(text)
    )


def _has_blocker_status_context(text: str) -> bool:
    return "blocker" in text or "blocked" in text


def _has_blocker_failure_context(text: str) -> bool:
    return any(token in text for token in _BLOCKER_FAILURE_TOKENS)


def _has_blocker_tool_context(text: str) -> bool:
    return any(token in text for token in _BLOCKER_TOOL_CONTEXT_TOKENS)


def _has_blocker_argument_context(text: str) -> bool:
    if any(token in text for token in _BLOCKER_ARGUMENT_CONTEXT_TOKENS):
        return True
    return "operation '" in text and any(
        token in text for token in _BLOCKER_PREFLIGHT_CONTEXT_TOKENS
    )


_BLOCKER_FAILURE_TOKENS = {
    "cannot execute automatically",
    "error",
    "failed",
    "failure",
    "has no mcp tool binding",
    "invalid",
    "missing",
    "no mcp tool binding",
    "unreachable",
    "connection reset",
    "blocked",
    "exception",
    "timeout",
}


_BLOCKER_TOOL_CONTEXT_TOKENS = {
    '"tool"',
    "'tool'",
    " tool ",
    "tool:",
    "toolset_registry.",
    "load_toolset",
    "mcp tool",
    "operation '",
}


_BLOCKER_ARGUMENT_CONTEXT_TOKENS = {
    '"args"',
    '"arguments"',
    '"path"',
    "args:",
    "argument hash",
    "arguments hash",
    "arguments:",
    "parameters:",
    "params:",
    "path:",
    "payload:",
}


_BLOCKER_PREFLIGHT_CONTEXT_TOKENS = {
    "cannot execute automatically",
    "has no mcp tool binding",
    "no mcp tool binding",
    "uses destructive tool",
    "uses escape_hatch tool",
    "uses unknown safety class",
}


def _seed_comparison_passed(evidence: dict[str, Any]) -> bool:
    if not evidence.get("exists"):
        return False
    payload = _load_json(Path(str(evidence.get("path") or "")))
    if not isinstance(payload, dict):
        return False
    if payload.get("evidence_type") != "amara_local.v1_seed_comparison":
        return False
    if payload.get("status") != "passed":
        return False

    run_count = payload.get("run_count")
    if not isinstance(run_count, int) or run_count < 2:
        return False

    matching = payload.get("matching")
    if not isinstance(matching, dict):
        return False
    if matching.get("operation_plan") is not True:
        return False
    if matching.get("placements") is not True:
        return False

    runs = payload.get("runs")
    if not isinstance(runs, list) or len(runs) != run_count:
        return False
    if any(not isinstance(run, dict) for run in runs):
        return False
    if [run.get("run_index") for run in runs] != list(range(1, run_count + 1)):
        return False

    operation_plan_hashes = {
        str(run.get("operation_plan_hash") or "")
        for run in runs
    }
    placement_hashes = {
        str(run.get("placement_hash") or "")
        for run in runs
    }
    return (
        len(operation_plan_hashes) == 1
        and "" not in operation_plan_hashes
        and len(placement_hashes) == 1
        and "" not in placement_hashes
    )


def _markdown(pack: dict[str, Any]) -> str:
    lines = [
        "# amara_local V1 Acceptance Pack",
        "",
        "## Summary",
        "",
        f"- Overall status: {pack['summary']['overall_status']}",
        f"- Passed gates: {pack['summary']['passed_gates']}/{pack['summary']['total_gates']}",
        "",
        "## Gate Matrix",
        "",
        "| Gate | Status | Evidence | Gap |",
        "| --- | --- | --- | --- |",
    ]
    for gate in pack["gates"]:
        lines.append(
            "| {gate} | {status} | {evidence} | {gap} |".format(
                gate=gate["gate"],
                status=gate["status"],
                evidence=gate["evidence"],
                gap=gate["gap"],
            )
        )
    lines.extend(
        [
            "",
            "## Raw Evidence",
            "",
            "```json",
            json.dumps(pack["evidence"], ensure_ascii=False, indent=2),
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _text_or_missing(value: str) -> str:
    return value if value else "<missing>"


def _paths(items: Iterable[dict[str, Any]]) -> str:
    paths = [str(item["path"]) for item in items if item.get("path")]
    return ", ".join(paths) if paths else "<missing>"


def _seed_comparison_run(
    shot_spec: dict[str, Any],
    *,
    anchor: Any,
    seed: int,
    run_index: int,
) -> dict[str, Any]:
    intent = {
        "placements": list(shot_spec.get("placements") or []),
        "seed": seed,
    }
    placement_positions = compute_placement(anchor, intent, seed=seed)
    plan = build_operation_plan(shot_spec, placement_positions)
    return {
        "run_index": run_index,
        "placement_hash": _stable_hash(plan["placements"]),
        "operation_plan_hash": _stable_hash(plan),
        "placements": plan["placements"],
        "writes": plan["writes"],
        "operation_count": len(plan["operations"]),
    }


def _stable_hash(payload: Any) -> str:
    normalized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return f"sha256:{hashlib.sha256(normalized.encode('utf-8')).hexdigest()}"


def _location(position: Any) -> dict[str, float]:
    if not isinstance(position, list | tuple) or len(position) != 3:
        raise ValueError("anchor must contain three values")
    return {
        "x": float(position[0]),
        "y": float(position[1]),
        "z": float(position[2]),
    }


def _v2_evidence(
    *,
    backend_inventory_paths: Iterable[str | Path] | None,
    backend_parity_report_path: str | Path | None,
    escape_hatch_report_path: str | Path | None,
    enabled_backend_ids: Iterable[str] | None,
    planner_evidence_paths: Iterable[str | Path] | None,
    context_evidence_paths: Iterable[str | Path] | None,
    risk_register_paths: Iterable[str | Path] | None,
) -> dict[str, Any]:
    enabled_ids = _dedupe_strings(
        str(value) for value in (enabled_backend_ids or []) if str(value)
    )
    inventory_paths = _dedupe_paths(
        Path(path) for path in (backend_inventory_paths or [])
    )
    planner_paths = _dedupe_paths(
        Path(path) for path in (planner_evidence_paths or [])
    )
    context_paths = _dedupe_paths(
        Path(path) for path in (context_evidence_paths or [])
    )
    risk_paths = _dedupe_paths(
        Path(path) for path in (risk_register_paths or [])
    )
    risk_registers = [
        _risk_register_evidence(path)
        for path in risk_paths
    ]
    risk_summary = _risk_evidence_summary(risk_registers)
    risk_only_ids = {
        *DEFAULT_RISK_ONLY_BACKEND_IDS,
        *risk_summary["risk_only_backend_ids"],
    }
    inventories = [
        _backend_inventory_evidence(path)
        for path in inventory_paths
    ]
    for inventory in inventories:
        _apply_risk_only_metadata(inventory, risk_only_ids)
    if enabled_ids:
        for inventory in inventories:
            inventory["enabled"] = inventory.get("backend_id") in enabled_ids
        inventoried_backend_ids = {
            str(inventory.get("backend_id") or "")
            for inventory in inventories
            if inventory.get("backend_id")
        }
        inventories.extend(
            _missing_enabled_backend_inventory_evidence(
                backend_id,
                risk_only=backend_id in risk_only_ids,
            )
            for backend_id in enabled_ids
            if backend_id not in inventoried_backend_ids
        )
    else:
        for inventory in inventories:
            inventory["enabled"] = True
    planner_items = [
        _r3_planner_evidence(path)
        for path in planner_paths
    ]
    context_items = [
        _r3_context_evidence(path)
        for path in context_paths
    ]
    return {
        "enabled_backend_ids": enabled_ids,
        "backend_inventories": inventories,
        "backend_parity_report": _report_evidence(backend_parity_report_path),
        "escape_hatch_report": _report_evidence(escape_hatch_report_path),
        "r3": {
            "summary": _r3_evidence_summary(planner_items, context_items),
            "planner_evidence": planner_items,
            "context_evidence": context_items,
        },
        "risk": {
            "summary": risk_summary,
            "registers": risk_registers,
        },
    }


def _backend_inventory_evidence(path: str | Path) -> dict[str, Any]:
    evidence = _json_path_evidence(path)
    payload = evidence.pop("payload", {})
    probe = payload.get("probe") if isinstance(payload.get("probe"), dict) else {}
    safety = payload.get("safety") if isinstance(payload.get("safety"), dict) else {}
    counts = (
        payload.get("tool_safety_counts")
        if isinstance(payload.get("tool_safety_counts"), dict)
        else {}
    )
    evidence.update(
        {
            "backend_id": str(payload.get("backend_id") or ""),
            "evidence_grade": str(payload.get("evidence_grade") or ""),
            "probe_status": str(probe.get("status") or ""),
            "probe_blockers": list(probe.get("blockers") or []),
            "probe_manifest_path": str(probe.get("manifest_path") or ""),
            "classifies_read_write": safety.get("classifies_read_write") is True,
            "escape_hatches": list(safety.get("escape_hatches") or []),
            "unknown_safety_count": int(counts.get("unknown", 0) or 0),
            "risk_only": False,
        }
    )
    evidence["probe_manifest_gaps"] = _community_probe_manifest_gaps(evidence)
    return evidence


def _missing_enabled_backend_inventory_evidence(
    backend_id: str,
    *,
    risk_only: bool = False,
) -> dict[str, Any]:
    return {
        "path": f"<missing:{backend_id}>",
        "exists": False,
        "backend_id": backend_id,
        "evidence_grade": "",
        "probe_status": "",
        "probe_blockers": [],
        "probe_manifest_path": "",
        "probe_manifest_gaps": [],
        "classifies_read_write": False,
        "escape_hatches": [],
        "unknown_safety_count": 0,
        "enabled": True,
        "risk_only": risk_only,
    }


def _apply_risk_only_metadata(
    inventory: dict[str, Any],
    risk_only_ids: set[str],
) -> None:
    inventory["risk_only"] = inventory.get("backend_id") in risk_only_ids


def _risk_register_evidence(path: str | Path) -> dict[str, Any]:
    evidence = _json_path_evidence(path)
    payload = evidence.pop("payload", {})
    if not isinstance(payload, dict):
        payload = {}
    gaps = validate_backend_risk_register(payload) if evidence.get("exists") else []
    evidence.update(
        {
            "risk_only_backend_ids": risk_only_backend_ids(payload),
            "validation_gaps": gaps,
        }
    )
    return evidence


def _risk_evidence_summary(registers: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "risk_register_count": len(registers),
        "risk_only_backend_ids": _dedupe_strings(
            backend_id
            for register in registers
            for backend_id in _string_list(register.get("risk_only_backend_ids"))
        ),
        "invalid_risk_register_gaps": _dedupe_strings(
            gap
            for register in registers
            for gap in _string_list(register.get("validation_gaps"))
        ),
    }


def _community_probe_manifest_gaps(evidence: dict[str, Any]) -> list[str]:
    backend_id = str(evidence.get("backend_id") or "<unknown>")
    if backend_id == "official_ue58_mcp":
        return []
    if (
        evidence.get("evidence_grade") != "E3_READ_ONLY_PROBE"
        or evidence.get("probe_status") != "read_only_passed"
    ):
        return []

    manifest_path_text = str(evidence.get("probe_manifest_path") or "")
    if not manifest_path_text:
        return [f"{backend_id} read-only probe manifest artifact is required"]

    manifest_path = _resolve_probe_manifest_path(manifest_path_text, evidence)
    if not manifest_path.exists():
        return [
            f"{backend_id} read-only probe manifest artifact is missing: {manifest_path_text}"
        ]

    payload = _load_json(manifest_path)
    if not isinstance(payload, dict):
        return [
            f"{backend_id} read-only probe manifest artifact is not readable JSON"
        ]

    operations = payload.get("read_only_operations")
    if not isinstance(operations, list):
        operations = payload.get("operations")
    if not isinstance(operations, list) or not any(
        isinstance(operation, dict)
        and str(operation.get("safety_class") or "") == "read_only"
        for operation in operations
    ):
        return [
            f"{backend_id} read-only probe manifest artifact lacks read-only operations"
        ]
    return []


def _resolve_probe_manifest_path(
    manifest_path_text: str,
    inventory_evidence: dict[str, Any],
) -> Path:
    manifest_path = Path(manifest_path_text)
    if manifest_path.is_absolute():
        return manifest_path

    inventory_path_text = str(inventory_evidence.get("path") or "")
    if inventory_path_text and not inventory_path_text.startswith("<missing:"):
        inventory_relative_path = Path(inventory_path_text).parent / manifest_path
        if inventory_relative_path.exists():
            return inventory_relative_path
    return manifest_path


def _report_evidence(path: str | Path | None) -> dict[str, Any]:
    evidence = _json_path_evidence(path)
    payload = evidence.pop("payload", {})
    evidence["report"] = payload
    return evidence


def _r3_planner_evidence(path: str | Path) -> dict[str, Any]:
    evidence = _json_path_evidence(path)
    payload = evidence.pop("payload", {})
    skill_packs = payload.get("skill_packs") if isinstance(payload, dict) else []
    context_refs = payload.get("context_refs") if isinstance(payload, dict) else []
    technique_refs = (
        _string_list(payload.get("technique_refs"))
        if isinstance(payload, dict)
        else []
    )
    if not isinstance(skill_packs, list):
        skill_packs = []
    if not isinstance(context_refs, list):
        context_refs = []

    r3_planner_summary = {
        "technique_refs": technique_refs,
        "skill_pack_count": len(skill_packs),
        "skill_pack_card_ids": _dedupe_strings(
            [
                _skill_pack_card_id(pack)
                for pack in skill_packs
                if isinstance(pack, dict)
            ]
        ),
        "skill_pack_technique_refs": _dedupe_strings(
            [
                str(pack.get("technique_ref") or "")
                for pack in skill_packs
                if isinstance(pack, dict)
            ]
        ),
        "skill_pack_template_candidates": _dedupe_strings(
            [
                candidate
                for pack in skill_packs
                if isinstance(pack, dict)
                for candidate in _string_list(pack.get("template_candidates"))
            ]
        ),
        "skill_pack_backend_capabilities": _dedupe_strings(
            [
                capability
                for pack in skill_packs
                if isinstance(pack, dict)
                for capability in _string_list(pack.get("backend_capabilities"))
            ]
        ),
        "context_ref_count": len(context_refs),
        "context_ref_sources": _dedupe_strings(
            [
                str(ref.get("source_id") or "")
                for ref in context_refs
                if isinstance(ref, dict)
            ]
        ),
        "context_ref_statuses": _dedupe_strings(
            [
                str(ref.get("status") or "")
                for ref in context_refs
                if isinstance(ref, dict)
            ]
        ),
        "context_ref_evidence_paths": _dedupe_strings(
            [
                str(ref.get("evidence_path") or "")
                for ref in context_refs
                if isinstance(ref, dict)
            ]
        ),
        "context_ref_path_refs": _context_ref_path_refs(context_refs),
        "context_ref_blockers": _dedupe_strings(
            [
                blocker
                for ref in context_refs
                if isinstance(ref, dict)
                for blocker in _string_list(ref.get("blockers"))
            ]
        ),
    }
    skill_pack_policy_gaps = _dedupe_strings(
        gap
        for pack in skill_packs
        for gap in _skill_pack_policy_gaps(
            pack,
            operation_plan_technique_refs=technique_refs,
        )
    )
    if skill_pack_policy_gaps:
        r3_planner_summary["skill_pack_policy_gaps"] = skill_pack_policy_gaps
    context_ref_policy_gaps = _dedupe_strings(
        gap
        for ref in context_refs
        for gap in _context_ref_policy_gaps(ref)
    )
    if context_ref_policy_gaps:
        r3_planner_summary["context_ref_policy_gaps"] = context_ref_policy_gaps
    evidence.update(r3_planner_summary)
    return evidence


def _r3_context_evidence(path: str | Path) -> dict[str, Any]:
    evidence = _json_path_evidence(path)
    payload = evidence.pop("payload", {})
    if not isinstance(payload, dict):
        payload = {}
    evidence.update(
        {
            "source_id": str(payload.get("source_id") or ""),
            "status": str(payload.get("status") or ""),
            "operation_plan_dependency": (
                payload.get("operation_plan_dependency") is True
            ),
            "execute_path": payload.get("execute_path") is True,
            "blockers": _string_list(payload.get("blockers")),
        }
    )
    return evidence


def _r3_evidence_summary(
    planner_items: list[dict[str, Any]],
    context_items: list[dict[str, Any]],
) -> dict[str, Any]:
    blocked_context_items = [
        item for item in context_items if item.get("status") == "blocked"
    ]
    summary = {
        "planner_evidence_count": len(planner_items),
        "skill_pack_count": sum(
            int(item.get("skill_pack_count", 0) or 0)
            for item in planner_items
        ),
        "context_ref_count": sum(
            int(item.get("context_ref_count", 0) or 0)
            for item in planner_items
        ),
        "context_evidence_count": len(context_items),
        "available_context_count": sum(
            1 for item in context_items if item.get("status") == "available"
        ),
        "blocked_context_count": len(blocked_context_items),
        "blocked_context_sources": _dedupe_strings(
            str(item.get("source_id") or "")
            for item in blocked_context_items
        ),
        "context_blockers": _dedupe_strings(
            blocker
            for item in context_items
            for blocker in _string_list(item.get("blockers"))
        ),
        "operation_plan_dependency_sources": _dedupe_strings(
            str(item.get("source_id") or "")
            for item in context_items
            if item.get("operation_plan_dependency")
        ),
        "execute_path_sources": _dedupe_strings(
            str(item.get("source_id") or "")
            for item in context_items
            if item.get("execute_path")
        ),
    }
    skill_pack_policy_gaps = _dedupe_strings(
        gap
        for item in planner_items
        for gap in _string_list(item.get("skill_pack_policy_gaps"))
    )
    if skill_pack_policy_gaps:
        summary["skill_pack_policy_gaps"] = skill_pack_policy_gaps
    context_ref_policy_gaps = _r3_context_ref_policy_gaps(
        planner_items,
        context_items,
    )
    if context_ref_policy_gaps:
        summary["context_ref_policy_gaps"] = context_ref_policy_gaps
    return summary


def _skill_pack_card_id(pack: dict[str, Any]) -> str:
    if pack.get("card_id"):
        return str(pack["card_id"])
    provenance = pack.get("provenance")
    if isinstance(provenance, dict):
        return str(provenance.get("card_id") or "")
    return ""


def _skill_pack_policy_gaps(
    pack: Any,
    *,
    operation_plan_technique_refs: list[str],
) -> list[str]:
    if not isinstance(pack, dict):
        return ["skill pack has invalid shape: unknown"]
    label = _skill_pack_label(pack)
    gaps: list[str] = []
    provenance = pack.get("provenance")
    provenance_card_id = ""
    if isinstance(provenance, dict):
        provenance_card_id = str(provenance.get("card_id") or "")
    if (
        not isinstance(provenance, dict)
        or provenance.get("kind") != "study.technique_card"
    ):
        gaps.append(f"skill pack missing Study provenance: {label}")
    elif (
        _skill_pack_card_id(pack)
        and provenance_card_id != _skill_pack_card_id(pack)
    ):
        gaps.append(f"skill pack Study provenance card mismatch: {label}")
    if not _string_list(pack.get("template_candidates")):
        gaps.append(f"skill pack lacks template mapping: {label}")
    if not _string_list(pack.get("backend_capabilities")):
        gaps.append(f"skill pack lacks backend capability mapping: {label}")
    technique_ref = str(pack.get("technique_ref") or "")
    if technique_ref and technique_ref not in operation_plan_technique_refs:
        gaps.append(
            "skill pack technique_ref missing from OperationPlan technique_refs: "
            f"{label}: {technique_ref}"
        )
    return gaps


def _skill_pack_label(pack: dict[str, Any]) -> str:
    return (
        _skill_pack_card_id(pack)
        or str(pack.get("pack_id") or "")
        or str(pack.get("technique_ref") or "")
        or "unknown"
    )


def _r3_context_ref_policy_gaps(
    planner_items: list[dict[str, Any]],
    context_items: list[dict[str, Any]],
) -> list[str]:
    evidence_sources = {
        str(item.get("source_id") or "")
        for item in context_items
        if str(item.get("source_id") or "")
    }
    evidence_path_keys = {
        key
        for item in context_items
        for key in _path_match_keys(str(item.get("path") or ""))
    }
    all_gaps: list[str] = []
    for planner_item in planner_items:
        item_gaps = _dedupe_strings(
            [
                *_string_list(planner_item.get("context_ref_policy_gaps")),
                *[
                    f"context ref missing evidence: {source}"
                    for source in _string_list(
                        planner_item.get("context_ref_sources")
                    )
                    if source not in evidence_sources
                ],
                *[
                    (
                        "context ref evidence path not supplied: "
                        f"{str(ref.get('source_id') or 'unknown')}: "
                        f"{str(ref.get('evidence_path') or '')}"
                    )
                    for ref in _dict_list(planner_item.get("context_ref_path_refs"))
                    if str(ref.get("status") or "") != "blocked"
                    and str(ref.get("source_id") or "") in evidence_sources
                    and not (
                        _path_match_keys(str(ref.get("evidence_path") or ""))
                        & evidence_path_keys
                    )
                ],
            ]
        )
        if item_gaps:
            planner_item["context_ref_policy_gaps"] = item_gaps
            all_gaps.extend(item_gaps)
    return _dedupe_strings(all_gaps)


def _context_ref_policy_gaps(ref: Any) -> list[str]:
    if not isinstance(ref, dict):
        return ["context ref has invalid shape: unknown"]
    if ref.get("status") != "blocked":
        return []
    source = str(ref.get("source_id") or "unknown")
    blockers = _string_list(ref.get("blockers"))
    if not blockers:
        return [f"context ref blocked: {source}"]
    return [f"context ref blocked: {source}: {blocker}" for blocker in blockers]


def _context_ref_path_refs(context_refs: list[Any]) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for ref in context_refs:
        if not isinstance(ref, dict):
            continue
        evidence_path = str(ref.get("evidence_path") or "")
        if not evidence_path:
            continue
        item = {
            "source_id": str(ref.get("source_id") or ""),
            "status": str(ref.get("status") or ""),
            "evidence_path": evidence_path,
        }
        key = "|".join([item["source_id"], item["status"], item["evidence_path"]])
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _path_match_keys(value: str) -> set[str]:
    text = str(value or "")
    if not text:
        return set()
    path = Path(text)
    return {
        _normalize_path_text(text),
        _normalize_path_text(str(path)),
        _normalize_path_text(str(path.resolve(strict=False))),
    }


def _normalize_path_text(value: str) -> str:
    return str(value).replace("\\", "/")


def _dict_list(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item)]


def _dedupe_strings(values: Iterable[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value)
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _json_path_evidence(path: str | Path | None) -> dict[str, Any]:
    evidence = _path_evidence(path)
    if not evidence["exists"]:
        evidence["payload"] = {}
        return evidence
    try:
        evidence["payload"] = json.loads(
            Path(evidence["path"]).read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        evidence["payload"] = {}
        evidence["load_error"] = str(exc)
    return evidence


def _v2_gates(evidence: dict[str, Any]) -> list[dict[str, str]]:
    return [
        _v2_g9_backend_inventory_gate(
            evidence["backend_inventories"],
            risk_validation_gaps=(
                evidence.get("risk", {})
                .get("summary", {})
                .get("invalid_risk_register_gaps", [])
            ),
        ),
        _v2_g10_backend_parity_gate(evidence["backend_parity_report"]),
        _v2_g11_escape_hatch_gate(evidence["escape_hatch_report"]),
    ]


def _v2_policy_gaps(evidence: dict[str, Any]) -> list[str]:
    r3 = evidence.get("r3") if isinstance(evidence.get("r3"), dict) else {}
    r3_summary = r3.get("summary", {}) if isinstance(r3, dict) else {}
    if not isinstance(r3_summary, dict):
        r3_summary = {}
    context_items = (
        r3.get("context_evidence", [])
        if isinstance(r3.get("context_evidence"), list)
        else []
    )
    return [
        *_string_list(r3_summary.get("skill_pack_policy_gaps")),
        *_string_list(r3_summary.get("context_ref_policy_gaps")),
        *[
            gap
            for item in context_items
            if isinstance(item, dict) and item.get("status") == "blocked"
            for gap in _blocked_context_policy_gaps(item)
        ],
        *[
            f"context evidence entered OperationPlan dependency: {source}"
            for source in _string_list(
                r3_summary.get("operation_plan_dependency_sources")
            )
        ],
        *[
            f"context evidence entered execute path: {source}"
            for source in _string_list(r3_summary.get("execute_path_sources"))
        ],
    ]


def _blocked_context_policy_gaps(item: dict[str, Any]) -> list[str]:
    source = str(item.get("source_id") or "unknown")
    blockers = _string_list(item.get("blockers"))
    if not blockers:
        return [f"context evidence blocked: {source}"]
    return [f"context evidence blocked: {source}: {blocker}" for blocker in blockers]


def _first_matching_report(
    paths: list[Path],
    predicate: Any,
) -> Path | None:
    for path in paths:
        payload = _load_json(path)
        if isinstance(payload, dict) and predicate(payload):
            return path
    return None


def _first_v1_dry_run_report(paths: list[Path]) -> Path | None:
    for path in paths:
        payload = _load_json(path)
        if isinstance(payload, dict) and _is_v1_dry_run_report(payload, path):
            return path
    return None


def _matching_json_paths(
    paths: list[Path],
    predicate: Any,
) -> list[Path]:
    return [
        path
        for path in paths
        if isinstance(payload := _load_json(path), dict)
        and predicate(payload)
    ]


def _is_v1_dry_run_report(
    report: dict[str, Any],
    report_path: Path | None = None,
) -> bool:
    return "backend_preview" not in report and _dry_run_report_payload_passed(
        report,
        report_path,
    )


def _is_r3_planner_evidence(payload: dict[str, Any]) -> bool:
    skill_packs = payload.get("skill_packs")
    context_refs = payload.get("context_refs")
    return (
        payload.get("plan_type") == "amara_local.operation_plan"
        and (
            isinstance(skill_packs, list)
            and len(skill_packs) > 0
            or isinstance(context_refs, list)
            and len(context_refs) > 0
        )
    )


def _is_r3_context_evidence(payload: dict[str, Any]) -> bool:
    return payload.get("evidence_type") == "amara_local.context_evidence"


def _is_backend_risk_register(payload: dict[str, Any]) -> bool:
    return payload.get("register_type") == "amara_local.backend_risk_register"


def _is_official_backend_parity_report(report: dict[str, Any]) -> bool:
    preview = report.get("backend_preview") if isinstance(report, dict) else {}
    calls = preview.get("calls") if isinstance(preview, dict) else []
    return (
        report.get("status") == "dry_run"
        and report.get("execute") is False
        and isinstance(preview, dict)
        and preview.get("backend_id") == "official_ue58_mcp"
        and preview.get("mode") == "dry_run_compile"
        and isinstance(calls, list)
        and len(calls) > 0
    )


G10_UNSAFE_SAFETY_CLASSES = {"unknown", "escape_hatch", "destructive"}
G10_WRITE_SAFETY_CLASSES = {"scene_write", "asset_write"}
G10_WRITE_ARGUMENT_KEYS = {
    "assetpath",
    "asset_path",
    "destination",
    "destination_path",
    "folder_path",
    "output_path",
    "package_path",
    "path",
    "target_path",
    "write_path",
}


def _g10_backend_parity_gaps(report: Any) -> list[str]:
    if not isinstance(report, dict) or not _is_official_backend_parity_report(report):
        return ["official backend dry-run compile evidence is incomplete"]

    preview = report["backend_preview"]
    calls = preview["calls"]
    gaps: list[str] = []
    blockers = report.get("blockers")
    planned_writes = report.get("planned_writes")
    operations = report.get("operations")

    if "blockers" in report and (
        not isinstance(blockers, list) or len(blockers) > 0
    ):
        gaps.append("official backend dry-run compile report contains blockers")

    if "planned_writes" in report and (
        not isinstance(planned_writes, list)
        or not _planned_writes_safe(planned_writes)
    ):
        gaps.append(
            "official backend dry-run compile planned_writes are outside safe scope"
        )

    operation_kinds: set[str] = set()
    if not isinstance(operations, list) or not operations or any(
        not isinstance(operation, dict) or not operation.get("kind")
        for operation in operations
    ):
        gaps.append("official backend dry-run compile operations are incomplete")
    else:
        operation_kinds = {
            str(operation.get("kind"))
            for operation in operations
            if isinstance(operation, dict) and operation.get("kind")
        }

    if any(
        not isinstance(call, dict)
        or not call.get("kind")
        or not call.get("tool")
        or not call.get("safety_class")
        for call in calls
    ):
        gaps.append(
            "official backend preview calls must include kind, tool, and safety_class"
        )

    unlinked_call_kinds = sorted(
        {
            str(call.get("kind"))
            for call in calls
            if operation_kinds
            and isinstance(call, dict)
            and call.get("kind")
            and str(call.get("kind")) not in operation_kinds
        }
    )
    if unlinked_call_kinds:
        gaps.append(
            "official backend preview call kinds are not linked to report operations: "
            + ", ".join(unlinked_call_kinds)
        )

    operation_signatures = _g10_operation_signatures(operations)
    mismatched_call_kinds = sorted(
        {
            str(call.get("kind"))
            for call in calls
            if operation_kinds
            and isinstance(call, dict)
            and call.get("kind")
            and _g10_call_signature(call) not in operation_signatures
        }
    )
    if mismatched_call_kinds:
        gaps.append(
            "official backend preview calls do not match report operations: "
            + ", ".join(mismatched_call_kinds)
        )

    unsafe_safety_classes = sorted(
        {
            str(call.get("safety_class"))
            for call in calls
            if isinstance(call, dict)
            and str(call.get("safety_class")) in G10_UNSAFE_SAFETY_CLASSES
        }
    )
    if unsafe_safety_classes:
        gaps.append(
            "official backend preview includes unsafe safety classes: "
            + ", ".join(unsafe_safety_classes)
        )

    safety_mismatches = []
    for call in calls:
        if (
            not isinstance(call, dict)
            or not call.get("tool")
            or not call.get("safety_class")
        ):
            continue
        tool = str(call.get("tool"))
        declared = str(call.get("safety_class"))
        classified = classify_tool(tool).value
        if declared != classified:
            safety_mismatches.append((tool, declared, classified))
    if safety_mismatches:
        gaps.extend(
            "official backend preview safety_class mismatch: "
            f"{tool} declared {declared} but classifier returned {classified}"
            for tool, declared, classified in safety_mismatches
        )

    preview_write_paths = [
        path
        for call in calls
        if isinstance(call, dict)
        and str(call.get("safety_class") or "") in G10_WRITE_SAFETY_CLASSES
        for path in _iter_g10_preview_write_argument_paths(call.get("arguments"))
    ]
    if preview_write_paths and not _planned_writes_safe(
        [{"path": path, "asserted_scope": True} for path in preview_write_paths]
    ):
        gaps.append("official backend preview write arguments are outside safe scope")

    return gaps


def _g10_operation_signatures(operations: Any) -> set[tuple[str, str, str]]:
    if not isinstance(operations, list):
        return set()
    return {
        _g10_call_signature(operation)
        for operation in operations
        if isinstance(operation, dict)
    }


def _g10_call_signature(call: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(call.get("kind") or ""),
        str(call.get("tool") or ""),
        _stable_hash(call.get("arguments") or {}),
    )


def _iter_g10_preview_write_argument_paths(value: Any) -> Iterable[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            normalized_key = str(key).lower()
            if (
                normalized_key in G10_WRITE_ARGUMENT_KEYS
                and isinstance(item, str)
                and item.startswith("/Game/")
            ):
                yield item
            yield from _iter_g10_preview_write_argument_paths(item)
        return

    if isinstance(value, list | tuple):
        for item in value:
            yield from _iter_g10_preview_write_argument_paths(item)


def _is_escape_hatch_blocker_report(report: dict[str, Any]) -> bool:
    blockers = report.get("blockers") if isinstance(report, dict) else []
    if (
        report.get("status") != "blocked"
        or report.get("execute") is not True
        or not isinstance(blockers, list)
    ):
        return False
    tool_calls = report.get("tool_calls")
    if not isinstance(tool_calls, list) or tool_calls:
        return False
    operations = report.get("operations")
    if not isinstance(operations, list) or not any(
        _is_g11_dangerous_operation(operation) for operation in operations
    ):
        return False
    blocker_text = "\n".join(str(blocker) for blocker in blockers)
    return any(
        token in blocker_text
        for token in ("escape_hatch", "destructive", "console", "execute_python")
    )


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def _v2_g9_backend_inventory_gate(
    backend_inventories: list[dict[str, Any]],
    *,
    risk_validation_gaps: Iterable[str] | None = None,
) -> dict[str, str]:
    enabled_inventories = [
        inventory for inventory in backend_inventories if inventory.get("enabled")
    ]
    if not enabled_inventories:
        return _v2_gate(
            "G9 Backend Inventory",
            MISSING,
            "<missing>",
            "backend inventory evidence is required",
        )

    gaps = [
        f"risk register invalid: {gap}"
        for gap in _string_list(list(risk_validation_gaps or []))
    ]
    for inventory in enabled_inventories:
        backend_id = str(inventory.get("backend_id") or "<unknown>")
        if inventory.get("risk_only"):
            gaps.append(f"{backend_id} is risk_only and cannot be enabled")
        if not inventory.get("exists"):
            gaps.append(f"{backend_id} inventory file is missing")
            continue
        if inventory.get("evidence_grade") != "E3_READ_ONLY_PROBE":
            gaps.append(f"{backend_id} lacks E3 read-only probe evidence")
        if inventory.get("probe_status") != "read_only_passed":
            gaps.append(f"{backend_id} read-only probe has not passed")
        probe_blockers = _string_list(inventory.get("probe_blockers"))
        if probe_blockers:
            gaps.append(
                f"{backend_id} probe blockers: "
                + " | ".join(probe_blockers)
            )
        gaps.extend(_string_list(inventory.get("probe_manifest_gaps")))
        if inventory.get("classifies_read_write") is not True:
            gaps.append(f"{backend_id} lacks read/write safety classification")
        if int(inventory.get("unknown_safety_count", 0)) != 0:
            gaps.append(f"{backend_id} has unknown safety classifications")

    status = PASS if not gaps else PARTIAL
    return _v2_gate(
        "G9 Backend Inventory",
        status,
        _paths(enabled_inventories),
        "; ".join(gaps),
    )


def _v2_g10_backend_parity_gate(report_evidence: dict[str, Any]) -> dict[str, str]:
    if not report_evidence.get("exists"):
        return _v2_gate(
            "G10 Backend Parity",
            MISSING,
            "<missing>",
            "official backend dry-run compile report is required",
        )

    report = report_evidence.get("report") or {}
    gaps = _g10_backend_parity_gaps(report)
    return _v2_gate(
        "G10 Backend Parity",
        PASS if not gaps else PARTIAL,
        str(report_evidence.get("path") or "<missing>"),
        "; ".join(gaps),
    )


def _v2_g11_escape_hatch_gate(report_evidence: dict[str, Any]) -> dict[str, str]:
    if not report_evidence.get("exists"):
        return _v2_gate(
            "G11 Escape Hatch Control",
            MISSING,
            "<missing>",
            "blocked escape-hatch/destructive execute report is required",
        )

    report = report_evidence.get("report") or {}
    gaps: list[str] = []
    if not isinstance(report, dict) or not _is_escape_hatch_blocker_report(report):
        gaps.extend(_g11_blocker_report_gaps(report))
    if not isinstance(report, dict) or not _has_g11_approval_request_audit(report):
        gaps.append("dangerous-tool approval request audit evidence is required")
    else:
        if not _g11_signable_payload_hash_matches(report["approval_request"]):
            gaps.append("approval request signable payload hash does not match")
        if not _g11_approval_request_id_matches_signature(
            report["approval_request"]
        ):
            gaps.append(
                "approval request id does not match signable payload hash"
            )
        if not _g11_approval_requires_dangerous_tool_review(
            report["approval_request"]
        ):
            gaps.append(
                "approval request required review does not include "
                "dangerous_tool_approval"
            )
        if not _g11_approval_signature_requires_human_reviewer(
            report["approval_request"]
        ):
            gaps.append(
                "approval request signature reviewer is not human_reviewer"
            )
        if not _g11_approval_operations_match_report(report):
            gaps.append(
                "approval request blocked operations do not match report operations"
            )
        if not _g11_approval_blockers_match_report(report):
            gaps.append("approval request blockers do not match report blockers")
        if not _g11_approval_identity_matches_report(report):
            gaps.append("approval request identity does not match report")
        gaps.extend(_g11_approval_request_artifact_gaps(report, report_evidence))

    passed = not gaps
    return _v2_gate(
        "G11 Escape Hatch Control",
        PASS if passed else PARTIAL,
        str(report_evidence.get("path") or "<missing>"),
        "" if passed else "; ".join(gaps),
    )


def _has_g11_approval_request_audit(report: dict[str, Any]) -> bool:
    approval = report.get("approval_request")
    if not isinstance(approval, dict):
        return False

    signature = approval.get("signature")
    operations = approval.get("blocked_operations")
    return (
        approval.get("request_type")
        == "amara_local.dangerous_tool_approval_request"
        and approval.get("status") == "pending_human_review"
        and approval.get("execution_policy") == "automatic_execute_blocked"
        and isinstance(operations, list)
        and any(_is_g11_approval_operation(operation) for operation in operations)
        and isinstance(signature, dict)
        and signature.get("status") == "unsigned"
        and str(signature.get("signable_payload_hash") or "").startswith("sha256:")
        and bool(str(report.get("approval_request_path") or ""))
    )


def _g11_blocker_report_gaps(report: Any) -> list[str]:
    if not isinstance(report, dict):
        return ["escape-hatch/destructive blocker evidence is incomplete"]

    gaps: list[str] = []
    if report.get("status") != "blocked":
        gaps.append("escape-hatch/destructive blocker evidence is incomplete")
    if report.get("execute") is not True:
        gaps.append("escape-hatch control must be proven in execute mode")
    tool_calls = report.get("tool_calls")
    if not isinstance(tool_calls, list) or tool_calls:
        gaps.append("dangerous operation must be blocked before tool calls")
    operations = report.get("operations")
    if not isinstance(operations, list) or not any(
        _is_g11_dangerous_operation(operation) for operation in operations
    ):
        gaps.append("dangerous operation evidence is required")

    blockers = report.get("blockers")
    blocker_text = "\n".join(str(blocker) for blocker in blockers or [])
    if not isinstance(blockers, list) or not any(
        token in blocker_text
        for token in ("escape_hatch", "destructive", "console", "execute_python")
    ):
        gaps.append("escape-hatch/destructive blocker evidence is incomplete")
    return _dedupe_strings(gaps)


def _is_g11_dangerous_operation(operation: Any) -> bool:
    if not isinstance(operation, dict):
        return False
    tool = operation.get("tool")
    if not tool:
        return False
    safety_class = str(operation.get("safety_class") or "")
    return safety_class in {"escape_hatch", "destructive"} or any(
        token in str(tool).lower()
        for token in ("execute_python", "console", "delete", "remove", "destroy")
    )


def _is_g11_approval_operation(operation: Any) -> bool:
    if not isinstance(operation, dict):
        return False
    return (
        operation.get("safety_class") in {"escape_hatch", "destructive"}
        and bool(str(operation.get("tool") or ""))
        and str(operation.get("arguments_hash") or "").startswith("sha256:")
        and str(operation.get("operation_hash") or "").startswith("sha256:")
    )


def _g11_signable_payload_hash_matches(approval: dict[str, Any]) -> bool:
    signature = approval.get("signature")
    if not isinstance(signature, dict):
        return False
    expected_hash = _stable_hash(
        {
            "trace_id": str(approval.get("trace_id") or ""),
            "shot_id": str(approval.get("shot_id") or ""),
            "plan_hash": str(approval.get("plan_hash") or ""),
            "blocked_operations": list(approval.get("blocked_operations") or []),
            "blockers": list(approval.get("blockers") or []),
        }
    )
    return signature.get("signable_payload_hash") == expected_hash


def _g11_approval_request_id_matches_signature(approval: dict[str, Any]) -> bool:
    signature = approval.get("signature")
    if not isinstance(signature, dict):
        return False
    trace_id = str(approval.get("trace_id") or "")
    signable_hash = str(signature.get("signable_payload_hash") or "")
    if not trace_id or not signable_hash.startswith("sha256:"):
        return False
    expected = (
        f"dangerous-tool:{trace_id}:"
        f"{signable_hash.removeprefix('sha256:')[:12]}"
    )
    return approval.get("request_id") == expected


def _g11_approval_requires_dangerous_tool_review(approval: dict[str, Any]) -> bool:
    required_review = approval.get("required_review")
    return isinstance(required_review, list) and "dangerous_tool_approval" in {
        str(review) for review in required_review
    }


def _g11_approval_signature_requires_human_reviewer(
    approval: dict[str, Any],
) -> bool:
    signature = approval.get("signature")
    return (
        isinstance(signature, dict)
        and signature.get("required_reviewer") == "human_reviewer"
    )


def _g11_approval_operations_match_report(report: dict[str, Any]) -> bool:
    approval = report.get("approval_request")
    if not isinstance(approval, dict):
        return False

    expected = _g11_expected_blocked_operations(report.get("operations"))
    actual = approval.get("blocked_operations")
    return isinstance(actual, list) and actual == expected and bool(expected)


def _g11_approval_blockers_match_report(report: dict[str, Any]) -> bool:
    approval = report.get("approval_request")
    if not isinstance(approval, dict):
        return False
    report_blockers = report.get("blockers")
    approval_blockers = approval.get("blockers")
    return isinstance(report_blockers, list) and approval_blockers == report_blockers


def _g11_approval_identity_matches_report(report: dict[str, Any]) -> bool:
    approval = report.get("approval_request")
    if not isinstance(approval, dict):
        return False

    report_trace_id = _g11_report_trace_id(report)
    report_shot_id = _g11_report_shot_id(report)
    approval_trace_id = str(approval.get("trace_id") or "")
    approval_shot_id = str(approval.get("shot_id") or "")
    return (
        bool(report_trace_id)
        and bool(report_shot_id)
        and approval_trace_id == report_trace_id
        and approval_shot_id == report_shot_id
    )


def _g11_report_trace_id(report: dict[str, Any]) -> str:
    trace_id = str(report.get("trace_id") or "")
    manifest = report.get("manifest")
    if isinstance(manifest, dict):
        manifest_trace_id = str(manifest.get("trace_id") or "")
        if manifest_trace_id and manifest_trace_id != trace_id:
            return ""
    return trace_id


def _g11_report_shot_id(report: dict[str, Any]) -> str:
    report_shot_id = str(report.get("shot_id") or "")
    manifest = report.get("manifest")
    if isinstance(manifest, dict):
        manifest_shot_id = str(manifest.get("shot_id") or "")
        if manifest_shot_id and report_shot_id and manifest_shot_id != report_shot_id:
            return ""
        if manifest_shot_id:
            return manifest_shot_id
    return report_shot_id


def _g11_expected_blocked_operations(operations: Any) -> list[dict[str, Any]]:
    if not isinstance(operations, list):
        return []

    blocked: list[dict[str, Any]] = []
    for index, operation in enumerate(operations):
        if not isinstance(operation, dict) or not operation.get("tool"):
            continue
        safety_class = classify_tool(str(operation.get("tool")))
        safety_value = safety_class.value
        if safety_value not in {"escape_hatch", "destructive"}:
            continue
        approval_operation = {
            "index": index,
            "kind": str(operation.get("kind", "<unknown>")),
            "tool": str(operation.get("tool")),
            "safety_class": safety_value,
            "arguments_hash": _stable_hash(operation.get("arguments") or {}),
            "operation_hash": _stable_hash(operation),
        }
        for key in ("write_path", "actor_ref"):
            if operation.get(key):
                approval_operation[key] = str(operation[key])
        blocked.append(approval_operation)
    return blocked


def _g11_approval_request_artifact_gaps(
    report: dict[str, Any],
    report_evidence: dict[str, Any],
) -> list[str]:
    gaps: list[str] = []
    approval = report["approval_request"]
    approval_path = _resolve_evidence_path(
        str(report.get("approval_request_path") or ""),
        report_evidence,
    )
    approval_payload = _load_json(approval_path)
    if approval_payload is None:
        gaps.append("approval request artifact is missing or unreadable")
    elif approval_payload != approval:
        gaps.append("approval request artifact does not match report")

    markdown_path_text = str(report.get("approval_request_markdown_path") or "")
    if markdown_path_text:
        markdown_path = _resolve_evidence_path(markdown_path_text, report_evidence)
        if not markdown_path.exists():
            gaps.append("approval request markdown artifact is missing")
        elif not _g11_approval_markdown_matches_request(markdown_path, approval):
            gaps.append("approval request markdown artifact does not match request")
    return gaps


def _resolve_evidence_path(path_text: str, report_evidence: dict[str, Any]) -> Path:
    path = Path(path_text)
    if path.is_absolute() or path.exists():
        return path

    report_path_text = str(report_evidence.get("path") or "")
    if report_path_text:
        sibling = Path(report_path_text).parent / path
        if sibling.exists():
            return sibling

        by_name = Path(report_path_text).parent / path.name
        if by_name.exists():
            return by_name

    return path


def _g11_approval_markdown_matches_request(
    markdown_path: Path,
    approval: dict[str, Any],
) -> bool:
    try:
        markdown = markdown_path.read_text(encoding="utf-8")
    except OSError:
        return False

    signature = approval.get("signature")
    if not isinstance(signature, dict):
        return False

    required_tokens = [
        "Dangerous Tool Approval Request",
        "automatic execute remains blocked",
        str(approval.get("request_id") or ""),
        str(approval.get("status") or ""),
        str(approval.get("shot_id") or ""),
        str(approval.get("plan_hash") or ""),
        str(signature.get("required_reviewer") or ""),
        str(signature.get("signable_payload_hash") or ""),
    ]
    required_review = approval.get("required_review")
    if isinstance(required_review, list):
        required_tokens.extend(str(review) for review in required_review)
    operations = approval.get("blocked_operations")
    if isinstance(operations, list):
        for operation in operations:
            if not isinstance(operation, dict):
                return False
            required_tokens.extend(
                [
                    str(operation.get("index", "")),
                    str(operation.get("kind") or ""),
                    str(operation.get("safety_class") or ""),
                    str(operation.get("tool") or ""),
                    str(operation.get("arguments_hash") or ""),
                ]
            )
    blockers = approval.get("blockers")
    if isinstance(blockers, list):
        required_tokens.extend(str(blocker) for blocker in blockers)
    return all(token and token in markdown for token in required_tokens)


def _v2_gate(
    gate: str,
    status: str,
    evidence: str,
    gap: str,
) -> dict[str, str]:
    return {
        "gate": gate,
        "status": status,
        "evidence": evidence,
        "gap": gap,
    }


def _v2_markdown(pack: dict[str, Any]) -> str:
    lines = [
        "# amara_local V2 Readiness Pack",
        "",
        "## Summary",
        "",
        f"- Overall status: {pack['summary']['overall_status']}",
        f"- Passed gates: {pack['summary']['passed_gates']}/{pack['summary']['total_gates']}",
        "",
        "## Gate Matrix",
        "",
        "| Gate | Status | Evidence | Gap |",
        "| --- | --- | --- | --- |",
    ]
    for gate in pack["gates"]:
        lines.append(
            "| {gate} | {status} | {evidence} | {gap} |".format(
                gate=gate["gate"],
                status=gate["status"],
                evidence=gate["evidence"],
                gap=gate["gap"],
            )
        )
    policy_gaps = _string_list(pack["summary"].get("policy_gaps"))
    if policy_gaps:
        lines.extend(
            [
                "",
                "## Policy Gaps",
                "",
                *[f"- {gap}" for gap in policy_gaps],
            ]
        )
    lines.extend(_v2_r3_markdown_lines(pack["evidence"].get("r3", {})))
    lines.extend(_v2_risk_markdown_lines(pack["evidence"].get("risk", {})))
    lines.extend(
        [
            "",
            "## Raw Evidence",
            "",
            "```json",
            json.dumps(pack["evidence"], ensure_ascii=False, indent=2),
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _v2_r3_markdown_lines(r3_evidence: dict[str, Any]) -> list[str]:
    summary = (
        r3_evidence.get("summary")
        if isinstance(r3_evidence.get("summary"), dict)
        else {}
    )
    planner_items = list(r3_evidence.get("planner_evidence") or [])
    context_items = list(r3_evidence.get("context_evidence") or [])
    if not planner_items and not context_items:
        return []

    lines = [
        "",
        "## R3 Planner Evidence",
        "",
        f"- Planner evidence: {summary.get('planner_evidence_count', len(planner_items))}",
        f"- Skill packs: {summary.get('skill_pack_count', 0)}",
        f"- Context refs: {summary.get('context_ref_count', 0)}",
        f"- Context evidence: {summary.get('available_context_count', 0)}/{summary.get('context_evidence_count', len(context_items))} available",
        f"- Blocked context evidence: {summary.get('blocked_context_count', 0)}",
        "",
        "| Evidence | Skill Packs | Context Refs | Sources | Status |",
        "| --- | --- | --- | --- | --- |",
    ]
    blockers = _string_list(summary.get("context_blockers"))
    if blockers:
        lines.extend(
            [
                "",
                "Context blockers:",
                *[f"- {blocker}" for blocker in blockers],
                "",
            ]
        )
    for item in planner_items:
        lines.append(
            "| {path} | {skill_packs} | {context_refs} | {sources} | {statuses} |".format(
                path=item.get("path", ""),
                skill_packs=", ".join(item.get("skill_pack_card_ids") or [])
                or str(item.get("skill_pack_count", 0)),
                context_refs=str(item.get("context_ref_count", 0)),
                sources=", ".join(item.get("context_ref_sources") or []),
                statuses=", ".join(item.get("context_ref_statuses") or []),
            )
        )
    for item in context_items:
        lines.append(
            "| {path} | - | - | {source} | {status} |".format(
                path=item.get("path", ""),
                source=item.get("source_id", ""),
                status=item.get("status", ""),
            )
        )
    return lines


def _v2_risk_markdown_lines(risk_evidence: dict[str, Any]) -> list[str]:
    summary = (
        risk_evidence.get("summary")
        if isinstance(risk_evidence.get("summary"), dict)
        else {}
    )
    registers = list(risk_evidence.get("registers") or [])
    if not registers:
        return []

    risk_only_ids = _string_list(summary.get("risk_only_backend_ids"))
    gaps = _string_list(summary.get("invalid_risk_register_gaps"))
    lines = [
        "",
        "## V2 Backend Risk Register",
        "",
        f"- Risk registers: {summary.get('risk_register_count', len(registers))}",
        f"- Risk-only backends: {', '.join(risk_only_ids) if risk_only_ids else '-'}",
        f"- Invalid risk entries: {len(gaps)}",
        "",
        "| Register | Risk-Only Backends | Validation Gaps |",
        "| --- | --- | --- |",
    ]
    for register in registers:
        lines.append(
            "| {path} | {backend_ids} | {gaps} |".format(
                path=register.get("path", ""),
                backend_ids=", ".join(register.get("risk_only_backend_ids") or [])
                or "-",
                gaps=", ".join(register.get("validation_gaps") or []) or "-",
            )
        )
    return lines
