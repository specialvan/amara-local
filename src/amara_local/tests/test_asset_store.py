from amara_local.assets.store import index_asset_catalog, query_asset_store


def test_index_asset_catalog_persists_records_for_style_query(tmp_path):
    store_db = tmp_path / "assets.sqlite"
    records = [
        {
            "asset_path": "/Game/Props/SM_OldWoodChair",
            "type": "StaticMesh",
            "vision_tags": ["old", "wooden", "chair", "worn"],
            "thumbnail_path": "thumbs/chair.png",
        },
        {
            "asset_path": "/Game/Props/SM_MetalTorch",
            "type": "StaticMesh",
            "vision_tags": ["metal", "torch", "bright"],
        },
    ]

    summary = index_asset_catalog(records, store_db=store_db)
    matches = query_asset_store("old wooden chair", store_db=store_db, limit=1)

    assert summary == {
        "status": "indexed",
        "store_db": str(store_db),
        "embedding_provider": "local",
        "record_count": 2,
    }
    assert matches == [
        {
            "asset_path": "/Game/Props/SM_OldWoodChair",
            "type": "StaticMesh",
            "thumbnail_path": "thumbs/chair.png",
            "score_breakdown": {
                "embedding": matches[0]["score_breakdown"]["embedding"],
                "provider": "local",
            },
            "reason": "local embedding matched old, wooden, chair",
            "embedding_ref": "sqlite://assets/SM_OldWoodChair",
        }
    ]
    assert matches[0]["score_breakdown"]["embedding"] > 0.4


def test_query_asset_store_returns_empty_list_for_missing_store(tmp_path):
    assert query_asset_store("chair", store_db=tmp_path / "missing.sqlite") == []

