import json
import zipfile
from pathlib import Path

from study import cli


def test_inventory_cli_writes_inventory_summary_and_lightweight_queue(tmp_path, capsys):
    source = tmp_path / "source"
    source.mkdir()
    (source / "attack.zip").write_bytes(b"project")
    (source / "notes.md").write_text("# Notes\nTechnique detail.", encoding="utf-8")
    (source / "lesson.mp4").write_bytes(b"heavy media")
    inventory_output = tmp_path / "inventory.json"
    summary_output = tmp_path / "summary.json"
    queue_output = tmp_path / "queue.json"

    exit_code = cli.main(
        [
            "inventory",
            "--project-root",
            str(tmp_path),
            "--source",
            str(source),
            "--output",
            str(inventory_output),
            "--summary-output",
            str(summary_output),
            "--queue-output",
            str(queue_output),
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    inventory = json.loads(inventory_output.read_text(encoding="utf-8"))
    summary = json.loads(summary_output.read_text(encoding="utf-8"))
    queue = json.loads(queue_output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert printed["summary"]["total_files"] == 3
    assert summary["by_kind"]["video"] == 1
    assert len(inventory) == 3
    assert [Path(item["path"]).name for item in queue] == ["attack.zip", "notes.md"]


def test_extract_doc_cli_writes_lightweight_text_payload(tmp_path, capsys):
    document = tmp_path / "notes.md"
    document.write_text("# Water Attack\n\nCurl noise detail.", encoding="utf-8")
    output = tmp_path / "doc.json"

    exit_code = cli.main(["extract-doc", "--path", str(document), "--output", str(output), "--json"])

    printed = json.loads(capsys.readouterr().out)
    payload = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert printed["title"] == "Water Attack"
    assert payload["kind"] == "doc"
    assert "Curl noise detail" in payload["text"]


def test_inspect_project_cli_writes_lightweight_project_payload(tmp_path, capsys):
    project_file = tmp_path / "MoonAttack.uproject"
    project_file.write_text('{"FileVersion": 3, "Modules": [{"Name": "MoonAttack"}]}', encoding="utf-8")
    output = tmp_path / "project.json"

    exit_code = cli.main(["inspect-project", "--path", str(project_file), "--output", str(output), "--json"])

    printed = json.loads(capsys.readouterr().out)
    payload = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert printed["project_type"] == "ue_project"
    assert payload["metadata"]["modules"] == ["MoonAttack"]


def test_unpack_project_cli_writes_project_file_listing(tmp_path, capsys):
    archive_path = tmp_path / "attack.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("attack/scene.usd", "#usda 1.0")
        archive.writestr("attack/readme.txt", "notes")
    output = tmp_path / "unpack.json"
    work_dir = tmp_path / "work"

    exit_code = cli.main(
        [
            "unpack-project",
            "--archive",
            str(archive_path),
            "--work-dir",
            str(work_dir),
            "--output",
            str(output),
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    payload = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert printed["status"] == "done"
    assert sorted(item["relative_path"] for item in payload["project_files"]) == [
        "attack/readme.txt",
        "attack/scene.usd",
    ]
