import json

from amara_local.acceptance import (
    build_acceptance_pack,
    discover_acceptance_evidence,
    write_acceptance_pack,
)


def write_plan_with_technique_provenance(
    path,
    *,
    card_id="tutorial/ink",
    technique_ref="fx.ink_burst@tutorial_03#00:12:40",
):
    path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": [technique_ref],
                "skill_packs": [
                    {
                        "card_id": card_id,
                        "technique_ref": technique_ref,
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": card_id,
                            "source": {
                                "path": "tutorials/ink.mp4",
                                "kind": "video",
                                "time_range": "00:12:40-00:14:05",
                            },
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


def write_retrieval_result(path):
    thumbnail_path = path.parent / "thumbs" / "chair.png"
    thumbnail_path.parent.mkdir(parents=True, exist_ok=True)
    thumbnail_path.write_bytes(b"png")
    path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_Chair",
                    "reason": "visual signal matched old, wooden, chair",
                    "score_breakdown": {
                        "manual": [],
                        "visual": ["old", "wooden", "chair"],
                        "text": [],
                    },
                    "thumbnail_path": "thumbs/chair.png",
                    "bounds": {"x": 80, "y": 80, "z": 120},
                }
            ]
        ),
        encoding="utf-8",
    )


def write_dry_run_report(path, plan_path, *, blockers=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = dry_run_manifest_path_for(path)
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "mode": "dry_run",
                "plan_path": str(plan_path),
                "writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "blockers": list(blockers or []),
            }
        ),
        encoding="utf-8",
    )
    path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(manifest_path),
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [
                    {
                        "kind": "ensure_folder",
                        "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                    }
                ],
                "tool_calls": [],
                "blockers": list(blockers or []),
                "manifest": {"mode": "dry_run"},
            }
        ),
        encoding="utf-8",
    )


def write_simple_vp_dry_run_report(path, plan_path, *, operations):
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = dry_run_manifest_path_for(path)
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-simple-vp-dry",
                "mode": "dry_run",
                "plan_path": str(plan_path),
                "writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    path.write_text(
        json.dumps(
            {
                "workflow": "amara_local.simple_virtual_production",
                "trace_id": "trace-simple-vp-dry",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(manifest_path),
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": list(operations),
                "tool_calls": [],
                "blockers": [],
                "manifest": {"mode": "dry_run"},
            }
        ),
        encoding="utf-8",
    )


def simple_vp_baseline_operations():
    return [
        {
            "kind": "add_stage_floor_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
            "arguments": {"asset_path": "/Engine/BasicShapes/Cube"},
            "asset_source": "blockout",
            "is_blockout": True,
        },
        {
            "kind": "add_hero_body_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
            "arguments": {"asset_path": "/Engine/BasicShapes/Cylinder"},
            "asset_source": "blockout",
            "is_blockout": True,
        },
        {
            "kind": "create_niagara_system",
            "tool": "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
            "arguments": {},
        },
        {
            "kind": "add_push_in_camera_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class",
            "arguments": {},
        },
        {"kind": "create_push_in_sequence", "tool": "sequencer.create"},
        {"kind": "set_push_in_display_rate", "tool": "sequencer.display_rate"},
        {"kind": "set_push_in_playback_range", "tool": "sequencer.playback"},
        {"kind": "set_push_in_work_range", "tool": "sequencer.work"},
        {
            "kind": "add_key_light_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class",
            "arguments": {},
        },
        {
            "kind": "configure_key_light_component_core",
            "tool": "toolset_registry.toolsets.core.object.ObjectTools.set_properties",
            "arguments": {},
        },
        {
            "kind": "capture_composition_clean_screenshot",
            "tool": "ToolsetRegistry.EditorAppToolset.CaptureViewport",
            "arguments": {},
        },
    ]


def write_unsafe_dry_run_report(path, plan_path):
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = dry_run_manifest_path_for(path)
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "mode": "dry_run",
                "plan_path": str(plan_path),
                "writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(manifest_path),
                "planned_writes": [
                    {
                        "path": "/Game/Production/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [
                    {
                        "kind": "ensure_folder",
                        "tool": "toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                    }
                ],
                "tool_calls": [],
                "blockers": [],
                "manifest": {"mode": "dry_run"},
            }
        ),
        encoding="utf-8",
    )


def dry_run_manifest_path_for(path):
    if path.name == "report.json":
        return path.parent / "manifest.json"
    return path.with_name(f"{path.stem}.manifest.json")


def write_seed_comparison_passed(path):
    path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.v1_seed_comparison",
                "status": "passed",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "seed": 42117,
                "run_count": 2,
                "matching": {
                    "operation_plan": True,
                    "placements": True,
                },
                "runs": [
                    {
                        "run_index": 1,
                        "placement_hash": "sha256:placement",
                        "operation_plan_hash": "sha256:plan",
                        "placements": [],
                        "writes": [],
                        "operation_count": 1,
                    },
                    {
                        "run_index": 2,
                        "placement_hash": "sha256:placement",
                        "operation_plan_hash": "sha256:plan",
                        "placements": [],
                        "writes": [],
                        "operation_count": 1,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )


def write_structured_blocker_report(path, *, error="connection reset"):
    path.write_text(
        "\n".join(
            [
                "# Blocker",
                "",
                "Tool: toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                'Arguments: {"path": "/Game/AI_Drafts/Reports/SHOT"}',
                f"Error: {error}",
            ]
        ),
        encoding="utf-8",
    )


def write_safety_checklist_passed(path):
    path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.v1_safety_checklist",
                "status": "passed",
                "checks": {
                    "write_scope_assertions": True,
                    "protected_asset_guard": True,
                    "dry_run_default": True,
                    "local_embedding_default": True,
                    "no_hardcoded_secrets": True,
                    "local_mode_no_external_egress": True,
                },
            }
        ),
        encoding="utf-8",
    )


def test_build_acceptance_pack_marks_live_gates_missing_without_live_evidence(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=False,
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    assert statuses == {
        "G1 Boundary": "pass",
        "G2 Evidence": "partial",
        "G3 Retrieval": "pass",
        "G4 Knowledge": "pass",
        "G5 End-to-end": "not_passed",
        "G6 Quality": "pass",
        "G7 Reproducibility": "missing",
        "G8 Resilience": "pass",
    }
    assert pack["summary"]["overall_status"] == "not_ready"
    assert "live UE execution evidence is required" in pack["markdown"]


def test_build_acceptance_pack_marks_evidence_passed_with_live_screenshot(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    assert statuses["G2 Evidence"] == "pass"
    assert statuses["G5 End-to-end"] == "pass"
    assert pack["summary"]["overall_status"] == "ready"


def test_build_acceptance_pack_rejects_simple_vp_without_content_operations(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    screenshot_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_plan_with_technique_provenance(plan_path)
    write_simple_vp_dry_run_report(
        dry_run_report_path,
        plan_path,
        operations=[
            {
                "kind": "create_niagara_system",
                "tool": "NiagaraToolsets.NiagaraToolset_System.CreateNiagaraSystem",
            }
        ],
    )

    pack = build_acceptance_pack(
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == (
        "simple VP content evidence must include stage, hero, FX, and lighting "
        "configuration operations"
    )
    assert g5["status"] == "not_passed"
    assert g5["gap"] == g2["gap"]
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_accepts_real_ue58_simple_vp_asset_operations(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    screenshot_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_plan_with_technique_provenance(plan_path)
    operations = [
        {
            "kind": "add_mw_landscape_mountain_a_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
            "arguments": {
                "asset_path": (
                    "/Game/MWLandscapeAutoMaterial/Meshes/Background/"
                    "SM_MWAM_MountainA"
                )
            },
            "asset_source": "real",
            "asset_state": "ready",
        },
        {
            "kind": "add_dark_knight_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
            "arguments": {
                "asset_path": (
                    "/Game/Dark_Knight/Dark_Knight_Male/Meshes/"
                    "SKM_DKM_Full_With_Sword"
                )
            },
            "asset_source": "real",
            "asset_state": "ready",
        },
        {
            "kind": "add_ink_impact_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_asset",
            "arguments": {"asset_path": "/Game/AI_Drafts/NS_InkImpact"},
        },
        {
            "kind": "add_skylight_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class",
            "arguments": {},
        },
        {
            "kind": "add_post_process_volume_to_scene",
            "tool": "toolset_registry.toolsets.core.scene.SceneTools.add_to_scene_from_class",
            "arguments": {},
        },
        {
            "kind": "configure_post_process_volume_settings",
            "tool": "toolset_registry.toolsets.core.object.ObjectTools.set_properties",
            "arguments": {
                "settings": {
                    "bOverride_AutoExposureBias": True,
                    "AutoExposureBias": 0.0,
                }
            },
        },
    ]
    write_simple_vp_dry_run_report(
        dry_run_report_path,
        plan_path,
        operations=operations,
    )

    pack = build_acceptance_pack(
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        live_execution=True,
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    assert statuses["G2 Evidence"] == "pass"
    assert statuses["G5 End-to-end"] == "pass"


def test_build_acceptance_pack_adds_vp_completion_summary(tmp_path):
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "report.json"
    operations = simple_vp_baseline_operations()
    plan_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "operations": operations,
            }
        ),
        encoding="utf-8",
    )
    write_simple_vp_dry_run_report(
        dry_run_report_path,
        plan_path,
        operations=operations,
    )

    pack = build_acceptance_pack(
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
    )

    assert pack["summary"]["vp_complete"] is False
    assert {
        stage["stage"]: stage["status"]
        for stage in pack["summary"]["vp_completion"]["stages"]
    } == {
        "set": "placeholder",
        "assets": "placeholder",
        "camera": "real",
        "lighting": "placeholder",
        "fx": "placeholder",
        "sequence": "real",
        "animation": "absent",
        "render": "placeholder",
    }


def test_build_acceptance_pack_rejects_plan_outside_write_scope_for_g1(tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
                "writes": [
                    {
                        "path": "/Game/Production/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        plan_path=plan_path,
    )

    g1 = next(gate for gate in pack["gates"] if gate["gate"] == "G1 Boundary")
    assert g1["status"] == "not_passed"
    assert g1["gap"] == "plan boundary evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_unsafe_dry_run_planned_writes_for_g2(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_unsafe_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_blocked_dry_run_report_for_g2(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(
        dry_run_report_path,
        plan_path,
        blockers=["recommended toolset unavailable"],
    )
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_dry_run_report_missing_manifest_file_for_g2(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    dry_run_report_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(tmp_path / "missing-dry-manifest.json"),
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [{"kind": "ensure_folder"}],
                "tool_calls": [],
                "blockers": [],
                "manifest": {"mode": "dry_run"},
            }
        ),
        encoding="utf-8",
    )
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_dry_run_report_with_execute_manifest_file_for_g2(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    dry_manifest_path = tmp_path / "dry-run-report.manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    dry_manifest_path.write_text(
        json.dumps({"trace_id": "trace-dry", "mode": "execute", "blockers": []}),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    dry_run_report_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(dry_manifest_path),
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [{"kind": "ensure_folder"}],
                "tool_calls": [],
                "blockers": [],
                "manifest": {"mode": "dry_run"},
            }
        ),
        encoding="utf-8",
    )
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_dry_run_manifest_from_different_trace_for_g2(
    tmp_path,
):
    live_manifest_path = tmp_path / "live-trace" / "manifest.json"
    screenshot_path = live_manifest_path.parent / "screenshots" / "shot-001.png"
    dry_run_report_path = tmp_path / "dry-trace" / "report.json"
    external_dry_manifest_path = tmp_path / "external-dry-trace" / "manifest.json"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = live_manifest_path.parent / "plan.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    dry_run_report_path.parent.mkdir()
    external_dry_manifest_path.parent.mkdir()
    blocker_path.parent.mkdir()
    live_manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-trace",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    external_dry_manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "external-dry-trace",
                "mode": "dry_run",
                "plan_path": str(plan_path),
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    dry_run_report_path.write_text(
        json.dumps(
            {
                "trace_id": "dry-trace",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(external_dry_manifest_path),
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [{"kind": "ensure_folder"}],
                "tool_calls": [],
                "blockers": [],
                "manifest": {"mode": "dry_run"},
            }
        ),
        encoding="utf-8",
    )
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=live_manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_dry_run_manifest_trace_mismatch_for_g2(
    tmp_path,
):
    live_manifest_path = tmp_path / "live-trace" / "manifest.json"
    screenshot_path = live_manifest_path.parent / "screenshots" / "shot-001.png"
    dry_run_report_path = tmp_path / "dry-trace" / "report.json"
    dry_manifest_path = dry_run_manifest_path_for(dry_run_report_path)
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = live_manifest_path.parent / "plan.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    live_manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-trace",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    dry_manifest_payload = json.loads(dry_manifest_path.read_text(encoding="utf-8"))
    dry_manifest_payload["trace_id"] = "different-dry-trace"
    dry_manifest_path.write_text(
        json.dumps(dry_manifest_payload),
        encoding="utf-8",
    )
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=live_manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_dry_run_manifest_plan_mismatch_for_g2(
    tmp_path,
):
    live_manifest_path = tmp_path / "live-trace" / "manifest.json"
    screenshot_path = live_manifest_path.parent / "screenshots" / "shot-001.png"
    dry_run_report_path = tmp_path / "dry-trace" / "report.json"
    dry_manifest_path = dry_run_manifest_path_for(dry_run_report_path)
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = live_manifest_path.parent / "plan.json"
    stale_plan_path = tmp_path / "dry-trace" / "stale-plan.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    stale_plan_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    live_manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-trace",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_plan_with_technique_provenance(stale_plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    dry_manifest_payload = json.loads(dry_manifest_path.read_text(encoding="utf-8"))
    dry_manifest_payload["plan_path"] = str(stale_plan_path)
    dry_manifest_path.write_text(
        json.dumps(dry_manifest_payload),
        encoding="utf-8",
    )
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=live_manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_unsafe_dry_run_manifest_writes_for_g2(
    tmp_path,
):
    live_manifest_path = tmp_path / "live-trace" / "manifest.json"
    screenshot_path = live_manifest_path.parent / "screenshots" / "shot-001.png"
    dry_run_report_path = tmp_path / "dry-trace" / "report.json"
    dry_manifest_path = dry_run_manifest_path_for(dry_run_report_path)
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = live_manifest_path.parent / "plan.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    live_manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-trace",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    dry_manifest_payload = json.loads(dry_manifest_path.read_text(encoding="utf-8"))
    dry_manifest_payload["writes"] = [
        {"path": "/Game/Production/Reports/SHOT", "asserted_scope": True}
    ]
    dry_manifest_path.write_text(
        json.dumps(dry_manifest_payload),
        encoding="utf-8",
    )
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=live_manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_embedded_dry_run_manifest_with_blockers_for_g2(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    report_payload = json.loads(dry_run_report_path.read_text(encoding="utf-8"))
    report_payload["manifest"]["blockers"] = ["connection reset"]
    dry_run_report_path.write_text(
        json.dumps(report_payload),
        encoding="utf-8",
    )
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_requires_dry_run_report_for_g2(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    seed_path = tmp_path / "seed_compare.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_seed_comparison_passed(seed_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        seed_comparison_path=seed_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "missing"
    assert g2["gap"] == "dry-run report evidence is required"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_invalid_dry_run_report_for_g2(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    dry_run_report_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-dry",
                "status": "executed",
                "execute": True,
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [{"kind": "ensure_folder"}],
                "manifest": {"mode": "execute"},
            }
        ),
        encoding="utf-8",
    )
    write_seed_comparison_passed(seed_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "dry-run report evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_preview_manifest_as_live_evidence(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    seed_path = tmp_path / "seed_compare.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-preview",
                "mode": "preview",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_seed_comparison_passed(seed_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        seed_comparison_path=seed_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute-mode manifest evidence is required"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute-mode manifest evidence is required"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_live_manifest_without_screenshot_record(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    seed_path = tmp_path / "seed_compare.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_seed_comparison_passed(seed_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        seed_comparison_path=seed_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "manifest screenshot evidence is required"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "manifest screenshot evidence is required"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_screenshot_not_bound_to_manifest_trace(
    tmp_path,
):
    trace_root = tmp_path / "live-trace"
    manifest_path = trace_root / "manifest.json"
    manifest_screenshot_path = trace_root / "screenshots" / "shot-001.png"
    external_screenshot_path = tmp_path / "external" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = trace_root / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    manifest_screenshot_path.parent.mkdir(parents=True)
    external_screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-trace",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    manifest_screenshot_path.write_bytes(b"png")
    external_screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[external_screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "manifest screenshot evidence is required"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "manifest screenshot evidence is required"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_malformed_manifest_screenshot_items(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path), {"path": str(screenshot_path)}],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "manifest screenshot evidence is required"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "manifest screenshot evidence is required"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_blockers(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [
                    "toolset_registry.toolsets.core.asset.AssetTools.create_folder failed: connection reset"
                ],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest contains blockers"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest contains blockers"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_writes_outside_scope(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "writes": [
                    {
                        "path": "/Game/Production/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest write evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest write evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_without_trace_id(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest identity evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest identity evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_blank_shot_id(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest identity evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest identity evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_blank_plan_path(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": "",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest identity evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest identity evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_missing_plan_path(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    missing_manifest_plan_path = tmp_path / "missing-manifest-plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(missing_manifest_plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest identity evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest identity evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_external_plan_path(
    tmp_path,
):
    trace_root = tmp_path / "live-trace"
    manifest_path = trace_root / "manifest.json"
    screenshot_path = trace_root / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = trace_root / "plan.json"
    external_plan_path = tmp_path / "external" / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    external_plan_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(external_plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_plan_with_technique_provenance(external_plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest identity evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest identity evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_malformed_tool_calls(
    tmp_path,
):
    trace_root = tmp_path / "live-trace"
    manifest_path = trace_root / "manifest.json"
    screenshot_path = trace_root / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = trace_root / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(plan_path),
                "tool_calls": "create_folder",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest structure evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest structure evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_malformed_tool_call_items(
    tmp_path,
):
    trace_root = tmp_path / "live-trace"
    manifest_path = trace_root / "manifest.json"
    screenshot_path = trace_root / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = trace_root / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(plan_path),
                "tool_calls": ["create_folder"],
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest structure evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest structure evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_malformed_rollback(
    tmp_path,
):
    trace_root = tmp_path / "live-trace"
    manifest_path = trace_root / "manifest.json"
    screenshot_path = trace_root / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = trace_root / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(plan_path),
                "tool_calls": [],
                "rollback": "rollback.json",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest structure evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest structure evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_execute_manifest_with_malformed_human_review(
    tmp_path,
):
    trace_root = tmp_path / "live-trace"
    manifest_path = trace_root / "manifest.json"
    screenshot_path = trace_root / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    plan_path = trace_root / "plan.json"
    dry_run_report_path = tmp_path / "dry-run-report.json"
    seed_path = tmp_path / "seed_compare.json"
    safety_checklist_path = tmp_path / "safety_checklist.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(plan_path),
                "tool_calls": [],
                "rollback": {},
                "human_review": "escape_hatch_control",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        plan_path=plan_path,
        dry_run_report_path=dry_run_report_path,
        seed_comparison_path=seed_path,
        safety_checklist_path=safety_checklist_path,
        live_execution=True,
    )

    g2 = next(gate for gate in pack["gates"] if gate["gate"] == "G2 Evidence")
    g5 = next(gate for gate in pack["gates"] if gate["gate"] == "G5 End-to-end")
    assert g2["status"] == "not_passed"
    assert g2["gap"] == "execute manifest structure evidence did not pass"
    assert g5["status"] == "not_passed"
    assert g5["gap"] == "execute manifest structure evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_failed_seed_comparison(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    seed_path = tmp_path / "seed_compare.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    seed_path.write_text(
        json.dumps(
            {
                "status": "failed",
                "matching": {
                    "operation_plan": False,
                    "placements": True,
                },
            }
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        seed_comparison_path=seed_path,
        live_execution=True,
    )

    statuses = {gate["gate"]: gate["status"] for gate in pack["gates"]}
    g7 = next(gate for gate in pack["gates"] if gate["gate"] == "G7 Reproducibility")
    assert statuses["G7 Reproducibility"] == "not_passed"
    assert g7["gap"] == "seed comparison evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_bare_passed_seed_comparison(tmp_path):
    seed_path = tmp_path / "seed_compare.json"
    seed_path.write_text('{"status":"passed"}', encoding="utf-8")

    pack = build_acceptance_pack(seed_comparison_path=seed_path)

    g7 = next(gate for gate in pack["gates"] if gate["gate"] == "G7 Reproducibility")
    assert g7["status"] == "not_passed"
    assert g7["gap"] == "seed comparison evidence did not pass"


def test_build_acceptance_pack_rejects_seed_comparison_hash_mismatch(tmp_path):
    seed_path = tmp_path / "seed_compare.json"
    seed_path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.v1_seed_comparison",
                "status": "passed",
                "run_count": 2,
                "matching": {
                    "operation_plan": True,
                    "placements": True,
                },
                "runs": [
                    {
                        "run_index": 1,
                        "placement_hash": "sha256:placement",
                        "operation_plan_hash": "sha256:plan-a",
                    },
                    {
                        "run_index": 2,
                        "placement_hash": "sha256:placement",
                        "operation_plan_hash": "sha256:plan-b",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(seed_comparison_path=seed_path)

    g7 = next(gate for gate in pack["gates"] if gate["gate"] == "G7 Reproducibility")
    assert g7["status"] == "not_passed"
    assert g7["gap"] == "seed comparison evidence did not pass"


def test_build_acceptance_pack_rejects_retrieval_evidence_without_asset_results(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    seed_path = tmp_path / "seed_compare.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    retrieval_path.write_text("[]", encoding="utf-8")
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_seed_comparison_passed(seed_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        seed_comparison_path=seed_path,
        live_execution=True,
    )

    g3 = next(gate for gate in pack["gates"] if gate["gate"] == "G3 Retrieval")
    assert g3["status"] == "not_passed"
    assert g3["gap"] == "retrieval demo evidence did not include visual asset results"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_retrieval_evidence_without_reasons(
    tmp_path,
):
    retrieval_path = tmp_path / "retrieval.json"
    retrieval_path.write_text('[{"asset_path":"/Game/Props/SM_Chair"}]', encoding="utf-8")

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        retrieval_demo_path=retrieval_path,
    )

    g3 = next(gate for gate in pack["gates"] if gate["gate"] == "G3 Retrieval")
    assert g3["status"] == "not_passed"
    assert g3["gap"] == "retrieval demo evidence did not include visual asset results"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_retrieval_evidence_without_visual_signal(
    tmp_path,
):
    retrieval_path = tmp_path / "retrieval.json"
    retrieval_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_Chair",
                    "reason": "text signal matched chair, prop",
                    "score_breakdown": {
                        "manual": [],
                        "visual": [],
                        "text": ["chair", "prop"],
                    },
                    "thumbnail_path": "thumbs/chair.png",
                    "bounds": {"x": 80, "y": 80, "z": 120},
                }
            ]
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        retrieval_demo_path=retrieval_path,
    )

    g3 = next(gate for gate in pack["gates"] if gate["gate"] == "G3 Retrieval")
    assert g3["status"] == "not_passed"
    assert g3["gap"] == "retrieval demo evidence did not include visual asset results"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_retrieval_evidence_without_thumbnail_or_bounds(
    tmp_path,
):
    retrieval_path = tmp_path / "retrieval.json"
    retrieval_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_Chair",
                    "reason": "visual signal matched old, wooden, chair",
                    "score_breakdown": {
                        "manual": [],
                        "visual": ["old", "wooden", "chair"],
                        "text": [],
                    },
                }
            ]
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        retrieval_demo_path=retrieval_path,
    )

    g3 = next(gate for gate in pack["gates"] if gate["gate"] == "G3 Retrieval")
    assert g3["status"] == "not_passed"
    assert g3["gap"] == "retrieval demo evidence did not include visual asset results"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_retrieval_evidence_with_missing_thumbnail_file(
    tmp_path,
):
    retrieval_path = tmp_path / "retrieval.json"
    retrieval_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_Chair",
                    "reason": "visual signal matched old, wooden, chair",
                    "score_breakdown": {
                        "manual": [],
                        "visual": ["old", "wooden", "chair"],
                        "text": [],
                    },
                    "thumbnail_path": "thumbs/missing-chair.png",
                    "bounds": {"x": 80, "y": 80, "z": 120},
                }
            ]
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        retrieval_demo_path=retrieval_path,
    )

    g3 = next(gate for gate in pack["gates"] if gate["gate"] == "G3 Retrieval")
    assert g3["status"] == "not_passed"
    assert g3["gap"] == "retrieval demo evidence did not include visual asset results"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_retrieval_evidence_with_invalid_bounds(
    tmp_path,
):
    retrieval_path = tmp_path / "retrieval.json"
    thumbnail_path = tmp_path / "thumbs" / "chair.png"
    thumbnail_path.parent.mkdir()
    thumbnail_path.write_bytes(b"png")
    retrieval_path.write_text(
        json.dumps(
            [
                {
                    "asset_path": "/Game/Props/SM_Chair",
                    "reason": "visual signal matched old, wooden, chair",
                    "score_breakdown": {
                        "manual": [],
                        "visual": ["old", "wooden", "chair"],
                        "text": [],
                    },
                    "thumbnail_path": "thumbs/chair.png",
                    "bounds": {"x": 80, "y": "wide", "z": 120},
                }
            ]
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        retrieval_demo_path=retrieval_path,
    )

    g3 = next(gate for gate in pack["gates"] if gate["gate"] == "G3 Retrieval")
    assert g3["status"] == "not_passed"
    assert g3["gap"] == "retrieval demo evidence did not include visual asset results"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_kb_evidence_without_technique_cards(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.json"
    screenshot_path = tmp_path / "screenshots" / "shot-001.png"
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    retrieval_path = tmp_path / "retrieval.json"
    kb_path = tmp_path / "kb.json"
    seed_path = tmp_path / "seed_compare.json"
    screenshot_path.parent.mkdir()
    blocker_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-live",
                "mode": "execute",
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    screenshot_path.write_bytes(b"png")
    write_structured_blocker_report(blocker_path)
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"title":"Ink technique"}]', encoding="utf-8")
    write_seed_comparison_passed(seed_path)

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        manifest_path=manifest_path,
        screenshot_paths=[screenshot_path],
        blocker_report_paths=[blocker_path],
        retrieval_demo_path=retrieval_path,
        kb_query_path=kb_path,
        seed_comparison_path=seed_path,
        live_execution=True,
    )

    g4 = next(gate for gate in pack["gates"] if gate["gate"] == "G4 Knowledge")
    assert g4["status"] == "not_passed"
    assert g4["gap"] == "KB query evidence did not include technique cards"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_requires_plan_with_technique_provenance_for_g4(
    tmp_path,
):
    kb_path = tmp_path / "kb.json"
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        kb_query_path=kb_path,
    )

    g4 = next(gate for gate in pack["gates"] if gate["gate"] == "G4 Knowledge")
    assert g4["status"] == "missing"
    assert g4["gap"] == "plan technique provenance evidence is required"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_bare_technique_ref_plan_for_g4(
    tmp_path,
):
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    plan_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.ink_burst@tutorial_03#00:12:40"],
            }
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        kb_query_path=kb_path,
        plan_path=plan_path,
    )

    g4 = next(gate for gate in pack["gates"] if gate["gate"] == "G4 Knowledge")
    assert g4["status"] == "not_passed"
    assert g4["gap"] == "plan technique provenance evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_plan_provenance_unmatched_to_kb_card(
    tmp_path,
):
    kb_path = tmp_path / "kb.json"
    plan_path = tmp_path / "plan.json"
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    plan_path.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["fx.spark@tutorial_04#00:01:00"],
                "skill_packs": [
                    {
                        "card_id": "tutorial/spark",
                        "technique_ref": "fx.spark@tutorial_04#00:01:00",
                        "provenance": {
                            "kind": "study.technique_card",
                            "card_id": "tutorial/spark",
                            "source": {
                                "path": "tutorials/spark.mp4",
                                "time_range": "00:01:00-00:02:00",
                            },
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        kb_query_path=kb_path,
        plan_path=plan_path,
    )

    g4 = next(gate for gate in pack["gates"] if gate["gate"] == "G4 Knowledge")
    assert g4["status"] == "not_passed"
    assert g4["gap"] == "plan technique provenance did not match KB query evidence"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_failed_pytest_quality_evidence():
    pack = build_acceptance_pack(
        pytest_result="109 passed, 1 failed",
        coverage_result="TOTAL 94%",
    )

    g6 = next(gate for gate in pack["gates"] if gate["gate"] == "G6 Quality")
    assert g6["status"] == "not_passed"
    assert g6["gap"] == "pytest evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_coverage_below_threshold():
    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 79%",
    )

    g6 = next(gate for gate in pack["gates"] if gate["gate"] == "G6 Quality")
    assert g6["status"] == "not_passed"
    assert g6["gap"] == "coverage evidence is below 80%"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_requires_safety_checklist_for_g6():
    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
    )

    g6 = next(gate for gate in pack["gates"] if gate["gate"] == "G6 Quality")
    assert g6["status"] == "missing"
    assert g6["gap"] == "safety checklist evidence is required"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_failed_safety_checklist_for_g6(tmp_path):
    safety_checklist_path = tmp_path / "safety_checklist.json"
    safety_checklist_path.write_text(
        json.dumps(
            {
                "evidence_type": "amara_local.v1_safety_checklist",
                "status": "failed",
                "checks": {
                    "write_scope_assertions": True,
                    "protected_asset_guard": True,
                    "dry_run_default": True,
                    "local_embedding_default": True,
                    "no_hardcoded_secrets": False,
                    "local_mode_no_external_egress": True,
                },
            }
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        safety_checklist_path=safety_checklist_path,
    )

    g6 = next(gate for gate in pack["gates"] if gate["gate"] == "G6 Quality")
    assert g6["status"] == "not_passed"
    assert g6["gap"] == "safety checklist evidence did not pass"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_blocker_report_without_failure_context(tmp_path):
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    blocker_path.parent.mkdir()
    blocker_path.write_text("# Blocker\n\nall good", encoding="utf-8")

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        blocker_report_paths=[blocker_path],
    )

    g8 = next(gate for gate in pack["gates"] if gate["gate"] == "G8 Resilience")
    assert g8["status"] == "not_passed"
    assert g8["gap"] == "blocker report evidence did not describe failure handling"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_blocker_report_without_tool_context(tmp_path):
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    blocker_path.parent.mkdir()
    blocker_path.write_text("# Blocker\n\nconnection reset", encoding="utf-8")

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        blocker_report_paths=[blocker_path],
    )

    g8 = next(gate for gate in pack["gates"] if gate["gate"] == "G8 Resilience")
    assert g8["status"] == "not_passed"
    assert g8["gap"] == "blocker report evidence did not describe failure handling"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_build_acceptance_pack_rejects_blocker_report_without_argument_context(
    tmp_path,
):
    blocker_path = tmp_path / "blockers" / "trace-failure.md"
    blocker_path.parent.mkdir()
    blocker_path.write_text(
        "\n".join(
            [
                "# Blocker",
                "",
                "Tool: toolset_registry.toolsets.core.asset.AssetTools.create_folder",
                "Error: connection reset",
            ]
        ),
        encoding="utf-8",
    )

    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
        blocker_report_paths=[blocker_path],
    )

    g8 = next(gate for gate in pack["gates"] if gate["gate"] == "G8 Resilience")
    assert g8["status"] == "not_passed"
    assert g8["gap"] == "blocker report evidence did not describe failure handling"
    assert pack["summary"]["overall_status"] == "not_ready"


def test_write_acceptance_pack_outputs_markdown(tmp_path):
    output_path = tmp_path / "V1-acceptance-pack.md"
    pack = build_acceptance_pack(
        pytest_result="110 passed",
        coverage_result="TOTAL 94%",
    )

    written = write_acceptance_pack(pack, output_path)

    assert written == output_path
    markdown = output_path.read_text(encoding="utf-8")
    assert "# amara_local V1 Acceptance Pack" in markdown
    assert "| G5 End-to-end | not_passed |" in markdown


def test_discover_acceptance_evidence_finds_v1_live_outputs(tmp_path):
    output_root = tmp_path / "amara-live-g5"
    trace_root = output_root / "live-g5-exec-20260606"
    screenshot_path = trace_root / "screenshots" / "shot-001.png"
    manifest_path = trace_root / "manifest.json"
    blocker_path = output_root / "blockers" / "blocker-missing-tool-20260606.md"
    retrieval_path = output_root / "retrieval_demo_live_g5_20260606.json"
    kb_path = output_root / "kb_query_live_g5_20260606.json"
    plan_path = trace_root / "plan.json"
    dry_run_report_path = output_root / "dry-run-20260606" / "report.json"
    seed_path = output_root / "seed_compare_live_g5_20260606.json"
    safety_checklist_path = output_root / "safety_checklist_live_g5_20260606.json"
    screenshot_path.parent.mkdir(parents=True)
    blocker_path.parent.mkdir(parents=True)
    dry_run_report_path.parent.mkdir(parents=True)
    screenshot_path.write_bytes(b"png")
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-g5-exec-20260606",
                "mode": "execute",
                "plan_path": str(plan_path),
                "screenshots": [str(screenshot_path)],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    blocker_path.write_text("# Blocker\n", encoding="utf-8")
    write_retrieval_result(retrieval_path)
    kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_plan_with_technique_provenance(plan_path)
    write_dry_run_report(dry_run_report_path, plan_path)
    write_seed_comparison_passed(seed_path)
    write_safety_checklist_passed(safety_checklist_path)

    discovered = discover_acceptance_evidence(output_root)

    assert discovered == {
        "manifest_path": manifest_path,
        "screenshot_paths": [screenshot_path],
        "blocker_report_paths": [blocker_path],
        "retrieval_demo_path": retrieval_path,
        "kb_query_path": kb_path,
        "plan_path": plan_path,
        "dry_run_report_path": dry_run_report_path,
        "seed_comparison_path": seed_path,
        "safety_checklist_path": safety_checklist_path,
    }


def test_discover_acceptance_evidence_prefers_valid_gate_json_outputs(tmp_path):
    output_root = tmp_path / "amara-live-g5"
    invalid_retrieval_path = output_root / "00_retrieval_demo_stale.json"
    invalid_kb_path = output_root / "00_kb_query_stale.json"
    invalid_seed_path = output_root / "00_seed_compare_stale.json"
    invalid_safety_path = output_root / "00_safety_checklist_stale.json"
    bare_seed_path = output_root / "50_seed_compare_bare.json"
    valid_retrieval_path = output_root / "99_retrieval_demo_live.json"
    valid_kb_path = output_root / "99_kb_query_live.json"
    valid_seed_path = output_root / "99_seed_compare_live.json"
    valid_safety_path = output_root / "99_safety_checklist_live.json"
    output_root.mkdir()
    invalid_retrieval_path.write_text("[]", encoding="utf-8")
    invalid_kb_path.write_text('[{"title":"Ink technique"}]', encoding="utf-8")
    invalid_seed_path.write_text('{"status":"failed"}', encoding="utf-8")
    invalid_safety_path.write_text('{"status":"failed"}', encoding="utf-8")
    bare_seed_path.write_text('{"status":"passed"}', encoding="utf-8")
    write_retrieval_result(valid_retrieval_path)
    valid_kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")
    write_seed_comparison_passed(valid_seed_path)
    write_safety_checklist_passed(valid_safety_path)

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["retrieval_demo_path"] == valid_retrieval_path
    assert discovered["kb_query_path"] == valid_kb_path
    assert discovered["seed_comparison_path"] == valid_seed_path
    assert discovered["safety_checklist_path"] == valid_safety_path


def test_discover_acceptance_evidence_pairs_kb_query_with_plan_provenance(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    stale_kb_path = output_root / "00_kb_query_stale.json"
    plan_path = output_root / "01_plan_with_technique_provenance.json"
    matching_kb_path = output_root / "99_kb_query_live.json"
    output_root.mkdir()
    stale_kb_path.write_text('[{"card_id":"tutorial/old"}]', encoding="utf-8")
    write_plan_with_technique_provenance(
        plan_path,
        card_id="tutorial/ink",
        technique_ref="fx.ink_burst@tutorial_03#00:12:40",
    )
    matching_kb_path.write_text('[{"card_id":"tutorial/ink"}]', encoding="utf-8")

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["kb_query_path"] == matching_kb_path
    assert discovered["plan_path"] == plan_path


def test_discover_acceptance_evidence_prefers_execute_manifest_with_existing_screenshots(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    stale_manifest = output_root / "00-stale-exec" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    stale_manifest.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    stale_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-stale-exec",
                "mode": "execute",
                "screenshots": ["screenshots/missing.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_screenshot.write_bytes(b"png")
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "mode": "execute",
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_ignores_external_manifest_screenshots(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    external_manifest = output_root / "00-external-exec" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    external_screenshot_a = tmp_path / "external" / "shot-a.png"
    external_screenshot_b = tmp_path / "external" / "shot-b.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    external_manifest.parent.mkdir(parents=True)
    external_screenshot_a.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    external_screenshot_a.write_bytes(b"png")
    external_screenshot_b.write_bytes(b"png")
    external_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-external-exec",
                "mode": "execute",
                "screenshots": [
                    str(external_screenshot_a),
                    str(external_screenshot_b),
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_screenshot.write_bytes(b"png")
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "mode": "execute",
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_prefers_manifest_with_valid_identity(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    invalid_manifest = output_root / "00-invalid-exec" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    invalid_screenshot = invalid_manifest.parent / "screenshots" / "shot-001.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    invalid_screenshot.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    invalid_screenshot.write_bytes(b"png")
    live_screenshot.write_bytes(b"png")
    invalid_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-invalid-exec",
                "shot_id": "",
                "mode": "execute",
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_prefers_manifest_with_existing_plan_path(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    invalid_manifest = output_root / "00-missing-plan-exec" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    missing_plan_path = invalid_manifest.parent / "missing-plan.json"
    live_plan_path = live_manifest.parent / "plan.json"
    invalid_screenshot_a = invalid_manifest.parent / "screenshots" / "shot-a.png"
    invalid_screenshot_b = invalid_manifest.parent / "screenshots" / "shot-b.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    invalid_screenshot_a.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    invalid_screenshot_a.write_bytes(b"png")
    invalid_screenshot_b.write_bytes(b"png")
    live_screenshot.write_bytes(b"png")
    write_plan_with_technique_provenance(live_plan_path)
    invalid_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-missing-plan-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(missing_plan_path),
                "screenshots": [
                    "screenshots/shot-a.png",
                    "screenshots/shot-b.png",
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(live_plan_path),
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_prefers_manifest_with_trace_local_plan_path(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    invalid_manifest = output_root / "00-external-plan-exec" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    external_plan_path = output_root / "external" / "plan.json"
    live_plan_path = live_manifest.parent / "plan.json"
    invalid_screenshot_a = invalid_manifest.parent / "screenshots" / "shot-a.png"
    invalid_screenshot_b = invalid_manifest.parent / "screenshots" / "shot-b.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    invalid_screenshot_a.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    external_plan_path.parent.mkdir(parents=True)
    invalid_screenshot_a.write_bytes(b"png")
    invalid_screenshot_b.write_bytes(b"png")
    live_screenshot.write_bytes(b"png")
    write_plan_with_technique_provenance(external_plan_path)
    write_plan_with_technique_provenance(live_plan_path)
    invalid_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-external-plan-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(external_plan_path),
                "screenshots": [
                    "screenshots/shot-a.png",
                    "screenshots/shot-b.png",
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(live_plan_path),
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_prefers_manifest_with_valid_tool_calls(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    invalid_manifest = output_root / "00-malformed-tool-calls" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    invalid_screenshot_a = invalid_manifest.parent / "screenshots" / "shot-a.png"
    invalid_screenshot_b = invalid_manifest.parent / "screenshots" / "shot-b.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    invalid_plan_path = invalid_manifest.parent / "plan.json"
    live_plan_path = live_manifest.parent / "plan.json"
    invalid_screenshot_a.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    invalid_screenshot_a.write_bytes(b"png")
    invalid_screenshot_b.write_bytes(b"png")
    live_screenshot.write_bytes(b"png")
    write_plan_with_technique_provenance(invalid_plan_path)
    write_plan_with_technique_provenance(live_plan_path)
    invalid_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-malformed-tool-calls",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(invalid_plan_path),
                "tool_calls": "create_folder",
                "screenshots": [
                    "screenshots/shot-a.png",
                    "screenshots/shot-b.png",
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(live_plan_path),
                "tool_calls": [],
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_prefers_manifest_with_valid_rollback(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    invalid_manifest = output_root / "00-malformed-rollback" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    invalid_screenshot_a = invalid_manifest.parent / "screenshots" / "shot-a.png"
    invalid_screenshot_b = invalid_manifest.parent / "screenshots" / "shot-b.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    invalid_plan_path = invalid_manifest.parent / "plan.json"
    live_plan_path = live_manifest.parent / "plan.json"
    invalid_screenshot_a.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    invalid_screenshot_a.write_bytes(b"png")
    invalid_screenshot_b.write_bytes(b"png")
    live_screenshot.write_bytes(b"png")
    write_plan_with_technique_provenance(invalid_plan_path)
    write_plan_with_technique_provenance(live_plan_path)
    invalid_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-malformed-rollback",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(invalid_plan_path),
                "tool_calls": [],
                "rollback": "rollback.json",
                "screenshots": [
                    "screenshots/shot-a.png",
                    "screenshots/shot-b.png",
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(live_plan_path),
                "tool_calls": [],
                "rollback": {},
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_prefers_manifest_with_valid_human_review(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    invalid_manifest = output_root / "00-malformed-human-review" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    invalid_screenshot_a = invalid_manifest.parent / "screenshots" / "shot-a.png"
    invalid_screenshot_b = invalid_manifest.parent / "screenshots" / "shot-b.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    invalid_plan_path = invalid_manifest.parent / "plan.json"
    live_plan_path = live_manifest.parent / "plan.json"
    invalid_screenshot_a.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    invalid_screenshot_a.write_bytes(b"png")
    invalid_screenshot_b.write_bytes(b"png")
    live_screenshot.write_bytes(b"png")
    write_plan_with_technique_provenance(invalid_plan_path)
    write_plan_with_technique_provenance(live_plan_path)
    invalid_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-malformed-human-review",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(invalid_plan_path),
                "tool_calls": [],
                "rollback": {},
                "human_review": "escape_hatch_control",
                "screenshots": [
                    "screenshots/shot-a.png",
                    "screenshots/shot-b.png",
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "shot_id": "SHOT_AI_INK_IMPACT_001",
                "mode": "execute",
                "plan_path": str(live_plan_path),
                "tool_calls": [],
                "rollback": {},
                "human_review": ["escape_hatch_control"],
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_prefers_unblocked_execute_manifest(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    blocked_manifest = output_root / "00-blocked-exec" / "manifest.json"
    live_manifest = output_root / "99-live-exec" / "manifest.json"
    blocked_screenshot = blocked_manifest.parent / "screenshots" / "shot-001.png"
    live_screenshot = live_manifest.parent / "screenshots" / "shot-001.png"
    blocked_screenshot.parent.mkdir(parents=True)
    live_screenshot.parent.mkdir(parents=True)
    blocked_screenshot.write_bytes(b"png")
    live_screenshot.write_bytes(b"png")
    blocked_manifest.write_text(
        json.dumps(
            {
                "trace_id": "00-blocked-exec",
                "mode": "execute",
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": ["connection reset"],
            }
        ),
        encoding="utf-8",
    )
    live_manifest.write_text(
        json.dumps(
            {
                "trace_id": "99-live-exec",
                "mode": "execute",
                "screenshots": ["screenshots/shot-001.png"],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["manifest_path"] == live_manifest
    assert discovered["screenshot_paths"] == [live_screenshot]


def test_discover_acceptance_evidence_falls_back_from_manifest_plan_without_provenance(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    manifest_path = output_root / "live-exec" / "manifest.json"
    invalid_plan = output_root / "live-exec" / "plan.json"
    valid_plan = output_root / "plan_with_technique_provenance.json"
    screenshot_path = output_root / "live-exec" / "screenshots" / "shot-001.png"
    screenshot_path.parent.mkdir(parents=True)
    screenshot_path.write_bytes(b"png")
    invalid_plan.write_text(
        json.dumps(
            {
                "plan_type": "amara_local.operation_plan",
                "technique_refs": ["project/58_Water_Attack/d8b00992a090"],
            }
        ),
        encoding="utf-8",
    )
    write_plan_with_technique_provenance(valid_plan)
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "live-exec",
                "mode": "execute",
                "plan_path": str(invalid_plan),
                "screenshots": [str(screenshot_path)],
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["plan_path"] == valid_plan


def test_discover_acceptance_evidence_skips_non_utf8_plan_json(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    invalid_plan = output_root / "00_plan_stdout.json"
    valid_plan = output_root / "99_plan_with_technique_provenance.json"
    output_root.mkdir()
    invalid_plan.write_bytes(
        '{"technique_refs":["project/raw"]}'.encode("utf-16")
    )
    write_plan_with_technique_provenance(valid_plan)

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["plan_path"] == valid_plan


def test_discover_acceptance_evidence_ignores_v2_backend_dry_run_report(
    tmp_path,
):
    output_root = tmp_path / "amara-live-g5"
    v2_report = output_root / "00-v2-g10" / "report.json"
    v1_report = output_root / "99-v1-dry-run" / "report.json"
    plan_path = output_root / "plan.json"
    v2_report.parent.mkdir(parents=True)
    v2_report.write_text(
        json.dumps(
            {
                "status": "dry_run",
                "execute": False,
                "planned_writes": [{"path": "/Game/AI_Drafts/Reports/SHOT"}],
                "operations": [{"kind": "ensure_folder"}],
                "manifest": {"mode": "dry_run"},
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "ensure_folder",
                            "tool": "AssetTools.create_folder",
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    write_dry_run_report(v1_report, plan_path)

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["dry_run_report_path"] == v1_report


def test_discover_acceptance_evidence_accepts_simple_vp_backend_preview_report(
    tmp_path,
):
    output_root = tmp_path / "amara-simple-vp"
    report_path = output_root / "trace-simple-vp" / "report.json"
    manifest_path = output_root / "trace-simple-vp" / "manifest.json"
    plan_path = output_root / "trace-simple-vp" / "plan.json"
    report_path.parent.mkdir(parents=True)
    write_plan_with_technique_provenance(plan_path)
    manifest_path.write_text(
        json.dumps(
            {
                "trace_id": "trace-simple-vp",
                "mode": "dry_run",
                "plan_path": str(plan_path),
                "writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    report_path.write_text(
        json.dumps(
            {
                "workflow": "amara_local.simple_virtual_production",
                "trace_id": "trace-simple-vp",
                "status": "dry_run",
                "execute": False,
                "plan_path": str(plan_path),
                "manifest_path": str(manifest_path),
                "planned_writes": [
                    {
                        "path": "/Game/AI_Drafts/Reports/SHOT",
                        "asserted_scope": True,
                    }
                ],
                "operations": [
                    {
                        "kind": "create_niagara_system",
                        "tool": (
                            "NiagaraToolsets.NiagaraToolset_System."
                            "CreateNiagaraSystem"
                        ),
                    }
                ],
                "tool_calls": [],
                "blockers": [],
                "manifest": {
                    "trace_id": "trace-simple-vp",
                    "mode": "dry_run",
                    "plan_path": str(plan_path),
                    "writes": [
                        {
                            "path": "/Game/AI_Drafts/Reports/SHOT",
                            "asserted_scope": True,
                        }
                    ],
                    "blockers": [],
                },
                "backend_preview": {
                    "backend_id": "official_ue58_mcp",
                    "mode": "dry_run_compile",
                    "calls": [
                        {
                            "kind": "create_niagara_system",
                            "tool": (
                                "NiagaraToolsets.NiagaraToolset_System."
                                "CreateNiagaraSystem"
                            ),
                            "safety_class": "asset_write",
                        }
                    ],
                },
            }
        ),
        encoding="utf-8",
    )

    discovered = discover_acceptance_evidence(output_root)

    assert discovered["dry_run_report_path"] == report_path
