import json
import zipfile

from study.ingest.inventory import scan_inventory
from study.ingest.lightweight_pipeline import learn_project_archives
from study.ingest.queue import build_ingest_queue
from study.store.sqlite_store import StudyStore


def test_lightweight_archive_pipeline_learns_cards_catalogs_assets_and_writes_blocker(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    good_archive = source / "water_attack.zip"
    with zipfile.ZipFile(good_archive, "w") as archive:
        archive.writestr(
            "water/58_Water_Attack.liquigen",
            b"\x00app_id\x00liquigen\x00app_version\x001.0.0-pre-release",
        )
        archive.writestr("water/notes.md", "# Water Attack\nCurl noise shapes splash direction.")
    empty_archive = source / "asset_only.zip"
    with zipfile.ZipFile(empty_archive, "w") as archive:
        archive.writestr("asset/preview.jpg", b"jpg")
    unknown_archive = source / "unknown_only.zip"
    with zipfile.ZipFile(unknown_archive, "w") as archive:
        archive.writestr("unknown/blob.bin", b"bin")
    queue = build_ingest_queue(scan_inventory([source]))
    store_db = tmp_path / "study.sqlite"
    reports_dir = tmp_path / "reports"
    blockers_dir = tmp_path / "blockers"

    summary = learn_project_archives(
        queue,
        work_dir=tmp_path / "work",
        store_db=store_db,
        reports_dir=reports_dir,
        blockers_dir=blockers_dir,
        asset_catalog_path=tmp_path / "asset_catalog.json",
    )

    store = StudyStore(store_db)
    loaded_cards = [store.get_card(card_id) for card_id in summary.card_ids]

    asset_catalog = json.loads((tmp_path / "asset_catalog.json").read_text(encoding="utf-8"))

    assert summary.archives_total == 3
    assert summary.archives_done == 2
    assert summary.archives_blocked == 1
    assert summary.cards_written == 2
    assert summary.assets_cataloged == 1
    assert {card.executable_confidence for card in loaded_cards if card is not None} == {"high", "low"}
    assert asset_catalog[0]["source"]["path"].endswith("preview.jpg")
    assert (reports_dir / "summary.json").exists()
    assert len(list(reports_dir.glob("*.archive_report.json"))) == 3
    blocker_files = list(blockers_dir.glob("*.md"))
    assert len(blocker_files) == 1
    assert "no lightweight project or document files" in blocker_files[0].read_text(encoding="utf-8")


def test_learn_archives_cli_processes_queue_json(tmp_path, capsys):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "moon.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("moon/MoonAttack.uproject", '{"FileVersion": 3, "Modules": [{"Name": "MoonAttack"}]}')
    queue = build_ingest_queue(scan_inventory([source]))
    queue_path = tmp_path / "queue.json"
    queue_path.write_text(
        json.dumps([item.model_dump(mode="json") for item in queue], ensure_ascii=False),
        encoding="utf-8",
    )

    from study import cli

    exit_code = cli.main(
        [
            "learn-archives",
            "--queue-json",
            str(queue_path),
            "--work-dir",
            str(tmp_path / "work"),
            "--store-db",
            str(tmp_path / "study.sqlite"),
            "--reports-dir",
            str(tmp_path / "reports"),
            "--blockers-dir",
            str(tmp_path / "blockers"),
            "--asset-catalog",
            str(tmp_path / "asset_catalog.json"),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["archives_total"] == 1
    assert payload["cards_written"] == 1


def test_archive_pipeline_writes_distinct_blockers_for_multiple_files(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "houdini.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("fx/a.hiplc", b"a")
        archive.writestr("fx/b.hiplc", b"b")
    queue = build_ingest_queue(scan_inventory([source]))

    summary = learn_project_archives(
        queue,
        work_dir=tmp_path / "work",
        store_db=tmp_path / "study.sqlite",
        reports_dir=tmp_path / "reports",
        blockers_dir=tmp_path / "blockers",
        asset_catalog_path=tmp_path / "asset_catalog.json",
    )

    blocker_names = sorted(path.name for path in (tmp_path / "blockers").glob("*.md"))

    assert summary.archives_blocked == 1
    assert len(summary.blocker_paths) == 2
    assert len(blocker_names) == 2
    assert blocker_names[0] != blocker_names[1]
