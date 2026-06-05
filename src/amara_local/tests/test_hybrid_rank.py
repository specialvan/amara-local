from amara_local.retrieval.hybrid_rank import hybrid_rank_assets


def test_hybrid_rank_prioritizes_manual_tags_over_visual_and_text_matches():
    records = [
        {
            "asset_path": "/Game/Props/TextOnlyChair",
            "type": "StaticMesh",
            "description": "broken chair prop",
            "thumbnail_path": "thumbs/text-chair.png",
            "bounds": {"x": 80, "y": 80, "z": 120},
            "use": "background prop",
        },
        {
            "asset_path": "/Game/Props/VisualChair",
            "type": "StaticMesh",
            "vision_tags": ["broken", "chair"],
            "thumbnail_path": "thumbs/visual-chair.png",
            "bounds": {"x": 82, "y": 78, "z": 118},
            "use": "set dressing",
        },
        {
            "asset_path": "/Game/Props/ManualChair",
            "type": "StaticMesh",
            "manual_tags": ["broken", "chair"],
            "thumbnail_path": "thumbs/manual-chair.png",
            "bounds": {"x": 85, "y": 75, "z": 115},
            "use": "hero prop",
        },
    ]

    results = hybrid_rank_assets("broken chair", records, limit=3)

    assert [result["asset_path"] for result in results] == [
        "/Game/Props/ManualChair",
        "/Game/Props/VisualChair",
        "/Game/Props/TextOnlyChair",
    ]
    assert results[0]["reason"] == (
        "manual tag matched broken, chair; recommended as hero prop"
    )
    assert results[1]["reason"] == (
        "visual signal matched broken, chair; recommended as set dressing"
    )
    assert results[2]["reason"] == (
        "text signal matched broken, chair; recommended as background prop"
    )
    assert results[0]["thumbnail_path"] == "thumbs/manual-chair.png"
    assert results[0]["bounds"] == {"x": 85, "y": 75, "z": 115}


def test_hybrid_rank_uses_visual_tags_for_style_query_not_present_in_asset_name():
    records = [
        {
            "asset_path": "/Game/Props/SM_Chair_A",
            "type": "StaticMesh",
            "vision_tags": ["破旧", "椅子", "木质"],
            "description": "generic seat mesh",
            "thumbnail_path": "thumbs/chair-a.png",
            "bounds": {"x": 90, "y": 90, "z": 130},
        },
        {
            "asset_path": "/Game/Props/SM_Table_A",
            "type": "StaticMesh",
            "manual_tags": ["桌子"],
            "description": "clean wooden table",
            "thumbnail_path": "thumbs/table-a.png",
            "bounds": {"x": 180, "y": 90, "z": 80},
        },
    ]

    results = hybrid_rank_assets("破旧的椅子", records, limit=2)

    assert [result["asset_path"] for result in results] == [
        "/Game/Props/SM_Chair_A"
    ]
    assert results[0]["reason"] == "visual signal matched 椅子, 破旧"
    assert results[0]["thumbnail_path"] == "thumbs/chair-a.png"
    assert results[0]["bounds"] == {"x": 90, "y": 90, "z": 130}


def test_hybrid_rank_returns_empty_list_for_blank_query():
    assert hybrid_rank_assets("", [{"asset_path": "/Game/Props/SM_Chair_A"}]) == []
