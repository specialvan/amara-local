"""Lightweight engineering-file inspection."""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ProjectFileInspection:
    path: Path
    project_type: str
    tools: list[str]
    status: str
    metadata: dict[str, object] = field(default_factory=dict)
    blocker: str = ""


def inspect_project_file(path: str | Path, *, hython_available: bool | None = None) -> ProjectFileInspection:
    project_path = Path(path)
    suffix = project_path.suffix.lower()
    if suffix == ".uproject":
        return _inspect_uproject(project_path)
    if suffix in {".usd", ".usda", ".usdc"}:
        return _inspect_usd(project_path)
    if suffix in {".hip", ".hiplc", ".hipnc", ".hda"}:
        return _inspect_houdini(project_path, hython_available=hython_available)
    if suffix == ".liquigen":
        return _inspect_liquigen(project_path)
    return ProjectFileInspection(
        path=project_path,
        project_type="unknown",
        tools=[],
        status="blocked",
        blocker=f"unsupported project file type: {suffix}",
    )


def _inspect_uproject(path: Path) -> ProjectFileInspection:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    modules = [item.get("Name", "") for item in payload.get("Modules", []) if isinstance(item, dict)]
    plugins_enabled = [
        item.get("Name", "")
        for item in payload.get("Plugins", [])
        if isinstance(item, dict) and bool(item.get("Enabled"))
    ]
    return ProjectFileInspection(
        path=path,
        project_type="ue_project",
        tools=["UE5"],
        status="done",
        metadata={
            "engine_association": payload.get("EngineAssociation", ""),
            "file_version": payload.get("FileVersion"),
            "modules": [name for name in modules if name],
            "plugins_enabled": [name for name in plugins_enabled if name],
        },
    )


def _inspect_usd(path: Path) -> ProjectFileInspection:
    header = path.read_text(encoding="utf-8", errors="replace")[:1000]
    return ProjectFileInspection(
        path=path,
        project_type="usd",
        tools=["USD"],
        status="done",
        metadata={"header": header},
    )


def _inspect_houdini(path: Path, *, hython_available: bool | None) -> ProjectFileInspection:
    has_hython = shutil.which("hython") is not None if hython_available is None else hython_available
    if not has_hython:
        return ProjectFileInspection(
            path=path,
            project_type="houdini",
            tools=["Houdini"],
            status="blocked",
            metadata={"file_size": path.stat().st_size},
            blocker="hython is required for trustworthy Houdini .hip/.hda node graph extraction",
        )
    return ProjectFileInspection(
        path=path,
        project_type="houdini",
        tools=["Houdini"],
        status="blocked",
        metadata={"file_size": path.stat().st_size},
        blocker="hython integration is not implemented in the lightweight inspector",
    )


def _inspect_liquigen(path: Path) -> ProjectFileInspection:
    data = path.read_bytes()
    strings = _printable_strings(data)
    metadata: dict[str, object] = {
        "file_size": path.stat().st_size,
        "strings": strings[:100],
    }
    if "app_id" in strings:
        app_id_index = strings.index("app_id")
        if app_id_index + 1 < len(strings):
            metadata["app_id"] = strings[app_id_index + 1]
    if "app_version" in strings:
        version_index = strings.index("app_version")
        if version_index + 1 < len(strings):
            metadata["app_version"] = strings[version_index + 1]
    return ProjectFileInspection(
        path=path,
        project_type="liquigen",
        tools=["LiquiGen"],
        status="done",
        metadata=metadata,
    )


def _printable_strings(data: bytes) -> list[str]:
    matches = re.findall(rb"[\x20-\x7E]{3,80}", data)
    return [match.decode("ascii", errors="ignore") for match in matches]
