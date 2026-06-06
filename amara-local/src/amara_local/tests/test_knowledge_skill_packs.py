from amara_local.knowledge.skill_packs import skill_packs_from_cards


def test_skill_packs_from_cards_compacts_study_card_with_provenance():
    cards = [
        {
            "card_id": "video/Ink_Burst/abc123",
            "title": "Ink burst timing",
            "score": 8.5,
            "matched_fields": ["technique_tags", "maps_to_templates"],
            "source": {
                "path": "private/tutorial_03.mp4",
                "kind": "video",
                "time_range": "00:12:40-00:14:05",
            },
            "tools": ["UE5", "Niagara"],
            "technique_tags": ["video.phase_v1", "fx.ink_burst", "ue.niagara"],
            "maps_to_templates": ["niagara.ink_impact"],
            "executable_confidence": "mid",
            "review_status": "curated",
            "embedding_ref": "vec://study/local-hash/video/Ink_Burst/abc123",
            "project_graph": {"large": "payload"},
            "narration": [{"text": "heavy"}],
        }
    ]

    packs = skill_packs_from_cards(cards, retrieval_query="ink burst")

    assert packs == [
        {
            "pack_id": "study.video.Ink_Burst.abc123",
            "load_mode": "lazy_retrieved",
            "loader": "study.query_cards",
            "retrieval_query": "ink burst",
            "card_id": "video/Ink_Burst/abc123",
            "title": "Ink burst timing",
            "technique_ref": "fx.ink_burst@tutorial_03#00:12:40-00:14:05",
            "technique_tags": ["video.phase_v1", "fx.ink_burst", "ue.niagara"],
            "template_candidates": ["niagara.ink_impact"],
            "backend_capabilities": ["niagara"],
            "backend_candidates": ["official_ue58_mcp", "vibeue"],
            "tools": ["UE5", "Niagara"],
            "executable_confidence": "mid",
            "retrieval": {
                "score": 8.5,
                "matched_fields": ["technique_tags", "maps_to_templates"],
            },
            "provenance": {
                "kind": "study.technique_card",
                "card_id": "video/Ink_Burst/abc123",
                "source": {
                    "path": "private/tutorial_03.mp4",
                    "kind": "video",
                    "time_range": "00:12:40-00:14:05",
                },
                "technique_ref": "fx.ink_burst@tutorial_03#00:12:40-00:14:05",
                "review_status": "curated",
                "embedding_ref": "vec://study/local-hash/video/Ink_Burst/abc123",
            },
        }
    ]
    assert "project_graph" not in packs[0]
    assert "narration" not in packs[0]


def test_skill_packs_from_cards_derives_push_in_template_from_tag():
    packs = skill_packs_from_cards(
        [
            {
                "card_id": "doc/push-in",
                "title": "Push in camera move",
                "source": {"path": "notes/camera.md"},
                "technique_tags": ["camera.push_in"],
                "maps_to_templates": [],
            }
        ]
    )

    assert packs[0]["template_candidates"] == ["camera.push_in"]
    assert packs[0]["backend_capabilities"] == ["sequencer"]
    assert packs[0]["backend_candidates"] == ["official_ue58_mcp", "vibeue"]


def test_skill_packs_from_cards_dedupes_by_card_id():
    cards = [
        {
            "card_id": "project/water",
            "source": {"path": "study/work/58_Water_Attack.liquigen"},
            "technique_tags": ["fx.water_attack"],
            "maps_to_templates": ["niagara.water_attack"],
        },
        {
            "card_id": "project/water",
            "source": {"path": "study/work/58_Water_Attack.liquigen"},
            "technique_tags": ["fx.water_attack"],
            "maps_to_templates": ["niagara.water_attack"],
        },
    ]

    packs = skill_packs_from_cards(cards)

    assert [pack["card_id"] for pack in packs] == ["project/water"]
