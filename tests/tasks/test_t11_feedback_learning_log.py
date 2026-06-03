from pathlib import Path

from ue5_mangju_pipeline.tasks.t11_feedback_learning_log import FeedbackLearningLogService


def test_feedback_learning_log_records_entry_and_outputs_files(tmp_path: Path) -> None:
    render_payload = {
        "schema_version": "1.0.0",
        "trace_id": "trace_test_001",
        "jobs": {},
        "task_status": "ready",
        "log_path": "outputs/render/trace_test_001.log",
        "retryable": True,
    }
    validation_report = {
        "schema_version": "1.0.0",
        "trace_id": "trace_test_001",
        "summary": {"issue_count": 2, "high_severity_count": 1},
        "issues": [
            {
                "issue_id": "issue_001",
                "category": "character_consistency",
                "severity": "high",
                "description": "focus角色不在角色表",
                "suggestion": "修正focus对象",
            }
        ],
    }

    service = FeedbackLearningLogService()
    result = service.record(
        render_payload=render_payload,
        validation_report=validation_report,
        human_feedback="镜头节奏偏快，建议延长第二镜头",
        pipeline_version="0.1.0",
        output_dir=tmp_path,
    )

    assert result["entry"]["trace_id"] == "trace_test_001"
    assert Path(result["jsonl_path"]).exists()
    assert Path(result["markdown_path"]).exists()
    assert "镜头节奏偏快" in Path(result["markdown_path"]).read_text(encoding="utf-8")


def test_feedback_learning_log_appends_multiple_entries(tmp_path: Path) -> None:
    render_payload = {
        "schema_version": "1.0.0",
        "trace_id": "trace_test_002",
        "jobs": {},
        "task_status": "ready",
        "log_path": "outputs/render/trace_test_002.log",
        "retryable": False,
    }
    validation_report = {
        "schema_version": "1.0.0",
        "trace_id": "trace_test_002",
        "summary": {"issue_count": 0, "high_severity_count": 0},
        "issues": [],
    }

    service = FeedbackLearningLogService()
    service.record(
        render_payload=render_payload,
        validation_report=validation_report,
        human_feedback="首版可用",
        pipeline_version="0.1.0",
        output_dir=tmp_path,
    )
    service.record(
        render_payload={**render_payload, "trace_id": "trace_test_003"},
        validation_report={**validation_report, "trace_id": "trace_test_003"},
        human_feedback="第二版特效更平滑",
        pipeline_version="0.1.1",
        output_dir=tmp_path,
    )

    jsonl = tmp_path / "learning_log.jsonl"
    lines = [line for line in jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == 2

