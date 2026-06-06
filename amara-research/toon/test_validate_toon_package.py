from __future__ import annotations

import hashlib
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
