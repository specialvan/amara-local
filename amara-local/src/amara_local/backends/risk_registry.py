"""Risk-only backend registry for license and policy exclusions."""

from __future__ import annotations

import re
from typing import Any


DEFAULT_RISK_ONLY_BACKEND_IDS = ("strayspark", "ue-mcp")
RISK_REGISTER_TYPE = "amara_local.backend_risk_register"
BACKEND_ID_PATTERN_TEXT = r"^[a-z0-9_\-]+$"
BACKEND_ID_PATTERN = re.compile(BACKEND_ID_PATTERN_TEXT)
REQUIRED_PROHIBITED_ACTIONS = (
    "code_dependency",
    "execute_backend",
    "enabled_backend",
    "protocol_probe",
    "runtime_import",
)
ALLOWED_RISK_ONLY_ACTIONS = (
    "concept_reference",
    "risk_review",
    "manual_policy_review",
)
RISK_POLICY = (
    "license-locked or commercial-license community backends stay risk_only; "
    "they may be reviewed as concepts but must not become code dependencies "
    "or execute backends."
)


def build_backend_risk_register(
    *,
    captured_at: str = "",
) -> dict[str, Any]:
    """Build the V2 risk-only backend register required by PRD-v2 boundaries."""
    entries = [
        _risk_entry(
            backend_id="strayspark",
            display_name="StraySpark",
            reason=(
                "Docs-locked production safety package; concept review only "
                "until licensing and redistribution terms are cleared."
            ),
            license_name="docs-locked",
            license_notes="Documentation access is gated; no code dependency is allowed.",
            evidence_sources=[
                "docs/opus-research/v2/PRD-v2.md#V2-OUT",
                "amara-research StraySpark research notes",
            ],
        ),
        _risk_entry(
            backend_id="ue-mcp",
            display_name="UE-MCP",
            reason=(
                "BUSL/commercial-license backend; may inform safety concepts "
                "but must not be imported or selected as an execution backend."
            ),
            license_name="BUSL / commercial license",
            license_notes="Commercial use requires separate license review.",
            evidence_sources=[
                "docs/opus-research/v2/PRD-v2.md#V2-OUT",
                "amara-research UE-MCP research notes",
            ],
        ),
    ]
    return {
        "register_type": RISK_REGISTER_TYPE,
        "policy": RISK_POLICY,
        "captured_at": captured_at,
        "entries": entries,
        "summary": _summary(entries),
    }


def risk_only_backend_ids(register: dict[str, Any]) -> list[str]:
    """Return risk-only backend ids from a register payload."""
    entries = register.get("entries") if isinstance(register, dict) else []
    if not isinstance(entries, list):
        return []
    return [
        entry.get("backend_id")
        for entry in entries
        if isinstance(entry, dict)
        and entry.get("status") == "risk_only"
        and _backend_id_valid(entry.get("backend_id"))
    ]


def validate_backend_risk_register(register: dict[str, Any]) -> list[str]:
    """Validate that risk-only entries cannot become dependencies or backends."""
    if not isinstance(register, dict):
        return ["risk register must be a JSON object"]
    if register.get("register_type") != RISK_REGISTER_TYPE:
        return ["risk register type is invalid"]
    if register.get("policy") != RISK_POLICY:
        return ["risk register policy is invalid"]
    if not isinstance(register.get("captured_at"), str):
        return ["risk register captured_at must be a string"]
    entries = register.get("entries")
    if not isinstance(entries, list) or not entries:
        return ["risk register entries are required"]

    gaps: list[str] = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            gaps.append("risk register entry must be a JSON object")
            continue
        backend_id_value = entry.get("backend_id")
        if not isinstance(backend_id_value, str):
            gaps.append(
                f"risk register entries[{index}].backend_id field must be a string"
            )
            continue
        if not backend_id_value.strip():
            gaps.append(
                f"risk register entries[{index}].backend_id "
                "field must be a non-empty string"
            )
            continue
        backend_id = backend_id_value
        if not _backend_id_valid(backend_id):
            gaps.append(
                f"{backend_id} risk register backend_id field must match "
                f"backend id pattern {BACKEND_ID_PATTERN_TEXT}"
            )
            continue
        if entry.get("status") != "risk_only":
            gaps.append(f"{backend_id} entry must be risk_only")
            continue
        if not _non_empty_string(entry.get("display_name")):
            gaps.append(
                f"{backend_id} risk_only entry display_name "
                "must be a non-empty string"
            )
        if not _non_empty_string(entry.get("reason")):
            gaps.append(
                f"{backend_id} risk_only entry reason must be a non-empty string"
            )
        license_info = (
            entry.get("license") if isinstance(entry.get("license"), dict) else {}
        )
        execution_policy = (
            entry.get("execution_policy")
            if isinstance(entry.get("execution_policy"), dict)
            else {}
        )
        prohibited = set(_string_list(entry.get("prohibited_actions")))
        if not _non_empty_string(license_info.get("name")):
            gaps.append(
                f"{backend_id} risk_only entry license.name "
                "must be a non-empty string"
            )
        if license_info.get("allowed_for_code_dependency") is not False:
            gaps.append(f"{backend_id} risk_only entry allows code dependency")
        if license_info.get("commercial_use_requires_review") is not True:
            gaps.append(
                f"{backend_id} risk_only entry must require commercial use review"
            )
        if not _non_empty_string(license_info.get("notes")):
            gaps.append(
                f"{backend_id} risk_only entry license.notes "
                "must be a non-empty string"
            )
        if execution_policy.get("allowed_as_execute_backend") is not False:
            gaps.append(f"{backend_id} risk_only entry allows execute backend")
        if execution_policy.get("allowed_as_enabled_backend") is not False:
            gaps.append(f"{backend_id} risk_only entry allows enabled backend")
        if execution_policy.get("automatic_execute_allowed") is not False:
            gaps.append(f"{backend_id} risk_only entry allows automatic execute")
        if entry.get("allowed_actions") != list(ALLOWED_RISK_ONLY_ACTIONS):
            allowed_actions_text = ", ".join(ALLOWED_RISK_ONLY_ACTIONS)
            gaps.append(
                f"{backend_id} risk_only entry allowed_actions must exactly "
                f"match {allowed_actions_text}"
            )
        if not _non_empty_string_list(entry.get("evidence_sources")):
            gaps.append(
                f"{backend_id} risk_only entry evidence_sources must be "
                "a non-empty list of non-empty strings"
            )
        for action in REQUIRED_PROHIBITED_ACTIONS:
            if action not in prohibited:
                gaps.append(f"{backend_id} risk_only entry must prohibit {action}")
        if (
            set(REQUIRED_PROHIBITED_ACTIONS).issubset(prohibited)
            and entry.get("prohibited_actions") != list(REQUIRED_PROHIBITED_ACTIONS)
        ):
            gaps.append(
                f"{backend_id} risk_only entry prohibited_actions must exactly "
                f"match {', '.join(REQUIRED_PROHIBITED_ACTIONS)}"
            )
    duplicate_backend_ids = _duplicate_backend_ids(entries)
    if duplicate_backend_ids:
        gaps.append(
            "risk register backend_id values must be unique: "
            + ", ".join(duplicate_backend_ids)
        )
    if not gaps and register.get("summary") != _summary(entries):
        gaps.append("risk register summary must exactly match entries")
    return _dedupe(gaps)


def _risk_entry(
    *,
    backend_id: str,
    display_name: str,
    reason: str,
    license_name: str,
    license_notes: str,
    evidence_sources: list[str],
) -> dict[str, Any]:
    return {
        "backend_id": backend_id,
        "display_name": display_name,
        "status": "risk_only",
        "reason": reason,
        "license": {
            "name": license_name,
            "allowed_for_code_dependency": False,
            "commercial_use_requires_review": True,
            "notes": license_notes,
        },
        "execution_policy": {
            "allowed_as_execute_backend": False,
            "allowed_as_enabled_backend": False,
            "automatic_execute_allowed": False,
        },
        "allowed_actions": list(ALLOWED_RISK_ONLY_ACTIONS),
        "prohibited_actions": [
            "code_dependency",
            "execute_backend",
            "enabled_backend",
            "protocol_probe",
            "runtime_import",
        ],
        "evidence_sources": evidence_sources,
    }


def _summary(entries: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "entry_count": len(entries),
        "risk_only_count": sum(1 for entry in entries if entry["status"] == "risk_only"),
        "code_dependency_allowed_count": sum(
            1
            for entry in entries
            if entry["license"]["allowed_for_code_dependency"]
        ),
        "execute_backend_allowed_count": sum(
            1
            for entry in entries
            if entry["execution_policy"]["allowed_as_execute_backend"]
        ),
    }


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item)]


def _backend_id_valid(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and bool(
        BACKEND_ID_PATTERN.fullmatch(value)
    )


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _non_empty_string_list(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and bool(item.strip()) for item in value)
    )


def _duplicate_backend_ids(entries: list[Any]) -> list[str]:
    seen: set[str] = set()
    duplicates: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        backend_id = entry.get("backend_id")
        if not _backend_id_valid(backend_id):
            continue
        if backend_id in seen and backend_id not in duplicates:
            duplicates.append(backend_id)
        seen.add(backend_id)
    return duplicates


def _dedupe(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
