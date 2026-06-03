"""Styleboard models for T9."""

from pydantic import BaseModel, Field


class StyleProfileModel(BaseModel):
    palette: list[str] = Field(default_factory=list)
    contrast: float
    paper_texture: float
    ink_bleed: float
    edge_softness: float
    constraints: list[str] = Field(default_factory=list)


class StyleboardPayloadModel(BaseModel):
    schema_version: str
    style_profile: StyleProfileModel

