"""Feedback learning log models for T11."""

from pydantic import BaseModel


class FeedbackEntryModel(BaseModel):
    trace_id: str
    pipeline_version: str
    task_status: str
    log_path: str
    issue_count: int
    high_severity_count: int
    primary_deviation_reason: str
    human_feedback: str
    created_at: str

