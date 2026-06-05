"""Project archive unpacking into the local work directory."""

from __future__ import annotations

import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from study.ingest.inventory import classify_path, sha256_file


@dataclass(frozen=True)
class UnpackedFile:
    relative_path: str
    path: Path
    kind: str


@dataclass(frozen=True)
class UnpackResult:
    source_path: Path
    extract_dir: Path
    status: str
    project_files: list[UnpackedFile] = field(default_factory=list)
    blocker: str | None = None


def unpack_project_archive(source_archive: str | Path, work_dir: str | Path) -> UnpackResult:
    archive_path = Path(source_archive)
    extract_dir = Path(work_dir) / _archive_work_name(archive_path)
    extract_dir.mkdir(parents=True, exist_ok=True)

    if archive_path.suffix.lower() != ".zip":
        return UnpackResult(
            source_path=archive_path,
            extract_dir=extract_dir,
            status="blocked",
            blocker=f"unsupported archive type: {archive_path.suffix}",
        )

    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            destination = _safe_destination(extract_dir, member.filename)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as src, destination.open("wb") as dst:
                dst.write(src.read())

    return UnpackResult(
        source_path=archive_path,
        extract_dir=extract_dir,
        status="done",
        project_files=_list_project_files(extract_dir),
    )


def _archive_work_name(path: Path) -> str:
    digest = sha256_file(path).split(":", 1)[1][:16]
    return f"{path.stem}-{digest}"


def _safe_destination(root: Path, member_name: str) -> Path:
    destination = (root / member_name).resolve()
    resolved_root = root.resolve()
    if not destination.is_relative_to(resolved_root):
        raise ValueError(f"archive member escapes extraction root: {member_name}")
    return destination


def _list_project_files(extract_dir: Path) -> list[UnpackedFile]:
    files: list[UnpackedFile] = []
    for path in sorted(item for item in extract_dir.rglob("*") if item.is_file()):
        kind = classify_path(path)
        if kind in {"project_file", "doc", "pdf", "subtitle"}:
            files.append(
                UnpackedFile(
                    relative_path=path.relative_to(extract_dir).as_posix(),
                    path=path,
                    kind=kind,
                )
            )
    return files
