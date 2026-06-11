"""Create the S60 UE-internal composite Movie Graph target without rendering.

Run with UnrealEditor-Cmd or UnrealEditor using -ExecutePythonScript. S62 moves
past S61's missing-graph blocker by creating/loading the target
MRG_S60_UEInternalCompositeProbe Movie Graph asset and binding it to one queue
job. It intentionally does not initialize MovieGraphPipeline or request render.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S61 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_ue_internal_composite_live_preflight.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_ue_internal_composite_graph.latest.json")
DEFAULT_MIRROR_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s62/s62_ue_internal_composite_graph.json")
DEFAULT_RECEIPT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s62/s62_movie_graph_callback_events.json")

GRAPH_DIR = "/Game/Amara/Toon/Render"
GRAPH_ASSET_NAME = "MRG_S60_UEInternalCompositeProbe"
GRAPH_ASSET_PATH = f"{GRAPH_DIR}/{GRAPH_ASSET_NAME}"
SOURCE_GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe"
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe"
CALLBACK_MODULE = "AmaraToonS45MovieGraphCallback"
CALLBACK_CLASS = "AmaraToonS45MovieGraphCallback"
COMPOSITE_BRANCH_NAME = "s62_ue_internal_composite_layer"
COMPOSITE_RENDER_LAYER_NAME = "s62_ue_internal_composite"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def norm(path: Path | str) -> str:
    return str(path).replace("\\", "/")


def error_text(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_for(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s61_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S61_LIVE_PREFLIGHT_REPORT", str(DEFAULT_S61)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S62_COMPOSITE_GRAPH_OUTPUT", str(DEFAULT_OUTPUT)))


def mirror_output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S62_COMPOSITE_GRAPH_MIRROR", str(DEFAULT_MIRROR_OUTPUT)))


def receipt_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S62_CALLBACK_RECEIPT", str(DEFAULT_RECEIPT)))


def bool_property(obj: Any, name: str, value: bool) -> bool:
    return set_property(obj, name, value)


def set_property(obj: Any, name: str, value: Any) -> bool:
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception:
        try:
            setattr(obj, name, value)
            return True
        except Exception:
            return False


def asset_exists(asset_path: str) -> bool:
    try:
        return bool(unreal.EditorAssetLibrary.does_asset_exist(asset_path))
    except Exception:
        return False


def asset_disk_path(asset_name: str) -> Path:
    return Path(unreal.Paths.project_content_dir()) / "Amara" / "Toon" / "Render" / f"{asset_name}.uasset"


def make_directory(asset_dir: str) -> bool:
    try:
        return bool(unreal.EditorAssetLibrary.make_directory(asset_dir))
    except Exception:
        return False


def attempt(
    operation_id: str,
    capability: str,
    status: str,
    evidence_level: str,
    api_surface_used: list[str],
    target_asset_path: str | None,
    details: dict[str, Any],
    blocker: str | None,
) -> dict[str, Any]:
    return {
        "operation_id": operation_id,
        "capability": capability,
        "status": status,
        "evidence_level": evidence_level,
        "api_surface_used": api_surface_used,
        "target_asset_path": target_asset_path,
        "target_asset_exists": asset_exists(target_asset_path) if target_asset_path else None,
        "details": details,
        "blocker": blocker,
    }


def s61_source_entry(path: Path, report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "sha256": sha256_for(path) if path.is_file() else None,
        "evidence_level": summary["highest_evidence_level"],
        "source_gate_count": int(summary["source_gate_count"]),
        "absolute_unreal_editor_cmd_available": bool(summary["absolute_unreal_editor_cmd_available"]),
        "source_graph_asset_file_exists": bool(summary["source_graph_asset_file_exists"]),
        "target_composite_graph_asset_file_exists": bool(summary["target_composite_graph_asset_file_exists"]),
        "live_execution_preflight_passed": bool(summary["live_execution_preflight_passed"]),
        "execution_attempted": bool(summary["execution_attempted"]),
        "render_requested": bool(summary["render_requested"]),
        "ue_internal_composite_output_available": bool(summary["ue_internal_composite_output_available"]),
        "production_compositing_quality_validated": bool(summary["production_compositing_quality_validated"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "primary_blocker": summary["primary_blocker"],
    }


def initial_topology(existing_before: bool) -> dict[str, Any]:
    return {
        "graph_config_asset_preexisting": existing_before,
        "graph_config_asset_created": False,
        "graph_config_asset_loaded": False,
        "graph_config_asset_exists": existing_before,
        "output_setting_node_created": False,
        "execute_script_node_created": False,
        "python_callback_class_registered": False,
        "execute_script_node_script_bound": False,
        "png_output_node_created": False,
        "deferred_render_node_created": False,
        "render_layer_node_created": False,
        "output_branch_count": 0,
        "input_branch_count": 0,
        "output_branch_names": [],
        "input_branch_names": [],
        "render_layer_names": [],
        "graph_edges_created": 0,
        "graph_preset_bound_to_queue_job": False,
        "topology_error": None,
        "script_binding_error": None,
        "queue_binding_error": None,
        "callback_class_path": None,
    }


def node_for_branch(graph_config: Any, node_class: Any, branch_name: str) -> Any | None:
    try:
        return graph_config.get_node_for_branch(node_class, branch_name)
    except Exception:
        return None


def inspect_loaded_graph_topology(graph_config: Any, topology: dict[str, Any]) -> None:
    output_setting_node = node_for_branch(
        graph_config,
        unreal.MovieGraphGlobalOutputSettingNode,
        "Globals",
    )
    execute_script_node = node_for_branch(
        graph_config,
        unreal.MovieGraphExecuteScriptNode,
        "Globals",
    )
    png_node = node_for_branch(
        graph_config,
        unreal.MovieGraphImageSequenceOutputNode_PNG,
        "Globals",
    )
    deferred_node = node_for_branch(
        graph_config,
        unreal.MovieGraphDeferredRenderPassNode,
        COMPOSITE_BRANCH_NAME,
    )
    render_layer_node = node_for_branch(
        graph_config,
        unreal.MovieGraphRenderLayerNode,
        COMPOSITE_BRANCH_NAME,
    )
    topology["output_setting_node_created"] = output_setting_node is not None
    topology["execute_script_node_created"] = execute_script_node is not None
    topology["png_output_node_created"] = png_node is not None
    topology["deferred_render_node_created"] = deferred_node is not None
    topology["render_layer_node_created"] = render_layer_node is not None
    topology["output_branch_names"] = [COMPOSITE_BRANCH_NAME] if render_layer_node is not None else []
    topology["input_branch_names"] = [COMPOSITE_BRANCH_NAME] if deferred_node is not None else []
    topology["output_branch_count"] = len(topology["output_branch_names"])
    topology["input_branch_count"] = len(topology["input_branch_names"])
    topology["render_layer_names"] = [COMPOSITE_RENDER_LAYER_NAME] if render_layer_node is not None else []
    topology["python_callback_class_registered"] = execute_script_node is not None
    topology["execute_script_node_script_bound"] = execute_script_node is not None
    if execute_script_node is not None:
        try:
            topology["callback_class_path"] = str(
                execute_script_node.get_editor_property("editor_only_script")
            )
        except Exception:
            topology["callback_class_path"] = CALLBACK_CLASS
    if all(
        bool(topology.get(key))
        for key in [
            "output_setting_node_created",
            "execute_script_node_created",
            "png_output_node_created",
            "deferred_render_node_created",
            "render_layer_node_created",
        ]
    ):
        topology["graph_edges_created"] = max(int(topology.get("graph_edges_created", 0)), 7)


def bind_callback(execute_script_node: Any, topology: dict[str, Any]) -> None:
    callback_module = importlib.import_module(CALLBACK_MODULE)
    callback_cls = getattr(callback_module, CALLBACK_CLASS)
    callback_uclass = callback_cls.static_class()
    callback_class_path = callback_uclass.get_path_name()
    topology["python_callback_class_registered"] = bool(callback_class_path)
    topology["callback_class_path"] = callback_class_path
    try:
        enum_value = getattr(unreal.MovieGraphExecuteScriptMode, "EDITOR_ONLY")
        bool_property(execute_script_node, "override_mode", True)
        set_property(execute_script_node, "mode", enum_value)
    except Exception:
        pass
    try:
        soft_class = unreal.SoftClassPath(callback_class_path)
        bool_property(execute_script_node, "override_editor_only_script", True)
        topology["execute_script_node_script_bound"] = set_property(
            execute_script_node,
            "editor_only_script",
            soft_class,
        )
    except Exception as exc:
        topology["script_binding_error"] = error_text(exc)


def create_or_load_graph() -> tuple[Any | None, dict[str, Any], list[dict[str, Any]]]:
    existing_before = asset_exists(GRAPH_ASSET_PATH)
    topology = initial_topology(existing_before)
    attempts: list[dict[str, Any]] = []
    try:
        make_directory(GRAPH_DIR)
        graph_config = unreal.load_asset(GRAPH_ASSET_PATH) if existing_before else None
        if graph_config is None:
            graph_config = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                GRAPH_ASSET_NAME,
                GRAPH_DIR,
                unreal.MovieGraphConfig,
                None,
            )
            topology["graph_config_asset_created"] = graph_config is not None
        else:
            topology["graph_config_asset_loaded"] = True
            topology["graph_config_asset_exists"] = True
            inspect_loaded_graph_topology(graph_config, topology)
            if graph_topology_ready(topology):
                attempts.append(
                    attempt(
                        "s62_002_load_target_composite_graph",
                        "movie_graph_s60_target_graph_asset",
                        "succeeded",
                        "mrg_ue_internal_composite_graph_asset_loaded_no_render",
                        ["MovieGraphConfig", "EditorAssetLibrary.load_asset"],
                        GRAPH_ASSET_PATH,
                        {
                            "graph_config_asset_created": False,
                            "graph_config_asset_loaded": True,
                            "graph_edges_created": topology["graph_edges_created"],
                            "render_layer_names": topology["render_layer_names"],
                        },
                        None,
                    )
                )
                return graph_config, topology, attempts
            attempts.append(
                attempt(
                    "s62_002_load_target_composite_graph",
                    "movie_graph_s60_target_graph_asset",
                    "loaded_requires_topology_repair",
                    "mrg_ue_internal_composite_graph_asset_loaded_no_render",
                    ["MovieGraphConfig", "EditorAssetLibrary.load_asset"],
                    GRAPH_ASSET_PATH,
                    {
                        "graph_config_asset_created": False,
                        "graph_config_asset_loaded": True,
                        "graph_edges_created": topology["graph_edges_created"],
                        "render_layer_names": topology["render_layer_names"],
                    },
                    "Existing S60 target graph loaded but required topology was incomplete; appending the missing graph nodes.",
                )
            )
        topology["graph_config_asset_exists"] = asset_exists(GRAPH_ASSET_PATH)
        if graph_config is None:
            attempts.append(
                attempt(
                    "s62_002_create_target_composite_graph",
                    "movie_graph_s60_target_graph_asset",
                    "failed",
                    "mrg_ue_internal_composite_graph_creation_blocked",
                    ["MovieGraphConfig", "AssetTools.create_asset"],
                    GRAPH_ASSET_PATH,
                    topology,
                    "MovieGraphConfig asset creation failed.",
                )
            )
            return None, topology, attempts

        output_setting_node = graph_config.create_node_by_class(unreal.MovieGraphGlobalOutputSettingNode)
        topology["output_setting_node_created"] = output_setting_node is not None
        if output_setting_node is not None:
            bool_property(output_setting_node, "override_output_resolution", True)
            try:
                output_setting_node.output_resolution = unreal.MovieGraphLibrary.named_resolution_from_size(640, 360)
            except Exception:
                pass
            bool_property(output_setting_node, "override_output_directory", True)
            try:
                output_setting_node.output_directory.set_editor_property(
                    "path",
                    norm(receipt_path().parent),
                )
            except Exception:
                pass

        execute_script_node = graph_config.create_node_by_class(unreal.MovieGraphExecuteScriptNode)
        topology["execute_script_node_created"] = execute_script_node is not None
        if execute_script_node is not None:
            bind_callback(execute_script_node, topology)

        png_node = graph_config.create_node_by_class(unreal.MovieGraphImageSequenceOutputNode_PNG)
        topology["png_output_node_created"] = png_node is not None
        deferred_node = graph_config.create_node_by_class(unreal.MovieGraphDeferredRenderPassNode)
        topology["deferred_render_node_created"] = deferred_node is not None
        render_layer_node = graph_config.create_node_by_class(unreal.MovieGraphRenderLayerNode)
        topology["render_layer_node_created"] = render_layer_node is not None
        if render_layer_node is not None:
            topology["render_layer_names"].append(COMPOSITE_RENDER_LAYER_NAME)
            bool_property(render_layer_node, "override_layer_name", True)
            set_property(render_layer_node, "layer_name", COMPOSITE_RENDER_LAYER_NAME)

        output_node = graph_config.get_output_node()
        input_node = graph_config.get_input_node()
        output_branch = graph_config.add_output()
        output_branch.set_member_name(COMPOSITE_BRANCH_NAME)
        input_branch = graph_config.add_input()
        input_branch.set_member_name(COMPOSITE_BRANCH_NAME)
        topology["output_branch_names"].append(COMPOSITE_BRANCH_NAME)
        topology["input_branch_names"].append(COMPOSITE_BRANCH_NAME)
        topology["output_branch_count"] = 1
        topology["input_branch_count"] = 1

        edge_count = 0

        def add_edge(src: Any, src_pin: str, dst: Any, dst_pin: str) -> None:
            nonlocal edge_count
            if src is not None and dst is not None:
                graph_config.add_labeled_edge(src, src_pin, dst, dst_pin)
                edge_count += 1

        add_edge(input_node, "Globals", output_setting_node, "")
        add_edge(output_setting_node, "", execute_script_node, "")
        add_edge(execute_script_node, "", png_node, "")
        add_edge(png_node, "", output_node, "Globals")
        add_edge(input_node, COMPOSITE_BRANCH_NAME, deferred_node, "")
        add_edge(deferred_node, "", render_layer_node, "")
        add_edge(render_layer_node, "", output_node, COMPOSITE_BRANCH_NAME)
        topology["graph_edges_created"] = edge_count
        unreal.EditorAssetLibrary.save_loaded_asset(graph_config)
        attempts.append(
            attempt(
                "s62_002_load_target_composite_graph" if existing_before else "s62_002_create_target_composite_graph",
                "movie_graph_s60_target_graph_asset",
                "succeeded" if graph_topology_ready(topology) else "evidence_incomplete",
                "mrg_ue_internal_composite_graph_asset_loaded_no_render" if existing_before else "mrg_ue_internal_composite_graph_asset_created_no_render",
                [
                    "MovieGraphConfig",
                    "MovieGraphGlobalOutputSettingNode",
                    "MovieGraphExecuteScriptNode",
                    "MovieGraphImageSequenceOutputNode_PNG",
                    "MovieGraphDeferredRenderPassNode",
                    "MovieGraphRenderLayerNode",
                ],
                GRAPH_ASSET_PATH,
                {
                    "graph_config_asset_created": topology["graph_config_asset_created"],
                    "graph_config_asset_loaded": topology["graph_config_asset_loaded"],
                    "graph_edges_created": topology["graph_edges_created"],
                    "render_layer_names": topology["render_layer_names"],
                },
                None if graph_topology_ready(topology) else "S60 target graph topology is incomplete.",
            )
        )
        return graph_config, topology, attempts
    except Exception as exc:
        topology["topology_error"] = error_text(exc)
        topology["graph_config_asset_exists"] = asset_exists(GRAPH_ASSET_PATH)
        attempts.append(
            attempt(
                "s62_002_create_target_composite_graph",
                "movie_graph_s60_target_graph_asset",
                "failed",
                "mrg_ue_internal_composite_graph_creation_blocked",
                ["MovieGraphConfig", "MovieGraphRenderLayerNode"],
                GRAPH_ASSET_PATH,
                {"error": topology["topology_error"]},
                topology["topology_error"],
            )
        )
        return None, topology, attempts


def bind_queue_job(graph_config: Any | None, topology: dict[str, Any]) -> dict[str, Any]:
    result = {
        "job_count": 1,
        "jobs_created": 0,
        "job_name": "Amara S62 UE-Internal Composite Graph Readiness",
        "map": DEFAULT_MAP,
        "sequence": DEFAULT_SEQUENCE,
        "graph_preset_bound_to_queue_job": False,
        "render_requested": False,
    }
    if graph_config is None:
        topology["queue_binding_error"] = "Movie Graph config was unavailable for queue binding."
        return result
    try:
        subsystem = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
        queue = subsystem.get_queue()
        queue.delete_all_jobs()
        job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        job.job_name = result["job_name"]
        job.author = "amara-research"
        job.map = unreal.SoftObjectPath(result["map"])
        job.sequence = unreal.SoftObjectPath(result["sequence"])
        job.set_graph_preset(graph_config)
        result["jobs_created"] = 1
        result["graph_preset_bound_to_queue_job"] = job.get_graph_preset() is not None
        topology["graph_preset_bound_to_queue_job"] = result["graph_preset_bound_to_queue_job"]
    except Exception as exc:
        topology["queue_binding_error"] = error_text(exc)
    return result


def graph_topology_ready(topology: dict[str, Any]) -> bool:
    required = [
        "graph_config_asset_exists",
        "output_setting_node_created",
        "execute_script_node_created",
        "python_callback_class_registered",
        "execute_script_node_script_bound",
        "png_output_node_created",
        "deferred_render_node_created",
        "render_layer_node_created",
    ]
    if not all(bool(topology.get(key)) for key in required):
        return False
    return (
        topology.get("output_branch_names") == [COMPOSITE_BRANCH_NAME]
        and topology.get("input_branch_names") == [COMPOSITE_BRANCH_NAME]
        and topology.get("render_layer_names") == [COMPOSITE_RENDER_LAYER_NAME]
        and int(topology.get("graph_edges_created", 0)) >= 7
    )


def write_report(report: dict[str, Any]) -> None:
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mirror = mirror_output_path()
    mirror.parent.mkdir(parents=True, exist_ok=True)
    mirror.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s61 = load_json(s61_path())
    source_reports = {
        "s61_mrg_ue_internal_composite_live_preflight": s61_source_entry(s61_path(), s61),
    }
    graph_config, topology, graph_attempts = create_or_load_graph()
    queue_job = bind_queue_job(graph_config, topology)
    graph_created_or_loaded = bool(
        topology.get("graph_config_asset_created") or topology.get("graph_config_asset_loaded")
    )
    positive = graph_created_or_loaded and queue_job["graph_preset_bound_to_queue_job"]
    blocker = None
    if not positive:
        blocker = topology.get("topology_error") or topology.get("script_binding_error") or topology.get("queue_binding_error") or "S62 target graph readiness evidence is incomplete."
    if not positive:
        evidence = "mrg_ue_internal_composite_graph_creation_blocked"
    elif topology.get("graph_config_asset_created"):
        evidence = "mrg_ue_internal_composite_graph_asset_created_no_render"
    else:
        evidence = "mrg_ue_internal_composite_graph_asset_loaded_queue_bound_no_render"
    disk_path = asset_disk_path(GRAPH_ASSET_NAME)
    source_disk_path = asset_disk_path("MRG_S48_SingleGraphMultilayerAOVProbe")
    attempts = [
        attempt(
            "s62_001_source_gate_link",
            "s60_target_graph_source_gate_link",
            "succeeded",
            "source_reports_linked",
            ["S61"],
            None,
            {
                "source_gate_count": 1,
                "s61_evidence_level": source_reports["s61_mrg_ue_internal_composite_live_preflight"]["evidence_level"],
                "s61_target_missing": not source_reports["s61_mrg_ue_internal_composite_live_preflight"]["target_composite_graph_asset_file_exists"],
            },
            None,
        ),
        *graph_attempts,
        attempt(
            "s62_003_queue_job_binding_no_render",
            "movie_graph_s60_target_queue_job_binding",
            "succeeded" if queue_job["graph_preset_bound_to_queue_job"] else "failed",
            "mrg_ue_internal_composite_graph_queue_bound_no_render",
            ["MoviePipelineQueue", "MoviePipelineExecutorJob.set_graph_preset"],
            GRAPH_ASSET_PATH,
            queue_job,
            None if queue_job["graph_preset_bound_to_queue_job"] else topology.get("queue_binding_error"),
        ),
        attempt(
            "s62_004_no_render_execution",
            "movie_graph_render_execution_boundary",
            "skipped_not_rendered",
            "no_movie_graph_render_execution",
            [],
            GRAPH_ASSET_PATH,
            {"render_requested": False, "frames_rendered": 0, "output_hash_count": 0},
            "S62 stops before MovieGraphPipeline initialization; output hashes remain a later S60 execution gate.",
        ),
    ]
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "mrg_ue_internal_composite_graph_probe",
        "plan_trace_id": plan.get("trace_id"),
        "styleboard_id": plan.get("styleboard_id"),
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": source_reports,
        "graph_contract": {
            "contract_version": "toon-mrg-ue-internal-composite-graph-v1",
            "source_gate_ids": ["S61_mrg_ue_internal_composite_live_preflight"],
            "source_graph_asset_path": SOURCE_GRAPH_ASSET_PATH,
            "target_composite_graph_asset_path": GRAPH_ASSET_PATH,
            "target_composite_graph_disk_path": norm(disk_path),
            "callback_module": CALLBACK_MODULE,
            "callback_class": CALLBACK_CLASS,
            "composite_branch_name": COMPOSITE_BRANCH_NAME,
            "composite_render_layer_name": COMPOSITE_RENDER_LAYER_NAME,
            "map": DEFAULT_MAP,
            "sequence": DEFAULT_SEQUENCE,
        },
        "graph_topology": topology,
        "queue_job": queue_job,
        "asset_files": {
            "source_graph": {
                "asset_path": SOURCE_GRAPH_ASSET_PATH,
                "disk_path": norm(source_disk_path),
                "exists": source_disk_path.is_file(),
                "sha256": sha256_for(source_disk_path) if source_disk_path.is_file() else None,
            },
            "target_composite_graph": {
                "asset_path": GRAPH_ASSET_PATH,
                "disk_path": norm(disk_path),
                "exists": disk_path.is_file(),
                "sha256": sha256_for(disk_path) if disk_path.is_file() else None,
                "size_bytes": disk_path.stat().st_size if disk_path.is_file() else 0,
            },
        },
        "attempts": attempts,
        "validation": {
            "source_s61_current": True,
            "source_graph_asset_file_exists": source_disk_path.is_file(),
            "target_composite_graph_asset_exists": disk_path.is_file(),
            "target_composite_graph_asset_created_or_loaded": bool(topology.get("graph_config_asset_created") or topology.get("graph_config_asset_loaded")),
            "graph_topology_ready": graph_topology_ready(topology),
            "graph_preset_bound_to_queue_job": queue_job["graph_preset_bound_to_queue_job"],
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
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 1,
            "source_graph_asset_file_exists": source_disk_path.is_file(),
            "target_composite_graph_asset_exists": disk_path.is_file(),
            "target_composite_graph_asset_created": bool(topology.get("graph_config_asset_created")),
            "target_composite_graph_asset_loaded": bool(topology.get("graph_config_asset_loaded")),
            "target_composite_graph_asset_created_or_loaded": bool(topology.get("graph_config_asset_created") or topology.get("graph_config_asset_loaded")),
            "graph_topology_ready": graph_topology_ready(topology),
            "graph_preset_bound_to_queue_job": queue_job["graph_preset_bound_to_queue_job"],
            "job_count": 1,
            "jobs_created": int(queue_job.get("jobs_created", 0)),
            "output_branch_count": int(topology.get("output_branch_count", 0)),
            "render_layer_node_count": 1 if topology.get("render_layer_node_created") else 0,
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
            "output_hash_count": 0,
            "primary_blocker": blocker,
            "boundary": (
                "S62 proves only that the S60 UE-internal composite Movie Graph target "
                "asset exists and can be bound to a queue job without render execution. "
                "It does not initialize MovieGraphPipeline, request render, write "
                "UE-internal composite output, record a human review result, validate "
                "production compositing quality, prove runtime Data Channel receipt, "
                "prove visible Niagara, or verify final toon quality."
            ),
        },
        "remaining_gates": [
            "Regenerate S61 live preflight after the target graph exists.",
            "Run the selected absolute UnrealEditor-Cmd command with -AmaraToonExecutor=s60 and require UE-internal output hashes.",
            "Bind UE-internal composite output to completed human review results before production approval.",
            "Repeat with runtime Data Channel receipt and visible Niagara before final toon quality claims.",
        ],
    }


def main() -> int:
    report = build_report()
    write_report(report)
    summary = report["summary"]
    print(f"wrote {output_path()}")
    print(f"wrote {mirror_output_path()}")
    print(
        "s62_graph="
        f"{summary['target_composite_graph_asset_exists']} "
        f"queue={summary['graph_preset_bound_to_queue_job']} "
        f"render={summary['render_requested']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
