"""Project archive unpacking into the local work directory."""

from __future__ import annotations

import zipfile
from dataclasses import dataclass, field
from importlib import import_module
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

    suffix = archive_path.suffix.lower()
    if suffix not in {".zip", ".7z"}:
        return UnpackResult(
            source_path=archive_path,
            extract_dir=extract_dir,
            status="blocked",
            blocker=f"unsupported archive type: {archive_path.suffix}",
        )

    if suffix == ".zip":
        _extract_zip(archive_path, extract_dir)
    else:
        blocker = _extract_7z(archive_path, extract_dir)
        if blocker:
            return UnpackResult(
                source_path=archive_path,
                extract_dir=extract_dir,
                status="blocked",
                blocker=blocker,
            )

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


def _extract_zip(archive_path: Path, extract_dir: Path) -> None:
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            destination = _safe_destination(extract_dir, member.filename)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as src, destination.open("wb") as dst:
                dst.write(src.read())


def _extract_7z(archive_path: Path, extract_dir: Path) -> str | None:
    try:
        py7zr = import_module("py7zr")
    except ImportError:
        return "py7zr is required to unpack .7z archives"

    with py7zr.SevenZipFile(archive_path) as archive:
        for member_name in archive.getnames():
            _safe_destination(extract_dir, member_name)
        archive.extractall(path=extract_dir)
    return None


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
