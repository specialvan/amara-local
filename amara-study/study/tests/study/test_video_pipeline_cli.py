import json
from pathlib import Path

import pytest

from study import cli
from study.store.retrieval import query_cards


def test_video_process_cli_builds_card_and_summary_from_authorized_fixture(tmp_path, capsys):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    transcript = tmp_path / "lesson.srt"
    transcript.write_text(
        "1\n00:00:01,000 --> 00:00:04,000\nNiagara water attack impact with curl noise.\n",
        encoding="utf-8",
    )
    ocr_json = tmp_path / "ocr.json"
    ocr_json.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "t": "00:00:02.000",
                        "frame_ref": "frame://frame_0001.png",
                        "text": "Curl Noise Strength 200",
                        "confidence": 0.91,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    store_db = tmp_path / "study.sqlite"
    summary_output = tmp_path / "phase_v1_summary.json"

    exit_code = cli.main(
        [
            "video",
            "process",
            "--source",
            str(source),
            "--time-range",
            "00:00:00-00:00:10",
            "--topic",
            "Water Attack",
            "--transcript",
            str(transcript),
            "--ocr-json",
            str(ocr_json),
            "--store-db",
            str(store_db),
            "--summary-output",
            str(summary_output),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    hits = query_cards(store_db, "Niagara water attack curl noise", limit=1)
    ocr_hits = query_cards(store_db, "Strength 200", limit=1)
    summary = json.loads(summary_output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert payload["status"] == "done"
    assert payload["card_id"] == hits[0].card.card_id
    assert payload["card_id"] == ocr_hits[0].card.card_id
    assert hits[0].card.executable_confidence == "mid"
    assert summary["vsg_statuses"]["VSG5"] == "pass"
    assert summary["cost"]["video_minutes"] == 0.167


def test_video_plan_cli_writes_pending_job_without_processing(tmp_path, capsys):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    output = tmp_path / "job.json"

    exit_code = cli.main(
        [
            "video",
            "plan",
            "--source",
            str(source),
            "--time-range",
            "00:00:00-00:00:10",
            "--topic",
            "Water Attack",
            "--output",
            str(output),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    job = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert payload["status"] == "pending"
    assert job["status"] == "pending"


def test_video_batch_plan_cli_writes_bounded_queue_and_cost_summary(tmp_path, capsys):
    first = tmp_path / "lesson_a.mp4"
    second = tmp_path / "lesson_b.mp4"
    first.write_bytes(b"fake video a")
    second.write_bytes(b"fake video b")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "course": "Water Attack Course",
                "jobs": [
                    {"source": str(first), "time_range": "00:00:00-00:00:10", "topic": "Water Attack"},
                    {
                        "source": str(second),
                        "time_range": "00:01:00-00:01:20",
                        "topic": "Water Followup",
                        "linked_project_card_id": "project/58_Water_Attack/d8b00992a090",
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    queue_output = tmp_path / "video_jobs.json"
    summary_output = tmp_path / "video_batch_summary.json"

    exit_code = cli.main(
        [
            "video",
            "batch-plan",
            "--manifest",
            str(manifest),
            "--queue-output",
            str(queue_output),
            "--summary-output",
            str(summary_output),
            "--max-video-minutes",
            "5",
            "--max-total-minutes",
            "1",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    queue = json.loads(queue_output.read_text(encoding="utf-8"))
    summary = json.loads(summary_output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert payload["status"] == "planned"
    assert payload["jobs_planned"] == 2
    assert payload["total_video_minutes"] == 0.5
    assert payload["vlm_calls_planned"] == 0
    assert summary == payload
    assert [job["status"] for job in queue] == ["pending", "pending"]
    assert queue[1]["linked_project_card_id"] == "project/58_Water_Attack/d8b00992a090"


def test_video_batch_process_cli_consumes_bounded_pending_jobs_with_explicit_evidence(
    tmp_path,
    capsys,
):
    first = tmp_path / "lesson_a.mp4"
    second = tmp_path / "lesson_b.mp4"
    first.write_bytes(b"fake video a")
    second.write_bytes(b"fake video b")
    first_transcript = tmp_path / "lesson_a.srt"
    first_transcript.write_text(
        "1\n00:00:01,000 --> 00:00:04,000\nNiagara water attack impact.\n",
        encoding="utf-8",
    )
    first_ocr = tmp_path / "lesson_a_ocr.json"
    first_ocr.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "t": "00:00:02.000",
                        "frame_ref": "frame://lesson_a.png",
                        "text": "Curl Noise Strength 200",
                        "confidence": 0.93,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    second_transcript = tmp_path / "lesson_b.srt"
    second_transcript.write_text(
        "1\n00:01:01,000 --> 00:01:04,000\nFollowup splash timing.\n",
        encoding="utf-8",
    )
    second_ocr = tmp_path / "lesson_b_ocr.json"
    second_ocr.write_text(
        json.dumps({"entries": []}, ensure_ascii=False),
        encoding="utf-8",
    )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "course": "Water Attack Course",
                "jobs": [
                    {
                        "source": str(first),
                        "time_range": "00:00:00-00:00:10",
                        "topic": "Water Attack",
                        "transcript": str(first_transcript),
                        "ocr_json": str(first_ocr),
                    },
                    {
                        "source": str(second),
                        "time_range": "00:01:00-00:01:20",
                        "topic": "Water Followup",
                        "transcript": str(second_transcript),
                        "ocr_json": str(second_ocr),
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    queue_output = tmp_path / "video_jobs.json"
    updated_queue_output = tmp_path / "video_jobs.updated.json"
    plan_summary_output = tmp_path / "video_batch_plan_summary.json"
    batch_summary_output = tmp_path / "video_batch_process_summary.json"
    per_job_dir = tmp_path / "job_summaries"
    store_db = tmp_path / "study.sqlite"

    cli.main(
        [
            "video",
            "batch-plan",
            "--manifest",
            str(manifest),
            "--queue-output",
            str(queue_output),
            "--summary-output",
            str(plan_summary_output),
            "--max-video-minutes",
            "5",
            "--max-total-minutes",
            "1",
            "--json",
        ]
    )
    capsys.readouterr()

    exit_code = cli.main(
        [
            "video",
            "batch-process",
            "--queue-json",
            str(queue_output),
            "--queue-output",
            str(updated_queue_output),
            "--summary-output",
            str(batch_summary_output),
            "--summaries-dir",
            str(per_job_dir),
            "--store-db",
            str(store_db),
            "--blockers-dir",
            str(tmp_path / "blockers"),
            "--max-jobs",
            "1",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    updated_queue = json.loads(updated_queue_output.read_text(encoding="utf-8"))
    summary = json.loads(batch_summary_output.read_text(encoding="utf-8"))
    hits = query_cards(store_db, "Strength 200", limit=1)

    assert exit_code == 0
    assert payload == summary
    assert payload["status"] == "partial"
    assert payload["jobs_total"] == 2
    assert payload["jobs_selected"] == 1
    assert payload["status_counts"] == {"done": 1, "pending": 1}
    assert updated_queue[0]["status"] == "done"
    assert updated_queue[1]["status"] == "pending"
    assert Path(payload["job_summaries"][0]["summary_path"]).exists()
    assert payload["job_summaries"][0]["card_id"] == hits[0].card.card_id


def test_video_batch_process_cli_blocks_pending_job_without_explicit_evidence(
    tmp_path,
    capsys,
):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    queue_output = tmp_path / "video_jobs.json"

    cli.main(
        [
            "video",
            "plan",
            "--source",
            str(source),
            "--time-range",
            "00:00:00-00:00:10",
            "--topic",
            "Water Attack",
            "--output",
            str(queue_output),
            "--json",
        ]
    )
    planned_job = json.loads(queue_output.read_text(encoding="utf-8"))
    queue_output.write_text(
        json.dumps([planned_job], ensure_ascii=False),
        encoding="utf-8",
    )
    capsys.readouterr()

    exit_code = cli.main(
        [
            "video",
            "batch-process",
            "--queue-json",
            str(queue_output),
            "--summary-output",
            str(tmp_path / "video_batch_process_summary.json"),
            "--summaries-dir",
            str(tmp_path / "job_summaries"),
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--blockers-dir",
            str(tmp_path / "blockers"),
            "--max-jobs",
            "1",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    updated_queue = json.loads(queue_output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert payload["status"] == "blocked"
    assert payload["status_counts"] == {"blocked": 1}
    assert updated_queue[0]["status"] == "blocked"
    assert "requires explicit transcript and OCR evidence" in updated_queue[0]["blocker"]
    blocker_path = Path(payload["job_summaries"][0]["blocker_path"])
    blocker_text = blocker_path.read_text(encoding="utf-8")
    assert blocker_path.exists()
    assert "# Blocker:" in blocker_text
    assert "- content_hash:" in blocker_text


def test_video_batch_plan_cli_rejects_total_minutes_over_budget(tmp_path):
    first = tmp_path / "lesson_a.mp4"
    second = tmp_path / "lesson_b.mp4"
    first.write_bytes(b"fake video a")
    second.write_bytes(b"fake video b")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "jobs": [
                    {"source": str(first), "time_range": "00:00:00-00:00:40", "topic": "Water Attack"},
                    {"source": str(second), "time_range": "00:01:00-00:01:40", "topic": "Water Followup"},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="batch total video minutes exceeds max_total_minutes"):
        cli.main(
            [
                "video",
                "batch-plan",
                "--manifest",
                str(manifest),
                "--queue-output",
                str(tmp_path / "video_jobs.json"),
                "--summary-output",
                str(tmp_path / "video_batch_summary.json"),
                "--max-video-minutes",
                "5",
                "--max-total-minutes",
                "1",
                "--json",
            ]
        )
