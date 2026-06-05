import json

from study.video.queue import build_video_job
from study.video.transcription import collect_narration


def test_collect_narration_reuses_explicit_subtitle_file(tmp_path):
    video = tmp_path / "lesson.mp4"
    video.write_bytes(b"fake video")
    subtitle = tmp_path / "lesson.srt"
    subtitle.write_text(
        "1\n00:00:01,000 --> 00:00:04,000\nNiagara water attack impact.\n",
        encoding="utf-8",
    )
    job = build_video_job(video, time_range="00:00:00-00:00:10", topic="Water Attack")

    result = collect_narration(job, transcript_path=subtitle, blockers_dir=tmp_path / "blockers")

    assert result["status"] == "done"
    assert result["chunks"][0]["text"] == "Niagara water attack impact."
    assert result["chunks"][0]["source"] == "subtitle"
    assert result["blocker"] is None


def test_collect_narration_writes_blocker_when_whisper_requested_without_authorization(tmp_path):
    video = tmp_path / "lesson.mp4"
    video.write_bytes(b"fake video")
    job = build_video_job(
        video,
        time_range="00:00:00-00:00:10",
        topic="Water Attack",
        enabled_tiers=["whisper"],
    )

    result = collect_narration(job, transcript_path=None, blockers_dir=tmp_path / "blockers", allow_whisper=False)

    assert result["status"] == "blocked"
    assert result["chunks"] == []
    blocker_path = tmp_path / "blockers" / f"{job.job_id.replace('/', '_')}_transcription.md"
    assert blocker_path.exists()
    assert "- kind: video" in blocker_path.read_text(encoding="utf-8")
    assert json.loads(json.dumps(result, ensure_ascii=False)) == result
