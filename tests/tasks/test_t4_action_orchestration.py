from ue5_mangju_pipeline.data.validators.schema_registry import SchemaRegistry
from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService
from ue5_mangju_pipeline.tasks.t3_storyboard_generation import StoryboardGenerationService
from ue5_mangju_pipeline.tasks.t4_action_orchestration import ActionOrchestrationService


def test_actions_align_with_storyboard_shots() -> None:
    script_payload = ScriptStructuringService().parse_script(
        "场景：古桥\n角色：阿青，黑衣人\n节拍：\n1. 黑衣人逼近。\n2. 阿青后撤。\n3. 两人同时出手。"
    )
    storyboard = StoryboardGenerationService().generate(script_payload)

    actions = ActionOrchestrationService().generate(storyboard)

    shot_ids = {shot["shot_id"] for shot in storyboard["shots"]}
    action_shot_ids = {action["shot_id"] for action in actions["actions"]}
    assert shot_ids == action_shot_ids


def test_action_has_timing_structure_and_animation_mapping() -> None:
    script_payload = ScriptStructuringService().parse_script("暮色中两人交锋，刀光一闪。")
    storyboard = StoryboardGenerationService().generate(script_payload)

    actions = ActionOrchestrationService().generate(storyboard)

    action = actions["actions"][0]
    assert action["startup"] > 0
    assert action["charge"] >= 0
    assert action["burst"] > 0
    assert action["recovery"] > 0
    assert action["animation_state_key"] != ""


def test_action_output_matches_schema() -> None:
    script_payload = ScriptStructuringService().parse_script("暮色中两人对峙。")
    storyboard = StoryboardGenerationService().generate(script_payload)

    actions = ActionOrchestrationService().generate(storyboard)

    SchemaRegistry("schemas").validate("action", actions)

