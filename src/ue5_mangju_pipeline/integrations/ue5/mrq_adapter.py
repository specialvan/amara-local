"""Movie Render Queue apply adapter."""

from typing import Any


class MRQAdapter:
    """Apply render jobs to UE5 MRQ or simulate in dry-run mode."""

    def __init__(self, unreal_module: Any | None, dry_run: bool) -> None:
        self._unreal = unreal_module
        self._dry_run = dry_run

    def apply(self, render_jobs: dict) -> dict:
        self._ensure_live_capability()
        operations: list[dict] = []
        for key in ("preview", "final"):
            job = render_jobs.get(key)
            if not job:
                continue
            job_id = str(job.get("job_id", f"unknown_{key}_job"))
            if not self._dry_run and self._unreal is not None and hasattr(self._unreal, "apply_render_job"):
                self._unreal.apply_render_job(job_id, job)
            operations.append(
                {
                    "operation": "apply_render_job",
                    "job_id": job_id,
                    "quality": job.get("quality", key),
                    "mode": "dry_run" if self._dry_run else "live",
                }
            )
        return {"applied_jobs": len(operations), "operations": operations}

    def _ensure_live_capability(self) -> None:
        if self._dry_run:
            return
        if self._unreal is None or not hasattr(self._unreal, "apply_render_job"):
            raise RuntimeError("Live apply target missing required method: apply_render_job")
