"""Lightweight text extraction for local document-like files."""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field
from html.parser import HTMLParser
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
    text, title_override = _extract_plain_document_text(document_path)
    segments = [cue.to_narration() for cue in parse_subtitle_file(document_path)] if kind == "subtitle" else []
    return DocumentExtraction(
        path=document_path,
        kind=kind,
        title=document_path.stem if kind == "subtitle" else title_override or _extract_title(text, document_path),
        text=text,
        segments=segments,
    )


def _extract_plain_document_text(path: Path) -> tuple[str, str | None]:
    if _is_generated_engine_artifact(path):
        raise ValueError("document skipped: generated engine artifact")
    text = _read_local_text(path)
    if path.suffix.lower() not in {".html", ".htm"}:
        _validate_lightweight_document_text(path, text)
        return text, None
    parser = _VisibleHtmlTextParser()
    parser.feed(text)
    parser.close()
    visible_text = parser.visible_text()
    _validate_lightweight_document_text(path, visible_text)
    return visible_text, parser.title_hint()


def _read_local_text(path: Path) -> str:
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "gbk", "big5"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _extract_title(text: str, path: Path) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or path.stem
        if stripped:
            return stripped[:80]
    return path.stem


def _validate_lightweight_document_text(path: Path, text: str) -> None:
    if not text.strip():
        raise ValueError("no lightweight document text found")
    normalized_name = path.name.lower()
    if normalized_name in {"免责声明.txt", "disclaimer.txt", "면책조항.txt", "免責事項.txt"}:
        raise ValueError("document skipped: non-technique disclaimer")
    compact = re.sub(r"\s+", "", text.lower())
    if "免责声明" in text and ("不得用于" in text or "版权" in text):
        raise ValueError("document skipped: non-technique disclaimer")
    if "disclaimer" in compact and ("copyright" in compact or "notforcommercial" in compact):
        raise ValueError("document skipped: non-technique disclaimer")
    if "면책조항" in text and ("저작권" in text or "상업" in text):
        raise ValueError("document skipped: non-technique disclaimer")
    if "免責事項" in text and ("著作権" in text or "商用" in text):
        raise ValueError("document skipped: non-technique disclaimer")


def _is_generated_engine_artifact(path: Path) -> bool:
    parts = {part.lower() for part in path.parts}
    name = path.name.lower()
    if parts & {"binaries", "build", ".vs"}:
        return True
    if "intermediate" in parts:
        return True
    if name.startswith("ddckey-"):
        return True
    generated_saved_dirs = {"shaderdebuginfo", "deriveddatacache", "autosaves", "logs", "crashes"}
    return "saved" in parts and bool(parts & generated_saved_dirs)


class _VisibleHtmlTextParser(HTMLParser):
    _BLOCK_TAGS = {
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "div",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "li",
        "main",
        "p",
        "section",
        "td",
        "th",
        "tr",
    }
    _HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
    _IGNORED_TAGS = {"script", "style", "noscript"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_depth = 0
        self._active_heading: str | None = None
        self._active_title = False
        self._chunks: list[str] = []
        self._heading_chunks: list[str] = []
        self._title_chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in self._IGNORED_TAGS:
            self._ignored_depth += 1
            return
        if self._ignored_depth:
            return
        if tag in self._BLOCK_TAGS:
            self._chunks.append("\n")
        if tag in self._HEADING_TAGS:
            self._active_heading = tag
        elif tag == "title":
            self._active_title = True

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._IGNORED_TAGS and self._ignored_depth:
            self._ignored_depth -= 1
            return
        if self._ignored_depth:
            return
        if tag in self._HEADING_TAGS:
            self._active_heading = None
            self._chunks.append("\n")
        elif tag == "title":
            self._active_title = False
        elif tag in self._BLOCK_TAGS:
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if self._ignored_depth:
            return
        if not data.strip():
            return
        self._chunks.append(data)
        if self._active_heading:
            self._heading_chunks.append(data)
        elif self._active_title:
            self._title_chunks.append(data)

    def visible_text(self) -> str:
        return _normalize_visible_text("".join(self._chunks))

    def title_hint(self) -> str | None:
        for chunks in (self._heading_chunks, self._title_chunks):
            value = _normalize_visible_text("".join(chunks))
            if value:
                return value.splitlines()[0]
        return None


def _normalize_visible_text(value: str) -> str:
    lines = []
    for line in value.splitlines():
        normalized = " ".join(line.split())
        if normalized:
            lines.append(normalized)
    return "\n".join(lines)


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
