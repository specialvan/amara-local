from pathlib import Path

from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService


def test_structured_script_extracts_required_fields() -> None:
    fixture = Path("tests/fixtures/scripts/basic_short_script.txt")
    text = fixture.read_text(encoding="utf-8")

    result = ScriptStructuringService().parse_script(text)

    assert result["schema_version"] == "1.0.0"
    assert len(result["scenes"]) == 1
    scene = result["scenes"][0]
    assert scene["scene"] == "雨夜古桥"
    assert scene["characters"] == ["阿青", "黑衣人"]
    assert scene["emotion"] == "紧绷"
    assert scene["conflict"] == "夺取剑谱"
    assert len(scene["beats"]) == 3
    assert scene["beats"][0]["beat"].startswith("黑衣人横刀拦路")


def test_free_text_script_still_returns_stable_shape() -> None:
    text = "暮色下，少年独自走进空城。远处传来脚步声，他停下转身。"

    result = ScriptStructuringService().parse_script(text)

    assert result["schema_version"] == "1.0.0"
    assert len(result["scenes"]) == 1
    scene = result["scenes"][0]
    assert scene["scene"] != ""
    assert "characters" in scene
    assert "emotion" in scene
    assert "conflict" in scene
    assert len(scene["beats"]) >= 1


def test_dialogue_prefix_can_infer_characters() -> None:
    text = """
    阿青：你不该来这里。
    黑衣人：剑谱交出来。
    阿青：那就试试。
    """

    result = ScriptStructuringService().parse_script(text)

    scene = result["scenes"][0]
    assert scene["characters"] == ["阿青", "黑衣人"]
    assert len(scene["beats"]) >= 1

