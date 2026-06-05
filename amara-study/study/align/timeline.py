"""Timeline alignment for narration, OCR, and optional VLM notes."""

from __future__ import annotations

from study.video.models import NarrationChunk, ScreenOcrEntry, TimelineStep, parse_timecode_seconds


def align_video_timeline(
    narration: list[NarrationChunk],
    ocr_entries: list[ScreenOcrEntry],
    *,
    vlm_notes: list[dict[str, str]],
) -> list[TimelineStep]:
    steps: list[TimelineStep] = []
    for chunk in narration:
        matching_ocr = [entry for entry in ocr_entries if _overlaps(chunk, entry)]
        nodes: list[str] = []
        params: dict[str, str] = {}
        refs: list[str] = []
        texts: list[str] = []
        for entry in matching_ocr:
            nodes.extend(node for node in entry.nodes if node not in nodes)
            params.update(entry.params)
            if entry.frame_ref:
                refs.append(entry.frame_ref)
            texts.append(entry.text)
        screen_ocr: dict[str, object] = {}
        if matching_ocr:
            screen_ocr = {"nodes": nodes, "params": params, "texts": texts}
        steps.append(
            TimelineStep(
                t_start=chunk.t,
                t_end=chunk.end or chunk.t,
                narration=chunk.text,
                screen_ocr=screen_ocr,
                vlm_note=_matching_vlm_note(chunk, vlm_notes),
                confidence="mid" if matching_ocr else "low",
                evidence_refs=refs,
            )
        )
    return steps


def _overlaps(chunk: NarrationChunk, entry: ScreenOcrEntry) -> bool:
    chunk_start = parse_timecode_seconds(chunk.t)
    chunk_end = parse_timecode_seconds(chunk.end or chunk.t)
    entry_time = parse_timecode_seconds(entry.t)
    return chunk_start <= entry_time <= chunk_end


def _matching_vlm_note(chunk: NarrationChunk, vlm_notes: list[dict[str, str]]) -> str:
    chunk_start = parse_timecode_seconds(chunk.t)
    chunk_end = parse_timecode_seconds(chunk.end or chunk.t)
    for note in vlm_notes:
        t = note.get("t", "")
        if not t:
            continue
        note_time = parse_timecode_seconds(t)
        if chunk_start <= note_time <= chunk_end:
            return note.get("text", "")
    return ""
