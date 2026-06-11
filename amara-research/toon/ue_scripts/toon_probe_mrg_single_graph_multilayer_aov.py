"""Create a single Movie Graph config with two render-layer/AOV branches.

S48 follows S47 by moving from two graph-backed jobs to one graph topology with
beauty/debug branches. It does not start a render and must not be used as
output, compositing, Data Channel, Niagara visibility, or final-quality proof.
"""

from __future__ import annotations

import datetime as dt
import importlib
import json
import os
from pathlib import Path
from typing import Any

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S34 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_layer_aov_mrq.latest.json")
DEFAULT_S45 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_callback_execution_probe.latest.json")
DEFAULT_S47 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_beauty_debug_output_probe.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_single_graph_multilayer_aov_probe.latest.json")
DEFAULT_RECEIPT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s48/s48_movie_graph_callback_events.json")

GRAPH_DIR = "/Game/Amara/Toon/Render"
GRAPH_ASSET_NAME = "MRG_S48_SingleGraphMultilayerAOVProbe"
GRAPH_ASSET_PATH = f"{GRAPH_DIR}/{GRAPH_ASSET_NAME}"
CALLBACK_MODULE = "AmaraToonS45MovieGraphCallback"
CALLBACK_CLASS = "AmaraToonS45MovieGraphCallback"
BRANCHES = [
    {
        "role": "beauty",
        "branch_name": "s48_beauty_layer",
        "render_layer_name": "s48_beauty",
    },
    {
        "role": "debug",
        "branch_name": "s48_debug_layer",
        "render_layer_name": "s48_debug",
    },
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def norm(path: Path | str) -> str:
    return str(path).replace("\\", "/")


def error_text(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s34_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S34_REPORT", str(DEFAULT_S34)))


def s45_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S45_REPORT", str(DEFAULT_S45)))


def s47_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S47_REPORT", str(DEFAULT_S47)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S48_REPORT", str(DEFAULT_OUTPUT)))


def receipt_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S48_CALLBACK_RECEIPT", str(DEFAULT_RECEIPT)))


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


def make_directory(asset_dir: str) -> bool:
    try:
        return bool(unreal.EditorAssetLibrary.make_directory(asset_dir))
    except Exception:
        return False


def delete_existing_asset(asset_path: str) -> bool:
    try:
        if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
            return bool(unreal.EditorAssetLibrary.delete_asset(asset_path))
    except Exception:
        return False
    return True


def asset_exists(asset_path: str) -> bool:
    try:
        return bool(unreal.EditorAssetLibrary.does_asset_exist(asset_path))
    except Exception:
        return False


def source_summary(report: dict[str, Any]) -> dict[str, Any]:
    return report.get("summary", {}) if isinstance(report, dict) else {}


def s34_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = source_summary(report)
    return {
        "exists": s34_path().is_file(),
        "path": norm(s34_path()),
        "evidence_level": summary.get("highest_evidence_level"),
        "layer_count": int(summary.get("layer_count", 0)),
        "frames_rendered": int(summary.get("frames_rendered", 0)),
        "mrq_frames_rendered": int(summary.get("mrq_frames_rendered", 0)),
        "mrq_job_count": int(summary.get("mrq_job_count", 0)),
        "output_hash_count": int(summary.get("output_hash_count", 0)),
        "unique_output_hash_count": int(summary.get("unique_output_hash_count", 0)),
        "output_total_bytes": int(summary.get("output_total_bytes", 0)),
        "new_frames_rendered": int(summary.get("new_frames_rendered", 0)),
        "true_mrq_layer_output": bool(summary.get("true_mrq_layer_output")),
        "render_layer_aov_output": bool(summary.get("render_layer_aov_output")),
        "mrg_aov_output": bool(summary.get("mrg_aov_output")),
        "runtime_data_channel_receipt": bool(summary.get("runtime_data_channel_receipt")),
        "visible_niagara": bool(summary.get("visible_niagara")),
        "final_toon_quality_verified": bool(summary.get("final_toon_quality_verified")),
    }


def s45_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = source_summary(report)
    return {
        "exists": s45_path().is_file(),
        "path": norm(s45_path()),
        "evidence_level": summary.get("highest_evidence_level"),
        "graph_config_asset_created": bool(summary.get("graph_config_asset_created")),
        "graph_config_asset_exists": bool(summary.get("graph_config_asset_exists")),
        "execute_script_node_created": bool(summary.get("execute_script_node_created")),
        "python_callback_class_registered": bool(summary.get("python_callback_class_registered")),
        "execute_script_node_script_bound": bool(summary.get("execute_script_node_script_bound")),
        "graph_preset_bound_to_queue_job": bool(summary.get("graph_preset_bound_to_queue_job")),
        "queue_job_created": bool(summary.get("queue_job_created")),
        "render_requested": bool(summary.get("render_requested")),
        "movie_graph_callback_executed": bool(summary.get("movie_graph_callback_executed")),
        "callback_receipt_written": bool(summary.get("callback_receipt_written")),
        "callback_record_count": int(summary.get("callback_record_count", 0)),
        "frames_rendered": int(summary.get("frames_rendered", 0)),
        "new_frames_rendered": int(summary.get("new_frames_rendered", 0)),
        "mrg_aov_output": bool(summary.get("mrg_aov_output")),
        "runtime_data_channel_receipt": bool(summary.get("runtime_data_channel_receipt")),
        "visible_niagara": bool(summary.get("visible_niagara")),
        "final_toon_quality_verified": bool(summary.get("final_toon_quality_verified")),
    }


def s47_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = source_summary(report)
    commandline = report.get("commandline_job", {}) if isinstance(report, dict) else {}
    return {
        "exists": s47_path().is_file(),
        "path": norm(s47_path()),
        "evidence_level": summary.get("highest_evidence_level"),
        "pipeline_class": commandline.get("pipeline_class"),
        "pipeline_init_route": commandline.get("pipeline_init_route"),
        "layer_count": int(summary.get("layer_count", 0)),
        "callback_record_count": int(summary.get("callback_record_count", 0)),
        "frames_rendered": int(summary.get("frames_rendered", 0)),
        "new_frames_rendered": int(summary.get("new_frames_rendered", 0)),
        "output_hash_count": int(summary.get("output_hash_count", 0)),
        "unique_output_hash_count": int(summary.get("unique_output_hash_count", 0)),
        "governed_beauty_debug_output": bool(summary.get("governed_beauty_debug_output")),
        "mrg_aov_output": bool(summary.get("mrg_aov_output")),
        "multi_layer_production_aov_compositing": bool(summary.get("multi_layer_production_aov_compositing")),
        "runtime_data_channel_receipt": bool(summary.get("runtime_data_channel_receipt")),
        "visible_niagara": bool(summary.get("visible_niagara")),
        "final_toon_quality_verified": bool(summary.get("final_toon_quality_verified")),
    }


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
    target_exists = None
    if target_asset_path:
        target_exists = asset_exists(target_asset_path)
    return {
        "operation_id": operation_id,
        "capability": capability,
        "status": status,
        "evidence_level": evidence_level,
        "api_surface_used": api_surface_used,
        "target_asset_path": target_asset_path,
        "target_asset_exists": target_exists,
        "details": details,
        "blocker": blocker,
    }


def initial_topology() -> dict[str, Any]:
    return {
        "graph_config_asset_created": False,
        "graph_config_asset_exists": False,
        "single_graph_config": True,
        "output_setting_node_created": False,
        "execute_script_node_created": False,
        "python_callback_class_registered": False,
        "execute_script_node_script_bound": False,
        "png_output_node_created": False,
        "deferred_render_node_count": 0,
        "render_layer_node_count": 0,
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
    }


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


def create_s48_graph() -> tuple[Any | None, dict[str, Any], list[dict[str, Any]]]:
    topology = initial_topology()
    attempts: list[dict[str, Any]] = []
    try:
        make_directory(GRAPH_DIR)
        delete_existing_asset(GRAPH_ASSET_PATH)
        graph_config = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            GRAPH_ASSET_NAME,
            GRAPH_DIR,
            unreal.MovieGraphConfig,
            None,
        )
        topology["graph_config_asset_created"] = graph_config is not None
        topology["graph_config_asset_exists"] = asset_exists(GRAPH_ASSET_PATH)
        if graph_config is None:
            attempts.append(
                attempt(
                    "s48_002_single_graph_multilayer_topology",
                    "movie_graph_single_graph_multilayer_topology",
                    "failed",
                    "mrg_single_graph_multilayer_topology_blocked",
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
        output_node = graph_config.get_output_node()
        input_node = graph_config.get_input_node()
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

        for branch in BRANCHES:
            output_branch = graph_config.add_output()
            output_branch.set_member_name(branch["branch_name"])
            input_branch = graph_config.add_input()
            input_branch.set_member_name(branch["branch_name"])
            topology["output_branch_names"].append(branch["branch_name"])
            topology["input_branch_names"].append(branch["branch_name"])
            topology["output_branch_count"] += 1
            topology["input_branch_count"] += 1

            deferred_node = graph_config.create_node_by_class(unreal.MovieGraphDeferredRenderPassNode)
            if deferred_node is not None:
                topology["deferred_render_node_count"] += 1
            render_layer_node = graph_config.create_node_by_class(unreal.MovieGraphRenderLayerNode)
            if render_layer_node is not None:
                topology["render_layer_node_count"] += 1
                topology["render_layer_names"].append(branch["render_layer_name"])
                bool_property(render_layer_node, "override_layer_name", True)
                set_property(render_layer_node, "layer_name", branch["render_layer_name"])

            add_edge(input_node, branch["branch_name"], deferred_node, "")
            add_edge(deferred_node, "", render_layer_node, "")
            add_edge(render_layer_node, "", output_node, branch["branch_name"])

        topology["graph_edges_created"] = edge_count
        unreal.EditorAssetLibrary.save_loaded_asset(graph_config)
        attempts.append(
            attempt(
                "s48_002_single_graph_multilayer_topology",
                "movie_graph_single_graph_multilayer_topology",
                "succeeded" if topology_positive(topology, require_queue=False) else "evidence_incomplete",
                "mrg_single_graph_multilayer_topology_bound_no_render",
                [
                    "MovieGraphConfig",
                    "MovieGraphGlobalOutputSettingNode",
                    "MovieGraphDeferredRenderPassNode",
                    "MovieGraphRenderLayerNode",
                    "MovieGraphExecuteScriptNode",
                ],
                GRAPH_ASSET_PATH,
                {
                    "output_branch_count": topology["output_branch_count"],
                    "render_layer_node_count": topology["render_layer_node_count"],
                    "graph_edges_created": edge_count,
                },
                None if topology_positive(topology, require_queue=False) else "Single-graph multi-layer topology is incomplete.",
            )
        )
        return graph_config, topology, attempts
    except Exception as exc:
        topology["topology_error"] = error_text(exc)
        topology["graph_config_asset_exists"] = asset_exists(GRAPH_ASSET_PATH)
        attempts.append(
            attempt(
                "s48_002_single_graph_multilayer_topology",
                "movie_graph_single_graph_multilayer_topology",
                "failed",
                "mrg_single_graph_multilayer_topology_blocked",
                ["MovieGraphConfig", "MovieGraphRenderLayerNode"],
                GRAPH_ASSET_PATH,
                {"error": topology["topology_error"]},
                topology["topology_error"],
            )
        )
        return None, topology, attempts


def layer_jobs_from_s34(s34_report: dict[str, Any]) -> list[dict[str, Any]]:
    jobs = []
    for layer in s34_report.get("layers", []):
        role = layer.get("layer_role")
        if role in {"beauty", "debug"}:
            jobs.append({
                "layer_role": role,
                "map": layer.get("map"),
                "sequence": layer.get("sequence"),
            })
    return sorted(jobs, key=lambda item: 0 if item["layer_role"] == "beauty" else 1)


def bind_queue_job(graph_config: Any | None, topology: dict[str, Any], s34_report: dict[str, Any]) -> dict[str, Any]:
    jobs = layer_jobs_from_s34(s34_report)
    beauty = next((item for item in jobs if item.get("layer_role") == "beauty"), {})
    result = {
        "job_count": 1,
        "jobs_created": 0,
        "job_name": "Amara S48 Single Graph Multilayer AOV Probe",
        "map": beauty.get("map") or "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe",
        "sequence": beauty.get("sequence") or "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe",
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


def topology_positive(topology: dict[str, Any], require_queue: bool = True) -> bool:
    required = [
        "graph_config_asset_created",
        "graph_config_asset_exists",
        "single_graph_config",
        "output_setting_node_created",
        "execute_script_node_created",
        "python_callback_class_registered",
        "execute_script_node_script_bound",
        "png_output_node_created",
    ]
    if require_queue:
        required.append("graph_preset_bound_to_queue_job")
    if not all(bool(topology.get(key)) for key in required):
        return False
    if set(topology.get("output_branch_names", [])) != {"s48_beauty_layer", "s48_debug_layer"}:
        return False
    if set(topology.get("render_layer_names", [])) != {"s48_beauty", "s48_debug"}:
        return False
    return (
        int(topology.get("output_branch_count", 0)) == 2
        and int(topology.get("input_branch_count", 0)) == 2
        and int(topology.get("deferred_render_node_count", 0)) == 2
        and int(topology.get("render_layer_node_count", 0)) == 2
        and int(topology.get("graph_edges_created", 0)) >= 8
    )


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s34 = load_json(s34_path())
    s45 = load_json(s45_path())
    s47 = load_json(s47_path())
    source_reports = {
        "s34_flipbook_atlas_layer_aov_mrq": s34_source_entry(s34),
        "s45_mrg_callback_execution_probe": s45_source_entry(s45),
        "s47_mrg_beauty_debug_output_probe": s47_source_entry(s47),
    }
    graph_config, topology, topology_attempts = create_s48_graph()
    queue_job = bind_queue_job(graph_config, topology, s34)
    positive = topology_positive(topology) and queue_job["graph_preset_bound_to_queue_job"]
    blocker = None
    if not positive:
        blocker = topology.get("topology_error") or topology.get("queue_binding_error") or "S48 single-graph multi-layer topology evidence is incomplete."
    evidence = (
        "mrg_single_graph_multilayer_topology_bound_no_render"
        if positive
        else "mrg_single_graph_multilayer_topology_blocked"
    )
    attempts = [
        attempt(
            "s48_001_source_gate_link",
            "mrg_single_graph_multilayer_source_gate_link",
            "succeeded",
            "source_reports_linked",
            ["S34", "S45", "S47"],
            None,
            {
                "source_gate_count": 3,
                "s34_evidence_level": source_reports["s34_flipbook_atlas_layer_aov_mrq"]["evidence_level"],
                "s45_evidence_level": source_reports["s45_mrg_callback_execution_probe"]["evidence_level"],
                "s47_evidence_level": source_reports["s47_mrg_beauty_debug_output_probe"]["evidence_level"],
            },
            None,
        ),
        *topology_attempts,
        attempt(
            "s48_003_single_queue_job_binding",
            "movie_graph_single_queue_job_binding",
            "succeeded" if queue_job["graph_preset_bound_to_queue_job"] else "failed",
            "mrg_single_graph_queue_job_bound_no_render",
            ["MoviePipelineQueue", "MoviePipelineExecutorJob.set_graph_preset"],
            GRAPH_ASSET_PATH,
            queue_job,
            None if queue_job["graph_preset_bound_to_queue_job"] else topology.get("queue_binding_error"),
        ),
        attempt(
            "s48_004_no_render_execution",
            "movie_graph_render_execution_boundary",
            "skipped_not_rendered",
            "no_movie_graph_render_execution",
            [],
            GRAPH_ASSET_PATH,
            {"render_requested": False, "frames_rendered": 0, "output_hash_count": 0},
            "S48 stops before render execution; single-graph output hashes remain a later gate.",
        ),
    ]
    render_probe = {
        "render_requested": False,
        "callback_receipt_written": False,
        "callback_record_count": 0,
        "frames_rendered": 0,
        "new_frames_rendered": 0,
        "output_hash_count": 0,
        "outputs": [],
    }
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "mrg_single_graph_multilayer_aov_probe",
        "plan_trace_id": plan.get("trace_id"),
        "styleboard_id": plan.get("styleboard_id"),
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": source_reports,
        "graph_contract": {
            "contract_version": "toon-mrg-single-graph-multilayer-aov-probe-v1",
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "python_callback_module": CALLBACK_MODULE,
            "python_callback_class": CALLBACK_CLASS,
            "callback_receipt_path": norm(receipt_path()),
        },
        "graph_topology": topology,
        "queue_job": queue_job,
        "render_probe": render_probe,
        "attempts": attempts,
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 3,
            "single_graph_config": True,
            "graph_config_asset_created": bool(topology.get("graph_config_asset_created")),
            "graph_config_asset_exists": bool(topology.get("graph_config_asset_exists")),
            "graph_preset_bound_to_queue_job": bool(topology.get("graph_preset_bound_to_queue_job")),
            "job_count": 1,
            "jobs_created": int(queue_job.get("jobs_created", 0)),
            "output_branch_count": int(topology.get("output_branch_count", 0)),
            "render_layer_node_count": int(topology.get("render_layer_node_count", 0)),
            "beauty_branch_count": 1 if "s48_beauty_layer" in topology.get("output_branch_names", []) else 0,
            "debug_branch_count": 1 if "s48_debug_layer" in topology.get("output_branch_names", []) else 0,
            "single_graph_multilayer_aov_topology": bool(positive),
            "render_requested": False,
            "movie_graph_callback_executed": False,
            "callback_receipt_written": False,
            "callback_record_count": 0,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "output_hash_count": 0,
            "single_graph_multilayer_aov_output": False,
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": blocker,
            "boundary": (
                "Single-graph multi-layer Movie Graph topology evidence only; "
                "it does not prove render execution, output hashes, production "
                "AOV compositing, runtime Data Channel receipt, visible Niagara, "
                "or final toon quality."
            ),
        },
        "remaining_gates": [
            "Execute the S48 single-graph multi-layer Movie Render Graph and require callback receipt plus layer output hashes.",
            "Replace topology-only evidence with production layer semantics and compositing validation.",
            "Repeat with runtime Data Channel impact-frame receipt.",
        ],
    }


def main() -> None:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S48 single-graph multi-layer AOV probe wrote {path}")


main()
