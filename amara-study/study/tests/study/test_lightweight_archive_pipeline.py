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


def test_archive_pipeline_catalogs_ue_asset_filename_archives_without_heavy_media(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "moon_fx.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("FX/NM_Lightning.uasset", b"uasset")
        archive.writestr("FX/preview.mp4", b"video bytes stay deferred")
    queue = build_ingest_queue(scan_inventory([source]))

    summary = learn_project_archives(
        queue,
        work_dir=tmp_path / "work",
        store_db=tmp_path / "study.sqlite",
        reports_dir=tmp_path / "reports",
        blockers_dir=tmp_path / "blockers",
        asset_catalog_path=tmp_path / "asset_catalog.json",
    )

    asset_catalog = json.loads((tmp_path / "asset_catalog.json").read_text(encoding="utf-8"))
    archive_report = json.loads(next((tmp_path / "reports").glob("*.archive_report.json")).read_text(encoding="utf-8"))

    assert summary.archives_done == 1
    assert summary.archives_blocked == 0
    assert summary.assets_cataloged == 1
    assert summary.blocker_paths == []
    assert not list((tmp_path / "blockers").glob("*.md"))
    assert asset_catalog[0]["type"] == "UEAssetFilename"
    assert "asset.uasset" in asset_catalog[0]["tags"]
    assert "asset.ue_filename" in asset_catalog[0]["tags"]
    assert asset_catalog[0]["source"]["path"].endswith("NM_Lightning.uasset")
    assert "preview.mp4" not in json.dumps(asset_catalog, ensure_ascii=False)
    assert len(archive_report["assets"]) == 1


def test_archive_pipeline_removes_stale_empty_archive_blocker_when_archive_becomes_useful(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "moon_fx.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("FX/NM_Lightning.uasset", b"uasset")
    queue = build_ingest_queue(scan_inventory([source]))
    item = queue[0]
    blockers_dir = tmp_path / "blockers"
    blockers_dir.mkdir()
    stale_blocker = blockers_dir / f"{item.item_id}.md"
    stale_blocker.write_text(
        "\n".join(
            [
                f"# Blocker: {item.item_id}",
                "",
                f"- source: `{item.path}`",
                "- kind: `project_zip`",
                f"- content_hash: `{item.content_hash}`",
                "",
                "## Reason",
                "",
                "no lightweight project or document files found in archive",
            ]
        ),
        encoding="utf-8",
    )

    summary = learn_project_archives(
        queue,
        work_dir=tmp_path / "work",
        store_db=tmp_path / "study.sqlite",
        reports_dir=tmp_path / "reports",
        blockers_dir=blockers_dir,
        asset_catalog_path=tmp_path / "asset_catalog.json",
    )

    assert summary.archives_done == 1
    assert summary.blocker_paths == []
    assert not stale_blocker.exists()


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


def test_archive_pipeline_houdini_blocker_includes_best_effort_inspection(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "houdini.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("fx/water_attack.hip", b"\x00/obj/water_attack\x00popnet\x00curlnoise\x00")
    queue = build_ingest_queue(scan_inventory([source]))

    summary = learn_project_archives(
        queue,
        work_dir=tmp_path / "work",
        store_db=tmp_path / "study.sqlite",
        reports_dir=tmp_path / "reports",
        blockers_dir=tmp_path / "blockers",
        asset_catalog_path=tmp_path / "asset_catalog.json",
    )

    blocker_text = next((tmp_path / "blockers").glob("*.md")).read_text(encoding="utf-8")

    assert summary.archives_blocked == 1
    assert summary.cards_written == 0
    assert "hython is required" in blocker_text
    assert "best_effort_strings" in blocker_text
    assert "/obj/water_attack" in blocker_text
    assert "popnet" in blocker_text


def test_archive_pipeline_learns_text_layer_pdf_documents(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "course_docs.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("docs/water_attack_guide.pdf", _minimal_pdf_bytes("Water Attack Guide", "Foam masks shape impact."))
    queue = build_ingest_queue(scan_inventory([source]))
    store_db = tmp_path / "study.sqlite"

    summary = learn_project_archives(
        queue,
        work_dir=tmp_path / "work",
        store_db=store_db,
        reports_dir=tmp_path / "reports",
        blockers_dir=tmp_path / "blockers",
        asset_catalog_path=tmp_path / "asset_catalog.json",
    )

    store = StudyStore(store_db)
    loaded_cards = [store.get_card(card_id) for card_id in summary.card_ids]

    assert summary.archives_done == 1
    assert summary.archives_blocked == 0
    assert summary.cards_written == 1
    assert loaded_cards[0] is not None
    assert loaded_cards[0].source["kind"] == "pdf"
    assert "Foam masks shape impact." in loaded_cards[0].narration[0]["text"]


def _minimal_pdf_bytes(*lines: str) -> bytes:
    text_ops = "\n".join(f"({line}) Tj" for line in lines)
    stream = f"BT /F1 12 Tf 72 720 Td {text_ops} ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    payload = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(payload))
        payload.extend(f"{index} 0 obj\n".encode("ascii"))
        payload.extend(obj)
        payload.extend(b"\nendobj\n")
    xref_offset = len(payload)
    payload.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    payload.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        payload.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    payload.extend(
        f"trailer << /Root 1 0 R /Size {len(objects) + 1} >>\nstartxref\n{xref_offset}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(payload)
