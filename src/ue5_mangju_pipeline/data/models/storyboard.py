"""Storyboard models for T3."""

from pydantic import BaseModel, Field


class ShotModel(BaseModel):
    shot_id: str
    beat_id: str
    shot_size: str
    duration_sec: float
    camera_motion: str
    focus: str
    transition: str


class StoryboardModel(BaseModel):
    schema_version: str
    shots: list[ShotModel] = Field(default_factory=list)

