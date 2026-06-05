import json

from study import cli
from study.ingest.duplicates import compare_directory_layouts


def test_compare_directory_layouts_reports_layout_size_match(tmp_path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    (left / "sop").mkdir(parents=True)
    (right / "sop").mkdir(parents=True)
    (left / "sop" / "lesson01.mp4").write_bytes(b"video")
    (right / "sop" / "lesson01.mp4").write_bytes(b"video")
    (left / "notes.txt").write_text("same", encoding="utf-8")
    (right / "notes.txt").write_text("same", encoding="utf-8")

    report = compare_directory_layouts(left, right)

    assert report.status == "layout_size_match"
    assert report.evidence_level == "relative_path_ext_size"
    assert report.left_count == 2
    assert report.right_count == 2
    assert report.common_count == 2
    assert report.left_only == []
    assert report.right_only == []
    assert report.size_mismatches == []


def test_compare_directory_layouts_reports_differences(tmp_path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "lesson01.mp4").write_bytes(b"video")
    (right / "lesson01.mp4").write_bytes(b"different")
    (right / "extra.mp4").write_bytes(b"extra")

    report = compare_directory_layouts(left, right)

    assert report.status == "different"
    assert report.common_count == 1
    assert report.left_only == []
    assert report.right_only == ["extra.mp4"]
    assert report.size_mismatches == [
        {"relative_path": "lesson01.mp4", "left_size": 5, "right_size": 9}
    ]


def test_compare_dirs_cli_writes_json_report(tmp_path, capsys):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "a.mp4").write_bytes(b"x")
    (right / "a.mp4").write_bytes(b"x")
    output = tmp_path / "report.json"

    exit_code = cli.main(
        [
            "compare-dirs",
            "--left",
            str(left),
            "--right",
            str(right),
            "--output",
            str(output),
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    written = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert printed["status"] == "layout_size_match"
    assert written["status"] == "layout_size_match"
