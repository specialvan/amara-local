"""Environment diagnostics for Study ingestion tiers."""

from __future__ import annotations

import importlib.util
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from study.config import StudySettings

Which = Callable[[str], str | None]
HasModule = Callable[[str], bool]


@dataclass(frozen=True)
class DoctorReport:
    settings: StudySettings
    tools: dict[str, dict[str, object]]
    sources: list[dict[str, object]]
    blocked_capabilities: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "project_root": str(self.settings.project_root),
            "local_first": self.settings.local_first,
            "vlm_enabled": self.settings.enable_vlm,
            "external_api_enabled": self.settings.allow_external_api,
            "paths": {
                "work": str(self.settings.work_dir),
                "outputs": str(self.settings.outputs_dir),
                "store": str(self.settings.store_dir),
            },
            "sources": self.sources,
            "tools": self.tools,
            "blocked_capabilities": self.blocked_capabilities,
        }


def run_doctor(
    settings: StudySettings,
    *,
    which: Which = shutil.which,
    has_module: HasModule | None = None,
) -> DoctorReport:
    """Probe local dependencies without modifying source materials."""
    module_checker = has_module or _has_module
    tools = _probe_tools(which, module_checker)
    sources = [_source_status(path) for path in settings.source_dirs]
    blocked_capabilities = _blocked_capabilities(tools)
    return DoctorReport(
        settings=settings,
        tools=tools,
        sources=sources,
        blocked_capabilities=blocked_capabilities,
    )


def _probe_tools(which: Which, has_module: HasModule) -> dict[str, dict[str, object]]:
    unreal_path = which("UnrealEditor-Cmd") or which("UnrealEditor")
    return {
        "ffmpeg": _executable_check("ffmpeg", which("ffmpeg")),
        "faster_whisper": _module_check("faster_whisper", has_module("faster_whisper")),
        "paddleocr": _module_check("paddleocr", has_module("paddleocr")),
        "pytesseract": _module_check("pytesseract", has_module("pytesseract")),
        "tesseract": _executable_check("tesseract", which("tesseract")),
        "hython": _executable_check("hython", which("hython")),
        "unreal_editor": _executable_check("UnrealEditor-Cmd|UnrealEditor", unreal_path),
        "archive_7z": _executable_check("7z", which("7z")),
        "archive_zipfile": {
            "available": True,
            "kind": "python_module",
            "module": "zipfile",
            "detail": "built-in",
        },
    }


def _executable_check(command: str, path: str | None) -> dict[str, object]:
    return {
        "available": bool(path),
        "kind": "executable",
        "command": command,
        "path": path,
    }


def _module_check(module: str, available: bool) -> dict[str, object]:
    return {
        "available": available,
        "kind": "python_module",
        "module": module,
    }


def _source_status(path: Path) -> dict[str, object]:
    exists = path.exists()
    return {
        "path": str(path),
        "exists": exists,
        "readable": bool(exists and os.access(path, os.R_OK)),
        "writable": bool(exists and os.access(path, os.W_OK)),
        "write_policy": "must_not_modify",
    }


def _blocked_capabilities(tools: dict[str, dict[str, object]]) -> list[str]:
    blocked: list[str] = []
    if not tools["ffmpeg"]["available"] or not tools["faster_whisper"]["available"]:
        blocked.append("S11 whisper transcription")
    if not tools["ffmpeg"]["available"]:
        blocked.append("S12 frame sampling")
    if not _ocr_available(tools):
        blocked.append("S13 OCR")
    if not tools["hython"]["available"]:
        blocked.append("S07 Houdini .hip parsing")
    if not tools["unreal_editor"]["available"]:
        blocked.append("S08 UE .uproject parsing")
    if not tools["archive_7z"]["available"]:
        blocked.append("S06 7z project archive unpack")
    return blocked


def _ocr_available(tools: dict[str, dict[str, object]]) -> bool:
    has_paddle = bool(tools["paddleocr"]["available"])
    has_tesseract = bool(tools["pytesseract"]["available"] and tools["tesseract"]["available"])
    return has_paddle or has_tesseract


def _has_module(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None
