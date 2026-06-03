from pathlib import Path

from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService
from ue5_mangju_pipeline.tasks.t3_storyboard_generation import StoryboardGenerationService
from ue5_mangju_pipeline.tasks.t4_action_orchestration import ActionOrchestrationService
from ue5_mangju_pipeline.tasks.t5_vfx_parameter_generation import VfxParameterGenerationService
from ue5_mangju_pipeline.tasks.t6_project_assembly import ProjectAssemblyService


def _build_upstream_payloads() -> tuple[dict, dict, dict, dict]:
    script = ScriptStructuringService().parse_script(
        "场景：古桥\n角色：阿青，黑衣人\n节拍：\n1. 黑衣人逼近。\n2. 阿青后撤。\n3. 两人同时出手。"
    )
    storyboard = StoryboardGenerationService().generate(script)
    action = ActionOrchestrationService().generate(storyboard)
    vfx = VfxParameterGenerationService().generate(action)
    return script, storyboard, action, vfx


def test_project_assembly_outputs_required_blocks() -> None:
    script, storyboard, action, vfx = _build_upstream_payloads()
    payload = ProjectAssemblyService().assemble(script, storyboard, action, vfx)

    assert payload["schema_version"] == "1.0.0"
    assert "trace_id" in payload
    assert "blueprint" in payload
    assert "sequencer" in payload
    assert "niagara" in payload
    assert "render_jobs" in payload


def test_project_assembly_links_shots_actions_effects() -> None:
    script, storyboard, action, vfx = _build_upstream_payloads()
    payload = ProjectAssemblyService().assemble(script, storyboard, action, vfx)

    assert len(payload["sequencer"]["tracks"]) == len(storyboard["shots"])
    assert len(payload["blueprint"]["animation_states"]) == len(action["actions"])
    assert len(payload["niagara"]["systems"]) == len(vfx["effects"])


def test_project_assembly_supports_batch_write(tmp_path: Path) -> None:
    script, storyboard, action, vfx = _build_upstream_payloads()
    service = ProjectAssemblyService()
    payload = service.assemble(script, storyboard, action, vfx)

    paths = service.write_batch([payload], output_dir=tmp_path)

    assert len(paths) == 1
    assert paths[0].exists()
    assert paths[0].read_text(encoding="utf-8") != ""

