from study.cards.video import build_video_card
from study.video.models import NarrationChunk, ScreenOcrEntry, TimelineStep
from study.video.queue import build_video_job


def test_build_video_card_uses_mid_confidence_when_narration_and_ocr_exist(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    job = build_video_job(
        source,
        time_range="00:00:00-00:00:10",
        topic="Water Attack",
        linked_project_card_id="project/58_Water_Attack/d8b00992a090",
    )
    narration = [NarrationChunk(t="00:00:01.000", end="00:00:05.000", text="Niagara water attack impact.")]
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
    timeline = [
        TimelineStep(
            t_start="00:00:01.000",
            t_end="00:00:05.000",
            narration=narration[0].text,
            screen_ocr={"nodes": ["Curl Noise"], "params": {"Strength": "200"}},
            confidence="mid",
            evidence_refs=["frame://frame_0001.png"],
        )
    ]

    card = build_video_card(job, narration=narration, screen_ocr=ocr, timeline=timeline)

    assert card.card_id.startswith("video/Water_Attack/")
    assert card.executable_confidence == "mid"
    assert "fx.water_attack" in card.technique_tags
    assert "ue.niagara" in card.technique_tags
    assert card.maps_to_templates == ["niagara.water_attack", "niagara.fx_system", "houdini.noise_controls"]
    assert card.project_graph["linked_project_card_id"] == "project/58_Water_Attack/d8b00992a090"
    assert card.screen_ocr[0]["nodes"] == ["Curl Noise"]


def test_build_video_card_keeps_narration_only_low_confidence(tmp_path):
    source = tmp_path / "lesson.mp4"
    source.write_bytes(b"fake video")
    job = build_video_job(source, time_range="00:00:00-00:00:10", topic="Timing")
    narration = [NarrationChunk(t="00:00:01.000", end="00:00:02.000", text="Discuss timing only.")]

    card = build_video_card(job, narration=narration, screen_ocr=[], timeline=[])

    assert card.executable_confidence == "low"
    assert card.maps_to_templates == []
