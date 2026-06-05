import json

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
