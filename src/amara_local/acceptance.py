"""Acceptance pack generation for amara_local V1 review evidence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable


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
    seed_comparison_path: str | Path | None = None,
    live_execution: bool = False,
) -> dict[str, Any]:
    """Build a conservative PRD G1-G8 acceptance pack summary."""
    evidence = _evidence(
        manifest_path=manifest_path,
        screenshot_paths=screenshot_paths,
        blocker_report_paths=blocker_report_paths,
        retrieval_demo_path=retrieval_demo_path,
        kb_query_path=kb_query_path,
        seed_comparison_path=seed_comparison_path,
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


def _evidence(
    *,
    manifest_path: str | Path | None,
    screenshot_paths: Iterable[str | Path] | None,
    blocker_report_paths: Iterable[str | Path] | None,
    retrieval_demo_path: str | Path | None,
    kb_query_path: str | Path | None,
    seed_comparison_path: str | Path | None,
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
        "seed_comparison": _path_evidence(seed_comparison_path),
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
    screenshot_exists = any(item["exists"] for item in evidence["screenshots"])
    blocker_exists = any(item["exists"] for item in evidence["blocker_reports"])
    retrieval_exists = evidence["retrieval_demo"]["exists"]
    kb_exists = evidence["kb_query"]["exists"]
    seed_exists = evidence["seed_comparison"]["exists"]
    quality_exists = bool(pytest_result and coverage_result)
    live_ready = live_execution and manifest_exists and screenshot_exists

    return [
        {
            "gate": "G1 Boundary",
            "status": PASS if quality_exists else MISSING,
            "evidence": _text_or_missing(pytest_result),
            "gap": "" if quality_exists else "scoped safety test evidence is required",
        },
        {
            "gate": "G2 Evidence",
            "status": PARTIAL if manifest_exists and screenshot_exists else MISSING,
            "evidence": _paths([evidence["manifest"], *evidence["screenshots"]]),
            "gap": (
                "live UE screenshot evidence is still required"
                if manifest_exists and screenshot_exists
                else "manifest and screenshot evidence are required"
            ),
        },
        {
            "gate": "G3 Retrieval",
            "status": PASS if retrieval_exists else MISSING,
            "evidence": evidence["retrieval_demo"]["path"],
            "gap": "" if retrieval_exists else "retrieval demo output is required",
        },
        {
            "gate": "G4 Knowledge",
            "status": PASS if kb_exists else MISSING,
            "evidence": evidence["kb_query"]["path"],
            "gap": "" if kb_exists else "KB query output is required",
        },
        {
            "gate": "G5 End-to-end",
            "status": PASS if live_ready else NOT_PASSED,
            "evidence": _paths([evidence["manifest"], *evidence["screenshots"]]),
            "gap": "" if live_ready else "live UE execution evidence is required",
        },
        {
            "gate": "G6 Quality",
            "status": PASS if quality_exists else MISSING,
            "evidence": f"{pytest_result}; {coverage_result}".strip("; "),
            "gap": "" if quality_exists else "pytest and coverage results are required",
        },
        {
            "gate": "G7 Reproducibility",
            "status": PASS if seed_exists else MISSING,
            "evidence": evidence["seed_comparison"]["path"],
            "gap": "" if seed_exists else "two-seed comparison evidence is required",
        },
        {
            "gate": "G8 Resilience",
            "status": PASS if blocker_exists else MISSING,
            "evidence": _paths(evidence["blocker_reports"]),
            "gap": "" if blocker_exists else "blocker/failure-injection report is required",
        },
    ]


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
