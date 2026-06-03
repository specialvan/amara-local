from ue5_mangju_pipeline.data.validators.schema_registry import SchemaRegistry
from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService
from ue5_mangju_pipeline.tasks.t3_storyboard_generation import StoryboardGenerationService


def test_each_beat_generates_at_least_one_shot() -> None:
    script_payload = ScriptStructuringService().parse_script(
        "场景：古桥\n角色：阿青，黑衣人\n情绪：紧绷\n冲突：夺剑\n节拍：\n"
        "1. 黑衣人逼近阿青。\n2. 阿青后撤，准备反击。\n3. 两人同时出手。"
    )
    storyboard = StoryboardGenerationService().generate(script_payload)

    beat_ids = {beat["beat_id"] for beat in script_payload["scenes"][0]["beats"]}
    shot_beat_ids = {shot["beat_id"] for shot in storyboard["shots"]}

    assert beat_ids.issubset(shot_beat_ids)
    assert len(storyboard["shots"]) >= len(beat_ids)


def test_storyboard_output_matches_schema() -> None:
    script_payload = ScriptStructuringService().parse_script(
        "暮色中两人对峙，刀光一闪。"
    )
    storyboard = StoryboardGenerationService().generate(script_payload)

    SchemaRegistry("schemas").validate("storyboard", storyboard)


def test_focus_defaults_to_first_character_when_no_name_in_beat() -> None:
    script_payload = ScriptStructuringService().parse_script(
        "场景：林间\n角色：阿青，黑衣人\n节拍：\n1. 剑光交错，落叶纷飞。"
    )
    storyboard = StoryboardGenerationService().generate(script_payload)

    assert storyboard["shots"][0]["focus"] == "阿青"

