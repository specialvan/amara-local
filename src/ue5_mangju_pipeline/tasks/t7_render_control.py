"""T7: build render task payloads from assembled project config."""

from pathlib import Path

from ue5_mangju_pipeline.data.models.render import RenderJobModel, RenderTaskPayloadModel
from ue5_mangju_pipeline.data.schema_version import SCHEMA_VERSION


class RenderControlService:
    """Generate preview/final render jobs with task tracking metadata."""

    def build_jobs(self, project_payload: dict, output_root: str | Path = "outputs/render") -> dict:
        trace_id = str(project_payload.get("trace_id", "trace_unknown"))
        render_jobs = project_payload.get("render_jobs", {})
        preview_job = render_jobs.get("preview", {})
        final_job = render_jobs.get("final", {})

        output_dir = Path(output_root)
        output_dir.mkdir(parents=True, exist_ok=True)
        log_path = output_dir / f"{trace_id}.log"

        payload = RenderTaskPayloadModel(
            schema_version=SCHEMA_VERSION,
            trace_id=trace_id,
            jobs={
                "preview": RenderJobModel(**preview_job),
                "final": RenderJobModel(**final_job),
            },
            task_status="ready",
            log_path=str(log_path),
            retryable=True,
        )
        return payload.model_dump(mode="python")

