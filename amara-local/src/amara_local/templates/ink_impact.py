"""Ink impact Niagara seed template."""

from __future__ import annotations

import json
from typing import Any

from amara_local.safety import assert_write_scope


TEMPLATE_NAME = "niagara.ink_impact"
DEFAULT_TEMPLATE_SYSTEM = (
    "/Niagara/DefaultAssets/Templates/Systems/"
    "FountainLightweight.FountainLightweight"
)

GET_SCHEMA_TOOL = "NiagaraToolsets.NiagaraToolset_System.GetSystemSchema"
CREATE_SYSTEM_TOOL = "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem"
GET_SYSTEM_DATA_TOOL = "NiagaraToolsets.NiagaraToolset_System.GetSystemData"
SET_SYSTEM_DATA_TOOL = "NiagaraToolsets.NiagaraToolset_System.SetSystemData"
GET_COMPILE_STATE_TOOL = "NiagaraToolsets.NiagaraToolset_System.GetSystemCompileState"


def build_operations(
    *,
    target_path: str,
    params: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    assert_write_scope(target_path)
    asset_path, asset_name = _split_asset_path(target_path)
    normalized_params = normalize_ink_impact_params(params or {})
    system_ref = {"refPath": _object_ref_path(asset_path, asset_name)}

    return [
        {
            "kind": "inspect_niagara_system_schema",
            "template": TEMPLATE_NAME,
            "tool": GET_SCHEMA_TOOL,
            "arguments": {},
        },
        {
            "kind": "create_niagara_system",
            "template": TEMPLATE_NAME,
            "tool": CREATE_SYSTEM_TOOL,
            "arguments": {
                "assetName": asset_name,
                "assetPath": asset_path,
                "templateSystem": {"refPath": DEFAULT_TEMPLATE_SYSTEM},
            },
            "write_path": target_path,
        },
        {
            "kind": "inspect_niagara_system_data",
            "template": TEMPLATE_NAME,
            "tool": GET_SYSTEM_DATA_TOOL,
            "arguments": {"system": system_ref},
        },
        {
            "kind": "set_ink_impact_params",
            "template": TEMPLATE_NAME,
            "tool": SET_SYSTEM_DATA_TOOL,
            "arguments": {
                "system": system_ref,
                "systemData": {
                    "propertyValues": _property_values(normalized_params),
                },
            },
            "write_path": target_path,
        },
        {
            "kind": "inspect_niagara_compile_state",
            "template": TEMPLATE_NAME,
            "tool": GET_COMPILE_STATE_TOOL,
            "arguments": {"system": system_ref},
        },
    ]


def normalize_ink_impact_params(params: dict[str, Any]) -> dict[str, Any]:
    intensity = _number_param(params, "intensity", default=0.8, minimum=0.0, maximum=1.0)
    burst = _int_param(params, "burst", default=180, minimum=1)
    lifetime = _number_param(params, "lifetime", default=1.2, minimum=0.01)
    curl = _number_param(params, "curl", default=0.5, minimum=0.0)
    color = _color_param(params.get("color", [0.02, 0.02, 0.02, 1.0]))

    return {
        "intensity": intensity,
        "burst": burst,
        "lifetime": lifetime,
        "color": color,
        "curl": curl,
    }


def _property_values(params: dict[str, Any]) -> str:
    warmup_time = round(float(params["lifetime"]), 3)
    warmup_tick_count = max(1, int(round(warmup_time * 24)))
    return json.dumps(
        {
            "bDeterminism": True,
            "randomSeed": int(params["burst"]),
            "templateAssetDescription": _template_asset_description(params),
            "warmupTickCount": warmup_tick_count,
            "warmupTime": warmup_time,
        },
        ensure_ascii=True,
        sort_keys=True,
    )


def _template_asset_description(params: dict[str, Any]) -> str:
    color = params["color"]
    return (
        f"{TEMPLATE_NAME} intensity={params['intensity']:.3f} "
        f"curl={params['curl']:.3f} "
        f"rgba={color['r']:.3f},{color['g']:.3f},{color['b']:.3f},{color['a']:.3f}"
    )


def _split_asset_path(target_path: str) -> tuple[str, str]:
    path = target_path.rstrip("/")
    if "/" not in path:
        raise ValueError(f"Invalid target path: {target_path}")
    asset_path, asset_name = path.rsplit("/", 1)
    if not asset_path or not asset_name:
        raise ValueError(f"Invalid target path: {target_path}")
    return asset_path, asset_name


def _object_ref_path(asset_path: str, asset_name: str) -> str:
    return f"{asset_path.rstrip('/')}/{asset_name}.{asset_name}"


def _number_param(
    params: dict[str, Any],
    name: str,
    *,
    default: float,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    value = float(params.get(name, default))
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return value


def _int_param(
    params: dict[str, Any],
    name: str,
    *,
    default: int,
    minimum: int | None = None,
) -> int:
    value = int(params.get(name, default))
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def _color_param(value: Any) -> dict[str, float]:
    if not isinstance(value, list | tuple) or len(value) not in {3, 4}:
        raise ValueError("color must contain three or four numeric channels")

    channels = [float(channel) for channel in value]
    for channel in channels:
        if channel < 0.0 or channel > 1.0:
            raise ValueError("color channels must be between 0 and 1")

    if len(channels) == 3:
        channels.append(1.0)
    return {
        "r": channels[0],
        "g": channels[1],
        "b": channels[2],
        "a": channels[3],
    }
