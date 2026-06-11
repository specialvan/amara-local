"""BVSG evidence pack for Phase V2 bounded video batches."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from study.store.sqlite_store import StudyStore


@dataclass(frozen=True)
class VideoBatchAcceptancePack:
    output: str
    bvsg_statuses: dict[str, str]
    evidence: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {
            "output": self.output,
            "bvsg_statuses": self.bvsg_statuses,
            "evidence": self.evidence,
        }


def build_video_batch_acceptance_pack(
    summary_path: str | Path,
    queue_json: str | Path,
    output_path: str | Path,
    *,
    store_db: str | Path | None = None,
) -> VideoBatchAcceptancePack:
    summary = _read_json_object(summary_path)
    queue = _read_json_list(queue_json)
    statuses, evidence = _evaluate_batch(summary, queue, store_db=store_db)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        _render_markdown(summary, queue, statuses, evidence),
        encoding="utf-8",
    )
    return VideoBatchAcceptancePack(
        output=str(output),
        bvsg_statuses=statuses,
        evidence=evidence,
    )


def _evaluate_batch(
    summary: dict[str, Any],
    queue: list[Any],
    *,
    store_db: str | Path | None,
) -> tuple[dict[str, str], dict[str, str]]:
    job_summaries = _job_summaries(summary)
    status_counts = _status_counts(summary)
    cost = summary.get("cost") if isinstance(summary.get("cost"), dict) else {}
    done_jobs = [job for job in job_summaries if job.get("status") == "done"]
    blocked_jobs = [job for job in job_summaries if job.get("status") == "blocked"]
    summary_paths_found = sum(
        1 for job in job_summaries if _path_exists(job.get("summary_path"))
    )
    cards_found = _cards_found(done_jobs, store_db=store_db)
    blocker_paths_found = sum(
        1 for job in blocked_jobs if _path_exists(job.get("blocker_path"))
    )
    selected = int(summary.get("jobs_selected", 0))
    max_jobs = int(summary.get("max_jobs", 0))
    vlm_calls = int(cost.get("vlm_calls", 0)) if isinstance(cost, dict) else 0

    evidence = {
        "BVSG1": f"summary jobs_total={summary.get('jobs_total', 0)} queue_items={len(queue)}",
        "BVSG2": f"jobs_selected={selected} max_jobs={max_jobs}",
        "BVSG3": f"per-job summaries found={summary_paths_found}/{len(job_summaries)}",
        "BVSG4": f"done cards found in store={cards_found}/{len(done_jobs)}",
        "BVSG5": f"status_counts={json.dumps(status_counts, ensure_ascii=False, sort_keys=True)}",
        "BVSG6": f"blocked jobs with blocker files={blocker_paths_found}/{len(blocked_jobs)}",
        "BVSG7": f"vlm_calls={vlm_calls}",
    }
    statuses = {
        "BVSG1": "pass" if int(summary.get("jobs_total", 0)) == len(queue) and queue else "blocked",
        "BVSG2": "pass" if selected <= max_jobs and max_jobs > 0 else "blocked",
        "BVSG3": "pass" if job_summaries and summary_paths_found == len(job_summaries) else "blocked",
        "BVSG4": "pass" if cards_found == len(done_jobs) and done_jobs else "blocked",
        "BVSG5": "pass" if status_counts else "blocked",
        "BVSG6": (
            "pass"
            if blocked_jobs and blocker_paths_found == len(blocked_jobs)
            else "pending_blocker_fixture"
        ),
        "BVSG7": "pass" if vlm_calls == 0 else "blocked",
    }
    return statuses, evidence


def _render_markdown(
    summary: dict[str, Any],
    queue: list[Any],
    statuses: dict[str, str],
    evidence: dict[str, str],
) -> str:
    cost = summary.get("cost") if isinstance(summary.get("cost"), dict) else {}
    lines = [
        "# Video Phase V2 Batch Acceptance Pack",
        "",
        f"- status: `{summary.get('status', 'missing')}`",
        f"- jobs_total: `{summary.get('jobs_total', 0)}`",
        f"- jobs_selected: `{summary.get('jobs_selected', 0)}`",
        f"- queue_items: `{len(queue)}`",
        f"- Batch cost: video_minutes={_cost_value(cost, 'video_minutes')}, supplied_ocr_entries={_cost_value(cost, 'ocr_entries')}, vlm_calls={_cost_value(cost, 'vlm_calls')}.",
        "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
        "",
        "| Gate | Status | Evidence |",
        "| --- | --- | --- |",
    ]
    for gate in ["BVSG1", "BVSG2", "BVSG3", "BVSG4", "BVSG5", "BVSG6", "BVSG7"]:
        lines.append(f"| `{gate}` | `{statuses.get(gate, 'missing')}` | {evidence[gate]} |")

    lines.extend(["", "## Jobs", "", "| Job | Status | Card | Blocker |", "| --- | --- | --- | --- |"])
    for job in _job_summaries(summary):
        lines.append(
            "| `{job_id}` | `{status}` | `{card_id}` | {blocker} |".format(
                job_id=job.get("job_id", ""),
                status=job.get("status", ""),
                card_id=job.get("card_id", ""),
                blocker=job.get("blocker") or "",
            )
        )
    return "\n".join(lines) + "\n"


def _cost_value(cost: dict[str, Any], key: str) -> Any:
    return cost.get(key, "missing")


def _cards_found(done_jobs: list[dict[str, Any]], *, store_db: str | Path | None) -> int:
    if store_db is None:
        return 0
    store_path = Path(store_db)
    if not store_path.exists():
        return 0
    store = StudyStore(store_path)
    return sum(1 for job in done_jobs if store.get_card(str(job.get("card_id", ""))) is not None)


def _job_summaries(summary: dict[str, Any]) -> list[dict[str, Any]]:
    raw_jobs = summary.get("job_summaries", [])
    if not isinstance(raw_jobs, list):
        return []
    return [job for job in raw_jobs if isinstance(job, dict)]


def _status_counts(summary: dict[str, Any]) -> dict[str, int]:
    raw_counts = summary.get("status_counts", {})
    if not isinstance(raw_counts, dict):
        return {}
    return {str(key): int(value) for key, value in raw_counts.items()}


def _path_exists(value: Any) -> bool:
    return isinstance(value, str) and bool(value) and Path(value).is_file()


def _read_json_object(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError("expected JSON object")
    return payload


def _read_json_list(path: str | Path) -> list[Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(payload, dict):
        return [payload]
    if not isinstance(payload, list):
        raise ValueError("expected JSON list")
    return payload
