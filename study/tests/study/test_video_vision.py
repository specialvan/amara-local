import json

from study.video.queue import build_video_job
from study.vision.ocr import load_ocr_json
from study.vision.sampler import build_ffmpeg_sample_command, write_sample_manifest


def test_build_ffmpeg_sample_command_is_bounded(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    frames_dir = tmp_path / "frames"
    job = build_video_job(source, time_range="00:01:00-00:01:10", topic="Water Attack")

    command = build_ffmpeg_sample_command(job, frames_dir=frames_dir, fps=0.5, max_frames=6)

    assert command[:4] == ["ffmpeg", "-y", "-ss", "00:01:00.000"]
    assert "-t" in command
    assert "00:00:10.000" in command
    assert str(frames_dir / "frame_%04d.png") in command


def test_write_sample_manifest_records_no_continuous_frame_claim(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    frames = [tmp_path / "frames" / "frame_0001.png", tmp_path / "frames" / "frame_0002.png"]
    for frame in frames:
        frame.parent.mkdir(parents=True, exist_ok=True)
        frame.write_bytes(b"png")
    job = build_video_job(source, time_range="00:00:00-00:00:10", topic="Water Attack")
    manifest = tmp_path / "sample_manifest.json"

    write_sample_manifest(job, frames, manifest, fps=0.5, max_frames=6)

    payload = json.loads(manifest.read_text(encoding="utf-8"))
    assert payload["sampling_mode"] == "bounded_keyframes"
    assert payload["frames_sampled"] == 2
    assert payload["continuous_frames"] is False


def test_load_ocr_json_normalizes_nodes_and_params(tmp_path):
    ocr_json = tmp_path / "ocr.json"
    ocr_json.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "t": "00:00:02.000",
                        "frame_ref": "frame://frame_0001.png",
                        "text": "Curl Noise Strength 200 Emitter Update",
                        "confidence": 0.88,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    entries = load_ocr_json(ocr_json)

    assert entries[0].text == "Curl Noise Strength 200 Emitter Update"
    assert "Curl Noise" in entries[0].nodes
    assert entries[0].params == {"Strength": "200"}


def test_sample_frames_with_ffmpeg_uses_runner_and_discovers_frames(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    frames_dir = tmp_path / "frames"
    job = build_video_job(source, time_range="00:00:00-00:00:10", topic="Water Attack")

    def fake_runner(command, check, capture_output, text):
        frames_dir.mkdir(parents=True, exist_ok=True)
        (frames_dir / "frame_0001.png").write_bytes(b"png")
        return type("Result", (), {"stdout": "", "stderr": "", "returncode": 0})()

    from study.vision.sampler import sample_frames_with_ffmpeg

    frames = sample_frames_with_ffmpeg(job, frames_dir=frames_dir, runner=fake_runner)

    assert frames == [frames_dir / "frame_0001.png"]


def test_ocr_frame_with_tesseract_uses_local_runner(tmp_path):
    frame = tmp_path / "frame_0001.png"
    frame.write_bytes(b"png")

    def fake_runner(command, check, capture_output, text, encoding):
        return type("Result", (), {"stdout": "Curl Noise Strength 200", "stderr": "", "returncode": 0})()

    from study.vision.ocr import ocr_frame_with_tesseract

    entry = ocr_frame_with_tesseract(frame, t="00:00:02.000", runner=fake_runner)

    assert entry.text == "Curl Noise Strength 200"
    assert entry.params == {"Strength": "200"}
