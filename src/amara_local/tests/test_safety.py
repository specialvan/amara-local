import pytest

from amara_local.safety import (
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
