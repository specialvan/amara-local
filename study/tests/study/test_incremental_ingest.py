import json
import zipfile

from study import cli
from study.store.retrieval import query_cards
from study.watch.incremental import run_incremental_ingest


def test_incremental_ingest_absorbs_new_docs_and_skips_existing(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    first_doc = source / "water.md"
    first_doc.write_text("# Water Attack\nCurl noise controls splash direction.", encoding="utf-8")
    state_path = tmp_path / "state.json"
    store_db = tmp_path / "study.sqlite"

    first = run_incremental_ingest(
        [source],
        state_path=state_path,
        work_dir=tmp_path / "work",
        store_db=store_db,
        reports_dir=tmp_path / "reports",
        blockers_dir=tmp_path / "blockers",
        asset_catalog_path=tmp_path / "assets.json",
    )
    second = run_incremental_ingest(
        [source],
        state_path=state_path,
        work_dir=tmp_path / "work",
        store_db=store_db,
        reports_dir=tmp_path / "reports",
        blockers_dir=tmp_path / "blockers",
        asset_catalog_path=tmp_path / "assets.json",
    )
    second_doc = source / "portal.md"
    second_doc.write_text("# Water Portal\nA circular water gate technique.", encoding="utf-8")
    third = run_incremental_ingest(
        [source],
        state_path=state_path,
        work_dir=tmp_path / "work",
        store_db=store_db,
        reports_dir=tmp_path / "reports",
        blockers_dir=tmp_path / "blockers",
        asset_catalog_path=tmp_path / "assets.json",
    )

    state = json.loads(state_path.read_text(encoding="utf-8"))

    assert first.new_items == 1
    assert first.cards_written == 1
    assert second.new_items == 0
    assert second.skipped_existing == 1
    assert second.cards_written == 0
    assert third.new_items == 1
    assert third.skipped_existing == 1
    assert len(state["items"]) == 2
    assert query_cards(store_db, "water portal", limit=1)[0].card.title == "Water Portal"


def test_incremental_ingest_cli_writes_summary_and_queue(tmp_path, capsys):
    source = tmp_path / "source"
    source.mkdir()
    (source / "asteroid.fbx").write_bytes(b"fbx")
    state_path = tmp_path / "state.json"
    queue_path = tmp_path / "queue.json"
    summary_path = tmp_path / "summary.json"
    catalog_path = tmp_path / "assets.json"

    exit_code = cli.main(
        [
            "ingest",
            "--incremental",
            "--source",
            str(source),
            "--state",
            str(state_path),
            "--queue-output",
            str(queue_path),
            "--summary-output",
            str(summary_path),
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--work-dir",
            str(tmp_path / "work"),
            "--reports-dir",
            str(tmp_path / "reports"),
            "--blockers-dir",
            str(tmp_path / "blockers"),
            "--asset-catalog",
            str(catalog_path),
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    queue = json.loads(queue_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert printed["new_items"] == 1
    assert summary["assets_cataloged"] == 1
    assert queue[0]["kind"] == "asset"
    assert catalog[0]["source"]["path"].endswith("asteroid.fbx")


def test_incremental_ingest_writes_blocker_for_unsupported_lightweight_pdf(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "lesson.pdf").write_bytes(b"%PDF-1.4")
    state_path = tmp_path / "state.json"
    blockers_dir = tmp_path / "blockers"

    summary = run_incremental_ingest(
        [source],
        state_path=state_path,
        work_dir=tmp_path / "work",
        store_db=tmp_path / "study.sqlite",
        reports_dir=tmp_path / "reports",
        blockers_dir=blockers_dir,
        asset_catalog_path=tmp_path / "assets.json",
    )

    state = json.loads(state_path.read_text(encoding="utf-8"))
    blocker_files = list(blockers_dir.glob("*.md"))

    assert summary.new_items == 1
    assert summary.cards_written == 0
    assert len(summary.blocker_paths) == 1
    assert len(blocker_files) == 1
    assert "unsupported lightweight item kind: pdf" in blocker_files[0].read_text(encoding="utf-8")
    assert state["items"][0]["status"] == "blocked"


def test_incremental_ingest_noop_run_keeps_existing_archive_summary(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "moon_attack.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("moon/MoonAttack.uproject", '{"FileVersion": 3, "Modules": [{"Name": "MoonAttack"}]}')

    reports_dir = tmp_path / "reports"
    common_args = {
        "state_path": tmp_path / "state.json",
        "work_dir": tmp_path / "work",
        "store_db": tmp_path / "study.sqlite",
        "reports_dir": reports_dir,
        "blockers_dir": tmp_path / "blockers",
        "asset_catalog_path": tmp_path / "assets.json",
    }

    first = run_incremental_ingest([source], **common_args)
    first_report = json.loads((reports_dir / "summary.json").read_text(encoding="utf-8"))
    second = run_incremental_ingest([source], **common_args)
    second_report = json.loads((reports_dir / "summary.json").read_text(encoding="utf-8"))

    assert first.archives_done == 1
    assert second.new_items == 0
    assert second.archives_done == 0
    assert first_report["archives_total"] == 1
    assert second_report == first_report
