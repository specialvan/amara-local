"""Build TechniqueCards from Phase V1 video evidence."""

from __future__ import annotations

import hashlib
import re

from study.cards.embeddings import local_embedding_ref
from study.store.models import TechniqueCard
from study.video.models import NarrationChunk, ScreenOcrEntry, TimelineStep, VideoJob


def build_video_card(
    job: VideoJob,
    *,
    narration: list[NarrationChunk],
    screen_ocr: list[ScreenOcrEntry],
    timeline: list[TimelineStep],
    vlm_notes: list[dict[str, str]] | None = None,
) -> TechniqueCard:
    card_id = _card_id(job)
    evidence_text = _evidence_text(job, narration, screen_ocr, timeline)
    tags = _technique_tags(evidence_text)
    templates = _template_candidates(tags)
    has_ocr = bool(screen_ocr)
    return TechniqueCard(
        card_id=card_id,
        title=f"{job.topic} video evidence",
        source={
            "path": job.source_path,
            "kind": job.source_kind,
            "time_range": job.time_range.to_label(),
            "job_id": job.job_id,
        },
        content_hash=job.content_fingerprint,
        tools=_tools(evidence_text),
        technique_tags=tags,
        narration=[chunk.model_dump(mode="json") for chunk in narration],
        screen_ocr=[entry.model_dump(mode="json") for entry in screen_ocr],
        vlm_notes=vlm_notes or [],
        project_graph={
            "video_job_id": job.job_id,
            "linked_project_card_id": job.linked_project_card_id,
            "timeline": [step.model_dump(mode="json") for step in timeline],
        },
        maps_to_templates=templates,
        executable_confidence="mid" if narration and has_ocr else "low",
        review_status="auto",
        embedding_ref=local_embedding_ref(card_id),
    )


def _card_id(job: VideoJob) -> str:
    digest = hashlib.sha1(f"{job.job_id}|{job.content_fingerprint}".encode("utf-8")).hexdigest()[:12]
    safe_topic = re.sub(r"[^a-zA-Z0-9_\-]+", "_", job.topic.strip()).strip("_") or "video"
    return f"video/{safe_topic}/{digest}"


def _evidence_text(
    job: VideoJob,
    narration: list[NarrationChunk],
    screen_ocr: list[ScreenOcrEntry],
    timeline: list[TimelineStep],
) -> str:
    chunks = [job.topic]
    chunks.extend(item.text for item in narration)
    chunks.extend(item.text for item in screen_ocr)
    chunks.extend(item.narration for item in timeline)
    return " ".join(chunks).lower().replace("_", " ")


def _tools(text: str) -> list[str]:
    tools: list[str] = []
    if "houdini" in text:
        tools.append("Houdini")
    if "niagara" in text:
        tools.append("Niagara")
    if "ue5" in text or "unreal" in text:
        tools.append("UE5")
    return tools


def _technique_tags(text: str) -> list[str]:
    tags: list[str] = ["video.phase_v1"]
    if "water attack" in text or ("water" in text and "impact" in text):
        tags.append("fx.water_attack")
    if "niagara" in text:
        tags.append("ue.niagara")
    if "houdini" in text:
        tags.append("doc.houdini")
    if "curl noise" in text or "curlnoise" in text:
        tags.append("fx.noise_controls")
    return _dedupe(tags)


def _template_candidates(tags: list[str]) -> list[str]:
    candidates: list[str] = []
    if "fx.water_attack" in tags:
        candidates.append("niagara.water_attack")
    if "ue.niagara" in tags:
        candidates.append("niagara.fx_system")
    if "fx.noise_controls" in tags:
        candidates.append("houdini.noise_controls")
    return _dedupe(candidates)


def _dedupe(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
