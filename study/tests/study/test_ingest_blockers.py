import json

from study.ingest.blockers import write_ingest_blocker
from study.store.models import IngestItem


def test_write_ingest_blocker_supports_file_suffix_and_inspection_metadata(tmp_path):
    item = IngestItem(
        item_id="archive-001",
        path=r"E:\panbaidu\course\archive.zip",
        kind="project_zip",
        content_hash="hash-archive",
    )
    file_path = tmp_path / "work" / "archive" / "fx" / "water.hip"

    blocker_path = write_ingest_blocker(
        item,
        tmp_path / "blockers",
        "hython is required",
        file_path=file_path,
        inspection_metadata={"inspection_confidence": "low", "nodes": ["/obj/water"]},
    )

    text = blocker_path.read_text(encoding="utf-8")

    assert blocker_path.parent == tmp_path / "blockers"
    assert blocker_path.name.startswith("archive-001-")
    assert blocker_path.suffix == ".md"
    assert "- source: `E:\\panbaidu\\course\\archive.zip`" in text
    assert "- kind: `project_zip`" in text
    assert "- content_hash: `hash-archive`" in text
    assert f"- file: `{file_path}`" in text
    assert "hython is required" in text
    assert "## Lightweight Inspection" in text
    assert json.dumps(
        {"inspection_confidence": "low", "nodes": ["/obj/water"]},
        ensure_ascii=False,
        indent=2,
    ) in text


def test_write_ingest_blocker_uses_item_id_without_file_path(tmp_path):
    item = IngestItem(
        item_id="doc-001",
        path=r"E:\panbaidu\course\lesson.pdf",
        kind="pdf",
        content_hash="hash-doc",
    )

    blocker_path = write_ingest_blocker(item, tmp_path / "blockers", "")

    assert blocker_path == tmp_path / "blockers" / "doc-001.md"
    assert "unspecified blocker" in blocker_path.read_text(encoding="utf-8")
