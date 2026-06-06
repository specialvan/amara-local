"""Probe the local UE environment for the toon reproduction spike.

This script does not launch Unreal by default. It verifies the local project,
resolves EngineAssociation through the Windows registry when available, checks
expected engine plugin manifests, and parses the latest project log for a
headless smoke-test trail.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

try:
    import winreg
except ImportError:  # pragma: no cover - non-Windows fallback
    winreg = None


ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
DEFAULT_PROJECT = REPO_ROOT / "UE58McpProbe" / "UE58McpProbe.uproject"
DEFAULT_OUTPUT = ROOT / "local_ue_environment.latest.json"

PLUGIN_HINTS = {
    "ModelContextProtocol": "Engine/Plugins/Experimental/ModelContextProtocol/ModelContextProtocol.uplugin",
    "AllToolsets": "Engine/Plugins/Experimental/Toolsets/AllToolsets/AllToolsets.uplugin",
    "SequencerAnimMixerToolset": "Engine/Plugins/Experimental/Toolsets/SequencerAnimMixerToolset/SequencerAnimMixerToolset.uplugin",
    "MovieRenderPipeline": "Engine/Plugins/MovieScene/MovieRenderPipeline/MovieRenderPipeline.uplugin",
    "NiagaraMRQ": "Engine/Plugins/FX/NiagaraMRQ/NiagaraMRQ.uplugin",
}


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def registry_engine_dir(association: str) -> str | None:
    if winreg is None or not association:
        return None

    roots = [
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\EpicGames\Unreal Engine\{association}", "InstalledDirectory"),
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\EpicGames\Unreal Engine\{association}", "InstalledDirectory"),
    ]
    for hive, subkey, value_name in roots:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                value, _ = winreg.QueryValueEx(key, value_name)
                if value:
                    return str(value)
        except OSError:
            pass

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Epic Games\Unreal Engine\Builds") as key:
            value, _ = winreg.QueryValueEx(key, association)
            if value:
                return str(value)
    except OSError:
        pass

    return None


def path_check(path: Path | None) -> dict[str, Any]:
    return {
        "path": str(path) if path else None,
        "exists": bool(path and path.exists()),
    }


def build_version(engine_dir: Path | None) -> dict[str, Any] | None:
    if not engine_dir:
        return None
    version_path = engine_dir / "Engine" / "Build" / "Build.version"
    if not version_path.exists():
        return None
    return read_json(version_path)


def enabled_plugins(project_data: dict[str, Any]) -> list[str]:
    return [
        plugin["Name"]
        for plugin in project_data.get("Plugins", [])
        if plugin.get("Enabled", False)
    ]


def plugin_checks(engine_dir: Path | None, project_plugins: list[str]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    for name in project_plugins:
        hint = PLUGIN_HINTS.get(name)
        uplugin_path = (engine_dir / hint) if engine_dir and hint else None
        checks.append(
            {
                "name": name,
                "enabled_in_project": True,
                "uplugin_path": str(uplugin_path) if uplugin_path else None,
                "exists": bool(uplugin_path and uplugin_path.exists()),
            }
        )
    return checks


def latest_log(project_path: Path) -> Path | None:
    log_dir = project_path.parent / "Saved" / "Logs"
    if not log_dir.exists():
        return None
    logs = sorted(log_dir.glob("*.log"), key=lambda path: path.stat().st_mtime, reverse=True)
    return logs[0] if logs else None


def parse_log(log_path: Path | None) -> dict[str, Any]:
    if not log_path or not log_path.exists():
        return {
            "path": None,
            "exists": False,
            "last_write_time": None,
            "signals": {
                "engine_initialization": False,
                "model_context_protocol": False,
                "toolset_registry": False,
                "movie_render_pipeline_python": False,
                "cmd_quit": False,
                "clean_exit": False,
                "python_script_success": False,
                "smoke_probe_output": False,
                "sandbox_apply_output": False,
                "niagara_placeholder_output": False,
                "commandlet_result_zero": False,
            },
            "toolset_registry_count": 0,
            "error_summary": {
                "failure_error_count": 0,
                "game_feature_data_error": False,
            },
        }

    text = log_path.read_text(encoding="utf-8", errors="ignore")
    failure_match = re.search(r"Failure - (\d+) error", text)
    failure_error_count = int(failure_match.group(1)) if failure_match else 0
    signals = {
        "engine_initialization": "LogLoad: (Engine Initialization)" in text,
        "model_context_protocol": "LogModelContextProtocol" in text,
        "toolset_registry": "LogToolsetRegistry" in text,
        "movie_render_pipeline_python": "MovieRenderPipeline/Content/Python/init_unreal.py" in text,
        "cmd_quit": "Cmd: quit" in text,
        "clean_exit": bool(re.search(r"LogExit:|Engine exit requested|RequestExit", text)),
        "python_script_success": "Python script executed successfully" in text,
        "smoke_probe_output": "Amara toon smoke probe wrote" in text,
        "sandbox_apply_output": "Amara toon sequence sandbox report wrote" in text,
        "niagara_placeholder_output": "Amara toon Niagara placeholder report wrote" in text,
        "commandlet_result_zero": "PythonScriptCommandlet_0 finished execution (result 0)" in text,
    }
    return {
        "path": str(log_path),
        "exists": True,
        "last_write_time": dt.datetime.fromtimestamp(log_path.stat().st_mtime).isoformat(timespec="seconds"),
        "signals": signals,
        "toolset_registry_count": len(re.findall(r"LogToolsetRegistry:.*Registering Toolset", text)),
        "error_summary": {
            "failure_error_count": failure_error_count,
            "game_feature_data_error": "GameFeatureData" in text and "Asset manager settings" in text,
        },
    }


def smoke_status(report: dict[str, Any]) -> str:
    if not report["project"]["exists"]:
        return "project_missing"
    if not report["engine"]["installed_directory"]:
        return "engine_missing"
    if not report["engine"]["unreal_editor_cmd"]["exists"]:
        return "editor_missing"
    if any(not plugin["exists"] for plugin in report["engine_plugins"]):
        return "missing_required_plugins"
    if not report["latest_log"]["exists"]:
        return "no_log_evidence"

    signals = report["latest_log"]["signals"]
    errors = report["latest_log"]["error_summary"]
    if (
        signals["python_script_success"]
        and signals["clean_exit"]
        and signals["commandlet_result_zero"]
        and (
            signals["smoke_probe_output"]
            or signals["sandbox_apply_output"]
            or signals["niagara_placeholder_output"]
        )
    ):
        if signals["niagara_placeholder_output"] and errors["failure_error_count"] == 0:
            return "niagara_placeholders_created"
        if signals["sandbox_apply_output"] and errors["failure_error_count"] == 0:
            return "sequence_sandbox_applied"
        if errors["failure_error_count"] > 0:
            return "unreal_python_probe_passed_with_project_errors"
        return "ready_for_headless_spike"

    if all(
        signals[name]
        for name in [
            "engine_initialization",
            "model_context_protocol",
            "toolset_registry",
            "movie_render_pipeline_python",
        ]
    ):
        if signals["clean_exit"]:
            return "ready_for_headless_spike"
        return "partial_project_load_clean_exit_unproven"

    return "no_log_evidence"


def next_gates(status: str) -> list[str]:
    if status == "ready_for_headless_spike":
        return [
            "run_toon_dry_run_manifest",
            "create_game_amara_toon_sandbox",
            "run_three_shot_skip_render",
            "render_mrq_preview",
        ]
    if status == "sequence_sandbox_applied":
        return [
            "create_r0_niagara_primitives",
            "bind_primitives_to_sequences",
            "render_mrq_preview",
            "write_render_manifest_hashes",
        ]
    if status == "niagara_placeholders_created":
        return [
            "author_niagara_emitters_and_materials",
            "bind_primitives_to_sequences",
            "verify_timeline_presence",
            "render_mrq_preview",
            "write_render_manifest_hashes",
        ]
    if status == "partial_project_load_clean_exit_unproven":
        return [
            "rerun_headless_smoke_with_bounded_python_exit",
            "write_smoke_probe_json_from_inside_unreal",
            "then_run_toon_dry_run_manifest",
        ]
    if status == "unreal_python_probe_passed_with_project_errors":
        return [
            "fix_or_isolate_gamefeaturedata_asset_manager_error",
            "rerun_unreal_python_smoke_until_exit_code_zero",
            "then_run_toon_dry_run_manifest",
        ]
    return [
        "resolve_project_engine_or_plugin_gap",
        "rerun_probe_local_ue_environment",
    ]


def generate_report(project_path: Path) -> dict[str, Any]:
    project_data = read_json(project_path) if project_path.exists() else {}
    association = str(project_data.get("EngineAssociation", ""))
    engine_dir_raw = registry_engine_dir(association)
    engine_dir = Path(engine_dir_raw) if engine_dir_raw else None
    project_plugins = enabled_plugins(project_data)

    editor = engine_dir / "Engine" / "Binaries" / "Win64" / "UnrealEditor.exe" if engine_dir else None
    editor_cmd = engine_dir / "Engine" / "Binaries" / "Win64" / "UnrealEditor-Cmd.exe" if engine_dir else None
    report: dict[str, Any] = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "project": {
            "path": str(project_path),
            "exists": project_path.exists(),
            "engine_association": association,
            "enabled_plugins": project_plugins,
        },
        "engine": {
            "association": association,
            "installed_directory": str(engine_dir) if engine_dir else None,
            "build_version": build_version(engine_dir),
            "unreal_editor": path_check(editor),
            "unreal_editor_cmd": path_check(editor_cmd),
        },
        "engine_plugins": plugin_checks(engine_dir, project_plugins),
        "latest_log": parse_log(latest_log(project_path)),
        "smoke_status": "",
        "next_required_gates": [],
    }
    status = smoke_status(report)
    report["smoke_status"] = status
    report["next_required_gates"] = next_gates(status)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe local UE environment for toon spike readiness.")
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    parser.add_argument("--write", type=Path, default=None, help="Write JSON report to this path.")
    args = parser.parse_args()

    report = generate_report(args.project.resolve())
    output = json.dumps(report, ensure_ascii=False, indent=2)
    print(output)
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(output + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
