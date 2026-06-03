from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService
from ue5_mangju_pipeline.tasks.t3_storyboard_generation import StoryboardGenerationService
from ue5_mangju_pipeline.tasks.t4_action_orchestration import ActionOrchestrationService
from ue5_mangju_pipeline.tasks.t5_vfx_parameter_generation import VfxParameterGenerationService
from ue5_mangju_pipeline.tasks.t6_project_assembly import ProjectAssemblyService
from ue5_mangju_pipeline.tasks.t7_render_control import RenderControlService


def _project_payload() -> dict:
    script = ScriptStructuringService().parse_script("暮色中两人对峙，随后交锋。")
    storyboard = StoryboardGenerationService().generate(script)
    action = ActionOrchestrationService().generate(storyboard)
    vfx = VfxParameterGenerationService().generate(action)
    return ProjectAssemblyService().assemble(script, storyboard, action, vfx)


def test_render_control_creates_preview_and_final_tasks() -> None:
    payload = _project_payload()
    result = RenderControlService().build_jobs(payload)

    assert "preview" in result["jobs"]
    assert "final" in result["jobs"]
    assert result["jobs"]["preview"]["quality"] != result["jobs"]["final"]["quality"]


def test_render_control_outputs_status_log_and_retryable_flag() -> None:
    payload = _project_payload()
    result = RenderControlService().build_jobs(payload)

    assert result["task_status"] == "ready"
    assert result["log_path"].endswith(".log")
    assert isinstance(result["retryable"], bool)

