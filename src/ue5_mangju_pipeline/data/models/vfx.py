"""VFX output models for T5."""

from pydantic import BaseModel, Field


class VfxEffectModel(BaseModel):
    effect_id: str
    template: str
    emission_rate: float
    lifetime: float
    color_curve: list[str] = Field(default_factory=list)
    alpha_curve: list[float] = Field(default_factory=list)
    noise_strength: float


class VfxPayloadModel(BaseModel):
    schema_version: str
    effects: list[VfxEffectModel] = Field(default_factory=list)

