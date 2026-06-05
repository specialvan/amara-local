import json

from study import cli
from study.feedback.learning import record_feedback
from study.store.models import TechniqueCard
from study.store.sqlite_store import StudyStore


def test_video_acceptance_pack_renders_vsg_statuses(tmp_path, capsys):
    summary = tmp_path / "phase_v1_summary.json"
    summary.write_text(
        json.dumps(
            {
                "status": "done",
                "card_id": "video/Water_Attack/abc123",
                "narration_chunks": 1,
                "ocr_entries": 1,
                "timeline_steps": 1,
                "vsg_statuses": {
                    "VSG1": "pass",
                    "VSG2": "pass",
                    "VSG3": "pass",
                    "VSG4": "pass",
                    "VSG5": "pass",
                    "VSG6": "pending_feedback",
                    "VSG7": "pending_audit",
                },
                "cost": {"video_minutes": 0.167, "ocr_entries": 1, "vlm_calls": 0},
                "blockers": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    output = tmp_path / "VIDEO-V1-acceptance-pack.md"

    exit_code = cli.main(
        [
            "video",
            "acceptance-pack",
            "--summary",
            str(summary),
            "--output",
            str(output),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    markdown = output.read_text(encoding="utf-8")

    assert exit_code == 0
    assert payload["output"] == str(output)
    assert payload["vsg_statuses"]["VSG5"] == "pass"
    assert "| `VSG5` | `pass` |" in markdown
    assert "video/Water_Attack/abc123" in markdown


def test_video_acceptance_pack_promotes_feedback_and_audit_evidence(tmp_path, capsys):
    card_id = "video/Water_Attack/abc123"
    summary = _summary_json(tmp_path, card_id=card_id)
    store_db = tmp_path / "study.sqlite"
    store = StudyStore(store_db)
    store.initialize()
    store.upsert_card(
        TechniqueCard(
            card_id=card_id,
            title="Water Attack",
            source={"kind": "video", "path": "lesson.mp4"},
            content_hash="deferred:video:lesson",
            technique_tags=["fx.water_attack"],
            narration=[{"t": "00:00:01.000", "text": "Niagara water attack"}],
            screen_ocr=[{"t": "00:00:02.000", "text": "Curl Noise Strength 200"}],
            executable_confidence="mid",
        )
    )
    record_feedback(
        store_db,
        card_id=card_id,
        template_id="niagara.water_attack",
        used=True,
        review_passed=True,
    )
    audit_json = tmp_path / "STUDY-audit.json"
    audit_json.write_text(json.dumps({"status": "pass"}, ensure_ascii=False), encoding="utf-8")
    output = tmp_path / "VIDEO-V1-acceptance-pack.md"

    exit_code = cli.main(
        [
            "video",
            "acceptance-pack",
            "--summary",
            str(summary),
            "--output",
            str(output),
            "--store-db",
            str(store_db),
            "--audit-json",
            str(audit_json),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    markdown = output.read_text(encoding="utf-8")

    assert exit_code == 0
    assert payload["vsg_statuses"]["VSG6"] == "pass"
    assert payload["vsg_statuses"]["VSG7"] == "pass"
    assert "| `VSG6` | `pass` | feedback uses=1 review_passes=1 |" in markdown
    assert "| `VSG7` | `pass` | audit status=pass |" in markdown


def _summary_json(tmp_path, *, card_id: str) -> object:
    summary = tmp_path / "phase_v1_summary.json"
    summary.write_text(
        json.dumps(
            {
                "status": "done",
                "card_id": card_id,
                "narration_chunks": 1,
                "ocr_entries": 1,
                "timeline_steps": 1,
                "vsg_statuses": {
                    "VSG1": "pass",
                    "VSG2": "pass",
                    "VSG3": "pass",
                    "VSG4": "pass",
                    "VSG5": "pass",
                    "VSG6": "pending_feedback",
                    "VSG7": "pending_audit",
                },
                "cost": {"video_minutes": 0.167, "ocr_entries": 1, "vlm_calls": 0},
                "blockers": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return summary
