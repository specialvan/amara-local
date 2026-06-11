"""Run the S44 BuildPlugin gate for the NDC runtime C++ helper.

This probe runs outside Unreal. It packages/builds the project plugin directly
with RunUAT BuildPlugin so the S43 helper source has a concrete build gate.
On this machine the expected result is still a UE 5.8 toolchain blocker before
helper compilation, not compiled-helper or runtime Data Channel evidence.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
TOON_ROOT = ROOT / "toon"

DEFAULT_OUTPUT = TOON_ROOT / "ue_ndc_runtime_cpp_helper_build.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s44/s44_ndc_runtime_cpp_helper_build.json"
DEFAULT_PACKAGE_DIR = ROOT / "outputs/toon/ndc/s44/AmaraToonNiagaraAuthoring_BuildPluginProbe"
DEFAULT_S43 = TOON_ROOT / "ue_ndc_runtime_cpp_helper_source.latest.json"
DEFAULT_RUNUAT = Path("G:/SteamLibrary/UE_5.8/Engine/Build/BatchFiles/RunUAT.bat")

PROJECT_FILE = ROOT / "UE58McpProbe/UE58McpProbe.uproject"
PLUGIN_UPLUGIN = ROOT / (
    "UE58McpProbe/Plugins/AmaraToonNiagaraAuthoring/"
    "AmaraToonNiagaraAuthoring.uplugin"
)
PLUGIN_NAME = "AmaraToonNiagaraAuthoring"
MODULE_NAME = "AmaraToonNiagaraAuthoring"
HELPER_FUNCTION = "ProbeNdcRawChannelWriterRouteJson"
ROUTE_ID = "cpp_raw_channel_create_writer"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plugin_enabled_in_project(project_file: Path) -> bool:
    if not project_file.is_file():
        return False
    project = load_json(project_file)
    for plugin in project.get("Plugins", []):
        if plugin.get("Name") == PLUGIN_NAME:
            return bool(plugin.get("Enabled"))
    return False


def s43_source_entry(report: dict[str, Any], path: Path) -> dict[str, Any]:
    summary = report["summary"]
    helper = report["helper_source"]
    return {
        "exists": path.is_file(),
        "path": norm(path),
        "evidence_level": summary["highest_evidence_level"],
        "plugin_name": helper["plugin_name"],
        "module_name": helper["module_name"],
        "helper_function_name": summary["helper_function_name"],
        "recommended_route_id": summary["recommended_route_id"],
        "payload_count": summary["payload_count"],
        "expected_event_count": summary["expected_event_count"],
        "required_symbols_detected": summary["required_symbols_detected"],
        "raw_asset_get_call_detected": summary["raw_asset_get_call_detected"],
        "create_writer_call_detected": summary["create_writer_call_detected"],
        "positive_count_guard_detected": summary["positive_count_guard_detected"],
        "compiled_helper_available": summary["compiled_helper_available"],
        "python_function_available": summary["python_function_available"],
        "runtime_writer_created": summary["runtime_writer_created"],
        "runtime_data_channel_receipt": summary["runtime_data_channel_receipt"],
        "frames_rendered": summary["frames_rendered"],
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def installed_msvc_versions() -> list[str]:
    roots = [
        Path("D:/vs2022/VC/Tools/MSVC"),
        Path("C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Tools/MSVC"),
        Path("C:/Program Files/Microsoft Visual Studio/2022/Professional/VC/Tools/MSVC"),
        Path("C:/Program Files/Microsoft Visual Studio/2022/Enterprise/VC/Tools/MSVC"),
        Path("C:/Program Files (x86)/Microsoft Visual Studio/2019/BuildTools/VC/Tools/MSVC"),
        Path("C:/Program Files/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC"),
    ]
    versions: list[str] = []
    for root in roots:
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if child.is_dir():
                    versions.append(norm(child))
    return versions


def clang_cl_found() -> bool:
    if shutil.which("clang-cl.exe") or shutil.which("clang-cl"):
        return True
    candidates = [
        Path("D:/vs2022/VC/Tools/Llvm/x64/bin/clang-cl.exe"),
        Path("C:/Program Files/Microsoft Visual Studio/2022/BuildTools/VC/Tools/Llvm/x64/bin/clang-cl.exe"),
    ]
    return any(path.is_file() for path in candidates)


def toolchain_scan() -> dict[str, Any]:
    roots = [
        Path("C:/Program Files (x86)/Microsoft Visual Studio/2019/BuildTools"),
        Path("D:/vs2022"),
        Path("C:/Program Files/Microsoft Visual Studio/2022/BuildTools"),
    ]
    return {
        "vswhere_paths": [norm(path) for path in roots if path.exists()],
        "installed_msvc_versions": installed_msvc_versions(),
        "clang_cl_found": clang_cl_found(),
    }


def latest_msvc_version(scan: dict[str, Any]) -> str | None:
    versions = []
    for path_text in scan.get("installed_msvc_versions", []):
        match = re.search(r"(\d+\.\d+\.\d+)$", path_text)
        if match:
            versions.append(match.group(1))
    return sorted(versions)[-1] if versions else None


def clean_package_dir(package_dir: Path) -> None:
    resolved = package_dir.resolve()
    outputs_root = (ROOT / "outputs").resolve()
    if not str(resolved).startswith(str(outputs_root)):
        raise RuntimeError(f"Refusing to clean package dir outside outputs: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)


def excerpt_lines(output: str) -> list[str]:
    interesting = [
        "Parsing command line:",
        "Reading plugin from",
        "Building plugin for host platforms",
        "Running:",
        "Visual Studio is installed",
        "UnrealBuildTool has banned",
        "Please install a different toolchain",
        "Result:",
        "ExitCode=",
        "AutomationTool exiting",
        "BUILD FAILED",
    ]
    lines: list[str] = []
    for line in output.splitlines():
        clean = line.strip()
        if clean and any(marker in clean for marker in interesting):
            lines.append(clean)
    return lines[:20]


def run_buildplugin(runuat: Path, package_dir: Path) -> dict[str, Any]:
    clean_package_dir(package_dir)
    display_command = [
        str(runuat),
        "BuildPlugin",
        f"-Plugin={norm(PLUGIN_UPLUGIN)}",
        f"-Package={norm(package_dir)}",
        "-TargetPlatforms=Win64",
        "-Rocket",
    ]
    completed = subprocess.run(
        ["cmd.exe", "/c", *display_command],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=int(os.environ.get("AMARA_TOON_S44_BUILD_TIMEOUT_SECONDS", "120")),
    )
    combined = "\n".join(
        part for part in [completed.stdout, completed.stderr] if part
    )
    return {
        "display_command": display_command,
        "exit_code": completed.returncode,
        "combined_output": combined,
        "log_excerpt": excerpt_lines(combined),
        "package_output_dir": package_dir,
    }


def build_report() -> dict[str, Any]:
    s43_path = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_CPP_HELPER_SOURCE_REPORT", str(DEFAULT_S43)))
    output_package_dir = Path(os.environ.get("AMARA_TOON_S44_BUILDPLUGIN_PACKAGE_DIR", str(DEFAULT_PACKAGE_DIR)))
    runuat = Path(os.environ.get("AMARA_UE58_RUNUAT", str(DEFAULT_RUNUAT)))
    s43 = load_json(s43_path)
    scan = toolchain_scan()
    build = run_buildplugin(runuat, output_package_dir)
    combined = build["combined_output"]
    installed_msvc = latest_msvc_version(scan)
    toolchain_blocker = (
        "valid C++ toolchain" in combined
        or "banned the MSVC" in combined
        or "14.50.35717" in combined
    )
    banned_range = "14.40.0-14.43.99999" in combined
    required_hint_match = re.search(r"14\.50\.\d+", combined)
    required_hint = required_hint_match.group(0) if required_hint_match else "14.50.35717"
    build_succeeded = build["exit_code"] == 0
    helper_compile_reached = build_succeeded and not toolchain_blocker
    primary_blocker = None
    if not build_succeeded:
        if toolchain_blocker:
            version_text = installed_msvc or "the installed MSVC toolchain"
            primary_blocker = (
                "RunUAT BuildPlugin invoked UnrealBuildTool for "
                f"{PLUGIN_NAME}, but UE 5.8 rejected {version_text} before helper compilation."
            )
        else:
            primary_blocker = "RunUAT BuildPlugin failed before compiled-helper evidence was available."

    s43_source = s43_source_entry(s43, s43_path)
    payload_count = int(s43_source["payload_count"])
    expected_event_count = int(s43_source["expected_event_count"])
    evidence = (
        "ndc_runtime_cpp_helper_buildplugin_compiled"
        if build_succeeded
        else "ndc_runtime_cpp_helper_buildplugin_toolchain_blocked"
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": False,
        "engine_version": s43.get("engine_version", "unknown"),
        "mode": "ndc_runtime_cpp_helper_build",
        "plan_trace_id": s43["plan_trace_id"],
        "styleboard_id": s43["styleboard_id"],
        "source_reports": {
            "s43_ndc_runtime_cpp_helper_source": s43_source,
        },
        "target": {
            **s43["target"],
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
        },
        "build_gate": {
            "contract_version": "toon-ndc-runtime-cpp-helper-build-v1",
            "implementation_surface": "runuat_buildplugin_compile_gate",
            "plugin_name": PLUGIN_NAME,
            "module_name": MODULE_NAME,
            "helper_function_name": HELPER_FUNCTION,
            "recommended_route_id": ROUTE_ID,
            "plugin_enabled_in_project": plugin_enabled_in_project(PROJECT_FILE),
            "build_tool": "RunUAT BuildPlugin",
            "runuat_path": norm(runuat),
            "plugin_uplugin_path": norm(PLUGIN_UPLUGIN.relative_to(ROOT)),
            "package_output_dir": norm(output_package_dir.relative_to(ROOT)),
            "target_platforms": ["Win64"],
            "build_command": " ".join(build["display_command"]),
            "build_attempted": True,
            "build_succeeded": build_succeeded,
            "exit_code": build["exit_code"],
            "ubt_invoked": "UnrealBuildTool" in combined,
            "helper_compile_reached": helper_compile_reached,
            "compiled_helper_available": build_succeeded,
            "python_function_available": False,
            "toolchain_scan": scan,
            "toolchain_blocker_detected": toolchain_blocker,
            "banned_msvc_range_detected": banned_range,
            "required_toolchain_hint": required_hint,
            "log_excerpt": build["log_excerpt"],
            "primary_blocker": primary_blocker,
        },
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 1,
            "payload_count": payload_count,
            "expected_event_count": expected_event_count,
            "helper_function_name": HELPER_FUNCTION,
            "recommended_route_id": ROUTE_ID,
            "build_attempted": True,
            "build_succeeded": build_succeeded,
            "build_exit_code": build["exit_code"],
            "ubt_invoked": "UnrealBuildTool" in combined,
            "toolchain_blocker_detected": toolchain_blocker,
            "banned_msvc_range_detected": banned_range,
            "helper_compile_reached": helper_compile_reached,
            "compiled_helper_available": build_succeeded,
            "python_function_available": False,
            "runtime_payload_write_attempted": False,
            "runtime_writer_created": False,
            "runtime_payload_write_succeeded": False,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": (
                "S44 ran RunUAT BuildPlugin for AmaraToonNiagaraAuthoring after "
                "S43 helper source, but UBT rejected the local C++ toolchain before "
                "helper compilation."
            ),
            "boundary": (
                "NDC runtime C++ helper build gate only; the build failed before "
                "helper compilation and does not prove compiled helper availability, "
                "Python exposure, writer allocation, payload write success, runtime "
                "Data Channel receipt, impact frame render, visible Niagara, MRG AOV "
                "output, production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            f"Install or point UE 5.8 at MSVC {required_hint} or another non-banned C++ toolchain.",
            "Re-run RunUAT BuildPlugin for AmaraToonNiagaraAuthoring until helper compilation succeeds.",
            "Expose ProbeNdcRawChannelWriterRouteJson to Unreal Python or Blueprint, then use positive Count writer/receipt gates.",
        ],
    }


def write_report(report: dict[str, Any]) -> None:
    output = Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_CPP_HELPER_BUILD_OUTPUT", str(DEFAULT_OUTPUT)))
    run_copy = Path(os.environ.get("AMARA_TOON_S44_NDC_RUNTIME_CPP_HELPER_BUILD_REPORT", str(DEFAULT_RUN_COPY)))
    output.parent.mkdir(parents=True, exist_ok=True)
    run_copy.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    output.write_text(text + "\n", encoding="utf-8")
    run_copy.write_text(text + "\n", encoding="utf-8")
    print(f"Wrote {output}")
    print(f"Wrote {run_copy}")


def main() -> int:
    write_report(build_report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
