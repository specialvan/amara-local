"""Structured script models for T1."""

from pydantic import BaseModel, Field


class BeatModel(BaseModel):
    beat_id: str
    beat: str
    emotion: str = ""
    conflict: str = ""


class SceneModel(BaseModel):
    scene_id: str
    scene: str
    characters: list[str] = Field(default_factory=list)
    emotion: str = ""
    conflict: str = ""
    beats: list[BeatModel] = Field(default_factory=list)


class ScriptModel(BaseModel):
    schema_version: str
    scenes: list[SceneModel] = Field(default_factory=list)

