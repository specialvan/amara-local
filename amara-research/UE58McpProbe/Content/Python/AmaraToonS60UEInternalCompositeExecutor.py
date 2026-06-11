import datetime
import hashlib
import json
import os
import time
from pathlib import Path

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_S59_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_ue_internal_compositing_validation_blocker.latest.json")
DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrg_ue_internal_composite_execution.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s60")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S34_BeautyLayerMRQProbe.LS_S34_BeautyLayerMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasBeautyLayerMRQProbe"
SOURCE_GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S48_SingleGraphMultilayerAOVProbe"
COMPOSITE_GRAPH_ASSET_PATH = "/Game/Amara/Toon/Render/MRG_S60_UEInternalCompositeProbe"
PIPELINE_CLASS = "MovieGraphPipeline"
PIPELINE_INIT_ROUTE = "direct_movie_graph_pipeline_initialize"
FILE_NAME_FORMAT = "s60_ue_internal_composite_{sequence_name}_{frame_number}"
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
    return Path(cmd_param("AmaraToonS60Report", os.environ.get("AMARA_TOON_S60_EXECUTION_REPORT", str(DEFAULT_REPORT))))


def plan_path():
    return Path(cmd_param("AmaraToonPlan", os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN))))


def s59_path():
    return Path(cmd_param("AmaraToonS59Report", os.environ.get("AMARA_TOON_S59_REPORT", str(DEFAULT_S59_REPORT))))


def output_root():
    return Path(cmd_param("AmaraToonOutputRoot", os.environ.get("AMARA_TOON_S60_OUTPUT_ROOT", str(OUTPUT_ROOT))))


def output_manifest(root):
    return root / "s60_ue_internal_composite_execution_manifest.json"


def load_json(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def default_state():
    return {
        "job_created": False,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "render_started_at": None,
        "render_finished_at": None,
        "render_elapsed_seconds": None,
        "graph_output_directory_overridden": False,
        "graph_output_directory": None,
        "settings": [],
        "error": None,
    }


def clean_output_root(root):
    root.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.exr"):
        for path in root.rglob(pattern):
            try:
                path.unlink()
            except Exception:
                pass
    manifest = output_manifest(root)
    if manifest.is_file():
        try:
            manifest.unlink()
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
            "frame_number": index,
            "render_authority": "movie_graph_pipeline_s60_ue_internal_composite",
        })
    return files


def graph_exists(asset_path):
    try:
        return unreal.load_asset(asset_path) is not None
    except Exception:
        return False


def render_budget(state, output_files):
    frame_count = len(output_files)
    total_bytes = sum(int(item.get("size_bytes", 0)) for item in output_files)
    elapsed = state.get("render_elapsed_seconds")
    seconds_per_frame = None
    if elapsed is not None and frame_count > 0:
        seconds_per_frame = round(float(elapsed) / float(frame_count), 3)
    if elapsed is not None and frame_count > 0:
        bytes_per_frame = total_bytes / float(frame_count)
        over_budget = seconds_per_frame > MAX_SECONDS_PER_FRAME or bytes_per_frame > MAX_BYTES_PER_FRAME
        status = "over_advisory_budget" if over_budget else "within_advisory_budget"
        verdict = "%d frame(s) rendered in %.3fs (%.3fs/frame), %d output bytes." % (
            frame_count,
            float(elapsed),
            seconds_per_frame,
            total_bytes,
        )
    elif state.get("render_requested"):
        status = "render_requested"
        verdict = "S60 render was requested; the budget closes when MovieGraphPipeline finish callback writes output hashes."
    elif state.get("job_created"):
        status = "budget_unknown"
        verdict = "S60 Movie Graph job was created but render timing was not measured."
    else:
        status = "not_started"
        verdict = "S60 UE-internal composite render has not started."
    return {
        "gate_id": "S60_ue_internal_composite_execution_render_budget_manifest",
        "status": status,
        "measured": elapsed is not None and frame_count > 0,
        "started_at": state.get("render_started_at"),
        "finished_at": state.get("render_finished_at"),
        "elapsed_seconds": elapsed,
        "frame_count": frame_count,
        "seconds_per_frame": seconds_per_frame,
        "output_file_count": frame_count,
        "output_total_bytes": total_bytes,
        "advisory_thresholds": {
            "max_seconds_per_frame": MAX_SECONDS_PER_FRAME,
            "max_bytes_per_frame": MAX_BYTES_PER_FRAME,
        },
        "budget_verdict": verdict,
    }


def remaining_gates_for_evidence(output_available):
    if output_available:
        return [
            "Bind S60 UE-internal composite output hashes to completed human review results before production approval.",
            "Run production compositing validation over the S60 UE-internal composite output hashes.",
            "Repeat with runtime Data Channel receipt and visible Niagara.",
        ]
    return [
        "Create or save MRG_S60_UEInternalCompositeProbe as a UE-internal composite graph asset.",
        "Run S60 through UnrealEditor-Cmd or UnrealEditor with -AmaraToonExecutor=s60.",
        "Validate S60 output hashes and then bind them to completed human review results.",
        "Repeat with runtime Data Channel receipt and visible Niagara.",
    ]


def source_s59_summary(report):
    summary = (report or {}).get("summary", {})
    return {
        "exists": report is not None,
        "path": norm(s59_path()),
        "evidence_level": summary.get("highest_evidence_level"),
        "source_gate_count": int(summary.get("source_gate_count", 0)),
        "blocker_count": int(summary.get("blocker_count", 0)),
        "ue_internal_composite_output_available": bool(summary.get("ue_internal_composite_output_available")),
        "ue_internal_compositing_validation_passed": bool(summary.get("ue_internal_compositing_validation_passed")),
        "production_compositing_quality_validated": bool(summary.get("production_compositing_quality_validated")),
        "runtime_data_channel_receipt": bool(summary.get("runtime_data_channel_receipt")),
        "visible_niagara": bool(summary.get("visible_niagara")),
        "final_toon_quality_verified": bool(summary.get("final_toon_quality_verified")),
    }


def build_report(plan, s59, sequence_path, map_path, root, state, output_files, error=None):
    source_graph = graph_exists(SOURCE_GRAPH_ASSET_PATH)
    composite_graph = graph_exists(COMPOSITE_GRAPH_ASSET_PATH)
    positive = bool(output_files) and bool(composite_graph) and bool(state.get("executor_success"))
    if positive:
        evidence = "mrg_ue_internal_composite_execution_output_hashes"
        blocker = None
    elif not composite_graph:
        evidence = "mrg_ue_internal_composite_execution_blocked_missing_graph"
        blocker = "missing_s60_ue_internal_composite_graph_asset"
    elif state.get("render_requested"):
        evidence = "mrg_ue_internal_composite_render_requested_no_output_hashes"
        blocker = error or "S60 render requested but no output hashes were found."
    else:
        evidence = "mrg_ue_internal_composite_execution_not_started"
        blocker = error or "S60 UE-internal composite execution has not started."
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "mrg_ue_internal_composite_execution_probe",
        "plan_trace_id": plan.get("trace_id"),
        "styleboard_id": plan.get("styleboard_id"),
        "target_primitive_ids": [
            "fx_manga_focus_burst_v1",
            "fx_sword_slash_arc_v1",
        ],
        "source_reports": {
            "s59_mrg_ue_internal_compositing_validation_blocker": source_s59_summary(s59),
        },
        "commandline_job": {
            "executor_class": "AmaraToonS60UEInternalCompositeExecutor",
            "map": map_path,
            "sequence": sequence_path,
            "source_graph_asset_path": SOURCE_GRAPH_ASSET_PATH,
            "target_composite_graph_asset_path": COMPOSITE_GRAPH_ASSET_PATH,
            "output_directory": norm(root),
            "graph_output_directory_overridden": bool(state.get("graph_output_directory_overridden")),
            "graph_output_directory": state.get("graph_output_directory"),
            "file_name_format": FILE_NAME_FORMAT,
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "error": error or state.get("error"),
        },
        "graph_assets": {
            "source_graph_asset_exists": source_graph,
            "target_composite_graph_asset_exists": composite_graph,
            "source_graph_asset_path": SOURCE_GRAPH_ASSET_PATH,
            "target_composite_graph_asset_path": COMPOSITE_GRAPH_ASSET_PATH,
        },
        "render_budget": render_budget(state, output_files),
        "outputs": {
            "output_root": norm(root),
            "manifest_path": norm(output_manifest(root)),
            "files": output_files,
        },
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 1,
            "source_graph_asset_exists": source_graph,
            "target_composite_graph_asset_exists": composite_graph,
            "job_count": 1 if state.get("job_created") else 0,
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": bool(state.get("executor_success")) if state.get("executor_success") is not None else False,
            "ue_internal_composite_output_available": positive,
            "ue_internal_compositing_validation_passed": False,
            "multi_layer_production_aov_compositing": False,
            "production_compositing_quality_validated": False,
            "quality_reviewed": False,
            "production_quality_approved": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "frames_rendered": len(output_files),
            "new_frames_rendered": len(output_files),
            "output_hash_count": len(output_files),
            "primary_blocker": blocker,
            "boundary": (
                "S60 UE-internal Movie Graph composite execution probe only; output hashes, if any, "
                "are not production-quality approval and must still pass human review, production "
                "compositing validation, runtime Data Channel receipt, visible Niagara, and final toon "
                "quality gates."
            ),
        },
        "remaining_gates": remaining_gates_for_evidence(positive),
    }


def write_report(report, root):
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = output_manifest(root)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@unreal.uclass()
class AmaraToonS60UEInternalCompositeExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MovieGraphPipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        plan = load_json(plan_path()) or {}
        s59 = load_json(s59_path()) or {}
        sequence_path = cmd_param("LevelSequence", DEFAULT_SEQUENCE)
        map_path = cmd_param("AmaraToonMap", DEFAULT_MAP)
        root = Path(cmd_param("AmaraToonOutputRoot", str(output_root())))
        ACTIVE_CONTEXT = {
            "state": state,
            "plan": plan,
            "s59": s59,
            "sequence_path": sequence_path,
            "map_path": map_path,
            "root": root,
            "render_started_perf": None,
        }
        try:
            clean_output_root(root)
            graph_config = unreal.load_asset(COMPOSITE_GRAPH_ASSET_PATH)
            if graph_config is None:
                raise RuntimeError("S60 target composite Movie Graph asset is missing: %s" % COMPOSITE_GRAPH_ASSET_PATH)
            configure_graph_output(graph_config, root, state)
            self.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=self)
            job = self.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
            job.job_name = "Amara S60 UE-Internal Composite Movie Graph"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(sequence_path)
            job.map = unreal.SoftObjectPath(map_path)
            if hasattr(job, "set_graph_preset"):
                job.set_graph_preset(graph_config)
            else:
                job.set_editor_property("graph_preset", graph_config)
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
            config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
            config.initialize_transient_settings()
            state["settings"] = [
                "MoviePipelineOutputSetting",
                "MoviePipelineImageSequenceOutput_PNG",
                "MovieGraphPipeline",
                "MovieGraphInitConfig",
            ]
            state["job_created"] = True
            write_report(build_report(plan, s59, sequence_path, map_path, root, state, hash_outputs(root)), root)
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
            self.activeMoviePipeline.initialize(job, unreal.MovieGraphInitConfig())
            unreal.log("Amara S60 UE-internal composite Movie Graph initialized.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            if state.get("render_started_at") and state.get("render_elapsed_seconds") is None:
                state["render_finished_at"] = utc_now()
                started_perf = ACTIVE_CONTEXT.get("render_started_perf")
                if started_perf is not None:
                    state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
            unreal.log_error("Amara S60 UE-internal composite setup failed: " + message)
            write_report(build_report(plan, s59, sequence_path, map_path, root, state, hash_outputs(root), message), root)
            self.on_executor_errored()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS60UEInternalCompositeExecutor, self).on_begin_frame()

    @unreal.ufunction(override=True)
    def is_rendering(self):
        return self.activeMoviePipeline is not None

    @unreal.ufunction(ret=None, params=[unreal.MoviePipelineOutputData])
    def on_movie_pipeline_finished(self, results):
        context = ACTIVE_CONTEXT
        state = context.get("state") or default_state()
        state["executor_finished"] = True
        state["executor_success"] = bool(results.success)
        state["render_finished_at"] = utc_now()
        started_perf = context.get("render_started_perf")
        if started_perf is not None:
            state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
        root = context.get("root") or output_root()
        files = hash_outputs(root)
        report = build_report(
            context.get("plan") or {},
            context.get("s59") or {},
            context.get("sequence_path") or DEFAULT_SEQUENCE,
            context.get("map_path") or DEFAULT_MAP,
            root,
            state,
            files,
            None if files else "S60 Movie Graph finished but no output files were found.",
        )
        write_report(report, root)
        unreal.log("Amara S60 UE-internal composite wrote %s with %d output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
