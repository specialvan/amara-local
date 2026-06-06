from amara_local.knowledge.refs import technique_refs_from_cards


def test_technique_refs_from_cards_uses_fx_tag_source_stem_and_time_range():
    cards = [
        {
            "card_id": "video/Ink_Burst/abc123",
            "source": {
                "path": "private/tutorial_03.mp4",
                "kind": "video",
                "time_range": "00:12:40-00:14:05",
            },
            "technique_tags": ["video.phase_v1", "fx.ink_burst", "ue.niagara"],
        }
    ]

    refs = technique_refs_from_cards(cards)

    assert refs == ["fx.ink_burst@tutorial_03#00:12:40-00:14:05"]


def test_technique_refs_from_cards_dedupes_and_falls_back_to_card_id():
    cards = [
        {
            "card_id": "project/water",
            "source": {
                "path": "study/work/58_Water_Attack.liquigen",
                "kind": "project_file",
            },
            "technique_tags": ["project.liquigen", "fx.water_attack"],
        },
        {
            "card_id": "project/water",
            "source": {
                "path": "study/work/58_Water_Attack.liquigen",
                "kind": "project_file",
            },
            "technique_tags": ["fx.water_attack"],
        },
        {
            "card_id": "doc/no-tags",
            "source": {},
            "technique_tags": [],
        },
    ]

    refs = technique_refs_from_cards(cards)

    assert refs == [
        "fx.water_attack@58_Water_Attack#project_file",
        "doc/no-tags",
    ]
