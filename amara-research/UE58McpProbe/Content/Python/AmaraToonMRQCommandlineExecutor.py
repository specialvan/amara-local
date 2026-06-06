import datetime
import hashlib
import json
import os
import struct
import zlib
from pathlib import Path

import unreal


DEFAULT_PLAN = Path("D:/workspace/ue5-niagara/amara-research/toon/fixtures/operation_plan.three_shot_vfx.sample.json")
DEFAULT_OUTPUT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrq_commandline_preview_hash.latest.json")
S16_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_mrq_preview_render_hash.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s17")

DEFAULT_SEQUENCE = "/Game/Amara/Toon/Sequencer/LS_S16_ImagePlate2D_RenderProbe.LS_S16_ImagePlate2D_RenderProbe"
DEFAULT_MAP = "/Game/Amara/Toon/Preview/LV_ImagePlate2DFXProbe"
PROXY_ACTOR_LABEL = "Amara_Toon_S16_FocusBurst2D_RenderProxy"
CAMERA_ACTOR_LABEL = "Amara_Toon_S16_RenderCam"

ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def output_path():
    return Path(os.environ.get("AMARA_TOON_S17_REPORT", str(DEFAULT_OUTPUT)))


def output_root():
    return Path(os.environ.get("AMARA_TOON_S17_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root):
    return root / "s17_commandline_render_manifest.json"


def default_state():
    return {
        "job_created": False,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "settings": [],
        "error": None,
    }


def load_json(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_plan():
    path = Path(os.environ.get("AMARA_TOON_OPERATION_PLAN", str(DEFAULT_PLAN)))
    return json.loads(path.read_text(encoding="utf-8"))


def source_report(path):
    data = load_json(path)
    evidence = None
    if data:
        evidence = data.get("summary", {}).get("highest_evidence_level")
    return {
        "path": str(path).replace("\\", "/"),
        "exists": data is not None,
        "evidence_level": evidence,
    }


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
        "reason": reason,
    }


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
                if red != 0 or green != 0 or blue != 0:
                    non_black += 1
            previous = row
        visual = "nonblack_render_frame" if non_black > 0 else "black_frame_hash_only"
        return {
            "decode_status": "decoded",
            "width": width,
            "height": height,
            "pixel_count": width * height,
            "non_black_pixels": non_black,
            "unique_color_count": len(unique_colors),
            "visual_evidence_level": visual,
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
        pixel_analysis = analyze_png(path) if path.suffix.lower() == ".png" else unsupported_png_analysis("not_png")
        files.append({
            "path": str(path).replace("\\", "/"),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "pixel_analysis": pixel_analysis,
        })
    return files


def clean_output_root(root):
    root.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.exr"):
        for path in root.rglob(pattern):
            try:
                path.unlink()
            except Exception:
                pass


def cmd_param(name, default=None):
    try:
        _, _, params = unreal.SystemLibrary.parse_command_line(unreal.SystemLibrary.get_command_line())
        for key, value in params.items():
            if key.lower() == name.lower():
                return value
    except Exception:
        pass
    return default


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


def actor_label(actor):
    if actor is None:
        return None
    try:
        return str(actor.get_actor_label())
    except Exception:
        return object_name(actor)


def class_name(obj):
    if obj is None:
        return None
    try:
        return str(obj.get_class().get_name())
    except Exception:
        return type(obj).__name__


def vector_value(value, fields):
    if value is None:
        return None
    result = {}
    for field in fields:
        try:
            result[field] = float(getattr(value, field))
        except Exception:
            result[field] = None
    return result


def bool_method(obj, method_name):
    try:
        method = getattr(obj, method_name)
        return bool(method())
    except Exception:
        return None


def editor_bool_property(obj, property_name):
    try:
        return bool(obj.get_editor_property(property_name))
    except Exception:
        return None


def s16_render_actor_details():
    data = load_json(S16_REPORT)
    if not data:
        return {
            "exists": False,
            "proxy_actor_path": None,
            "camera_actor_path": None,
            "material_path": None,
            "material_setup_notes": [],
        }
    for attempt in data.get("attempts", []):
        if attempt.get("operation_id") == "mrq_002_setup_render_actors":
            details = attempt.get("details", {})
            return {
                "exists": True,
                "proxy_actor_path": details.get("proxy_actor_path"),
                "camera_actor_path": details.get("camera_actor_path"),
                "material_path": details.get("material_path"),
                "material_setup_notes": details.get("material_setup_notes", []),
            }
    return {
        "exists": True,
        "proxy_actor_path": None,
        "camera_actor_path": None,
        "material_path": None,
        "material_setup_notes": [],
    }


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
        try:
            mesh = component.get_editor_property("static_mesh")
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
        "visible": bool_method(component, "is_visible"),
        "hidden_in_game": editor_bool_property(component, "hidden_in_game"),
        "materials": materials,
    }


def actor_diagnostics(actor, expected):
    path = path_name(actor)
    name = object_name(actor)
    label = actor_label(actor)
    text = "|".join(str(item) for item in (path, name, label)).lower()
    proxy_path = (expected.get("proxy_actor_path") or "").lower()
    camera_path = (expected.get("camera_actor_path") or "").lower()
    return {
        "name": name,
        "label": label,
        "path": path,
        "class": class_name(actor),
        "location": vector_value(actor.get_actor_location(), ["x", "y", "z"]),
        "rotation": vector_value(actor.get_actor_rotation(), ["pitch", "yaw", "roll"]),
        "scale": vector_value(actor.get_actor_scale3d(), ["x", "y", "z"]),
        "hidden": bool_method(actor, "is_hidden"),
        "hidden_in_game": editor_bool_property(actor, "hidden_in_game"),
        "matches_proxy": (
            PROXY_ACTOR_LABEL.lower() in text
            or bool(proxy_path and proxy_path in text)
            or "staticmeshactor_1" in text
        ),
        "matches_camera": (
            CAMERA_ACTOR_LABEL.lower() in text
            or bool(camera_path and camera_path in text)
            or "cinecameraactor_0" in text
        ),
        "static_mesh_component": component_diagnostics(actor),
    }


def collect_world_actors(world, errors):
    actors = []
    seen = set()

    def add_actor(actor):
        if actor is None:
            return
        key = path_name(actor) or str(id(actor))
        if key in seen:
            return
        seen.add(key)
        actors.append(actor)

    try:
        level = world.get_current_level()
        for actor in getattr(level, "actors", []) or []:
            add_actor(actor)
    except Exception as exc:
        errors.append("current_level_actor_scan_failed:%s: %s" % (type(exc).__name__, exc))

    try:
        for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            add_actor(actor)
    except Exception as exc:
        errors.append("gameplay_actor_scan_failed:%s: %s" % (type(exc).__name__, exc))

    return actors


def runtime_world_diagnostics(world, sequence_path, map_path):
    errors = []
    expected = s16_render_actor_details()
    if world is None:
        return {
            "world_name": None,
            "world_path": None,
            "world_class": None,
            "sequence": sequence_path,
            "map": map_path,
            "actor_count": 0,
            "interesting_actor_count": 0,
            "amara_proxy_found": False,
            "amara_camera_found": False,
            "s16_expected": expected,
            "interesting_actors": [],
            "errors": ["last_loaded_world_unavailable"],
        }

    actors = collect_world_actors(world, errors)
    diagnostics = []
    proxy_found = False
    camera_found = False
    for actor in actors:
        item = actor_diagnostics(actor, expected)
        interesting_text = "|".join(str(item.get(key)) for key in ("name", "label", "path", "class")).lower()
        is_interesting = (
            "amara_toon" in interesting_text
            or item["matches_proxy"]
            or item["matches_camera"]
            or item["class"] in {"StaticMeshActor", "CineCameraActor", "CameraActor"}
        )
        proxy_found = proxy_found or bool(item["matches_proxy"])
        camera_found = camera_found or bool(item["matches_camera"])
        if is_interesting:
            diagnostics.append(item)

    return {
        "world_name": object_name(world),
        "world_path": path_name(world),
        "world_class": class_name(world),
        "sequence": sequence_path,
        "map": map_path,
        "actor_count": len(actors),
        "interesting_actor_count": len(diagnostics),
        "amara_proxy_found": proxy_found,
        "amara_camera_found": camera_found,
        "s16_expected": expected,
        "interesting_actors": diagnostics[:80],
        "errors": errors,
    }


def empty_runtime_diagnostics(sequence_path, map_path):
    return {
        "before_initialize": runtime_world_diagnostics(None, sequence_path, map_path),
        "after_finish": None,
    }


def target_operation(plan):
    for item in plan["operations"]:
        if item.get("primitive_id") == "fx_manga_focus_burst_v1":
            return item
    return plan["operations"][0]


def base_report(plan, operation, sequence_path, map_path, root, state, output_files, error=None, runtime_diagnostics=None):
    if output_files:
        evidence = "mrq_commandline_preview_render_hashes"
        all_black = all(
            item.get("pixel_analysis", {}).get("visual_evidence_level") == "black_frame_hash_only"
            for item in output_files
        )
        if all_black:
            conclusion = "S17 command-line MRQ produced preview output files and SHA-256 hashes, but pixel analysis found an all-black frame."
            blocker = "Rendered frame is all black; visible S13 2D FX composition remains unproven."
        else:
            conclusion = "S17 command-line MRQ produced preview output files and recorded SHA-256 hashes."
            blocker = None
    elif state.get("executor_finished"):
        evidence = "mrq_commandline_render_no_output"
        conclusion = "S17 command-line MRQ finished but no image output files were found."
        blocker = error or "Command-line MoviePipeline finished without discoverable PNG/JPG/EXR output files."
    elif state.get("render_requested"):
        evidence = "mrq_commandline_render_requested"
        conclusion = "S17 command-line MRQ initialized a MoviePipeline job but had not finished when this report was written."
        blocker = error or "The command-line executor did not reach the completion callback before the report was written."
    else:
        evidence = "mrq_commandline_render_setup_failed"
        conclusion = "S17 command-line MRQ setup failed before requesting render execution."
        blocker = error or state.get("error") or "MoviePipeline job setup did not complete."
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "mrq_commandline_preview_hash_probe",
        "command_line": unreal.SystemLibrary.get_command_line(),
        "plan_trace_id": plan["trace_id"],
        "styleboard_id": plan["styleboard_id"],
        "target_primitive_id": operation.get("primitive_id"),
        "target_operation_id": operation.get("operation_id"),
        "source_reports": {
            "s16_mrq_preview": source_report(S16_REPORT),
        },
        "runtime_diagnostics": runtime_diagnostics or empty_runtime_diagnostics(sequence_path, map_path),
        "commandline_job": {
            "executor_class": "AmaraToonMRQCommandlineExecutor",
            "map": map_path,
            "sequence": sequence_path,
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s17_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "error": error or state.get("error"),
        },
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": output_files,
        },
        "summary": {
            "highest_evidence_level": evidence,
            "render_job_created": bool(state.get("job_created")),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "output_file_count": len(output_files),
            "output_hash_count": len(output_files),
            "frames_rendered": len(output_files),
            "conclusion": conclusion,
            "boundary": "This probe only concerns command-line MRQ preview output for the S13/S16 debug 2D layer. It does not prove final toon quality, visible project-owned Niagara, Sim Cache playback, Data Channel payloads, commercial license clearance, or final-frame production readiness.",
            "primary_blocker": blocker,
        },
        "remaining_gates": [
            "If no hashes were produced, inspect the command-line MRQ log and test a saved MoviePipelinePrimaryConfig or MRG graph asset.",
            "After command-line PNG/hash output works, add separate beauty/debug-layer outputs.",
            "After S11/S15, repeat this probe with project-owned visible Niagara included.",
        ],
    }


def write_report(report, root):
    report_path = output_path()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = output_manifest(root)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@unreal.uclass()
class AmaraToonMRQCommandlineExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MoviePipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        plan = None
        operation = None
        sequence_path = DEFAULT_SEQUENCE
        map_path = DEFAULT_MAP
        root = output_root()
        ACTIVE_CONTEXT = {
            "state": state,
            "plan": plan,
            "operation": operation,
            "sequence_path": sequence_path,
            "map_path": map_path,
            "root": root,
        }
        try:
            plan = load_plan()
            operation = target_operation(plan)
            sequence_path = cmd_param("LevelSequence", DEFAULT_SEQUENCE)
            map_path = cmd_param("AmaraToonMap", DEFAULT_MAP)
            root = Path(cmd_param("AmaraToonOutputRoot", str(output_root())))
            clean_output_root(root)

            ACTIVE_CONTEXT.update({
                "plan": plan,
                "operation": operation,
                "sequence_path": sequence_path,
                "map_path": map_path,
                "root": root,
            })

            self.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=self)
            job = self.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
            job.job_name = "Amara S17 Commandline Preview Hash"
            job.author = "amara-research"
            job.sequence = unreal.SoftObjectPath(sequence_path)
            if map_path:
                job.map = unreal.SoftObjectPath(map_path)

            config = job.get_configuration()
            output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
            output_setting.output_resolution = unreal.IntPoint(640, 360)
            output_setting.output_directory.set_editor_property("path", str(root).replace("\\", "/"))
            output_setting.file_name_format = "s17_{sequence_name}_{frame_number}"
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
            write_report(base_report(
                plan,
                operation,
                sequence_path,
                map_path,
                root,
                state,
                hash_outputs(root),
                runtime_diagnostics=runtime_diagnostics,
            ), root)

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
            self.activeMoviePipeline.initialize(job)
            unreal.log("Amara S17 command-line MRQ initialized.")
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            unreal.log_error("Amara S17 command-line MRQ setup failed: " + message)
            if plan is None:
                plan = load_plan()
            if operation is None:
                operation = target_operation(plan)
            write_report(base_report(
                plan,
                operation,
                sequence_path,
                map_path,
                root,
                state,
                hash_outputs(root),
                message,
                runtime_diagnostics=ACTIVE_CONTEXT.get("runtime_diagnostics"),
            ), root)
            self.on_executor_errored()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonMRQCommandlineExecutor, self).on_begin_frame()

    @unreal.ufunction(override=True)
    def is_rendering(self):
        return self.activeMoviePipeline is not None

    @unreal.ufunction(ret=None, params=[unreal.MoviePipelineOutputData])
    def on_movie_pipeline_finished(self, results):
        context = ACTIVE_CONTEXT
        state = context.get("state") or default_state()
        state["executor_finished"] = True
        state["executor_success"] = bool(results.success)
        root = context.get("root") or output_root()
        runtime_diagnostics = context.get("runtime_diagnostics")
        if runtime_diagnostics is None:
            runtime_diagnostics = empty_runtime_diagnostics(
                context.get("sequence_path") or DEFAULT_SEQUENCE,
                context.get("map_path") or DEFAULT_MAP,
            )
        runtime_diagnostics["after_finish"] = runtime_world_diagnostics(
            self.get_last_loaded_world(),
            context.get("sequence_path") or DEFAULT_SEQUENCE,
            context.get("map_path") or DEFAULT_MAP,
        )
        files = hash_outputs(root)
        report = base_report(
            context.get("plan") or load_plan(),
            context.get("operation") or target_operation(load_plan()),
            context.get("sequence_path") or DEFAULT_SEQUENCE,
            context.get("map_path") or DEFAULT_MAP,
            root,
            state,
            files,
            None if files else "Command-line MRQ finished but no output files were found.",
            runtime_diagnostics=runtime_diagnostics,
        )
        write_report(report, root)
        unreal.log("Amara S17 command-line MRQ wrote %s with %d output files." % (output_path(), len(files)))
        self.activeMoviePipeline = None
        self.on_executor_finished_impl()
