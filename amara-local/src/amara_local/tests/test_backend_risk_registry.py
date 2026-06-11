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
        assert entry["display_name"].strip()
        assert entry["reason"].strip()
        assert entry["license"]["name"].strip()
        assert entry["license"]["allowed_for_code_dependency"] is False
        assert entry["license"]["commercial_use_requires_review"] is True
        assert entry["license"]["notes"].strip()
        assert entry["execution_policy"]["allowed_as_execute_backend"] is False
        assert entry["execution_policy"]["allowed_as_enabled_backend"] is False
        assert entry["execution_policy"]["automatic_execute_allowed"] is False
        assert entry["allowed_actions"] == [
            "concept_reference",
            "risk_review",
            "manual_policy_review",
        ]
        assert entry["evidence_sources"]
        assert all(
            isinstance(source, str) and source.strip()
            for source in entry["evidence_sources"]
        )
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


@pytest.mark.parametrize("captured_at_value", [None, 123, ["2026-06-06"]])
def test_validate_backend_risk_register_requires_string_captured_at(
    captured_at_value,
):
    register = build_backend_risk_register()
    register["captured_at"] = captured_at_value

    assert validate_backend_risk_register(register) == [
        "risk register captured_at must be a string"
    ]


def test_validate_backend_risk_register_requires_captured_at_field():
    register = build_backend_risk_register()
    del register["captured_at"]

    assert validate_backend_risk_register(register) == [
        "risk register captured_at must be a string"
    ]


@pytest.mark.parametrize("commercial_review_value", [False, "true", None])
def test_validate_backend_risk_register_requires_commercial_use_review(
    commercial_review_value,
):
    register = build_backend_risk_register()
    register["entries"][0]["license"][
        "commercial_use_requires_review"
    ] = commercial_review_value

    assert validate_backend_risk_register(register) == [
        "strayspark risk_only entry must require commercial use review"
    ]


@pytest.mark.parametrize(
    "allowed_actions_value",
    [
        ["concept_reference", "risk_review", "manual_policy_review", "execute_backend"],
        ["concept_reference", "risk_review"],
        "concept_reference",
        None,
    ],
)
def test_validate_backend_risk_register_requires_concept_only_allowed_actions(
    allowed_actions_value,
):
    register = build_backend_risk_register()
    register["entries"][0]["allowed_actions"] = allowed_actions_value

    assert validate_backend_risk_register(register) == [
        (
            "strayspark risk_only entry allowed_actions must exactly match "
            "concept_reference, risk_review, manual_policy_review"
        )
    ]


@pytest.mark.parametrize(
    "evidence_sources_value",
    [[], ["docs/opus-research/v2/PRD-v2.md#V2-OUT", ""], [123], "docs"],
)
def test_validate_backend_risk_register_requires_non_empty_evidence_sources(
    evidence_sources_value,
):
    register = build_backend_risk_register()
    register["entries"][0]["evidence_sources"] = evidence_sources_value

    assert validate_backend_risk_register(register) == [
        (
            "strayspark risk_only entry evidence_sources must be a non-empty "
            "list of non-empty strings"
        )
    ]


@pytest.mark.parametrize(
    "summary_value",
    [
        None,
        {},
        {
            "entry_count": 2,
            "risk_only_count": 0,
            "code_dependency_allowed_count": 0,
            "execute_backend_allowed_count": 0,
        },
        {
            "entry_count": 2,
            "risk_only_count": 2,
            "code_dependency_allowed_count": 0,
            "execute_backend_allowed_count": 0,
            "unexpected_count": 0,
        },
    ],
)
def test_validate_backend_risk_register_requires_exact_summary(summary_value):
    register = build_backend_risk_register()
    register["summary"] = summary_value

    assert validate_backend_risk_register(register) == [
        "risk register summary must exactly match entries"
    ]


@pytest.mark.parametrize(
    ("field_path", "expected_gap"),
    [
        (
            ("display_name",),
            "strayspark risk_only entry display_name must be a non-empty string",
        ),
        (
            ("reason",),
            "strayspark risk_only entry reason must be a non-empty string",
        ),
        (
            ("license", "name"),
            "strayspark risk_only entry license.name must be a non-empty string",
        ),
        (
            ("license", "notes"),
            "strayspark risk_only entry license.notes must be a non-empty string",
        ),
    ],
)
@pytest.mark.parametrize("invalid_value", ["", None])
def test_validate_backend_risk_register_requires_review_metadata(
    field_path,
    expected_gap,
    invalid_value,
):
    register = build_backend_risk_register()
    target = register["entries"][0]
    for key in field_path[:-1]:
        target = target[key]
    target[field_path[-1]] = invalid_value
    register["summary"] = {
        "entry_count": 2,
        "risk_only_count": 2,
        "code_dependency_allowed_count": 0,
        "execute_backend_allowed_count": 0,
    }

    assert validate_backend_risk_register(register) == [expected_gap]


def test_validate_backend_risk_register_rejects_duplicate_backend_ids():
    register = build_backend_risk_register()
    register["entries"][1]["backend_id"] = "strayspark"

    assert validate_backend_risk_register(register) == [
        "risk register backend_id values must be unique: strayspark"
    ]


@pytest.mark.parametrize(
    "prohibited_actions_value",
    [
        [
            "code_dependency",
            "execute_backend",
            "enabled_backend",
            "protocol_probe",
            "runtime_import",
            "concept_reference",
        ],
        [
            "code_dependency",
            "execute_backend",
            "enabled_backend",
            "protocol_probe",
            "runtime_import",
            "runtime_import",
        ],
        [
            "execute_backend",
            "code_dependency",
            "enabled_backend",
            "protocol_probe",
            "runtime_import",
        ],
    ],
)
def test_validate_backend_risk_register_requires_exact_prohibited_actions(
    prohibited_actions_value,
):
    register = build_backend_risk_register()
    register["entries"][0]["prohibited_actions"] = prohibited_actions_value

    assert validate_backend_risk_register(register) == [
        (
            "strayspark risk_only entry prohibited_actions must exactly match "
            "code_dependency, execute_backend, enabled_backend, protocol_probe, "
            "runtime_import"
        )
    ]


def test_validate_backend_risk_register_rejects_automatic_execute_allowed():
    register = build_backend_risk_register()
    register["entries"][0]["execution_policy"]["automatic_execute_allowed"] = True

    assert validate_backend_risk_register(register) == [
        "strayspark risk_only entry allows automatic execute"
    ]


@pytest.mark.parametrize(
    "policy_value",
    ["", "community backends may execute after review", ["risk_only"]],
)
def test_validate_backend_risk_register_rejects_invalid_policy(policy_value):
    register = build_backend_risk_register()
    register["policy"] = policy_value

    assert validate_backend_risk_register(register) == [
        "risk register policy is invalid"
    ]


@pytest.mark.parametrize(
    ("backend_id", "expected_gap"),
    [
        (
            "",
            "risk register entries[0].backend_id field must be a non-empty string",
        ),
        (
            "StraySpark",
            (
                "StraySpark risk register backend_id field must match backend id "
                "pattern ^[a-z0-9_\\-]+$"
            ),
        ),
    ],
)
def test_validate_backend_risk_register_rejects_invalid_backend_id(
    backend_id,
    expected_gap,
):
    register = build_backend_risk_register()
    register["entries"][0]["backend_id"] = backend_id

    assert validate_backend_risk_register(register) == [expected_gap]
    assert risk_only_backend_ids(register) == ["ue-mcp"]


@pytest.mark.parametrize(
    "prohibited_action",
    ["enabled_backend", "protocol_probe", "runtime_import"],
)
def test_validate_backend_risk_register_requires_policy_prohibited_actions(
    prohibited_action,
):
    register = build_backend_risk_register()
    register["entries"][0]["prohibited_actions"].remove(prohibited_action)

    assert validate_backend_risk_register(register) == [
        f"strayspark risk_only entry must prohibit {prohibited_action}"
    ]


@pytest.mark.parametrize("backend_id", ["strayspark", "ue-mcp"])
def test_router_rejects_risk_only_backend_ids(backend_id):
    with pytest.raises(ValueError, match=f"{backend_id} is risk_only"):
        get_backend(backend_id)
