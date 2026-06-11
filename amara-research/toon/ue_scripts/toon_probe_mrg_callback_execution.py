"""Create a Movie Graph Execute Script probe without rendering frames.

Run with UnrealEditor-Cmd or UnrealEditor using -ExecutePythonScript. S45 moves
past S12's class-surface discovery and S35's MRQ executor fallback manifest by
creating a project Movie Graph config, inserting an Execute Script node, binding
the project Python MovieGraphScriptBase subclass, and assigning that graph to a
queue job. It intentionally does not start a render.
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
DEFAULT_S12 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_manifest_probe.latest.json")
DEFAULT_S35 = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_mrg_callback_manifest.latest.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_callback_execution_probe.latest.json")
DEFAULT_RECEIPT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s45/s45_movie_graph_callback_events.json")

GRAPH_DIR = "/Game/Amara/Toon/Render"
GRAPH_ASSET_NAME = "MRG_S45_CallbackExecutionProbe"
GRAPH_ASSET_PATH = f"{GRAPH_DIR}/{GRAPH_ASSET_NAME}"
CALLBACK_MODULE = "AmaraToonS45MovieGraphCallback"
CALLBACK_CLASS = "AmaraToonS45MovieGraphCallback"
CALLBACK_METHODS = [
    "on_job_start",
    "on_job_finished",
    "on_shot_start",
    "on_shot_finished",
    "is_per_shot_callback_needed",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))


def s12_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_MRG_MANIFEST_REPORT", str(DEFAULT_S12)))


def s35_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_MRG_CALLBACK_MANIFEST_REPORT", str(DEFAULT_S35)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_MRG_CALLBACK_EXECUTION_OUTPUT", str(DEFAULT_OUTPUT)))


def receipt_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S45_CALLBACK_RECEIPT", str(DEFAULT_RECEIPT)))


def norm(path: Path | str) -> str:
    return str(path).replace("\\", "/")


def error_text(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def s12_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s12_path().is_file(),
        "path": norm(s12_path()),
        "evidence_level": summary["highest_evidence_level"],
        "mrg_callback_surface_detected": bool(summary["mrg_callback_surface_detected"]),
        "movie_pipeline_queue_detected": bool(summary["movie_pipeline_queue_detected"]),
        "render_job_created": bool(summary["render_job_created"]),
        "frames_rendered": int(summary["frames_rendered"]),
    }


def s35_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s35_path().is_file(),
        "path": norm(s35_path()),
        "evidence_level": summary["highest_evidence_level"],
        "callback_record_count": int(summary["callback_record_count"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "mrq_frames_rendered": int(summary["mrq_frames_rendered"]),
        "mrq_job_count": int(summary["mrq_job_count"]),
        "output_hash_count": int(summary["output_hash_count"]),
        "unique_output_hash_count": int(summary["unique_output_hash_count"]),
        "output_total_bytes": int(summary["output_total_bytes"]),
        "new_frames_rendered": int(summary["new_frames_rendered"]),
        "mrg_callback_surface_detected": bool(summary["mrg_callback_surface_detected"]),
        "mrq_executor_callback_manifest": bool(summary["mrq_executor_callback_manifest"]),
        "movie_graph_callback_executed": bool(summary["movie_graph_callback_executed"]),
        "render_layer_aov_output": bool(summary["render_layer_aov_output"]),
        "mrg_aov_output": bool(summary["mrg_aov_output"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "visible_niagara": bool(summary["visible_niagara"]),
        "final_toon_quality_verified": bool(summary["final_toon_quality_verified"]),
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
        try:
            target_exists = bool(unreal.EditorAssetLibrary.does_asset_exist(target_asset_path))
        except Exception:
            target_exists = False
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


def bool_property(obj: Any, name: str, value: bool) -> bool:
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception:
        try:
            setattr(obj, name, value)
            return True
        except Exception:
            return False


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


def create_graph_asset() -> tuple[Any | None, dict[str, Any], list[dict[str, Any]]]:
    probe = {
        "graph_config_asset_created": False,
        "graph_config_asset_exists": False,
        "execute_script_node_created": False,
        "python_callback_class_registered": False,
        "execute_script_node_script_bound": False,
        "output_setting_node_created": False,
        "png_output_node_created": False,
        "deferred_render_node_created": False,
        "render_layer_node_created": False,
        "graph_edges_created": 0,
        "queue_job_created": False,
        "graph_preset_bound_to_queue_job": False,
        "render_requested": False,
        "callback_receipt_written": receipt_path().is_file(),
        "callback_class_path": None,
        "graph_asset_error": None,
        "script_binding_error": None,
        "queue_binding_error": None,
    }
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
        probe["graph_config_asset_created"] = graph_config is not None
        probe["graph_config_asset_exists"] = bool(
            unreal.EditorAssetLibrary.does_asset_exist(GRAPH_ASSET_PATH)
        )
        attempts.append(
            attempt(
                "s45_002_graph_config_asset",
                "movie_graph_config_asset_setup",
                "succeeded" if probe["graph_config_asset_created"] and probe["graph_config_asset_exists"] else "failed",
                "movie_graph_config_asset_created",
                ["MovieGraphConfig", "AssetTools.create_asset"],
                GRAPH_ASSET_PATH,
                {
                    "graph_config_asset_created": probe["graph_config_asset_created"],
                    "graph_config_asset_exists": probe["graph_config_asset_exists"],
                },
                None if probe["graph_config_asset_created"] and probe["graph_config_asset_exists"] else "MovieGraphConfig asset creation failed.",
            )
        )
        if graph_config is None:
            return None, probe, attempts

        output_setting_node = graph_config.create_node_by_class(unreal.MovieGraphGlobalOutputSettingNode)
        probe["output_setting_node_created"] = output_setting_node is not None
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
        probe["execute_script_node_created"] = execute_script_node is not None

        callback_module = importlib.import_module(CALLBACK_MODULE)
        callback_cls = getattr(callback_module, CALLBACK_CLASS)
        callback_uclass = callback_cls.static_class()
        callback_class_path = callback_uclass.get_path_name()
        probe["python_callback_class_registered"] = bool(callback_class_path)
        probe["callback_class_path"] = callback_class_path

        if execute_script_node is not None:
            try:
                enum_value = getattr(unreal.MovieGraphExecuteScriptMode, "EDITOR_ONLY")
                bool_property(execute_script_node, "override_mode", True)
                set_property(execute_script_node, "mode", enum_value)
            except Exception:
                pass
            try:
                soft_class = unreal.SoftClassPath(callback_class_path)
                bool_property(execute_script_node, "override_editor_only_script", True)
                probe["execute_script_node_script_bound"] = set_property(
                    execute_script_node,
                    "editor_only_script",
                    soft_class,
                )
            except Exception as exc:
                probe["script_binding_error"] = error_text(exc)

        png_node = graph_config.create_node_by_class(unreal.MovieGraphImageSequenceOutputNode_PNG)
        deferred_node = graph_config.create_node_by_class(unreal.MovieGraphDeferredRenderPassNode)
        render_layer_node = graph_config.create_node_by_class(unreal.MovieGraphRenderLayerNode)
        probe["png_output_node_created"] = png_node is not None
        probe["deferred_render_node_created"] = deferred_node is not None
        probe["render_layer_node_created"] = render_layer_node is not None
        if render_layer_node is not None:
            bool_property(render_layer_node, "override_layer_name", True)
            set_property(render_layer_node, "layer_name", "s45_callback_probe")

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

        output_branch = graph_config.add_output()
        output_branch.set_member_name("s45_layer")
        input_branch = graph_config.add_input()
        input_branch.set_member_name("s45_layer")
        add_edge(input_node, "s45_layer", deferred_node, "")
        add_edge(deferred_node, "", render_layer_node, "")
        add_edge(render_layer_node, "", output_node, "s45_layer")
        probe["graph_edges_created"] = edge_count

        unreal.EditorAssetLibrary.save_loaded_asset(graph_config)
        attempts.append(
            attempt(
                "s45_003_execute_script_node",
                "movie_graph_execute_script_node_setup",
                "succeeded"
                if probe["execute_script_node_created"]
                and probe["python_callback_class_registered"]
                and probe["execute_script_node_script_bound"]
                else "failed",
                "movie_graph_execute_script_node_bound",
                ["MovieGraphExecuteScriptNode", "MovieGraphScriptBase"],
                GRAPH_ASSET_PATH,
                {
                    "execute_script_node_created": probe["execute_script_node_created"],
                    "python_callback_class_registered": probe["python_callback_class_registered"],
                    "execute_script_node_script_bound": probe["execute_script_node_script_bound"],
                    "callback_class_path": callback_class_path,
                    "graph_edges_created": edge_count,
                },
                None
                if probe["execute_script_node_created"]
                and probe["python_callback_class_registered"]
                and probe["execute_script_node_script_bound"]
                else "Movie Graph Execute Script node or Python callback binding failed.",
            )
        )
        return graph_config, probe, attempts
    except Exception as exc:
        probe["graph_asset_error"] = error_text(exc)
        attempts.append(
            attempt(
                "s45_002_graph_config_asset",
                "movie_graph_config_asset_setup",
                "failed",
                "movie_graph_config_asset_blocked",
                ["MovieGraphConfig", "AssetTools.create_asset"],
                GRAPH_ASSET_PATH,
                {"error": probe["graph_asset_error"]},
                probe["graph_asset_error"],
            )
        )
        return None, probe, attempts


def bind_queue_job(graph_config: Any | None, probe: dict[str, Any], s35: dict[str, Any]) -> dict[str, Any]:
    if graph_config is None:
        return attempt(
            "s45_004_queue_job_graph_preset",
            "movie_graph_queue_job_binding",
            "failed",
            "movie_graph_preset_bind_blocked",
            ["MoviePipelineQueue", "MoviePipelineExecutorJob.set_graph_preset"],
            GRAPH_ASSET_PATH,
            {"queue_job_created": False, "render_requested": False},
            "Movie Graph config was unavailable for queue binding.",
        )
    try:
        subsystem = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
        queue = subsystem.get_queue()
        queue.delete_all_jobs()
        job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        job.job_name = "Amara S45 Movie Graph Callback Probe"
        job.author = "amara-research"
        beauty_layer = next(
            (item for item in s35.get("output_records", []) if item.get("layer_role") == "beauty"),
            None,
        )
        # Prefer S34 layer map/sequence from S35 callback records when available.
        sequence = None
        for record in s35.get("callback_records", []):
            if record.get("layer_role") == "beauty":
                sequence = record.get("sequence")
                break
        map_path = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe"
        if sequence:
            job.sequence = unreal.SoftObjectPath(sequence)
        if beauty_layer is not None:
            job.map = unreal.SoftObjectPath(map_path)
        job.set_graph_preset(graph_config)
        probe["queue_job_created"] = True
        probe["graph_preset_bound_to_queue_job"] = job.get_graph_preset() is not None
        probe["render_requested"] = False
        return attempt(
            "s45_004_queue_job_graph_preset",
            "movie_graph_queue_job_binding",
            "succeeded" if probe["graph_preset_bound_to_queue_job"] else "failed",
            "movie_graph_preset_bound_to_queue_job",
            ["MoviePipelineQueue", "MoviePipelineExecutorJob.set_graph_preset"],
            GRAPH_ASSET_PATH,
            {
                "queue_job_created": probe["queue_job_created"],
                "graph_preset_bound_to_queue_job": probe["graph_preset_bound_to_queue_job"],
                "render_requested": False,
                "job_name": job.job_name,
                "map": map_path,
                "sequence": sequence,
            },
            None if probe["graph_preset_bound_to_queue_job"] else "Queue job did not retain the Movie Graph preset.",
        )
    except Exception as exc:
        probe["queue_binding_error"] = error_text(exc)
        return attempt(
            "s45_004_queue_job_graph_preset",
            "movie_graph_queue_job_binding",
            "failed",
            "movie_graph_preset_bind_blocked",
            ["MoviePipelineQueue", "MoviePipelineExecutorJob.set_graph_preset"],
            GRAPH_ASSET_PATH,
            {"error": probe["queue_binding_error"], "render_requested": False},
            probe["queue_binding_error"],
        )


def build_report() -> dict[str, Any]:
    plan = load_json(plan_path())
    s12 = load_json(s12_path())
    s35 = load_json(s35_path())
    source_reports = {
        "s12_mrg_manifest_probe": s12_source_entry(s12),
        "s35_mrg_callback_manifest": s35_source_entry(s35),
    }
    graph_config, graph_probe, graph_attempts = create_graph_asset()
    queue_attempt = bind_queue_job(graph_config, graph_probe, s35)
    attempts = [
        attempt(
            "s45_001_source_gate_link",
            "mrg_callback_source_gate_link",
            "succeeded",
            "source_reports_linked",
            ["S12", "S35"],
            None,
            {
                "source_gate_count": len(source_reports),
                "s12_evidence_level": source_reports["s12_mrg_manifest_probe"]["evidence_level"],
                "s35_evidence_level": source_reports["s35_mrg_callback_manifest"]["evidence_level"],
            },
            None,
        ),
        *graph_attempts,
        queue_attempt,
        attempt(
            "s45_005_no_graph_render_execution",
            "movie_graph_render_execution_boundary",
            "skipped_not_rendered",
            "no_movie_graph_render_execution",
            [],
            GRAPH_ASSET_PATH,
            {"frames_rendered": 0, "render_requested": False},
            "S45 stops before render execution; callback firing remains a later gate.",
        ),
    ]
    setup_ok = all(
        bool(graph_probe.get(key))
        for key in [
            "graph_config_asset_created",
            "graph_config_asset_exists",
            "execute_script_node_created",
            "python_callback_class_registered",
            "execute_script_node_script_bound",
            "output_setting_node_created",
            "png_output_node_created",
            "deferred_render_node_created",
            "render_layer_node_created",
            "queue_job_created",
            "graph_preset_bound_to_queue_job",
        ]
    ) and int(graph_probe.get("graph_edges_created", 0)) >= 5
    primary_diagnostic = (
        "S45 created and bound a Movie Graph Execute Script node but did not render, "
        "so no callback execution receipt exists."
        if setup_ok
        else "S45 could not complete Movie Graph Execute Script node setup; inspect graph_config_probe errors."
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "mrg_callback_execution_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": source_reports,
        "callback_contract": {
            "contract_version": "toon-mrg-callback-execution-probe-v1",
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "python_callback_module": CALLBACK_MODULE,
            "python_callback_class": CALLBACK_CLASS,
            "script_base_class": "MovieGraphScriptBase",
            "execute_script_node_class": "MovieGraphExecuteScriptNode",
            "callback_methods": CALLBACK_METHODS,
            "callback_receipt_path": norm(receipt_path()),
        },
        "graph_config_probe": graph_probe,
        "execution_records": [],
        "attempts": attempts,
        "summary": {
            "highest_evidence_level": "mrg_execute_script_node_graph_bound_no_render",
            "source_gate_count": len(source_reports),
            "graph_config_asset_created": bool(graph_probe["graph_config_asset_created"]),
            "graph_config_asset_exists": bool(graph_probe["graph_config_asset_exists"]),
            "execute_script_node_created": bool(graph_probe["execute_script_node_created"]),
            "python_callback_class_registered": bool(graph_probe["python_callback_class_registered"]),
            "execute_script_node_script_bound": bool(graph_probe["execute_script_node_script_bound"]),
            "graph_preset_bound_to_queue_job": bool(graph_probe["graph_preset_bound_to_queue_job"]),
            "queue_job_created": bool(graph_probe["queue_job_created"]),
            "render_requested": False,
            "movie_graph_callback_executed": False,
            "callback_receipt_written": False,
            "callback_record_count": 0,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": primary_diagnostic,
            "boundary": (
                "Movie Graph config, Execute Script node, Python callback class, and queue-job "
                "graph preset binding only; it does not prove Movie Render Graph callback "
                "execution, MRG AOV output, runtime Data Channel receipt, visible Niagara, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Run the Movie Graph queue job and require callback receipt records from the Python MovieGraphScriptBase subclass.",
            "Promote callback receipt records into true MRG AOV output hashes.",
            "Repeat with runtime Data Channel impact-frame evidence.",
        ],
    }


def main() -> None:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S45 MRG callback execution probe wrote {path}")


main()
