"""Sequencer apply adapter."""

from typing import Any


class SequencerAdapter:
    """Apply sequencer tracks to UE5 or simulate in dry-run mode."""

    def __init__(self, unreal_module: Any | None, dry_run: bool) -> None:
        self._unreal = unreal_module
        self._dry_run = dry_run

    def apply(self, tracks: list[dict]) -> dict:
        self._ensure_live_capability()
        operations: list[dict] = []
        for track in tracks:
            shot_id = str(track.get("shot_id", "unknown_shot"))
            if not self._dry_run and self._unreal is not None and hasattr(self._unreal, "apply_sequencer_track"):
                self._unreal.apply_sequencer_track(shot_id, track)
            operations.append(
                {
                    "operation": "apply_sequencer_track",
                    "shot_id": shot_id,
                    "mode": "dry_run" if self._dry_run else "live",
                }
            )
        return {"applied_tracks": len(tracks), "operations": operations}

    def _ensure_live_capability(self) -> None:
        if self._dry_run:
            return
        if self._unreal is None or not hasattr(self._unreal, "apply_sequencer_track"):
            raise RuntimeError("Live apply target missing required method: apply_sequencer_track")
