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
DEFAULT_S48_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_single_graph_multilayer_aov_probe.latest.json")
DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_single_graph_multilayer_execution_probe.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s49")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe"
GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe"
PIPELINE_CLASS = "MovieGraphPipeline"
PIPELINE_INIT_ROUTE = "direct_movie_graph_pipeline_initialize"
FILE_NAME_FORMAT = "s49_single_graph_{render_layer}_{sequence_name}_{frame_number}"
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
    return Path(cmd_param("AmaraToonS49Report", os.environ.get("AMARA_TOON_S49_REPORT", str(DEFAULT_REPORT))))


def plan_path():
    return Path(cmd_param("AmaraToonPlan", os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN))))


def s48_path():
    return Path(cmd_param("AmaraToonS48Report", os.environ.get("AMARA_TOON_S48_REPORT", str(DEFAULT_S48_REPORT))))


def default_output_root():
    return Path(cmd_param("AmaraToonOutputRoot", os.environ.get("AMARA_TOON_S49_OUTPUT_ROOT", str(OUTPUT_ROOT))))


def receipt_path(root):
    return Path(cmd_param("AmaraToonS45CallbackReceipt", str(root / "s49_movie_graph_callback_events.json")))


def output_manifest(root):
    return root / "s49_mrg_single_graph_multilayer_execution_manifest.json"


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
    text = " ".join(parts + [name])
    if "s48_debug" in name or "s49_debug" in name or ".debug" in name:
        return "debug"
    if "s48_beauty" in name or "s49_beauty" in name or ".beauty" in name:
        return "beauty"
    if "debug" in text:
        return "debug"
    if "beauty" in text:
        return "beauty"
    return "unknown"


def hash_outputs(root):
    files = []
    manifest = output_manifest(root)
    receipt_name = receipt_path(root).name
    if not root.is_dir():
        return files
    media_paths = [
        path
        for path in sorted(root.rglob("*"))
        if path.is_file()
        and path.name not in {manifest.name, receipt_name}
        and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".exr"}
    ]
    for index, path in enumerate(media_paths):
        files.append({
            "path": norm(path),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "layer_role": layer_role_for_path(path),
            "frame_number": parse_frame_number(path, index),
            "render_authority": "movie_graph_pipeline_s48_single_graph",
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


def callback_receipt_evidence(receipt):
    return (
        receipt.get("exists") is True
        and int(receipt.get("event_count", 0)) > 0
        and {"on_job_start", "on_job_finished"}.issubset(event_types(receipt))
    )


def files_for_layer(output_files, role):
    return [item for item in output_files if item.get("layer_role") == role]


def outputs_positive(output_files, receipt):
    if not callback_receipt_evidence(receipt):
        return False
    return len(files_for_layer(output_files, "beauty")) > 0 and len(files_for_layer(output_files, "debug")) > 0


def source_summary(report):
    return report.get("summary", {}) if report else {}


def s48_source_entry(report):
    summary = source_summary(report)
    return {
        "exists": s48_path().is_file(),
        "path": norm(s48_path()),
        "evidence_level": summary.get("highest_evidence_level"),
        "single_graph_config": bool(summary.get("single_graph_config")),
        "graph_config_asset_exists": bool(summary.get("graph_config_asset_exists")),
        "graph_preset_bound_to_queue_job": bool(summary.get("graph_preset_bound_to_queue_job")),
        "job_count": int(summary.get("job_count", 0)),
        "output_branch_count": int(summary.get("output_branch_count", 0)),
        "render_layer_node_count": int(summary.get("render_layer_node_count", 0)),
        "beauty_branch_count": int(summary.get("beauty_branch_count", 0)),
        "debug_branch_count": int(summary.get("debug_branch_count", 0)),
        "single_graph_multilayer_aov_topology": bool(summary.get("single_graph_multilayer_aov_topology")),
        "render_requested": bool(summary.get("render_requested")),
        "movie_graph_callback_executed": bool(summary.get("movie_graph_callback_executed")),
        "callback_receipt_written": bool(summary.get("callback_receipt_written")),
        "callback_record_count": int(summary.get("callback_record_count", 0)),
        "frames_rendered": int(summary.get("frames_rendered", 0)),
        "output_hash_count": int(summary.get("output_hash_count", 0)),
        "single_graph_multilayer_aov_output": bool(summary.get("single_graph_multilayer_aov_output")),
        "multi_layer_production_aov_compositing": bool(summary.get("multi_layer_production_aov_compositing")),
        "runtime_data_channel_receipt": bool(summary.get("runtime_data_channel_receipt")),
        "visible_niagara": bool(summary.get("visible_niagara")),
        "final_toon_quality_verified": bool(summary.get("final_toon_quality_verified")),
    }


def default_state():
    return {
        "job_count": 1,
        "jobs_created": 0,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "render_started_at": None,
        "render_finished_at": None,
        "render_elapsed_seconds": None,
        "graph_preset_bound": False,
        "graph_output_directory_overridden": False,
        "graph_output_directory": None,
        "settings": [],
        "map": DEFAULT_MAP,
        "sequence": DEFAULT_SEQUENCE,
        "error": None,
    }


def configure_graph_output(graph_config, root, state):
    output_dir = norm(root)
    state["graph_output_directory"] = output_dir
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
    state["graph_output_directory_overridden"] = True
    try:
        set_property(output_node, "override_output_resolution", True)
        output_node.output_resolution = unreal.MovieGraphLibrary.named_resolution_from_size(640, 360)
    except Exception:
        pass
    try:
        set_property(output_node, "override_file_name_format", True)
        set_property(output_node, "file_name_format", FILE_NAME_FORMAT)
    except Exception:
        pass


def map_sequence_from_s48(s48_report):
    queue_job = (s48_report or {}).get("queue_job", {})
    return (
        queue_job.get("map") or DEFAULT_MAP,
        queue_job.get("sequence") or DEFAULT_SEQUENCE,
    )


def layer_output_summary(role, output_files):
    return {
        "layer_id": "s49_%s_single_graph_layer" % role,
        "layer_role": role,
        "aov_role": role,
        "render_authority": "movie_graph_pipeline_s48_single_graph",
        "output_files": files_for_layer(output_files, role),
    }


def primary_blocker(state, receipt, raw_output_files, positive_files):
    if state.get("error"):
        return state.get("error")
    if receipt.get("exists") is not True or int(receipt.get("event_count", 0)) <= 0:
        return "S49 single-graph Movie Graph render finished without callback receipt records."
    if not raw_output_files:
        return "S49 callback receipt exists but no single-graph Movie Graph output files were found."
    if not positive_files:
        return "S49 output hashes were found but were not classified into both beauty and debug layers."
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
        verdict = "%d single-graph Movie Graph frame(s) rendered in %.3fs (%.3fs/frame), %d output bytes." % (
            frame_count,
            float(elapsed),
            seconds_per_frame,
            total_bytes,
        )
    elif state.get("render_requested"):
        status = "render_requested"
        verdict = "S49 single-graph Movie Graph render was requested but accepted output evidence is incomplete."
    else:
        status = "not_started"
        verdict = "S49 single-graph Movie Graph render has not started."
    return {
        "gate_id": "S49_mrg_single_graph_multilayer_execution_render_budget_manifest",
        "status": status,
        "measured": bool(positive and elapsed is not None and frame_count > 0),
        "started_at": state.get("render_started_at"),
        "finished_at": state.get("render_finished_at"),
        "elapsed_seconds": elapsed,
        "frame_count": frame_count,
        "mrg_job_count": 1,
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


def base_report(plan, s48_report, root, receipt, state, raw_output_files):
    receipt_data = read_callback_receipt(receipt)
    callback_positive = callback_receipt_evidence(receipt_data)
    positive = outputs_positive(raw_output_files, receipt_data)
    positive_files = raw_output_files if positive else []
    if positive:
        evidence = "mrg_single_graph_multilayer_callback_receipt_output_hashes"
    elif callback_positive:
        evidence = "mrg_single_graph_multilayer_callback_receipt_no_output_hashes"
    else:
        evidence = "mrg_single_graph_multilayer_render_requested_no_callback_receipt"
    blocker = primary_blocker(state, receipt_data, raw_output_files, positive_files)
    output_hash_count = len(positive_files)
    unique_hash_count = len({item.get("sha256") for item in positive_files})
    total_bytes = sum(int(item.get("size_bytes", 0)) for item in positive_files)
    boundary = (
        "Single-graph multi-layer Movie Graph callback receipt and beauty/debug output-hash "
        "evidence only; it does not prove production AOV compositing, runtime Data "
        "Channel receipt, visible Niagara, production compositing quality, or final toon quality."
        if positive
        else
        "Single-graph multi-layer Movie Graph render attempt evidence only; it has no "
        "accepted beauty/debug output-hash proof unless callback receipt and both layer "
        "hashes are present, and it does not prove production AOV compositing, runtime "
        "Data Channel receipt, visible Niagara, production compositing quality, or final toon quality."
    )
    remaining_gates = [
        "Validate production AOV compositing semantics instead of branch/hash evidence only.",
        "Repeat with runtime Data Channel impact-frame receipt.",
        "Repeat with visible project-owned Niagara after the C++ helper/toolchain route is unblocked.",
    ]
    s48_source = s48_source_entry(s48_report)
    graph_topology = (s48_report or {}).get("graph_topology", {})
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "mrg_single_graph_multilayer_execution_probe",
        "plan_trace_id": plan.get("trace_id"),
        "styleboard_id": plan.get("styleboard_id"),
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s48_mrg_single_graph_multilayer_aov_probe": s48_source,
        },
        "callback_contract": {
            "contract_version": "toon-mrg-single-graph-multilayer-execution-probe-v1",
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "callback_receipt_path": norm(receipt),
        },
        "graph_config_probe": {
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "graph_config_asset_exists": bool(s48_source.get("graph_config_asset_exists")),
            "single_graph_config": True,
            "graph_preset_bound_to_queue_job": bool(state.get("graph_preset_bound")),
            "output_branch_count": int(s48_source.get("output_branch_count", 0)),
            "render_layer_node_count": int(s48_source.get("render_layer_node_count", 0)),
            "output_branch_names": graph_topology.get("output_branch_names", []),
            "render_layer_names": graph_topology.get("render_layer_names", []),
            "graph_output_directory_overridden": bool(state.get("graph_output_directory_overridden")),
        },
        "commandline_job": {
            "executor_class": "AmaraToonS49SingleGraphMultilayerExecutor",
            "pipeline_class": PIPELINE_CLASS,
            "pipeline_init_route": PIPELINE_INIT_ROUTE,
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "map": state.get("map"),
            "sequence": state.get("sequence"),
            "output_directory": norm(root),
            "file_name_format": FILE_NAME_FORMAT,
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_count": 1,
            "jobs_created": int(state.get("jobs_created", 0)),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "frame_range": {"start": 0, "end": 2},
            "raw_output_file_count": len(raw_output_files),
            "error": None if positive else blocker,
        },
        "callback_receipt": receipt_data,
        "layers": [
            layer_output_summary("beauty", positive_files),
            layer_output_summary("debug", positive_files),
        ] if positive else [],
        "outputs": {
            "output_root": norm(root),
            "manifest_path": norm(output_manifest(root)),
            "files": positive_files,
        },
        "render_budget": render_budget(state, positive_files, positive),
        "attempts": [
            {
                "operation_id": "s49_001_source_gate_link",
                "capability": "mrg_single_graph_multilayer_execution_source_gate_link",
                "status": "succeeded" if s48_report else "failed",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S48"],
                "target_asset_path": None,
                "target_asset_exists": None,
                "details": {"source_gate_count": 1},
                "blocker": None if s48_report else "S48 single-graph topology report is missing.",
            },
            {
                "operation_id": "s49_002_single_graph_multilayer_execution",
                "capability": "movie_graph_single_graph_multilayer_execution",
                "status": (
                    "succeeded"
                    if positive
                    else "callback_receipt_no_accepted_layer_hashes"
                    if callback_positive
                    else "render_requested_no_callback_receipt"
                ),
                "evidence_level": evidence,
                "api_surface_used": [
                    "MoviePipelinePythonHostExecutor",
                    "MoviePipelineExecutorJob.set_graph_preset",
                    "MovieGraphPipeline",
                    "MovieGraphInitConfig",
                    "MovieGraphScriptBase",
                ],
                "target_asset_path": GRAPH_ASSET_PATH,
                "target_asset_exists": bool(s48_source.get("graph_config_asset_exists")),
                "details": {
                    "job_count": 1,
                    "callback_record_count": int(receipt_data.get("event_count", 0)),
                    "raw_output_file_count": len(raw_output_files),
                    "output_hash_count": output_hash_count,
                    "beauty_layer_output_hash_count": len(files_for_layer(positive_files, "beauty")),
                    "debug_layer_output_hash_count": len(files_for_layer(positive_files, "debug")),
                },
                "blocker": None if positive else blocker,
            },
        ],
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 1,
            "single_graph_config": True,
            "graph_config_asset_exists": bool(s48_source.get("graph_config_asset_exists")),
            "graph_preset_bound_to_queue_job": bool(state.get("graph_preset_bound")),
            "output_branch_count": int(s48_source.get("output_branch_count", 0)),
            "render_layer_node_count": int(s48_source.get("render_layer_node_count", 0)),
            "job_count": 1,
            "jobs_created": int(state.get("jobs_created", 0)),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "movie_graph_callback_executed": bool(callback_positive),
            "callback_receipt_written": bool(callback_positive),
            "callback_record_count": int(receipt_data.get("event_count", 0)) if callback_positive else 0,
            "frames_rendered": output_hash_count,
            "new_frames_rendered": output_hash_count if positive else 0,
            "output_hash_count": output_hash_count,
            "unique_output_hash_count": unique_hash_count,
            "output_total_bytes": total_bytes,
            "beauty_layer_output_hash_count": len(files_for_layer(positive_files, "beauty")),
            "debug_layer_output_hash_count": len(files_for_layer(positive_files, "debug")),
            "single_graph_multilayer_aov_output": bool(positive),
            "mrg_aov_output": bool(positive),
            "multi_layer_production_aov_compositing": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_blocker": None if positive else blocker,
            "boundary": boundary,
        },
        "remaining_gates": remaining_gates,
    }


def write_report(report, root):
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = output_manifest(root)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@unreal.uclass()
class AmaraToonS49SingleGraphMultilayerExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MovieGraphPipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        plan = load_json(plan_path()) or {}
        s48_report = load_json(s48_path())
        root = default_output_root()
        receipt = receipt_path(root)
        map_path, sequence_path = map_sequence_from_s48(s48_report)
        state["map"] = cmd_param("AmaraToonMap", map_path)
        state["sequence"] = cmd_param("LevelSequence", sequence_path)
        ACTIVE_CONTEXT = {
            "state": state,
            "plan": plan,
            "s48_report": s48_report,
            "root": root,
            "receipt": receipt,
            "render_started_perf": None,
        }
        try:
            if s48_report is None:
                raise RuntimeError("S48 single-graph topology report does not exist.")
            clean_output_root(root, receipt)
            graph_config = unreal.load_asset(GRAPH_ASSET_PATH)
            if graph_config is None:
                raise RuntimeError("Movie Graph config asset could not be loaded: " + GRAPH_ASSET_PATH)
            configure_graph_output(graph_config, root, state)

            self.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=self)
            job = self.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
            job.job_name = "Amara S49 Single Graph Multilayer Movie Graph"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(state["sequence"])
            job.map = unreal.SoftObjectPath(state["map"])
            job.set_graph_preset(graph_config)
            state["jobs_created"] = 1
            state["graph_preset_bound"] = job.get_graph_preset() is not None

            config = job.get_configuration()
            output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
            output_setting.output_resolution = unreal.IntPoint(640, 360)
            output_setting.output_directory.set_editor_property("path", norm(root))
            output_setting.file_name_format = FILE_NAME_FORMAT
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

            self.activeMoviePipeline = unreal.new_object(
                unreal.MovieGraphPipeline,
                outer=self.get_last_loaded_world(),
                base_type=unreal.MovieGraphPipeline,
            )
            self.activeMoviePipeline.on_movie_pipeline_work_finished_delegate.add_function_unique(
                self,
                "on_movie_pipeline_finished",
            )
            state["render_requested"] = True
            state["render_started_at"] = utc_now()
            ACTIVE_CONTEXT["render_started_perf"] = time.perf_counter()
            write_report(base_report(plan, s48_report, root, receipt, state, []), root)
            self.activeMoviePipeline.initialize(job, unreal.MovieGraphInitConfig())
            unreal.log("Amara S49 single-graph multi-layer Movie Graph initialized.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            state["executor_finished"] = True
            state["executor_success"] = False
            state["render_finished_at"] = utc_now()
            started_perf = ACTIVE_CONTEXT.get("render_started_perf")
            if started_perf is not None:
                state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
            unreal.log_error("Amara S49 single-graph Movie Graph setup failed: " + message)
            write_report(
                base_report(plan, s48_report, root, receipt, state, hash_outputs(root)),
                root,
            )
            self.on_executor_finished_impl()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS49SingleGraphMultilayerExecutor, self).on_begin_frame()

    @unreal.ufunction(override=True)
    def is_rendering(self):
        return self.activeMoviePipeline is not None

    @unreal.ufunction(ret=None, params=[unreal.MoviePipelineOutputData])
    def on_movie_pipeline_finished(self, results):
        context = ACTIVE_CONTEXT
        state = context.get("state") or default_state()
        state["executor_finished"] = True
        state["render_finished_at"] = utc_now()
        started_perf = context.get("render_started_perf")
        if started_perf is not None:
            state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
        root = context.get("root") or OUTPUT_ROOT
        receipt = context.get("receipt") or receipt_path(root)
        files = hash_outputs(root)
        receipt_data = read_callback_receipt(receipt)
        success = bool(results.success) and outputs_positive(files, receipt_data)
        state["executor_success"] = bool(success)
        positive_files = files if success else []
        state["error"] = None if success else primary_blocker(state, receipt_data, files, positive_files)
        report = base_report(
            context.get("plan") or {},
            context.get("s48_report"),
            root,
            receipt,
            state,
            files,
        )
        write_report(report, root)
        unreal.log("Amara S49 single-graph Movie Graph wrote %s with %d raw output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
