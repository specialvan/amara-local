"""T11: persist render feedback and lessons for future optimization."""

import json
from datetime import datetime, timezone
from pathlib import Path

from ue5_mangju_pipeline.data.models.feedback import FeedbackEntryModel


class FeedbackLearningLogService:
    """Record render outcomes and human feedback to learning artifacts."""

    def record(
        self,
        *,
        render_payload: dict,
        validation_report: dict,
        human_feedback: str,
        pipeline_version: str,
        output_dir: str | Path = "outputs/learning",
    ) -> dict:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        entry = FeedbackEntryModel(
            trace_id=str(render_payload.get("trace_id", "trace_unknown")),
            pipeline_version=pipeline_version,
            task_status=str(render_payload.get("task_status", "unknown")),
            log_path=str(render_payload.get("log_path", "")),
            issue_count=int(validation_report.get("summary", {}).get("issue_count", 0)),
            high_severity_count=int(validation_report.get("summary", {}).get("high_severity_count", 0)),
            primary_deviation_reason=self._pick_primary_deviation(validation_report),
            human_feedback=human_feedback,
            created_at=datetime.now(timezone.utc).isoformat(),
        ).model_dump(mode="python")

        jsonl_path = output_path / "learning_log.jsonl"
        markdown_path = output_path / "learning_summary.md"

        self._append_jsonl(jsonl_path, entry)
        self._append_markdown(markdown_path, entry)

        return {
            "entry": entry,
            "jsonl_path": str(jsonl_path),
            "markdown_path": str(markdown_path),
        }

    def _pick_primary_deviation(self, validation_report: dict) -> str:
        issues = validation_report.get("issues", [])
        if not issues:
            return "none"
        first_issue = issues[0]
        category = str(first_issue.get("category", "unknown"))
        description = str(first_issue.get("description", ""))
        return f"{category}: {description}"

    def _append_jsonl(self, path: Path, entry: dict) -> None:
        line = json.dumps(entry, ensure_ascii=False)
        with path.open("a", encoding="utf-8") as file:
            file.write(f"{line}\n")

    def _append_markdown(self, path: Path, entry: dict) -> None:
        line = (
            f"- {entry['created_at']} | trace={entry['trace_id']} | "
            f"version={entry['pipeline_version']} | "
            f"issues={entry['issue_count']} | "
            f"feedback={entry['human_feedback']}\n"
        )
        if not path.exists():
            path.write_text("# Learning Summary\n\n", encoding="utf-8")
        with path.open("a", encoding="utf-8") as file:
            file.write(line)

