"""Lightweight text extraction for local document-like files."""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from study.ingest.inventory import classify_path
from study.transcribe.subtitles import parse_subtitle_file


@dataclass(frozen=True)
class DocumentExtraction:
    path: Path
    kind: str
    title: str
    text: str
    segments: list[dict[str, str]] = field(default_factory=list)


def extract_document_text(path: str | Path) -> DocumentExtraction:
    document_path = Path(path)
    kind = classify_path(document_path)
    if kind not in {"doc", "subtitle", "pdf"}:
        raise ValueError(f"unsupported lightweight document type: {document_path.suffix}")
    if kind == "pdf":
        text = _extract_pdf_text(document_path)
        if not text.strip():
            raise ValueError("pdf text extraction failed: no text layer found")
        return DocumentExtraction(
            path=document_path,
            kind=kind,
            title=document_path.stem,
            text=text,
        )
    text = document_path.read_text(encoding="utf-8-sig", errors="replace")
    segments = [cue.to_narration() for cue in parse_subtitle_file(document_path)] if kind == "subtitle" else []
    return DocumentExtraction(
        path=document_path,
        kind=kind,
        title=document_path.stem if kind == "subtitle" else _extract_title(text, document_path),
        text=text,
        segments=segments,
    )


def _extract_title(text: str, path: Path) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or path.stem
        if stripped:
            return stripped[:80]
    return path.stem


def _extract_pdf_text(path: Path) -> str:
    data = path.read_bytes()
    if not data.startswith(b"%PDF-"):
        raise ValueError("pdf text extraction failed: missing PDF header")

    chunks: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.DOTALL):
        stream = match.group(1)
        object_header = data[max(0, match.start() - 500) : match.start()]
        if b"FlateDecode" in object_header:
            try:
                stream = zlib.decompress(stream.strip())
            except zlib.error:
                continue
        chunks.extend(_extract_pdf_text_stream(stream))
    return "\n".join(chunk for chunk in chunks if chunk.strip())


def _extract_pdf_text_stream(stream: bytes) -> list[str]:
    try:
        text = stream.decode("latin-1")
    except UnicodeDecodeError:
        return []
    text_objects = re.findall(r"BT\b(.*?)\bET", text, flags=re.DOTALL)
    if not text_objects:
        return []
    chunks: list[str] = []
    for candidate in text_objects:
        chunks.extend(_parse_pdf_literal_strings(candidate))
    return chunks


def _parse_pdf_literal_strings(text: str) -> list[str]:
    chunks: list[str] = []
    index = 0
    while index < len(text):
        if text[index] != "(":
            index += 1
            continue
        index += 1
        depth = 1
        literal: list[str] = []
        while index < len(text) and depth:
            char = text[index]
            if char == "\\" and index + 1 < len(text):
                decoded, index = _decode_pdf_escape(text, index + 1)
                literal.append(decoded)
                continue
            if char == "(":
                depth += 1
                literal.append(char)
            elif char == ")":
                depth -= 1
                if depth:
                    literal.append(char)
            else:
                literal.append(char)
            index += 1
        value = _clean_pdf_text_chunk("".join(literal))
        if value:
            chunks.append(value)
    return chunks


def _decode_pdf_escape(text: str, index: int) -> tuple[str, int]:
    char = text[index]
    simple_escapes = {
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "b": "\b",
        "f": "\f",
        "\\": "\\",
        "(": "(",
        ")": ")",
    }
    if char in simple_escapes:
        return simple_escapes[char], index + 1
    if char in "01234567":
        end = index
        while end < len(text) and end < index + 3 and text[end] in "01234567":
            end += 1
        return chr(int(text[index:end], 8)), end
    return char, index + 1


def _clean_pdf_text_chunk(value: str) -> str:
    cleaned = "".join(char if char.isprintable() or char in "\n\r\t" else " " for char in value)
    normalized = " ".join(cleaned.split())
    significant = [char for char in normalized if not char.isspace()]
    if len(significant) >= 4:
        readable = sum(1 for char in significant if _is_readable_pdf_char(char))
        if readable / len(significant) < 0.75:
            return ""
    return normalized


def _is_readable_pdf_char(char: str) -> bool:
    codepoint = ord(char)
    return (
        0x20 <= codepoint <= 0x7E
        or 0x3000 <= codepoint <= 0x303F
        or 0x3040 <= codepoint <= 0x30FF
        or 0x4E00 <= codepoint <= 0x9FFF
        or 0xAC00 <= codepoint <= 0xD7AF
        or 0xFF00 <= codepoint <= 0xFFEF
    )
