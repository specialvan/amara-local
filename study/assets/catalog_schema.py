"""Shared asset catalog schema consumed by amara_local."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class AssetCatalogItem(BaseModel):
    """Asset record aligned with the amara_local Phase A catalog contract."""

    asset_path: str
    type: str
    bounds_cm: dict[str, float]
    tags: list[str] = Field(default_factory=list)
    approved_use: list[str] = Field(default_factory=list)
    quality_flag: Literal["approved", "candidate", "rejected"] = "candidate"
    visual_refs: list[str] = Field(default_factory=list)
    text_embedding_ref: str = ""
    visual_embedding_ref: str = ""
    risk: Literal["safe", "review", "blocked"] = "review"
    source: dict[str, Any] = Field(default_factory=dict)

    def to_shared_record(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
