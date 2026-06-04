import zipfile
from pathlib import Path

from study.ingest.inventory import classify_path, scan_inventory, summarize_inventory
from study.ingest.queue import build_ingest_queue
from study.ingest.unpack import unpack_project_archive
from study.parse.documents import extract_document_text


def test_s04_inventory_classifies_engineering_docs_assets_and_media(tmp_path):
    source_a = tmp_path / "source_a"
    source_b = tmp_path / "source_b"
    source_a.mkdir()
    source_b.mkdir()
    files = {
        source_a / "58_Water_Attack.zip": b"zip-placeholder",
        source_a / "MoonAttack.uproject": b'{"FileVersion": 3}',
        source_a / "notes.md": "# Water Attack\nUse curl noise.",
        source_a / "lesson.srt": "1\n00:00:01,000 --> 00:00:02,000\nhello",
        source_a / "asteroid.fbx": b"fbx",
        source_a / "preview.mp4": b"video",
        source_b / "duplicate_notes.md": "# Water Attack\nUse curl noise.",
    }
    for path, content in files.items():
        if isinstance(content, str):
            path.write_text(content, encoding="utf-8")
        else:
            path.write_bytes(content)

    records = scan_inventory([source_a, source_b])
    by_name = {Path(record.path).name: record for record in records}
    summary = summarize_inventory(records)

    assert by_name["58_Water_Attack.zip"].kind == "project_zip"
    assert by_name["MoonAttack.uproject"].kind == "project_file"
    assert by_name["notes.md"].kind == "doc"
    assert by_name["lesson.srt"].kind == "subtitle"
    assert by_name["asteroid.fbx"].kind == "asset"
    assert by_name["preview.mp4"].kind == "video"
    assert by_name["preview.mp4"].content_hash.startswith("deferred:video:")
    assert by_name["notes.md"].content_hash == by_name["duplicate_notes.md"].content_hash
    assert summary["total_files"] == 7
    assert summary["duplicates"] == 1


def test_s05_lightweight_queue_dedupes_and_skips_heavy_media_by_default(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "attack.zip").write_bytes(b"project")
    (source / "attack.md").write_text("project notes", encoding="utf-8")
    (source / "copy.md").write_text("project notes", encoding="utf-8")
    (source / "movie.mp4").write_bytes(b"video")
    records = scan_inventory([source])

    queue = build_ingest_queue(records)

    assert [Path(item.path).name for item in queue] == ["attack.zip", "attack.md"]
    assert all(item.status == "pending" for item in queue)
    assert all(Path(item.path).suffix != ".mp4" for item in queue)


def test_lightweight_queue_can_defer_and_skip_large_archives(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    small_zip = source / "small.zip"
    large_zip = source / "large.zip"
    small_zip.write_bytes(b"small")
    large_zip.write_bytes(b"large-archive")

    records = scan_inventory([source], defer_large_bytes=5)
    by_name = {Path(record.path).name: record for record in records}
    queue = build_ingest_queue(records, max_bytes=5)

    assert by_name["large.zip"].kind == "project_zip"
    assert by_name["large.zip"].content_hash.startswith("deferred:large:")
    assert [Path(item.path).name for item in queue] == ["small.zip"]


def test_s06_project_zip_unpacks_to_work_and_lists_project_files(tmp_path):
    source_zip = tmp_path / "source" / "58_Water_Attack.zip"
    source_zip.parent.mkdir()
    with zipfile.ZipFile(source_zip, "w") as archive:
        archive.writestr("58_Water_Attack/scene.hip", "hip payload")
        archive.writestr("58_Water_Attack/scene.liquigen", "liquigen payload")
        archive.writestr("58_Water_Attack/material.usd", "usd payload")
        archive.writestr("58_Water_Attack/readme.txt", "doc payload")
    work_dir = tmp_path / "study" / "work"

    result = unpack_project_archive(source_zip, work_dir)

    assert source_zip.exists()
    assert result.status == "done"
    assert result.extract_dir.is_relative_to(work_dir)
    assert sorted(file.kind for file in result.project_files) == ["doc", "project_file", "project_file", "project_file"]
    assert sorted(file.relative_path for file in result.project_files) == [
        "58_Water_Attack/material.usd",
        "58_Water_Attack/readme.txt",
        "58_Water_Attack/scene.hip",
        "58_Water_Attack/scene.liquigen",
    ]


def test_lightweight_document_extraction_reads_text_without_media_transcription(tmp_path):
    document = tmp_path / "water_attack_notes.md"
    document.write_text("# Water Attack\n\n- Curl noise controls splash direction.\n", encoding="utf-8")

    extracted = extract_document_text(document)

    assert extracted.kind == "doc"
    assert extracted.title == "Water Attack"
    assert "Curl noise controls splash direction" in extracted.text


def test_classify_path_marks_audio_and_video_as_heavy_media():
    assert classify_path(Path("lesson.mp4")) == "video"
    assert classify_path(Path("voice.wav")) == "audio"
