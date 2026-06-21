"""Official UE5.8 MCP backend inventory helpers."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
import json
import platform
import urllib.parse
from typing import Any

from amara_local.config import ACTIVE_UE_VERSION_LABEL, ACTOR_PREFIX, WRITE_SCOPE
from amara_local.config import is_active_ue_version, is_frozen_backup_ue_version
from amara_local.mcp_client import READ_ONLY_INVENTORY_TOOLSETS
from amara_local.mcp_client import UE58_MCP_ADAPTATION_TOOLSETS
from amara_local.mcp_client import MCPClient
from amara_local.mcp_client import OBJECT_TOOLS_PREFIX
from amara_local.mcp_client import PCG_TOOLSET_PREFIX
from amara_local.mcp_client import assert_pcg_graph_ref_uses_package_asset_name
from amara_local.mcp_client import assert_pcg_json_params_is_policy_safe
from amara_local.mcp_client import (
    assert_programmatic_toolset_payload_is_strict_dict_compatible,
    scene_iteration_programmatic_context_policy_errors,
    scene_iteration_programmatic_operation_policy_errors,
)
from amara_local.light_components import (
    LIGHT_COMPONENT_PROPERTY,
    LIGHT_COMPONENT_VALUE_KEYS,
)
from amara_local.safety import assert_write_scope
from amara_local.backends.types import BackendCall, ToolSafetyClass, classify_tool


BACKEND_ID = "official_ue58_mcp"
SCHEMA_VERSION = "1.1"
NIAGARA_SYSTEM_PREFIX = "NiagaraToolsets.NiagaraToolset_System"
NIAGARA_CREATE_SYSTEM_TOOL = f"{NIAGARA_SYSTEM_PREFIX}.CreateNiagaraSystem"
NIAGARA_SET_SYSTEM_DATA_TOOL = f"{NIAGARA_SYSTEM_PREFIX}.SetSystemData"
SEQUENCER_PREFIX = "animation_toolset.toolsets.sequencer.SequencerTools"
SEQUENCER_CREATE_SEQUENCE_TOOL = f"{SEQUENCER_PREFIX}.create_level_sequence"
SEQUENCER_OPEN_SEQUENCE_TOOL = f"{SEQUENCER_PREFIX}.open_sequence"
SEQUENCER_SET_DISPLAY_RATE_TOOL = f"{SEQUENCER_PREFIX}.set_display_rate"
SEQUENCER_SET_PLAYBACK_RANGE_TOOL = f"{SEQUENCER_PREFIX}.set_playback_range"
SEQUENCER_SET_WORK_RANGE_TOOL = f"{SEQUENCER_PREFIX}.set_work_range"
OBJECT_GET_PROPERTIES_TOOL = f"{OBJECT_TOOLS_PREFIX}.get_properties"
OBJECT_SET_PROPERTIES_TOOL = f"{OBJECT_TOOLS_PREFIX}.set_properties"


class OfficialUE58Backend:
    """Official UE5.8 MCP backend adapter for canonical OperationPlan calls."""

    backend_id = BACKEND_ID

    def __init__(
        self,
        *,
        mcp_url: str,
        client_factory: Any = MCPClient,
    ):
        self.mcp_url = mcp_url
        self._client_factory = client_factory
        self._client: Any | None = None

    def initialize(self) -> dict[str, Any]:
        client = self._client_factory(self.mcp_url)
        result = client.initialize()
        client.send_initialized()
        self._client = client
        return {
            "backend_id": self.backend_id,
            "initialize_result": result,
            "session_id": getattr(client, "session_id", None),
        }

    def inventory(self) -> dict[str, Any]:
        return {
            "backend_id": self.backend_id,
            "mcp_url": self.mcp_url,
        }

    def classify(self, tool_name: str) -> ToolSafetyClass:
        return classify_tool(tool_name)

    def compile(self, operation: dict[str, Any]) -> list[BackendCall]:
        arguments = operation.get("arguments")
        kind = operation.get("kind")
        if kind == "spawn_pcg_graph_instance":
            return [_compile_pcg_spawn_graph_instance(arguments)]
        if kind == "execute_pcg_graph_instance":
            return [_compile_pcg_execute_graph_instance(arguments)]
        if _is_light_component_resolve_operation(operation):
            return [
                _compile_light_component_resolve(
                    operation.get("tool"),
                    arguments,
                    kind=kind,
                )
            ]
        if _is_light_component_configure_operation(operation):
            return [
                _compile_light_component_configure(
                    operation.get("tool"),
                    arguments,
                    kind=kind,
                )
            ]
        if kind == "create_niagara_system":
            return [
                _compile_niagara_create_system(
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]
        if kind in {"set_ink_impact_params", "set_niagara_system_data"}:
            return [
                _compile_niagara_set_system_data(
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]
        if kind == "create_push_in_sequence":
            return [
                _compile_sequencer_create_sequence(
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]
        sequencer_tool = _sequencer_tool_for_kind(kind)
        if sequencer_tool is not None:
            return [
                _compile_sequencer_sequence_operation(
                    sequencer_tool,
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]

        tool = operation.get("tool")
        if not isinstance(tool, str) or not tool:
            raise ValueError("operation must include a backend tool")
        if not isinstance(arguments, dict):
            raise ValueError("operation arguments must be a dict")
        if tool == f"{PCG_TOOLSET_PREFIX}.SpawnGraphInstance":
            return [_compile_pcg_spawn_graph_instance(arguments)]
        if tool == f"{PCG_TOOLSET_PREFIX}.ExecuteGraphInstance":
            return [_compile_pcg_execute_graph_instance(arguments)]
        if tool == NIAGARA_CREATE_SYSTEM_TOOL:
            return [
                _compile_niagara_create_system(
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]
        if tool == NIAGARA_SET_SYSTEM_DATA_TOOL:
            return [
                _compile_niagara_set_system_data(
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]
        if tool == SEQUENCER_CREATE_SEQUENCE_TOOL:
            return [
                _compile_sequencer_create_sequence(
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]
        if tool in {
            SEQUENCER_OPEN_SEQUENCE_TOOL,
            SEQUENCER_SET_DISPLAY_RATE_TOOL,
            SEQUENCER_SET_PLAYBACK_RANGE_TOOL,
            SEQUENCER_SET_WORK_RANGE_TOOL,
        }:
            return [
                _compile_sequencer_sequence_operation(
                    tool,
                    arguments,
                    write_path=operation.get("write_path"),
                )
            ]
        if tool == "ProgrammaticToolset.ProgrammaticToolset.Execute":
            return [_compile_programmatic_toolset(arguments)]
        return [BackendCall(tool=tool, arguments=arguments)]

    def call(self, backend_call: BackendCall) -> dict[str, Any]:
        if self._client is None:
            raise RuntimeError("backend has not been initialized")
        if backend_call.safety_class == ToolSafetyClass.ESCAPE_HATCH:
            raise ValueError(
                f"escape_hatch tool '{backend_call.tool}' cannot execute "
                "automatically through official_ue58_mcp"
            )
        return self._client.call_tool(backend_call.tool, backend_call.arguments)

    def load_recommended_toolsets(self) -> list[dict[str, Any]]:
        if self._client is None:
            raise RuntimeError("backend has not been initialized")
        return self._client.load_recommended_toolsets(UE58_MCP_ADAPTATION_TOOLSETS)

    def list_tools(self) -> list[dict[str, Any]]:
        if self._client is None:
            raise RuntimeError("backend has not been initialized")
        if not hasattr(self._client, "list_tools"):
            return []
        return self._client.list_tools()

    def describe_toolset(self, toolset_name: str) -> Any:
        if self._client is None:
            raise RuntimeError("backend has not been initialized")
        if not hasattr(self._client, "describe_toolset"):
            return {"tools": []}
        return self._client.describe_toolset(toolset_name)

    def call_tool(
        self,
        tool: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        calls = self.compile({"tool": tool, "arguments": arguments or {}})
        return self.call(calls[0])

    @property
    def mcp_client(self) -> Any:
        if self._client is None:
            raise RuntimeError("backend has not been initialized")
        return self._client


def _is_light_component_resolve_operation(operation: dict[str, Any]) -> bool:
    kind = operation.get("kind")
    return (
        isinstance(kind, str)
        and kind.startswith("resolve_")
        and "_light_" in kind
        and kind.endswith("_component")
    )


def _is_light_component_configure_operation(operation: dict[str, Any]) -> bool:
    kind = operation.get("kind")
    return (
        isinstance(kind, str)
        and kind.startswith("configure_")
        and "_light_" in kind
        and "_component_" in kind
    )


def _compile_light_component_resolve(
    tool: Any,
    arguments: Any,
    *,
    kind: Any,
) -> BackendCall:
    if tool != OBJECT_GET_PROPERTIES_TOOL:
        raise ValueError(f"{kind} must use {OBJECT_GET_PROPERTIES_TOOL}")
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")
    instance = arguments.get("instance")
    actor_label = instance.get("actorLabel") if isinstance(instance, dict) else None
    if not isinstance(actor_label, str) or not actor_label.startswith(ACTOR_PREFIX):
        raise ValueError(f"{kind} requires an {ACTOR_PREFIX} actor label")
    if arguments.get("properties") != [LIGHT_COMPONENT_PROPERTY]:
        raise ValueError(f"{kind} may only resolve {LIGHT_COMPONENT_PROPERTY}")
    return BackendCall(tool=OBJECT_GET_PROPERTIES_TOOL, arguments=arguments)


def _compile_light_component_configure(
    tool: Any,
    arguments: Any,
    *,
    kind: Any,
) -> BackendCall:
    if tool != OBJECT_SET_PROPERTIES_TOOL:
        raise ValueError(f"{kind} must use {OBJECT_SET_PROPERTIES_TOOL}")
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")
    instance = arguments.get("instance")
    actor_label = (
        instance.get("componentFromActorLabel")
        if isinstance(instance, dict)
        else None
    )
    if not isinstance(actor_label, str) or not actor_label.startswith(ACTOR_PREFIX):
        raise ValueError(f"{kind} requires an {ACTOR_PREFIX} actor label")
    if not isinstance(instance, dict) or instance.get("componentProperty") != (
        LIGHT_COMPONENT_PROPERTY
    ):
        raise ValueError(f"{kind} may only configure {LIGHT_COMPONENT_PROPERTY}")
    values = arguments.get("values")
    value_errors = _light_component_value_errors(values, operation_kind=str(kind))
    if value_errors:
        raise ValueError(value_errors[0])
    return BackendCall(tool=OBJECT_SET_PROPERTIES_TOOL, arguments=arguments)


def _light_component_value_errors(
    values: Any,
    *,
    operation_kind: str,
) -> list[str]:
    if isinstance(values, str):
        try:
            values = json.loads(values)
        except json.JSONDecodeError:
            return [f"{operation_kind} values must be a JSON object string"]
    if not isinstance(values, dict) or not values:
        if isinstance(values, str):
            return [f"{operation_kind} values must be a JSON object string"]
        return [f"{operation_kind} values must be a non-empty dict"]
    errors: list[str] = []
    for key, value in values.items():
        if key not in LIGHT_COMPONENT_VALUE_KEYS:
            errors.append(
                f"{operation_kind} has unsupported light component property: {key}"
            )
            continue
        if key == "lightColor":
            errors.extend(_light_color_value_errors(value, operation_kind))
        elif not _is_number(value):
            errors.append(f"{operation_kind} {key} must be numeric")
        elif float(value) < 0.0:
            errors.append(f"{operation_kind} {key} must be non-negative")
    return errors


def _light_color_value_errors(value: Any, operation_kind: str) -> list[str]:
    if not isinstance(value, dict):
        return [f"{operation_kind} lightColor must be a dict"]
    errors: list[str] = []
    for channel in ("r", "g", "b", "a"):
        channel_value = value.get(channel)
        if not _is_number(channel_value):
            errors.append(f"{operation_kind} lightColor.{channel} must be numeric")
        elif not 0.0 <= float(channel_value) <= 1.0:
            errors.append(
                f"{operation_kind} lightColor.{channel} must be between 0 and 1"
            )
    for channel in sorted(set(value) - {"r", "g", "b", "a"}):
        errors.append(
            f"{operation_kind} lightColor has unsupported channel: {channel}"
        )
    return errors


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _compile_pcg_spawn_graph_instance(arguments: Any) -> BackendCall:
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")

    graph_ref = arguments.get("graph")
    assert_pcg_graph_ref_uses_package_asset_name(graph_ref)
    name = arguments.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("spawn_pcg_graph_instance arguments.name must be a string")
    if not name.startswith(ACTOR_PREFIX):
        raise ValueError(
            "spawn_pcg_graph_instance arguments.name "
            f"must start with {ACTOR_PREFIX}"
        )
    transform = arguments.get("transform")
    if not isinstance(transform, dict):
        raise ValueError("spawn_pcg_graph_instance arguments.transform must be a dict")
    _assert_pcg_transform_vectors(
        transform,
        "spawn_pcg_graph_instance arguments.transform",
    )
    json_params = arguments.get("jsonParams")
    if "jsonParams" in arguments:
        assert_pcg_json_params_is_policy_safe(
            json_params,
            "spawn_pcg_graph_instance arguments.jsonParams",
        )

    compiled_arguments = {
        "graph": graph_ref,
        "name": name,
        "transform": transform,
    }
    if isinstance(json_params, str):
        compiled_arguments["jsonParams"] = json_params

    return BackendCall(
        tool=f"{PCG_TOOLSET_PREFIX}.SpawnGraphInstance",
        arguments=compiled_arguments,
    )


def _assert_pcg_transform_vectors(transform: dict[str, Any], label: str) -> None:
    for key in ("location", "rotation", "scale"):
        if not _is_number_triplet(transform.get(key)):
            raise ValueError(f"{label}.{key} must contain exactly 3 numbers")


def _is_number_triplet(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            for item in value
        )
    )


def _compile_programmatic_toolset(arguments: Any) -> BackendCall:
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")
    assert_programmatic_toolset_payload_is_strict_dict_compatible(
        "ProgrammaticToolset.ProgrammaticToolset.Execute",
        arguments,
    )
    operation_errors = scene_iteration_programmatic_operation_policy_errors(
        arguments.get("operations")
    )
    if operation_errors:
        raise ValueError(operation_errors[0])
    context_errors = scene_iteration_programmatic_context_policy_errors(arguments)
    if context_errors:
        raise ValueError(context_errors[0])
    return BackendCall(
        tool="ProgrammaticToolset.ProgrammaticToolset.Execute",
        arguments=arguments,
    )


def _compile_pcg_execute_graph_instance(arguments: Any) -> BackendCall:
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")

    pcg_volume_ref = arguments.get("pCGVolume")
    if not isinstance(pcg_volume_ref, dict):
        raise ValueError(
            "execute_pcg_graph_instance arguments.pCGVolume must be a dict"
        )
    ref_path = pcg_volume_ref.get("refPath")
    if not isinstance(ref_path, str) or not ref_path.strip():
        raise ValueError(
            "execute_pcg_graph_instance arguments.pCGVolume.refPath must be a string"
        )
    if not ref_path.startswith(WRITE_SCOPE):
        raise ValueError(
            "execute_pcg_graph_instance arguments.pCGVolume.refPath "
            f"must stay under {WRITE_SCOPE}"
        )
    actor_name = _actor_name_from_ref_path(ref_path)
    if not actor_name.startswith(ACTOR_PREFIX):
        raise ValueError(
            "execute_pcg_graph_instance arguments.pCGVolume actor "
            f"must start with {ACTOR_PREFIX}"
        )

    return BackendCall(
        tool=f"{PCG_TOOLSET_PREFIX}.ExecuteGraphInstance",
        arguments={"pCGVolume": pcg_volume_ref},
    )


def _actor_name_from_ref_path(ref_path: str) -> str:
    actor_name = ref_path
    for separator in ("/", ":", "."):
        actor_name = actor_name.rsplit(separator, 1)[-1]
    return actor_name


def _compile_niagara_create_system(arguments: Any, *, write_path: Any) -> BackendCall:
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")

    target_path = arguments.get("target_path")
    if target_path is None:
        target_path = write_path
    if isinstance(target_path, str) and target_path.strip():
        assert_write_scope(target_path)
        asset_path, asset_name = _split_asset_target_path(target_path)
    else:
        asset_path = arguments.get("assetPath")
        asset_name = arguments.get("assetName")
        if not isinstance(asset_path, str) or not asset_path.strip():
            raise ValueError("create_niagara_system arguments.assetPath is required")
        if not isinstance(asset_name, str) or not asset_name.strip():
            raise ValueError("create_niagara_system arguments.assetName is required")
        target_path = f"{asset_path.rstrip('/')}/{asset_name}"
        assert_write_scope(target_path)

    template_system = arguments.get("template_system")
    if template_system is None:
        template_system = arguments.get("templateSystem")
    template_system = _normalize_object_ref_dict(template_system)
    template_ref_path = _assert_ref_path_dict(template_system, "template_system")
    if template_ref_path.startswith("/Game/") and not template_ref_path.startswith(
        WRITE_SCOPE
    ):
        raise ValueError(
            "create_niagara_system arguments.templateSystem.refPath must stay "
            f"under {WRITE_SCOPE} when it references /Game assets"
        )

    return BackendCall(
        tool=NIAGARA_CREATE_SYSTEM_TOOL,
        arguments={
            "assetName": asset_name,
            "assetPath": asset_path,
            "templateSystem": template_system,
        },
    )


def _compile_niagara_set_system_data(arguments: Any, *, write_path: Any) -> BackendCall:
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")

    system_ref = _normalize_object_ref_dict(arguments.get("system"))
    system_ref_path = _assert_ref_path_dict(system_ref, "system")
    assert_write_scope(system_ref_path)
    if isinstance(write_path, str) and write_path.strip():
        assert_write_scope(write_path)
        if _package_path_from_ref_path(system_ref_path) != write_path.rstrip("/"):
            raise ValueError(
                "set_niagara_system_data write_path must match system.refPath"
            )

    system_data = arguments.get("systemData")
    if system_data is None:
        system_data = arguments.get("system_data")
    if not isinstance(system_data, dict):
        raise ValueError("set_niagara_system_data arguments.systemData must be a dict")
    property_values = system_data.get("propertyValues")
    if not isinstance(property_values, str) or not property_values.strip():
        raise ValueError(
            "set_niagara_system_data arguments.systemData.propertyValues "
            "must be a non-empty JSON object string"
        )
    try:
        parsed_property_values = json.loads(property_values)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "set_niagara_system_data arguments.systemData.propertyValues "
            "must be a JSON object string"
        ) from exc
    if not isinstance(parsed_property_values, dict):
        raise ValueError(
            "set_niagara_system_data arguments.systemData.propertyValues "
            "must be a JSON object string"
        )

    return BackendCall(
        tool=NIAGARA_SET_SYSTEM_DATA_TOOL,
        arguments={
            "system": system_ref,
            "systemData": system_data,
        },
    )


def _split_asset_target_path(target_path: str) -> tuple[str, str]:
    path = target_path.rstrip("/")
    if "/" not in path:
        raise ValueError(f"Invalid target path: {target_path}")
    asset_path, asset_name = path.rsplit("/", 1)
    if not asset_path or not asset_name:
        raise ValueError(f"Invalid target path: {target_path}")
    return asset_path, asset_name


def _assert_ref_path_dict(value: Any, field_name: str) -> str:
    ref_path = value.get("refPath") if isinstance(value, dict) else None
    if not isinstance(ref_path, str) or not ref_path.strip():
        raise ValueError(f"{field_name} must include a refPath string")
    return ref_path


def _normalize_object_ref_dict(value: Any) -> Any:
    if not isinstance(value, dict):
        return value
    ref_path = value.get("refPath")
    if not isinstance(ref_path, str) or not ref_path.strip():
        return value
    normalized = dict(value)
    normalized["refPath"] = _object_ref_path(ref_path)
    return normalized


def _object_ref_path(ref_path: str) -> str:
    path = ref_path.rstrip("/")
    if "/" not in path:
        return path
    folder, asset_name = path.rsplit("/", 1)
    if "." in asset_name:
        return path
    return f"{folder}/{asset_name}.{asset_name}"


def _package_path_from_ref_path(ref_path: str) -> str:
    path = ref_path.rstrip("/")
    if "/" not in path:
        return path
    folder, asset_name = path.rsplit("/", 1)
    package_name = asset_name.split(".", 1)[0]
    return f"{folder}/{package_name}"


def _compile_sequencer_create_sequence(
    arguments: Any,
    *,
    write_path: Any,
) -> BackendCall:
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")

    target_path = arguments.get("target_path")
    if target_path is None:
        target_path = write_path
    if isinstance(target_path, str) and target_path.strip():
        assert_write_scope(target_path)
        package_path, asset_name = _split_asset_target_path(target_path)
    else:
        package_path = arguments.get("package_path")
        asset_name = arguments.get("asset_name")
        if not isinstance(package_path, str) or not package_path.strip():
            raise ValueError(
                "create_push_in_sequence arguments.package_path is required"
            )
        if not isinstance(asset_name, str) or not asset_name.strip():
            raise ValueError(
                "create_push_in_sequence arguments.asset_name is required"
            )
        assert_write_scope(f"{package_path.rstrip('/')}/{asset_name}")

    return BackendCall(
        tool=SEQUENCER_CREATE_SEQUENCE_TOOL,
        arguments={
            "package_path": package_path,
            "asset_name": asset_name,
        },
    )


def _compile_sequencer_sequence_operation(
    tool: str,
    arguments: Any,
    *,
    write_path: Any,
) -> BackendCall:
    if not isinstance(arguments, dict):
        raise ValueError("operation arguments must be a dict")

    sequence_ref = _normalize_object_ref_dict(arguments.get("sequence"))
    sequence_ref_path = _assert_ref_path_dict(sequence_ref, "sequence")
    assert_write_scope(sequence_ref_path)
    if isinstance(write_path, str) and write_path.strip():
        assert_write_scope(write_path)
        if _package_path_from_ref_path(sequence_ref_path) != write_path.rstrip("/"):
            raise ValueError(
                "sequencer push-in write_path must match sequence.refPath"
            )

    compiled_args: dict[str, Any] = {"sequence": sequence_ref}
    if tool == SEQUENCER_SET_DISPLAY_RATE_TOOL:
        numerator = _required_int(arguments, "numerator")
        denominator = _required_int(arguments, "denominator")
        if numerator <= 0:
            raise ValueError("numerator must be positive")
        if denominator <= 0:
            raise ValueError("denominator must be positive")
        compiled_args.update({"numerator": numerator, "denominator": denominator})
    elif tool == SEQUENCER_SET_PLAYBACK_RANGE_TOOL:
        start_frame = _required_int(arguments, "start_frame")
        end_frame = _required_int(arguments, "end_frame")
        if start_frame < 0:
            raise ValueError("start_frame must be non-negative")
        if end_frame <= start_frame:
            raise ValueError("end_frame must be greater than start_frame")
        compiled_args.update({"start_frame": start_frame, "end_frame": end_frame})
    elif tool == SEQUENCER_SET_WORK_RANGE_TOOL:
        start_seconds = _required_number(arguments, "start_seconds")
        end_seconds = _required_number(arguments, "end_seconds")
        if start_seconds < 0:
            raise ValueError("start_seconds must be non-negative")
        if end_seconds <= start_seconds:
            raise ValueError("end_seconds must be greater than start_seconds")
        compiled_args.update(
            {"start_seconds": start_seconds, "end_seconds": end_seconds}
        )

    return BackendCall(tool=tool, arguments=compiled_args)


def _sequencer_tool_for_kind(kind: Any) -> str | None:
    return {
        "open_push_in_sequence": SEQUENCER_OPEN_SEQUENCE_TOOL,
        "set_push_in_display_rate": SEQUENCER_SET_DISPLAY_RATE_TOOL,
        "set_push_in_playback_range": SEQUENCER_SET_PLAYBACK_RANGE_TOOL,
        "set_push_in_work_range": SEQUENCER_SET_WORK_RANGE_TOOL,
    }.get(kind)


def _required_int(arguments: dict[str, Any], name: str) -> int:
    value = arguments.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    return value


def _required_number(arguments: dict[str, Any], name: str) -> float:
    value = arguments.get(name)
    if not isinstance(value, int | float) or isinstance(value, bool):
        raise ValueError(f"{name} must be numeric")
    return float(value)


def build_official_backend_inventory(
    *,
    mcp_client: Any,
    mcp_url: str,
    uproject: str,
    ue_version: str,
    project_is_copy: bool,
    captured_at: str | None = None,
    host_os: str | None = None,
    read_only_probe_path: str,
    toolsets: Iterable[str] | None = None,
    actor_limit: int = 50,
    asset_limit: int = 50,
    include_editor_image: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build a read-only inventory for the default official UE5.8 MCP backend."""

    _assert_active_ue58_target(ue_version)

    captured_at = captured_at or datetime.now(UTC).replace(microsecond=0).isoformat()
    host_os = host_os or platform.system()
    selected_toolsets = list(toolsets or READ_ONLY_INVENTORY_TOOLSETS)

    initialize_result = mcp_client.initialize()
    mcp_client.send_initialized()
    loaded_toolsets = mcp_client.load_recommended_toolsets(selected_toolsets)
    read_only_inventory = mcp_client.collect_read_only_inventory(
        load_toolsets=False,
        actor_limit=actor_limit,
        asset_limit=asset_limit,
        include_editor_image=include_editor_image,
    )
    discovered_toolsets = list(mcp_client.list_toolsets())
    tools = list(mcp_client.list_tools())
    tool_safety_counts = _tool_safety_counts(tools)
    escape_hatches = _escape_hatches_from_tools(tools)

    probe = {
        "backend_id": BACKEND_ID,
        "captured_at": captured_at,
        "endpoint": mcp_url,
        "session_id": getattr(mcp_client, "session_id", None),
        "initialize_result": initialize_result,
        "loaded_toolsets": loaded_toolsets,
        "toolset_count": len(discovered_toolsets),
        "toolsets": discovered_toolsets,
        "ue58_mcp_adaptation": _ue58_mcp_adaptation_notes(discovered_toolsets),
        "tool_count": len(tools),
        "tools": tools,
        "read_only_inventory": read_only_inventory,
    }

    inventory = {
        "schema_version": SCHEMA_VERSION,
        "backend_id": BACKEND_ID,
        "captured_at": captured_at,
        "evidence_grade": "E3_READ_ONLY_PROBE",
        "capture_method": "read_only_probe",
        "claim_ids": ["CLM-0001", "CLM-0008"],
        "source": {
            "name": "UE5.8 official MCP / ToolsetRegistry",
            "url": "local:UE_5.8/Engine/Plugins/Experimental/ModelContextProtocol",
            "version_basis": "local UE5.8 official MCP read-only probe",
        },
        "environment": {
            "host_os": host_os,
            "ue_version": ue_version,
            "uproject": uproject,
            "project_is_copy": project_is_copy,
        },
        "transport": _transport_from_url(mcp_url),
        "counts": {
            "mcp_tools": len(tools),
            "actions": 0,
            "categories": _tool_categories(tools),
            "raw_inventory_path": read_only_probe_path,
        },
        "safety": {
            "classifies_read_write": tool_safety_counts.get("unknown", 0) == 0,
            "supports_dry_run": False,
            "supports_rollback": False,
            "supports_write_scope_guard": False,
            "supports_source_control_status": False,
            "escape_hatches": escape_hatches,
        },
        "claimed_features": _feature_flags_from_tools(tools, read_only_inventory),
        "observed_features": _feature_flags_from_tools(tools, read_only_inventory),
        "operation_mapping": _operation_mapping_from_tools(tools),
        "write_scope_guard_proof": {
            "proved": False,
            "notes": "Read-only probe only; write-scope guard remains implemented by amara_local safety/driver.",
        },
        "network_observations": _network_observations_from_url(mcp_url),
        "install_footprint": {
            "requires_project_plugin": False,
            "modifies_uproject": False,
            "requires_engine_build": False,
            "requires_project_copy": False,
            "uninstall_notes": "Official UE5.8 engine plugin; this probe does not install or modify a project.",
        },
        "probe": {
            "status": "read_only_passed",
            "read_only_probe_path": read_only_probe_path,
            "blockers": [],
        },
        "license": {
            "declared": "Unreal Engine EULA / Epic Games",
            "commercial_allowed": "unknown",
            "notes": "License review is outside this read-only inventory.",
        },
        "decision": {
            "recommendation": "default_backend",
            "rationale": "Current amara_local implementation already targets official UE5.8 MCP; this probe records read-only evidence without enabling writes.",
            "next_action": "Add safety classification and schema hash before treating tool inventory as execute evidence.",
        },
    }
    inventory["tool_safety_counts"] = tool_safety_counts
    return inventory, probe


def _ue58_mcp_adaptation_notes(toolsets: list[dict[str, Any]]) -> dict[str, Any]:
    discovered_names = {
        name
        for toolset in toolsets
        if isinstance(name := toolset.get("name"), str) and name
    }
    return {
        "do_not_compile_ue": True,
        "mcp_plugin": "Enable ModelContextProtocol in the .uproject and start the MCP server from the editor/runtime context.",
        "startup_commands": [
            "ModelContextProtocol.StartServer",
            "ModelContextProtocol.GenerateClientConfig ClaudeCode",
        ],
        "endpoint_rule": "Use configured endpoint discovery; UE5.8 examples may expose http://127.0.0.1:8000/mcp while amara_local defaults to http://127.0.0.1:8586/mcp.",
        "handshake_rule": "initialize returns Mcp-Session-Id, then send notifications/initialized before tools/list or tools/call.",
        "session_rule": "Mcp-Session-Id is invalid after editor restart and may expire after inactivity; reinitialize before retrying.",
        "toolset_count_is_live_discovery": True,
        "important_toolsets": UE58_MCP_ADAPTATION_TOOLSETS,
        "observed_important_toolsets": sorted(
            discovered_names.intersection(UE58_MCP_ADAPTATION_TOOLSETS)
        ),
        "missing_important_toolsets": sorted(
            set(UE58_MCP_ADAPTATION_TOOLSETS).difference(discovered_names)
        ),
        "pcg_graph_path_rule": "PCG graph refs must use Package.AssetName, for example /PCG/.../SimpleForest.SimpleForest.",
        "object_property_name_rule": "ObjectTools JSON property names follow UE reflection mappings; call list_properties before set_properties and copy exact names.",
        "render_state_rule": "set_properties can update UPROPERTY data without refreshing render state; prefer creation-time initialization for visual material overrides until a render-dirty path is proven.",
        "programmatic_toolset_rule": "ProgrammaticToolset strict dict payloads may reject dict.get(key, default); generated scripts should use explicit key access after validation.",
        "batching_rule": "Use ProgrammaticToolset or explicit batch operations for repeated editor edits instead of hundreds of individual call_tool requests.",
        "screenshot_rule": "Screenshots can be stale when the workstation is locked; corroborate visual checks with logs or data when capture freshness is uncertain.",
    }


def _assert_active_ue58_target(ue_version: str) -> None:
    if is_active_ue_version(ue_version):
        return
    if is_frozen_backup_ue_version(ue_version):
        raise ValueError(
            "UE5.7 is frozen backup/reference only; active plugin development "
            f"targets {ACTIVE_UE_VERSION_LABEL}."
        )
    raise ValueError(
        f"unsupported active UE version for official_ue58_mcp: {ue_version}. "
        f"Active plugin development targets {ACTIVE_UE_VERSION_LABEL}."
    )


def _transport_from_url(url: str) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    return {
        "type": "streamable_http" if parsed.scheme in {"http", "https"} else "unknown",
        "endpoint": url,
        "port": parsed.port or (443 if parsed.scheme == "https" else 80),
        "auth": "none",
        "bind_scope": _bind_scope(parsed.hostname or ""),
    }


def _network_observations_from_url(url: str) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    return {
        "bind_address": parsed.hostname or "",
        "auth_required": False,
        "external_calls_observed": False,
        "notes": "Client endpoint observation only; server bind address still requires OS-level verification.",
    }


def _bind_scope(host: str) -> str:
    normalized = host.lower()
    if normalized in {"127.0.0.1", "localhost", "::1"}:
        return "loopback"
    return "unknown"


def _tool_categories(tools: list[dict[str, Any]]) -> list[str]:
    categories = {_tool_category(str(tool.get("name", ""))) for tool in tools}
    return sorted(category for category in categories if category)


def _tool_category(tool_name: str) -> str:
    if not tool_name:
        return ""
    if tool_name.startswith("ToolsetRegistry."):
        return "ToolsetRegistry"
    parts = tool_name.split(".")
    if len(parts) <= 1:
        return tool_name
    return ".".join(parts[:-1])


def _feature_flags_from_tools(
    tools: list[dict[str, Any]],
    read_only_inventory: dict[str, Any],
) -> dict[str, bool]:
    names = " ".join(str(tool.get("name", "")) for tool in tools).lower()
    assets_count = _bounded_count(read_only_inventory.get("assets"))
    actors_count = _bounded_count(read_only_inventory.get("actors"))
    return {
        "assets": assets_count > 0 or "asset" in names,
        "actors": actors_count > 0 or "actor" in names or "scene" in names,
        "sequencer": "sequencer" in names,
        "niagara": "niagara" in names,
        "blueprints": "blueprint" in names,
        "materials": "material" in names,
        "control_rig": "controlrig" in names or "control_rig" in names,
        "slate_or_ui": "slate" in names or "ui" in names,
        "screenshots": "capture" in names or "screenshot" in names or "image" in names,
        "logs": "log" in names,
        "pie": "pie" in names,
        "source_or_api_index": False,
        "project_impact_analysis": False,
    }


def _bounded_count(value: Any) -> int:
    if isinstance(value, dict) and isinstance(value.get("count"), int):
        return value["count"]
    return 0


def _operation_mapping_from_tools(tools: list[dict[str, Any]]) -> list[dict[str, str]]:
    names = {str(tool.get("name", "")) for tool in tools}
    mappings: list[dict[str, str]] = []
    candidates = {
        "find_assets": "toolset_registry.toolsets.core.asset.AssetTools.find_assets",
        "find_actors": "toolset_registry.toolsets.core.scene.SceneTools.find_actors",
        "capture_editor_screenshot": "EditorToolset.EditorAppToolset.CaptureViewport",
    }
    for canonical_operation, backend_call in candidates.items():
        if backend_call in names:
            mappings.append(
                {
                    "canonical_operation": canonical_operation,
                    "backend_call": backend_call,
                    "safety_class": "read_only",
                    "evidence_grade": "E3_READ_ONLY_PROBE",
                }
            )
    return mappings


def _tool_safety_counts(tools: list[dict[str, Any]]) -> dict[str, int]:
    counts = {safety_class.value: 0 for safety_class in ToolSafetyClass}
    for tool in tools:
        tool_name = str(tool.get("name", ""))
        counts[classify_tool(tool_name).value] += 1
    return counts


def _escape_hatches_from_tools(tools: list[dict[str, Any]]) -> list[str]:
    hatches = {
        _escape_hatch_label(str(tool.get("name", "")))
        for tool in tools
        if classify_tool(str(tool.get("name", ""))) == ToolSafetyClass.ESCAPE_HATCH
    }
    return sorted(hatch for hatch in hatches if hatch)


def _escape_hatch_label(tool_name: str) -> str:
    normalized = tool_name.lower()
    if "execute_python" in normalized:
        return "execute_python"
    if "programmatictoolset" in normalized:
        return "programmatic_toolset"
    if "slateinspectortoolset" in normalized:
        return "slate_ui_automation"
    if "console" in normalized:
        return "console"
    if "filesystem" in normalized or "file_system" in normalized:
        return "filesystem"
    if "project_settings" in normalized:
        return "project_settings"
    if "raw_cpp" in normalized:
        return "raw_cpp"
    return "unknown"
