"""Shared backend adapter types and safety classification."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol


class ToolSafetyClass(StrEnum):
    READ_ONLY = "read_only"
    SCENE_WRITE = "scene_write"
    ASSET_WRITE = "asset_write"
    DESTRUCTIVE = "destructive"
    ESCAPE_HATCH = "escape_hatch"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class BackendCall:
    tool: str
    arguments: dict[str, Any]
    safety_class: ToolSafetyClass = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "safety_class", classify_tool(self.tool))

    def to_tool_call(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "arguments": self.arguments,
        }


class UEBackend(Protocol):
    backend_id: str

    def initialize(self) -> dict[str, Any]:
        """Initialize the backend session."""

    def inventory(self) -> dict[str, Any]:
        """Return backend inventory metadata."""

    def classify(self, tool_name: str) -> ToolSafetyClass:
        """Classify a backend tool/action by safety class."""

    def compile(self, operation: dict[str, Any]) -> list[BackendCall]:
        """Compile a canonical OperationPlan operation to backend calls."""

    def call(self, backend_call: BackendCall) -> dict[str, Any]:
        """Execute a compiled backend call."""


def classify_tool(tool_name: str) -> ToolSafetyClass:
    normalized = tool_name.lower()
    if _is_escape_hatch(normalized):
        return ToolSafetyClass.ESCAPE_HATCH
    if _is_destructive(normalized):
        return ToolSafetyClass.DESTRUCTIVE
    if _is_asset_write(normalized):
        return ToolSafetyClass.ASSET_WRITE
    if _is_scene_write(normalized):
        return ToolSafetyClass.SCENE_WRITE
    if _is_read_only(normalized):
        return ToolSafetyClass.READ_ONLY
    return ToolSafetyClass.UNKNOWN


def _is_escape_hatch(tool_name: str) -> bool:
    if _is_generic_ui_automation(tool_name):
        return True
    if tool_name.startswith("programmatictoolset.programmatictoolset."):
        return True
    if tool_name.startswith("editor_toolset.toolsets.programmatic.programmatictoolset."):
        return True
    return any(
        token in tool_name
        for token in (
            "execute_python",
            "execute_python_code",
            "console",
            "commandlet",
            "source_control",
            "project_settings",
        )
    )


def _is_destructive(tool_name: str) -> bool:
    return any(
        token in tool_name
        for token in ("delete", "remove", "destroy", "move_asset", "rename")
    ) or "assettools.move" in tool_name


def _is_asset_write(tool_name: str) -> bool:
    return any(
        token in tool_name
        for token in (
            "create_folder",
            "create_asset",
            "createniagarasystem",
            "setsystemdata",
            "save",
            "import",
            "write_file",
            "assettools.duplicate",
            "niagaratoolset_system.set",
            "niagaratoolset_system.add",
            "niagaratoolset_system.applystackissuefix",
            "export_fbx",
        )
    )


def _is_scene_write(tool_name: str) -> bool:
    if any(
        token in tool_name
        for token in (
            "spawn",
            "add_actor",
            "set_actor",
            "transform",
            "add_to_scene",
            "load_level",
            "add_component",
            "set_parent_component",
            "add_tag",
            "set_label",
            "create_level_sequence",
            "set_display_rate",
            "set_playback_range",
            "set_work_range",
            "objecttools.set_properties",
            "executegraphinstance",
        )
    ):
        return True
    if _is_sequencer_write(tool_name):
        return True
    if _is_keyframing_write(tool_name):
        return True
    if _is_control_rig_write(tool_name):
        return True
    if "niagaratoolset_component.set" in tool_name:
        return True
    return False


def _is_read_only(tool_name: str) -> bool:
    if tool_name in {"describe_toolset", "load_toolset"}:
        return True
    if any(
        token in tool_name
        for token in (
            "find",
            "get",
            "list",
            "read",
            "search",
            "capture",
            "screenshot",
            "image",
            "schema",
            "topology",
            "compile_state",
            "open_sequence",
            "trace_world",
            "can_edit",
            "is_dirty",
            "load_asset",
            "exists",
            "worldpostoscreencoords",
            "screencoordstoworld",
            "searchcvars",
            "selectassets",
            "selectactors",
            "select_actors",
            "setcontentbrowserpath",
            "openeditorforasset",
            "focusonactors",
            "has_tag",
        )
    ):
        return True
    if _is_slate_read(tool_name):
        return True
    if _is_sequencer_read(tool_name):
        return True
    if _is_keyframing_read(tool_name):
        return True
    if _is_control_rig_read(tool_name):
        return True
    return False


def _last_segment(tool_name: str) -> str:
    return tool_name.rsplit(".", 1)[-1]


def _is_generic_ui_automation(tool_name: str) -> bool:
    if not tool_name.startswith("slateinspectortoolset.slateinspectortoolset."):
        return False
    return _last_segment(tool_name) in {
        "click",
        "drag",
        "fillform",
        "presskey",
        "selectoption",
        "type",
    }


def _is_slate_read(tool_name: str) -> bool:
    if not tool_name.startswith("slateinspectortoolset.slateinspectortoolset."):
        return False
    return _last_segment(tool_name) in {
        "hover",
        "observe",
        "snapshot",
        "unobserve",
        "waitfor",
        "windows",
    }


def _is_sequencer_write(tool_name: str) -> bool:
    if "sequencertools." not in tool_name:
        return False
    action = _last_segment(tool_name)
    return action.startswith(
        (
            "add_",
            "fix_",
            "paste_",
            "rebind_",
            "replace_",
            "set_",
            "tag_",
            "untag_",
        )
    ) or action in {
        "create_camera",
        "force_evaluate",
        "pause",
        "play",
        "play_to",
    }


def _is_sequencer_read(tool_name: str) -> bool:
    if "sequencertools." not in tool_name:
        return False
    action = _last_segment(tool_name)
    return action.startswith(("copy_", "focus_", "has_", "is_", "select_")) or action in {
        "close_sequence",
        "empty_selection",
        "refresh_sequence",
    }


def _is_keyframing_write(tool_name: str) -> bool:
    if "sequencerkeyframingtools." not in tool_name:
        return False
    action = _last_segment(tool_name)
    return action.startswith(("add_key_", "bake_", "set_"))


def _is_keyframing_read(tool_name: str) -> bool:
    if "sequencerkeyframingtools." not in tool_name:
        return False
    action = _last_segment(tool_name)
    return action.startswith(("is_", "select_", "show_")) or action in {
        "close_curve_editor",
        "curve_editor_empty_selection",
        "curve_editor_select_keys",
        "open_curve_editor",
    }


def _is_control_rig_write(tool_name: str) -> bool:
    if "sequencercontrolrigtools." not in tool_name:
        return False
    action = _last_segment(tool_name)
    return action.startswith(("add_", "set_", "key_")) or action in {
        "bake_space",
        "bake_to_control_rig",
        "blend_values_on_selected",
        "collapse_anim_layers",
        "duplicate_anim_layer",
        "load_anim_into_rig",
        "merge_anim_layers",
        "mirror_selected_controls",
        "move_space",
        "reorder_anim_layers",
        "snap_control_rig",
        "tween_control_rig",
    }


def _is_control_rig_read(tool_name: str) -> bool:
    if "sequencercontrolrigtools." not in tool_name:
        return False
    action = _last_segment(tool_name)
    return action.startswith(("is_", "select_")) or action in {
        "clear_selection",
        "frame_selection",
        "hide_all_controls",
        "select_mirrored_controls",
        "show_all_controls",
    }
