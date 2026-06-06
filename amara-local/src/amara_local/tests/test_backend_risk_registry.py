import pytest

from amara_local.backends.risk_registry import (
    build_backend_risk_register,
    risk_only_backend_ids,
    validate_backend_risk_register,
)
from amara_local.backends.router import get_backend


def test_default_backend_risk_register_keeps_license_locked_backends_risk_only():
    register = build_backend_risk_register(
        captured_at="2026-06-06T18:00:00Z"
    )

    entries = {entry["backend_id"]: entry for entry in register["entries"]}
    assert register["register_type"] == "amara_local.backend_risk_register"
    assert register["policy"] == (
        "license-locked or commercial-license community backends stay risk_only; "
        "they may be reviewed as concepts but must not become code dependencies "
        "or execute backends."
    )
    assert register["captured_at"] == "2026-06-06T18:00:00Z"
    assert register["summary"] == {
        "entry_count": 2,
        "risk_only_count": 2,
        "code_dependency_allowed_count": 0,
        "execute_backend_allowed_count": 0,
    }
    assert set(entries) == {"strayspark", "ue-mcp"}

    for backend_id in ("strayspark", "ue-mcp"):
        entry = entries[backend_id]
        assert entry["status"] == "risk_only"
        assert entry["license"]["allowed_for_code_dependency"] is False
        assert entry["execution_policy"]["allowed_as_execute_backend"] is False
        assert entry["execution_policy"]["allowed_as_enabled_backend"] is False
        assert "code_dependency" in entry["prohibited_actions"]
        assert "execute_backend" in entry["prohibited_actions"]

    assert risk_only_backend_ids(register) == ["strayspark", "ue-mcp"]
    assert validate_backend_risk_register(register) == []


def test_validate_backend_risk_register_rejects_unsafe_risk_entry():
    register = build_backend_risk_register()
    register["entries"][0]["license"]["allowed_for_code_dependency"] = True

    assert validate_backend_risk_register(register) == [
        "strayspark risk_only entry allows code dependency"
    ]


@pytest.mark.parametrize("backend_id", ["strayspark", "ue-mcp"])
def test_router_rejects_risk_only_backend_ids(backend_id):
    with pytest.raises(ValueError, match=f"{backend_id} is risk_only"):
        get_backend(backend_id)
