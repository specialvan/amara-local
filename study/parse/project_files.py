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
    local_manifest = _scan_ue_project_manifest(path.parent)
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
            **local_manifest,
        },
    )


def _scan_ue_project_manifest(project_dir: Path, *, limit: int = 200) -> dict[str, object]:
    config_files = _relative_files(project_dir / "Config", project_dir, {".ini"}, limit=limit)
    plugin_descriptors = _relative_files(project_dir / "Plugins", project_dir, {".uplugin"}, limit=limit)
    ue_asset_paths = _relative_files(project_dir / "Content", project_dir, {".uasset", ".umap"}, limit=None)
    ue_assets = [
        {
            "relative_path": relative_path,
            "type": "map" if Path(relative_path).suffix.lower() == ".umap" else "asset",
        }
        for relative_path in ue_asset_paths[:limit]
    ]
    asset_summary = {
        "asset": sum(1 for path in ue_asset_paths if Path(path).suffix.lower() == ".uasset"),
        "map": sum(1 for path in ue_asset_paths if Path(path).suffix.lower() == ".umap"),
    }
    return {
        "config_files": config_files,
        "plugin_descriptors": plugin_descriptors,
        "ue_assets": ue_assets,
        "ue_assets_count": len(ue_asset_paths),
        "ue_assets_limit": limit,
        "ue_assets_truncated": len(ue_asset_paths) > limit,
        "asset_summary": asset_summary,
    }


def _relative_files(root: Path, project_dir: Path, suffixes: set[str], *, limit: int | None) -> list[str]:
    if not root.exists():
        return []
    files = [
        path.relative_to(project_dir).as_posix()
        for path in sorted(item for item in root.rglob("*") if item.is_file())
        if path.suffix.lower() in suffixes
    ]
    return files[:limit] if limit is not None else files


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
