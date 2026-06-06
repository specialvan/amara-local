from amara_local.context.refs import context_refs_from_evidence


def test_context_refs_from_evidence_compacts_payload_to_review_metadata():
    evidence = [
        {
            "evidence_type": "amara_local.context_evidence",
            "source_id": "unreal_api_mcp",
            "status": "available",
            "query": "Niagara CreateNiagaraSystem signature",
            "purpose": "UE API signatures and deprecation checks",
            "endpoint": "http://127.0.0.1:8765/mcp",
            "operation_plan_dependency": False,
            "execute_path": False,
            "blockers": [],
            "payload": {"large": "api-doc"},
            "license": {
                "name": "PolyForm Noncommercial",
                "commercial_use": "not_allowed_without_license_review",
            },
        }
    ]

    refs = context_refs_from_evidence(
        evidence,
        evidence_paths=["outputs/context/unreal_api.json"],
    )

    assert refs == [
        {
            "source_id": "unreal_api_mcp",
            "status": "available",
            "query": "Niagara CreateNiagaraSystem signature",
            "purpose": "UE API signatures and deprecation checks",
            "evidence_path": "outputs/context/unreal_api.json",
            "endpoint": "http://127.0.0.1:8765/mcp",
            "license": {
                "name": "PolyForm Noncommercial",
                "commercial_use": "not_allowed_without_license_review",
            },
            "blockers": [],
        }
    ]
    assert "payload" not in refs[0]
    assert "operation_plan_dependency" not in refs[0]
    assert "execute_path" not in refs[0]


def test_context_refs_from_evidence_keeps_blockers_for_review():
    refs = context_refs_from_evidence(
        [
            {
                "evidence_type": "amara_local.context_evidence",
                "source_id": "gdep",
                "status": "blocked",
                "query": "Niagara impact surface",
                "purpose": "project structure and impact analysis",
                "blockers": ["gdep context payload is required"],
                "payload": {},
                "license": {"name": "Apache-2.0"},
            }
        ]
    )

    assert refs[0]["status"] == "blocked"
    assert refs[0]["blockers"] == ["gdep context payload is required"]
