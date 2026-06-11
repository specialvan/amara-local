"""Study store schemas shared with ingestion and retrieval code."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class TechniqueCard(BaseModel):
    """Structured technique knowledge distilled from project/docs/media channels."""

    card_id: str
    title: str
    source: dict[str, Any]
    content_hash: str
    tools: list[str] = Field(default_factory=list)
    technique_tags: list[str] = Field(default_factory=list)
    narration: list[dict[str, Any]] = Field(default_factory=list)
    screen_ocr: list[dict[str, Any]] = Field(default_factory=list)
    vlm_notes: list[dict[str, Any]] = Field(default_factory=list)
    project_graph: dict[str, Any] = Field(default_factory=dict)
    assets: list[str] = Field(default_factory=list)
    asset_details: list[dict[str, Any]] = Field(default_factory=list)
    script_reference_details: list[dict[str, Any]] = Field(default_factory=list)
    maps_to_templates: list[str] = Field(default_factory=list)
    executable_confidence: Literal["high", "mid", "low"]
    review_status: Literal["auto", "curated"] = "auto"
    embedding_ref: str = ""


class IngestItem(BaseModel):
    """Queue item contract for idempotent processing."""

    item_id: str
    path: str
    kind: Literal["video", "project_zip", "asset", "subtitle", "pdf", "audio", "doc", "project_file"]
    content_hash: str
    tier_done: list[str] = Field(default_factory=list)
    status: Literal["pending", "done", "blocked"] = "pending"
    blocker: str | None = None
