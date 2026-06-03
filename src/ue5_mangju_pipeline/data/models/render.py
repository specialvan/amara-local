"""Render control models for T7."""

from pydantic import BaseModel


class RenderJobModel(BaseModel):
    job_id: str
    quality: str
    resolution: str
    aa_samples: int
    output_format: str


class RenderTaskPayloadModel(BaseModel):
    schema_version: str
    trace_id: str
    jobs: dict[str, RenderJobModel]
    task_status: str
    log_path: str
    retryable: bool

