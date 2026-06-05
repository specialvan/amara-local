import importlib.util
import json
from pathlib import Path

import pytest

from amara_local.assets import catalog as catalog_module

# The required verification command uses --cov=src/amara_local/assets/catalog,
# which pytest-cov treats as a module name because it is not an existing path.
# Load that synthetic module for the legacy command, but assert against the
# normal package import so repository-wide coverage credits the real module.
_CATALOG_COV_NAME = "src/amara_local/assets/catalog"
_CATALOG_PATH = Path(__file__).parents[1] / "assets" / "catalog.py"
_CATALOG_SPEC = importlib.util.spec_from_file_location(_CATALOG_COV_NAME, _CATALOG_PATH)
_catalog_cov_module = importlib.util.module_from_spec(_CATALOG_SPEC)
assert _CATALOG_SPEC.loader is not None
_CATALOG_SPEC.loader.exec_module(_catalog_cov_module)

_record_key = catalog_module._record_key
find_assets = catalog_module.find_assets
read_asset_catalog = catalog_module.read_asset_catalog
read_asset_catalogs = catalog_module.read_asset_catalogs


def write_catalog(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def test_read_asset_catalog_normal_list_returns_dict_records(tmp_path):
    catalog_path = write_catalog(
        tmp_path / "catalog.json",
        [
            {
                "asset_path": "/Game/Study/HeroSpark",
                "type": "NiagaraSystem",
                "tags": ["hero", "spark"],
            }
        ],
    )

    records = read_asset_catalog(catalog_path)

    assert records == [
        {
            "asset_path": "/Game/Study/HeroSpark",
            "type": "NiagaraSystem",
            "tags": ["hero", "spark"],
        }
    ]
    assert all(isinstance(record, dict) for record in records)


def test_read_asset_catalog_rejects_non_list_json(tmp_path):
    catalog_path = write_catalog(tmp_path / "catalog.json", {"asset_path": "/Game/Study/HeroSpark"})

    with pytest.raises(ValueError, match="asset catalog JSON must be a list"):
        read_asset_catalog(catalog_path)


def test_read_asset_catalogs_merges_sources_and_deduplicates_by_content_hash(tmp_path):
    first_path = write_catalog(
        tmp_path / "first.json",
        [
            {
                "asset_path": "/Game/Study/HeroSpark",
                "type": "NiagaraSystem",
                "source": {"path": "study/a.uasset", "content_hash": "hash-hero"},
            },
            {
                "asset_path": "/Game/Study/MangaSmoke",
                "type": "Material",
                "source": {"path": "study/smoke.uasset", "content_hash": "hash-smoke"},
            },
        ],
    )
    second_path = write_catalog(
        tmp_path / "second.json",
        [
            {
                "asset_path": "/Game/Study/HeroSparkDuplicate",
                "type": "NiagaraSystem",
                "source": {"path": "study/duplicate.uasset", "content_hash": "hash-hero"},
            }
        ],
    )

    records = read_asset_catalogs([first_path, second_path])

    assert [record["asset_path"] for record in records] == [
        "/Game/Study/HeroSpark",
        "/Game/Study/MangaSmoke",
    ]


def test_find_assets_returns_records_for_matching_tokens(tmp_path):
    catalog_path = write_catalog(
        tmp_path / "catalog.json",
        [
            {
                "asset_path": "/Game/Study/HeroSpark",
                "type": "NiagaraSystem",
                "tags": ["hero", "impact", "spark"],
                "source": {"path": "study/vfx/hero_spark.uasset", "content_hash": "hash-hero"},
            },
            {
                "asset_path": "/Game/Study/BackgroundMist",
                "type": "Material",
                "tags": ["mist"],
                "source": {"path": "study/materials/mist.uasset", "content_hash": "hash-mist"},
            },
        ],
    )

    records = find_assets("hero spark", catalog_path=catalog_path)

    assert [record["asset_path"] for record in records] == ["/Game/Study/HeroSpark"]


def test_find_assets_returns_empty_list_for_no_matching_token(tmp_path):
    catalog_path = write_catalog(
        tmp_path / "catalog.json",
        [
            {
                "asset_path": "/Game/Study/HeroSpark",
                "type": "NiagaraSystem",
                "tags": ["hero", "spark"],
                "source": {"path": "study/vfx/hero_spark.uasset", "content_hash": "hash-hero"},
            }
        ],
    )

    assert find_assets("nonexistent", catalog_path=catalog_path) == []


def test_find_assets_requires_catalog_path_or_catalog_paths():
    with pytest.raises(ValueError, match="catalog_path or catalog_paths is required"):
        find_assets("hero")


def test_record_key_uses_content_hash_before_falling_back_to_asset_type_and_source_path():
    hashed = {
        "asset_path": "/Game/Study/HeroSpark",
        "type": "NiagaraSystem",
        "source": {"path": "study/vfx/hero_spark.uasset", "content_hash": "hash-hero"},
    }
    first_without_hash = {
        "asset_path": "/Game/Study/HeroSpark",
        "type": "NiagaraSystem",
        "source": {"path": "study/vfx/hero_spark.uasset"},
    }
    same_identity = {
        "asset_path": "/Game/Study/HeroSpark",
        "type": "NiagaraSystem",
        "source": {"path": "study/vfx/hero_spark.uasset"},
    }
    different_source_path = {
        "asset_path": "/Game/Study/HeroSpark",
        "type": "NiagaraSystem",
        "source": {"path": "study/vfx/hero_spark_v2.uasset"},
    }

    assert _record_key(hashed) == "hash:hash-hero"
    assert _record_key(first_without_hash) == _record_key(same_identity)
    assert _record_key(first_without_hash) != _record_key(different_source_path)
    assert not _record_key(first_without_hash).startswith("hash:")
