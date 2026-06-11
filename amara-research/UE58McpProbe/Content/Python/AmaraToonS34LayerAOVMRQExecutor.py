import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path

import unreal

import AmaraToonS19TwoCardMRQExecutor as s19


DEFAULT_REPORT = Path("D:/workspace/ue5-niagara/amara-research/toon/ue_flipbook_atlas_layer_aov_mrq.latest.json")
OUTPUT_ROOT = Path("D:/workspace/ue5-niagara/amara-research/outputs/toon/mrq/s34")
FRAME_NUMBER_RE = re.compile(r"_(\d{4,})$")
MAX_SECONDS_PER_FRAME = 120.0
MAX_BYTES_PER_FRAME = 5000000


ACTIVE_CONTEXT = {}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def output_path():
    return Path(os.environ.get("AMARA_TOON_S34_REPORT", str(DEFAULT_REPORT)))


def output_root():
    return Path(os.environ.get("AMARA_TOON_S34_OUTPUT_ROOT", str(OUTPUT_ROOT)))


def output_manifest(root):
    return root / "s34_layer_aov_mrq_manifest.json"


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
        "job_count": 2,
        "jobs_created": 0,
        "render_requested": False,
        "executor_finished": False,
        "executor_success": None,
        "render_started_at": None,
        "render_finished_at": None,
        "render_elapsed_seconds": None,
        "settings": [],
        "layer_results": [],
        "current_layer_index": 0,
        "error": None,
    }


def parse_frame_number(path, fallback):
    match = FRAME_NUMBER_RE.search(path.stem)
    if match:
        try:
            return int(match.group(1))
        except Exception:
            pass
    return int(fallback)


def layer_role_for_path(path):
    name = path.name.lower()
    if "s34_beauty_" in name:
        return "beauty"
    if "s34_debug_" in name:
        return "debug"
    return "unknown"


def estimate_frame_index(layer_role, frame_number):
    if layer_role == "beauty":
        return int(frame_number)
    return 0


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
        layer_role = layer_role_for_path(path)
        frame_number = parse_frame_number(path, index)
        files.append({
            "path": str(path).replace("\\", "/"),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "layer_role": layer_role,
            "frame_number": frame_number,
            "frame_index_estimate": estimate_frame_index(layer_role, frame_number),
            "pixel_analysis": s19.analyze_png(path) if path.suffix.lower() == ".png" else s19.unsupported_png_analysis("not_png"),
        })
    return files


def visible_regions(output_files):
    regions = set()
    for item in output_files:
        for region in item.get("pixel_analysis", {}).get("visible_color_regions", []):
            regions.add(region)
    return sorted(regions)


def files_for_layer(output_files, layer_role):
    return [item for item in output_files if item.get("layer_role") == layer_role]


def layer_output_summary(layer, output_files):
    role = layer.get("layer_role")
    files = files_for_layer(output_files, role)
    updated = dict(layer)
    updated["frame_count"] = len(files)
    updated["output_files"] = files
    updated["visible_color_regions"] = visible_regions(files)
    return updated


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
            "%d layer frame(s) rendered in %.3fs (%.3fs/frame), %d output bytes."
            % (frame_count, float(elapsed), seconds_per_frame, total_bytes)
        )
    elif state.get("render_requested"):
        status = "render_requested"
        verdict = "S34 layer MRQ render was requested; budget closes after both layer jobs finish."
    else:
        status = "not_started"
        verdict = "S34 layer MRQ render has not started."

    return {
        "gate_id": "S34_flipbook_atlas_layer_aov_render_budget_manifest",
        "status": status,
        "measured": elapsed is not None and frame_count > 0,
        "started_at": state.get("render_started_at"),
        "finished_at": state.get("render_finished_at"),
        "elapsed_seconds": elapsed,
        "layer_count": 2,
        "frame_count": frame_count,
        "mrq_job_count": len(state.get("layer_results", [])),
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


def outputs_positive(output_files):
    layer_roles = {item.get("layer_role") for item in output_files}
    if layer_roles != {"beauty", "debug"}:
        return False
    per_layer_counts = {
        role: len(files_for_layer(output_files, role))
        for role in ("beauty", "debug")
    }
    if per_layer_counts["beauty"] < 1 or per_layer_counts["beauty"] != per_layer_counts["debug"]:
        return False
    for role in ("beauty", "debug"):
        if set(visible_regions(files_for_layer(output_files, role))) != {"cyan_focus", "magenta_slash"}:
            return False
    return True


def base_report(setup_report, root, state, output_files, error=None):
    report = dict(setup_report)
    layers = [
        layer_output_summary(layer, output_files)
        for layer in report.get("layers", [])
    ]
    positive = (
        outputs_positive(output_files)
        and len(state.get("layer_results", [])) == 2
        and all(item.get("success") is True for item in state.get("layer_results", []))
    )
    if positive:
        evidence = "flipbook_atlas_true_mrq_layer_outputs"
        conclusion = "S34 rendered fresh UE/MRQ beauty and debug layer outputs with PNG/hash/pixel evidence."
        blocker = None
    elif state.get("render_requested"):
        evidence = "flipbook_atlas_layer_aov_mrq_render_blocked"
        conclusion = "S34 requested UE/MRQ layer output but has not verified both layer outputs."
        blocker = error or state.get("error") or "S34 command-line MRQ did not produce both beauty/debug layer outputs."
    else:
        evidence = "flipbook_atlas_layer_aov_mrq_setup_blocked"
        conclusion = "S34 layer/AOV MRQ setup did not request render."
        blocker = error or state.get("error") or "S34 command-line MRQ did not start."

    budget = render_budget(state, output_files)
    report.update({
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "mode": "flipbook_atlas_layer_aov_mrq_probe",
        "layers": layers,
        "commandline_job": {
            "executor_class": "AmaraToonS34LayerAOVMRQExecutor",
            "output_directory": str(root).replace("\\", "/"),
            "file_name_format": "s34_{layer}_{sequence_name}_{frame_number}",
            "output_resolution": {"x": 640, "y": 360},
            "settings": state.get("settings", []),
            "job_count": 2,
            "jobs_created": int(state.get("jobs_created", 0)),
            "render_requested": bool(state.get("render_requested")),
            "executor_finished": bool(state.get("executor_finished")),
            "executor_success": state.get("executor_success"),
            "layer_results": state.get("layer_results", []),
            "frame_range": {"start": 0, "end": 2},
            "error": error or state.get("error"),
        },
        "outputs": {
            "output_root": str(root).replace("\\", "/"),
            "manifest_path": str(output_manifest(root)).replace("\\", "/"),
            "files": output_files,
        },
        "render_budget": budget,
        "summary": {
            "highest_evidence_level": evidence,
            "layer_count": 2,
            "beauty_layer_count": 1,
            "debug_layer_count": 1,
            "frames_rendered": len(output_files),
            "mrq_frames_rendered": len(output_files),
            "mrq_job_count": len(state.get("layer_results", [])),
            "output_hash_count": len(output_files),
            "unique_output_hash_count": len({item.get("sha256") for item in output_files}),
            "output_total_bytes": sum(int(item.get("size_bytes", 0)) for item in output_files),
            "new_frames_rendered": len(output_files) if positive else 0,
            "true_mrq_layer_output": bool(positive),
            "render_layer_aov_output": bool(positive),
            "mrg_aov_output": False,
            "runtime_data_channel_receipt": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "conclusion": conclusion,
            "boundary": (
                "UE MRQ beauty/debug layer output evidence only; it does not prove "
                "MRG AOV output, runtime Data Channel receipt, visible Niagara, "
                "production compositing quality, or final toon quality."
            ),
            "primary_blocker": blocker,
        },
        "remaining_gates": [
            "Promote the MRQ layer split into a Movie Render Graph callback/AOV manifest.",
            "Repeat with Data Channel impact-frame evidence.",
            "Repeat with project-owned visible Niagara after S11/S15 unblock.",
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


def layer_jobs(setup_report):
    jobs = []
    for layer in setup_report.get("layers", []):
        role = layer.get("layer_role")
        if role not in {"beauty", "debug"}:
            continue
        jobs.append({
            "layer_role": role,
            "map": layer.get("map"),
            "sequence": layer.get("sequence"),
        })
    return sorted(jobs, key=lambda item: 0 if item["layer_role"] == "beauty" else 1)


@unreal.uclass()
class AmaraToonS34LayerAOVMRQExecutor(unreal.MoviePipelinePythonHostExecutor):
    activeMoviePipeline = unreal.uproperty(unreal.MoviePipeline)

    def _post_init(self):
        self.activeMoviePipeline = None

    def start_layer_job(self, layer_index):
        context = ACTIVE_CONTEXT
        state = context["state"]
        jobs = context["jobs"]
        root = context["root"]
        job_def = jobs[layer_index]
        self.pipelineQueue = unreal.new_object(unreal.MoviePipelineQueue, outer=self)
        job = self.pipelineQueue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        layer = job_def["layer_role"]
        job.job_name = "Amara S34 %s Layer" % layer.capitalize()
        job.author = "amara-research"
        job.sequence = unreal.SoftObjectPath(job_def["sequence"])
        job.map = unreal.SoftObjectPath(job_def["map"])
        config = job.get_configuration()
        output_setting = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
        output_setting.output_resolution = unreal.IntPoint(640, 360)
        output_setting.output_directory.set_editor_property("path", str(root).replace("\\", "/"))
        output_setting.file_name_format = "s34_%s_{sequence_name}_{frame_number}" % layer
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
        state["jobs_created"] = int(state.get("jobs_created", 0)) + 1
        state["current_layer_index"] = layer_index
        self.activeMoviePipeline = unreal.new_object(
            self.target_pipeline_class,
            outer=self.get_last_loaded_world(),
            base_type=unreal.MoviePipeline,
        )
        self.activeMoviePipeline.on_movie_pipeline_work_finished_delegate.add_function_unique(
            self,
            "on_movie_pipeline_finished",
        )
        self.activeMoviePipeline.initialize(job)
        unreal.log("Amara S34 %s layer MRQ initialized." % layer)

    @unreal.ufunction(override=True)
    def execute_delayed(self, inPipelineQueue):
        global ACTIVE_CONTEXT
        state = default_state()
        setup_report = load_json(output_path())
        root = Path(cmd_param("AmaraToonOutputRoot", str(output_root())))
        if setup_report is None:
            state["error"] = "S34 setup report does not exist."
            ACTIVE_CONTEXT = {"state": state, "setup_report": {}, "root": root, "jobs": []}
            write_report(base_report({}, root, state, [], state["error"]), root)
            self.on_executor_finished_impl()
            return
        jobs = layer_jobs(setup_report)
        ACTIVE_CONTEXT = {
            "state": state,
            "setup_report": setup_report,
            "root": root,
            "jobs": jobs,
            "render_started_perf": None,
        }
        try:
            if len(jobs) != 2:
                raise RuntimeError("S34 setup report does not define exactly two layer jobs.")
            clean_output_root(root)
            state["render_requested"] = True
            state["render_started_at"] = utc_now()
            ACTIVE_CONTEXT["render_started_perf"] = time.perf_counter()
            write_report(base_report(setup_report, root, state, []), root)
            self.start_layer_job(0)
        except Exception as exc:
            message = "%s: %s" % (type(exc).__name__, exc)
            state["error"] = message
            unreal.log_error("Amara S34 command-line MRQ setup failed: " + message)
            write_report(base_report(setup_report, root, state, hash_outputs(root), message), root)
            self.on_executor_finished_impl()

    @unreal.ufunction(override=True)
    def on_begin_frame(self):
        super(AmaraToonS34LayerAOVMRQExecutor, self).on_begin_frame()

    @unreal.ufunction(override=True)
    def is_rendering(self):
        return self.activeMoviePipeline is not None

    @unreal.ufunction(ret=None, params=[unreal.MoviePipelineOutputData])
    def on_movie_pipeline_finished(self, results):
        context = ACTIVE_CONTEXT
        state = context.get("state") or default_state()
        jobs = context.get("jobs") or []
        current = int(state.get("current_layer_index", 0))
        layer = jobs[current]["layer_role"] if current < len(jobs) else "unknown"
        state.setdefault("layer_results", []).append({
            "layer_role": layer,
            "success": bool(results.success),
            "finished_at": utc_now(),
        })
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
        root = context.get("root") or output_root()
        files = hash_outputs(root)
        success = outputs_positive(files) and all(
            item.get("success") is True
            for item in state.get("layer_results", [])
        )
        state["executor_success"] = bool(success)
        state["error"] = None if success else "S34 MRQ finished but beauty/debug layer outputs were incomplete."
        report = base_report(
            context.get("setup_report") or {},
            root,
            state,
            files,
            state.get("error"),
        )
        write_report(report, root)
        unreal.log("Amara S34 layer/AOV MRQ wrote %s with %d output files." % (output_path(), len(files)))
        self.on_executor_finished_impl()
