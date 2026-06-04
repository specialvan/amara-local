"""Build minimal cards from lightweight project and document inspections."""

from __future__ import annotations

import hashlib
from pathlib import Path

from study.parse.documents import DocumentExtraction
from study.parse.project_files import ProjectFileInspection
from study.store.models import TechniqueCard


def build_project_card(inspection: ProjectFileInspection, *, content_hash: str) -> TechniqueCard:
    card_id = _card_id("project", inspection.path, content_hash)
    return TechniqueCard(
        card_id=card_id,
        title=inspection.path.stem,
        source={"path": str(inspection.path), "kind": "project_file"},
        content_hash=content_hash,
        tools=inspection.tools,
        technique_tags=[f"project.{inspection.project_type}"],
        project_graph={
            "project_type": inspection.project_type,
            "status": inspection.status,
            "metadata": inspection.metadata,
            "blocker": inspection.blocker,
        },
        executable_confidence="high" if inspection.status == "done" else "low",
        review_status="auto",
    )


def build_document_card(extraction: DocumentExtraction, *, content_hash: str) -> TechniqueCard:
    card_id = _card_id("doc", extraction.path, content_hash)
    is_subtitle = extraction.kind == "subtitle"
    return TechniqueCard(
        card_id=card_id,
        title=extraction.title,
        source={"path": str(extraction.path), "kind": extraction.kind},
        content_hash=content_hash,
        technique_tags=["subtitle.reuse"] if is_subtitle else ["doc.lightweight"],
        narration=extraction.segments if extraction.segments else [{"t": "doc", "text": extraction.text}],
        executable_confidence="low",
        review_status="auto",
    )


def _card_id(prefix: str, path: Path, content_hash: str) -> str:
    digest = hashlib.sha1(f"{path.name}|{content_hash}".encode("utf-8")).hexdigest()[:12]
    return f"{prefix}/{path.stem}/{digest}"
