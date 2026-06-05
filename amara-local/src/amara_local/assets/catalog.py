"""Read-only reader for Study shared asset catalog records."""

from __future__ import annotations

import base64
import binascii
import json
import re
from pathlib import Path
from typing import Any, Iterable


ASSET_TYPE_REFS = {
    "Material": "/Script/Engine.Material",
    "NiagaraSystem": "/Script/Niagara.NiagaraSystem",
    "SkeletalMesh": "/Script/Engine.SkeletalMesh",
    "StaticMesh": "/Script/Engine.StaticMesh",
    "Texture2D": "/Script/Engine.Texture2D",
}


def read_asset_catalog(catalog_path: str | Path) -> list[dict[str, Any]]:
    """Load Study-produced asset catalog records without modifying them."""
    path = Path(catalog_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("asset catalog JSON must be a list")
    return [item for item in payload if isinstance(item, dict)]


def read_asset_catalogs(catalog_paths: Iterable[str | Path]) -> list[dict[str, Any]]:
    """Load multiple Study asset catalogs and dedupe records by content hash."""
    by_key: dict[str, dict[str, Any]] = {}
    for catalog_path in catalog_paths:
        for record in read_asset_catalog(catalog_path):
            by_key.setdefault(_record_key(record), record)
    return list(by_key.values())


def find_assets(
    query: str,
    *,
    catalog_path: str | Path | None = None,
    catalog_paths: Iterable[str | Path] | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Simple local text filter over asset_path, tags, type, and source path."""
    tokens = _tokens(query)
    if not tokens:
        return []
    scored: list[tuple[float, dict[str, Any]]] = []
    for record in _read_query_catalogs(catalog_path=catalog_path, catalog_paths=catalog_paths):
        haystack = _asset_haystack(record)
        if not all(token in haystack for token in tokens):
            continue
        score = sum(_field_score(record, token) for token in tokens)
        scored.append((score, record))
    scored.sort(key=lambda item: (-item[0], str(item[1].get("asset_path", ""))))
    return [record for _, record in scored[:limit]]


def build_asset_catalog_from_mcp(
    mcp_client: Any,
    *,
    folder_path: str = "/Game",
    name: str = "",
    asset_type: str = "",
    recursive: bool = True,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Build normalized catalog records from a read-only UE MCP asset scan."""
    if limit <= 0:
        return []

    raw_assets = _unwrap_return_value(
        mcp_client.find_assets(
            folder_path=folder_path,
            name=name,
            asset_type=_asset_type_ref(asset_type),
            recursive=recursive,
        )
    )
    asset_type_label = _asset_type_label(asset_type)
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in _iter_asset_items(raw_assets):
        record = _normalize_mcp_asset_record(
            item,
            folder_path=folder_path,
            name=name,
            asset_type_label=asset_type_label,
            recursive=recursive,
        )
        if record is None:
            continue
        key = _record_key(record)
        if key in seen:
            continue
        seen.add(key)
        records.append(record)
        if len(records) >= limit:
            break
    return records


def attach_asset_thumbnails(
    mcp_client: Any,
    records: list[dict[str, Any]],
    *,
    thumbnail_root: str | Path,
    b_show_ui: bool = False,
) -> list[dict[str, Any]]:
    """Capture local thumbnails for catalog records when UE MCP is available."""
    root = Path(thumbnail_root)
    root.mkdir(parents=True, exist_ok=True)
    updated_records: list[dict[str, Any]] = []
    for record in records:
        updated = dict(record)
        asset_path = str(updated.get("asset_path", ""))
        if not asset_path:
            updated_records.append(updated)
            continue
        try:
            image = _extract_image_payload(
                mcp_client.capture_asset_image(asset_path, b_show_ui=b_show_ui)
            )
            if image is None:
                raise ValueError("tool result did not include an asset image")
            thumbnail_path = _asset_thumbnail_path(
                root,
                asset_path,
                mime_type=image["mimeType"],
            )
            thumbnail_path.write_bytes(_decode_image_bytes(image["data"]))
            updated["thumbnail_path"] = str(thumbnail_path)
        except Exception as exc:  # noqa: BLE001 - preserve scan even if capture fails.
            updated["thumbnail_error"] = str(exc)
        updated_records.append(updated)
    return updated_records


def _tokens(query: str) -> list[str]:
    return [token.lower() for token in re.findall(r"[\w\u4e00-\u9fff]+", query) if token.strip()]


def _read_query_catalogs(
    *,
    catalog_path: str | Path | None,
    catalog_paths: Iterable[str | Path] | None,
) -> list[dict[str, Any]]:
    paths: list[str | Path] = []
    if catalog_path is not None:
        paths.append(catalog_path)
    if catalog_paths is not None:
        paths.extend(catalog_paths)
    if not paths:
        raise ValueError("catalog_path or catalog_paths is required")
    return read_asset_catalogs(paths)


def _record_key(record: dict[str, Any]) -> str:
    source = record.get("source", {})
    content_hash = source.get("content_hash") if isinstance(source, dict) else ""
    if content_hash:
        return f"hash:{content_hash}"
    return json.dumps(
        {
            "asset_path": record.get("asset_path", ""),
            "type": record.get("type", ""),
            "source_path": source.get("path", "") if isinstance(source, dict) else "",
        },
        ensure_ascii=False,
        sort_keys=True,
    )


def _asset_haystack(record: dict[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False).lower()


def _field_score(record: dict[str, Any], token: str) -> float:
    score = 0.0
    if token in str(record.get("asset_path", "")).lower():
        score += 4.0
    if token in str(record.get("type", "")).lower():
        score += 2.0
    if token in " ".join(str(tag) for tag in record.get("tags", [])).lower():
        score += 3.0
    source = record.get("source", {})
    if isinstance(source, dict) and token in str(source.get("path", "")).lower():
        score += 1.0
    return score or 0.1


def _asset_type_ref(asset_type: str) -> dict[str, str] | None:
    if not asset_type:
        return None
    return {"refPath": ASSET_TYPE_REFS.get(asset_type, asset_type)}


def _asset_type_label(asset_type: str) -> str:
    if not asset_type:
        return ""
    if asset_type in ASSET_TYPE_REFS:
        return asset_type
    if "." in asset_type:
        return asset_type.rsplit(".", 1)[-1]
    return asset_type.rsplit("/", 1)[-1]


def _unwrap_return_value(value: Any) -> Any:
    if isinstance(value, dict) and "returnValue" in value:
        return value["returnValue"]
    return value


def _iter_asset_items(raw_assets: Any) -> Iterable[Any]:
    if raw_assets is None:
        return []
    if isinstance(raw_assets, list):
        return raw_assets
    return [raw_assets]


def _normalize_mcp_asset_record(
    item: Any,
    *,
    folder_path: str,
    name: str,
    asset_type_label: str,
    recursive: bool,
) -> dict[str, Any] | None:
    record = dict(item) if isinstance(item, dict) else {"asset_path": str(item)}
    asset_path = _asset_path_from_record(record)
    if not asset_path:
        return None

    record["asset_path"] = asset_path
    if asset_type_label and not record.get("type"):
        record["type"] = asset_type_label
    record["source"] = {
        **(
            record["source"]
            if isinstance(record.get("source"), dict)
            else {}
        ),
        **_mcp_source_metadata(
            folder_path=folder_path,
            name=name,
            asset_type_label=asset_type_label,
            recursive=recursive,
        ),
    }
    return record


def _asset_path_from_record(record: dict[str, Any]) -> str:
    for key in ("asset_path", "path", "refPath", "package_path", "object_path"):
        value = record.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def _mcp_source_metadata(
    *,
    folder_path: str,
    name: str,
    asset_type_label: str,
    recursive: bool,
) -> dict[str, Any]:
    source = {
        "provider": "ue5_mcp",
        "folder_path": folder_path,
        "recursive": recursive,
    }
    if name:
        source["name_filter"] = name
    if asset_type_label:
        source["asset_type"] = asset_type_label
    return source


def _extract_image_payload(result: Any) -> dict[str, str] | None:
    if not isinstance(result, dict):
        return None
    if _is_image_payload(result):
        return result
    return_value = result.get("returnValue")
    if isinstance(return_value, dict) and _is_image_payload(return_value):
        return return_value
    return None


def _is_image_payload(value: dict[str, Any]) -> bool:
    return isinstance(value.get("mimeType"), str) and isinstance(
        value.get("data"), str
    )


def _decode_image_bytes(data: str) -> bytes:
    try:
        return base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("tool result included invalid base64 image data") from exc


def _asset_thumbnail_path(root: Path, asset_path: str, *, mime_type: str) -> Path:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", asset_path).strip("_") or "asset"
    return root / f"{slug}.{_mime_extension(mime_type)}"


def _mime_extension(mime_type: str) -> str:
    if mime_type == "image/png":
        return "png"
    if mime_type == "image/jpeg":
        return "jpg"
    if mime_type == "image/webp":
        return "webp"
    return "bin"
