"""Niagara apply adapter."""

from typing import Any


class NiagaraAdapter:
    """Apply Niagara systems to UE5 or simulate in dry-run mode."""

    def __init__(self, unreal_module: Any | None, dry_run: bool) -> None:
        self._unreal = unreal_module
        self._dry_run = dry_run

    def apply(self, systems: list[dict]) -> dict:
        self._ensure_live_capability()
        operations: list[dict] = []
        for system in systems:
            effect_id = str(system.get("effect_id", "unknown_effect"))
            if not self._dry_run and self._unreal is not None and hasattr(self._unreal, "apply_niagara_system"):
                self._unreal.apply_niagara_system(effect_id, system)
            operations.append(
                {
                    "operation": "apply_niagara_system",
                    "effect_id": effect_id,
                    "mode": "dry_run" if self._dry_run else "live",
                }
            )
        return {"applied_systems": len(systems), "operations": operations}

    def _ensure_live_capability(self) -> None:
        if self._dry_run:
            return
        if self._unreal is None or not hasattr(self._unreal, "apply_niagara_system"):
            raise RuntimeError("Live apply target missing required method: apply_niagara_system")
