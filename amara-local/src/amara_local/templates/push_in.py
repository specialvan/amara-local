"""Push-in Sequencer seed template."""

from __future__ import annotations

from typing import Any

from amara_local.safety import assert_write_scope


TEMPLATE_NAME = "camera.push_in"
FRAME_RATE = 24

CREATE_SEQUENCE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.create_level_sequence"
)
OPEN_SEQUENCE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.open_sequence"
)
SET_DISPLAY_RATE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_display_rate"
)
SET_PLAYBACK_RANGE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_playback_range"
)
SET_WORK_RANGE_TOOL = (
    "animation_toolset.toolsets.sequencer.SequencerTools.set_work_range"
)


def build_operations(
    *,
    target_path: str,
    camera: dict[str, Any] | None,
    duration_seconds: int | float | None,
) -> list[dict[str, Any]]:
    assert_write_scope(target_path)
    asset_path, asset_name = _split_asset_path(target_path)
    duration = _duration(duration_seconds)
    normalized_camera = _camera(camera or {})
    sequence_ref = {"refPath": _object_ref_path(asset_path, asset_name)}

    return [
        {
            "kind": "create_push_in_sequence",
            "template": TEMPLATE_NAME,
            "tool": CREATE_SEQUENCE_TOOL,
            "arguments": {
                "package_path": asset_path,
                "asset_name": asset_name,
            },
            "write_path": target_path,
            "camera": normalized_camera,
        },
        {
            "kind": "open_push_in_sequence",
            "template": TEMPLATE_NAME,
            "tool": OPEN_SEQUENCE_TOOL,
            "arguments": {"sequence": sequence_ref},
        },
        {
            "kind": "set_push_in_display_rate",
            "template": TEMPLATE_NAME,
            "tool": SET_DISPLAY_RATE_TOOL,
            "arguments": {
                "sequence": sequence_ref,
                "numerator": FRAME_RATE,
                "denominator": 1,
            },
            "write_path": target_path,
        },
        {
            "kind": "set_push_in_playback_range",
            "template": TEMPLATE_NAME,
            "tool": SET_PLAYBACK_RANGE_TOOL,
            "arguments": {
                "sequence": sequence_ref,
                "start_frame": 0,
                "end_frame": int(round(duration * FRAME_RATE)),
            },
            "write_path": target_path,
        },
        {
            "kind": "set_push_in_work_range",
            "template": TEMPLATE_NAME,
            "tool": SET_WORK_RANGE_TOOL,
            "arguments": {
                "sequence": sequence_ref,
                "start_seconds": 0.0,
                "end_seconds": duration,
            },
            "write_path": target_path,
            "camera": normalized_camera,
        },
    ]


def _duration(value: int | float | None) -> float:
    duration = float(5.0 if value is None else value)
    if duration <= 0:
        raise ValueError("duration_seconds must be positive")
    return duration


def _camera(camera: dict[str, Any]) -> dict[str, Any]:
    camera_type = camera.get("type") or "push_in"
    if camera_type != "push_in":
        raise ValueError(f"Unsupported camera template: {camera_type}")

    focal_mm = float(camera.get("focal_mm", 50.0))
    if focal_mm <= 0:
        raise ValueError("focal_mm must be positive")

    return {
        "type": "push_in",
        "focal_mm": focal_mm,
        "look_at": str(camera.get("look_at") or "hero"),
    }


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
