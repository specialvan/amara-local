"""Diagnose Niagara Data Channel runtime context prerequisites for S38.

This probe follows S37's blocked runtime write/read attempt. It does not try to
write payloads or render frames. Instead it records the callable method docs,
context/search struct shape, and exposed asset layout signals needed to decide
what must change before a receipt probe can be meaningful.
"""

from __future__ import annotations

import datetime as dt
import inspect
import json
import os
from pathlib import Path
from typing import Any

import unreal


ROOT = Path("D:/workspace/ue5-niagara/amara-research")
DEFAULT_S18 = ROOT / "toon/ue_ndc_toon_impact_bridge.latest.json"
DEFAULT_S37 = ROOT / "toon/ue_ndc_runtime_write_receipt_probe.latest.json"
DEFAULT_OUTPUT = ROOT / "toon/ue_ndc_runtime_context_diagnostics.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s38/s38_ndc_runtime_context_diagnostics.json"

CHANNEL_ASSET_PATH = "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact"
CHANNEL_NAME = "NDC_ToonImpact"

METHOD_TARGETS = [
    ("NiagaraDataChannelLibrary", "write_to_niagara_data_channel"),
    ("NiagaraDataChannelLibrary", "read_from_niagara_data_channel"),
    ("NiagaraDataChannelLibrary", "get_data_channel_element_count"),
    ("NiagaraDataChannelLibrary", "subscribe_to_niagara_data_channel"),
    ("NiagaraDataChannelLibrary", "subscribe_to_niagara_data_channel_with_context"),
    ("NiagaraDataChannelLibrary", "unsubscribe_from_niagara_data_channel"),
]

STRUCT_TARGETS = [
    "NiagaraDataChannelSearchParameters",
    "NDCAccessContextInst",
    "NiagaraDataChannelReference",
]

ASSET_PROPERTY_CANDIDATES = [
    "data_channel",
    "data_channel_asset",
    "data_channel_definition",
    "data_layout",
    "channel",
    "channel_data",
    "variables",
    "variable_layout",
    "parameter_definitions",
    "compiled_data",
    "namespace",
    "version",
]

STRUCT_PROPERTY_CANDIDATES = [
    "data_channel",
    "data_channel_asset",
    "data_channel_reference",
    "channel",
    "source",
    "source_actor",
    "source_component",
    "world",
    "search_location",
    "search_radius",
    "b_search_by_location",
    "access_context",
    "system_instance",
    "owner",
]

INTERESTING_TERMS = [
    "channel",
    "layout",
    "data",
    "variable",
    "parameter",
    "context",
    "search",
    "source",
    "namespace",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def s18_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_BRIDGE_REPORT", str(DEFAULT_S18)))


def s37_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_WRITE_RECEIPT_REPORT", str(DEFAULT_S37)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_CONTEXT_DIAGNOSTICS_OUTPUT", str(DEFAULT_OUTPUT)))


def run_copy_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S38_NDC_RUNTIME_CONTEXT_DIAGNOSTICS_REPORT", str(DEFAULT_RUN_COPY)))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def truncate(value: str, limit: int = 800) -> str:
    if len(value) <= limit:
        return value
    return value[: limit - 3] + "..."


def object_class_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


def object_path_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_path_name()
    except Exception:
        return None


def summarize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return {
            "type": type(value).__name__,
            "length": len(value),
            "preview": [summarize_value(item) for item in list(value)[:3]],
        }
    path = object_path_name(value)
    class_name = object_class_name(value)
    if path or class_name:
        return {"type": class_name, "path": path}
    return truncate(repr(value), 300)


def public_member_count(obj: Any) -> int:
    if obj is None:
        return 0
    return sum(1 for name in dir(obj) if not name.startswith("_"))


def interesting_members(obj: Any) -> list[dict[str, Any]]:
    if obj is None:
        return []
    records: list[dict[str, Any]] = []
    for name in sorted(name for name in dir(obj) if not name.startswith("_")):
        lowered = name.lower()
        if not any(term in lowered for term in INTERESTING_TERMS):
            continue
        try:
            value = getattr(obj, name)
            records.append({
                "name": name,
                "kind": "callable" if callable(value) else "value",
                "value": None if callable(value) else summarize_value(value),
            })
        except Exception as exc:
            records.append({
                "name": name,
                "kind": "error",
                "value": None,
                "error": error_text(exc),
            })
    return records[:80]


def property_probe(obj: Any, name: str) -> dict[str, Any]:
    if obj is None:
        return {"property": name, "status": "missing", "value": None, "error": "object is None"}
    try:
        value = obj.get_editor_property(name)
        return {"property": name, "status": "found", "value": summarize_value(value), "error": None}
    except Exception as first_exc:
        try:
            value = getattr(obj, name)
            if callable(value):
                return {
                    "property": name,
                    "status": "missing",
                    "value": None,
                    "error": "attribute exists but is callable",
                }
            return {"property": name, "status": "found", "value": summarize_value(value), "error": None}
        except Exception:
            return {
                "property": name,
                "status": "missing",
                "value": None,
                "error": error_text(first_exc),
            }


def property_probes(obj: Any, candidates: list[str]) -> list[dict[str, Any]]:
    return [property_probe(obj, name) for name in candidates]


def has_positive_value(value: Any) -> bool:
    if value is None:
        return False
    if value is False:
        return False
    if value == "":
        return False
    if isinstance(value, dict):
        if value.get("type") and value.get("path") is None and len(value) <= 2:
            return False
        return bool(value)
    if isinstance(value, (list, tuple)):
        return bool(value)
    return True


def load_asset(asset_path: str):
    leaf = asset_path.rsplit("/", 1)[-1]
    variants = [asset_path, f"{asset_path}.{leaf}"]
    for candidate in variants:
        try:
            if unreal.EditorAssetLibrary.does_asset_exist(candidate):
                asset = unreal.EditorAssetLibrary.load_asset(candidate)
                if asset is not None:
                    return asset
        except Exception:
            pass
        try:
            asset = unreal.load_asset(candidate)
            if asset is not None:
                return asset
        except Exception:
            pass
    return None


def method_diagnostic(owner_name: str, method_name: str) -> dict[str, Any]:
    owner = getattr(unreal, owner_name, None)
    method = getattr(owner, method_name, None) if owner is not None else None
    exists = method is not None
    callable_method = callable(method)
    doc = ""
    signature = None
    signature_status = "unavailable"
    signature_error = None
    if method is not None:
        doc = truncate(str(getattr(method, "__doc__", "") or ""), 1600)
        try:
            signature = str(inspect.signature(method))
            signature_status = "available"
        except Exception as exc:
            signature_status = "unavailable"
            signature_error = error_text(exc)
    return {
        "owner": owner_name,
        "method": method_name,
        "exists": exists,
        "callable": callable_method,
        "doc": doc,
        "signature_status": signature_status,
        "signature": signature,
        "signature_error": signature_error,
    }


def struct_diagnostic(struct_name: str) -> dict[str, Any]:
    cls = getattr(unreal, struct_name, None)
    exists = cls is not None
    instance = None
    constructed = False
    construct_error = None
    if cls is not None:
        try:
            instance = cls()
            constructed = True
        except Exception as exc:
            construct_error = error_text(exc)
    return {
        "struct_name": struct_name,
        "exists": exists,
        "constructed": constructed,
        "class_name": object_class_name(instance) if instance is not None else None,
        "doc": truncate(str(getattr(cls, "__doc__", "") or ""), 1000) if cls is not None else "",
        "construct_error": construct_error,
        "property_probes": property_probes(instance, STRUCT_PROPERTY_CANDIDATES),
        "interesting_members": interesting_members(instance),
        "public_member_count": public_member_count(instance),
    }


def asset_diagnostics(asset: Any) -> dict[str, Any]:
    probes = property_probes(asset, ASSET_PROPERTY_CANDIDATES)
    found_probe_count = sum(
        1
        for item in probes
        if item["status"] == "found" and has_positive_value(item.get("value"))
    )
    members = interesting_members(asset)
    value_member_count = sum(
        1
        for item in members
        if item["kind"] == "value" and has_positive_value(item.get("value"))
    )
    return {
        "asset_path": CHANNEL_ASSET_PATH,
        "asset_exists": asset is not None,
        "asset_class": object_class_name(asset),
        "path_name": object_path_name(asset),
        "public_member_count": public_member_count(asset),
        "property_probes": probes,
        "interesting_members": members,
        "layout_signal_count": found_probe_count + value_member_count,
    }


def s18_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    target = report["target"]
    contract = report["payload_contract"]
    return {
        "exists": s18_path().is_file(),
        "path": norm(s18_path()),
        "evidence_level": summary["highest_evidence_level"],
        "primitive_id": contract["primitive_id"],
        "operation_id": target["operation_id"],
        "shot_id": target["shot_id"],
        "target_sequence": target["sequence"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "frame_range": contract["frame_range"],
        "channel_name": contract["channel_name"],
        "payloads": contract["payloads"],
        "listener_asset_exists": bool(summary["listener_asset_exists"]),
        "binding_manifest_written": bool(summary["binding_manifest_written"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "runtime_data_channel_receipt": False,
        "visible_niagara": False,
        "final_toon_quality_verified": False,
    }


def s37_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s37_path().is_file(),
        "path": norm(s37_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "channel_asset_exists": bool(summary["channel_asset_exists"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_writer_created": bool(summary["runtime_writer_created"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_read_attempted": bool(summary["runtime_read_attempted"]),
        "runtime_data_channel_read_count": summary["runtime_data_channel_read_count"],
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "primary_blocker": summary["primary_blocker"],
    }


def build_report() -> dict[str, Any]:
    s18 = load_json(s18_path())
    s37 = load_json(s37_path())
    s18_source = s18_source_entry(s18)
    s37_source = s37_source_entry(s37)
    asset = load_asset(CHANNEL_ASSET_PATH)
    methods = [method_diagnostic(owner, method) for owner, method in METHOD_TARGETS]
    structs = [struct_diagnostic(name) for name in STRUCT_TARGETS]
    asset_report = asset_diagnostics(asset)
    layout_signal_count = int(asset_report["layout_signal_count"])
    evidence = (
        "ndc_runtime_context_diagnostics_asset_layout_signal"
        if layout_signal_count > 0
        else "ndc_runtime_context_diagnostics_no_receipt"
    )
    primary_diagnostic = (
        f"S38 found {layout_signal_count} exposed asset layout/member signal(s), "
        "but it did not attempt runtime payload writes or prove receipt."
        if layout_signal_count > 0
        else "S38 found callable NDC methods and context structs, but no positive asset layout signal or receipt proof."
    )
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "ndc_runtime_context_diagnostics_probe",
        "plan_trace_id": s18["plan_trace_id"],
        "styleboard_id": s18["styleboard_id"],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18_source,
            "s37_ndc_runtime_write_receipt_probe": s37_source,
        },
        "target": {
            "primitive_id": s18_source["primitive_id"],
            "operation_id": s18_source["operation_id"],
            "shot_id": s18_source["shot_id"],
            "target_sequence": s18_source["target_sequence"],
            "channel_name": CHANNEL_NAME,
            "channel_asset_path": CHANNEL_ASSET_PATH,
            "payload_count": int(s18_source["payload_count"]),
            "expected_event_count": int(s18_source["expected_event_count"]),
        },
        "method_diagnostics": methods,
        "struct_diagnostics": structs,
        "asset_diagnostics": asset_report,
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 2,
            "payload_count": int(s18_source["payload_count"]),
            "expected_event_count": int(s18_source["expected_event_count"]),
            "method_diagnostic_count": len(methods),
            "struct_diagnostic_count": len(structs),
            "asset_property_probe_count": len(asset_report["property_probes"]),
            "layout_signal_count": layout_signal_count,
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
            "primary_diagnostic": primary_diagnostic,
            "boundary": (
                "NDC runtime context diagnostics only; it records method "
                "docstrings, context struct probes, and asset layout probes. "
                "It does not prove runtime Data Channel receipt, payload write "
                "success, impact frame render, visible Niagara, MRG AOV output, "
                "production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Identify the exact NDC asset layout or context property required by the writer.",
            "Create a writer and prove receipt with positive read-count evidence.",
            "Render a true Data Channel impact frame only after runtime receipt is proven.",
        ],
    }


def main() -> None:
    report = build_report()
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run_path = run_copy_path()
    run_path.parent.mkdir(parents=True, exist_ok=True)
    run_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"Amara S38 NDC runtime context diagnostics wrote {path}")
    unreal.log(f"Amara S38 NDC runtime context diagnostics wrote {run_path}")


main()
