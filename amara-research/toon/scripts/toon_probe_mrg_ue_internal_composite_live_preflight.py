"""Build the S61 UE-internal composite live-execution preflight report.

S61 runs outside Unreal. It turns the S60 source-ready executor route into a
concrete command-line preflight by locating an absolute UnrealEditor-Cmd
candidate and checking the expected Movie Graph asset files on disk. It does
not start Unreal, request a render, or claim UE-internal composite output.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
DEFAULT_PLAN = ROOT / "fixtures" / "operation_plan.three_shot_vfx.sample.json"
DEFAULT_S60 = ROOT / "ue_mrg_ue_internal_composite_executor_source.latest.json"
DEFAULT_UPROJECT = REPO_ROOT / "UE58McpProbe" / "UE58McpProbe.uproject"
DEFAULT_RENDER_DIR = REPO_ROOT / "UE58McpProbe" / "Content" / "Amara" / "Toon" / "Render"
DEFAULT_EDITOR_CMD_ABSOLUTE = Path("G:/SteamLibrary/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
DEFAULT_OUTPUT = ROOT / "ue_mrg_ue_internal_composite_live_preflight.latest.json"
DEFAULT_MIRROR_OUTPUT = REPO_ROOT / "outputs" / "toon" / "mrq" / "s61" / "s61_ue_internal_composite_live_preflight.json"

DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe"
SOURCE_GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe"
TARGET_GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe"
SOURCE_GRAPH_FILE = "MRG_S48_SingleGraphMultilayerAOVProbe.uasset"
TARGET_GRAPH_FILE = "MRG_S60_UEInternalCompositeProbe.uasset"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_for(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def iso_mtime(path: Path) -> str | None:
    if not path.exists():
        return None
    return dt.datetime.fromtimestamp(path.stat().st_mtime, tz=dt.timezone.utc).isoformat(timespec="seconds")


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s60_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S60_EXECUTOR_SOURCE_REPORT", str(DEFAULT_S60)))


def uproject_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_UE_PROJECT", str(DEFAULT_UPROJECT)))


def render_dir_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_RENDER_DIR", str(DEFAULT_RENDER_DIR)))


def absolute_editor_cmd_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_UNREAL_EDITOR_CMD_ABSOLUTE", str(DEFAULT_EDITOR_CMD_ABSOLUTE)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S61_LIVE_PREFLIGHT_OUTPUT", str(DEFAULT_OUTPUT)))


def mirror_output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S61_LIVE_PREFLIGHT_MIRROR", str(DEFAULT_MIRROR_OUTPUT)))


def file_entry(path: Path) -> dict[str, Any]:
    exists = path.is_file()
    return {
        "path": norm(path),
        "exists": exists,
        "is_file": exists,
        "size_bytes": path.stat().st_size if exists else 0,
        "last_modified_utc": iso_mtime(path),
        "sha256": sha256_for(path) if exists else None,
    }


def render_asset_entry(asset_path: str, path: Path, role: str) -> dict[str, Any]:
    entry = file_entry(path)
    entry.update(
        {
            "asset_path": asset_path,
            "role": role,
            "filesystem_surface": "content_uasset_file",
        }
    )
    return entry


def engine_association(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        return load_json(path).get("EngineAssociation")
    except Exception:
        return None


def s60_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "sha256": sha256_for(path) if path.is_file() else None,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "source_route_ready": bool(summary["source_route_ready"]),
        "executor_source_available": bool(summary["executor_source_available"]),
        "executor_registered": bool(summary["executor_registered"]),
        "unreal_editor_cmd_available": bool(summary["unreal_editor_cmd_available"]),
        "execution_attempted": bool(summary["execution_attempted"]),
        "render_requested": bool(summary["render_requested"]),
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "ue_internal_compositing_validation_passed": bool(summary["ue_internal_compositing_validation_passed"]),
        "production_compositing_quality_validated": bool(summary["production_compositing_quality_validated"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
    }


def existing_render_assets(render_dir: Path) -> list[dict[str, Any]]:
    if not render_dir.is_dir():
        return []
    assets = []
    for path in sorted(render_dir.glob("*.uasset")):
        assets.append(
            {
                "name": path.name,
                "path": norm(path),
                "size_bytes": path.stat().st_size,
                "sha256": sha256_for(path),
            }
        )
    return assets


def quoted(path: Path) -> str:
    text = norm(path)
    return f'"{text}"' if " " in text else text


def candidate_command(editor_cmd: Path, uproject: Path) -> str:
    return (
        f"{quoted(editor_cmd)} {quoted(uproject)} {DEFAULT_MAP} "
        "-game "
        "-MoviePipelineLocalExecutorClass=/Script/MovieRenderPipelineCore.MoviePipelinePythonHostExecutor "
        "-AmaraToonExecutor=s60 "
        "-windowed -resx=640 -resy=360 -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput"
    )


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s60 = load_json(s60_path())
    uproject = uproject_path()
    render_dir = render_dir_path()
    absolute_editor_cmd = absolute_editor_cmd_path()
    source_graph_file = render_dir / SOURCE_GRAPH_FILE
    target_graph_file = render_dir / TARGET_GRAPH_FILE
    source_graph = render_asset_entry(SOURCE_GRAPH_ASSET_PATH, source_graph_file, "source_multilayer_graph")
    target_graph = render_asset_entry(TARGET_GRAPH_ASSET_PATH, target_graph_file, "target_ue_internal_composite_graph")
    editor_cmd_on_path = shutil.which("UnrealEditor-Cmd") or shutil.which("UnrealEditor-Cmd.exe")
    editor_on_path = shutil.which("UnrealEditor") or shutil.which("UnrealEditor.exe")
    editor_entry = file_entry(absolute_editor_cmd)
    source_graph_exists = bool(source_graph["exists"])
    target_graph_exists = bool(target_graph["exists"])
    absolute_editor_available = bool(editor_entry["exists"])
    preflight_passed = absolute_editor_available and uproject.is_file() and source_graph_exists and target_graph_exists
    primary_blocker = (
        "missing_s60_ue_internal_composite_graph_asset"
        if not target_graph_exists
        else "s61_execution_not_attempted"
    )
    evidence_level = (
        "mrg_ue_internal_composite_live_preflight_ready_unexecuted"
        if preflight_passed
        else "mrg_ue_internal_composite_live_preflight_blocked_missing_graph"
    )
    graph_state_clause = (
        "and the target MRG_S60_UEInternalCompositeProbe uasset exists"
        if target_graph_exists
        else "but the target MRG_S60_UEInternalCompositeProbe uasset is missing"
    )
    first_remaining_gate = (
        "Run the selected absolute UnrealEditor-Cmd command with -AmaraToonExecutor=s60 after MRG_S60_UEInternalCompositeProbe.uasset exists and require UE-internal output hashes."
        if target_graph_exists
        else "Create or save UE58McpProbe/Content/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe.uasset."
    )

    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "mode": "mrg_ue_internal_composite_live_preflight_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s60_mrg_ue_internal_composite_executor_source": s60_source_entry(s60_path(), s60),
        },
        "live_preflight_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-live-preflight-v1",
            "source_gate_ids": ["S60_mrg_ue_internal_composite_executor_source"],
            "preflight_surface": "outside_unreal_filesystem_editor_binary_and_content_asset_presence",
            "execution_policy": "no_unreal_process_started",
            "executor_alias": "s60",
            "executor_class": "AmaraToonS60UEInternalCompositeExecutor",
            "map": DEFAULT_MAP,
            "sequence": DEFAULT_SEQUENCE,
            "source_graph_asset_path": SOURCE_GRAPH_ASSET_PATH,
            "target_composite_graph_asset_path": TARGET_GRAPH_ASSET_PATH,
            "required_target_graph_filename": TARGET_GRAPH_FILE,
            "candidate_command": candidate_command(absolute_editor_cmd, uproject),
        },
        "editor_discovery": {
            "unreal_editor_cmd_on_path": editor_cmd_on_path is not None,
            "unreal_editor_cmd_path": editor_cmd_on_path,
            "unreal_editor_on_path": editor_on_path is not None,
            "unreal_editor_path": editor_on_path,
            "absolute_editor_cmd_candidate": editor_entry,
            "selected_unreal_editor_cmd": editor_entry,
            "absolute_editor_cmd_available": absolute_editor_available,
        },
        "project_files": {
            "ue_project": {
                "path": norm(uproject),
                "exists": uproject.is_file(),
                "engine_association": engine_association(uproject),
                "sha256": sha256_for(uproject) if uproject.is_file() else None,
            },
            "render_directory": {
                "path": norm(render_dir),
                "exists": render_dir.is_dir(),
            },
            "render_asset_inventory": existing_render_assets(render_dir),
            "graph_assets": {
                "source_graph": source_graph,
                "target_composite_graph": target_graph,
            },
        },
        "validation": {
            "source_s60_current": True,
            "absolute_unreal_editor_cmd_available": absolute_editor_available,
            "unreal_editor_cmd_on_path": editor_cmd_on_path is not None,
            "ue_project_exists": uproject.is_file(),
            "engine_association_is_5_8": engine_association(uproject) == "5.8",
            "render_directory_exists": render_dir.is_dir(),
            "source_graph_asset_file_exists": source_graph_exists,
            "target_composite_graph_asset_file_exists": target_graph_exists,
            "live_execution_preflight_passed": preflight_passed,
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
                "blocker_id": "missing_s60_ue_internal_composite_graph_asset",
                "status": "blocked_missing_graph_asset" if not target_graph_exists else "not_blocking",
                "blocked": not target_graph_exists,
                "evidence": (
                    f"Expected target graph file is absent: {norm(target_graph_file)}"
                    if not target_graph_exists
                    else f"Expected target graph file exists: {norm(target_graph_file)}"
                ),
            },
            {
                "blocker_id": "s61_execution_not_attempted",
                "status": "blocked_not_executed",
                "blocked": True,
                "evidence": "S61 is an outside-Unreal preflight and did not start UnrealEditor-Cmd.",
            },
            {
                "blocker_id": "upstream_s60_unexecuted",
                "status": "blocked_upstream_s60_unexecuted",
                "blocked": True,
                "evidence": "S60 records execution_attempted=false and render_requested=false.",
            },
        ],
        "summary": {
            "highest_evidence_level": evidence_level,
            "source_gate_count": 1,
            "absolute_unreal_editor_cmd_available": absolute_editor_available,
            "unreal_editor_cmd_on_path": editor_cmd_on_path is not None,
            "ue_project_available": uproject.is_file(),
            "engine_association": engine_association(uproject),
            "render_directory_available": render_dir.is_dir(),
            "existing_render_graph_asset_count": len(existing_render_assets(render_dir)),
            "source_graph_asset_file_exists": source_graph_exists,
            "target_composite_graph_asset_file_exists": target_graph_exists,
            "live_execution_preflight_passed": preflight_passed,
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
                "S61 proves only outside-Unreal live-execution preflight for the S60 UE-internal "
                "Movie Graph composite route: an absolute UnrealEditor-Cmd candidate exists "
                f"{graph_state_clause}. It does not start "
                "Unreal, request render, write UE-internal composite output, record a human review "
                "result, validate production compositing quality, prove runtime Data Channel receipt, "
                "prove visible Niagara, or verify final toon quality."
            ),
        },
        "remaining_gates": [
            first_remaining_gate,
            "Run the selected absolute UnrealEditor-Cmd command with -AmaraToonExecutor=s60 only after the graph asset exists.",
            "Require UE-internal composite output hashes before any compositing validation claim.",
            "Bind UE-internal composite output to completed human review results before production approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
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
        "s61_preflight="
        f"{report['summary']['live_execution_preflight_passed']} "
        f"absolute_editor={report['summary']['absolute_unreal_editor_cmd_available']} "
        f"target_graph={report['summary']['target_composite_graph_asset_file_exists']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
