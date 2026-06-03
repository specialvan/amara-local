"""Pipeline orchestration for the minimum closed loop."""

import json
from pathlib import Path

from ue5_mangju_pipeline.integrations.ue5.project_applier import UE5ProjectApplier
from ue5_mangju_pipeline.tasks.t10_consistency_validation import ConsistencyValidationService
from ue5_mangju_pipeline.tasks.t11_feedback_learning_log import FeedbackLearningLogService
from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService
from ue5_mangju_pipeline.tasks.t3_storyboard_generation import StoryboardGenerationService
from ue5_mangju_pipeline.tasks.t4_action_orchestration import ActionOrchestrationService
from ue5_mangju_pipeline.tasks.t5_vfx_parameter_generation import VfxParameterGenerationService
from ue5_mangju_pipeline.tasks.t6_project_assembly import ProjectAssemblyService
from ue5_mangju_pipeline.tasks.t7_render_control import RenderControlService
from ue5_mangju_pipeline.tasks.t9_styleboard_generation import StyleboardGenerationService


def run_preview_pipeline(script_text: str, artifacts_dir: str | Path = "outputs/pipeline") -> dict:
    """Run T1->T7 and return full preview payload bundle."""
    core = _run_core_pipeline(script_text)

    bundle = {
        "script": core["script"],
        "storyboard": core["storyboard"],
        "action": core["action"],
        "vfx": core["vfx"],
        "project": core["project"],
        "render": core["render"],
    }
    _write_bundle(bundle, artifacts_dir, bundle_suffix="preview")
    return bundle


def run_pipeline(script_text: str, artifacts_dir: str | Path = "outputs/pipeline") -> dict:
    """Backward-compatible wrapper for preview pipeline."""
    return run_preview_pipeline(script_text=script_text, artifacts_dir=artifacts_dir)


def apply_ue5_project(bundle_payload: dict, *, dry_run: bool = True) -> dict:
    """Apply project config from pipeline bundle to UE5 adapters."""
    project_payload = bundle_payload.get("project")
    if not isinstance(project_payload, dict):
        raise ValueError("bundle payload missing 'project' configuration block.")
    return UE5ProjectApplier().apply(project_payload, dry_run=dry_run)


def run_governed_pipeline(
    *,
    script_text: str,
    artifacts_dir: str | Path = "outputs/pipeline",
    learning_dir: str | Path = "outputs/learning",
    human_feedback: str = "",
    pipeline_version: str = "0.1.0",
) -> dict:
    """Run T1->T11 with style, consistency report, and learning log."""
    core = _run_core_pipeline(script_text)
    trace_id = core["project"]["trace_id"]

    style = StyleboardGenerationService().generate(core["script"], core["storyboard"])
    validation = ConsistencyValidationService().validate(
        core["script"],
        core["storyboard"],
        core["action"],
        core["vfx"],
        style,
        trace_id=trace_id,
    )
    learning = FeedbackLearningLogService().record(
        render_payload=core["render"],
        validation_report=validation,
        human_feedback=human_feedback,
        pipeline_version=pipeline_version,
        output_dir=learning_dir,
    )

    bundle = {
        "script": core["script"],
        "storyboard": core["storyboard"],
        "action": core["action"],
        "vfx": core["vfx"],
        "project": core["project"],
        "render": core["render"],
        "style": style,
        "validation": validation,
        "learning": learning,
    }
    _write_bundle(bundle, artifacts_dir, bundle_suffix="governed")
    return bundle


def _run_core_pipeline(script_text: str) -> dict:
    t1 = ScriptStructuringService().parse_script(script_text)
    t3 = StoryboardGenerationService().generate(t1)
    t4 = ActionOrchestrationService().generate(t3)
    t5 = VfxParameterGenerationService().generate(t4)
    t6 = ProjectAssemblyService().assemble(t1, t3, t4, t5)
    t7 = RenderControlService().build_jobs(t6)
    return {
        "script": t1,
        "storyboard": t3,
        "action": t4,
        "vfx": t5,
        "project": t6,
        "render": t7,
    }


def _write_bundle(bundle: dict, artifacts_dir: str | Path, bundle_suffix: str) -> Path:
    artifacts_path = Path(artifacts_dir)
    artifacts_path.mkdir(parents=True, exist_ok=True)
    trace_id = bundle["project"]["trace_id"]
    output_file = artifacts_path / f"{trace_id}.{bundle_suffix}_bundle.json"
    output_file.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_file
