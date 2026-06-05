from study.align.timeline import align_video_timeline
from study.video.models import NarrationChunk, ScreenOcrEntry


def test_align_video_timeline_merges_overlapping_narration_and_ocr():
    narration = [
        NarrationChunk(
            t="00:00:01.000",
            end="00:00:05.000",
            text="Use curl noise to shape the Niagara water impact.",
        )
    ]
    ocr = [
        ScreenOcrEntry(
            t="00:00:02.000",
            frame_ref="frame://frame_0001.png",
            text="Curl Noise Strength 200",
            nodes=["Curl Noise"],
            params={"Strength": "200"},
            confidence=0.9,
        )
    ]

    steps = align_video_timeline(narration, ocr, vlm_notes=[])

    assert len(steps) == 1
    assert steps[0].confidence == "mid"
    assert steps[0].screen_ocr["nodes"] == ["Curl Noise"]
    assert steps[0].screen_ocr["params"] == {"Strength": "200"}
    assert "frame://frame_0001.png" in steps[0].evidence_refs


def test_align_video_timeline_marks_narration_only_as_low_confidence():
    narration = [NarrationChunk(t="00:00:01.000", end="00:00:05.000", text="Explain impact timing.")]

    steps = align_video_timeline(narration, [], vlm_notes=[])

    assert steps[0].confidence == "low"
    assert steps[0].screen_ocr == {}
