import json

from amara_local.acceptance import build_acceptance_pack, write_acceptance_pack


def test_build_acceptance_pack_marks_live_gates_missing_without_live_evidence(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    blocker_path.write_text("# Blocker\n\nconnection reset", encoding="utf-8")
    retrieval_path.write_text('[{"asset_path":"/Game/Props/SM_Chair"}]', encoding="utf-8")
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        live_execution=False,
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    assert statuses == {
        "G1 Boundary": "pass",
        "G2 Evidence": "partial",
        "G3 Retrieval": "pass",
        "G4 Knowledge": "pass",
        "G5 End-to-end": "not_passed",
        "G6 Quality": "pass",
        "G7 Reproducibility": "missing",
        "G8 Resilience": "pass",
    }
    assert pack["summary"]["overall_status"] == "not_ready"
    assert "live UE execution evidence is required" in pack["markdown"]


def test_write_acceptance_pack_outputs_markdown(tmp_path):
    output_path = tmp_path / "V1-acceptance-pack.md"
    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
    )

    written = write_acceptance_pack(pack, output_path)

    assert written == output_path
    markdown = output_path.read_text(encoding="utf-8")
    assert "# amara_local V1 Acceptance Pack" in markdown
    assert "| G5 End-to-end | not_passed |" in markdown

