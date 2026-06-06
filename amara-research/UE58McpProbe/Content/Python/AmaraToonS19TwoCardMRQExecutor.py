import datetime
import hashlib
import json
import os
import struct
import time
import zlib
from pathlib import Path

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_two_card_fx_library.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s19")
DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S19_TwoCardFXLibraryProbe.LS_S19_TwoCardFXLibraryProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_TwoCardFXLibraryProbe"

CARD_LABELS = {
    "focus_burst_card": "Amara_Toon_S19_FocusBurst_Card",
    "sword_slash_card": "Amara_Toon_S19_SwordSlash_Card",
}
CAMERA_LABEL = "Amara_Toon_S19_RenderCam"
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000

ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def output_path():
    return Path(os.environ.get("AMARA_TOON_S19_REPORT", str(DEFAULT_REPORT)))


def output_root():
    return Path(os.environ.get("AMARA_TOON_S19_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root):
    return root / "s19_two_card_render_manifest.json"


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


def paeth_predictor(left, up, upper_left):
    predictor = left + up - upper_left
    pa = abs(predictor - left)
    pb = abs(predictor - up)
    pc = abs(predictor - upper_left)
    if pa <= pb and pa <= pc:
        return left
    if pb <= pc:
        return up
    return upper_left


def unsupported_png_analysis(reason):
    return {
        "decode_status": "unsupported",
        "width": None,
        "height": None,
        "pixel_count": 0,
        "non_black_pixels": 0,
        "unique_color_count": 0,
        "visual_evidence_level": "pixel_analysis_unavailable",
        "color_region_counts": {
            "cyan_focus": 0,
            "magenta_slash": 0,
            "other_nonblack": 0,
        },
        "visible_color_regions": [],
        "reason": reason,
    }


def classify_color(red, green, blue):
    if red < 90 and green > 120 and blue > 140:
        return "cyan_focus"
    if red > 120 and green < 130 and blue > 80:
        return "magenta_slash"
    if red != 0 or green != 0 or blue != 0:
        return "other_nonblack"
    return None


def analyze_png(path):
    try:
        data = path.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return unsupported_png_analysis("not_png")
        offset = 8
        width = None
        height = None
        bit_depth = None
        color_type = None
        interlace = None
        compressed = bytearray()
        while offset + 8 <= len(data):
            length = struct.unpack(">I", data[offset:offset + 4])[0]
            chunk_type = data[offset + 4:offset + 8]
            chunk_data = data[offset + 8:offset + 8 + length]
            offset += 12 + length
            if chunk_type == b"IHDR":
                width, height, bit_depth, color_type, _compression, _filter, interlace = struct.unpack(">IIBBBBB", chunk_data)
            elif chunk_type == b"IDAT":
                compressed.extend(chunk_data)
            elif chunk_type == b"IEND":
                break
        if width is None or height is None:
            return unsupported_png_analysis("missing_ihdr")
        if bit_depth != 8 or color_type not in {2, 6} or interlace != 0:
            return unsupported_png_analysis("unsupported_png_format")
        channels = 4 if color_type == 6 else 3
        stride = width * channels
        raw = zlib.decompress(bytes(compressed))
        previous = bytearray(stride)
        cursor = 0
        unique_colors = set()
        non_black = 0
        region_counts = {
            "cyan_focus": 0,
            "magenta_slash": 0,
            "other_nonblack": 0,
        }
        for _row_index in range(height):
            filter_type = raw[cursor]
            cursor += 1
            row = bytearray(raw[cursor:cursor + stride])
            cursor += stride
            for i in range(stride):
                left = row[i - channels] if i >= channels else 0
                up = previous[i]
                upper_left = previous[i - channels] if i >= channels else 0
                if filter_type == 1:
                    row[i] = (row[i] + left) & 0xFF
                elif filter_type == 2:
                    row[i] = (row[i] + up) & 0xFF
                elif filter_type == 3:
                    row[i] = (row[i] + ((left + up) // 2)) & 0xFF
                elif filter_type == 4:
                    row[i] = (row[i] + paeth_predictor(left, up, upper_left)) & 0xFF
                elif filter_type != 0:
                    return unsupported_png_analysis("unsupported_png_filter")
            for x in range(0, stride, channels):
                red = row[x]
                green = row[x + 1]
                blue = row[x + 2]
                unique_colors.add((red << 16) | (green << 8) | blue)
                region = classify_color(red, green, blue)
                if region:
                    non_black += 1
                    region_counts[region] += 1
            previous = row
        visible_regions = [
            region
            for region in ("cyan_focus", "magenta_slash")
            if region_counts[region] >= 100
        ]
        return {
            "decode_status": "decoded",
            "width": width,
            "height": height,
            "pixel_count": width * height,
            "non_black_pixels": non_black,
            "unique_color_count": len(unique_colors),
            "visual_evidence_level": "nonblack_render_frame" if non_black > 0 else "black_frame_hash_only",
            "color_region_counts": region_counts,
            "visible_color_regions": visible_regions,
            "reason": None,
        }
    except Exception as exc:
        return unsupported_png_analysis("%s: %s" % (type(exc).__name__, exc))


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
            "pixel_analysis": analyze_png(path) if path.suffix.lower() == ".png" else unsupported_png_analysis("not_png"),
        })
    return files


def path_name(obj):
    if obj is None:
        return None
    try:
        return str(obj.get_path_name())
    except Exception:
        return str(obj)


def object_name(obj):
    if obj is None:
        return None
    try:
        return str(obj.get_name())
    except Exception:
        return None


def class_name(obj):
    if obj is None:
        return None
    try:
        return str(obj.get_class().get_name())
    except Exception:
        return type(obj).__name__


def actor_label(actor):
    try:
        return str(actor.get_actor_label())
    except Exception:
        return object_name(actor)


def vector_value(value, fields):
    result = {}
    for field in fields:
        try:
            result[field] = float(getattr(value, field))
        except Exception:
            result[field] = None
    return result


def component_diagnostics(actor):
    try:
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
    except Exception:
        component = None
    if component is None:
        return None
    try:
        mesh = component.get_static_mesh()
    except Exception:
        mesh = None
    materials = []
    for index in range(4):
        try:
            material = component.get_material(index)
        except Exception:
            material = None
        if material is not None:
            materials.append({
                "slot": index,
                "name": object_name(material),
                "path": path_name(material),
                "class": class_name(material),
            })
    return {
        "component_name": object_name(component),
        "component_path": path_name(component),
        "mesh_name": object_name(mesh),
        "mesh_path": path_name(mesh),
        "materials": materials,
    }


def collect_world_actors(world, errors):
    actors = []
    try:
        for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            actors.append(actor)
    except Exception as exc:
        errors.append("gameplay_actor_scan_failed:%s: %s" % (type(exc).__name__, exc))
    return actors


def runtime_world_diagnostics(world, sequence_path, map_path):
    errors = []
    if world is None:
        return {
            "world_name": None,
            "world_path": None,
            "sequence": sequence_path,
            "map": map_path,
            "actor_count": 0,
            "card_actor_count": 0,
            "camera_found": False,
            "interesting_actors": [],
            "errors": ["last_loaded_world_unavailable"],
        }
    actors = collect_world_actors(world, errors)
    interesting = []
    card_count = 0
    camera_found = False
    labels = set(CARD_LABELS.values()) | {CAMERA_LABEL}
    for actor in actors:
        label = actor_label(actor)
        if label not in labels:
            continue
        is_card = label in set(CARD_LABELS.values())
        card_count += 1 if is_card else 0
        camera_found = camera_found or label == CAMERA_LABEL
        interesting.append({
            "name": object_name(actor),
            "label": label,
            "path": path_name(actor),
            "class": class_name(actor),
            "location": vector_value(actor.get_actor_location(), ["x", "y", "z"]),
            "rotation": vector_value(actor.get_actor_rotation(), ["pitch", "yaw", "roll"]),
            "scale": vector_value(actor.get_actor_scale3d(), ["x", "y", "z"]),
            "static_mesh_component": component_diagnostics(actor),
        })
    return {
        "world_name": object_name(world),
        "world_path": path_name(world),
        "sequence": sequence_path,
        "map": map_path,
        "actor_count": len(actors),
        "card_actor_count": card_count,
        "camera_found": camera_found,
        "interesting_actors": interesting,
        "errors": errors,
    }


def empty_setup_report(plan):
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "two_card_fx_library_probe",
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_ids": ["fx_manga_focus_burst_v1", "fx_sword_slash_arc_v1"],
        "source_reports": {},
        "render_level": {"asset_path": DEFAULT_MAP, "exists": False, "status": "missing_setup"},
        "render_sequence": {"asset_path": DEFAULT_SEQUENCE, "exists": False, "camera_cut_created": False, "card_binding_count": 0},
        "camera": {"label": CAMERA_LABEL, "spawned": False},
        "cards": [],
        "api_surface": {},
        "commandline_job": {},
        "render_budget": render_budget(default_state(), []),
        "outputs": {"output_root": str(output_root()).replace("\\", "/"), "manifest_path": str(output_manifest(output_root())).replace("\\", "/"), "files": []},
        "attempts": [],
        "summary": {},
        "remaining_gates": [],
    }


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
        "gate_id": "S20_render_budget_manifest",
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


def base_report(setup_report, sequence_path, map_path, root, state, output_files, runtime_diagnostics=None, error=None):
    report = dict(setup_report)
    visible_count = visible_card_count(output_files)
    if output_files and visible_count >= 2:
        evidence = "two_card_nonblack_render_frame"
        conclusion = "S19 command-line MRQ rendered both project-owned debug 2D cards and recorded PNG/hash/pixel evidence."
        blocker = None
    elif output_files:
        evidence = "two_card_render_hashes"
        conclusion = "S19 command-line MRQ produced output hashes, but not all expected card color regions were detected."
        blocker = "Rendered output did not verify both focus-burst and sword-slash card color regions."
    elif state.get("render_requested"):
        evidence = "two_card_render_requested"
        conclusion = "S19 command-line MRQ initialized a two-card render job but no output was available when the report was written."
        blocker = error or "The S19 command-line executor did not produce discoverable output files."
    else:
        evidence = "two_card_render_setup_failed"
        conclusion = "S19 command-line MRQ setup failed before requesting a two-card render."
        blocker = error or state.get("error") or "S19 MoviePipeline setup did not complete."
    report.update({
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "two_card_fx_library_probe",
        "command_line": unreal.SystemLibrary.get_command_line(),
        "runtime_diagnostics": runtime_diagnostics or {
            "before_initialize": runtime_world_diagnostics(None, sequence_path, map_path),
            "after_finish": None,
        },
        "commandline_job": {
            "executor_class": "AmaraToonS19TwoCardMRQExecutor",
            "map": map_path,
            "sequence": sequence_path,
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s19_{sequence_name}_{frame_number}",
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
            "cards_ready": sum(1 for card in report.get("cards", []) if card.get("actor", {}).get("spawned") and card.get("sequence_binding", {}).get("binding_created")),
            "visible_card_count": visible_count,
            "render_job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "output_file_count": len(output_files),
            "output_hash_count": len(output_files),
            "frames_rendered": len(output_files),
            "conclusion": conclusion,
            "boundary": "This probe concerns project-owned debug 2D card FX and command-line MRQ visibility. It does not prove final toon art, Odyssey parity, commercial asset clearance, project-owned Niagara visibility, Sim Cache playback, Data Channel payloads, or final-frame production readiness.",
            "primary_blocker": blocker,
        },
        "remaining_gates": [
            "Replace debug flat materials with project-owned texture/flipbook art.",
            "Add beauty/debug render-layer separation before claiming production quality.",
            "After S18, bind impact payloads to the sword slash card timing.",
            "After S11/S15, repeat this render with project-owned visible Niagara included.",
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
class AmaraToonS19TwoCardMRQExecutor(unreal.MoviePipelinePythonHostExecutor):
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
            job.job_name = "Amara S19 Two-Card FX Library"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(sequence_path)
            job.map = unreal.SoftObjectPath(map_path)
            config = job.get_configuration()
            output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
            output_setting.output_resolution = unreal.IntPoint(640, 360)
            output_setting.output_directory.set_editor_property("path", str(root).replace("\\", "/"))
            output_setting.file_name_format = "s19_{sequence_name}_{frame_number}"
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
            runtime_diagnostics = {
                "before_initialize": runtime_world_diagnostics(self.get_last_loaded_world(), sequence_path, map_path),
                "after_finish": None,
            }
            ACTIVE_CONTEXT["runtime_diagnostics"] = runtime_diagnostics
            write_report(base_report(setup_report, sequence_path, map_path, root, state, hash_outputs(root), runtime_diagnostics), root)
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
            unreal.log("Amara S19 two-card command-line MRQ initialized.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            if state.get("render_started_at") and state.get("render_elapsed_seconds") is None:
                state["render_finished_at"] = utc_now()
                started_perf = ACTIVE_CONTEXT.get("render_started_perf")
                if started_perf is not None:
                    state["render_elapsed_seconds"] = round(time.perf_counter() - started_perf, 3)
            unreal.log_error("Amara S19 command-line MRQ setup failed: " + message)
            write_report(base_report(setup_report, sequence_path, map_path, root, state, hash_outputs(root), ACTIVE_CONTEXT.get("runtime_diagnostics"), message), root)
            self.on_executor_errored()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS19TwoCardMRQExecutor, self).on_begin_frame()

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
        runtime_diagnostics = context.get("runtime_diagnostics") or {
            "before_initialize": runtime_world_diagnostics(None, sequence_path, map_path),
            "after_finish": None,
        }
        runtime_diagnostics["after_finish"] = runtime_world_diagnostics(
            self.get_last_loaded_world(),
            sequence_path,
            map_path,
        )
        files = hash_outputs(root)
        report = base_report(
            context.get("setup_report") or empty_setup_report(load_plan()),
            sequence_path,
            map_path,
            root,
            state,
            files,
            runtime_diagnostics,
            None if files else "Command-line MRQ finished but no output files were found.",
        )
        write_report(report, root)
        unreal.log("Amara S19 two-card command-line MRQ wrote %s with %d output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
