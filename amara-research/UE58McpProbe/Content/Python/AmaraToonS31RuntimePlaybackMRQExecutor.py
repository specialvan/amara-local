import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path

import unreal

import AmaraToonS19TwoCardMRQExecutor as s19


DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_runtime_playback_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s31")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe.LS_S31_FlipbookAtlasRuntimePlaybackMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasRuntimePlaybackMRQProbe"
FRAME_NUMBER_RE = re.compile(r"_(\d{4,})$")
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000


ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def output_path():
    return Path(os.environ.get("AMARA_TOON_S31_REPORT", str(DEFAULT_REPORT)))


def output_root():
    return Path(os.environ.get("AMARA_TOON_S31_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root):
    return root / "s31_runtime_playback_mrq_manifest.json"


def load_json(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def cmd_param(name, default=None):
    try:
        _, _, params = unreal.SystemLibrary.parse_command_line(unreal.SystemLibrary.get_command_line())
        for key, value in params.items():
            if key.lower() == name.lower():
                return value
    except Exception:
        pass
    return default


def clean_output_root(root):
    root.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.exr"):
        for path in root.rglob(pattern):
            try:
                path.unlink()
            except Exception:
                pass


def default_state():
    return {
        "job_created": False,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "render_started_at": None,
        "render_finished_at": None,
        "render_elapsed_seconds": None,
        "settings": [],
        "single_mrq_job": True,
        "error": None,
    }


def material_frame_count(setup_report):
    counts = []
    for material in setup_report.get("runtime_playback_materials", []):
        scalars = material.get("scalar_parameters", {})
        value = scalars.get("FlipbookFrameCount")
        if isinstance(value, (int, float)) and value > 0:
            counts.append(int(value))
    return min(counts) if counts else 1


def playback_fps(setup_report):
    playback = setup_report.get("playback_analysis", {})
    value = playback.get("runtime_playback_fps")
    if isinstance(value, (int, float)) and value > 0:
        return float(value)
    values = []
    for material in setup_report.get("runtime_playback_materials", []):
        scalar = material.get("scalar_parameters", {}).get("FlipbookFPS")
        if isinstance(scalar, (int, float)) and scalar > 0:
            values.append(float(scalar))
    return values[0] if values else 12.0


def sequence_display_rate(setup_report):
    playback = setup_report.get("playback_analysis", {})
    value = playback.get("sequence_display_rate")
    if isinstance(value, (int, float)) and value > 0:
        return float(value)
    return 24.0


def parse_frame_number(path, fallback):
    stem = path.stem
    match = FRAME_NUMBER_RE.search(stem)
    if match:
        try:
            return int(match.group(1))
        except Exception:
            pass
    return int(fallback)


def estimate_frame_index(frame_number, setup_report):
    frame_count = max(material_frame_count(setup_report), 1)
    frame_time = float(frame_number) / max(sequence_display_rate(setup_report), 1.0)
    return int(frame_time * playback_fps(setup_report)) % frame_count


def hash_outputs(root, setup_report):
    files = []
    manifest = output_manifest(root)
    if not root.is_dir():
        return files
    for index, path in enumerate(sorted(root.rglob("*"))):
        if not path.is_file() or path.name == manifest.name:
            continue
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".exr"}:
            continue
        frame_number = parse_frame_number(path, index)
        files.append({
            "path": str(path).replace("\\", "/"),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "frame_number": frame_number,
            "frame_index_estimate": estimate_frame_index(frame_number, setup_report),
            "pixel_analysis": s19.analyze_png(path) if path.suffix.lower() == ".png" else s19.unsupported_png_analysis("not_png"),
        })
    return files


def visible_card_count(output_files):
    regions = set()
    for item in output_files:
        for region in item.get("pixel_analysis", {}).get("visible_color_regions", []):
            regions.add(region)
    return len(regions)


def pixel_signature(output_file):
    analysis = output_file.get("pixel_analysis", {})
    counts = analysis.get("color_region_counts", {})
    return (
        analysis.get("decode_status"),
        int(analysis.get("non_black_pixels", 0)),
        int(analysis.get("unique_color_count", 0)),
        int(counts.get("cyan_focus", 0)),
        int(counts.get("magenta_slash", 0)),
        int(counts.get("other_nonblack", 0)),
    )


def playback_analysis(setup_report, output_files, state):
    unique_hash_count = len({item.get("sha256") for item in output_files})
    unique_pixel_count = len({pixel_signature(item) for item in output_files})
    return {
        "frame_index_source": "material_time_node_runtime_playback",
        "sequence_display_rate": int(sequence_display_rate(setup_report)),
        "runtime_playback_fps": int(playback_fps(setup_report)),
        "frame_index_values": sorted({int(item.get("frame_index_estimate", 0)) for item in output_files}),
        "hash_delta_verified": len(output_files) >= 2 and unique_hash_count >= 2,
        "pixel_delta_verified": len(output_files) >= 2 and unique_pixel_count >= 2,
        "single_mrq_job_verified": bool(state.get("single_mrq_job")) and bool(state.get("executor_finished")),
        "unique_output_hash_count": unique_hash_count,
    }


def render_budget(state, output_files):
    frame_count = len(output_files)
    total_bytes = sum(int(item.get("size_bytes", 0)) for item in output_files)
    elapsed = state.get("render_elapsed_seconds")
    seconds_per_frame = None
    if elapsed is not None and frame_count > 0:
        seconds_per_frame = round(float(elapsed) / float(frame_count), 3)

    if elapsed is not None and frame_count > 0:
        bytes_per_frame = total_bytes / float(frame_count)
        over_budget = (
            seconds_per_frame > MAX_SECONDS_PER_FRAME
            or bytes_per_frame > MAX_BYTES_PER_FRAME
        )
        status = "over_advisory_budget" if over_budget else "within_advisory_budget"
        verdict = (
            "%d frame(s) rendered in %.3fs (%.3fs/frame), %d output bytes."
            % (frame_count, float(elapsed), seconds_per_frame, total_bytes)
        )
    elif state.get("render_requested"):
        status = "render_requested"
        verdict = "Render was requested; the budget closes when S31 runtime playback MRQ finishes."
    elif state.get("job_created"):
        status = "budget_unknown"
        verdict = "One MRQ job was created but render timing was not measured."
    else:
        status = "not_started"
        verdict = "Command-line MRQ render has not started."

    return {
        "gate_id": "S31_flipbook_atlas_runtime_playback_render_budget_manifest",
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


def base_report(setup_report, sequence_path, map_path, root, state, output_files, error=None):
    report = dict(setup_report)
    playback = playback_analysis(setup_report, output_files, state)
    visible_count = visible_card_count(output_files)
    positive = (
        len(output_files) >= 2
        and playback["hash_delta_verified"]
        and visible_count >= 2
        and bool(state.get("single_mrq_job"))
    )
    if positive:
        evidence = "flipbook_atlas_runtime_frame_index_playback_mrq_frames"
        conclusion = "S31 command-line MRQ rendered runtime time-driven atlas playback frames in one job."
        blocker = None
    else:
        evidence = "flipbook_atlas_runtime_playback_mrq_render_blocked"
        conclusion = "S31 has not produced runtime time-driven atlas playback MRQ evidence."
        blocker = error or state.get("error") or "S31 command-line MRQ did not produce distinct runtime playback outputs."

    boundary = (
        "Runtime time-driven atlas playback MRQ evidence only; does not prove "
        "Sequencer-driven parameter animation, runtime Data Channel receipt, "
        "visible Niagara, true render layers, AOV output, production "
        "compositing quality, or final toon quality."
    )
    report.update({
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_runtime_playback_mrq_probe",
        "render_budget": render_budget(state, output_files),
        "commandline_job": {
            "executor_class": "AmaraToonS31RuntimePlaybackMRQExecutor",
            "map": map_path,
            "sequence": sequence_path,
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s31_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "single_mrq_job": True,
            "frame_range": {"start": 0, "end": 3},
            "error": error or state.get("error"),
        },
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": output_files,
        },
        "playback_analysis": playback,
        "summary": {
            "highest_evidence_level": evidence,
            "frames_rendered": len(output_files),
            "mrq_frames_rendered": len(output_files),
            "output_hash_count": len(output_files),
            "unique_output_hash_count": playback["unique_output_hash_count"],
            "visible_card_count": visible_count,
            "runtime_playback_verified": positive,
            "single_mrq_job_verified": bool(state.get("single_mrq_job")) and bool(state.get("executor_finished")),
            "sequencer_animation_verified": False,
            "render_layer_aov_output": False,
            "conclusion": conclusion,
            "boundary": boundary,
            "primary_blocker": blocker,
        },
        "remaining_gates": [
            "Promote verified runtime playback into a true beauty/debug render-layer or AOV gate.",
            "Repeat with Data Channel impact or project-owned visible Niagara when those gates are available.",
        ],
    })
    return report


def write_report(report, root):
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = output_manifest(root)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@unreal.uclass()
class AmaraToonS31RuntimePlaybackMRQExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MoviePipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        setup_report = load_json(output_path())
        if setup_report is None:
            state["error"] = "S31 setup report does not exist."
            ACTIVE_CONTEXT = {"state": state, "setup_report": {}, "root": output_root()}
            write_report(base_report({}, DEFAULT_SEQUENCE, DEFAULT_MAP, output_root(), state, [], state["error"]), output_root())
            self.on_executor_finished_impl()
            return

        sequence_path = cmd_param("LevelSequence", DEFAULT_SEQUENCE)
        map_path = cmd_param("AmaraToonMap", DEFAULT_MAP)
        root = Path(cmd_param("AmaraToonOutputRoot", str(output_root())))
        ACTIVE_CONTEXT = {
            "state": state,
            "setup_report": setup_report,
            "sequence_path": sequence_path,
            "map_path": map_path,
            "root": root,
            "render_started_perf": None,
        }
        try:
            clean_output_root(root)
            self.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=self)
            job = self.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
            job.job_name = "Amara S31 Runtime Playback"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(sequence_path)
            job.map = unreal.SoftObjectPath(map_path)
            config = job.get_configuration()
            output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
            output_setting.output_resolution = unreal.IntPoint(640, 360)
            output_setting.output_directory.set_editor_property("path", str(root).replace("\\", "/"))
            output_setting.file_name_format = "s31_{sequence_name}_{frame_number}"
            output_setting.override_existing_output = True
            output_setting.handle_frame_count = 0
            output_setting.output_frame_step = 1
            output_setting.use_custom_playback_range = True
            output_setting.custom_start_frame = 0
            output_setting.custom_end_frame = 3
            output_setting.flush_disk_writes_per_shot = True
            render_pass = config.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
            if hasattr(render_pass, "disable_multisample_effects"):
                render_pass.disable_multisample_effects = True
            config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
            config.initialize_transient_settings()
            state["settings"] = [
                "MoviePipelineOutputSetting",
                "MoviePipelineDeferredPassBase",
                "MoviePipelineImageSequenceOutput_PNG",
            ]
            state["job_created"] = True
            write_report(base_report(setup_report, sequence_path, map_path, root, state, []), root)
            self.activeMoviePipeline = unreal.new_object(
                self.target_pipeline_class,
                outer=self.get_last_loaded_world(),
                base_type=unreal.MoviePipeline,
            )
            self.activeMoviePipeline.on_movie_pipeline_work_finished_delegate.add_function_unique(
                self,
                "on_movie_pipeline_finished",
            )
            state["render_requested"] = True
            state["render_started_at"] = utc_now()
            ACTIVE_CONTEXT["render_started_perf"] = time.perf_counter()
            self.activeMoviePipeline.initialize(job)
            unreal.log("Amara S31 runtime playback render initialized as a single MRQ job.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            unreal.log_error("Amara S31 command-line MRQ setup failed: " + message)
            write_report(base_report(setup_report, sequence_path, map_path, root, state, [], message), root)
            self.on_executor_finished_impl()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS31RuntimePlaybackMRQExecutor, self).on_begin_frame()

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
        root = context.get("root") or output_root()
        setup_report = context.get("setup_report") or {}
        sequence_path = context.get("sequence_path") or DEFAULT_SEQUENCE
        map_path = context.get("map_path") or DEFAULT_MAP
        files = hash_outputs(root, setup_report)
        if bool(results.success) and len(files) >= 2 and len({item.get("sha256") for item in files}) >= 2:
            state["executor_success"] = True
            state["error"] = None
        else:
            state["executor_success"] = False
            state["error"] = "Command-line MRQ finished but distinct runtime playback outputs were not found."
        report = base_report(setup_report, sequence_path, map_path, root, state, files, state.get("error"))
        write_report(report, root)
        unreal.log("Amara S31 runtime playback MRQ wrote %s with %d output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
