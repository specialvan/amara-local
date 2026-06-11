import json

from study import cli
from study.quality.acceptance_pack import _load_evidence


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
    (evidence_dir / "asteroids_asset_catalog.json").write_text(json.dumps([]), encoding="utf-8")
    (evidence_dir / "all_sources_asset_catalog.json").write_text(json.dumps([]), encoding="utf-8")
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
                    "ue_asset_content_source_summary": {"plugin": 2, "project": 10},
                    "ue_asset_plugin_name_summary": {"FXTools": 2},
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
                "by_asset_detail_content_source": {"project": 1},
                "by_asset_detail_plugin_name": {},
                "by_asset_detail_inferred_type": {"material": 1, "texture": 1},
                "script_reference_details_total": 1,
                "cards_with_script_reference_details": 1,
                "by_script_reference_source": {"config": 1},
                "by_script_reference_module": {"WorldPartitionEditor": 1},
                "by_script_reference_domain": {},
                "by_embedding_ref_provider": {"local-hash": 2, "bge-m3": 1},
                "by_persisted_embedding_ref_provider": {"local-hash": 2},
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "typed_asset_details_query.json").write_text(
        json.dumps(
            {
                "query": "texture content",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "asset_details_total": 2,
                        "asset_details_filtered_total": 1,
                        "asset_details_truncated": False,
                        "asset_details": [
                            {
                                "reference": "Content/Textures/T_Ripple.uasset",
                                "source": "content",
                                "content_source": "project",
                                "inferred_type": "texture",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "g_liquigen_script_reference_details_query.json").write_text(
        json.dumps(
            {
                "query": "WorldPartitionEditor",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "matched_fields": ["script_reference_details"],
                        "script_reference_details": [
                            {
                                "reference": "/Script/WorldPartitionEditor.WorldPartitionEditorSettings",
                                "source": "config",
                                "module": "WorldPartitionEditor",
                                "symbol": "WorldPartitionEditorSettings",
                                "file": "Config/DefaultEditor.ini",
                                "section": "/Script/WorldPartitionEditor.WorldPartitionEditorSettings",
                                "context": "section",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (evidence_dir / "plugin_asset_details_query_fixture.json").write_text(
        json.dumps(
            {
                "query": "plugin fixture",
                "results": [
                    {
                        "card_id": "project/PluginContent/fixture",
                        "asset_details_total": 2,
                        "asset_details_filtered_total": 1,
                        "asset_details_truncated": False,
                        "asset_details": [
                            {
                                "reference": "Plugins/FXTools/Content/FX/NS_PluginSplash.uasset",
                                "source": "content",
                                "content_source": "plugin",
                                "plugin_name": "FXTools",
                                "inferred_type": "niagara_system",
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
                        "name": "all_sources_archive_summary_consistent",
                        "status": "pass",
                        "detail": "All-source archive summary is consistent: 22/34 done; 12 blocked; 7 cards; 198 assets; blocker reports=18.",
                    },
                    {
                        "name": "all_sources_archive_reports_rollup_consistent",
                        "status": "pass",
                        "detail": "All-source archive reports roll up to summary: reports=34; effective_done=22; effective_blocked=12; cards=7; assets=198; blocker refs=18.",
                    },
                    {
                        "name": "archive_blocker_reports_current",
                        "status": "pass",
                        "detail": "Archive blocker reports match current lightweight archive report directories: report_dirs=1; reports=34; blocker_files=18.",
                    },
                    {
                        "name": "combined_asset_catalog_query_consistent",
                        "status": "pass",
                        "detail": "Combined asset catalog query matches referenced catalogs: catalog_paths=2; unique_catalog_paths=2; deduped_records=198 path/hash record(s); results=1 path/hash/type record(s); query=fountain fbx.",
                        "evidence": [
                            "study/outputs/lightweight/amara_local_all_sources_asset_query.json",
                            "study/outputs/lightweight/asteroids_asset_catalog.json",
                            "study/outputs/lightweight/all_sources_asset_catalog.json",
                        ],
                    },
                    {
                        "name": "expected_evidence_present",
                        "status": "pass",
                        "detail": "27 expected evidence artifact(s) are present and valid for their file types.",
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
                        "detail": "Typed asset query artifact is compact: 1 result(s), 1 asset detail(s), 1 content-origin detail(s), no heavyweight result fields.",
                    },
                    {
                        "name": "typed_asset_query_matches_store_stats",
                        "status": "pass",
                        "detail": "Typed asset query matches store stats: total=2; filtered texture=1; returned=1; content origins: project=1.",
                    },
                    {
                        "name": "script_reference_query_payload_compact",
                        "status": "pass",
                        "detail": "Script reference query artifact is compact: 1 result(s), 1 script reference detail(s), modules: WorldPartitionEditor=1; no heavyweight result fields.",
                    },
                    {
                        "name": "script_reference_query_matches_store_stats",
                        "status": "pass",
                        "detail": "Script reference query matches store stats: 1 script reference detail(s); sources: config=1; modules: WorldPartitionEditor=1; domains: unknown=1.",
                    },
                    {
                        "name": "ue_manifest_content_origin_summary",
                        "status": "pass",
                        "detail": "UE manifest content-origin summaries are consistent: project=227; plugin content: none.",
                    },
                    {
                        "name": "plugin_asset_query_fixture_compact",
                        "status": "pass",
                        "detail": "Plugin asset query fixture is compact: 1 result(s), 1 asset detail(s), 1 plugin-origin detail(s), no heavyweight result fields.",
                    },
                    {
                        "name": "video_v2_batch_summary_consistent",
                        "status": "pass",
                        "detail": "Video V2 batch summary is consistent: jobs selected 2/2; done=1; blocked=1; vlm_calls=0.",
                    },
                    {
                        "name": "video_v2_batch_acceptance_pack_complete",
                        "status": "pass",
                        "detail": "Video V2 batch acceptance pack is complete and matches summary: BVSG1-BVSG7 pass; summary-matched evidence; vlm_calls=0; supplied_ocr_entries rendered.",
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
    assert "Study package pytest: 1 passed" in markdown
    assert "coverage command: 1 passed, total coverage 88%" in markdown
    assert "project/Water/abc" in markdown
    assert "payload query hit: `project/AzielArts_Material/be4b24c519e3`" in markdown
    assert "payload config entries: 191" in markdown
    assert "Local embedding fallback query hit: `project/Water/abc`; matched fields: `title`, `embedding`" in markdown
    assert "All-source lightweight archives: 22/34 done; 12 blocked; 7 cards; 198 assets." in markdown
    assert "All-source archive summary consistency: All-source archive summary is consistent: 22/34 done; 12 blocked; 7 cards; 198 assets; blocker reports=18." in markdown
    assert "All-source archive reports rollup: All-source archive reports roll up to summary: reports=34; effective_done=22; effective_blocked=12; cards=7; assets=198; blocker refs=18." in markdown
    assert (
        "Archive blocker freshness: Archive blocker reports match current lightweight archive report directories: "
        "report_dirs=1; reports=34; blocker_files=18."
    ) in markdown
    assert "Moon lightweight archives: 8/11 done; 3 blocked; 2 cards; 24 assets." in markdown
    assert "Ark lightweight archives: 4/13 done; 9 blocked; 0 cards; 28 assets." in markdown
    assert "Derived card refresh: refreshed=2/3, skipped=1" in markdown
    assert "Refresh summary consistency: Store refresh summary is consistent: refreshed=2/3, skipped=1, pruned=0." in markdown
    assert "UE config entries: 4" in markdown
    assert "UE asset type summary: audio=3, blueprint=1, texture=2" in markdown
    assert "UE asset content origins: plugin=2, project=10; plugin content: FXTools=2." in markdown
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
        "content sources: project=1; plugin names: none; inferred types: material=1, texture=1."
    ) in markdown
    assert "Embedding provider coverage: refs: bge-m3=1, local-hash=2; persisted: local-hash=2." in markdown
    assert "Local embedding refs: `vec://study/local-hash/project/Water/abc`, `vec://study/local-hash/doc/C02/pdf`, `vec://study/local-hash/project/AzielArts_Material/be4b24c519e3`" in markdown
    assert "Sensitive evidence redaction: 7 JSON evidence file(s) checked" in markdown
    assert "Expected evidence health: 27 expected evidence artifact(s) are present and valid for their file types." in markdown
    assert "Queue lightweight scope: All-source lightweight queue excludes heavy media: 2 item(s)" in markdown
    assert "Queue integrity: All-source lightweight queue items are well-formed: 2 item(s)" in markdown
    assert "Queue summary consistency: All-source queue is consistent with inventory summary: queue_items=2/3" in markdown
    assert (
        "`study audit` checks local-first, external API disabled, VLM disabled, "
        "optional heavy dependency boundaries, runtime paths, "
        "gitignore runtime/IP protection, source dirs, queue scope/integrity, "
        "all-source archive summary consistency, all-source archive report rollup consistency, "
        "archive blocker freshness, combined asset catalog query consistency, expected evidence, "
        "store refresh consistency, `.uproject` manifest content-origin summaries, store stats observability"
    ) in markdown
    assert "All-source archive summary consistency: All-source archive summary is consistent: 22/34 done" in markdown
    assert "All-source archive reports rollup: All-source archive reports roll up to summary: reports=34; effective_done=22" in markdown
    assert (
        "Archive blocker freshness: Archive blocker reports match current lightweight archive report directories: "
        "report_dirs=1; reports=34; blocker_files=18."
    ) in markdown
    assert (
        "Combined asset catalog consistency: Combined asset catalog query matches referenced catalogs: "
        "catalog_paths=2; unique_catalog_paths=2; deduped_records=198 path/hash record(s); results=1 path/hash/type record(s); query=fountain fbx."
    ) in markdown
    assert "Store stats observability: Store stats artifact is observable: 3 card(s), 2 asset detail(s)" in markdown
    assert "Typed asset query compactness: Typed asset query artifact is compact: 1 result(s), 1 asset detail(s)" in markdown
    assert (
        "Typed asset stats match: Typed asset query matches store stats: "
        "total=2; filtered texture=1; returned=1; content origins: project=1."
    ) in markdown
    assert "UE manifest content origins: UE manifest content-origin summaries are consistent: project=227; plugin content: none." in markdown
    assert "Plugin asset fixture compactness: Plugin asset query fixture is compact: 1 result(s), 1 asset detail(s)" in markdown
    assert "Combined asset catalog query: 198 path/hash records; `fountain fbx` -> `/Game/AI_Assets/fountain`." in markdown
    assert (
        "Typed asset payload query: `texture content` -> "
        "`project/AzielArts_Material/be4b24c519e3`; asset details returned 1/1 filtered from 2; "
        "first detail: content/project/texture `Content/Textures/T_Ripple.uasset`; "
        "truncated: false."
    ) in markdown
    assert (
        "Script reference payload query: `WorldPartitionEditor` -> "
        "`project/AzielArts_Material/be4b24c519e3`; script references returned 1; "
        "first detail: config/WorldPartitionEditor `"
        "/Script/WorldPartitionEditor.WorldPartitionEditorSettings`."
    ) in markdown
    assert (
        "Script reference query compactness: Script reference query artifact is compact: "
        "1 result(s), 1 script reference detail(s), modules: WorldPartitionEditor=1"
    ) in markdown
    assert (
        "Script reference stats match: Script reference query matches store stats: "
        "1 script reference detail(s); sources: config=1; modules: WorldPartitionEditor=1; domains: unknown=1."
    ) in markdown
    assert "## Video Phase V2 Batch Evidence" in markdown
    assert "Incremental pair consistency: Incremental summary pair is consistent: first new_items=2, second skipped_existing=2." in markdown
    assert "Batch status: partial; jobs selected: 2/2; counts: blocked=1, done=1." in markdown
    assert "Video batch consistency: Video V2 batch summary is consistent: jobs selected 2/2; done=1; blocked=1; vlm_calls=0." in markdown
    assert "BVSG pack audit: Video V2 batch acceptance pack is complete and matches summary: BVSG1-BVSG7 pass; summary-matched evidence; vlm_calls=0; supplied_ocr_entries rendered." in markdown
    assert "Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0." in markdown
    assert "OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack." in markdown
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert any("empty: all_sources_summary.json" in issue for issue in printed["evidence_issues"])
    assert any("missing: all_sources_queue.json" in issue for issue in printed["evidence_issues"])
    assert any("missing: amara_local_integration_evidence.json" in issue for issue in printed["evidence_issues"])
    assert "## Evidence Health" in markdown
    assert "## SG9 Quality/IP\n\nStatus: partial." in markdown
    assert "- `empty`: `all_sources_summary.json`" in markdown
    assert "- `missing`: `all_sources_queue.json`" in markdown
    assert "- `missing`: `amara_local_integration_evidence.json`" in markdown


def test_acceptance_pack_reports_invalid_utf8_json_evidence_without_crashing(tmp_path, capsys):
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": _required_pass_audit_checks()})
    summary = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_summary.json"
    summary.write_bytes(b"\xff\xfe{")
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert any("invalid_json: all_sources_summary.json" in issue for issue in printed["evidence_issues"])
    assert "- `invalid_json`: `all_sources_summary.json" in markdown


def test_acceptance_pack_reports_invalid_utf8_inside_json_string_without_replacement(tmp_path, capsys):
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": _required_pass_audit_checks()})
    summary = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_summary.json"
    summary.write_bytes(b'{"total_files":"\xff","duplicates":0,"by_kind":{}}')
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert any("invalid_json: all_sources_summary.json" in issue for issue in printed["evidence_issues"])
    assert "- `invalid_json`: `all_sources_summary.json" in markdown


def test_acceptance_pack_reports_invalid_utf8_text_evidence_without_replacement(tmp_path, capsys):
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": _required_pass_audit_checks()})
    pack = tmp_path / "study" / "outputs" / "video" / "VIDEO-V2-batch-acceptance-pack.md"
    pack.write_bytes(b"# Video Phase V2 Batch Acceptance Pack\n\xff\n")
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert any("invalid_text: video/VIDEO-V2-batch-acceptance-pack.md" in issue for issue in printed["evidence_issues"])
    assert any("invalid UTF-8 at byte" in issue for issue in printed["evidence_issues"])
    assert "- `invalid_text`: `video/VIDEO-V2-batch-acceptance-pack.md" in markdown
    assert "invalid UTF-8 at byte" in markdown


def test_acceptance_pack_downgrades_sg9_when_audit_pass_lacks_current_checks(tmp_path, capsys):
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": []})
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
    assert not any(issue.startswith(("missing:", "empty:", "invalid_json:", "non_")) for issue in printed["evidence_issues"])
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert any("audit_missing_check: all_sources_queue_lightweight_scope" in issue for issue in printed["evidence_issues"])
    assert "- `audit_missing_check`: `all_sources_queue_lightweight_scope`" in markdown


def test_acceptance_pack_requires_foundational_safety_audit_checks(tmp_path, capsys):
    foundational_checks = {
        "local_first_enabled",
        "external_api_disabled",
        "vlm_disabled",
        "optional_dependency_boundaries",
        "runtime_paths_under_study",
        "gitignore_runtime_ip_patterns",
        "source_dirs_readable",
    }
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] not in foundational_checks
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    for check_name in sorted(foundational_checks):
        assert f"audit_missing_check: {check_name}" in printed["evidence_issues"]
        assert f"- `audit_missing_check`: `{check_name}`" in markdown


def test_acceptance_pack_renders_foundational_safety_audit_details(tmp_path, capsys):
    _write_minimal_acceptance_pack_evidence(
        tmp_path,
        audit={"status": "pass", "checks": _required_pass_audit_checks()},
    )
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
    assert printed["sg_statuses"]["SG9"] == "lightweight_pass"
    assert "- Local-first policy: Study is configured local-first." in markdown
    assert "- External API policy: External API use is disabled." in markdown
    assert "- VLM policy: VLM is disabled by default." in markdown
    assert (
        "- Optional dependency boundary: 0 Python source file(s) checked; "
        "heavy optional imports are not loaded at module import time."
    ) in markdown
    assert "- Runtime path boundary: Runtime paths stay under study." in markdown
    assert "- Runtime/IP gitignore protection: Runtime/IP-sensitive output patterns are ignored by git." in markdown
    assert (
        "- Source directory policy: Configured source directories exist. "
        "Policy remains read-only/must_not_modify."
    ) in markdown


def test_acceptance_pack_requires_script_reference_query_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "script_reference_query_payload_compact"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: script_reference_query_payload_compact" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `script_reference_query_payload_compact`" in markdown


def test_acceptance_pack_requires_typed_asset_stats_match_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "typed_asset_query_matches_store_stats"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: typed_asset_query_matches_store_stats" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `typed_asset_query_matches_store_stats`" in markdown


def test_acceptance_pack_requires_store_content_origin_manifest_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "store_content_origin_within_manifest"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: store_content_origin_within_manifest" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `store_content_origin_within_manifest`" in markdown


def test_acceptance_pack_requires_all_sources_archive_summary_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "all_sources_archive_summary_consistent"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: all_sources_archive_summary_consistent" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `all_sources_archive_summary_consistent`" in markdown


def test_acceptance_pack_requires_all_sources_archive_reports_rollup_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "all_sources_archive_reports_rollup_consistent"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: all_sources_archive_reports_rollup_consistent" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `all_sources_archive_reports_rollup_consistent`" in markdown


def test_acceptance_pack_requires_archive_blocker_reports_current_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "archive_blocker_reports_current"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: archive_blocker_reports_current" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `archive_blocker_reports_current`" in markdown


def test_acceptance_pack_requires_combined_asset_catalog_query_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "combined_asset_catalog_query_consistent"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: combined_asset_catalog_query_consistent" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `combined_asset_catalog_query_consistent`" in markdown


def test_acceptance_pack_requires_script_reference_stats_match_audit_check(tmp_path, capsys):
    checks = [
        check
        for check in _required_pass_audit_checks()
        if check["name"] != "script_reference_query_matches_store_stats"
    ]
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_missing_check: script_reference_query_matches_store_stats" in printed["evidence_issues"]
    assert "- `audit_missing_check`: `script_reference_query_matches_store_stats`" in markdown


def test_acceptance_pack_downgrades_sg9_when_required_audit_check_is_not_pass(tmp_path, capsys):
    audit = {
        "status": "pass",
        "checks": _required_pass_audit_checks(
            {"name": "typed_asset_query_payload_compact", "status": "fail", "detail": "heavy payload"}
        ),
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_check_not_pass: typed_asset_query_payload_compact=fail" in printed["evidence_issues"]
    assert "- `audit_check_not_pass`: `typed_asset_query_payload_compact=fail`" in markdown


def test_acceptance_pack_reports_non_pass_top_level_audit_status(tmp_path, capsys):
    _write_minimal_acceptance_pack_evidence(
        tmp_path,
        audit={"status": "warn", "checks": _required_pass_audit_checks()},
    )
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == ["audit_status_not_pass: warn"]
    assert "- `audit_status_not_pass`: `warn`" in markdown


def test_acceptance_pack_reports_non_pass_additional_audit_check(tmp_path, capsys):
    checks = _required_pass_audit_checks()
    checks.append(
        {
            "name": "experimental_extra_guard",
            "status": "fail",
            "detail": "extra guard failed",
            "evidence": ["study/outputs/lightweight/all_sources_summary.json"],
        }
    )
    _write_minimal_acceptance_pack_evidence(
        tmp_path,
        audit={"status": "pass", "checks": checks},
    )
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == ["audit_check_not_pass: experimental_extra_guard=fail"]
    assert "- `audit_check_not_pass`: `experimental_extra_guard=fail`" in markdown


def test_acceptance_pack_loads_script_reference_query_evidence(tmp_path):
    _write_minimal_acceptance_pack_evidence(
        tmp_path,
        audit={"status": "pass", "checks": _required_pass_audit_checks()},
    )

    evidence = _load_evidence(tmp_path)

    assert evidence["script_reference_query"]["query"] == "WorldPartitionEditor"
    assert any(path.name == "g_liquigen_script_reference_details_query.json" for path in evidence["paths"])


def test_acceptance_pack_reports_duplicate_required_audit_check_rows(tmp_path, capsys):
    checks = _required_pass_audit_checks()
    checks.append(
        {
            "name": "expected_evidence_present",
            "status": "pass",
            "detail": "duplicate row",
            "evidence": ["study/outputs/lightweight/all_sources_summary.json"],
        }
    )
    _write_minimal_acceptance_pack_evidence(tmp_path, audit={"status": "pass", "checks": checks})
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == ["audit_duplicate_check: expected_evidence_present"]
    assert "- `audit_duplicate_check`: `expected_evidence_present`" in markdown


def test_acceptance_pack_reports_required_audit_check_without_detail(tmp_path, capsys):
    audit = {
        "status": "pass",
        "checks": _required_pass_audit_checks(
            {
                "name": "store_stats_observability_payload",
                "status": "pass",
                "evidence": ["study/outputs/lightweight/store_stats_summary.json"],
            }
        ),
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == ["audit_missing_detail: store_stats_observability_payload"]
    assert "- `audit_missing_detail`: `store_stats_observability_payload`" in markdown


def test_acceptance_pack_reports_required_audit_check_without_evidence_list(tmp_path, capsys):
    audit = {
        "status": "pass",
        "checks": _required_pass_audit_checks(
            {"name": "typed_asset_query_payload_compact", "status": "pass", "detail": "ok"}
        ),
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == ["audit_missing_evidence: typed_asset_query_payload_compact"]
    assert "- `audit_missing_evidence`: `typed_asset_query_payload_compact`" in markdown


def test_acceptance_pack_reports_required_audit_check_with_unknown_evidence_reference(tmp_path, capsys):
    audit = {
        "status": "pass",
        "checks": _required_pass_audit_checks(
            {
                "name": "store_refresh_summary_consistent",
                "status": "pass",
                "detail": "ok",
                "evidence": ["study/outputs/lightweight/unrelated.json"],
            }
        ),
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == [
        "audit_unknown_evidence: store_refresh_summary_consistent=study/outputs/lightweight/unrelated.json"
    ]
    assert "- `audit_unknown_evidence`: `store_refresh_summary_consistent=study/outputs/lightweight/unrelated.json`" in markdown


def test_acceptance_pack_requires_bvsg_pack_audit_evidence_to_include_summary(tmp_path, capsys):
    audit = {
        "status": "pass",
        "checks": _required_pass_audit_checks(
            {
                "name": "video_v2_batch_acceptance_pack_complete",
                "status": "pass",
                "detail": "ok",
                "evidence": ["study/outputs/video/VIDEO-V2-batch-acceptance-pack.md"],
            }
        ),
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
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

    expected_issue = (
        "audit_missing_required_evidence_ref: "
        "video_v2_batch_acceptance_pack_complete=study/outputs/video/phase_v2_batch_process_mixed_summary.json"
    )
    assert exit_code == 0
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == [expected_issue]
    assert "- `audit_missing_required_evidence_ref`" in markdown
    assert "video_v2_batch_acceptance_pack_complete=study/outputs/video/phase_v2_batch_process_mixed_summary.json" in markdown


def test_acceptance_pack_requires_combined_asset_audit_evidence_to_include_catalogs(tmp_path, capsys):
    audit = {
        "status": "pass",
        "checks": _required_pass_audit_checks(
            {
                "name": "combined_asset_catalog_query_consistent",
                "status": "pass",
                "detail": "ok",
                "evidence": ["study/outputs/lightweight/amara_local_all_sources_asset_query.json"],
            }
        ),
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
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

    expected_issues = [
        "audit_missing_required_evidence_ref: "
        "combined_asset_catalog_query_consistent=study/outputs/lightweight/asteroids_asset_catalog.json",
        "audit_missing_required_evidence_ref: "
        "combined_asset_catalog_query_consistent=study/outputs/lightweight/all_sources_asset_catalog.json",
    ]
    assert exit_code == 0
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert printed["evidence_issues"] == expected_issues
    assert "- `audit_missing_required_evidence_ref`" in markdown
    assert "combined_asset_catalog_query_consistent=study/outputs/lightweight/asteroids_asset_catalog.json" in markdown
    assert "combined_asset_catalog_query_consistent=study/outputs/lightweight/all_sources_asset_catalog.json" in markdown


def test_acceptance_pack_requires_cross_artifact_audit_evidence_refs(tmp_path, capsys):
    cases = [
        (
            "typed_asset_query_matches_store_stats",
            ["study/outputs/lightweight/typed_asset_details_query.json"],
            ["study/outputs/lightweight/store_stats_summary.json"],
        ),
        (
            "script_reference_query_matches_store_stats",
            ["study/outputs/lightweight/g_liquigen_script_reference_details_query.json"],
            ["study/outputs/lightweight/store_stats_summary.json"],
        ),
        (
            "store_content_origin_within_manifest",
            ["study/outputs/lightweight/store_stats_summary.json"],
            ["study/outputs/lightweight/g_liquigen_azielarts_uproject_manifest.json"],
        ),
    ]
    for index, (check_name, stale_evidence, missing_refs) in enumerate(cases):
        case_root = tmp_path / f"case_{index}"
        audit = {
            "status": "pass",
            "checks": _required_pass_audit_checks(
                {
                    "name": check_name,
                    "status": "pass",
                    "detail": "ok",
                    "evidence": stale_evidence,
                }
            ),
        }
        _write_minimal_acceptance_pack_evidence(case_root, audit=audit)
        output = case_root / "study" / "outputs" / "STUDY-acceptance-pack.md"

        exit_code = cli.main(
            [
                "acceptance-pack",
                "--project-root",
                str(case_root),
                "--output",
                str(output),
                "--json",
            ]
        )

        printed = json.loads(capsys.readouterr().out)
        markdown = output.read_text(encoding="utf-8")

        expected_issues = [
            f"audit_missing_required_evidence_ref: {check_name}={required_ref}"
            for required_ref in missing_refs
        ]
        assert exit_code == 0
        assert printed["sg_statuses"]["SG9"] == "partial"
        assert printed["evidence_issues"] == expected_issues
        assert "- `audit_missing_required_evidence_ref`" in markdown
        for required_ref in missing_refs:
            assert f"{check_name}={required_ref}" in markdown


def test_acceptance_pack_requires_archive_and_queue_audit_evidence_refs(tmp_path, capsys):
    cases = [
        (
            "all_sources_queue_summary_consistent",
            ["study/outputs/lightweight/all_sources_summary.json"],
            ["study/outputs/lightweight/all_sources_queue.json"],
        ),
        (
            "all_sources_archive_summary_consistent",
            ["study/outputs/blockers"],
            ["study/outputs/lightweight/all_sources_archive_reports/summary.json"],
        ),
        (
            "all_sources_archive_reports_rollup_consistent",
            ["study/outputs/lightweight/all_sources_archive_reports"],
            ["study/outputs/lightweight/all_sources_archive_reports/summary.json"],
        ),
        (
            "archive_blocker_reports_current",
            ["study/outputs/blockers"],
            ["study/outputs/lightweight"],
        ),
        (
            "incremental_summary_pair_consistent",
            ["study/outputs/lightweight/g_liquigen_incremental_summary_first.json"],
            ["study/outputs/lightweight/g_liquigen_incremental_summary_second.json"],
        ),
    ]
    for index, (check_name, stale_evidence, missing_refs) in enumerate(cases):
        case_root = tmp_path / f"case_{index}"
        audit = {
            "status": "pass",
            "checks": _required_pass_audit_checks(
                {
                    "name": check_name,
                    "status": "pass",
                    "detail": "ok",
                    "evidence": stale_evidence,
                }
            ),
        }
        _write_minimal_acceptance_pack_evidence(case_root, audit=audit)
        output = case_root / "study" / "outputs" / "STUDY-acceptance-pack.md"

        exit_code = cli.main(
            [
                "acceptance-pack",
                "--project-root",
                str(case_root),
                "--output",
                str(output),
                "--json",
            ]
        )

        printed = json.loads(capsys.readouterr().out)
        markdown = output.read_text(encoding="utf-8")

        expected_issues = [
            f"audit_missing_required_evidence_ref: {check_name}={required_ref}"
            for required_ref in missing_refs
        ]
        assert exit_code == 0
        assert printed["sg_statuses"]["SG9"] == "partial"
        assert printed["evidence_issues"] == expected_issues
        assert "- `audit_missing_required_evidence_ref`" in markdown
        for required_ref in missing_refs:
            assert f"{check_name}={required_ref}" in markdown


def test_acceptance_pack_accepts_existing_required_audit_evidence_outside_fixed_pack_inputs(tmp_path, capsys):
    blocker = tmp_path / "study" / "outputs" / "blockers" / "blocked.md"
    blocker.parent.mkdir(parents=True)
    blocker.write_text(
        "\n".join(
            [
                "# Blocker: blocked",
                "",
                "- source: `E:/source/file.pdf`",
                "- kind: `pdf`",
                "- content_hash: `sha256:blocked`",
                "",
                "## Reason",
                "",
                "Blocked by missing parseable evidence.",
            ]
        ),
        encoding="utf-8",
    )
    scanned_json = tmp_path / "study" / "outputs" / "lightweight" / "scanned_extra.json"
    audit = {
        "status": "pass",
        "checks": _required_pass_audit_checks(
            {
                "name": "blocker_reports_complete",
                "status": "pass",
                "detail": "1 blocker report is complete",
                "evidence": ["study/outputs/blockers/blocked.md"],
            },
            {
                "name": "sensitive_evidence_redacted",
                "status": "pass",
                "detail": "1 JSON evidence file checked",
                "evidence": ["study/outputs/lightweight/scanned_extra.json"],
            },
        ),
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
    scanned_json.write_text(json.dumps({"ok": True}), encoding="utf-8")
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
    assert printed["sg_statuses"]["SG9"] == "lightweight_pass"
    assert printed["evidence_issues"] == []
    assert str(blocker) in printed["evidence_files"]
    assert str(scanned_json) in printed["evidence_files"]
    assert "No missing, empty, invalid, non-object, or audit health issues detected." in markdown


def test_acceptance_pack_reports_malformed_audit_check_rows(tmp_path, capsys):
    audit = {
        "status": "pass",
        "checks": [
            "not a check object",
            {"name": "", "status": "pass", "detail": "missing name"},
            {"name": "blocker_reports_complete", "detail": "missing status"},
        ],
    }
    _write_minimal_acceptance_pack_evidence(tmp_path, audit=audit)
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
    assert printed["sg_statuses"]["SG9"] == "partial"
    assert "audit_malformed_check: checks[0] non-object" in printed["evidence_issues"]
    assert "audit_malformed_check: checks[1] missing name" in printed["evidence_issues"]
    assert "audit_check_not_pass: blocker_reports_complete=missing" in printed["evidence_issues"]
    assert "- `audit_malformed_check`: `checks[0] non-object`" in markdown
    assert "- `audit_malformed_check`: `checks[1] missing name`" in markdown
    assert "- `audit_check_not_pass`: `blocker_reports_complete=missing`" in markdown


def _required_pass_audit_checks(*overrides):
    checks = {
        "local_first_enabled": {
            "name": "local_first_enabled",
            "status": "pass",
            "detail": "Study is configured local-first.",
            "evidence": [],
        },
        "external_api_disabled": {
            "name": "external_api_disabled",
            "status": "pass",
            "detail": "External API use is disabled.",
            "evidence": [],
        },
        "vlm_disabled": {
            "name": "vlm_disabled",
            "status": "pass",
            "detail": "VLM is disabled by default.",
            "evidence": [],
        },
        "optional_dependency_boundaries": {
            "name": "optional_dependency_boundaries",
            "status": "pass",
            "detail": (
                "0 Python source file(s) checked; "
                "heavy optional imports are not loaded at module import time."
            ),
            "evidence": ["study"],
        },
        "runtime_paths_under_study": {
            "name": "runtime_paths_under_study",
            "status": "pass",
            "detail": "Runtime paths stay under study.",
            "evidence": [
                "study/work",
                "study/outputs",
                "study/store",
            ],
        },
        "gitignore_runtime_ip_patterns": {
            "name": "gitignore_runtime_ip_patterns",
            "status": "pass",
            "detail": "Runtime/IP-sensitive output patterns are ignored by git.",
            "evidence": ["../.gitignore"],
        },
        "source_dirs_readable": {
            "name": "source_dirs_readable",
            "status": "pass",
            "detail": "Configured source directories exist. Policy remains read-only/must_not_modify.",
            "evidence": [
                "E:/panbaidu/Houdini more",
                "G:/LiquiGen",
            ],
        },
        "blocker_reports_complete": {
            "name": "blocker_reports_complete",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/STUDY-audit.json"],
        },
        "all_sources_queue_lightweight_scope": {
            "name": "all_sources_queue_lightweight_scope",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/all_sources_queue.json"],
        },
        "all_sources_queue_integrity": {
            "name": "all_sources_queue_integrity",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/all_sources_queue.json"],
        },
        "all_sources_queue_summary_consistent": {
            "name": "all_sources_queue_summary_consistent",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight/all_sources_summary.json",
                "study/outputs/lightweight/all_sources_queue.json",
            ],
        },
        "all_sources_archive_summary_consistent": {
            "name": "all_sources_archive_summary_consistent",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/all_sources_archive_reports/summary.json"],
        },
        "all_sources_archive_reports_rollup_consistent": {
            "name": "all_sources_archive_reports_rollup_consistent",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight/all_sources_archive_reports/summary.json",
                "study/outputs/lightweight/all_sources_archive_reports",
            ],
        },
        "archive_blocker_reports_current": {
            "name": "archive_blocker_reports_current",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight",
                "study/outputs/blockers",
            ],
        },
        "combined_asset_catalog_query_consistent": {
            "name": "combined_asset_catalog_query_consistent",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight/amara_local_all_sources_asset_query.json",
                "study/outputs/lightweight/asteroids_asset_catalog.json",
                "study/outputs/lightweight/all_sources_asset_catalog.json",
            ],
        },
        "expected_evidence_present": {
            "name": "expected_evidence_present",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/all_sources_summary.json"],
        },
        "sensitive_evidence_redacted": {
            "name": "sensitive_evidence_redacted",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/all_sources_summary.json"],
        },
        "incremental_summary_pair_consistent": {
            "name": "incremental_summary_pair_consistent",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight/g_liquigen_incremental_summary_first.json",
                "study/outputs/lightweight/g_liquigen_incremental_summary_second.json",
            ],
        },
        "store_refresh_summary_consistent": {
            "name": "store_refresh_summary_consistent",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/store_refresh_cards_summary.json"],
        },
        "store_stats_observability_payload": {
            "name": "store_stats_observability_payload",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/store_stats_summary.json"],
        },
        "typed_asset_query_payload_compact": {
            "name": "typed_asset_query_payload_compact",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/typed_asset_details_query.json"],
        },
        "typed_asset_query_matches_store_stats": {
            "name": "typed_asset_query_matches_store_stats",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight/typed_asset_details_query.json",
                "study/outputs/lightweight/store_stats_summary.json",
            ],
        },
        "store_content_origin_within_manifest": {
            "name": "store_content_origin_within_manifest",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight/store_stats_summary.json",
                "study/outputs/lightweight/g_liquigen_azielarts_uproject_manifest.json",
            ],
        },
        "script_reference_query_payload_compact": {
            "name": "script_reference_query_payload_compact",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/g_liquigen_script_reference_details_query.json"],
        },
        "script_reference_query_matches_store_stats": {
            "name": "script_reference_query_matches_store_stats",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/lightweight/g_liquigen_script_reference_details_query.json",
                "study/outputs/lightweight/store_stats_summary.json",
            ],
        },
        "ue_manifest_content_origin_summary": {
            "name": "ue_manifest_content_origin_summary",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/g_liquigen_azielarts_uproject_manifest.json"],
        },
        "plugin_asset_query_fixture_compact": {
            "name": "plugin_asset_query_fixture_compact",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/lightweight/plugin_asset_details_query_fixture.json"],
        },
        "video_v2_batch_summary_consistent": {
            "name": "video_v2_batch_summary_consistent",
            "status": "pass",
            "detail": "ok",
            "evidence": ["study/outputs/video/phase_v2_batch_process_mixed_summary.json"],
        },
        "video_v2_batch_acceptance_pack_complete": {
            "name": "video_v2_batch_acceptance_pack_complete",
            "status": "pass",
            "detail": "ok",
            "evidence": [
                "study/outputs/video/VIDEO-V2-batch-acceptance-pack.md",
                "study/outputs/video/phase_v2_batch_process_mixed_summary.json",
            ],
        },
    }
    for override in overrides:
        checks[override["name"]] = override
    return list(checks.values())


def _write_minimal_acceptance_pack_evidence(tmp_path, *, audit):
    outputs_dir = tmp_path / "study" / "outputs"
    evidence_dir = outputs_dir / "lightweight"
    video_dir = outputs_dir / "video"
    blockers_dir = outputs_dir / "blockers"
    evidence_dir.mkdir(parents=True)
    video_dir.mkdir(parents=True)
    blockers_dir.mkdir(parents=True, exist_ok=True)

    object_evidence = [
        "houdini_duplicate_layout_report.json",
        "amara_local_integration_evidence.json",
        "amara_local_all_sources_asset_query.json",
        "g_liquigen_azielarts_payload_query.json",
        "ark_pdf_text_layer_learning_evidence.json",
        "ark_pdf_template_query_vat_houdini.json",
        "redefinefx_template_query_water_attack.json",
        "redefinefx_embedding_fallback_query.json",
        "g_liquigen_template_query_material_lookdev.json",
        "g_liquigen_azielarts_uproject_learning_evidence.json",
        "g_liquigen_azielarts_uproject_manifest.json",
        "houdini_best_effort_inspection_evidence.json",
        "g_liquigen_incremental_summary_first.json",
        "g_liquigen_incremental_summary_second.json",
        "store_refresh_cards_summary.json",
        "store_stats_summary.json",
        "typed_asset_details_query.json",
        "plugin_asset_details_query_fixture.json",
    ]
    (evidence_dir / "all_sources_summary.json").write_text(
        json.dumps({"total_files": 0, "duplicates": 0, "by_kind": {}}),
        encoding="utf-8",
    )
    (evidence_dir / "all_sources_queue.json").write_text(json.dumps([]), encoding="utf-8")
    for name in object_evidence:
        (evidence_dir / name).write_text(json.dumps({}), encoding="utf-8")
    (evidence_dir / "asteroids_asset_catalog.json").write_text(json.dumps([]), encoding="utf-8")
    (evidence_dir / "all_sources_asset_catalog.json").write_text(json.dumps([]), encoding="utf-8")
    (evidence_dir / "g_liquigen_script_reference_details_query.json").write_text(
        json.dumps(
            {
                "query": "WorldPartitionEditor",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "matched_fields": ["script_reference_details"],
                        "script_reference_details": [
                            {
                                "reference": "/Script/WorldPartitionEditor.WorldPartitionEditorSettings",
                                "source": "config",
                                "module": "WorldPartitionEditor",
                                "symbol": "WorldPartitionEditorSettings",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    for folder in [
        "redefinefx_archive_reports",
        "moon_archive_reports",
        "ark_archive_reports",
        "all_sources_archive_reports",
    ]:
        report_dir = evidence_dir / folder
        report_dir.mkdir()
        (report_dir / "summary.json").write_text(json.dumps({}), encoding="utf-8")
    (video_dir / "phase_v2_batch_process_mixed_summary.json").write_text(json.dumps({}), encoding="utf-8")
    (video_dir / "VIDEO-V2-batch-acceptance-pack.md").write_text("# Video Phase V2 Batch Acceptance Pack\n", encoding="utf-8")
    (outputs_dir / "STUDY-audit.json").write_text(json.dumps(audit), encoding="utf-8")
