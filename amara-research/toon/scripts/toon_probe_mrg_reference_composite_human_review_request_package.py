"""Build the S55 Movie Graph human review request package.

S55 runs outside Unreal. It consumes S52's review packet, S53's quality
criteria, and S54's pending review manifest, then writes a Markdown package a
future human art-direction reviewer can use. This is a request package only; it
is not a human review result, quality approval, UE-internal production
compositing validation, runtime Data Channel receipt, visible Niagara, or final
toon quality proof.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from toon_probe_mrg_reference_composite_output import (
    load_json,
    norm,
    resolve_path,
    sha256_for,
)


ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S52 = ROOT / "ue_mrg_reference_composite_review_packet.latest.json"
DEFAULT_S53 = ROOT / "ue_mrg_reference_composite_quality_criteria.latest.json"
DEFAULT_S54 = ROOT / "ue_mrg_reference_composite_human_review_manifest.latest.json"
DEFAULT_OUTPUT = ROOT / "ue_mrg_reference_composite_human_review_request_package.latest.json"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s55"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s52_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S52_REFERENCE_COMPOSITE_REVIEW_PACKET", str(DEFAULT_S52)))


def s53_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S53_REFERENCE_COMPOSITE_QUALITY_CRITERIA", str(DEFAULT_S53)))


def s54_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S54_REFERENCE_COMPOSITE_HUMAN_REVIEW_MANIFEST", str(DEFAULT_S54)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S55_REFERENCE_COMPOSITE_HUMAN_REVIEW_REQUEST_PACKAGE", str(DEFAULT_OUTPUT)))


def output_root() -> Path:
    return Path(os.environ.get("AMARA_TOON_S55_REFERENCE_COMPOSITE_HUMAN_REVIEW_REQUEST_ROOT", str(DEFAULT_OUTPUT_ROOT)))


def s52_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "review_packet_count": int(summary["review_packet_count"]),
        "review_packet_written": bool(summary["review_packet_written"]),
        "review_packet_hash_count": int(summary["review_packet_hash_count"]),
        "review_panel_count": int(summary["review_panel_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def s53_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "review_packet_count": int(summary["review_packet_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "review_criterion_count": int(summary["review_criterion_count"]),
        "blocking_criterion_count": int(summary["blocking_criterion_count"]),
        "criteria_declared": bool(summary["criteria_declared"]),
        "automated_quality_decision": bool(summary["automated_quality_decision"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def s54_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "review_packet_count": int(summary["review_packet_count"]),
        "frames_review_ready": int(summary["frames_review_ready"]),
        "review_criterion_count": int(summary["review_criterion_count"]),
        "blocking_criterion_count": int(summary["blocking_criterion_count"]),
        "criterion_review_slot_count": int(summary["criterion_review_slot_count"]),
        "pending_criterion_count": int(summary["pending_criterion_count"]),
        "review_result_recorded": bool(summary["review_result_recorded"]),
        "human_review_performed": bool(summary["human_review_performed"]),
        "review_decision": summary["review_decision"],
        "automated_quality_decision": bool(summary["automated_quality_decision"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "multi_layer_production_aov_compositing": bool(summary["multi_layer_production_aov_compositing"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
    }


def verify_packet(packet: dict[str, Any]) -> Path:
    packet_path = resolve_path(str(packet["path"]))
    expected_sha256 = str(packet["sha256"])
    actual_sha256 = sha256_for(packet_path)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            f"S55 source review packet hash mismatch for {packet['path']}: "
            f"{actual_sha256} != {expected_sha256}"
        )
    return packet_path


def criteria_by_id(s53: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(criterion["criterion_id"]): criterion for criterion in s53["review_criteria"]}


def package_text(
    plan: dict[str, Any],
    packet: dict[str, Any],
    criteria: dict[str, dict[str, Any]],
    slots: list[dict[str, Any]],
) -> str:
    lines = [
        "# S55 Human Review Request",
        "",
        f"Plan trace: {plan['trace_id']}",
        f"Styleboard: {plan['styleboard_id']}",
        "",
        "Source gates",
        "- S52: review packet/contact sheet hash verified.",
        "- S53: blocking quality criteria declared.",
        "- S54: pending review slots exported.",
        "",
        "Review packet",
        f"- Path: {packet['path']}",
        f"- SHA-256: {packet['sha256']}",
        "",
        "Requested criteria",
    ]
    for slot in slots:
        criterion_id = str(slot["criterion_id"])
        criterion = criteria[criterion_id]
        lines.extend(
            [
                f"- {criterion_id}: pending",
                f"  - Label: {criterion['label']}",
                f"  - Blocking: {str(bool(slot['blocking'])).lower()}",
                f"  - Pass condition: {criterion['pass_condition']}",
            ]
        )
    lines.extend(
        [
            "",
            "No human review result is recorded in this request package.",
            "No production quality approval is recorded in this request package.",
            "No runtime Data Channel receipt, visible Niagara, or final toon quality is claimed.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_request_package(
    destination: Path,
    plan: dict[str, Any],
    packet: dict[str, Any],
    criteria: dict[str, dict[str, Any]],
    slots: list[dict[str, Any]],
) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(package_text(plan, packet, criteria, slots), encoding="utf-8")
    data = destination.read_bytes()
    return {
        "path": norm(destination),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "package_role": "human_review_request_markdown",
        "source_review_packet_path": packet["path"],
        "source_review_packet_sha256": packet["sha256"],
        "criterion_ids": [str(slot["criterion_id"]) for slot in slots],
        "review_status": "ready_for_human_art_direction_review",
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s52 = load_json(s52_path())
    s53 = load_json(s53_path())
    s54 = load_json(s54_path())
    packet = s52["review_packet_outputs"][0]
    verify_packet(packet)
    slots = copy.deepcopy(s54["criterion_review_slots"])
    request_package = write_request_package(
        output_root() / "s55_reference_composite_human_review_request.md",
        plan,
        packet,
        criteria_by_id(s53),
        slots,
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_reference_composite_human_review_request_package_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s52_mrg_reference_composite_review_packet": s52_source_entry(s52_path(), s52),
            "s53_mrg_reference_composite_quality_criteria": s53_source_entry(s53_path(), s53),
            "s54_mrg_reference_composite_human_review_manifest": s54_source_entry(s54_path(), s54),
        },
        "human_review_request_contract": {
            "contract_version": "toon-mrg-reference-composite-human-review-request-v1",
            "source_gate_id": "S54_mrg_reference_composite_human_review_manifest",
            "request_status": "ready_for_human_art_direction_review",
            "review_actor_type": "human_art_direction_reviewer",
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
        },
        "request_package_outputs": [request_package],
        "requested_criterion_slots": slots,
        "validation": {
            "source_s52_current": True,
            "source_s53_current": True,
            "source_s54_current": True,
            "request_package_written": True,
            "request_package_hash_verified": True,
            "criterion_slots_exported": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "summary": {
            "highest_evidence_level": "mrg_reference_composite_human_review_request_package",
            "source_gate_count": 3,
            "review_packet_count": int(s52["summary"]["review_packet_count"]),
            "frames_review_ready": int(s52["summary"]["frames_review_ready"]),
            "review_criterion_count": int(s53["summary"]["review_criterion_count"]),
            "blocking_criterion_count": int(s53["summary"]["blocking_criterion_count"]),
            "requested_criterion_slot_count": len(slots),
            "review_request_package_count": 1,
            "review_request_package_written": True,
            "review_result_recorded": False,
            "human_review_performed": False,
            "review_decision": "pending",
            "automated_quality_decision": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": "awaiting_human_art_direction_review_result",
            "boundary": (
                "Human review request package over S52 packet, S53 criteria, "
                "and S54 pending slots only; it does not prove human "
                "art-direction approval, production compositing quality, runtime "
                "Data Channel receipt, visible Niagara, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Record a real human art-direction review result for every requested criterion.",
            "Repeat with UE-internal production compositing validation.",
            "Repeat with runtime Data Channel receipt and visible project-owned Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    for output in report["request_package_outputs"]:
        print(f"wrote {output['path']} {output['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
