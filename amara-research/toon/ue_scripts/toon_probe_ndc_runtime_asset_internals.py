"""Probe NDC asset internals after the S39 layout/reference writer blocker.

This S40 probe does not write payload variables, read Data Channels, or render
frames. It records Python-visible handler/data-channel internals around the
S18 `NDC_ToonImpact` asset to decide whether the next receipt attempt needs a
different asset-internal setup or a non-legacy runtime path.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import unreal


ROOT = Path("D:/workspace/ue5-niagara/amara-research")
DEFAULT_S18 = ROOT / "toon/ue_ndc_toon_impact_bridge.latest.json"
DEFAULT_S37 = ROOT / "toon/ue_ndc_runtime_write_receipt_probe.latest.json"
DEFAULT_S38 = ROOT / "toon/ue_ndc_runtime_context_diagnostics.latest.json"
DEFAULT_S39 = ROOT / "toon/ue_ndc_runtime_layout_reference_probe.latest.json"
DEFAULT_OUTPUT = ROOT / "toon/ue_ndc_runtime_asset_internals_probe.latest.json"
DEFAULT_RUN_COPY = ROOT / "outputs/toon/ndc/s40/s40_ndc_runtime_asset_internals_probe.json"

CHANNEL_ASSET_PATH = "/Game/Amara/Toon/FX/Niagara/NDC_ToonImpact"
CHANNEL_NAME = "NDC_ToonImpact"

SYMBOL_TARGETS = [
    "NiagaraDataChannel",
    "NiagaraDataChannelAsset",
    "NiagaraDataChannelLibrary",
    "NiagaraDataChannelHandler",
    "NiagaraDataChannelWriter",
    "NiagaraDataChannelReader",
    "NiagaraDataChannelSearchParameters",
    "NDCAccessContextInst",
    "NiagaraDataChannelReference",
]

CLASS_PROBE_TARGETS = [
    "NiagaraDataChannelAsset",
    "NiagaraDataChannel",
    "NiagaraDataChannelHandler",
    "NiagaraDataChannelWriter",
    "NiagaraDataChannelReader",
    "NiagaraDataChannelSearchParameters",
    "NDCAccessContextInst",
    "NiagaraDataChannelReference",
]

CONSTRUCT_TARGETS = {
    "NiagaraDataChannel",
    "NiagaraDataChannelHandler",
    "NiagaraDataChannelSearchParameters",
    "NDCAccessContextInst",
    "NiagaraDataChannelReference",
}

ASSET_PROPERTY_CANDIDATES = [
    "data_channel",
    "handler",
    "data_channel_handler",
    "data_channel_data",
    "data_channel_definition",
    "data_channel_asset",
    "channel",
    "channel_data",
    "data_layout",
    "variable_layout",
    "compiled_data",
    "variables",
    "parameter_definitions",
    "payload_variables",
    "channel_variables",
    "element_layout",
    "namespace",
    "version",
    "access_context",
    "custom_access_context",
]

REGISTRY_TAG_CANDIDATES = [
    "NativeClass",
    "Class",
    "GeneratedClass",
    "AssetImportData",
    "DataChannel",
    "Handler",
    "DataLayout",
    "VariableLayout",
]

INTERESTING_TERMS = [
    "handler",
    "channel",
    "layout",
    "data",
    "variable",
    "parameter",
    "context",
    "search",
    "source",
    "read",
    "write",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def s18_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_IMPACT_BRIDGE_REPORT", str(DEFAULT_S18)))


def s37_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_WRITE_RECEIPT_REPORT", str(DEFAULT_S37)))


def s38_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_CONTEXT_DIAGNOSTICS_REPORT", str(DEFAULT_S38)))


def s39_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_LAYOUT_REFERENCE_REPORT", str(DEFAULT_S39)))


def output_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_NDC_RUNTIME_ASSET_INTERNALS_OUTPUT", str(DEFAULT_OUTPUT)))


def run_copy_path() -> Path:
    return Path(os.environ.get("AMARA_TOON_S40_NDC_RUNTIME_ASSET_INTERNALS_REPORT", str(DEFAULT_RUN_COPY)))


def norm(path: Path) -> str:
    return str(path).replace("\\", "/")


def error_text(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def truncate(value: str, limit: int = 300) -> str:
    if len(value) <= limit:
        return value
    return value[: limit - 3] + "..."


def object_class_name(obj: Any) -> str | None:
    if obj is None:
        return None
    try:
        return obj.get_class().get_name()
    except Exception:
        return getattr(obj, "__name__", type(obj).__name__)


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
    if isinstance(value, dict):
        return {
            str(key): summarize_value(item)
            for key, item in list(value.items())[:12]
        }
    if isinstance(value, (list, tuple, set)):
        items = list(value)
        return {
            "type": type(value).__name__,
            "length": len(items),
            "preview": [summarize_value(item) for item in items[:5]],
        }
    path = object_path_name(value)
    class_name = object_class_name(value)
    if path or class_name:
        return {"type": class_name, "path": path}
    return truncate(repr(value))


def has_positive_value(value: Any) -> bool:
    if value is None or value is False or value == "":
        return False
    if isinstance(value, dict):
        if value.get("path") is None and set(value).issubset({"type", "path"}):
            return False
        return any(has_positive_value(item) for item in value.values())
    if isinstance(value, (list, tuple, set)):
        return bool(value)
    return True


def public_member_count(obj: Any) -> int:
    if obj is None:
        return 0
    return sum(1 for name in dir(obj) if not name.startswith("_"))


def interesting_members(obj: Any, limit: int = 80) -> list[dict[str, Any]]:
    if obj is None:
        return []
    records: list[dict[str, Any]] = []
    for name in sorted(name for name in dir(obj) if not name.startswith("_")):
        lowered = name.lower()
        if not any(term in lowered for term in INTERESTING_TERMS):
            continue
        try:
            value = getattr(obj, name)
            if callable(value):
                records.append({
                    "name": name,
                    "kind": "callable",
                    "value": None,
                    "positive_signal": False,
                })
            else:
                summarized = summarize_value(value)
                records.append({
                    "name": name,
                    "kind": "value",
                    "value": summarized,
                    "positive_signal": has_positive_value(summarized),
                })
        except Exception as exc:
            records.append({
                "name": name,
                "kind": "error",
                "value": None,
                "positive_signal": False,
                "error": error_text(exc),
            })
    if not records:
        for name in sorted(name for name in dir(obj) if not name.startswith("_"))[:20]:
            try:
                value = getattr(obj, name)
                records.append({
                    "name": name,
                    "kind": "callable" if callable(value) else "value",
                    "value": None if callable(value) else summarize_value(value),
                    "positive_signal": False if callable(value) else has_positive_value(summarize_value(value)),
                })
            except Exception as exc:
                records.append({
                    "name": name,
                    "kind": "error",
                    "value": None,
                    "positive_signal": False,
                    "error": error_text(exc),
                })
    return records[:limit]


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


def read_property(obj: Any, name: str) -> dict[str, Any]:
    if obj is None:
        return {
            "property": name,
            "status": "missing",
            "value": None,
            "positive_signal": False,
            "error": "object is None",
        }
    try:
        value = obj.get_editor_property(name)
        summarized = summarize_value(value)
        return {
            "property": name,
            "status": "found",
            "value": summarized,
            "positive_signal": has_positive_value(summarized),
            "error": None,
        }
    except Exception as first_exc:
        try:
            value = getattr(obj, name)
            if callable(value):
                return {
                    "property": name,
                    "status": "missing",
                    "value": None,
                    "positive_signal": False,
                    "error": "attribute exists but is callable",
                }
            summarized = summarize_value(value)
            return {
                "property": name,
                "status": "found",
                "value": summarized,
                "positive_signal": has_positive_value(summarized),
                "error": None,
            }
        except Exception:
            return {
                "property": name,
                "status": "missing",
                "value": None,
                "positive_signal": False,
                "error": error_text(first_exc),
            }


def symbol_scan_record(name: str) -> dict[str, Any]:
    try:
        symbol = getattr(unreal, name)
    except Exception as exc:
        return {
            "name": name,
            "status": "failed",
            "kind": "unknown",
            "class_name": None,
            "public_member_count": 0,
            "error": error_text(exc),
        }
    if symbol is None:
        return {
            "name": name,
            "status": "missing",
            "kind": "missing",
            "class_name": None,
            "public_member_count": 0,
            "error": "symbol not exposed",
        }
    return {
        "name": name,
        "status": "found",
        "kind": "class" if isinstance(symbol, type) else type(symbol).__name__,
        "class_name": getattr(symbol, "__name__", type(symbol).__name__),
        "public_member_count": public_member_count(symbol),
        "error": None,
    }


def class_probe_record(name: str) -> dict[str, Any]:
    symbol = getattr(unreal, name, None)
    if symbol is None:
        return {
            "class_name": name,
            "status": "missing",
            "construct_attempted": False,
            "instance_created": False,
            "public_member_count": 0,
            "interesting_member_count": 0,
            "interesting_members": [],
            "error": "symbol not exposed",
        }

    construct_attempted = name in CONSTRUCT_TARGETS
    instance = None
    error = None
    if construct_attempted:
        try:
            instance = symbol()
        except Exception as exc:
            error = error_text(exc)
    probe_target = instance if instance is not None else symbol
    members = interesting_members(probe_target)
    return {
        "class_name": name,
        "status": "constructed" if instance is not None else "found",
        "construct_attempted": construct_attempted,
        "instance_created": instance is not None,
        "public_member_count": public_member_count(probe_target),
        "interesting_member_count": len(members),
        "interesting_members": members,
        "error": error,
    }


def metadata_map_to_tags(values: Any) -> list[dict[str, Any]]:
    tags: list[dict[str, Any]] = []
    if values is None:
        return tags
    if isinstance(values, dict):
        iterable = list(values.items())
    else:
        try:
            iterable = list(values.items())
        except Exception:
            iterable = []
    for key, value in iterable[:60]:
        summarized = summarize_value(value)
        tags.append({
            "tag": str(key),
            "status": "found",
            "value": summarized,
            "positive_signal": has_positive_value(summarized),
            "error": None,
        })
    return tags


def asset_registry_tags(asset: Any, asset_path: str) -> list[dict[str, Any]]:
    tags: list[dict[str, Any]] = []
    if asset is None:
        return tags
    try:
        values = unreal.EditorAssetLibrary.get_metadata_tag_values(asset)
        tags.extend(metadata_map_to_tags(values))
    except Exception:
        pass
    asset_data = None
    for candidate in [object_path_name(asset), asset_path, f"{asset_path}.{asset_path.rsplit('/', 1)[-1]}"]:
        if not candidate:
            continue
        try:
            asset_data = unreal.EditorAssetLibrary.find_asset_data(candidate)
            if asset_data is not None:
                break
        except Exception:
            continue
    for tag in REGISTRY_TAG_CANDIDATES:
        if any(record["tag"] == tag for record in tags):
            continue
        if asset_data is None:
            tags.append({
                "tag": tag,
                "status": "missing",
                "value": None,
                "positive_signal": False,
                "error": "asset data unavailable",
            })
            continue
        try:
            value = asset_data.get_tag_value(tag)
            summarized = summarize_value(value)
            status = "found" if has_positive_value(summarized) else "missing"
            tags.append({
                "tag": tag,
                "status": status,
                "value": summarized,
                "positive_signal": has_positive_value(summarized),
                "error": None if status == "found" else "empty tag value",
            })
        except Exception as exc:
            tags.append({
                "tag": tag,
                "status": "failed",
                "value": None,
                "positive_signal": False,
                "error": error_text(exc),
            })
    return tags[:80]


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


def s38_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s38_path().is_file(),
        "path": norm(s38_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "method_diagnostic_count": int(summary["method_diagnostic_count"]),
        "struct_diagnostic_count": int(summary["struct_diagnostic_count"]),
        "asset_property_probe_count": int(summary["asset_property_probe_count"]),
        "layout_signal_count": int(summary["layout_signal_count"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_writer_created": bool(summary["runtime_writer_created"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def s39_source_entry(report: dict[str, Any]) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "exists": s39_path().is_file(),
        "path": norm(s39_path()),
        "evidence_level": summary["highest_evidence_level"],
        "payload_count": int(summary["payload_count"]),
        "expected_event_count": int(summary["expected_event_count"]),
        "reference_attempt_count": int(summary["reference_attempt_count"]),
        "search_parameter_attempt_count": int(summary["search_parameter_attempt_count"]),
        "asset_property_read_count": int(summary["asset_property_read_count"]),
        "layout_reference_configured": bool(summary["layout_reference_configured"]),
        "writer_creation_attempted": bool(summary["writer_creation_attempted"]),
        "writer_count_requested": summary["writer_count_requested"],
        "runtime_writer_created": bool(summary["runtime_writer_created"]),
        "runtime_payload_write_attempted": bool(summary["runtime_payload_write_attempted"]),
        "runtime_payload_write_succeeded": bool(summary["runtime_payload_write_succeeded"]),
        "runtime_data_channel_receipt": bool(summary["runtime_data_channel_receipt"]),
        "frames_rendered": int(summary["frames_rendered"]),
        "impact_frame_rendered": bool(summary["impact_frame_rendered"]),
        "primary_diagnostic": summary["primary_diagnostic"],
    }


def build_report() -> dict[str, Any]:
    s18 = load_json(s18_path())
    s37 = load_json(s37_path())
    s38 = load_json(s38_path())
    s39 = load_json(s39_path())
    s18_source = s18_source_entry(s18)
    s37_source = s37_source_entry(s37)
    s38_source = s38_source_entry(s38)
    s39_source = s39_source_entry(s39)

    channel_asset = load_asset(CHANNEL_ASSET_PATH)
    symbol_scan = [symbol_scan_record(name) for name in SYMBOL_TARGETS]
    class_probes = [class_probe_record(name) for name in CLASS_PROBE_TARGETS]
    property_probes = [read_property(channel_asset, name) for name in ASSET_PROPERTY_CANDIDATES]
    member_probes = interesting_members(channel_asset, 120)
    registry_tags = asset_registry_tags(channel_asset, CHANNEL_ASSET_PATH)

    handler_surface_detected = any(
        "handler" in item.get("name", "").lower() and item.get("status") == "found"
        for item in symbol_scan
    ) or any(
        "handler" in item.get("property", "").lower() and item.get("positive_signal") is True
        for item in property_probes
    ) or any(
        "handler" in item.get("name", "").lower() and item.get("positive_signal") is True
        for item in member_probes
    )
    data_channel_internal_object_detected = any(
        item.get("property") == "data_channel" and item.get("positive_signal") is True
        for item in property_probes
    ) or any(
        "data_channel" in item.get("name", "").lower() and item.get("positive_signal") is True
        for item in member_probes
    )

    blockers: list[str] = []
    if channel_asset is None:
        blockers.append("NDC_ToonImpact asset could not be loaded.")
    if not handler_surface_detected and not data_channel_internal_object_detected:
        blockers.append("No Python-visible NDC handler/internal data-channel object was detected.")
    data_channel_probe = next((item for item in property_probes if item["property"] == "data_channel"), None)
    if data_channel_probe and data_channel_probe.get("positive_signal") is False:
        blockers.append("NDC_ToonImpact.data_channel did not expose an internal object.")

    if channel_asset is None:
        evidence = "ndc_runtime_asset_internals_probe_blocked"
        primary_diagnostic = "S40 could not load NDC_ToonImpact for asset-internal diagnostics."
    elif data_channel_internal_object_detected:
        evidence = "ndc_runtime_asset_internals_internal_data_channel_detected"
        primary_diagnostic = (
            "S40 found a Python-visible internal data-channel object; the next gate "
            "must verify whether it can produce writer allocation."
        )
    elif handler_surface_detected:
        evidence = "ndc_runtime_asset_internals_handler_surface_detected"
        primary_diagnostic = (
            "S40 found a Python-visible handler surface; the next gate must verify "
            "whether that handler can produce writer allocation."
        )
    else:
        evidence = "ndc_runtime_asset_internals_no_handler_surface"
        primary_diagnostic = (
            "S40 inspected NDC asset internals and found no Python-visible "
            "handler/internal data-channel object."
        )

    asset_internal_probe = {
        "contract_version": "toon-ndc-runtime-asset-internals-probe-v1",
        "implementation_surface": "unreal_python_ndc_asset_internal_introspection",
        "channel_name": CHANNEL_NAME,
        "channel_asset_path": CHANNEL_ASSET_PATH,
        "channel_asset_exists": channel_asset is not None,
        "channel_asset_class": object_class_name(channel_asset),
        "unreal_symbol_scan": symbol_scan,
        "class_probes": class_probes,
        "asset_property_probes": property_probes,
        "asset_member_probes": member_probes,
        "asset_registry_tags": registry_tags,
        "handler_surface_detected": handler_surface_detected,
        "data_channel_internal_object_detected": data_channel_internal_object_detected,
        "runtime_payload_write_attempted": False,
        "runtime_payload_write_succeeded": False,
        "runtime_read_attempted": False,
        "runtime_data_channel_read_count": None,
        "runtime_data_channel_receipt": False,
        "impact_frame_rendered": False,
        "blockers": blockers,
    }
    return {
        "generated_at": utc_now(),
        "inside_unreal": True,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "project": {
            "project_dir": unreal.Paths.project_dir(),
            "project_content_dir": unreal.Paths.project_content_dir(),
            "project_saved_dir": unreal.Paths.project_saved_dir(),
        },
        "mode": "ndc_runtime_asset_internals_probe",
        "plan_trace_id": s18["plan_trace_id"],
        "styleboard_id": s18["styleboard_id"],
        "source_reports": {
            "s18_ndc_toon_impact_bridge": s18_source,
            "s37_ndc_runtime_write_receipt_probe": s37_source,
            "s38_ndc_runtime_context_diagnostics": s38_source,
            "s39_ndc_runtime_layout_reference_probe": s39_source,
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
        "asset_internal_probe": asset_internal_probe,
        "payload_write_records": [],
        "summary": {
            "highest_evidence_level": evidence,
            "source_gate_count": 4,
            "payload_count": int(s18_source["payload_count"]),
            "expected_event_count": int(s18_source["expected_event_count"]),
            "unreal_symbol_count": len(symbol_scan),
            "class_probe_count": len(class_probes),
            "asset_property_probe_count": len(property_probes),
            "asset_member_probe_count": len(member_probes),
            "asset_registry_tag_count": len(registry_tags),
            "handler_surface_detected": handler_surface_detected,
            "data_channel_internal_object_detected": data_channel_internal_object_detected,
            "runtime_payload_write_attempted": False,
            "runtime_payload_write_succeeded": False,
            "runtime_read_attempted": False,
            "runtime_data_channel_read_count": None,
            "runtime_data_channel_receipt": False,
            "frames_rendered": 0,
            "new_frames_rendered": 0,
            "impact_frame_rendered": False,
            "mrg_aov_output": False,
            "visible_niagara": False,
            "final_toon_quality_verified": False,
            "primary_diagnostic": primary_diagnostic,
            "boundary": (
                "NDC runtime asset-internals probe only; it records Python-visible "
                "symbol, class, asset property, asset member, and asset registry "
                "signals. It does not prove runtime Data Channel receipt, payload "
                "write success, impact frame render, visible Niagara, MRG AOV "
                "output, production compositing quality, or final toon quality."
            ),
        },
        "remaining_gates": [
            "Find a Python-visible handler/internal data-channel object or switch to a non-legacy runtime path.",
            "Attempt payload writes only after writer allocation is proven with a valid runtime path.",
            "Prove runtime Data Channel receipt with positive read-count or payload validation before rendering impact frames.",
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
    unreal.log(f"Amara S40 NDC runtime asset-internals probe wrote {path}")
    unreal.log(f"Amara S40 NDC runtime asset-internals probe wrote {run_path}")


main()
