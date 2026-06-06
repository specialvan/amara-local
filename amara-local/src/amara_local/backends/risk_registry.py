"""Risk-only backend registry for license and policy exclusions."""

from __future__ import annotations

from typing import Any


DEFAULT_RISK_ONLY_BACKEND_IDS = ("strayspark", "ue-mcp")
RISK_REGISTER_TYPE = "amara_local.backend_risk_register"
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
        str(entry.get("backend_id") or "")
        for entry in entries
        if isinstance(entry, dict)
        and entry.get("status") == "risk_only"
        and str(entry.get("backend_id") or "")
    ]


def validate_backend_risk_register(register: dict[str, Any]) -> list[str]:
    """Validate that risk-only entries cannot become dependencies or backends."""
    if not isinstance(register, dict):
        return ["risk register must be a JSON object"]
    if register.get("register_type") != RISK_REGISTER_TYPE:
        return ["risk register type is invalid"]
    entries = register.get("entries")
    if not isinstance(entries, list) or not entries:
        return ["risk register entries are required"]

    gaps: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            gaps.append("risk register entry must be a JSON object")
            continue
        backend_id = str(entry.get("backend_id") or "<unknown>")
        if entry.get("status") != "risk_only":
            gaps.append(f"{backend_id} entry must be risk_only")
            continue
        license_info = (
            entry.get("license") if isinstance(entry.get("license"), dict) else {}
        )
        execution_policy = (
            entry.get("execution_policy")
            if isinstance(entry.get("execution_policy"), dict)
            else {}
        )
        prohibited = set(_string_list(entry.get("prohibited_actions")))
        if license_info.get("allowed_for_code_dependency") is not False:
            gaps.append(f"{backend_id} risk_only entry allows code dependency")
        if execution_policy.get("allowed_as_execute_backend") is not False:
            gaps.append(f"{backend_id} risk_only entry allows execute backend")
        if execution_policy.get("allowed_as_enabled_backend") is not False:
            gaps.append(f"{backend_id} risk_only entry allows enabled backend")
        if "code_dependency" not in prohibited:
            gaps.append(f"{backend_id} risk_only entry must prohibit code_dependency")
        if "execute_backend" not in prohibited:
            gaps.append(f"{backend_id} risk_only entry must prohibit execute_backend")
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
        "allowed_actions": [
            "concept_reference",
            "risk_review",
            "manual_policy_review",
        ],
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


def _dedupe(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
