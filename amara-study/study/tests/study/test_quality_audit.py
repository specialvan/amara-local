import json

from study import cli
from study.config import StudySettings
from study.quality.acceptance_pack import _load_evidence
from study.quality.audit import _default_expected_evidence, run_quality_audit


def test_quality_audit_passes_local_policy_gitignore_and_evidence(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence = tmp_path / "study" / "outputs" / "lightweight" / "evidence.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text("{}", encoding="utf-8")
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])

    assert report.status == "pass"
    assert {check.name for check in report.checks} >= {
        "local_first_enabled",
        "external_api_disabled",
        "runtime_paths_under_study",
        "gitignore_runtime_ip_patterns",
        "expected_evidence_present",
    }


def test_quality_audit_fails_when_gitignore_does_not_protect_runtime_ip_paths(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings)
    check = next(item for item in report.checks if item.name == "gitignore_runtime_ip_patterns")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "study/work/" in check.detail
    assert "study/store/*.sqlite" in check.detail


def test_quality_audit_checks_blocker_reports_have_required_metadata(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence = tmp_path / "study" / "outputs" / "lightweight" / "evidence.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text("{}", encoding="utf-8")
    blockers = tmp_path / "study" / "outputs" / "blockers"
    blockers.mkdir(parents=True)
    (blockers / "good.md").write_text(
        "\n".join(
            [
                "# Blocker: good",
                "",
                "- source: `E:/source/file.hip`",
                "- kind: `project_zip`",
                "- content_hash: `sha256:abc`",
                "",
                "## Reason",
                "",
                "hython is unavailable",
            ]
        ),
        encoding="utf-8",
    )
    (blockers / "bad.md").write_text(
        "\n".join(
            [
                "# Blocker: bad",
                "",
                "- source: `E:/source/file.pdf`",
                "- kind: `pdf`",
                "",
                "## Reason",
                "",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])
    check = next(item for item in report.checks if item.name == "blocker_reports_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "bad.md" in check.detail
    assert "content_hash" in check.detail
    assert "reason" in check.detail


def test_quality_audit_fails_when_evidence_contains_unredacted_sensitive_values(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    evidence = evidence_dir / "evidence.json"
    evidence.write_text(
        json.dumps(
            {
                "metadata": {
                    "entries": [
                        {"key": "SecurityToken", "value": "secret-value"},
                        {"key": "Password", "value": "<redacted>"},
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])
    check = next(item for item in report.checks if item.name == "sensitive_evidence_redacted")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "SecurityToken" in check.detail
    assert "evidence.json" in check.detail


def test_quality_audit_fails_when_typed_asset_query_payload_is_not_compact(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    typed_asset_query = tmp_path / "study" / "outputs" / "lightweight" / "typed_asset_details_query.json"
    typed_asset_query.parent.mkdir(parents=True)
    typed_asset_query.write_text(
        json.dumps(
            {
                "query": "config entries",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "project_graph": {"metadata": {"config_summary": {"entries_count": 191}}},
                        "assets": ["Content/Materials/M_Water.uasset"],
                        "asset_details_total": 1,
                        "asset_details": [
                            {
                                "reference": "/Game/Maps/L_Example.L_Example",
                                "source": "config",
                                "inferred_type": "map",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[typed_asset_query])
    check = next(item for item in report.checks if item.name == "typed_asset_query_payload_compact")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "project_graph" in check.detail
    assert "assets" in check.detail


def test_quality_audit_fails_when_store_stats_payload_is_not_observable(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    store_stats = tmp_path / "study" / "outputs" / "lightweight" / "store_stats_summary.json"
    store_stats.parent.mkdir(parents=True)
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 2,
                "asset_details_total": 1,
                "cards_with_asset_details": 3,
                "by_source_kind": [],
                "embedding_refs_total": 3,
                "persisted_embeddings_total": 1,
                "cards_missing_embedding_ref": 0,
                "cards_missing_persisted_embedding": 1,
                "feedback": {"uses": -1},
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[store_stats])
    check = next(item for item in report.checks if item.name == "store_stats_observability_payload")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "by_source_kind must be an object" in check.detail
    assert "cards_with_asset_details cannot exceed cards_total" in check.detail
    assert "embedding_refs_total cannot exceed cards_total" in check.detail
    assert "feedback.uses must be a non-negative integer" in check.detail


def test_quality_audit_requires_embedding_provider_distributions(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    store_stats = tmp_path / "study" / "outputs" / "lightweight" / "store_stats_summary.json"
    store_stats.parent.mkdir(parents=True)
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 2,
                "by_source_kind": {"project_file": 1, "video": 1},
                "by_executable_confidence": {"high": 1, "mid": 1},
                "by_review_status": {"auto": 2},
                "by_tool": {"LiquiGen": 1, "Niagara": 1},
                "by_template": {"niagara.water_attack": 2},
                "asset_details_total": 1,
                "cards_with_asset_details": 1,
                "by_asset_detail_source": {"config": 1},
                "by_asset_detail_inferred_type": {"niagara_system": 1},
                "embedding_refs_total": 2,
                "persisted_embeddings_total": 2,
                "cards_missing_embedding_ref": 0,
                "cards_missing_persisted_embedding": 0,
                "feedback": {
                    "cards_with_feedback": 0,
                    "uses": 0,
                    "review_passes": 0,
                    "review_failures": 0,
                },
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[store_stats])
    check = next(item for item in report.checks if item.name == "store_stats_observability_payload")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "by_embedding_ref_provider must be an object" in check.detail
    assert "by_persisted_embedding_ref_provider must be an object" in check.detail


def test_quality_audit_fails_when_store_refresh_summary_is_inconsistent(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    refresh_summary = tmp_path / "study" / "outputs" / "lightweight" / "store_refresh_cards_summary.json"
    refresh_summary.parent.mkdir(parents=True)
    refresh_summary.write_text(
        json.dumps(
            {
                "cards_total": 4,
                "cards_refreshed": 2,
                "cards_skipped": 1,
                "cards_pruned": 0,
                "refreshed_card_ids": ["project/water"],
                "pruned_card_ids": ["project/stale"],
                "skipped": [{"card_id": "video/water"}],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[refresh_summary])
    check = next(item for item in report.checks if item.name == "store_refresh_summary_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "cards_refreshed + cards_skipped + cards_pruned must equal cards_total" in check.detail
    assert "refreshed_card_ids length must equal cards_refreshed" in check.detail
    assert "pruned_card_ids length must equal cards_pruned" in check.detail


def test_quality_audit_fails_when_incremental_summary_pair_is_inconsistent(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    first = evidence_dir / "g_liquigen_incremental_summary_first.json"
    second = evidence_dir / "g_liquigen_incremental_summary_second.json"
    first.write_text(
        json.dumps(
            {
                "scanned_files": 10,
                "queue_count": 4,
                "new_items": 3,
                "skipped_existing": 0,
                "cards_written": 5,
                "assets_cataloged": 0,
                "archives_done": 0,
                "archives_blocked": 0,
                "blocker_paths": [],
                "state_path": "study/outputs/lightweight/state.json",
                "queue_output": "study/outputs/lightweight/queue_first.json",
            }
        ),
        encoding="utf-8",
    )
    second.write_text(
        json.dumps(
            {
                "scanned_files": 9,
                "queue_count": 4,
                "new_items": 1,
                "skipped_existing": 2,
                "cards_written": 0,
                "assets_cataloged": 0,
                "archives_done": 0,
                "archives_blocked": 0,
                "blocker_paths": [],
                "state_path": "study/outputs/lightweight/other-state.json",
                "queue_output": "study/outputs/lightweight/queue_second.json",
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[first, second])
    check = next(item for item in report.checks if item.name == "incremental_summary_pair_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "first.new_items + first.skipped_existing must equal first.queue_count" in check.detail
    assert "first.cards_written cannot exceed first.new_items" in check.detail
    assert "second.new_items must be 0 for no-op rerun evidence" in check.detail
    assert "second.skipped_existing must equal first.queue_count" in check.detail
    assert "first.state_path and second.state_path must match" in check.detail


def test_quality_audit_fails_when_video_v2_batch_summary_is_inconsistent(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    summary = tmp_path / "study" / "outputs" / "video" / "phase_v2_batch_process_mixed_summary.json"
    summary.parent.mkdir(parents=True)
    summary.write_text(
        json.dumps(
            {
                "status": "partial",
                "jobs_total": 2,
                "jobs_selected": 2,
                "max_jobs": 1,
                "status_counts": {"done": 2},
                "job_summaries": [
                    {
                        "job_id": "video/lesson/done",
                        "status": "done",
                        "summary_path": "study/outputs/video/done.summary.json",
                        "card_id": "",
                        "cost": {"video_minutes": 0.2, "frames_sampled": 0, "ocr_entries": 1, "vlm_calls": 1},
                        "blocker": None,
                        "blocker_path": None,
                    },
                    {
                        "job_id": "video/lesson/blocked",
                        "status": "blocked",
                        "summary_path": "study/outputs/video/blocked.summary.json",
                        "card_id": "",
                        "cost": {"video_minutes": 0.2, "frames_sampled": 0, "ocr_entries": 0, "vlm_calls": 0},
                        "blocker": "",
                        "blocker_path": "",
                    },
                ],
                "cost": {"video_minutes": 0.4, "frames_sampled": 0, "ocr_entries": 1, "vlm_calls": 1},
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary])
    check = next(item for item in report.checks if item.name == "video_v2_batch_summary_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "jobs_selected cannot exceed max_jobs" in check.detail
    assert "status_counts must match job_summaries statuses" in check.detail
    assert "done job_summaries[0].card_id must be a non-empty string" in check.detail
    assert "blocked job_summaries[1].blocker must be a non-empty string" in check.detail
    assert "cost.vlm_calls must be 0" in check.detail


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_is_incomplete(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    pack = tmp_path / "study" / "outputs" / "video" / "VIDEO-V2-batch-acceptance-pack.md"
    pack.parent.mkdir(parents=True)
    pack.write_text(
        "\n".join(
            [
                "# Video Phase V2 Batch Acceptance Pack",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `blocked` | jobs_selected=2 max_jobs=1 |",
                "| `BVSG7` | `pass` | vlm_calls=1 |",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[pack])
    check = next(item for item in report.checks if item.name == "video_v2_batch_acceptance_pack_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "missing gates: BVSG3, BVSG4, BVSG5, BVSG6" in check.detail
    assert "BVSG2 status must be pass" in check.detail
    assert "BVSG7 evidence must include vlm_calls=0" in check.detail


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_disagrees_with_summary(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    video_dir = tmp_path / "study" / "outputs" / "video"
    video_dir.mkdir(parents=True)
    summary = video_dir / "phase_v2_batch_process_mixed_summary.json"
    summary.write_text(
        json.dumps(
            {
                "status": "partial",
                "jobs_total": 2,
                "jobs_selected": 2,
                "max_jobs": 2,
                "status_counts": {"blocked": 1, "done": 1},
                "job_summaries": [
                    {
                        "job_id": "video/lesson/done",
                        "status": "done",
                        "summary_path": "study/outputs/video/done.summary.json",
                        "card_id": "video/lesson/card",
                        "cost": {"video_minutes": 0.167, "frames_sampled": 0, "ocr_entries": 1, "vlm_calls": 0},
                        "blocker": None,
                        "blocker_path": None,
                    },
                    {
                        "job_id": "video/lesson/blocked",
                        "status": "blocked",
                        "summary_path": "study/outputs/video/blocked.summary.json",
                        "card_id": "",
                        "cost": {"video_minutes": 0.167, "frames_sampled": 0, "ocr_entries": 0, "vlm_calls": 0},
                        "blocker": "batch processing requires explicit transcript and OCR evidence",
                        "blocker_path": "study/outputs/blockers/video_lesson.md",
                    },
                ],
                "cost": {"video_minutes": 0.334, "frames_sampled": 0, "ocr_entries": 1, "vlm_calls": 0},
            }
        ),
        encoding="utf-8",
    )
    pack = video_dir / "VIDEO-V2-batch-acceptance-pack.md"
    pack.write_text(
        "\n".join(
            [
                "# Video Phase V2 Batch Acceptance Pack",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=3 queue_items=3 |",
                "| `BVSG2` | `pass` | jobs_selected=1 max_jobs=1 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                "| `BVSG5` | `pass` | status_counts={\"done\": 2} |",
                "| `BVSG6` | `pass` | blocked jobs with blocker files=1/1 |",
                "| `BVSG7` | `pass` | vlm_calls=0 |",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary, pack])
    check = next(item for item in report.checks if item.name == "video_v2_batch_acceptance_pack_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "BVSG1 evidence must match jobs_total=2 and queue_items=2" in check.detail
    assert "BVSG2 evidence must match jobs_selected=2 and max_jobs=2" in check.detail
    assert 'BVSG5 evidence must match status_counts={"blocked": 1, "done": 1}' in check.detail


def test_quality_audit_default_expected_evidence_tracks_current_lightweight_acceptance_pack(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    for name in [
        "all_sources_summary.json",
        "amara_local_integration_evidence.json",
        "ark_pdf_text_layer_learning_evidence.json",
        "g_liquigen_azielarts_uproject_learning_evidence.json",
        "houdini_duplicate_layout_report.json",
    ]:
        (evidence_dir / name).write_text("{}", encoding="utf-8")
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings)
    check = next(item for item in report.checks if item.name == "expected_evidence_present")

    assert report.status == "warn"
    assert check.status == "warn"
    assert "all_sources_archive_reports" in check.detail
    assert "amara_local_all_sources_asset_query.json" in check.detail


def test_quality_audit_warns_when_expected_evidence_is_empty_invalid_or_non_object(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    good = evidence_dir / "good.json"
    empty = evidence_dir / "empty.json"
    invalid = evidence_dir / "invalid.json"
    non_object = evidence_dir / "array.json"
    good.write_text("{}", encoding="utf-8")
    empty.write_text("", encoding="utf-8")
    invalid.write_text("{", encoding="utf-8")
    non_object.write_text("[]", encoding="utf-8")
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[good, empty, invalid, non_object])
    check = next(item for item in report.checks if item.name == "expected_evidence_present")

    assert report.status == "warn"
    assert check.status == "warn"
    assert "empty: " in check.detail
    assert "empty.json" in check.detail
    assert "invalid_json: " in check.detail
    assert "invalid.json" in check.detail
    assert "non_object: " in check.detail
    assert "array.json" in check.detail


def test_quality_audit_allows_non_empty_markdown_expected_evidence(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    markdown = evidence_dir / "generic-evidence.md"
    markdown.write_text("# Generic Evidence\n", encoding="utf-8")
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[markdown])
    check = next(item for item in report.checks if item.name == "expected_evidence_present")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "1 expected evidence artifact(s) are present" in check.detail
    assert "valid JSON objects" not in check.detail


def test_quality_audit_default_expected_evidence_covers_acceptance_pack_inputs(tmp_path):
    expected = {path.resolve() for path in _default_expected_evidence(tmp_path)}
    acceptance_inputs = {
        path.resolve()
        for path in _load_evidence(tmp_path)["paths"]
        if path.name != "STUDY-audit.json"
    }

    assert acceptance_inputs <= expected
    assert (tmp_path / "study" / "outputs" / "lightweight" / "store_stats_summary.json").resolve() in expected
    assert (tmp_path / "study" / "outputs" / "lightweight" / "typed_asset_details_query.json").resolve() in expected


def test_quality_audit_allows_default_queue_evidence_array(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    queue = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_queue.json"
    queue.parent.mkdir(parents=True)
    queue.write_text(
        json.dumps([{"item_id": "zip1", "kind": "project_zip", "content_hash": "sha256:zip1"}]),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[queue])
    check = next(item for item in report.checks if item.name == "expected_evidence_present")

    assert report.status == "pass"
    assert check.status == "pass"


def test_quality_audit_rejects_heavy_media_in_lightweight_queue(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    queue = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_queue.json"
    queue.parent.mkdir(parents=True)
    queue.write_text(
        json.dumps(
            [
                {"item_id": "zip1", "kind": "project_zip"},
                {"item_id": "video1", "kind": "video"},
                {"item_id": "audio1", "kind": "audio"},
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[queue])
    check = next(item for item in report.checks if item.name == "all_sources_queue_lightweight_scope")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "audio" in check.detail
    assert "video" in check.detail


def test_quality_audit_rejects_malformed_lightweight_queue_items(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    queue = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_queue.json"
    queue.parent.mkdir(parents=True)
    queue.write_text(
        json.dumps(
            [
                {"kind": "project_zip", "content_hash": "sha256:one"},
                {"item_id": "zip1", "kind": "project_zip"},
                {"item_id": "zip1", "kind": "project_file", "content_hash": "sha256:two"},
                {"item_id": "mystery1", "kind": "mystery", "content_hash": "sha256:three"},
                "not an object",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[queue])
    check = next(item for item in report.checks if item.name == "all_sources_queue_integrity")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "items[0].item_id must be a non-empty string" in check.detail
    assert "items[1].content_hash must be a non-empty string" in check.detail
    assert "duplicate item_id: zip1" in check.detail
    assert "items[3].kind is unsupported: mystery" in check.detail
    assert "items[4] must be an object" in check.detail


def test_quality_audit_rejects_queue_counts_that_exceed_summary_by_kind(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    evidence_dir = tmp_path / "study" / "outputs" / "lightweight"
    evidence_dir.mkdir(parents=True)
    summary = evidence_dir / "all_sources_summary.json"
    summary.write_text(
        json.dumps(
            {
                "total_files": 3,
                "by_kind": {"asset": 1, "project_zip": 1},
            }
        ),
        encoding="utf-8",
    )
    queue = evidence_dir / "all_sources_queue.json"
    queue.write_text(
        json.dumps(
            [
                {"item_id": "asset1", "kind": "asset", "content_hash": "sha256:asset1"},
                {"item_id": "asset2", "kind": "asset", "content_hash": "sha256:asset2"},
                {"item_id": "zip1", "kind": "project_zip", "content_hash": "sha256:zip1"},
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary, queue])
    check = next(item for item in report.checks if item.name == "all_sources_queue_summary_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "queue asset=2 exceeds summary asset=1" in check.detail


def test_quality_audit_cli_writes_json_and_markdown(tmp_path, capsys):
    source = tmp_path / "source"
    source.mkdir()
    (tmp_path / ".gitignore").write_text(
        "\n".join(
            [
                "outputs/",
                "study/work/",
                "study/store/*.sqlite",
                "study/store/*.sqlite-*",
                "study/cache/",
                "study/frames/",
            ]
        ),
        encoding="utf-8",
    )
    for evidence_path in _default_expected_evidence(tmp_path):
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        if evidence_path.name == "store_stats_summary.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "cards_total": 1,
                        "by_source_kind": {"project_file": 1},
                        "by_executable_confidence": {"high": 1},
                        "by_review_status": {"auto": 1},
                        "by_tool": {"UE5": 1},
                        "by_template": {"ue.material_lookdev": 1},
                        "asset_details_total": 1,
                        "cards_with_asset_details": 1,
                        "by_asset_detail_source": {"config": 1},
                        "by_asset_detail_inferred_type": {"map": 1},
                        "embedding_refs_total": 1,
                        "persisted_embeddings_total": 1,
                        "by_embedding_ref_provider": {"local-hash": 1},
                        "by_persisted_embedding_ref_provider": {"local-hash": 1},
                        "cards_missing_embedding_ref": 0,
                        "cards_missing_persisted_embedding": 0,
                        "feedback": {
                            "cards_with_feedback": 0,
                            "uses": 0,
                            "review_passes": 0,
                            "review_failures": 0,
                        },
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.name == "store_refresh_cards_summary.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "cards_total": 3,
                        "cards_refreshed": 2,
                        "cards_skipped": 1,
                        "cards_pruned": 0,
                        "refreshed_card_ids": ["project/water", "doc/vat"],
                        "pruned_card_ids": [],
                        "skipped": [{"card_id": "video/water", "reason": "unsupported source kind: video"}],
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.name == "g_liquigen_incremental_summary_first.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "scanned_files": 10,
                        "queue_count": 3,
                        "new_items": 3,
                        "skipped_existing": 0,
                        "cards_written": 2,
                        "assets_cataloged": 1,
                        "archives_done": 1,
                        "archives_blocked": 0,
                        "blocker_paths": [],
                        "state_path": "study/outputs/lightweight/state.json",
                        "queue_output": "study/outputs/lightweight/queue_first.json",
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.name == "g_liquigen_incremental_summary_second.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "scanned_files": 10,
                        "queue_count": 3,
                        "new_items": 0,
                        "skipped_existing": 3,
                        "cards_written": 0,
                        "assets_cataloged": 0,
                        "archives_done": 0,
                        "archives_blocked": 0,
                        "blocker_paths": [],
                        "state_path": "study/outputs/lightweight/state.json",
                        "queue_output": "study/outputs/lightweight/queue_second.json",
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.name == "typed_asset_details_query.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "query": "config entries",
                        "results": [
                            {
                                "card_id": "project/AzielArts_Material/be4b24c519e3",
                                "asset_details_total": 1,
                                "asset_details_filtered_total": 1,
                                "asset_details_truncated": False,
                                "asset_details": [
                                    {
                                        "reference": "/Game/Maps/L_Example.L_Example",
                                        "source": "config",
                                        "inferred_type": "map",
                                    }
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.name == "phase_v2_batch_process_mixed_summary.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "status": "partial",
                        "jobs_total": 2,
                        "jobs_selected": 2,
                        "max_jobs": 2,
                        "queue_json": "study/outputs/video/jobs.json",
                        "queue_output": "study/outputs/video/jobs_processed.json",
                        "status_counts": {"blocked": 1, "done": 1},
                        "job_summaries": [
                            {
                                "job_id": "video/lesson/done",
                                "status": "done",
                                "summary_path": "study/outputs/video/done.summary.json",
                                "card_id": "video/lesson/card",
                                "cost": {
                                    "video_minutes": 0.167,
                                    "frames_sampled": 0,
                                    "ocr_entries": 1,
                                    "vlm_calls": 0,
                                },
                                "blocker": None,
                                "blocker_path": None,
                            },
                            {
                                "job_id": "video/lesson/blocked",
                                "status": "blocked",
                                "summary_path": "study/outputs/video/blocked.summary.json",
                                "card_id": "",
                                "cost": {
                                    "video_minutes": 0.167,
                                    "frames_sampled": 0,
                                    "ocr_entries": 0,
                                    "vlm_calls": 0,
                                },
                                "blocker": "batch processing requires explicit transcript and OCR evidence",
                                "blocker_path": "study/outputs/blockers/video_lesson.md",
                            },
                        ],
                        "cost": {"video_minutes": 0.334, "frames_sampled": 0, "ocr_entries": 1, "vlm_calls": 0},
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.name == "VIDEO-V2-batch-acceptance-pack.md":
            evidence_path.write_text(
                "\n".join(
                    [
                        "# Video Phase V2 Batch Acceptance Pack",
                        "",
                        "| Gate | Status | Evidence |",
                        "| --- | --- | --- |",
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
        elif evidence_path.name == "all_sources_summary.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "total_files": 1,
                        "duplicates": 0,
                        "by_kind": {"project_zip": 1},
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.name == "all_sources_queue.json":
            evidence_path.write_text(
                json.dumps(
                    [
                        {
                            "item_id": "project-zip",
                            "kind": "project_zip",
                            "content_hash": "sha256:project-zip",
                            "status": "pending",
                        }
                    ]
                ),
                encoding="utf-8",
            )
        else:
            evidence_path.write_text("{}", encoding="utf-8")
    output = tmp_path / "audit.json"
    markdown_output = tmp_path / "audit.md"

    exit_code = cli.main(
        [
            "audit",
            "--project-root",
            str(tmp_path),
            "--source",
            str(source),
            "--output",
            str(output),
            "--markdown-output",
            str(markdown_output),
            "--json",
        ]
    )

    printed = json.loads(capsys.readouterr().out)
    payload = json.loads(output.read_text(encoding="utf-8"))
    markdown = markdown_output.read_text(encoding="utf-8")

    assert exit_code == 0
    assert printed["status"] == "pass"
    assert payload["status"] == "pass"
    assert any(check["name"] == "video_v2_batch_summary_consistent" for check in payload["checks"])
    assert any(check["name"] == "video_v2_batch_acceptance_pack_complete" for check in payload["checks"])
    video_pack_check = next(
        check for check in payload["checks"] if check["name"] == "video_v2_batch_acceptance_pack_complete"
    )
    assert (
        video_pack_check["detail"]
        == "Video V2 batch acceptance pack is complete and matches summary: BVSG1-BVSG7 pass; vlm_calls=0."
    )
    assert any(check["name"] == "incremental_summary_pair_consistent" for check in payload["checks"])
    assert any(check["name"] == "all_sources_queue_summary_consistent" for check in payload["checks"])
    assert any(check["name"] == "store_refresh_summary_consistent" for check in payload["checks"])
    assert any(check["name"] == "store_stats_observability_payload" for check in payload["checks"])
    assert any(check["name"] == "typed_asset_query_payload_compact" for check in payload["checks"])
    assert "Study Quality/IP Audit" in markdown
