"""Build the S60 UE-internal composite executor source-readiness report.

S60 runs outside Unreal. It verifies that the project now has a registered
command-line executor source for a future UE-internal Movie Render Graph
composite run, while keeping the live render, UE-internal composite output,
human review, and production quality gates unclaimed.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S59 = ROOT / "ue_mrg_ue_internal_compositing_validation_blocker.latest.json"
DEFAULT_UPROJECT = REPO_ROOT / "UE58McpProbe" / "UE58McpProbe.uproject"
DEFAULT_EXECUTOR_SOURCE = REPO_ROOT / "UE58McpProbe" / "Content" / "Python" / "AmaraToonS60UEInternalCompositeExecutor.py"
DEFAULT_INIT_SOURCE = REPO_ROOT / "UE58McpProbe" / "Content" / "Python" / "init_unreal.py"
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_executor_source.latest.json"
DEFAULT_MIRROR_OUTPUT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s60" / "s60_ue_internal_composite_executor_source.json"

REQUIRED_EXECUTOR_TOKENS = [
    "class AmaraToonS60UEInternalCompositeExecutor",
    "COMPOSITE_GRAPH_ASSET_PATH",
    "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
    "MovieGraphPipeline",
    "MovieGraphInitConfig",
    "mrg_ue_internal_composite_execution_probe",
    "mrg_ue_internal_composite_execution_blocked_missing_graph",
    "ue_internal_composite_output_available",
    "production_compositing_quality_validated",
    "runtime_data_channel_receipt",
    "visible_niagara",
    "final_toon_quality_verified",
]

REQUIRED_INIT_TOKENS = [
    "import AmaraToonS60UEInternalCompositeExecutor",
    '"s60"',
    '"s60_ue_internal_composite"',
    "AmaraToonS60UEInternalCompositeExecutor.AmaraToonS60UEInternalCompositeExecutor",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_for(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s59_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S59_REPORT", str(DEFAULT_S59)))


def uproject_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_UE_PROJECT", str(DEFAULT_UPROJECT)))


def executor_source_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S60_EXECUTOR_SOURCE", str(DEFAULT_EXECUTOR_SOURCE)))


def init_source_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_INIT_UNREAL_SOURCE", str(DEFAULT_INIT_SOURCE)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S60_EXECUTOR_SOURCE_OUTPUT", str(DEFAULT_OUTPUT)))


def mirror_output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S60_EXECUTOR_SOURCE_MIRROR", str(DEFAULT_MIRROR_OUTPUT)))


def engine_association(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        return load_json(path).get("EngineAssociation")
    except Exception:
        return None


def token_status(text: str, tokens: list[str]) -> list[dict[str, Any]]:
    return [{"token": token, "present": token in text} for token in tokens]


def all_present(rows: list[dict[str, Any]]) -> bool:
    return all(bool(row.get("present")) for row in rows)


def s59_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "blocker_count": int(summary["blocker_count"]),
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "ue_internal_compositing_validation_passed": bool(summary["ue_internal_compositing_validation_passed"]),
        "production_compositing_quality_validated": bool(summary["production_compositing_quality_validated"]),
        "quality_reviewed": bool(summary["quality_reviewed"]),
        "production_quality_approved": bool(summary["production_quality_approved"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
    }


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s59 = load_json(s59_path())
    executor = executor_source_path()
    init = init_source_path()
    uproject = uproject_path()
    executor_text = executor.read_text(encoding="utf-8") if executor.is_file() else ""
    init_text = init.read_text(encoding="utf-8") if init.is_file() else ""
    executor_tokens = token_status(executor_text, REQUIRED_EXECUTOR_TOKENS)
    init_tokens = token_status(init_text, REQUIRED_INIT_TOKENS)
    editor_cmd = shutil.which("UnrealEditor-Cmd") or shutil.which("UnrealEditor-Cmd.exe")
    editor = shutil.which("UnrealEditor") or shutil.which("UnrealEditor.exe")
    source_ready = (
        executor.is_file()
        and init.is_file()
        and uproject.is_file()
        and all_present(executor_tokens)
        and all_present(init_tokens)
        and engine_association(uproject) == "5.8"
    )
    primary_blocker = "unreal_editor_cmd_not_on_path" if editor_cmd is None else "s60_execution_not_attempted"
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_executor_source_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s59_mrg_ue_internal_compositing_validation_blocker": s59_source_entry(s59_path(), s59),
        },
        "executor_source_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-executor-source-v1",
            "source_gate_ids": ["S59_mrg_ue_internal_compositing_validation_blocker"],
            "executor_class": "AmaraToonS60UEInternalCompositeExecutor",
            "executor_module": "AmaraToonS60UEInternalCompositeExecutor",
            "init_module": "init_unreal",
            "registered_executor_aliases": [
                "s60",
                "s60mrg",
                "s60_mrg",
                "s60composite",
                "s60_composite",
                "s60ueinternalcomposite",
                "s60_ue_internal_composite",
                "s60ueinternal",
                "s60_ue_internal",
            ],
            "source_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe",
            "target_composite_graph_asset_path": "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe",
            "pipeline_class": "MovieGraphPipeline",
            "pipeline_init_route": "direct_movie_graph_pipeline_initialize",
            "candidate_command": (
                "UnrealEditor-Cmd.exe UE58McpProbe/UE58McpProbe.uproject "
                "-game -MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor "
                "-AmaraToonExecutor=s60"
            ),
        },
        "source_files": {
            "ue_project": {
                "path": norm(uproject),
                "exists": uproject.is_file(),
                "engine_association": engine_association(uproject),
                "sha256": sha256_for(uproject) if uproject.is_file() else None,
            },
            "executor_source": {
                "path": norm(executor),
                "exists": executor.is_file(),
                "sha256": sha256_for(executor) if executor.is_file() else None,
                "required_token_count": len(REQUIRED_EXECUTOR_TOKENS),
                "token_checks": executor_tokens,
            },
            "init_source": {
                "path": norm(init),
                "exists": init.is_file(),
                "sha256": sha256_for(init) if init.is_file() else None,
                "required_token_count": len(REQUIRED_INIT_TOKENS),
                "token_checks": init_tokens,
            },
        },
        "environment": {
            "unreal_editor_cmd_on_path": editor_cmd is not None,
            "unreal_editor_cmd_path": editor_cmd,
            "unreal_editor_on_path": editor is not None,
            "unreal_editor_path": editor,
        },
        "validation": {
            "source_s59_current": True,
            "executor_source_exists": executor.is_file(),
            "init_registration_exists": init.is_file(),
            "required_executor_tokens_detected": all_present(executor_tokens),
            "required_init_tokens_detected": all_present(init_tokens),
            "ue_project_exists": uproject.is_file(),
            "engine_association_is_5_8": engine_association(uproject) == "5.8",
            "source_route_ready": source_ready,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
        },
        "blocker_rows": [
            {
                "blocker_id": "unreal_editor_cmd_not_on_path",
                "status": "blocked_unreal_editor_cmd_not_on_path" if editor_cmd is None else "not_blocking",
                "blocked": editor_cmd is None,
                "evidence": "UnrealEditor-Cmd was not discoverable via PATH in this shell." if editor_cmd is None else "UnrealEditor-Cmd is discoverable on PATH.",
            },
            {
                "blocker_id": "s60_execution_not_attempted",
                "status": "blocked_not_executed",
                "blocked": True,
                "evidence": "S60 source gate does not execute Unreal or request a render.",
            },
            {
                "blocker_id": "upstream_s59_blockers_present",
                "status": "blocked_upstream_s59_blockers_present",
                "blocked": True,
                "evidence": "S59 still records missing UE-internal composite output and blank human review result blockers.",
            },
        ],
        "summary": {
            "highest_evidence_level": "mrg_ue_internal_composite_executor_source_ready_unexecuted",
            "source_gate_count": 1,
            "executor_source_available": executor.is_file(),
            "executor_registered": all_present(init_tokens),
            "required_executor_token_count": len(REQUIRED_EXECUTOR_TOKENS),
            "required_executor_tokens_detected": all_present(executor_tokens),
            "ue_project_available": uproject.is_file(),
            "engine_association": engine_association(uproject),
            "unreal_editor_cmd_available": editor_cmd is not None,
            "source_route_ready": source_ready,
            "execution_attempted": False,
            "render_requested": False,
            "ue_internal_composite_output_available": False,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "primary_blocker": primary_blocker,
            "boundary": (
                "S60 proves only source readiness for a future UE-internal Movie Graph composite executor; "
                "it does not execute Unreal, request render, write UE-internal composite output, record a "
                "human review result, validate production compositing quality, prove runtime Data Channel "
                "receipt, prove visible Niagara, or verify final toon quality."
            ),
        },
        "remaining_gates": [
            "Make UnrealEditor-Cmd available or provide its absolute path for a live S60 execution attempt.",
            "Create or save the MRG_S60_UEInternalCompositeProbe Movie Graph asset if it is still missing.",
            "Run the registered -AmaraToonExecutor=s60 command-line route and require output hashes.",
            "Bind UE-internal composite output to completed human review results before production approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara.",
        ],
    }


def main() -> int:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mirror = mirror_output_path()
    mirror.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, mirror)
    print(f"wrote {path}")
    print(f"wrote {mirror}")
    print(
        "source_ready="
        f"{report['summary']['source_route_ready']} "
        f"executed={report['summary']['execution_attempted']} "
        f"ue_cmd={report['summary']['unreal_editor_cmd_available']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
