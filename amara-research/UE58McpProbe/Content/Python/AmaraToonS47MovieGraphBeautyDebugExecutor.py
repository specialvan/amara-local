import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path

import unreal

import AmaraToonS45MovieGraphCallback as s45_callback


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S34_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_layer_aov_mrq.latest.json")
DEFAULT_S45_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_callback_execution_probe.latest.json")
DEFAULT_S46_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_queue_execution_probe.latest.json")
DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_beauty_debug_output_probe.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s47")
GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe"
PIPELINE_CLASS = "MovieGraphPipeline"
PIPELINE_INIT_ROUTE = "direct_movie_graph_pipeline_initialize"
FRAME_NUMBER_RE = re.compile(r"[_.](\d{4,})$")
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000


ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def norm(path):
    return str(path).replace("\\", "/")


def cmd_param(name, default=None):
    try:
        _, _, params = unreal.SystemLibrary.parse_command_line(
            unreal.SystemLibrary.get_command_line()
        )
        for key, value in params.items():
            if key.lower() == name.lower():
                return value
    except Exception:
        pass
    return default


def output_path():
    return Path(cmd_param("AmaraToonS47Report", os.environ.get("AMARA_TOON_S47_REPORT", str(DEFAULT_REPORT))))


def plan_path():
    return Path(cmd_param("AmaraToonPlan", os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN))))


def s34_path():
    return Path(cmd_param("AmaraToonS34Report", os.environ.get("AMARA_TOON_S34_REPORT", str(DEFAULT_S34_REPORT))))


def s45_path():
    return Path(cmd_param("AmaraToonS45Report", os.environ.get("AMARA_TOON_S45_REPORT", str(DEFAULT_S45_REPORT))))


def s46_path():
    return Path(cmd_param("AmaraToonS46Report", os.environ.get("AMARA_TOON_S46_REPORT", str(DEFAULT_S46_REPORT))))


def default_output_root():
    return Path(cmd_param("AmaraToonOutputRoot", os.environ.get("AMARA_TOON_S47_OUTPUT_ROOT", str(OUTPUT_ROOT))))


def receipt_path(root):
    return Path(cmd_param("AmaraToonS45CallbackReceipt", str(root / "s47_movie_graph_callback_events.json")))


def output_manifest(root):
    return root / "s47_mrg_beauty_debug_output_manifest.json"


def load_json(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def clean_output_root(root, receipt):
    root.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.exr"):
        for path in root.rglob(pattern):
            try:
                path.unlink()
            except Exception:
                pass
    for path in [receipt, output_manifest(root)]:
        try:
            if path.is_file():
                path.unlink()
        except Exception:
            pass
    try:
        s45_callback.DEFAULT_RECEIPT = receipt
        s45_callback.CALLBACK_EVENTS[:] = []
    except Exception:
        pass


def set_property(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception:
        try:
            setattr(obj, name, value)
            return True
        except Exception:
            return False


def set_directory_path(directory, path):
    try:
        directory.set_editor_property("path", path)
        return True
    except Exception:
        try:
            directory.path = path
            return True
        except Exception:
            return False


def parse_frame_number(path, fallback):
    match = FRAME_NUMBER_RE.search(path.stem)
    if match:
        try:
            return int(match.group(1))
        except Exception:
            pass
    return int(fallback)


def layer_role_for_path(path):
    parts = [part.lower() for part in path.parts]
    name = path.name.lower()
    if "beauty" in parts or "beauty" in name:
        return "beauty"
    if "debug" in parts or "debug" in name:
        return "debug"
    return "unknown"


def hash_outputs(root):
    files = []
    manifest = output_manifest(root)
    if not root.is_dir():
        return files
    media_paths = [
        path
        for path in sorted(root.rglob("*"))
        if path.is_file()
        and path.name != manifest.name
        and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".exr"}
    ]
    for index, path in enumerate(media_paths):
        files.append({
            "path": norm(path),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "layer_role": layer_role_for_path(path),
            "frame_number": parse_frame_number(path, index),
            "render_authority": "movie_graph_pipeline_s45_graph",
        })
    return files


def read_callback_receipt(path):
    result = {
        "path": norm(path),
        "exists": path.is_file(),
        "event_count": 0,
        "events": [],
    }
    if not path.is_file():
        return result
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        events = payload.get("events", [])
        if not isinstance(events, list):
            events = []
        result.update({
            "event_count": len(events),
            "events": events,
            "raw_event_count": payload.get("event_count"),
            "callback_class": payload.get("callback_class"),
        })
    except Exception as exc:
        result["error"] = "%s: %s" % (type(exc).__name__, exc)
    return result


def event_types(receipt):
    return {item.get("event_type") for item in receipt.get("events", [])}


def source_summary(report):
    return report.get("summary", {}) if report else {}


def s34_source_entry(report):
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


def s45_source_entry(report):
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


def s46_source_entry(report):
    summary = source_summary(report)
    commandline = report.get("commandline_job", {}) if report else {}
    graph = report.get("graph_config_probe", {}) if report else {}
    return {
        "exists": s46_path().is_file(),
        "path": norm(s46_path()),
        "evidence_level": summary.get("highest_evidence_level"),
        "pipeline_class": commandline.get("pipeline_class"),
        "pipeline_init_route": commandline.get("pipeline_init_route"),
        "graph_output_directory_overridden": bool(graph.get("graph_output_directory_overridden")),
        "movie_graph_callback_executed": bool(summary.get("movie_graph_callback_executed")),
        "callback_receipt_written": bool(summary.get("callback_receipt_written")),
        "callback_record_count": int(summary.get("callback_record_count", 0)),
        "frames_rendered": int(summary.get("frames_rendered", 0)),
        "new_frames_rendered": int(summary.get("new_frames_rendered", 0)),
        "output_hash_count": int(summary.get("output_hash_count", 0)),
        "unique_output_hash_count": int(summary.get("unique_output_hash_count", 0)),
        "mrg_aov_output": bool(summary.get("mrg_aov_output")),
        "runtime_data_channel_receipt": bool(summary.get("runtime_data_channel_receipt")),
        "visible_niagara": bool(summary.get("visible_niagara")),
        "final_toon_quality_verified": bool(summary.get("final_toon_quality_verified")),
    }


def default_state():
    return {
        "job_count": 2,
        "jobs_created": 0,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "render_started_at": None,
        "render_finished_at": None,
        "render_elapsed_seconds": None,
        "graph_output_directory_overridden": False,
        "settings": [],
        "layer_results": [],
        "current_layer_index": 0,
        "error": None,
    }


def configure_graph_output(graph_config, root, state, layer_state):
    output_dir = norm(root)
    layer_state["graph_output_directory"] = output_dir
    try:
        output_node = graph_config.get_node_for_branch(
            unreal.MovieGraphGlobalOutputSettingNode,
            "Globals",
        )
    except Exception as exc:
        raise RuntimeError("Movie Graph Global Output Setting node lookup failed: %s" % exc)
    if output_node is None:
        raise RuntimeError("Movie Graph Global Output Setting node was not found.")
    set_property(output_node, "override_output_directory", True)
    if not set_directory_path(output_node.output_directory, output_dir):
        raise RuntimeError("Movie Graph output directory override failed.")
    layer_state["graph_output_directory_overridden"] = True
    state["graph_output_directory_overridden"] = True
    try:
        set_property(output_node, "override_output_resolution", True)
        output_node.output_resolution = unreal.MovieGraphLibrary.named_resolution_from_size(640, 360)
    except Exception:
        pass


def layer_jobs_from_s34(s34_report):
    jobs = []
    for layer in (s34_report or {}).get("layers", []):
        role = layer.get("layer_role")
        if role not in {"beauty", "debug"}:
            continue
        jobs.append({
            "layer_role": role,
            "aov_role": role,
            "map": layer.get("map"),
            "sequence": layer.get("sequence"),
        })
    return sorted(jobs, key=lambda item: 0 if item["layer_role"] == "beauty" else 1)


def files_for_layer(output_files, role):
    return [item for item in output_files if item.get("layer_role") == role]


def layer_output_summary(layer_def, output_files, layer_results):
    role = layer_def.get("layer_role")
    files = files_for_layer(output_files, role)
    result = next((item for item in layer_results if item.get("layer_role") == role), {})
    return {
        "layer_id": "%s_mrg_layer" % role,
        "layer_role": role,
        "aov_role": role,
        "render_authority": "movie_graph_pipeline_s45_graph",
        "map": layer_def.get("map"),
        "sequence": layer_def.get("sequence"),
        "callback_event_count": int(result.get("callback_event_count_delta", 0)),
        "output_files": files,
    }


def outputs_positive(output_files, layer_results, receipt):
    if receipt.get("exists") is not True or int(receipt.get("event_count", 0)) <= 0:
        return False
    if not {"on_job_start", "on_job_finished"}.issubset(event_types(receipt)):
        return False
    roles = {item.get("layer_role") for item in output_files}
    if roles != {"beauty", "debug"}:
        return False
    if {item.get("layer_role") for item in layer_results} != {"beauty", "debug"}:
        return False
    for role in ("beauty", "debug"):
        result = next((item for item in layer_results if item.get("layer_role") == role), {})
        if result.get("success") is not True:
            return False
        if int(result.get("callback_event_count_delta", 0)) <= 0:
            return False
        if len(files_for_layer(output_files, role)) <= 0:
            return False
    return True


def primary_blocker(state, receipt, output_files):
    if state.get("error"):
        return state.get("error")
    if receipt.get("exists") is not True or int(receipt.get("event_count", 0)) <= 0:
        return "S47 governed beauty/debug Movie Graph render finished without callback receipt records."
    if not output_files:
        return "S47 callback receipt exists but no Movie Graph beauty/debug output hashes were found."
    roles = {item.get("layer_role") for item in output_files}
    if roles != {"beauty", "debug"}:
        return "S47 Movie Graph output hashes did not cover both beauty and debug layers."
    return None


def render_budget(state, output_files, positive):
    frame_count = len(output_files)
    total_bytes = sum(int(item.get("size_bytes", 0)) for item in output_files)
    elapsed = state.get("render_elapsed_seconds")
    seconds_per_frame = None
    if elapsed is not None and frame_count > 0:
        seconds_per_frame = round(float(elapsed) / float(frame_count), 3)

    if positive and elapsed is not None and frame_count > 0:
        bytes_per_frame = total_bytes / float(frame_count)
        over_budget = (
            seconds_per_frame > MAX_SECONDS_PER_FRAME
            or bytes_per_frame > MAX_BYTES_PER_FRAME
        )
        status = "over_advisory_budget" if over_budget else "within_advisory_budget"
        verdict = "%d Movie Graph beauty/debug frame(s) rendered in %.3fs (%.3fs/frame), %d output bytes." % (
            frame_count,
            float(elapsed),
            seconds_per_frame,
            total_bytes,
        )
    elif state.get("render_requested"):
        status = "render_requested"
        verdict = "S47 governed beauty/debug Movie Graph render was requested but evidence is incomplete."
    else:
        status = "not_started"
        verdict = "S47 governed beauty/debug Movie Graph render has not started."

    return {
        "gate_id": "S47_mrg_beauty_debug_output_render_budget_manifest",
        "status": status,
        "measured": bool(positive and elapsed is not None and frame_count > 0),
        "started_at": state.get("render_started_at"),
        "finished_at": state.get("render_finished_at"),
        "elapsed_seconds": elapsed,
        "layer_count": 2,
        "frame_count": frame_count,
        "mrg_job_count": len(state.get("layer_results", [])),
        "output_file_count": frame_count,
        "output_hash_count": frame_count,
        "unique_output_hash_count": len({item.get("sha256") for item in output_files}),
        "output_total_bytes": total_bytes,
        "average_seconds_per_frame": seconds_per_frame,
        "advisory_thresholds": {
            "max_seconds_per_frame": MAX_SECONDS_PER_FRAME,
            "max_bytes_per_frame": MAX_BYTES_PER_FRAME,
        },
        "budget_verdict": verdict,
    }


def base_report(plan, s34_report, s45_report, s46_report, root, receipt, state, jobs, output_files):
    receipt_data = read_callback_receipt(receipt)
    positive = outputs_positive(output_files, state.get("layer_results", []), receipt_data)
    callback_positive = receipt_data.get("exists") is True and int(receipt_data.get("event_count", 0)) > 0
    if positive:
        evidence = "mrg_beauty_debug_callback_receipt_output_hashes"
    elif callback_positive:
        evidence = "mrg_beauty_debug_callback_receipt_no_output_hashes"
    else:
        evidence = "mrg_beauty_debug_render_requested_no_callback_receipt"
    blocker = primary_blocker(state, receipt_data, output_files)
    output_hash_count = len(output_files) if positive else 0
    unique_hash_count = len({item.get("sha256") for item in output_files}) if positive else 0
    total_bytes = sum(int(item.get("size_bytes", 0)) for item in output_files) if positive else 0
    frame_count = len(output_files) if positive else 0
    layers = [
        layer_output_summary(job, output_files, state.get("layer_results", []))
        for job in jobs
    ]
    layer_results = state.get("layer_results", [])
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "mrg_beauty_debug_output_probe",
        "plan_trace_id": plan.get("trace_id"),
        "styleboard_id": plan.get("styleboard_id"),
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s34_flipbook_atlas_layer_aov_mrq": s34_source_entry(s34_report),
            "s45_mrg_callback_execution_probe": s45_source_entry(s45_report),
            "s46_mrg_queue_execution_probe": s46_source_entry(s46_report),
        },
        "callback_contract": {
            "contract_version": "toon-mrg-beauty-debug-output-probe-v1",
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "callback_receipt_path": norm(receipt),
        },
        "graph_config_probe": {
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "graph_config_asset_exists": bool(source_summary(s45_report).get("graph_config_asset_exists")),
            "execute_script_node_created": bool(source_summary(s45_report).get("execute_script_node_created")),
            "python_callback_class_registered": bool(source_summary(s45_report).get("python_callback_class_registered")),
            "execute_script_node_script_bound": bool(source_summary(s45_report).get("execute_script_node_script_bound")),
            "graph_preset_bound_to_queue_job": bool(source_summary(s45_report).get("graph_preset_bound_to_queue_job")),
            "graph_output_directory_overridden": bool(state.get("graph_output_directory_overridden")),
        },
        "commandline_job": {
            "executor_class": "AmaraToonS47MovieGraphBeautyDebugExecutor",
            "pipeline_class": PIPELINE_CLASS,
            "pipeline_init_route": PIPELINE_INIT_ROUTE,
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "output_directory": norm(root),
            "file_name_format": "s47_{layer}_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_count": 2,
            "jobs_created": int(state.get("jobs_created", 0)),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "layer_jobs": layer_results,
            "frame_range": {"start": 0, "end": 2},
            "error": None if positive else blocker,
        },
        "callback_receipt": receipt_data,
        "layers": layers,
        "outputs": {
            "output_root": norm(root),
            "manifest_path": norm(output_manifest(root)),
            "files": output_files if positive else [],
        },
        "render_budget": render_budget(state, output_files if positive else [], positive),
        "attempts": [
            {
                "operation_id": "s47_001_source_gate_link",
                "capability": "mrg_beauty_debug_source_gate_link",
                "status": "succeeded" if s34_report and s45_report and s46_report else "failed",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S34", "S45", "S46"],
                "target_asset_path": None,
                "target_asset_exists": None,
                "details": {"source_gate_count": 3},
                "blocker": None if s34_report and s45_report and s46_report else "One or more S47 source reports are missing.",
            },
            {
                "operation_id": "s47_002_movie_graph_beauty_debug_output",
                "capability": "movie_graph_beauty_debug_output",
                "status": "succeeded" if positive else "evidence_incomplete",
                "evidence_level": evidence,
                "api_surface_used": [
                    "MoviePipelinePythonHostExecutor",
                    "MoviePipelineExecutorJob.set_graph_preset",
                    "MovieGraphPipeline",
                    "MovieGraphInitConfig",
                    "MovieGraphScriptBase",
                ],
                "target_asset_path": GRAPH_ASSET_PATH,
                "target_asset_exists": bool(source_summary(s45_report).get("graph_config_asset_exists")),
                "details": {
                    "layer_count": 2,
                    "callback_record_count": int(receipt_data.get("event_count", 0)),
                    "output_hash_count": len(output_files),
                },
                "blocker": None if positive else blocker,
            },
        ],
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 3,
            "layer_count": 2,
            "beauty_layer_count": 1,
            "debug_layer_count": 1,
            "job_created": bool(state.get("jobs_created", 0) > 0),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "movie_graph_callback_executed": bool(callback_positive),
            "callback_receipt_written": bool(callback_positive),
            "callback_record_count": int(receipt_data.get("event_count", 0)) if callback_positive else 0,
            "frames_rendered": frame_count,
            "new_frames_rendered": frame_count,
            "output_hash_count": output_hash_count,
            "unique_output_hash_count": unique_hash_count,
            "output_total_bytes": total_bytes,
            "governed_beauty_debug_output": bool(positive),
            "mrg_aov_output": bool(positive),
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None if positive else blocker,
            "boundary": (
                "Governed beauty/debug Movie Graph callback receipt and output-hash "
                "evidence only; it does not prove multi-layer production AOV "
                "compositing, runtime Data Channel receipt, visible Niagara, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Replace the governed two-job beauty/debug probe with a single production multi-layer Movie Render Graph AOV graph.",
            "Repeat with runtime Data Channel impact-frame receipt.",
            "Repeat with visible project-owned Niagara once the S44 toolchain/helper route is unblocked.",
        ],
    }


def write_report(report, root):
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = output_manifest(root)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@unreal.uclass()
class AmaraToonS47MovieGraphBeautyDebugExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MovieGraphPipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    def start_layer_job(self, layer_index):
        context = ACTIVE_CONTEXT
        state = context["state"]
        jobs = context["jobs"]
        root = context["root"]
        receipt = context["receipt"]
        job_def = jobs[layer_index]
        layer = job_def["layer_role"]
        layer_root = root / layer
        layer_root.mkdir(parents=True, exist_ok=True)
        graph_config = unreal.load_asset(GRAPH_ASSET_PATH)
        if graph_config is None:
            raise RuntimeError("Movie Graph config asset could not be loaded: " + GRAPH_ASSET_PATH)

        callback_before = int(read_callback_receipt(receipt).get("event_count", 0))
        layer_state = {
            "layer_role": layer,
            "map": job_def.get("map"),
            "sequence": job_def.get("sequence"),
            "graph_output_directory_overridden": False,
            "graph_output_directory": norm(layer_root),
            "callback_event_count_before": callback_before,
            "callback_event_count_after": callback_before,
            "callback_event_count_delta": 0,
            "output_hash_count": 0,
            "success": None,
        }
        state["current_layer_state"] = layer_state
        configure_graph_output(graph_config, layer_root, state, layer_state)

        self.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=self)
        job = self.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        job.job_name = "Amara S47 %s Movie Graph" % layer.capitalize()
        job.author = "amara-research"
        job.sequence = unreal.SoftObjectPath(job_def["sequence"])
        job.map = unreal.SoftObjectPath(job_def["map"])
        job.set_graph_preset(graph_config)
        config = job.get_configuration()
        output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
        output_setting.output_resolution = unreal.IntPoint(640, 360)
        output_setting.output_directory.set_editor_property("path", norm(layer_root))
        output_setting.file_name_format = "s47_%s_{sequence_name}_{frame_number}" % layer
        output_setting.override_existing_output = True
        output_setting.handle_frame_count = 0
        output_setting.output_frame_step = 1
        output_setting.use_custom_playback_range = True
        output_setting.custom_start_frame = 0
        output_setting.custom_end_frame = 2
        output_setting.flush_disk_writes_per_shot = True
        try:
            config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
            config.initialize_transient_settings()
            state["settings"] = [
                "MoviePipelineOutputSetting",
                "MoviePipelineImageSequenceOutput_PNG",
            ]
        except Exception:
            state["settings"] = ["MoviePipelineOutputSetting"]
        state["jobs_created"] = int(state.get("jobs_created", 0)) + 1
        state["current_layer_index"] = layer_index
        self.activeMoviePipeline = unreal.new_object(
            unreal.MovieGraphPipeline,
            outer=self.get_last_loaded_world(),
            base_type=unreal.MovieGraphPipeline,
        )
        self.activeMoviePipeline.on_movie_pipeline_work_finished_delegate.add_function_unique(
            self,
            "on_movie_pipeline_finished",
        )
        self.activeMoviePipeline.initialize(job, unreal.MovieGraphInitConfig())
        unreal.log("Amara S47 %s Movie Graph initialized." % layer)

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        plan = load_json(plan_path()) or {}
        s34_report = load_json(s34_path())
        s45_report = load_json(s45_path())
        s46_report = load_json(s46_path())
        root = default_output_root()
        receipt = receipt_path(root)
        jobs = layer_jobs_from_s34(s34_report)
        ACTIVE_CONTEXT = {
            "state": state,
            "plan": plan,
            "s34_report": s34_report,
            "s45_report": s45_report,
            "s46_report": s46_report,
            "root": root,
            "receipt": receipt,
            "jobs": jobs,
            "render_started_perf": None,
        }
        try:
            if s34_report is None:
                raise RuntimeError("S34 layer/AOV MRQ report does not exist.")
            if s45_report is None:
                raise RuntimeError("S45 callback execution probe report does not exist.")
            if s46_report is None:
                raise RuntimeError("S46 queue execution probe report does not exist.")
            if len(jobs) != 2:
                raise RuntimeError("S47 requires exactly two S34 layer jobs.")
            clean_output_root(root, receipt)
            state["render_requested"] = True
            state["render_started_at"] = utc_now()
            ACTIVE_CONTEXT["render_started_perf"] = time.perf_counter()
            write_report(base_report(plan, s34_report, s45_report, s46_report, root, receipt, state, jobs, []), root)
            self.start_layer_job(0)
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            state["executor_finished"] = True
            state["executor_success"] = False
            state["render_finished_at"] = utc_now()
            started_perf = ACTIVE_CONTEXT.get("render_started_perf")
            if started_perf is not None:
                state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
            unreal.log_error("Amara S47 Movie Graph setup failed: " + message)
            write_report(
                base_report(plan, s34_report, s45_report, s46_report, root, receipt, state, jobs, hash_outputs(root)),
                root,
            )
            self.on_executor_finished_impl()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS47MovieGraphBeautyDebugExecutor, self).on_begin_frame()

    @unreal.ufunction(override=True)
    def is_rendering(self):
        return self.activeMoviePipeline is not None

    @unreal.ufunction(ret=None, params=[unreal.MoviePipelineOutputData])
    def on_movie_pipeline_finished(self, results):
        context = ACTIVE_CONTEXT
        state = context.get("state") or default_state()
        jobs = context.get("jobs") or []
        current = int(state.get("current_layer_index", 0))
        layer_state = dict(state.get("current_layer_state") or {})
        layer_root = (context.get("root") or OUTPUT_ROOT) / layer_state.get("layer_role", "unknown")
        receipt = context.get("receipt") or receipt_path(context.get("root") or OUTPUT_ROOT)
        receipt_data = read_callback_receipt(receipt)
        output_files = hash_outputs(layer_root)
        layer_state["callback_event_count_after"] = int(receipt_data.get("event_count", 0))
        layer_state["callback_event_count_delta"] = (
            int(layer_state["callback_event_count_after"])
            - int(layer_state.get("callback_event_count_before", 0))
        )
        layer_state["output_hash_count"] = len(output_files)
        layer_state["success"] = bool(results.success) and layer_state["callback_event_count_delta"] > 0 and len(output_files) > 0
        layer_state["finished_at"] = utc_now()
        state.setdefault("layer_results", []).append(layer_state)
        self.activeMoviePipeline = None

        if current + 1 < len(jobs):
            state["current_layer_index"] = current + 1
            self.start_layer_job(current + 1)
            return

        state["executor_finished"] = True
        state["render_finished_at"] = utc_now()
        started_perf = context.get("render_started_perf")
        if started_perf is not None:
            state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
        root = context.get("root") or OUTPUT_ROOT
        files = hash_outputs(root)
        final_receipt = read_callback_receipt(receipt)
        success = outputs_positive(files, state.get("layer_results", []), final_receipt)
        state["executor_success"] = bool(success)
        state["error"] = None if success else primary_blocker(state, final_receipt, files)
        report = base_report(
            context.get("plan") or {},
            context.get("s34_report"),
            context.get("s45_report"),
            context.get("s46_report"),
            root,
            receipt,
            state,
            jobs,
            files,
        )
        write_report(report, root)
        unreal.log("Amara S47 Movie Graph beauty/debug wrote %s with %d output files." % (output_path(), len(files)))
        self.on_executor_finished_impl()
