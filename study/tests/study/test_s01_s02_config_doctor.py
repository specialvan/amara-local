import json
from importlib import import_module
from pathlib import Path

from study import cli
from study.config import DEFAULT_SOURCE_DIRS, StudySettings
from study.doctor import run_doctor


def test_s01_required_study_modules_are_importable():
    module_names = [
        "study.ingest",
        "study.parse",
        "study.transcribe",
        "study.vision",
        "study.align",
        "study.cards",
        "study.assets",
        "study.store",
        "study.watch",
        "study.feedback",
        "study.cli",
    ]

    for module_name in module_names:
        assert import_module(module_name)


def test_s02_default_settings_are_local_first_and_stay_inside_study(tmp_path):
    settings = StudySettings.from_project_root(tmp_path)

    assert settings.local_first is True
    assert settings.enable_vlm is False
    assert settings.allow_external_api is False
    assert settings.project_root == tmp_path
    assert settings.work_dir == tmp_path / "study" / "work"
    assert settings.outputs_dir == tmp_path / "study" / "outputs"
    assert settings.store_dir == tmp_path / "study" / "store"
    assert tuple(str(path).replace("\\", "/") for path in settings.source_dirs) == DEFAULT_SOURCE_DIRS


def test_s02_doctor_reports_tools_and_source_path_status(tmp_path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source_dir, tmp_path / "missing"])

    def fake_which(name: str) -> str | None:
        return f"C:/tools/{name}.exe" if name in {"ffmpeg", "7z", "tesseract"} else None

    def fake_has_module(name: str) -> bool:
        return name == "pytesseract"

    report = run_doctor(settings, which=fake_which, has_module=fake_has_module)
    payload = report.to_dict()

    assert payload["local_first"] is True
    assert payload["external_api_enabled"] is False
    assert payload["tools"]["ffmpeg"]["available"] is True
    assert payload["tools"]["archive_7z"]["available"] is True
    assert payload["tools"]["pytesseract"]["available"] is True
    assert payload["tools"]["faster_whisper"]["available"] is False
    assert payload["sources"][0]["exists"] is True
    assert payload["sources"][0]["readable"] is True
    assert payload["sources"][1]["exists"] is False
    assert "S11 whisper transcription" in payload["blocked_capabilities"]


def test_s02_cli_doctor_json_outputs_report(tmp_path, capsys):
    exit_code = cli.main(["doctor", "--project-root", str(tmp_path), "--json"])

    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert exit_code == 0
    assert payload["project_root"] == str(tmp_path)
    assert payload["paths"]["work"] == str(tmp_path / "study" / "work")
    assert "ffmpeg" in payload["tools"]
