import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S45_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_callback_execution_probe.latest.json")
DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_queue_execution_probe.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s46")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe"
GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S45_CallbackExecutionProbe"
PIPELINE_CLASS = "MovieGraphPipeline"
PIPELINE_INIT_ROUTE = "direct_movie_graph_pipeline_initialize"
FRAME_NUMBER_RE = re.compile(r"_(\d{4,})$")
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000


ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def norm(path):
    return str(path).replace("\\", "/")


def cmd_param(name, default=None):
    try:
        _, _, params = unreal.SystemLibrary.parse_command_line(unreal.SystemLibrary.get_command_line())
        for key, value in params.items():
            if key.lower() == name.lower():
                return value
    except Exception:
        pass
    return default


def output_path():
    return Path(cmd_param("AmaraToonS46Report", os.environ.get("AMARA_TOON_S46_REPORT", str(DEFAULT_REPORT))))


def s45_path():
    return Path(cmd_param("AmaraToonS45Report", os.environ.get("AMARA_TOON_S45_REPORT", str(DEFAULT_S45_REPORT))))


def plan_path():
    return Path(cmd_param("AmaraToonPlan", os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN))))


def default_output_root():
    return Path(cmd_param("AmaraToonOutputRoot", os.environ.get("AMARA_TOON_S46_OUTPUT_ROOT", str(OUTPUT_ROOT))))


def receipt_path(root):
    return Path(cmd_param("AmaraToonS45CallbackReceipt", str(root / "s46_movie_graph_callback_events.json")))


def output_manifest(root):
    return root / "s46_mrg_queue_execution_manifest.json"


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


def hash_outputs(root):
    files = []
    manifest = output_manifest(root)
    if not root.is_dir():
        return files
    for index, path in enumerate(sorted(root.rglob("*"))):
        if not path.is_file() or path.name == manifest.name:
            continue
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".exr"}:
            continue
        files.append({
            "path": norm(path),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "frame_number": parse_frame_number(path, index),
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


def s45_source_entry(report):
    summary = report.get("summary", {}) if report else {}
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


def default_state():
    return {
        "job_created": False,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "render_started_at": None,
        "render_finished_at": None,
        "render_elapsed_seconds": None,
        "graph_preset_bound": False,
        "pipeline_class": PIPELINE_CLASS,
        "pipeline_init_route": PIPELINE_INIT_ROUTE,
        "graph_output_directory_overridden": False,
        "graph_output_directory": None,
        "settings": [],
        "error": None,
    }


def event_types(receipt):
    return {item.get("event_type") for item in receipt.get("events", [])}


def callback_receipt_evidence(receipt):
    return (
        receipt.get("exists") is True
        and int(receipt.get("event_count", 0)) > 0
        and {"on_job_start", "on_job_finished"}.issubset(event_types(receipt))
    )


def positive_evidence(receipt, output_files):
    return (
        callback_receipt_evidence(receipt)
        and len(output_files) > 0
    )


def primary_blocker(state, receipt, output_files):
    if state.get("error"):
        return state.get("error")
    if receipt.get("exists") is not True or int(receipt.get("event_count", 0)) <= 0:
        return "S46 render finished without callback receipt records."
    if not output_files:
        return "S46 callback receipt exists but no Movie Graph output hashes were found."
    return None


def render_budget(state, output_files, callback_positive, positive):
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
        verdict = "%d Movie Graph frame(s) rendered in %.3fs (%.3fs/frame), %d output bytes." % (
            frame_count,
            float(elapsed),
            seconds_per_frame,
            total_bytes,
        )
    elif callback_positive:
        status = "callback_receipt_no_output_hashes"
        verdict = "S46 received Movie Graph callback records but no output hashes were found."
    elif state.get("render_requested"):
        status = "render_requested_no_callback_receipt"
        verdict = "S46 requested Movie Graph queue execution but has no callback receipt plus output hashes."
    else:
        status = "not_started"
        verdict = "S46 Movie Graph queue execution has not started."

    return {
        "gate_id": "S46_mrg_queue_execution_render_budget_manifest",
        "status": status,
        "measured": bool(positive and elapsed is not None and frame_count > 0),
        "started_at": state.get("render_started_at"),
        "finished_at": state.get("render_finished_at"),
        "elapsed_seconds": elapsed,
        "frame_count": frame_count,
        "seconds_per_frame": seconds_per_frame,
        "output_file_count": frame_count,
        "output_hash_count": frame_count,
        "unique_output_hash_count": len({item.get("sha256") for item in output_files}),
        "output_total_bytes": total_bytes,
        "advisory_thresholds": {
            "max_seconds_per_frame": MAX_SECONDS_PER_FRAME,
            "max_bytes_per_frame": MAX_BYTES_PER_FRAME,
        },
        "budget_verdict": verdict,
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


def base_report(plan, s45_report, sequence_path, map_path, root, receipt, state, output_files):
    receipt_data = read_callback_receipt(receipt)
    callback_positive = callback_receipt_evidence(receipt_data)
    positive = callback_positive and len(output_files) > 0
    if positive:
        evidence = "mrg_queue_callback_receipt_output_hashes"
    elif callback_positive:
        evidence = "mrg_queue_callback_receipt_no_output_hashes"
    else:
        evidence = "mrg_queue_render_requested_no_callback_receipt"
    blocker = primary_blocker(state, receipt_data, output_files)
    output_hash_count = len(output_files)
    unique_hash_count = len({item.get("sha256") for item in output_files})
    frames_rendered = output_hash_count if positive else 0
    if positive:
        boundary = (
            "Movie Graph queue execution attempt receipt and output-hash evidence only; "
            "it proves callback receipt and hashed Movie Graph PNG output for one "
            "render layer/MRG AOV probe, but it does not prove multi-layer "
            "production AOV compositing, runtime Data Channel receipt, visible "
            "Niagara, production compositing quality, or final toon quality."
        )
        remaining_gates = [
            "Promote the single Movie Graph render-layer output into governed beauty/debug or multi-layer AOV output.",
            "Repeat with runtime Data Channel impact-frame evidence.",
            "Repeat with visible project-owned Niagara once the S44 toolchain/helper route is unblocked.",
        ]
    else:
        boundary = (
            "Movie Graph queue execution attempt evidence only; it does not prove "
            "callback execution, callback receipt, MRG AOV output, runtime Data "
            "Channel receipt, visible Niagara, production compositing quality, or "
            "final toon quality unless receipt records and output hashes are present."
        )
        remaining_gates = [
            "Require callback receipt records from AmaraToonS45MovieGraphCallback.",
            "Require output paths and hashes before claiming MRG AOV output.",
            "Repeat with runtime Data Channel impact-frame evidence.",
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
        "mode": "mrg_queue_execution_probe",
        "plan_trace_id": plan.get("trace_id"),
        "styleboard_id": plan.get("styleboard_id"),
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s45_mrg_callback_execution_probe": s45_source_entry(s45_report),
        },
        "callback_contract": {
            "contract_version": "toon-mrg-queue-execution-probe-v1",
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "python_callback_module": "AmaraToonS45MovieGraphCallback",
            "python_callback_class": "AmaraToonS45MovieGraphCallback",
            "script_base_class": "MovieGraphScriptBase",
            "execute_script_node_class": "MovieGraphExecuteScriptNode",
            "callback_methods": [
                "on_job_start",
                "on_job_finished",
                "on_shot_start",
                "on_shot_finished",
                "is_per_shot_callback_needed",
            ],
            "callback_receipt_path": norm(receipt),
        },
        "graph_config_probe": {
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "graph_config_asset_exists": bool((s45_report or {}).get("summary", {}).get("graph_config_asset_exists")),
            "execute_script_node_created": bool((s45_report or {}).get("summary", {}).get("execute_script_node_created")),
            "python_callback_class_registered": bool((s45_report or {}).get("summary", {}).get("python_callback_class_registered")),
            "execute_script_node_script_bound": bool((s45_report or {}).get("summary", {}).get("execute_script_node_script_bound")),
            "graph_preset_bound_to_queue_job": bool(state.get("graph_preset_bound")),
            "graph_output_directory_overridden": bool(state.get("graph_output_directory_overridden")),
            "graph_output_directory": state.get("graph_output_directory"),
        },
        "commandline_job": {
            "executor_class": "AmaraToonS46MovieGraphQueueExecutor",
            "pipeline_class": state.get("pipeline_class"),
            "pipeline_init_route": state.get("pipeline_init_route"),
            "map": map_path,
            "sequence": sequence_path,
            "graph_config_asset_path": GRAPH_ASSET_PATH,
            "output_directory": norm(root),
            "file_name_format": "s46_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "frame_range": {"start": 0, "end": 2},
            "error": blocker,
        },
        "callback_receipt": receipt_data,
        "outputs": {
            "output_root": norm(root),
            "manifest_path": norm(output_manifest(root)),
            "files": output_files,
        },
        "render_budget": render_budget(state, output_files, callback_positive, positive),
        "attempts": [
            {
                "operation_id": "s46_001_source_gate_link",
                "capability": "mrg_queue_execution_source_gate_link",
                "status": "succeeded" if s45_report is not None else "failed",
                "evidence_level": "source_reports_linked",
                "api_surface_used": ["S45"],
                "target_asset_path": None,
                "target_asset_exists": None,
                "details": {"source_gate_count": 1},
                "blocker": None if s45_report is not None else "S45 callback execution probe report is missing.",
            },
            {
                "operation_id": "s46_002_movie_graph_queue_execution",
                "capability": "movie_graph_queue_execution",
                "status": (
                    "succeeded"
                    if positive
                    else "callback_receipt_no_output_hashes"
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
                "target_asset_exists": bool((s45_report or {}).get("summary", {}).get("graph_config_asset_exists")),
                "details": {
                    "render_requested": bool(state.get("render_requested")),
                    "executor_finished": bool(state.get("executor_finished")),
                    "callback_receipt_written": receipt_data.get("exists"),
                    "callback_record_count": receipt_data.get("event_count"),
                    "output_hash_count": output_hash_count,
                },
                "blocker": None if positive else blocker,
            },
        ],
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 1,
            "graph_config_asset_exists": bool((s45_report or {}).get("summary", {}).get("graph_config_asset_exists")),
            "execute_script_node_script_bound": bool((s45_report or {}).get("summary", {}).get("execute_script_node_script_bound")),
            "graph_preset_bound_to_queue_job": bool(state.get("graph_preset_bound")),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "movie_graph_callback_executed": bool(callback_positive),
            "callback_receipt_written": bool(callback_positive),
            "callback_record_count": int(receipt_data.get("event_count", 0)) if callback_positive else 0,
            "frames_rendered": frames_rendered,
            "new_frames_rendered": frames_rendered if positive else 0,
            "output_hash_count": output_hash_count if positive else 0,
            "unique_output_hash_count": unique_hash_count if positive else 0,
            "mrg_aov_output": bool(positive),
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
class AmaraToonS46MovieGraphQueueExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MovieGraphPipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        plan = load_json(plan_path()) or {}
        s45_report = load_json(s45_path())
        sequence_path = cmd_param("LevelSequence", DEFAULT_SEQUENCE)
        map_path = cmd_param("AmaraToonMap", DEFAULT_MAP)
        root = default_output_root()
        receipt = receipt_path(root)
        ACTIVE_CONTEXT = {
            "state": state,
            "plan": plan,
            "s45_report": s45_report,
            "sequence_path": sequence_path,
            "map_path": map_path,
            "root": root,
            "receipt": receipt,
            "render_started_perf": None,
        }
        try:
            if s45_report is None:
                raise RuntimeError("S45 callback execution probe report does not exist.")
            clean_output_root(root, receipt)
            graph_config = unreal.load_asset(GRAPH_ASSET_PATH)
            if graph_config is None:
                raise RuntimeError("Movie Graph config asset could not be loaded: " + GRAPH_ASSET_PATH)
            configure_graph_output(graph_config, root, state)
            self.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=self)
            job = self.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
            job.job_name = "Amara S46 Movie Graph Queue"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(sequence_path)
            job.map = unreal.SoftObjectPath(map_path)
            job.set_graph_preset(graph_config)
            state["job_created"] = True
            state["graph_preset_bound"] = job.get_graph_preset() is not None

            config = job.get_configuration()
            output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
            output_setting.output_resolution = unreal.IntPoint(640, 360)
            output_setting.output_directory.set_editor_property("path", norm(root))
            output_setting.file_name_format = "s46_{sequence_name}_{frame_number}"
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
            write_report(base_report(plan, s45_report, sequence_path, map_path, root, receipt, state, []), root)
            self.activeMoviePipeline.initialize(job, unreal.MovieGraphInitConfig())
            unreal.log("Amara S46 Movie Graph queue render initialized.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            state["executor_finished"] = True
            state["executor_success"] = False
            state["render_finished_at"] = utc_now()
            started_perf = ACTIVE_CONTEXT.get("render_started_perf")
            if started_perf is not None:
                state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
            unreal.log_error("Amara S46 Movie Graph queue setup failed: " + message)
            write_report(
                base_report(
                    plan,
                    s45_report,
                    sequence_path,
                    map_path,
                    root,
                    receipt,
                    state,
                    hash_outputs(root),
                ),
                root,
            )
            self.on_executor_finished_impl()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS46MovieGraphQueueExecutor, self).on_begin_frame()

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
        success = bool(results.success) and positive_evidence(receipt_data, files)
        state["executor_success"] = bool(success)
        state["error"] = None if success else primary_blocker(state, receipt_data, files)
        report = base_report(
            context.get("plan") or {},
            context.get("s45_report"),
            context.get("sequence_path") or DEFAULT_SEQUENCE,
            context.get("map_path") or DEFAULT_MAP,
            root,
            receipt,
            state,
            files,
        )
        write_report(report, root)
        unreal.log("Amara S46 Movie Graph queue wrote %s with %d output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
