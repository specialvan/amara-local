import json
from pathlib import Path

from ue5_mangju_pipeline.cli import main


def test_cli_validate_ue5_context_passes_valid_context(tmp_path: Path, monkeypatch, capsys) -> None:
    context_path = tmp_path / "context.json"
    context_path.write_text(
        json.dumps(
            {
                "level_sequence_path": "/Game/Cinematics/LS_Comic_Main",
                "niagara_asset_map": {
                    "sword_aura": "/Game/VFX/NS_SwordAura",
                    "trail": "/Game/VFX/NS_Trail",
                    "ink": "/Game/VFX/NS_Ink",
                },
                "render_preset_map": {
                    "preview": "/Game/MRQ/Preset_Preview",
                    "final": "/Game/MRQ/Preset_Final",
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    report_path = tmp_path / "report.json"

    monkeypatch.setattr(
        "sys.argv",
        [
            "prog",
            "validate-ue5-context",
            "--live-context-json",
            str(context_path),
            "--output",
            str(report_path),
        ],
    )

    exit_code = main()
    payload = json.loads(capsys.readouterr().out.strip())

    assert exit_code == 0
    assert payload["status"] == "pass"
    assert report_path.exists()


def test_cli_validate_ue5_context_fails_invalid_context(tmp_path: Path, monkeypatch, capsys) -> None:
    context_path = tmp_path / "context_invalid.json"
    context_path.write_text(
        json.dumps({"niagara_asset_map": {}, "render_preset_map": {}}, ensure_ascii=False),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "sys.argv",
        [
            "prog",
            "validate-ue5-context",
            "--live-context-json",
            str(context_path),
        ],
    )

    exit_code = main()
    payload = json.loads(capsys.readouterr().out.strip())

    assert exit_code == 2
    assert payload["status"] == "fail"
    assert payload["error_count"] >= 1

