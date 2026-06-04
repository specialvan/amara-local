"""Lightweight asset catalog feed for amara_local shared records."""

from __future__ import annotations

import json
import re
from pathlib import Path

from study.assets.catalog_schema import AssetCatalogItem
from study.ingest.inventory import sha256_file

STATIC_MESH_EXTS = {".fbx", ".obj"}
TEXTURE_EXTS = {".tif", ".tiff", ".png", ".jpg", ".jpeg", ".exr", ".hdr"}


def catalog_asset_file(path: str | Path, *, source_archive: str, content_hash: str | None = None) -> AssetCatalogItem:
    asset_path = Path(path)
    asset_hash = content_hash or sha256_file(asset_path)
    return AssetCatalogItem(
        asset_path=f"/Game/AI_Assets/{_safe_asset_name(asset_path.stem)}",
        type=_asset_type(asset_path.suffix.lower()),
        bounds_cm={"x": 0.0, "y": 0.0, "z": 0.0},
        tags=[f"asset.{asset_path.suffix.lower().lstrip('.')}", "source.study"],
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
    if suffix in STATIC_MESH_EXTS:
        return "StaticMeshCandidate"
    if suffix in TEXTURE_EXTS:
        return "TextureCandidate"
    if suffix == ".json":
        return "Metadata"
    return "AssetCandidate"


def _safe_asset_name(stem: str) -> str:
    safe = re.sub(r"[^0-9A-Za-z_]+", "_", stem).strip("_")
    return safe or "Asset"
