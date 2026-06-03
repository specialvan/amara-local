import json
from pathlib import Path

from ue5_mangju_pipeline.cli import main


def test_cli_apply_ue5_accepts_bridge_and_live_context(tmp_path: Path, monkeypatch, capsys) -> None:
    bundle_path = tmp_path / "bundle.json"
    context_path = tmp_path / "context.json"

    bundle_path.write_text(
        json.dumps(
            {
                "project": {
                    "trace_id": "trace_cli_apply_001",
                    "blueprint": {"animation_states": []},
                    "sequencer": {"tracks": []},
                    "niagara": {"systems": []},
                    "render_jobs": {},
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    context_path.write_text(
        json.dumps(
            {
                "level_sequence_path": "/Game/Cinematics/LS_Test",
                "niagara_asset_map": {"ink": "/Game/VFX/NS_Ink"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "sys.argv",
        [
            "prog",
            "apply-ue5",
            "--bundle",
            str(bundle_path),
            "--bridge-module",
            "ue5_mangju_pipeline.integrations.ue5.unreal_live_bridge_project",
            "--disable-bridge",
            "--live-context-json",
            str(context_path),
        ],
    )

    exit_code = main()
    captured = capsys.readouterr().out.strip()
    payload = json.loads(captured)

    assert exit_code == 0
    assert payload["trace_id"] == "trace_cli_apply_001"
    assert payload["mode"] == "dry_run"

