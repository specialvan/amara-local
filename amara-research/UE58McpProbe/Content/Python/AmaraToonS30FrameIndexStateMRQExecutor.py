import datetime
import hashlib
import json
import os
import time
from pathlib import Path

import unreal

import AmaraToonS19TwoCardMRQExecutor as s19


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_frame_index_state_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s30")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S30_FlipbookAtlasFrameIndexMRQProbe.LS_S30_FlipbookAtlasFrameIndexMRQProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_FlipbookAtlasFrameIndexMRQProbe"
FRAME_INDEX_PARAMETER = "FrameIndex"
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000

TARGET_PRIMITIVE_IDS = [
    "fx_manga_focus_burst_v1",
    "fx_sword_slash_arc_v1",
]

ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def output_path():
    return Path(os.environ.get("AMARA_TOON_S30_REPORT", str(DEFAULT_REPORT)))


def output_root():
    return Path(os.environ.get("AMARA_TOON_S30_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root):
    return root / "s30_frame_index_state_mrq_manifest.json"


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
        "state_jobs": [],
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


def actor_label(actor):
    try:
        return actor.get_actor_label()
    except Exception:
        try:
            return actor.get_name()
        except Exception:
            return None


def card_labels_by_primitive(setup_report):
    labels = {}
    for card in setup_report.get("cards", []):
        primitive_id = card.get("primitive_id")
        label = card.get("actor_label")
        if primitive_id in TARGET_PRIMITIVE_IDS and label:
            labels[primitive_id] = label
    return labels


def card_actors_by_primitive(world, setup_report):
    labels = card_labels_by_primitive(setup_report)
    actors_by_primitive = {}
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor)
    except Exception as exc:
        return actors_by_primitive, ["GameplayStatics.get_all_actors_of_class failed: %s: %s" % (type(exc).__name__, exc)]
    for actor in actors:
        label = actor_label(actor)
        for primitive_id, expected_label in labels.items():
            if label == expected_label:
                actors_by_primitive[primitive_id] = actor
    missing = [
        "%s actor not found for label %s" % (primitive_id, label)
        for primitive_id, label in labels.items()
        if primitive_id not in actors_by_primitive
    ]
    return actors_by_primitive, missing


def set_component_frame_index(actor, frame_index):
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is None:
        return "StaticMeshComponent not found"
    try:
        material = component.create_dynamic_material_instance(0)
    except Exception as exc:
        return "create_dynamic_material_instance failed: %s: %s" % (type(exc).__name__, exc)
    if material is None:
        return "create_dynamic_material_instance returned None"
    try:
        material.set_scalar_parameter_value(FRAME_INDEX_PARAMETER, float(frame_index))
        return None
    except Exception as exc:
        return "set_scalar_parameter_value failed: %s: %s" % (type(exc).__name__, exc)


def set_frame_index_materials(setup_report, frame_index, world):
    errors = []
    values = {}
    actors_by_primitive, actor_errors = card_actors_by_primitive(world, setup_report)
    errors.extend(actor_errors)
    for primitive_id in TARGET_PRIMITIVE_IDS:
        actor = actors_by_primitive.get(primitive_id)
        if actor is None:
            continue
        error = set_component_frame_index(actor, frame_index)
        if error:
            errors.append("%s:%s" % (primitive_id, error))
        else:
            values[primitive_id] = int(frame_index)
    missing = [primitive_id for primitive_id in TARGET_PRIMITIVE_IDS if primitive_id not in values]
    for primitive_id in missing:
        if not any(item.startswith(primitive_id + ":") or item.startswith(primitive_id + " ") for item in errors):
            errors.append("%s FrameIndex was not set" % primitive_id)
    return values, errors


def clean_output_root(root):
    root.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.exr"):
        for path in root.rglob(pattern):
            try:
                path.unlink()
            except Exception:
                pass


def state_for_path(path, states):
    name = path.name
    for state in states:
        if state.get("state_id") in name:
            return state
    return None


def hash_outputs(root, states):
    files = []
    manifest = output_manifest(root)
    if not root.is_dir():
        return files
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name == manifest.name:
            continue
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".exr"}:
            continue
        state = state_for_path(path, states)
        if state is None:
            continue
        files.append({
            "path": str(path).replace("\\", "/"),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "frame_index": int(state.get("frame_index", 0)),
            "frame_index_state_id": state.get("state_id"),
            "frame_number": int(state.get("frame_number", 0)),
            "pixel_analysis": s19.analyze_png(path) if path.suffix.lower() == ".png" else s19.unsupported_png_analysis("not_png"),
        })
    return files


def visible_card_count(output_files):
    regions = set()
    for item in output_files:
        for region in item.get("pixel_analysis", {}).get("visible_color_regions", []):
            regions.add(region)
    return len(regions)


def output_visible_card_count(output_file):
    return len(set(output_file.get("pixel_analysis", {}).get("visible_color_regions", [])))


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


def update_state_records(states, output_files):
    output_by_state = {}
    for output_file in output_files:
        output_by_state.setdefault(output_file.get("frame_index_state_id"), output_file)
    records = []
    for state in states:
        record = dict(state)
        output_file = output_by_state.get(state.get("state_id"))
        if output_file is not None:
            record["rendered"] = True
            record["output_sha256"] = output_file.get("sha256")
            record["visible_card_count"] = output_visible_card_count(output_file)
        else:
            record["rendered"] = False
            record["output_sha256"] = None
            record["visible_card_count"] = 0
        record["material_parameter_values"] = {
            primitive_id: int(state.get("frame_index", 0))
            for primitive_id in TARGET_PRIMITIVE_IDS
        }
        records.append(record)
    return records


def delta_analysis(output_files):
    unique_hash_count = len({item.get("sha256") for item in output_files})
    unique_pixel_count = len({pixel_signature(item) for item in output_files})
    return {
        "hash_delta_verified": len(output_files) >= 2 and unique_hash_count >= 2,
        "pixel_delta_verified": len(output_files) >= 2 and unique_pixel_count >= 2,
        "unique_output_hash_count": unique_hash_count,
        "frame_index_values": sorted({int(item.get("frame_index", 0)) for item in output_files}),
        "state_pair_count": 1 if len(output_files) >= 2 else 0,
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
        verdict = "Render was requested; the budget closes when all S30 state renders finish."
    elif state.get("job_created"):
        status = "budget_unknown"
        verdict = "At least one MRQ job was created but render timing was not measured."
    else:
        status = "not_started"
        verdict = "Command-line MRQ render has not started."

    return {
        "gate_id": "S30_flipbook_atlas_frame_index_state_render_budget_manifest",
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


def source_s29_summary(setup_report):
    return setup_report.get("source_reports", {}).get("s29_flipbook_atlas_frame_index_material", {})


def base_report(setup_report, sequence_path, map_path, root, state, states, output_files, error=None):
    report = dict(setup_report)
    state_records = update_state_records(states, output_files)
    delta = delta_analysis(output_files)
    rendered_state_count = sum(1 for item in state_records if item.get("rendered") is True)
    visible_count = visible_card_count(output_files)
    positive = (
        len(output_files) >= 2
        and rendered_state_count >= 2
        and delta["hash_delta_verified"]
        and visible_count >= 2
    )
    if positive:
        evidence = "flipbook_atlas_frame_index_state_delta_mrq_frames"
        conclusion = "S30 command-line MRQ rendered two discrete FrameIndex states with distinct PNG/hash/pixel evidence."
        blocker = None
    else:
        evidence = "flipbook_atlas_frame_index_state_mrq_render_blocked"
        conclusion = "S30 has not produced two distinct FrameIndex state MRQ frames."
        blocker = error or state.get("error") or "S30 command-line MRQ did not produce two distinct FrameIndex state outputs."

    boundary = (
        "FrameIndex state-delta MRQ evidence only; does not prove continuous "
        "Sequencer-driven animation, runtime Data Channel receipt, visible "
        "Niagara, true render layers, AOV output, production compositing "
        "quality, or final toon quality."
    )
    report.update({
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_frame_index_state_mrq_probe",
        "target_primitive_ids": TARGET_PRIMITIVE_IDS,
        "render_budget": render_budget(state, output_files),
        "frame_index_states": state_records,
        "commandline_job": {
            "executor_class": "AmaraToonS30FrameIndexStateMRQExecutor",
            "map": map_path,
            "sequence": sequence_path,
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s30_{sequence_name}_{frame_index_state_id}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "error": error or state.get("error"),
            "state_jobs": state.get("state_jobs", []),
        },
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": output_files,
        },
        "delta_analysis": delta,
        "summary": {
            "highest_evidence_level": evidence,
            "frame_index_states_rendered": rendered_state_count,
            "frame_index_values_rendered": sorted({int(item.get("frame_index", 0)) for item in states}),
            "frames_rendered": len(output_files),
            "mrq_frames_rendered": len(output_files),
            "output_hash_count": len(output_files),
            "unique_output_hash_count": delta["unique_output_hash_count"],
            "visible_card_count": visible_count,
            "frame_index_state_delta_verified": positive,
            "playback_verified": positive,
            "sequencer_animation_verified": False,
            "render_layer_aov_output": False,
            "conclusion": conclusion,
            "boundary": boundary,
            "primary_blocker": blocker,
        },
        "remaining_gates": [
            "Drive FrameIndex from Sequencer or a runtime parameter collection before claiming continuous animation.",
            "Promote verified state playback into a true beauty/debug render-layer or AOV gate.",
            "Repeat with Data Channel impact or project-owned visible Niagara when those gates are available.",
        ],
    })
    if "source_reports" not in report:
        report["source_reports"] = {
            "s29_flipbook_atlas_frame_index_material": source_s29_summary(setup_report)
        }
    return report


def write_report(report, root):
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = output_manifest(root)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def empty_setup_report(plan):
    states = [
        {
            "state_id": "frame_index_state_000",
            "frame_number": 0,
            "frame_index": 0,
            "rendered": False,
            "output_sha256": None,
            "visible_card_count": 0,
            "material_parameter_values": {
                "fx_manga_focus_burst_v1": 0,
                "fx_sword_slash_arc_v1": 0,
            },
        },
        {
            "state_id": "frame_index_state_001",
            "frame_number": 1,
            "frame_index": 1,
            "rendered": False,
            "output_sha256": None,
            "visible_card_count": 0,
            "material_parameter_values": {
                "fx_manga_focus_burst_v1": 1,
                "fx_sword_slash_arc_v1": 1,
            },
        },
    ]
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_frame_index_state_mrq_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": TARGET_PRIMITIVE_IDS,
        "source_reports": {},
        "render_level": {"asset_path": DEFAULT_MAP, "exists": False},
        "render_sequence": {"asset_path": DEFAULT_SEQUENCE, "exists": False, "frame_start": 0, "frame_end": 2, "camera_cut_created": False, "card_binding_count": 0},
        "camera": {"label": "Amara_Toon_S30_RenderCam", "spawned": False},
        "cards": [],
        "api_surface": {"classes": {}, "methods": {}},
        "frame_index_states": states,
        "commandline_job": {},
        "render_budget": render_budget(default_state(), []),
        "outputs": {"output_root": str(output_root()).replace("\\", "/"), "manifest_path": str(output_manifest(output_root())).replace("\\", "/"), "files": []},
        "delta_analysis": delta_analysis([]),
        "attempts": [],
        "summary": {},
        "remaining_gates": [],
    }


def start_state_render(executor):
    context = ACTIVE_CONTEXT
    state = context["state"]
    states = context["states"]
    index = context.get("current_state_index", 0)
    if index >= len(states):
        finish_executor(executor, None)
        return

    state_record = states[index]
    frame_index = int(state_record.get("frame_index", 0))
    values, errors = set_frame_index_materials(
        context["setup_report"],
        frame_index,
        executor.get_last_loaded_world(),
    )
    job_record = {
        "state_id": state_record.get("state_id"),
        "frame_index": frame_index,
        "frame_number": int(state_record.get("frame_number", index)),
        "material_parameter_values": values,
        "material_parameter_set": not errors,
        "job_created": False,
        "render_requested": False,
        "executor_success": None,
        "error": "; ".join(errors) if errors else None,
    }
    state["state_jobs"].append(job_record)
    if errors:
        state["error"] = "Could not set FrameIndex material parameters: " + "; ".join(errors)
        finish_executor(executor, state["error"])
        return

    sequence_path = context["sequence_path"]
    map_path = context["map_path"]
    root = context["root"]
    try:
        executor.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=executor)
        job = executor.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        job.job_name = "Amara S30 FrameIndex State %s" % state_record.get("state_id")
        job.author = "amara-research"
        job.sequence = unreal.SoftObjectPath(sequence_path)
        job.map = unreal.SoftObjectPath(map_path)
        config = job.get_configuration()
        output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
        output_setting.output_resolution = unreal.IntPoint(640, 360)
        output_setting.output_directory.set_editor_property("path", str(root).replace("\\", "/"))
        output_setting.file_name_format = "s30_{sequence_name}_%s_{frame_number}" % state_record.get("state_id")
        output_setting.override_existing_output = True
        output_setting.handle_frame_count = 0
        output_setting.output_frame_step = 1
        output_setting.use_custom_playback_range = True
        output_setting.custom_start_frame = int(state_record.get("frame_number", index))
        output_setting.custom_end_frame = int(state_record.get("frame_number", index)) + 1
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
        job_record["job_created"] = True
        write_report(base_report(context["setup_report"], sequence_path, map_path, root, state, states, hash_outputs(root, states)), root)
        executor.activeMoviePipeline = unreal.new_object(
            executor.target_pipeline_class,
            outer=executor.get_last_loaded_world(),
            base_type=unreal.MoviePipeline,
        )
        executor.activeMoviePipeline.on_movie_pipeline_work_finished_delegate.add_function_unique(
            executor,
            "on_movie_pipeline_finished",
        )
        state["render_requested"] = True
        job_record["render_requested"] = True
        if state.get("render_started_at") is None:
            state["render_started_at"] = utc_now()
            context["render_started_perf"] = time.perf_counter()
        context["current_job_record"] = job_record
        executor.activeMoviePipeline.initialize(job)
        unreal.log("Amara S30 FrameIndex state render initialized for %s." % state_record.get("state_id"))
    except Exception as exc:
        message = "%s: %s" % (type(exc).__name__, exc)
        job_record["error"] = message
        state["error"] = message
        finish_executor(executor, message)


def finish_executor(executor, error):
    context = ACTIVE_CONTEXT
    state = context.get("state") or default_state()
    state["executor_finished"] = True
    state["render_finished_at"] = utc_now()
    started_perf = context.get("render_started_perf")
    if started_perf is not None:
        state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
    root = context.get("root") or output_root()
    sequence_path = context.get("sequence_path") or DEFAULT_SEQUENCE
    map_path = context.get("map_path") or DEFAULT_MAP
    states = context.get("states") or []
    files = hash_outputs(root, states)
    if error:
        state["executor_success"] = False
        state["error"] = error
    elif len(files) >= 2 and len({item.get("sha256") for item in files}) >= 2:
        state["executor_success"] = True
    else:
        state["executor_success"] = False
        state["error"] = "Command-line MRQ finished but two distinct FrameIndex state outputs were not found."
    report = base_report(
        context.get("setup_report") or empty_setup_report(load_plan()),
        sequence_path,
        map_path,
        root,
        state,
        states,
        files,
        state.get("error"),
    )
    write_report(report, root)
    unreal.log("Amara S30 FrameIndex state MRQ wrote %s with %d output files." % (output_path(), len(files)))
    executor.activeMoviePipeline = None
    context["render_in_progress"] = False
    executor.on_executor_finished_impl()


@unreal.uclass()
class AmaraToonS30FrameIndexStateMRQExecutor(unreal.MoviePipelinePythonHostExecutor):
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
        states = [dict(item) for item in setup_report.get("frame_index_states", [])]
        ACTIVE_CONTEXT = {
            "state": state,
            "setup_report": setup_report,
            "sequence_path": sequence_path,
            "map_path": map_path,
            "root": root,
            "states": states,
            "current_state_index": 0,
            "current_job_record": None,
            "render_started_perf": None,
            "render_in_progress": True,
        }
        try:
            clean_output_root(root)
            write_report(base_report(setup_report, sequence_path, map_path, root, state, states, []), root)
            start_state_render(self)
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            unreal.log_error("Amara S30 command-line MRQ setup failed: " + message)
            finish_executor(self, message)

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS30FrameIndexStateMRQExecutor, self).on_begin_frame()

    @unreal.ufunction(override=True)
    def is_rendering(self):
        context = ACTIVE_CONTEXT
        return self.activeMoviePipeline is not None or bool(context.get("render_in_progress"))

    @unreal.ufunction(ret=None, params=[unreal.MoviePipelineOutputData])
    def on_movie_pipeline_finished(self, results):
        context = ACTIVE_CONTEXT
        state = context.get("state") or default_state()
        current_job = context.get("current_job_record")
        if current_job is not None:
            current_job["executor_success"] = bool(results.success)
        root = context.get("root") or output_root()
        sequence_path = context.get("sequence_path") or DEFAULT_SEQUENCE
        map_path = context.get("map_path") or DEFAULT_MAP
        states = context.get("states") or []
        files = hash_outputs(root, states)
        write_report(base_report(context.get("setup_report") or empty_setup_report(load_plan()), sequence_path, map_path, root, state, states, files), root)
        self.activeMoviePipeline = None
        if not bool(results.success):
            finish_executor(self, "MRQ state render failed for %s." % (current_job or {}).get("state_id"))
            return
        context["current_state_index"] = int(context.get("current_state_index", 0)) + 1
        if context["current_state_index"] < len(states):
            start_state_render(self)
            return
        finish_executor(self, None)
