from ue5_mangju_pipeline.data.validators.schema_registry import SchemaRegistry
from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService
from ue5_mangju_pipeline.tasks.t3_storyboard_generation import StoryboardGenerationService
from ue5_mangju_pipeline.tasks.t9_styleboard_generation import StyleboardGenerationService


def test_styleboard_generates_required_profile_fields() -> None:
    script_payload = ScriptStructuringService().parse_script(
        "场景：古桥夜雨\n角色：阿青，黑衣人\n情绪：紧绷\n冲突：夺剑\n节拍：\n1. 黑衣人逼近。\n2. 两人出手。"
    )
    storyboard_payload = StoryboardGenerationService().generate(script_payload)

    payload = StyleboardGenerationService().generate(script_payload, storyboard_payload)
    profile = payload["style_profile"]

    assert payload["schema_version"] == "1.0.0"
    assert len(profile["palette"]) >= 3
    assert "contrast" in profile
    assert "paper_texture" in profile
    assert "ink_bleed" in profile
    assert "edge_softness" in profile


def test_styleboard_output_matches_schema() -> None:
    script_payload = ScriptStructuringService().parse_script("暮色下两人对峙。")
    storyboard_payload = StoryboardGenerationService().generate(script_payload)

    payload = StyleboardGenerationService().generate(script_payload, storyboard_payload)

    SchemaRegistry("schemas").validate("style", payload)

