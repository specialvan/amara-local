from pathlib import Path

from ue5_mangju_pipeline.orchestrator.pipeline_runner import run_preview_pipeline


def test_preview_pipeline_runs_end_to_end(tmp_path: Path) -> None:
    script_text = (
        "场景：古桥夜雨\n角色：阿青，黑衣人\n情绪：紧绷\n冲突：夺剑\n节拍：\n"
        "1. 黑衣人逼近。\n2. 阿青后撤。\n3. 两人同时出手。"
    )

    result = run_preview_pipeline(script_text, artifacts_dir=tmp_path)

    assert "script" in result
    assert "storyboard" in result
    assert "action" in result
    assert "vfx" in result
    assert "project" in result
    assert "render" in result
    assert result["render"]["task_status"] == "ready"
    assert len(result["storyboard"]["shots"]) >= 1
    assert len(result["action"]["actions"]) >= 1
    assert len(result["vfx"]["effects"]) >= 1


def test_preview_pipeline_writes_artifact_bundle(tmp_path: Path) -> None:
    script_text = "暮色下两人对峙，随后交锋。"

    result = run_preview_pipeline(script_text, artifacts_dir=tmp_path)
    trace_id = result["project"]["trace_id"]
    bundle = tmp_path / f"{trace_id}.preview_bundle.json"

    assert bundle.exists()
    assert bundle.read_text(encoding="utf-8") != ""

