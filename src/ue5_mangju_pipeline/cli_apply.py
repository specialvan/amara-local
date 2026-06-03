"""Helpers for CLI apply-ue5 payload preparation."""

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


def prepare_bundle_for_apply(
    bundle: dict[str, Any],
    *,
    bridge_module: str | None = None,
    disable_bridge: bool = False,
    live_context_json: str | Path | None = None,
) -> dict[str, Any]:
    """Return a prepared bundle with optional UE5 bridge overrides."""
    prepared = deepcopy(bundle)
    project = prepared.get("project")
    if not isinstance(project, dict):
        raise ValueError("bundle payload missing 'project' block.")

    if bridge_module:
        project["ue5_bridge_module"] = bridge_module
    if disable_bridge:
        project["disable_ue5_bridge"] = True
    if live_context_json:
        context = _load_live_context(live_context_json)
        existing = project.get("ue5_live_context", {})
        if not isinstance(existing, dict):
            existing = {}
        merged = {**existing, **context}
        project["ue5_live_context"] = merged
    return prepared


def _load_live_context(path: str | Path) -> dict[str, Any]:
    context_path = Path(path)
    data = json.loads(context_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("live context json must be an object.")
    return data

