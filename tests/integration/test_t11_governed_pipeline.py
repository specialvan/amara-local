from pathlib import Path

from ue5_mangju_pipeline.orchestrator.pipeline_runner import run_governed_pipeline


def test_governed_pipeline_runs_t1_to_t11(tmp_path: Path) -> None:
    script_text = (
        "场景：古桥夜雨\n角色：阿青，黑衣人\n情绪：紧绷\n冲突：夺剑\n节拍：\n"
        "1. 黑衣人逼近。\n2. 阿青后撤。\n3. 两人同时出手。"
    )

    result = run_governed_pipeline(
        script_text=script_text,
        artifacts_dir=tmp_path / "pipeline",
        learning_dir=tmp_path / "learning",
        human_feedback="节奏可接受，第二镜头需要更慢一点",
        pipeline_version="0.2.0",
    )

    assert "style" in result
    assert "validation" in result
    assert "learning" in result
    assert "entry" in result["learning"]
    assert result["learning"]["entry"]["pipeline_version"] == "0.2.0"

