"""Action orchestration models for T4."""

from pydantic import BaseModel, Field


class ActionUnitModel(BaseModel):
    action_id: str
    shot_id: str
    startup: float
    charge: float
    burst: float
    recovery: float
    hit_react: str = ""
    displacement: str = ""
    facial_change: str = ""
    animation_state_key: str


class ActionPlanModel(BaseModel):
    schema_version: str
    actions: list[ActionUnitModel] = Field(default_factory=list)

