"""Curated asset registry for virtual-production scene construction."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


REGISTRY_PATH = Path(__file__).with_name("registry.json")
VALID_CATEGORIES = frozenset({"set", "hero", "prop", "fx", "animation"})
VALID_KINDS = frozenset({"real", "blockout"})
# Registry entry lifecycle (T1 review MAJOR M1). A `reserved` entry claims
# a real-kind slot before the underlying Fab asset is wired in; vp_completion
# and the final-stage blockout gate must still treat reserved entries as
# `placeholder` so a hand-authored plan cannot sneak a "real" final-stage
# actor through the gate by referencing an unwired reserved slot.
VALID_STATES = frozenset({"ready", "reserved"})
DEFAULT_STATE = "ready"
# Path-prefix governance for asset registry entries (T1 review MAJOR M3).
#
# `kind=real` must live under `/Game/` (project scope); engine content and
# `/Temp/` paths are rejected because real entries are how we read Fab
# imports and project-side assets. The plan-level write scope gate
# (`amara_local.safety.assert_write_scope`) independently enforces
# `/Game/AI_Drafts/` for amara-generated writes; registry paths are read
# references and may legitimately live under `/Game/FabImport/`,
# `/Game/<PluginName>/`, etc.
#
# `kind=blockout` may only reference engine primitive paths under
# `/Engine/BasicShapes/`; the registry is the explicit allowlist for
# blockout so hand-authored blockout entries cannot smuggle in
# unmanaged project assets.
PROJECT_ASSET_PREFIX = "/Game/"
BLOCKOUT_ASSET_PREFIX = "/Engine/BasicShapes/"


class AssetRegistryError(ValueError):
    """Raised when asset registry data is missing or malformed."""


@dataclass(frozen=True)
class AssetEntry:
    entry_id: str
    asset_path: str
    category: str
    kind: str
    source: str
    license_note: str
    state: str = DEFAULT_STATE

    @property
    def is_blockout(self) -> bool:
        return self.kind == "blockout"

    @property
    def is_reserved(self) -> bool:
        return self.state == "reserved"


def load_registry(path: str | Path = REGISTRY_PATH) -> dict[str, AssetEntry]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return parse_registry(payload)


def parse_registry(payload: Any) -> dict[str, AssetEntry]:
    if not isinstance(payload, list):
        raise AssetRegistryError("asset registry must be a list")
    entries: dict[str, AssetEntry] = {}
    for index, item in enumerate(payload):
        entry = _parse_entry(item, index=index)
        if entry.entry_id in entries:
            raise AssetRegistryError(
                f"asset registry entry_id is duplicated: {entry.entry_id}"
            )
        entries[entry.entry_id] = entry
    return entries


def resolve(entry_id: str, *, registry: dict[str, AssetEntry] | None = None) -> AssetEntry:
    if not isinstance(entry_id, str) or not entry_id.strip():
        raise AssetRegistryError("asset registry entry_id must be a non-empty string")
    entries = load_registry() if registry is None else registry
    try:
        return entries[entry_id]
    except KeyError as exc:
        raise AssetRegistryError(f"asset registry entry is not registered: {entry_id}") from exc


def _parse_entry(item: Any, *, index: int) -> AssetEntry:
    if not isinstance(item, dict):
        raise AssetRegistryError(f"asset registry entry #{index} must be an object")
    entry_id = _required_string(item, "entry_id", index=index)
    asset_path = _required_string(item, "asset_path", index=index)
    category = _required_string(item, "category", index=index)
    kind = _required_string(item, "kind", index=index)
    source = _required_string(item, "source", index=index)
    license_note = _required_string(item, "license_note", index=index)
    state = _optional_state(item, index=index)
    if category not in VALID_CATEGORIES:
        raise AssetRegistryError(
            f"asset registry entry {entry_id} has invalid category: {category}"
        )
    if kind not in VALID_KINDS:
        raise AssetRegistryError(
            f"asset registry entry {entry_id} has invalid kind: {kind}"
        )
    _assert_asset_path_matches_kind(entry_id, asset_path, kind)
    return AssetEntry(
        entry_id=entry_id,
        asset_path=asset_path,
        category=category,
        kind=kind,
        source=source,
        license_note=license_note,
        state=state,
    )


def _optional_state(item: dict[str, Any], *, index: int) -> str:
    if "state" not in item:
        return DEFAULT_STATE
    value = item.get("state")
    if not isinstance(value, str) or not value.strip():
        raise AssetRegistryError(
            f"asset registry entry #{index} field state must be a non-empty string"
        )
    normalized = value.strip()
    if normalized not in VALID_STATES:
        raise AssetRegistryError(
            f"asset registry entry #{index} has invalid state: {normalized}"
        )
    return normalized


def _assert_asset_path_matches_kind(entry_id: str, asset_path: str, kind: str) -> None:
    """Enforce that asset_path shape matches kind (T1 review MAJOR M3).

    `kind=real` paths must live under `/Game/` so engine content and
    transient `/Temp/` paths cannot masquerade as project assets.
    `kind=blockout` paths must live under `/Engine/BasicShapes/` so
    hand-authored blockout entries stay within the engine primitive
    allowlist and cannot smuggle in unmanaged project assets.
    """

    if kind == "real":
        if not asset_path.startswith(PROJECT_ASSET_PREFIX):
            raise AssetRegistryError(
                f"asset registry entry {entry_id} kind=real asset_path must "
                f"start with {PROJECT_ASSET_PREFIX}; got {asset_path!r}"
            )
        return
    if kind == "blockout":
        if not asset_path.startswith(BLOCKOUT_ASSET_PREFIX):
            raise AssetRegistryError(
                f"asset registry entry {entry_id} kind=blockout asset_path must "
                f"start with {BLOCKOUT_ASSET_PREFIX}; got {asset_path!r}"
            )


def _required_string(item: dict[str, Any], key: str, *, index: int) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AssetRegistryError(
            f"asset registry entry #{index} field {key} must be a non-empty string"
        )
    return value.strip()


def operation_asset_metadata(entry: AssetEntry) -> dict[str, Any]:
    return {
        "asset_registry_entry_id": entry.entry_id,
        "asset_source": entry.kind,
        "asset_category": entry.category,
        "asset_state": entry.state,
        "is_blockout": entry.is_blockout,
    }
