import json

import pytest

from study.video.queue import build_video_job, parse_time_range, write_video_job


def test_parse_time_range_accepts_bounded_segment():
    parsed = parse_time_range("00:01:00-00:03:30")

    assert parsed.start_seconds == 60.0
    assert parsed.end_seconds == 210.0
    assert parsed.duration_seconds == 150.0
    assert parsed.to_label() == "00:01:00.000-00:03:30.000"


def test_build_video_job_rejects_directories_and_overlong_ranges(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video bytes")

    with pytest.raises(ValueError, match="time_range exceeds max_video_minutes"):
        build_video_job(
            source,
            time_range="00:00:00-00:20:00",
            topic="Water Attack",
            max_video_minutes=5,
        )

    with pytest.raises(ValueError, match="source must be a file"):
        build_video_job(tmp_path, time_range="00:00:00-00:01:00", topic="Water Attack")


def test_write_video_job_records_deferred_media_fingerprint(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video bytes")
    output = tmp_path / "job.json"

    job = build_video_job(
        source,
        time_range="00:00:01-00:00:11",
        topic="Water Attack",
        linked_project_card_id="project/58_Water_Attack/d8b00992a090",
        enabled_tiers=["subtitle", "frame_sample", "ocr", "align"],
    )
    write_video_job(job, output)

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["source_path"] == str(source)
    assert payload["source_kind"] == "video"
    assert payload["content_fingerprint"].startswith("deferred:video:")
    assert payload["linked_project_card_id"] == "project/58_Water_Attack/d8b00992a090"
    assert payload["enabled_tiers"] == ["subtitle", "frame_sample", "ocr", "align"]
    assert payload["status"] == "pending"
