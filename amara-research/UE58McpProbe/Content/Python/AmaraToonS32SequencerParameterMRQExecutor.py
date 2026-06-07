import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path

import unreal

import AmaraToonS19TwoCardMRQExecutor as s19


DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_sequencer_parameter_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s32")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S32_FlipbookAtlasSequencerParameterMRQProbe.LS_S32_FlipbookAtlasSequencerParameterMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasSequencerParameterMRQProbe"
FRAME_NUMBER_RE = re.compile(r"_(\d{4,})$")
FRAME_INDEX_SOURCE = "sequencer_material_parameter_track"
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000


ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def output_path():
    return Path(os.environ.get("AMARA_TOON_S32_REPORT", str(DEFAULT_REPORT)))


def output_root():
    return Path(os.environ.get("AMARA_TOON_S32_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root):
    return root / "s32_sequencer_parameter_mrq_manifest.json"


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
    values = []
    for track in setup_report.get("sequencer_material_parameter_tracks", []):
        for keyframe in track.get("keyframes", []):
            if int(keyframe.get("frame_number", -1)) == int(frame_number):
                value = keyframe.get("value")
                if isinstance(value, (int, float)):
                    values.append(int(value))
    if values:
        return values[0]
    return int(frame_number)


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


def material_keyframes_verified(setup_report):
    sequence = setup_report.get("render_sequence", {})
    if sequence.get("frame_index_keyframes_created") is not True:
        return False
    tracks = setup_report.get("sequencer_material_parameter_tracks", [])
    primitive_ids = {
        track.get("primitive_id")
        for track in tracks
        if track.get("frame_index_keyframes_created") is True
    }
    return primitive_ids == {"fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"}


def sequencer_playback_analysis(setup_report, output_files, state):
    unique_hash_count = len({item.get("sha256") for item in output_files})
    unique_pixel_count = len({pixel_signature(item) for item in output_files})
    return {
        "frame_index_source": FRAME_INDEX_SOURCE,
        "sequence_display_rate": 24,
        "frame_index_values": sorted({int(item.get("frame_index_estimate", 0)) for item in output_files}),
        "hash_delta_verified": len(output_files) >= 2 and unique_hash_count >= 2,
        "pixel_delta_verified": len(output_files) >= 2 and unique_pixel_count >= 2,
        "material_parameter_keyframes_verified": material_keyframes_verified(setup_report),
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
        verdict = "Render was requested; the budget closes when S32 Sequencer parameter MRQ finishes."
    elif state.get("job_created"):
        status = "budget_unknown"
        verdict = "One MRQ job was created but render timing was not measured."
    else:
        status = "not_started"
        verdict = "Command-line MRQ render has not started."

    return {
        "gate_id": "S32_flipbook_atlas_sequencer_parameter_render_budget_manifest",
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
    playback = sequencer_playback_analysis(setup_report, output_files, state)
    visible_count = visible_card_count(output_files)
    positive = (
        len(output_files) >= 2
        and playback["hash_delta_verified"]
        and len(set(playback["frame_index_values"])) >= 2
        and visible_count >= 2
        and playback["material_parameter_keyframes_verified"]
        and bool(state.get("single_mrq_job"))
    )
    if positive:
        evidence = "flipbook_atlas_sequencer_parameter_mrq_frames"
        conclusion = "S32 command-line MRQ rendered Sequencer-keyed FrameIndex atlas playback frames in one job."
        blocker = None
    else:
        evidence = "flipbook_atlas_sequencer_parameter_mrq_render_blocked"
        conclusion = "S32 has not produced Sequencer-keyed material parameter MRQ frame evidence."
        blocker = error or state.get("error") or "S32 command-line MRQ did not produce distinct Sequencer-keyed outputs."

    boundary = (
        "Sequencer-driven material parameter MRQ evidence only; does not prove "
        "runtime Data Channel receipt, visible Niagara, true render layers, "
        "AOV output, production compositing quality, or final toon quality."
    )
    report.update({
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_sequencer_parameter_mrq_probe",
        "render_budget": render_budget(state, output_files),
        "commandline_job": {
            "executor_class": "AmaraToonS32SequencerParameterMRQExecutor",
            "map": map_path,
            "sequence": sequence_path,
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s32_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "single_mrq_job": True,
            "frame_range": {"start": 0, "end": 2},
            "error": error or state.get("error"),
        },
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": output_files,
        },
        "sequencer_playback_analysis": playback,
        "summary": {
            "highest_evidence_level": evidence,
            "frames_rendered": len(output_files),
            "mrq_frames_rendered": len(output_files),
            "output_hash_count": len(output_files),
            "unique_output_hash_count": playback["unique_output_hash_count"],
            "visible_card_count": visible_count,
            "sequencer_animation_verified": positive,
            "material_parameter_keyframes_verified": playback["material_parameter_keyframes_verified"],
            "single_mrq_job_verified": bool(state.get("single_mrq_job")) and bool(state.get("executor_finished")),
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "render_layer_aov_output": False,
            "final_toon_quality_verified": False,
            "conclusion": conclusion,
            "boundary": boundary,
            "primary_blocker": blocker,
        },
        "remaining_gates": [
            "Promote verified Sequencer material-parameter playback into a true beauty/debug render-layer or AOV gate.",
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
class AmaraToonS32SequencerParameterMRQExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MoviePipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        setup_report = load_json(output_path())
        if setup_report is None:
            state["error"] = "S32 setup report does not exist."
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
            job.job_name = "Amara S32 Sequencer Parameter"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(sequence_path)
            job.map = unreal.SoftObjectPath(map_path)
            config = job.get_configuration()
            output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
            output_setting.output_resolution = unreal.IntPoint(640, 360)
            output_setting.output_directory.set_editor_property("path", str(root).replace("\\", "/"))
            output_setting.file_name_format = "s32_{sequence_name}_{frame_number}"
            output_setting.override_existing_output = True
            output_setting.handle_frame_count = 0
            output_setting.output_frame_step = 1
            output_setting.use_custom_playback_range = True
            output_setting.custom_start_frame = 0
            output_setting.custom_end_frame = 2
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
            unreal.log("Amara S32 Sequencer parameter render initialized as a single MRQ job.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            unreal.log_error("Amara S32 command-line MRQ setup failed: " + message)
            write_report(base_report(setup_report, sequence_path, map_path, root, state, [], message), root)
            self.on_executor_finished_impl()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS32SequencerParameterMRQExecutor, self).on_begin_frame()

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
        frame_values = {item.get("frame_index_estimate") for item in files}
        if bool(results.success) and len(files) >= 2 and len({item.get("sha256") for item in files}) >= 2 and len(frame_values) >= 2:
            state["executor_success"] = True
            state["error"] = None
        else:
            state["executor_success"] = False
            state["error"] = "Command-line MRQ finished but distinct Sequencer-keyed outputs were not found."
        report = base_report(setup_report, sequence_path, map_path, root, state, files, state.get("error"))
        write_report(report, root)
        unreal.log("Amara S32 Sequencer parameter MRQ wrote %s with %d output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
