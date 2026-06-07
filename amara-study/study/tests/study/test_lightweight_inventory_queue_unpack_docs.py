import zipfile
import sys
import types
from pathlib import Path

import pytest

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


def test_s06_project_7z_unpacks_with_py7zr_and_lists_project_files(tmp_path, monkeypatch):
    source_7z = tmp_path / "source" / "MoonAttack.7z"
    source_7z.parent.mkdir()
    source_7z.write_bytes(b"fake-7z")
    work_dir = tmp_path / "study" / "work"

    class FakeSevenZipFile:
        def __init__(self, archive_path):
            self.archive_path = Path(archive_path)

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def getnames(self):
            return ["MoonAttack/MoonAttack.uproject", "MoonAttack/readme.txt"]

        def extractall(self, path):
            root = Path(path)
            (root / "MoonAttack").mkdir(parents=True)
            (root / "MoonAttack" / "MoonAttack.uproject").write_text('{"FileVersion": 3}', encoding="utf-8")
            (root / "MoonAttack" / "readme.txt").write_text("attack notes", encoding="utf-8")

    monkeypatch.setitem(sys.modules, "py7zr", types.SimpleNamespace(SevenZipFile=FakeSevenZipFile))

    result = unpack_project_archive(source_7z, work_dir)

    assert result.status == "done"
    assert result.extract_dir.is_relative_to(work_dir)
    assert sorted(file.kind for file in result.project_files) == ["doc", "project_file"]
    assert sorted(file.relative_path for file in result.project_files) == [
        "MoonAttack/MoonAttack.uproject",
        "MoonAttack/readme.txt",
    ]


def test_s06_project_7z_rejects_members_that_escape_work_dir(tmp_path, monkeypatch):
    source_7z = tmp_path / "source" / "unsafe.7z"
    source_7z.parent.mkdir()
    source_7z.write_bytes(b"fake-7z")

    class FakeSevenZipFile:
        def __init__(self, archive_path):
            self.archive_path = Path(archive_path)

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def getnames(self):
            return ["../escape.txt"]

        def extractall(self, path):
            raise AssertionError("unsafe archive should be rejected before extraction")

    monkeypatch.setitem(sys.modules, "py7zr", types.SimpleNamespace(SevenZipFile=FakeSevenZipFile))

    with pytest.raises(ValueError, match="archive member escapes extraction root"):
        unpack_project_archive(source_7z, tmp_path / "study" / "work")


def test_lightweight_document_extraction_reads_text_without_media_transcription(tmp_path):
    document = tmp_path / "water_attack_notes.md"
    document.write_text("# Water Attack\n\n- Curl noise controls splash direction.\n", encoding="utf-8")

    extracted = extract_document_text(document)

    assert extracted.kind == "doc"
    assert extracted.title == "Water Attack"
    assert "Curl noise controls splash direction" in extracted.text


def test_lightweight_document_extraction_reads_gb18030_chinese_notes(tmp_path):
    document = tmp_path / "water_attack_notes.txt"
    document.write_bytes("# 水攻击\n\nCurl Noise 控制水花方向。\n".encode("gb18030"))

    extracted = extract_document_text(document)

    assert extracted.kind == "doc"
    assert extracted.title == "水攻击"
    assert "控制水花方向" in extracted.text
    assert "\ufffd" not in extracted.text


def test_lightweight_html_extraction_uses_visible_text_without_scripts_or_markup(tmp_path):
    document = tmp_path / "water_attack.html"
    document.write_text(
        """
        <!doctype html>
        <html>
          <head>
            <title>Browser Title</title>
            <style>.hidden { display: none; }</style>
            <script>console.log("do not learn");</script>
          </head>
          <body>
            <h1>Water Attack Guide</h1>
            <p>Curl noise controls splash direction.</p>
          </body>
        </html>
        """,
        encoding="utf-8",
    )

    extracted = extract_document_text(document)

    assert extracted.kind == "doc"
    assert extracted.title == "Water Attack Guide"
    assert "Curl noise controls splash direction." in extracted.text
    assert "<h1>" not in extracted.text
    assert "console.log" not in extracted.text
    assert "display: none" not in extracted.text


def test_lightweight_document_extraction_rejects_empty_text_documents(tmp_path):
    document = tmp_path / "empty_notes.txt"
    document.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="no lightweight document text"):
        extract_document_text(document)


def test_lightweight_document_extraction_rejects_generated_engine_artifacts(tmp_path):
    document = (
        tmp_path
        / "AzielArts_Material 5.6"
        / "Saved"
        / "ShaderDebugInfo"
        / "PCD3D_SM6"
        / "WorldGridMaterial_hash"
        / "Default"
        / "DDCKey-Editor.txt"
    )
    document.parent.mkdir(parents=True)
    document.write_text("MATSM_HASH_PCD3D_SM6_FNiagaraVertexFactoryExportCS0_0", encoding="utf-8")

    with pytest.raises(ValueError, match="generated engine artifact"):
        extract_document_text(document)


@pytest.mark.parametrize(
    "relative_path",
    [
        "Binaries/Win64/BuildReceipt.txt",
        "Build/Windows/FileOpenOrder.txt",
        ".vs/AzielArts/v17/BrowseDatabase.txt",
    ],
)
def test_lightweight_document_extraction_rejects_generated_engine_artifact_roots(tmp_path, relative_path):
    document = tmp_path / "AzielArts_Material 5.6" / relative_path
    document.parent.mkdir(parents=True)
    document.write_text("Generated Unreal build artifact, not technique evidence.", encoding="utf-8")

    with pytest.raises(ValueError, match="generated engine artifact"):
        extract_document_text(document)


def test_lightweight_document_extraction_rejects_disclaimer_documents(tmp_path):
    document = tmp_path / "免责声明.txt"
    document.write_text(
        "【免责声明】资源仅用于学习和研究使用，不得用于任何商业或者非法用途。",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="non-technique disclaimer"):
        extract_document_text(document)


@pytest.mark.parametrize(
    ("filename", "text"),
    [
        ("면책조항.txt", "면책조항: 이 자료는 학습 목적으로만 제공되며 저작권 보호를 받습니다."),
        ("免責事項.txt", "免責事項: この資料は学習目的のみで提供され、著作権で保護されています。"),
    ],
)
def test_lightweight_document_extraction_rejects_korean_and_japanese_disclaimer_documents(
    tmp_path, filename, text
):
    document = tmp_path / filename
    document.write_text(text, encoding="utf-8")

    with pytest.raises(ValueError, match="non-technique disclaimer"):
        extract_document_text(document)


def test_lightweight_pdf_extraction_reads_text_layer_without_ocr(tmp_path):
    document = tmp_path / "water_attack_guide.pdf"
    _write_minimal_pdf(document, "Water Attack Guide", "Curl noise controls splash direction.")

    extracted = extract_document_text(document)

    assert extracted.kind == "pdf"
    assert extracted.title == "water_attack_guide"
    assert "Water Attack Guide" in extracted.text
    assert "Curl noise controls splash direction." in extracted.text


def test_lightweight_pdf_extraction_ignores_non_text_streams(tmp_path):
    document = tmp_path / "image_only.pdf"
    _write_minimal_pdf(document, "ignored placeholder")
    payload = document.read_bytes().replace(b"BT /F1 12 Tf 72 720 Td ", b"")
    payload = payload.replace(b" ET", b"")
    document.write_bytes(payload)

    with pytest.raises(ValueError, match="pdf text extraction failed"):
        extract_document_text(document)


def test_lightweight_pdf_extraction_filters_encoded_gibberish_chunks(tmp_path):
    document = tmp_path / "mixed_text.pdf"
    _write_minimal_pdf(document, "Useful VAT Heading", "Àÿþ ÝÞ Æ ê«|ÓÉ*µÉË Ã ¥kZ^¼è«")

    extracted = extract_document_text(document)

    assert "Useful VAT Heading" in extracted.text
    assert "Àÿþ" not in extracted.text


def test_classify_path_marks_audio_and_video_as_heavy_media():
    assert classify_path(Path("lesson.mp4")) == "video"
    assert classify_path(Path("voice.wav")) == "audio"


def _write_minimal_pdf(path: Path, *lines: str) -> None:
    text_ops = "\n".join(f"({line}) Tj" for line in lines)
    stream = f"BT /F1 12 Tf 72 720 Td {text_ops} ET".encode("latin-1")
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
    path.write_bytes(bytes(payload))
