import pytest

from amara_local.safety import (
    assert_plan_safe,
    assert_not_protected,
    assert_write_scope,
    validate_plan,
)


def test_assert_write_scope_allows_ai_drafts_path():
    assert_write_scope("/Game/AI_Drafts/Shot001/FX.NiagaraSystem")


def test_assert_write_scope_rejects_path_outside_ai_drafts():
    with pytest.raises(ValueError):
        assert_write_scope("/Game/Characters/Hero")


def test_assert_not_protected_rejects_protected_asset():
    with pytest.raises(ValueError):
        assert_not_protected("/Game/Sequencer/MetaHumanSample_Sequence")


def test_validate_plan_rejects_illegal_nested_path():
    plan = {
        "operations": [
            {
                "type": "write_asset",
                "target_path": "/Game/AI_Drafts/Shot001/OK",
                "references": ["/Game/Characters/Hero"],
            }
        ]
    }

    with pytest.raises(ValueError):
        validate_plan(plan)


def test_validate_plan_allows_empty_plan():
    validate_plan({})


def test_validate_plan_rejects_none_plan():
    with pytest.raises(ValueError):
        validate_plan(None)


def test_assert_plan_safe_allows_read_refs_outside_ai_drafts():
    plan = {
        "shot_id": "SHOT_AI_INK_IMPACT_001",
        "host_level": "/Game/Levels/MetaHumanSample",
        "read_refs": [
            "/Game/Characters/Hero",
            "/Game/Sequencer/MetaHumanSample_Sequence",
        ],
        "writes": [
            {
                "path": "/Game/AI_Drafts/Sequences/LS_AI_MangaImpact_5s",
                "asserted_scope": True,
            },
            {
                "path": "/Game/AI_Drafts/Niagara/NS_AI_MangaImpact",
                "asserted_scope": True,
            },
        ],
    }

    assert_plan_safe(plan)


def test_assert_plan_safe_rejects_write_outside_ai_drafts():
    plan = {
        "read_refs": ["/Game/Characters/Hero"],
        "writes": [
            {"path": "/Game/Characters/Hero", "asserted_scope": True},
        ],
    }

    with pytest.raises(ValueError, match="/Game/AI_Drafts/"):
        assert_plan_safe(plan)


def test_assert_plan_safe_rejects_protected_asset_write():
    plan = {
        "writes": [
            {
                "path": "/Game/Sequencer/MetaHumanSample_Sequence",
                "asserted_scope": True,
            },
        ],
    }

    with pytest.raises(ValueError, match="Protected asset"):
        assert_plan_safe(plan)


@pytest.mark.parametrize(
    "write",
    [
        {"path": "/Game/AI_Drafts/FX"},
        {"path": "/Game/AI_Drafts/FX", "asserted_scope": False},
    ],
)
def test_assert_plan_safe_requires_asserted_scope(write):
    plan = {"writes": [write]}

    with pytest.raises(ValueError, match="asserted_scope"):
        assert_plan_safe(plan)


def test_validate_plan_accepts_production_plan_with_read_refs():
    plan = {
        "host_level": "/Game/Levels/MetaHumanSample",
        "read_refs": ["/Game/Characters/Hero"],
        "writes": [
            {
                "path": "/Game/AI_Drafts/Reports/SHOT_AI_INK_IMPACT_001",
                "asserted_scope": True,
            }
        ],
    }

    validate_plan(plan)
