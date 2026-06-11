"""Lightweight asset catalog feed for amara_local shared records."""

from __future__ import annotations

import json
import re
from pathlib import Path

from study.assets.catalog_schema import AssetCatalogItem
from study.ingest.inventory import sha256_file

STATIC_MESH_EXTS = {".fbx", ".obj"}
TEXTURE_EXTS = {".tif", ".tiff", ".png", ".jpg", ".jpeg", ".exr", ".hdr"}
UE_ASSET_FILENAME_EXTS = {".uasset", ".umap"}
CATALOG_ASSET_EXTS = STATIC_MESH_EXTS | TEXTURE_EXTS | UE_ASSET_FILENAME_EXTS | {".json"}
PREVIEW_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
PREVIEW_NAME_HINTS = {"preview", "thumbnail", "thumb", "render", "screenshot"}


def catalog_asset_file(path: str | Path, *, source_archive: str, content_hash: str | None = None) -> AssetCatalogItem:
    asset_path = Path(path)
    asset_hash = content_hash or sha256_file(asset_path)
    return AssetCatalogItem(
        asset_path=f"/Game/AI_Assets/{_safe_asset_name(asset_path.stem)}",
        type=_asset_type(asset_path.suffix.lower()),
        bounds_cm={"x": 0.0, "y": 0.0, "z": 0.0},
        tags=_asset_tags(asset_path.suffix.lower()),
        approved_use=[],
        quality_flag="candidate",
        visual_refs=[],
        text_embedding_ref="",
        visual_embedding_ref="",
        risk="review",
        source={
            "path": str(asset_path),
            "source_archive": source_archive,
            "content_hash": asset_hash,
        },
    )


def catalog_asset_directory(
    source_dir: str | Path,
    catalog_path: str | Path,
    *,
    max_bytes: int | None = None,
) -> dict[str, object]:
    root = Path(source_dir)
    if not root.exists():
        raise FileNotFoundError(f"asset source directory does not exist: {root}")
    preview_candidates = _preview_candidates(root)
    items: list[AssetCatalogItem] = []
    skipped_large = 0
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        suffix = path.suffix.lower()
        if not is_catalog_asset_path(path):
            continue
        if max_bytes is not None and path.stat().st_size > max_bytes:
            skipped_large += 1
            continue
        item = catalog_asset_file(path, source_archive="")
        if suffix in STATIC_MESH_EXTS:
            item.visual_refs.extend(_preview_refs_for_asset(path, root, preview_candidates))
        elif suffix in {".jpg", ".jpeg", ".png", ".tif", ".tiff"}:
            item.visual_refs.append(str(path))
        items.append(item)
    upsert_asset_catalog(items, catalog_path)
    return {
        "source": str(root),
        "catalog_path": str(catalog_path),
        "assets_cataloged": len(items),
        "skipped_large": skipped_large,
    }


def upsert_asset_catalog(items: list[AssetCatalogItem], catalog_path: str | Path) -> None:
    path = Path(catalog_path)
    existing = _read_catalog(path)
    by_hash = {
        str(item.get("source", {}).get("content_hash", "")): item
        for item in existing
        if isinstance(item.get("source"), dict)
    }
    for item in items:
        payload = item.to_shared_record()
        key = str(payload["source"]["content_hash"])
        by_hash[key] = payload
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(list(by_hash.values()), ensure_ascii=False, indent=2), encoding="utf-8")


def _read_catalog(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("asset catalog JSON must be a list")
    return [item for item in payload if isinstance(item, dict)]


def _asset_type(suffix: str) -> str:
    if suffix == ".uasset":
        return "UEAssetFilename"
    if suffix == ".umap":
        return "UEMapFilename"
    if suffix in STATIC_MESH_EXTS:
        return "StaticMeshCandidate"
    if suffix in TEXTURE_EXTS:
        return "TextureCandidate"
    if suffix == ".json":
        return "Metadata"
    return "AssetCandidate"


def is_catalog_asset_path(path: str | Path) -> bool:
    return Path(path).suffix.lower() in CATALOG_ASSET_EXTS


def _asset_tags(suffix: str) -> list[str]:
    tags = [f"asset.{suffix.lstrip('.')}", "source.study"]
    if suffix in UE_ASSET_FILENAME_EXTS:
        tags.append("asset.ue_filename")
    return tags


def _safe_asset_name(stem: str) -> str:
    safe = re.sub(r"[^0-9A-Za-z_]+", "_", stem).strip("_")
    return safe or "Asset"


def _preview_refs_for_asset(asset_path: Path, root: Path, previews: list[Path]) -> list[str]:
    if not previews:
        return []
    best = min(previews, key=lambda preview: _preview_rank(asset_path, preview, root))
    return [str(best)]


def _preview_candidates(root: Path) -> list[Path]:
    previews = [
        path
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix.lower() in PREVIEW_IMAGE_EXTS and "swatch" not in str(path).lower()
    ]
    return previews


def _preview_rank(asset_path: Path, preview_path: Path, root: Path) -> tuple[int, int, int, str]:
    same_directory = 0 if preview_path.parent == asset_path.parent else 1
    name_relevance = _preview_name_relevance(asset_path.stem, preview_path.stem)
    directory_distance = _relative_directory_distance(asset_path.parent, preview_path.parent, root)
    return (same_directory, name_relevance, directory_distance, str(preview_path).lower())


def _preview_name_relevance(asset_stem: str, preview_stem: str) -> int:
    asset_key = _name_key(asset_stem)
    preview_key = _name_key(preview_stem)
    if asset_key and asset_key in preview_key:
        return 0
    asset_tokens = set(_name_tokens(asset_stem))
    preview_tokens = set(_name_tokens(preview_stem))
    if asset_tokens & preview_tokens:
        return 1
    if preview_tokens & PREVIEW_NAME_HINTS:
        return 2
    return 3


def _name_key(stem: str) -> str:
    return "".join(_name_tokens(stem))


def _name_tokens(stem: str) -> list[str]:
    return [token for token in re.split(r"[^0-9a-z]+", stem.lower()) if token]


def _relative_directory_distance(first: Path, second: Path, root: Path) -> int:
    first_parts = _relative_parts(first, root)
    second_parts = _relative_parts(second, root)
    shared = 0
    for left, right in zip(first_parts, second_parts):
        if left != right:
            break
        shared += 1
    return len(first_parts) + len(second_parts) - (2 * shared)


def _relative_parts(path: Path, root: Path) -> tuple[str, ...]:
    try:
        return path.relative_to(root).parts
    except ValueError:
        return path.parts
