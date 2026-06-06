"""ContextEvidence adapter for gdep project structure output."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from amara_local.context.types import blocked_context_evidence, build_context_evidence


SOURCE_ID = "gdep"
PURPOSE = "project structure and impact analysis"
LICENSE = {
    "name": "Apache-2.0",
    "commercial_use": "allowed_with_notice",
    "notes": "Context-only project analysis source; never enters automatic execute.",
}
SKIPPED_DIR_NAMES = {".git", ".pytest_cache", "__pycache__", "Intermediate", "Saved"}
TEXT_EXTENSIONS = {
    ".cpp",
    ".cs",
    ".h",
    ".hpp",
    ".ini",
    ".json",
    ".md",
    ".py",
    ".txt",
    ".uplugin",
    ".uproject",
}
CONTENT_ASSET_EXTENSIONS = {".uasset", ".umap"}
ASSET_REF_PATTERN = re.compile(r"/Game/[A-Za-z0-9_./-]+")
QUERY_TERM_PATTERN = re.compile(r"[A-Za-z0-9]+")


def build_gdep_context_evidence(
    *,
    query: str,
    payload: dict[str, Any],
    endpoint: str = "",
    captured_at: str | None = None,
) -> dict[str, Any]:
    return build_context_evidence(
        source_id=SOURCE_ID,
        query=query,
        purpose=PURPOSE,
        license_info=LICENSE,
        payload=payload,
        endpoint=endpoint,
        captured_at=captured_at,
    )


def collect_gdep_context_evidence(
    *,
    query: str,
    project_root: str | Path,
    endpoint: str = "",
    captured_at: str | None = None,
    max_files: int = 500,
    max_bytes: int = 64 * 1024,
) -> dict[str, Any]:
    """Collect read-only project context evidence from a local project root."""
    root = Path(project_root).resolve()
    if not root.is_dir():
        return blocked_gdep_context_evidence(
            query=query,
            blocker=f"{SOURCE_ID} project root is not a directory: {root}",
            endpoint=endpoint or _path_uri(root),
            captured_at=captured_at,
        )

    payload = _scan_project_root(
        root,
        query=query,
        max_files=max_files,
        max_bytes=max_bytes,
    )
    return build_gdep_context_evidence(
        query=query,
        payload=payload,
        endpoint=endpoint or _path_uri(root),
        captured_at=captured_at,
    )


def blocked_gdep_context_evidence(
    *,
    query: str,
    blocker: str,
    endpoint: str = "",
    captured_at: str | None = None,
) -> dict[str, Any]:
    return blocked_context_evidence(
        source_id=SOURCE_ID,
        query=query,
        purpose=PURPOSE,
        license_info=LICENSE,
        blocker=blocker,
        endpoint=endpoint,
        captured_at=captured_at,
    )


def _scan_project_root(
    root: Path,
    *,
    query: str,
    max_files: int,
    max_bytes: int,
) -> dict[str, Any]:
    terms = _query_terms(query)
    matched_files: list[dict[str, Any]] = []
    affected_modules: list[str] = []
    asset_references: list[str] = []
    scanned_files = 0

    for path in _iter_project_files(root):
        if scanned_files >= max_files:
            break
        scanned_files += 1
        rel_path = path.relative_to(root).as_posix()
        text = _read_probe_text(path, max_bytes=max_bytes)
        search_text = f"{rel_path}\n{text}"
        matched_terms = _matched_terms(search_text, terms)
        if matched_terms:
            matched_files.append(
                {
                    "path": rel_path,
                    "kind": _file_kind(path, root),
                    "matched_terms": matched_terms,
                }
            )
        for asset_ref in ASSET_REF_PATTERN.findall(text):
            asset_references.append(asset_ref.rstrip(".,;:)]}"))
        content_ref = _content_asset_reference(path, root)
        if content_ref:
            asset_references.append(content_ref)
        module_name = _source_module_name(path, root)
        if module_name:
            affected_modules.append(module_name)

    return {
        "probe_method": "local_read_only_project_scan",
        "project_root": str(root),
        "query": query,
        "query_terms": terms,
        "scanned_file_count": scanned_files,
        "matched_files": matched_files,
        "affected_modules": _dedupe_sorted(affected_modules),
        "asset_references": _dedupe_sorted(asset_references),
    }


def _iter_project_files(root: Path) -> list[Path]:
    return sorted(
        (
            path
            for path in root.rglob("*")
            if path.is_file()
            and not any(part in SKIPPED_DIR_NAMES for part in path.relative_to(root).parts)
            and path.suffix.lower() in TEXT_EXTENSIONS | CONTENT_ASSET_EXTENSIONS
        ),
        key=lambda path: path.relative_to(root).as_posix(),
    )


def _read_probe_text(path: Path, *, max_bytes: int) -> str:
    if path.suffix.lower() in CONTENT_ASSET_EXTENSIONS:
        return ""
    try:
        if path.stat().st_size > max_bytes:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _query_terms(query: str) -> list[str]:
    return _dedupe_preserving_order(
        term.lower()
        for term in QUERY_TERM_PATTERN.findall(query)
        if len(term) >= 3
    )


def _matched_terms(text: str, terms: list[str]) -> list[str]:
    tokens = {
        token.lower()
        for token in QUERY_TERM_PATTERN.findall(text.replace("_", " "))
    }
    return [
        term
        for term in terms
        if any(token == term or token.startswith(term) for token in tokens)
    ]


def _file_kind(path: Path, root: Path) -> str:
    rel_parts = path.relative_to(root).parts
    if rel_parts and rel_parts[0] == "Source":
        return "source"
    if rel_parts and rel_parts[0] == "Config":
        return "config"
    if rel_parts and rel_parts[0] == "Content":
        return "content"
    if path.suffix.lower() == ".uproject":
        return "project"
    return "document"


def _source_module_name(path: Path, root: Path) -> str:
    rel_parts = path.relative_to(root).parts
    if len(rel_parts) >= 2 and rel_parts[0] == "Source":
        return rel_parts[1]
    return ""


def _content_asset_reference(path: Path, root: Path) -> str:
    rel_parts = path.relative_to(root).parts
    if (
        len(rel_parts) >= 2
        and rel_parts[0] == "Content"
        and path.suffix.lower() in CONTENT_ASSET_EXTENSIONS
    ):
        rel_no_suffix = path.relative_to(root / "Content").with_suffix("")
        return "/Game/" + rel_no_suffix.as_posix()
    return ""


def _dedupe_sorted(values: list[str]) -> list[str]:
    return sorted({value for value in values if value})


def _dedupe_preserving_order(values: Any) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def _path_uri(path: Path) -> str:
    try:
        return path.as_uri()
    except ValueError:
        return str(path)
