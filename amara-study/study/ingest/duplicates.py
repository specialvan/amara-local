"""Lightweight duplicate-directory evidence helpers."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class DirectoryDuplicateReport:
    left: str
    right: str
    status: str
    evidence_level: str
    left_count: int
    right_count: int
    common_count: int
    left_bytes: int
    right_bytes: int
    left_only: list[str]
    right_only: list[str]
    size_mismatches: list[dict[str, object]]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def compare_directory_layouts(left: str | Path, right: str | Path) -> DirectoryDuplicateReport:
    left_root = Path(left)
    right_root = Path(right)
    left_entries = _directory_entries(left_root)
    right_entries = _directory_entries(right_root)
    left_keys = set(left_entries)
    right_keys = set(right_entries)
    common_keys = left_keys & right_keys
    size_mismatches = [
        {
            "relative_path": key,
            "left_size": left_entries[key],
            "right_size": right_entries[key],
        }
        for key in sorted(common_keys)
        if left_entries[key] != right_entries[key]
    ]
    left_only = sorted(left_keys - right_keys)
    right_only = sorted(right_keys - left_keys)
    status = "layout_size_match" if not left_only and not right_only and not size_mismatches else "different"
    return DirectoryDuplicateReport(
        left=str(left_root),
        right=str(right_root),
        status=status,
        evidence_level="relative_path_ext_size",
        left_count=len(left_entries),
        right_count=len(right_entries),
        common_count=len(common_keys),
        left_bytes=sum(left_entries.values()),
        right_bytes=sum(right_entries.values()),
        left_only=left_only,
        right_only=right_only,
        size_mismatches=size_mismatches,
    )


def _directory_entries(root: Path) -> dict[str, int]:
    if not root.exists():
        return {}
    entries: dict[str, int] = {}
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root).as_posix()
        entries[relative] = path.stat().st_size
    return entries
