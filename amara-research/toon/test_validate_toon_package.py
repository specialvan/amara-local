from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

import validate_toon_package as validator


def _report_for(path: Path, sha256: str) -> dict:
    return {
        "outputs": {
            "files": [
                {
                    "path": str(path),
                    "size_bytes": path.stat().st_size,
                    "sha256": sha256,
                }
            ]
        }
    }


def test_output_file_hash_check_accepts_matching_sha256(tmp_path: Path) -> None:
    output = tmp_path / "frame.png"
    output.write_bytes(b"amara-toon-frame")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()

    validator.check_output_file_hashes(_report_for(output, digest), "test gate")


def test_output_file_hash_check_rejects_mismatched_sha256(tmp_path: Path) -> None:
    output = tmp_path / "frame.png"
    output.write_bytes(b"amara-toon-frame")
    report = _report_for(output, "0" * 64)

    with pytest.raises(SystemExit, match="hash mismatch"):
        validator.check_output_file_hashes(report, "test gate")


def test_documented_output_hash_check_accepts_current_hash(tmp_path: Path) -> None:
    digest = hashlib.sha256(b"render").hexdigest()
    (tmp_path / "report.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": digest}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"S19 hash {digest}\n", encoding="utf-8")

    validator.check_documented_output_hashes(
        [{"report": "report.json", "references": {"README.md": 1}}],
        root=tmp_path,
    )


def test_documented_output_hash_check_rejects_stale_hash(tmp_path: Path) -> None:
    current_digest = hashlib.sha256(b"current-render").hexdigest()
    stale_digest = hashlib.sha256(b"stale-render").hexdigest()
    (tmp_path / "report.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": current_digest}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"S19 hash {stale_digest}\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="documented output hash missing"):
        validator.check_documented_output_hashes(
            [{"report": "report.json", "references": {"README.md": 1}}],
            root=tmp_path,
        )


def test_documented_sha256_registry_accepts_registered_hash(tmp_path: Path) -> None:
    digest = hashlib.sha256(b"registered").hexdigest()
    (tmp_path / "evidence.latest.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": digest}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"documented {digest}\n", encoding="utf-8")

    validator.check_documented_sha256_values_are_registered(root=tmp_path)


def test_documented_sha256_registry_rejects_unregistered_hash(tmp_path: Path) -> None:
    registered = hashlib.sha256(b"registered").hexdigest()
    stale = hashlib.sha256(b"stale").hexdigest()
    (tmp_path / "evidence.latest.json").write_text(
        json.dumps({"outputs": {"files": [{"sha256": registered}]}}),
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(f"documented {stale}\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="unregistered SHA-256"):
        validator.check_documented_sha256_values_are_registered(root=tmp_path)


def test_markdown_local_link_check_accepts_existing_relative_targets(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "target.md").write_text("target\n", encoding="utf-8")
    (docs / "README.md").write_text(
        "\n".join(
            [
                "[target](../target.md)",
                "[target anchor](../target.md#section)",
                "[external](https://example.com/review)",
                "[page anchor](#local-section)",
            ]
        ),
        encoding="utf-8",
    )

    validator.check_markdown_local_links(root=tmp_path)


def test_markdown_local_link_check_rejects_missing_relative_target(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("[missing](missing.md)\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="broken markdown local links"):
        validator.check_markdown_local_links(root=tmp_path)


def test_markdown_link_validation_root_includes_research_handoff() -> None:
    validation_root = validator.markdown_link_validation_root()

    assert validation_root == validator.ROOT.parent
    assert (validation_root / "OPUS_REVIEW_HANDOFF.md").is_file()


def test_closure_review_signals_do_not_pin_variable_counts() -> None:
    closure = validator.ROOT / "reviews/opus/2026-06-06-toon-review-closure.md"
    text = closure.read_text(encoding="utf-8")

    for signal in [
        "MARKDOWN LOCAL LINKS OK",
        "DOCUMENTED OUTPUT HASHES OK",
        "DOCUMENTED SHA-256 REGISTRY OK",
    ]:
        assert signal in text
    assert not re.search(r"(OK count=\d+|\b\d+\s+passed\b)", text)
