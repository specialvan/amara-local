"""Apply assembled project config to UE5 adapters."""

from typing import Any

from ue5_mangju_pipeline.integrations.ue5.mrq_adapter import MRQAdapter
from ue5_mangju_pipeline.integrations.ue5.niagara_adapter import NiagaraAdapter
from ue5_mangju_pipeline.integrations.ue5.runtime import UE5Runtime
from ue5_mangju_pipeline.integrations.ue5.sequencer_adapter import SequencerAdapter


class UE5ProjectApplier:
    """Execute project config against UE5 runtime (or dry-run)."""

    def __init__(self, runtime: UE5Runtime | None = None) -> None:
        self._runtime = runtime or UE5Runtime()

    def apply(self, project_payload: dict[str, Any], *, dry_run: bool = True) -> dict:
        apply_target = None if dry_run else self._runtime.resolve_apply_target(project_payload)

        sequencer_payload = project_payload.get("sequencer", {})
        niagara_payload = project_payload.get("niagara", {})
        render_jobs = project_payload.get("render_jobs", {})
        blueprint_payload = project_payload.get("blueprint", {})

        sequencer_result = SequencerAdapter(apply_target, dry_run=dry_run).apply(
            sequencer_payload.get("tracks", [])
        )
        niagara_result = NiagaraAdapter(apply_target, dry_run=dry_run).apply(
            niagara_payload.get("systems", [])
        )
        mrq_result = MRQAdapter(apply_target, dry_run=dry_run).apply(render_jobs)

        return {
            "trace_id": project_payload.get("trace_id", "trace_unknown"),
            "mode": "dry_run" if dry_run else "live",
            "summary": {
                "blueprint_states": len(blueprint_payload.get("animation_states", [])),
                "sequencer_tracks": sequencer_result["applied_tracks"],
                "niagara_systems": niagara_result["applied_systems"],
                "render_jobs": mrq_result["applied_jobs"],
            },
            "details": {
                "sequencer": sequencer_result,
                "niagara": niagara_result,
                "mrq": mrq_result,
            },
        }
