"""Runtime bridge for Unreal Python module access."""

from importlib import import_module
from types import ModuleType
from typing import Any
from collections.abc import Callable


class UE5Runtime:
    """Resolve and provide Unreal Python module when available."""

    def __init__(
        self,
        unreal_module: Any | None = None,
        bridge_factory: Callable[[Any, dict[str, Any]], Any] | None = None,
    ) -> None:
        self._unreal_module = unreal_module
        self._bridge_factory = bridge_factory

    @property
    def unreal_module(self) -> Any | None:
        if self._unreal_module is not None:
            return self._unreal_module
        self._unreal_module = self._try_import_unreal()
        return self._unreal_module

    def require_unreal(self) -> Any:
        module = self.unreal_module
        if module is None:
            raise RuntimeError(
                "Unreal Python module is unavailable. Run inside UE5 Python runtime or use dry_run=True."
            )
        return module

    def resolve_apply_target(self, project_payload: dict[str, Any] | None = None) -> Any:
        """Resolve an object exposing apply_* hooks for live execution."""
        payload = project_payload or {}
        unreal_module = self.require_unreal()
        if self._supports_apply_hooks(unreal_module):
            return unreal_module
        if bool(payload.get("disable_ue5_bridge", False)):
            return unreal_module

        if self._bridge_factory is not None:
            target = self._bridge_factory(unreal_module, payload)
            if target is None:
                raise RuntimeError("Bridge factory returned None for live apply target.")
            return target

        bridge_module_path = str(
            payload.get(
                "ue5_bridge_module",
                "ue5_mangju_pipeline.integrations.ue5.unreal_live_bridge_template",
            )
        )
        target = self._try_build_bridge(bridge_module_path, unreal_module, payload, explicit_override="ue5_bridge_module" in payload)
        if target is not None:
            return target
        return unreal_module

    def _try_import_unreal(self) -> ModuleType | None:
        try:
            return import_module("unreal")
        except Exception:
            return None

    def _try_build_bridge(
        self,
        bridge_module_path: str,
        unreal_module: Any,
        project_payload: dict[str, Any],
        *,
        explicit_override: bool,
    ) -> Any | None:
        try:
            bridge_module = import_module(bridge_module_path)
        except Exception as exc:
            if explicit_override:
                raise RuntimeError(f"Failed to import ue5 bridge module: {bridge_module_path}") from exc
            return None

        builder = getattr(bridge_module, "build_unreal_bridge", None)
        if builder is None:
            if explicit_override:
                raise RuntimeError(f"Bridge module missing build_unreal_bridge(): {bridge_module_path}")
            return None
        return builder(unreal_module, project_payload)

    def _supports_apply_hooks(self, target: Any) -> bool:
        return all(
            hasattr(target, name)
            for name in ("apply_sequencer_track", "apply_niagara_system", "apply_render_job")
        )
