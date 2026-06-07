import json

from study import cli


def test_acceptance_pack_cli_generates_sg_evidence_markdown(tmp_path, capsys):
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    (evidence_dir / "all_sources_summary.json").write_text(
        json.dumps(
            {
                "total_files": 3,
                "duplicates": 1,
                "by_kind": {"project_zip": 1, "pdf": 1, "video": 1},
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "all_sources_queue.json").write_text(
        json.dumps(
            [
                {"item_id": "zip1", "kind": "project_zip", "status": "pending"},
                {"item_id": "asset1", "kind": "asset", "status": "pending"},
            ]
        ),
        encoding="utf-8",
    )
    (evidence_dir / "houdini_duplicate_layout_report.json").write_text(
        json.dumps(
            {
                "status": "layout_size_match",
                "evidence_level": "relative_path_ext_size",
                "left_count": 2,
                "right_count": 2,
                "common_count": 2,
                "left_bytes": 1234,
                "right_bytes": 1234,
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "amara_local_integration_evidence.json").write_text(
        json.dumps(
            {
                "technique_query": {"results": [{"card_id": "project/Water/abc"}]},
                "asset_query": {"results": [{"asset_path": "/Game/Asteroid"}]},
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "amara_local_all_sources_asset_query.json").write_text(
        json.dumps(
            {
                "records_total": 198,
                "query": "fountain fbx",
                "results": [{"asset_path": "/Game/AI_Assets/fountain"}],
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "g_liquigen_azielarts_payload_query.json").write_text(
        json.dumps(
            {
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "project_graph": {
                            "metadata": {
                                "config_summary": {"entries_count": 191},
                                "map_references": [
                                    {"key": "EditorStartupMap", "value": "/Game/AzielArts_Material/Maps/Showcase.Showcase"}
                                ],
                            }
                        },
                    }
                ]
            }
        ),
        encoding="utf-8-sig",
    )
    (evidence_dir / "ark_pdf_text_layer_learning_evidence.json").write_text(
        json.dumps({"pdfs_learned": [{"card_id": "doc/C02/pdf"}]}),
        encoding="utf-8",
    )
    (evidence_dir / "ark_pdf_template_query_vat_houdini.json").write_text(
        json.dumps(
            {
                "results": [
                    {
                        "card_id": "doc/C02/pdf",
                        "tools": ["Houdini"],
                        "technique_tags": ["doc.lightweight", "doc.houdini", "fx.vertex_animation_texture"],
                        "maps_to_templates": ["houdini.vertex_animation_texture"],
                        "embedding_ref": "vec://study/local-hash/doc/C02/pdf",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "redefinefx_template_query_water_attack.json").write_text(
        json.dumps(
            {
                "results": [
                    {
                        "card_id": "project/Water/abc",
                        "maps_to_templates": ["niagara.water_attack"],
                        "embedding_ref": "vec://study/local-hash/project/Water/abc",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "redefinefx_embedding_fallback_query.json").write_text(
        json.dumps(
            {
                "results": [
                    {
                        "card_id": "project/Water/abc",
                        "matched_fields": ["title", "embedding"],
                        "embedding_ref": "vec://study/local-hash/project/Water/abc",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "g_liquigen_template_query_material_lookdev.json").write_text(
        json.dumps(
            {
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "maps_to_templates": ["ue.material_lookdev", "ue.level_map_setup"],
                        "assets": ["Content/Materials/M_Water.uasset"],
                        "embedding_ref": "vec://study/local-hash/project/AzielArts_Material/be4b24c519e3",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "g_liquigen_azielarts_uproject_manifest.json").write_text(
        json.dumps(
            {
                "metadata": {
                    "plugins_enabled": ["PCG"],
                    "ue_assets_count": 12,
                    "ue_asset_type_summary": {"audio": 3, "blueprint": 1, "texture": 2},
                    "config_summary": {"entries_count": 4, "entries_truncated": False},
                    "map_references": [{"key": "EditorStartupMap", "value": "/Game/Maps/Startup.Startup"}],
                }
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "houdini_best_effort_inspection_evidence.json").write_text(
        json.dumps(
            {
                "files_discovered": 5,
                "files_sampled": 2,
                "inspections": [
                    {
                        "status": "blocked",
                        "hython_available": False,
                        "hython_status": "unavailable",
                        "trusted_node_graph_available": False,
                        "best_effort_confidence": "low",
                        "inspection_confidence": "low",
                        "best_effort_strings_count": 42,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    all_sources_archive_reports = evidence_dir / "all_sources_archive_reports"
    all_sources_archive_reports.mkdir()
    (all_sources_archive_reports / "summary.json").write_text(
        json.dumps(
            {
                "archives_total": 34,
                "archives_done": 22,
                "archives_blocked": 12,
                "cards_written": 7,
                "assets_cataloged": 198,
            }
        ),
        encoding="utf-8",
    )
    moon_archive_reports = evidence_dir / "moon_archive_reports"
    moon_archive_reports.mkdir()
    (moon_archive_reports / "summary.json").write_text(
        json.dumps(
            {
                "archives_total": 11,
                "archives_done": 8,
                "archives_blocked": 3,
                "cards_written": 2,
                "assets_cataloged": 24,
            }
        ),
        encoding="utf-8",
    )
    ark_archive_reports = evidence_dir / "ark_archive_reports"
    ark_archive_reports.mkdir()
    (ark_archive_reports / "summary.json").write_text(
        json.dumps(
            {
                "archives_total": 13,
                "archives_done": 4,
                "archives_blocked": 9,
                "cards_written": 0,
                "assets_cataloged": 28,
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "g_liquigen_incremental_summary_first.json").write_text(
        json.dumps({"new_items": 2, "cards_written": 1, "archives_done": 1}),
        encoding="utf-8",
    )
    (evidence_dir / "g_liquigen_incremental_summary_second.json").write_text(
        json.dumps({"new_items": 0, "skipped_existing": 2}),
        encoding="utf-8",
    )
    (evidence_dir / "store_refresh_cards_summary.json").write_text(
        json.dumps({"cards_total": 3, "cards_refreshed": 2, "cards_skipped": 1}),
        encoding="utf-8",
    )
    (evidence_dir / "store_stats_summary.json").write_text(
        json.dumps(
            {
                "cards_total": 3,
                "asset_details_total": 2,
                "by_asset_detail_source": {"config": 1, "content": 1},
                "by_asset_detail_inferred_type": {"material": 1, "texture": 1},
                "by_embedding_ref_provider": {"local-hash": 2, "bge-m3": 1},
                "by_persisted_embedding_ref_provider": {"local-hash": 2},
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "typed_asset_details_query.json").write_text(
        json.dumps(
            {
                "query": "config niagara_system",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "asset_details_total": 2,
                        "asset_details_filtered_total": 1,
                        "asset_details_truncated": False,
                        "asset_details": [
                            {
                                "reference": "/Game/FX/NS_ConfigSplash.NS_ConfigSplash",
                                "source": "config",
                                "inferred_type": "niagara_system",
                                "key": "SystemMap",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    video_dir = tmp_path / "study" / "outputs" / "video"
    video_dir.mkdir(parents=True)
    (video_dir / "phase_v2_batch_process_mixed_summary.json").write_text(
        json.dumps(
            {
                "status": "partial",
                "jobs_total": 2,
                "jobs_selected": 2,
                "status_counts": {"blocked": 1, "done": 1},
                "cost": {"video_minutes": 0.334, "ocr_entries": 1, "vlm_calls": 0},
            }
        ),
        encoding="utf-8",
    )
    (video_dir / "VIDEO-V2-batch-acceptance-pack.md").write_text(
        "\n".join(
                [
                    "# Video Phase V2 Batch Acceptance Pack",
                    "",
                    "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                    "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                    "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                    "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                    "| `BVSG5` | `pass` | status_counts={\"blocked\": 1, \"done\": 1} |",
                    "| `BVSG6` | `pass` | blocked jobs with blocker files=1/1 |",
                    "| `BVSG7` | `pass` | vlm_calls=0 |",
                ]
            ),
            encoding="utf-8",
    )
    audit = tmp_path / "study" / "outputs" / "STUDY-audit.json"
    audit.write_text(
        json.dumps(
            {
                "status": "pass",
                "checks": [
                    {
                        "name": "blocker_reports_complete",
                        "status": "pass",
                        "detail": "2 blocker report(s) include source, kind, content_hash, and reason.",
                    },
                    {
                        "name": "all_sources_queue_lightweight_scope",
                        "status": "pass",
                        "detail": "All-source lightweight queue excludes heavy media: 2 item(s); kinds: asset=1, project_zip=1.",
                    },
                    {
                        "name": "all_sources_queue_integrity",
                        "status": "pass",
                        "detail": "All-source lightweight queue items are well-formed: 2 item(s); unique item_id=2; kinds: asset=1, project_zip=1.",
                    },
                    {
                        "name": "all_sources_queue_summary_consistent",
                        "status": "pass",
                        "detail": "All-source queue is consistent with inventory summary: queue_items=2/3; queue kinds: asset=1, project_zip=1.",
                    },
                    {
                        "name": "expected_evidence_present",
                        "status": "pass",
                        "detail": "26 expected evidence artifact(s) are present and valid for their file types.",
                    },
                        {
                            "name": "sensitive_evidence_redacted",
                            "status": "pass",
                            "detail": "7 JSON evidence file(s) checked for sensitive value redaction.",
                        },
                        {
                            "name": "incremental_summary_pair_consistent",
                            "status": "pass",
                            "detail": "Incremental summary pair is consistent: first new_items=2, second skipped_existing=2.",
                        },
                        {
                            "name": "store_refresh_summary_consistent",
                            "status": "pass",
                            "detail": "Store refresh summary is consistent: refreshed=2/3, skipped=1, pruned=0.",
                        },
                        {
                            "name": "store_stats_observability_payload",
                            "status": "pass",
                            "detail": "Store stats artifact is observable: 3 card(s), 2 asset detail(s), 2 embedding ref(s), 2 persisted embedding(s).",
                    },
                    {
                        "name": "typed_asset_query_payload_compact",
                        "status": "pass",
                        "detail": "Typed asset query artifact is compact: 1 result(s), 1 asset detail(s), no heavyweight result fields.",
                    },
                    {
                        "name": "video_v2_batch_summary_consistent",
                        "status": "pass",
                        "detail": "Video V2 batch summary is consistent: jobs selected 2/2; done=1; blocked=1; vlm_calls=0.",
                    },
                    {
                        "name": "video_v2_batch_acceptance_pack_complete",
                        "status": "pass",
                        "detail": "Video V2 batch acceptance pack is complete and matches summary: BVSG1-BVSG7 pass; vlm_calls=0.",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "study" / "outputs" / "STUDY-acceptance-pack.md"

    exit_code = cli.main(
        [
            "acceptance-pack",
            "--project-root",
            str(tmp_path),
            "--output",
            str(output),
            "--pytest-result",
            "1 passed",
            "--coverage-result",
            "1 passed, total coverage 88%",
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    markdown = output.read_text(encoding="utf-8")

    assert exit_code == 0
    assert printed["output"] == str(output)
    assert printed["sg_statuses"]["SG3"] == "deferred"
    assert printed["sg_statuses"]["SG5"] == "not_yet_satisfied"
    assert "3 files; 1 duplicates" in markdown
    assert "all_sources_queue.json`: 2 lightweight item(s); kinds: asset=1, project_zip=1." in markdown
    assert "Queue lightweight scope: All-source lightweight queue excludes heavy media: 2 item(s); kinds: asset=1, project_zip=1." in markdown
    assert "Queue integrity: All-source lightweight queue items are well-formed: 2 item(s); unique item_id=2; kinds: asset=1, project_zip=1." in markdown
    assert "Queue summary consistency: All-source queue is consistent with inventory summary: queue_items=2/3; queue kinds: asset=1, project_zip=1." in markdown
    assert (
        "houdini_duplicate_layout_report.json`: status=layout_size_match; evidence=relative_path_ext_size; "
        "left/right/common=2/2/2; bytes=1234/1234."
    ) in markdown
    assert "`python -m pytest -q`: 1 passed" in markdown
    assert "coverage command: 1 passed, total coverage 88%" in markdown
    assert "project/Water/abc" in markdown
    assert "payload query hit: `project/AzielArts_Material/be4b24c519e3`" in markdown
    assert "payload config entries: 191" in markdown
    assert "Local embedding fallback query hit: `project/Water/abc`; matched fields: `title`, `embedding`" in markdown
    assert "All-source lightweight archives: 22/34 done; 12 blocked; 7 cards; 198 assets." in markdown
    assert "Moon lightweight archives: 8/11 done; 3 blocked; 2 cards; 24 assets." in markdown
    assert "Ark lightweight archives: 4/13 done; 9 blocked; 0 cards; 28 assets." in markdown
    assert "Derived card refresh: refreshed=2/3, skipped=1" in markdown
    assert "Refresh summary consistency: Store refresh summary is consistent: refreshed=2/3, skipped=1, pruned=0." in markdown
    assert "UE config entries: 4" in markdown
    assert "UE asset type summary: audio=3, blueprint=1, texture=2" in markdown
    assert (
        "Houdini best-effort inspection: discovered=5, sampled=2, first_status=blocked, "
        "hython=unavailable, trusted_graph=False, best_effort_confidence=low, strings=42"
    ) in markdown
    assert "map references: 1" in markdown
    assert "SG3 Transcription" in markdown
    assert "Status: deferred by user instruction." in markdown
    assert "Template candidate query hit: `project/Water/abc` -> `niagara.water_attack`" in markdown
    assert "Document template candidate query hit: `doc/C02/pdf` -> `houdini.vertex_animation_texture`; tools: `Houdini`" in markdown
    assert "UE template candidate query hit: `project/AzielArts_Material/be4b24c519e3` -> `ue.material_lookdev`, `ue.level_map_setup`; payload assets: 1" in markdown
    assert (
        "Store typed asset details: total=2; sources: config=1, content=1; "
        "inferred types: material=1, texture=1."
    ) in markdown
    assert "Embedding provider coverage: refs: bge-m3=1, local-hash=2; persisted: local-hash=2." in markdown
    assert "Local embedding refs: `vec://study/local-hash/project/Water/abc`, `vec://study/local-hash/doc/C02/pdf`, `vec://study/local-hash/project/AzielArts_Material/be4b24c519e3`" in markdown
    assert "Sensitive evidence redaction: 7 JSON evidence file(s) checked" in markdown
    assert "Expected evidence health: 26 expected evidence artifact(s) are present and valid for their file types." in markdown
    assert "Queue lightweight scope: All-source lightweight queue excludes heavy media: 2 item(s)" in markdown
    assert "Queue integrity: All-source lightweight queue items are well-formed: 2 item(s)" in markdown
    assert "Queue summary consistency: All-source queue is consistent with inventory summary: queue_items=2/3" in markdown
    assert "Store stats observability: Store stats artifact is observable: 3 card(s), 2 asset detail(s)" in markdown
    assert "Typed asset query compactness: Typed asset query artifact is compact: 1 result(s), 1 asset detail(s)" in markdown
    assert "Combined asset catalog query: 198 records; `fountain fbx` -> `/Game/AI_Assets/fountain`." in markdown
    assert (
        "Typed asset payload query: `config niagara_system` -> "
        "`project/AzielArts_Material/be4b24c519e3`; asset details returned 1/1 filtered from 2; "
        "first detail: `SystemMap` config/niagara_system `/Game/FX/NS_ConfigSplash.NS_ConfigSplash`; "
        "truncated: false."
    ) in markdown
    assert "## Video Phase V2 Batch Evidence" in markdown
    assert "Incremental pair consistency: Incremental summary pair is consistent: first new_items=2, second skipped_existing=2." in markdown
    assert "Batch status: partial; jobs selected: 2/2; counts: blocked=1, done=1." in markdown
    assert "Video batch consistency: Video V2 batch summary is consistent: jobs selected 2/2; done=1; blocked=1; vlm_calls=0." in markdown
    assert "BVSG pack audit: Video V2 batch acceptance pack is complete and matches summary: BVSG1-BVSG7 pass; vlm_calls=0." in markdown
    assert "Batch cost: video_minutes=0.334, ocr_entries=1, vlm_calls=0." in markdown
    assert "BVSG pack: BVSG1=pass; BVSG2=pass; BVSG3=pass; BVSG4=pass; BVSG5=pass; BVSG6=pass; BVSG7=pass." in markdown
    assert "not a final SG1-SG9 pass" in markdown


def test_acceptance_pack_reports_missing_and_empty_evidence_without_crashing(tmp_path, capsys):
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    (evidence_dir / "all_sources_summary.json").write_text("", encoding="utf-8")
    audit = tmp_path / "study" / "outputs" / "STUDY-audit.json"
    audit.parent.mkdir(parents=True, exist_ok=True)
    audit.write_text(json.dumps({"status": "pass", "checks": []}), encoding="utf-8")
    output = tmp_path / "study" / "outputs" / "STUDY-acceptance-pack.md"

    exit_code = cli.main(
        [
            "acceptance-pack",
            "--project-root",
            str(tmp_path),
            "--output",
            str(output),
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    markdown = output.read_text(encoding="utf-8")

    assert exit_code == 0
    assert any("empty: all_sources_summary.json" in issue for issue in printed["evidence_issues"])
    assert any("missing: all_sources_queue.json" in issue for issue in printed["evidence_issues"])
    assert any("missing: amara_local_integration_evidence.json" in issue for issue in printed["evidence_issues"])
    assert "## Evidence Health" in markdown
    assert "- `empty`: `all_sources_summary.json`" in markdown
    assert "- `missing`: `all_sources_queue.json`" in markdown
    assert "- `missing`: `amara_local_integration_evidence.json`" in markdown
