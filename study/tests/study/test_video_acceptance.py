import json

from study import cli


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
