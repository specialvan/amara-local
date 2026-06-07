import datetime
import hashlib
import json
import os
import time
from pathlib import Path

import unreal

import AmaraToonS19TwoCardMRQExecutor as s19


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_card_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s28")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S28_FlipbookAtlasCardMRQProbe.LS_S28_FlipbookAtlasCardMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasCardMRQProbe"
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000

ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def output_path():
    return Path(os.environ.get("AMARA_TOON_S28_REPORT", str(DEFAULT_REPORT)))


def output_root():
    return Path(os.environ.get("AMARA_TOON_S28_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root):
    return root / "s28_flipbook_atlas_card_render_manifest.json"


def load_json(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_plan():
    path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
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
        "settings": [],
        "error": None,
    }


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


def hash_outputs(root):
    files = []
    manifest = output_manifest(root)
    if not root.is_dir():
        return files
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name == manifest.name:
            continue
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".exr"}:
            continue
        files.append({
            "path": str(path).replace("\\", "/"),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "pixel_analysis": s19.analyze_png(path) if path.suffix.lower() == ".png" else s19.unsupported_png_analysis("not_png"),
        })
    return files


def visible_card_count(output_files):
    regions = set()
    for item in output_files:
        for region in item.get("pixel_analysis", {}).get("visible_color_regions", []):
            regions.add(region)
    return len(regions)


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
        verdict = "Render was requested; the budget closes when MoviePipeline finish callback writes output hashes."
    elif state.get("job_created"):
        status = "budget_unknown"
        verdict = "MRQ job was created but render timing was not measured."
    else:
        status = "not_started"
        verdict = "Command-line MRQ render has not started."

    return {
        "gate_id": "S28_flipbook_atlas_card_render_budget_manifest",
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
    visible_count = visible_card_count(output_files)
    applied_count = sum(1 for card in report.get("cards", []) if card.get("material_applied_to_card"))
    if output_files and visible_count >= 2:
        evidence = "flipbook_atlas_card_nonblack_render_frame"
        conclusion = "S28 command-line MRQ rendered both static atlas-backed 2D cards and recorded PNG/hash/pixel evidence."
        blocker = None
    elif output_files:
        evidence = "flipbook_atlas_card_render_hashes"
        conclusion = "S28 command-line MRQ produced output hashes, but not all expected atlas-card color regions were detected."
        blocker = "Rendered output did not verify both focus-burst and sword-slash atlas card color regions."
    elif state.get("render_requested"):
        evidence = "flipbook_atlas_card_render_requested"
        conclusion = "S28 command-line MRQ initialized an atlas-card render job but no output was available when the report was written."
        blocker = error or "The S28 command-line executor did not produce discoverable output files."
    elif applied_count >= 2:
        evidence = "flipbook_atlas_card_setup_bound"
        conclusion = "S28 applied atlas-backed material instances to both cards, but command-line MRQ render has not produced output evidence."
        blocker = error or "S28 command-line MRQ render has not run or completed."
    else:
        evidence = "flipbook_atlas_card_render_setup_failed"
        conclusion = "S28 could not fully prepare atlas-backed card render evidence."
        blocker = error or state.get("error") or "S28 atlas-card setup did not complete."

    report.update({
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_card_mrq_probe",
        "commandline_job": {
            "executor_class": "AmaraToonS28FlipbookAtlasCardMRQExecutor",
            "map": map_path,
            "sequence": sequence_path,
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s28_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "error": error or state.get("error"),
        },
        "render_budget": render_budget(state, output_files),
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": output_files,
        },
        "summary": {
            "highest_evidence_level": evidence,
            "card_count": len(report.get("cards", [])),
            "atlas_backed_card_count": applied_count,
            "visible_card_count": visible_count,
            "frames_rendered": len(output_files),
            "mrq_frames_rendered": len(output_files),
            "output_hash_count": len(output_files),
            "materials_applied_to_cards": applied_count,
            "playback_verified": False,
            "frame_index_driven": False,
            "conclusion": conclusion,
            "boundary": "Static atlas-backed 2D card MRQ evidence only; does not prove flipbook playback, frame-index animation, runtime Data Channel receipt, visible Niagara, true render layers, AOV output, production compositing quality, or final toon quality.",
            "primary_blocker": blocker,
        },
        "remaining_gates": [
            "Drive atlas frame index over time and verify flipbook playback.",
            "Add true beauty/debug render-layer or AOV output before claiming production compositing.",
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


def empty_setup_report(plan):
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_card_mrq_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {},
        "render_level": {"asset_path": DEFAULT_MAP, "exists": False},
        "render_sequence": {"asset_path": DEFAULT_SEQUENCE, "exists": False, "camera_cut_created": False, "card_binding_count": 0},
        "camera": {"label": "Amara_Toon_S28_RenderCam", "spawned": False},
        "cards": [],
        "api_surface": {"classes": {}, "methods": {}},
        "commandline_job": {},
        "render_budget": render_budget(default_state(), []),
        "outputs": {"output_root": str(output_root()).replace("\\", "/"), "manifest_path": str(output_manifest(output_root())).replace("\\", "/"), "files": []},
        "attempts": [],
        "summary": {},
        "remaining_gates": [],
    }


@unreal.uclass()
class AmaraToonS28FlipbookAtlasCardMRQExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MoviePipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        plan = load_plan()
        setup_report = load_json(output_path()) or empty_setup_report(plan)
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
            job.job_name = "Amara S28 Static Flipbook Atlas Two-Card FX"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(sequence_path)
            job.map = unreal.SoftObjectPath(map_path)
            config = job.get_configuration()
            output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
            output_setting.output_resolution = unreal.IntPoint(640, 360)
            output_setting.output_directory.set_editor_property("path", str(root).replace("\\", "/"))
            output_setting.file_name_format = "s28_{sequence_name}_{frame_number}"
            output_setting.override_existing_output = True
            output_setting.handle_frame_count = 0
            output_setting.output_frame_step = 1
            output_setting.use_custom_playback_range = True
            output_setting.custom_start_frame = 0
            output_setting.custom_end_frame = 1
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
            write_report(base_report(setup_report, sequence_path, map_path, root, state, hash_outputs(root)), root)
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
            unreal.log("Amara S28 atlas-card command-line MRQ initialized.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            if state.get("render_started_at") and state.get("render_elapsed_seconds") is None:
                state["render_finished_at"] = utc_now()
                started_perf = ACTIVE_CONTEXT.get("render_started_perf")
                if started_perf is not None:
                    state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
            unreal.log_error("Amara S28 command-line MRQ setup failed: " + message)
            write_report(base_report(setup_report, sequence_path, map_path, root, state, hash_outputs(root), message), root)
            self.on_executor_errored()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS28FlipbookAtlasCardMRQExecutor, self).on_begin_frame()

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
        sequence_path = context.get("sequence_path") or DEFAULT_SEQUENCE
        map_path = context.get("map_path") or DEFAULT_MAP
        files = hash_outputs(root)
        report = base_report(
            context.get("setup_report") or empty_setup_report(load_plan()),
            sequence_path,
            map_path,
            root,
            state,
            files,
            None if files else "Command-line MRQ finished but no output files were found.",
        )
        write_report(report, root)
        unreal.log("Amara S28 atlas-card command-line MRQ wrote %s with %d output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
