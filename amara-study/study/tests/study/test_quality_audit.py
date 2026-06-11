import json

import pytest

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
        "optional_dependency_boundaries",
        "runtime_paths_under_study",
        "gitignore_runtime_ip_patterns",
        "expected_evidence_present",
    }
    dependency_check = next(item for item in report.checks if item.name == "optional_dependency_boundaries")
    assert dependency_check.status == "pass"
    assert "heavy optional static/dynamic imports are not loaded at module import time" in dependency_check.detail


def test_quality_audit_fails_on_top_level_heavy_optional_dependency_import(tmp_path):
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
    bad_module = tmp_path / "study" / "vision" / "bad_import.py"
    bad_module.parent.mkdir(parents=True)
    bad_module.write_text("import faster_whisper\n", encoding="utf-8")
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])
    check = next(item for item in report.checks if item.name == "optional_dependency_boundaries")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "bad_import.py imports faster_whisper at module import time" in check.detail


def test_quality_audit_fails_on_top_level_dynamic_heavy_optional_dependency_import(tmp_path):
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
    bad_module = tmp_path / "study" / "vision" / "bad_dynamic_import.py"
    bad_module.parent.mkdir(parents=True)
    bad_module.write_text(
        "\n".join(
            [
                "from importlib import import_module",
                "import_module('paddleocr')",
                "__import__('faster_whisper')",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])
    check = next(item for item in report.checks if item.name == "optional_dependency_boundaries")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "bad_dynamic_import.py imports paddleocr at module import time" in check.detail
    assert "bad_dynamic_import.py imports faster_whisper at module import time" in check.detail


def test_quality_audit_fails_on_top_level_dynamic_import_alias_assignment(tmp_path):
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
    bad_module = tmp_path / "study" / "vision" / "bad_dynamic_alias_import.py"
    bad_module.parent.mkdir(parents=True)
    bad_module.write_text(
        "\n".join(
            [
                "import importlib",
                "load_optional = importlib.import_module",
                "load_optional('paddleocr')",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])
    check = next(item for item in report.checks if item.name == "optional_dependency_boundaries")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "bad_dynamic_alias_import.py imports paddleocr at module import time" in check.detail


def test_quality_audit_allows_lazy_dynamic_heavy_optional_dependency_import(tmp_path):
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
    lazy_module = tmp_path / "study" / "vision" / "lazy_dynamic_import.py"
    lazy_module.parent.mkdir(parents=True)
    lazy_module.write_text(
        "\n".join(
            [
                "import importlib",
                "",
                "def load_ocr():",
                "    return importlib.import_module('paddleocr')",
                "",
                "def load_transcriber():",
                "    return __import__('faster_whisper')",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])
    check = next(item for item in report.checks if item.name == "optional_dependency_boundaries")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "lazy_dynamic_import.py" not in check.detail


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


def test_quality_audit_fails_when_blocker_report_contains_invalid_utf8(tmp_path):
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
    blocker = blockers / "invalid.md"
    blocker.write_bytes(
        "\n".join(
            [
                "# Blocker: invalid",
                "",
                "- source: `E:/source/file.hip`",
                "- kind: `project_zip`",
                "- content_hash: `sha256:abc`",
                "",
                "## Reason",
                "",
                "hython is unavailable",
                "",
            ]
        ).encode("utf-8")
        + b"\xff\n"
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])
    check = next(item for item in report.checks if item.name == "blocker_reports_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "invalid_text: " in check.detail
    assert "invalid.md" in check.detail
    assert "invalid UTF-8 at byte" in check.detail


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


def test_quality_audit_fails_when_sensitive_scan_encounters_invalid_utf8_json(tmp_path):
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
    good.write_text("{}", encoding="utf-8")
    corrupt = evidence_dir / "corrupt.json"
    corrupt.write_bytes(b'{"metadata": "\xff"}')
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[good])
    check = next(item for item in report.checks if item.name == "sensitive_evidence_redacted")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "invalid_json: " in check.detail
    assert "corrupt.json" in check.detail
    assert "invalid UTF-8 at byte" in check.detail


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


def test_quality_audit_fails_when_typed_asset_query_does_not_exercise_content_origin(tmp_path):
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[typed_asset_query])
    check = next(item for item in report.checks if item.name == "typed_asset_query_payload_compact")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "content_source" in check.detail


def test_quality_audit_fails_when_plugin_content_origin_omits_plugin_name(tmp_path):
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
                "query": "plugin texture",
                "results": [
                    {
                        "card_id": "project/PluginContent/example",
                        "asset_details_total": 1,
                        "asset_details_filtered_total": 1,
                        "asset_details_truncated": False,
                        "asset_details": [
                            {
                                "reference": "Plugins/FxPack/Content/Textures/T_Smoke.uasset",
                                "source": "content",
                                "content_source": "plugin",
                                "inferred_type": "texture",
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
    assert "plugin_name" in check.detail


def test_quality_audit_fails_when_typed_asset_query_disagrees_with_store_stats(tmp_path):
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
    typed_asset_query = evidence_dir / "typed_asset_details_query.json"
    typed_asset_query.write_text(
        json.dumps(
            {
                "query": "texture",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "asset_details_total": 3,
                        "asset_details_filtered_total": 2,
                        "asset_details_truncated": True,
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
    store_stats = evidence_dir / "store_stats_summary.json"
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"high": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.texture_material_pipeline": 1},
                "asset_details_total": 4,
                "cards_with_asset_details": 1,
                "by_asset_detail_source": {"content": 4},
                "by_asset_detail_content_source": {"project": 4},
                "by_asset_detail_plugin_name": {},
                "by_asset_detail_inferred_type": {"texture": 3, "material": 1},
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[typed_asset_query, store_stats])
    check = next(item for item in report.checks if item.name == "typed_asset_query_matches_store_stats")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "results[0].asset_details_total 3 != store stats asset_details_total 4" in check.detail
    assert (
        "results[0].asset_details_filtered_total 2 != store stats by_asset_detail_inferred_type.texture 3"
        in check.detail
    )


def test_quality_audit_accepts_typed_asset_query_matching_store_stats(tmp_path):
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
    typed_asset_query = evidence_dir / "typed_asset_details_query.json"
    typed_asset_query.write_text(
        json.dumps(
            {
                "query": "texture",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "asset_details_total": 4,
                        "asset_details_filtered_total": 3,
                        "asset_details_truncated": True,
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
    store_stats = evidence_dir / "store_stats_summary.json"
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"high": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.texture_material_pipeline": 1},
                "asset_details_total": 4,
                "cards_with_asset_details": 1,
                "by_asset_detail_source": {"content": 4},
                "by_asset_detail_content_source": {"project": 4},
                "by_asset_detail_plugin_name": {},
                "by_asset_detail_inferred_type": {"texture": 3, "material": 1},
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[typed_asset_query, store_stats])
    check = next(item for item in report.checks if item.name == "typed_asset_query_matches_store_stats")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "Typed asset query matches store stats: total=4; filtered texture=3; returned=1" in check.detail


def test_quality_audit_fails_when_plugin_asset_query_fixture_omits_plugin_name(tmp_path):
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
    plugin_asset_query = tmp_path / "study" / "outputs" / "lightweight" / "plugin_asset_details_query_fixture.json"
    plugin_asset_query.parent.mkdir(parents=True)
    plugin_asset_query.write_text(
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
                                "inferred_type": "niagara_system",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[plugin_asset_query])
    check = next((item for item in report.checks if item.name == "plugin_asset_query_fixture_compact"), None)

    assert check is not None
    assert report.status == "fail"
    assert check.status == "fail"
    assert "plugin_name" in check.detail


def test_quality_audit_accepts_compact_plugin_asset_query_fixture(tmp_path):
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
    plugin_asset_query = tmp_path / "study" / "outputs" / "lightweight" / "plugin_asset_details_query_fixture.json"
    plugin_asset_query.parent.mkdir(parents=True)
    plugin_asset_query.write_text(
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[plugin_asset_query])
    check = next(item for item in report.checks if item.name == "plugin_asset_query_fixture_compact")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "Plugin asset query fixture is compact" in check.detail


def test_quality_audit_fails_when_script_reference_query_payload_is_not_compact(tmp_path):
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
    script_query = tmp_path / "study" / "outputs" / "lightweight" / "g_liquigen_script_reference_details_query.json"
    script_query.parent.mkdir(parents=True)
    script_query.write_text(
        json.dumps(
            {
                "query": "WorldPartitionEditor",
                "results": [
                    {
                        "card_id": "project/AzielArts_Material/be4b24c519e3",
                        "project_graph": {"metadata": {"config_summary": {"entries_count": 191}}},
                        "assets": ["/Script/WorldPartitionEditor.WorldPartitionEditorSettings"],
                        "script_reference_details": [
                            {
                                "reference": "/Script/WorldPartitionEditor.WorldPartitionEditorSettings",
                                "source": "config",
                                "symbol": "WorldPartitionEditorSettings",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[script_query])
    check = next(item for item in report.checks if item.name == "script_reference_query_payload_compact")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "project_graph" in check.detail
    assert "assets" in check.detail
    assert "module" in check.detail


def test_quality_audit_accepts_compact_script_reference_query_payload(tmp_path):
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
    script_query = tmp_path / "study" / "outputs" / "lightweight" / "g_liquigen_script_reference_details_query.json"
    script_query.parent.mkdir(parents=True)
    script_query.write_text(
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[script_query])
    check = next(item for item in report.checks if item.name == "script_reference_query_payload_compact")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "Script reference query artifact is compact" in check.detail
    assert "1 script reference detail(s)" in check.detail
    assert "WorldPartitionEditor=1" in check.detail


def test_quality_audit_fails_when_script_reference_query_disagrees_with_store_stats(tmp_path):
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
    script_query = evidence_dir / "g_liquigen_script_reference_details_query.json"
    script_query.write_text(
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
    store_stats = evidence_dir / "store_stats_summary.json"
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"high": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.material_lookdev": 1},
                "asset_details_total": 0,
                "cards_with_asset_details": 0,
                "by_asset_detail_source": {},
                "by_asset_detail_content_source": {},
                "by_asset_detail_plugin_name": {},
                "by_asset_detail_inferred_type": {},
                "script_reference_details_total": 2,
                "cards_with_script_reference_details": 1,
                "by_script_reference_source": {"config": 2},
                "by_script_reference_module": {"Engine": 1, "WorldPartitionEditor": 1},
                "by_script_reference_domain": {"unknown": 2},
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[script_query, store_stats])
    check = next(item for item in report.checks if item.name == "script_reference_query_matches_store_stats")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "query script_reference_details count 1 != store stats script_reference_details_total 2" in check.detail
    assert "query by_script_reference_module counts WorldPartitionEditor=1" in check.detail


def test_quality_audit_accepts_script_reference_query_matching_store_stats(tmp_path):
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
    script_query = evidence_dir / "g_liquigen_script_reference_details_query.json"
    script_query.write_text(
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
                            },
                            {
                                "reference": "/Script/Engine.RendererSettings",
                                "source": "config",
                                "module": "Engine",
                                "symbol": "RendererSettings",
                            },
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    store_stats = evidence_dir / "store_stats_summary.json"
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"high": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.material_lookdev": 1},
                "asset_details_total": 0,
                "cards_with_asset_details": 0,
                "by_asset_detail_source": {},
                "by_asset_detail_content_source": {},
                "by_asset_detail_plugin_name": {},
                "by_asset_detail_inferred_type": {},
                "script_reference_details_total": 2,
                "cards_with_script_reference_details": 1,
                "by_script_reference_source": {"config": 2},
                "by_script_reference_module": {"Engine": 1, "WorldPartitionEditor": 1},
                "by_script_reference_domain": {"unknown": 2},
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[script_query, store_stats])
    check = next(item for item in report.checks if item.name == "script_reference_query_matches_store_stats")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "Script reference query matches store stats: 2 script reference detail(s)" in check.detail
    assert "modules: Engine=1, WorldPartitionEditor=1" in check.detail


def test_quality_audit_fails_when_uproject_manifest_origin_maps_are_inconsistent(tmp_path):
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
    manifest = tmp_path / "study" / "outputs" / "lightweight" / "g_liquigen_azielarts_uproject_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        json.dumps(
            {
                "metadata": {
                    "ue_assets_count": 4,
                    "ue_asset_content_source_summary": {"project": 3, "plugin": 1},
                    "ue_asset_plugin_name_summary": {},
                    "ue_asset_type_by_content_source": {"project": {"material": 3}, "plugin": {"niagara_system": 1}},
                    "ue_asset_type_by_plugin_name": {},
                }
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[manifest])
    check = next(item for item in report.checks if item.name == "ue_manifest_content_origin_summary")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "ue_asset_plugin_name_summary counts must sum to plugin content count" in check.detail


def test_quality_audit_reports_invalid_utf8_in_uproject_manifest_origin_gate(tmp_path):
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
    manifest = tmp_path / "study" / "outputs" / "lightweight" / "g_liquigen_azielarts_uproject_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_bytes(b'{"metadata":{"ue_assets_count":"\xff"}}')
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[manifest])
    check = next(item for item in report.checks if item.name == "ue_manifest_content_origin_summary")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "invalid JSON" in check.detail
    assert "invalid UTF-8 at byte" in check.detail


def test_quality_audit_accepts_uproject_manifest_content_origin_summaries(tmp_path):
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
    manifest = tmp_path / "study" / "outputs" / "lightweight" / "g_liquigen_azielarts_uproject_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        json.dumps(
            {
                "metadata": {
                    "ue_assets_count": 4,
                    "ue_asset_content_source_summary": {"project": 2, "plugin": 2},
                    "ue_asset_plugin_name_summary": {"FXTools": 2},
                    "ue_asset_type_by_content_source": {
                        "project": {"material": 1, "texture": 1},
                        "plugin": {"material": 1, "niagara_system": 1},
                    },
                    "ue_asset_type_by_plugin_name": {"FXTools": {"material": 1, "niagara_system": 1}},
                }
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[manifest])
    check = next(item for item in report.checks if item.name == "ue_manifest_content_origin_summary")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "plugin=2, project=2" in check.detail


def test_quality_audit_fails_when_store_content_origins_exceed_uproject_manifest(tmp_path):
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
    store_stats = evidence_dir / "store_stats_summary.json"
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"high": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.material_lookdev": 1},
                "asset_details_total": 6,
                "cards_with_asset_details": 1,
                "by_asset_detail_source": {"content": 6},
                "by_asset_detail_content_source": {"project": 4, "plugin": 2},
                "by_asset_detail_plugin_name": {"FXTools": 2},
                "by_asset_detail_inferred_type": {"texture": 6},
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
    manifest = evidence_dir / "g_liquigen_azielarts_uproject_manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "metadata": {
                    "ue_assets_count": 4,
                    "ue_asset_content_source_summary": {"project": 3, "plugin": 1},
                    "ue_asset_plugin_name_summary": {"FXTools": 1},
                    "ue_asset_type_by_content_source": {"project": {"texture": 3}, "plugin": {"texture": 1}},
                    "ue_asset_type_by_plugin_name": {"FXTools": {"texture": 1}},
                }
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[store_stats, manifest])
    check = next(item for item in report.checks if item.name == "store_content_origin_within_manifest")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "store content source project count 4 exceeds UE manifest count 3" in check.detail
    assert "store content source plugin count 2 exceeds UE manifest count 1" in check.detail
    assert "store plugin content FXTools count 2 exceeds UE manifest count 1" in check.detail


def test_quality_audit_accepts_store_content_origins_within_uproject_manifest(tmp_path):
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
    store_stats = evidence_dir / "store_stats_summary.json"
    store_stats.write_text(
        json.dumps(
            {
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"high": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.material_lookdev": 1},
                "asset_details_total": 3,
                "cards_with_asset_details": 1,
                "by_asset_detail_source": {"content": 3},
                "by_asset_detail_content_source": {"project": 2, "plugin": 1},
                "by_asset_detail_plugin_name": {"FXTools": 1},
                "by_asset_detail_inferred_type": {"texture": 3},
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
    manifest = evidence_dir / "g_liquigen_azielarts_uproject_manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "metadata": {
                    "ue_assets_count": 5,
                    "ue_asset_content_source_summary": {"project": 3, "plugin": 2},
                    "ue_asset_plugin_name_summary": {"FXTools": 2},
                    "ue_asset_type_by_content_source": {"project": {"texture": 3}, "plugin": {"texture": 2}},
                    "ue_asset_type_by_plugin_name": {"FXTools": {"texture": 2}},
                }
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[store_stats, manifest])
    check = next(item for item in report.checks if item.name == "store_content_origin_within_manifest")

    assert report.status == "pass"
    assert check.status == "pass"
    assert "content sources: plugin=1/2, project=2/3" in check.detail
    assert "plugin names: FXTools=1/2" in check.detail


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


def test_quality_audit_requires_asset_detail_content_source_distribution(tmp_path):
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
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"low": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.material_lookdev": 1},
                "asset_details_total": 2,
                "cards_with_asset_details": 1,
                "by_asset_detail_source": {"content": 2},
                "by_asset_detail_inferred_type": {"material": 1, "niagara_system": 1},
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[store_stats])
    check = next(item for item in report.checks if item.name == "store_stats_observability_payload")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "by_asset_detail_content_source must be an object" in check.detail


def test_quality_audit_requires_asset_detail_plugin_name_distribution(tmp_path):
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
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"low": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.material_lookdev": 1},
                "asset_details_total": 2,
                "cards_with_asset_details": 1,
                "by_asset_detail_source": {"content": 2},
                "by_asset_detail_content_source": {"plugin": 1, "project": 1},
                "by_asset_detail_inferred_type": {"material": 1, "niagara_system": 1},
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[store_stats])
    check = next(item for item in report.checks if item.name == "store_stats_observability_payload")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "by_asset_detail_plugin_name must be an object" in check.detail


def test_quality_audit_requires_script_reference_stats_distribution_when_present(tmp_path):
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
                "cards_total": 1,
                "by_source_kind": {"project_file": 1},
                "by_executable_confidence": {"low": 1},
                "by_review_status": {"auto": 1},
                "by_tool": {"UE5": 1},
                "by_template": {"ue.blueprint_setup": 1},
                "asset_details_total": 0,
                "cards_with_asset_details": 0,
                "by_asset_detail_source": {},
                "by_asset_detail_content_source": {},
                "by_asset_detail_plugin_name": {},
                "by_asset_detail_inferred_type": {},
                "script_reference_details_total": 2,
                "cards_with_script_reference_details": 2,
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[store_stats])
    check = next(item for item in report.checks if item.name == "store_stats_observability_payload")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "cards_with_script_reference_details cannot exceed cards_total" in check.detail
    assert "by_script_reference_source must be an object" in check.detail
    assert "by_script_reference_module must be an object" in check.detail
    assert "by_script_reference_domain must be an object" in check.detail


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


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_contains_invalid_utf8(tmp_path):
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
    pack.write_bytes(
        b"\xff\n"
        b"# Video Phase V2 Batch Acceptance Pack\n\n"
        b"| Gate | Status | Evidence |\n"
        b"| --- | --- | --- |\n"
        b"| `BVSG1` | `pass` | summary jobs_total=1 queue_items=1 |\n"
        b"| `BVSG2` | `pass` | jobs_selected=1 max_jobs=1 |\n"
        b"| `BVSG3` | `pass` | per-job summaries found=1/1 |\n"
        b"| `BVSG4` | `pass` | done cards found in store=1/1 |\n"
        b"| `BVSG5` | `pass` | status_counts={\"done\": 1} |\n"
        b"| `BVSG6` | `pass` | blocked jobs with blocker files=0/0 |\n"
        b"| `BVSG7` | `pass` | vlm_calls=0 |\n"
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[pack])
    check = next(item for item in report.checks if item.name == "video_v2_batch_acceptance_pack_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "invalid_text: " in check.detail
    assert "VIDEO-V2-batch-acceptance-pack.md" in check.detail
    assert "invalid UTF-8 at byte" in check.detail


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


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_repeats_bvsg_gate(tmp_path):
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
                "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                '| `BVSG5` | `blocked` | status_counts={"done": 2} |',
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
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
    assert "duplicate BVSG rows: BVSG5" in check.detail


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_has_malformed_bvsg_row(tmp_path):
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
                "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 | unexpected extra cell |",
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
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
    assert "malformed BVSG rows: BVSG4" in check.detail


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_has_unsupported_bvsg_row(tmp_path):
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
                "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
                "| `BVSG6` | `pass` | blocked jobs with blocker files=1/1 |",
                "| `BVSG7` | `pass` | vlm_calls=0 |",
                "| `BVSG8` | `pass` | unexpected future gate |",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary, pack])
    check = next(item for item in report.checks if item.name == "video_v2_batch_acceptance_pack_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "unsupported BVSG rows: BVSG8" in check.detail


def test_quality_audit_video_v2_batch_acceptance_pack_pass_evidence_includes_summary(tmp_path):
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
                "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
                "| `BVSG6` | `pass` | blocked jobs with blocker files=1/1 |",
                "| `BVSG7` | `pass` | vlm_calls=0 |",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary, pack])
    check = next(item for item in report.checks if item.name == "video_v2_batch_acceptance_pack_complete")

    assert report.status == "pass"
    assert check.status == "pass"
    assert check.evidence == [str(pack), str(summary)]


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_lacks_summary(tmp_path):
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
                "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
                "| `BVSG6` | `pass` | blocked jobs with blocker files=1/1 |",
                "| `BVSG7` | `pass` | vlm_calls=0 |",
            ]
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[pack])
    check = next(item for item in report.checks if item.name == "video_v2_batch_acceptance_pack_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "batch summary is required for BVSG comparison" in check.detail


def test_quality_audit_fails_when_video_v2_batch_acceptance_pack_missing_for_summary(tmp_path):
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
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary])
    check = next(item for item in report.checks if item.name == "video_v2_batch_acceptance_pack_complete")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "Video V2 batch acceptance pack is required when batch summary exists" in check.detail


def test_quality_audit_requires_video_v2_batch_pack_blocker_count_to_match_summary(tmp_path):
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
                "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
                "| `BVSG6` | `pass` | blocked jobs with blocker files=0/0 |",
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
    assert "BVSG6 evidence must match blocked jobs with blocker files=1/1" in check.detail


def test_quality_audit_requires_video_v2_batch_pack_job_and_card_counts_to_match_summary(tmp_path):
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
                "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
                "",
                "| Gate | Status | Evidence |",
                "| --- | --- | --- |",
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=1/1 |",
                "| `BVSG4` | `pass` | done cards found in store=0/0 |",
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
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
    assert "BVSG3 evidence must match per-job summaries found=2/2" in check.detail
    assert "BVSG4 evidence must match done cards found in store=1/1" in check.detail


def test_quality_audit_requires_video_v2_batch_pack_supplied_ocr_boundary(tmp_path):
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
                "| `BVSG1` | `pass` | summary jobs_total=2 queue_items=2 |",
                "| `BVSG2` | `pass` | jobs_selected=2 max_jobs=2 |",
                "| `BVSG3` | `pass` | per-job summaries found=2/2 |",
                "| `BVSG4` | `pass` | done cards found in store=1/1 |",
                '| `BVSG5` | `pass` | status_counts={"blocked": 1, "done": 1} |',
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
    assert "Batch cost must render supplied_ocr_entries=1" in check.detail
    assert "pack must state OCR entries are read from explicit local OCR JSON evidence" in check.detail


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


def test_quality_audit_fails_when_combined_asset_query_records_total_mismatches_catalogs(tmp_path):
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
    asteroid = {
        "asset_path": "/Game/AI_Assets/asteroid",
        "type": "StaticMeshCandidate",
        "source": {"path": "E:/assets/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    duplicate_asteroid = {
        **asteroid,
        "source": {"path": "study/work/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    fountain = {
        "asset_path": "/Game/AI_Assets/fountain",
        "type": "StaticMeshCandidate",
        "source": {"path": "study/work/fountain.fbx", "content_hash": "sha256:" + "b" * 64},
    }
    asteroids_catalog = evidence_dir / "asteroids_asset_catalog.json"
    all_sources_catalog = evidence_dir / "all_sources_asset_catalog.json"
    query = evidence_dir / "amara_local_all_sources_asset_query.json"
    asteroids_catalog.write_text(json.dumps([asteroid]), encoding="utf-8")
    all_sources_catalog.write_text(json.dumps([duplicate_asteroid, fountain]), encoding="utf-8")
    query.write_text(
        json.dumps(
            {
                "catalog_paths": [
                    "study/outputs/lightweight/asteroids_asset_catalog.json",
                    "study/outputs/lightweight/all_sources_asset_catalog.json",
                ],
                "records_total": 3,
                "query": "fountain fbx",
                "results": [fountain],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[query, asteroids_catalog, all_sources_catalog])
    check = next(item for item in report.checks if item.name == "combined_asset_catalog_query_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "records_total 3 != deduped catalog records 2" in check.detail


def test_quality_audit_counts_combined_asset_records_by_path_and_hash_not_hash_only(tmp_path):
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
    asteroid_lod0 = {
        "asset_path": "/Game/AI_Assets/asteroid_LOD0",
        "type": "StaticMeshCandidate",
        "source": {"path": "E:/assets/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    asteroid_lod1 = {
        "asset_path": "/Game/AI_Assets/asteroid_LOD1",
        "type": "StaticMeshCandidate",
        "source": {"path": "study/work/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    asteroids_catalog = evidence_dir / "asteroids_asset_catalog.json"
    all_sources_catalog = evidence_dir / "all_sources_asset_catalog.json"
    query = evidence_dir / "amara_local_all_sources_asset_query.json"
    asteroids_catalog.write_text(json.dumps([asteroid_lod0]), encoding="utf-8")
    all_sources_catalog.write_text(json.dumps([asteroid_lod1]), encoding="utf-8")
    query.write_text(
        json.dumps(
            {
                "catalog_paths": [
                    "study/outputs/lightweight/asteroids_asset_catalog.json",
                    "study/outputs/lightweight/all_sources_asset_catalog.json",
                ],
                "records_total": 1,
                "query": "asteroid fbx",
                "results": [asteroid_lod0],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[query, asteroids_catalog, all_sources_catalog])
    check = next(item for item in report.checks if item.name == "combined_asset_catalog_query_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "records_total 1 != deduped catalog records 2" in check.detail


def test_quality_audit_fails_when_combined_asset_query_repeats_catalog_path(tmp_path):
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
    fountain = {
        "asset_path": "/Game/AI_Assets/fountain",
        "type": "StaticMeshCandidate",
        "source": {"path": "study/work/fountain.fbx", "content_hash": "sha256:" + "b" * 64},
    }
    catalog = evidence_dir / "all_sources_asset_catalog.json"
    query = evidence_dir / "amara_local_all_sources_asset_query.json"
    catalog.write_text(json.dumps([fountain]), encoding="utf-8")
    query.write_text(
        json.dumps(
            {
                "catalog_paths": [
                    "study/outputs/lightweight/all_sources_asset_catalog.json",
                    "study/outputs/lightweight/all_sources_asset_catalog.json",
                ],
                "records_total": 1,
                "query": "fountain fbx",
                "results": [fountain],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[query, catalog])
    check = next(item for item in report.checks if item.name == "combined_asset_catalog_query_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "catalog_paths[1] duplicates referenced catalog" in check.detail


def test_quality_audit_fails_when_combined_asset_query_result_path_mismatches_catalog_hash(tmp_path):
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
    asteroid = {
        "asset_path": "/Game/AI_Assets/asteroid",
        "type": "StaticMeshCandidate",
        "source": {"path": "E:/assets/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    fountain = {
        "asset_path": "/Game/AI_Assets/fountain",
        "type": "StaticMeshCandidate",
        "source": {"path": "study/work/fountain.fbx", "content_hash": "sha256:" + "b" * 64},
    }
    spoofed_fountain = {**fountain, "asset_path": "/Game/AI_Assets/spoofed_fountain"}
    asteroids_catalog = evidence_dir / "asteroids_asset_catalog.json"
    all_sources_catalog = evidence_dir / "all_sources_asset_catalog.json"
    query = evidence_dir / "amara_local_all_sources_asset_query.json"
    asteroids_catalog.write_text(json.dumps([asteroid]), encoding="utf-8")
    all_sources_catalog.write_text(json.dumps([fountain]), encoding="utf-8")
    query.write_text(
        json.dumps(
            {
                "catalog_paths": [
                    "study/outputs/lightweight/asteroids_asset_catalog.json",
                    "study/outputs/lightweight/all_sources_asset_catalog.json",
                ],
                "records_total": 2,
                "query": "fountain fbx",
                "results": [spoofed_fountain],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[query, asteroids_catalog, all_sources_catalog])
    check = next(item for item in report.checks if item.name == "combined_asset_catalog_query_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "results[0].asset_path is not present for source.content_hash in referenced catalogs" in check.detail


def test_quality_audit_fails_when_combined_asset_query_result_type_mismatches_catalog_record(tmp_path):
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
    asteroid = {
        "asset_path": "/Game/AI_Assets/asteroid",
        "type": "StaticMeshCandidate",
        "source": {"path": "E:/assets/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    fountain = {
        "asset_path": "/Game/AI_Assets/fountain",
        "type": "StaticMeshCandidate",
        "source": {"path": "study/work/fountain.fbx", "content_hash": "sha256:" + "b" * 64},
    }
    spoofed_fountain = {**fountain, "type": "NiagaraSystemCandidate"}
    asteroids_catalog = evidence_dir / "asteroids_asset_catalog.json"
    all_sources_catalog = evidence_dir / "all_sources_asset_catalog.json"
    query = evidence_dir / "amara_local_all_sources_asset_query.json"
    asteroids_catalog.write_text(json.dumps([asteroid]), encoding="utf-8")
    all_sources_catalog.write_text(json.dumps([fountain]), encoding="utf-8")
    query.write_text(
        json.dumps(
            {
                "catalog_paths": [
                    "study/outputs/lightweight/asteroids_asset_catalog.json",
                    "study/outputs/lightweight/all_sources_asset_catalog.json",
                ],
                "records_total": 2,
                "query": "fountain fbx",
                "results": [spoofed_fountain],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[query, asteroids_catalog, all_sources_catalog])
    check = next(item for item in report.checks if item.name == "combined_asset_catalog_query_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "results[0].type does not match referenced catalog record" in check.detail


def test_quality_audit_fails_when_combined_asset_catalog_has_conflicting_types_for_same_record(tmp_path):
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
    asteroid = {
        "asset_path": "/Game/AI_Assets/asteroid",
        "type": "StaticMeshCandidate",
        "source": {"path": "E:/assets/asteroid.fbx", "content_hash": "sha256:" + "a" * 64},
    }
    fountain = {
        "asset_path": "/Game/AI_Assets/fountain",
        "type": "StaticMeshCandidate",
        "source": {"path": "study/work/fountain.fbx", "content_hash": "sha256:" + "b" * 64},
    }
    conflicting_fountain = {**fountain, "type": "NiagaraSystemCandidate"}
    asteroids_catalog = evidence_dir / "asteroids_asset_catalog.json"
    all_sources_catalog = evidence_dir / "all_sources_asset_catalog.json"
    query = evidence_dir / "amara_local_all_sources_asset_query.json"
    asteroids_catalog.write_text(json.dumps([asteroid, fountain]), encoding="utf-8")
    all_sources_catalog.write_text(json.dumps([conflicting_fountain]), encoding="utf-8")
    query.write_text(
        json.dumps(
            {
                "catalog_paths": [
                    "study/outputs/lightweight/asteroids_asset_catalog.json",
                    "study/outputs/lightweight/all_sources_asset_catalog.json",
                ],
                "records_total": 2,
                "query": "fountain fbx",
                "results": [fountain],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[query, asteroids_catalog, all_sources_catalog])
    check = next(item for item in report.checks if item.name == "combined_asset_catalog_query_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert (
        "referenced catalogs disagree on type for source.content_hash sha256:"
        + "b" * 64
        + " and asset_path /Game/AI_Assets/fountain"
    ) in check.detail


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
    sensitive_check = next(item for item in report.checks if item.name == "sensitive_evidence_redacted")

    assert report.status == "fail"
    assert check.status == "warn"
    assert "empty: " in check.detail
    assert "empty.json" in check.detail
    assert "invalid_json: " in check.detail
    assert "invalid.json" in check.detail
    assert "non_object: " in check.detail
    assert "array.json" in check.detail
    assert sensitive_check.status == "fail"
    assert "invalid_json: " in sensitive_check.detail
    assert "empty.json" in sensitive_check.detail
    assert "invalid.json" in sensitive_check.detail


def test_quality_audit_warns_when_expected_json_contains_invalid_utf8(tmp_path):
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
    invalid_utf8 = evidence_dir / "invalid_utf8.json"
    invalid_utf8.write_bytes(b'{"title": "\xff"}')
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[invalid_utf8])
    check = next(item for item in report.checks if item.name == "expected_evidence_present")
    sensitive_check = next(item for item in report.checks if item.name == "sensitive_evidence_redacted")

    assert report.status == "fail"
    assert check.status == "warn"
    assert "invalid_json: " in check.detail
    assert "invalid_utf8.json" in check.detail
    assert "invalid UTF-8 at byte" in check.detail
    assert sensitive_check.status == "fail"
    assert "invalid_json: " in sensitive_check.detail
    assert "invalid_utf8.json" in sensitive_check.detail
    assert "invalid UTF-8 at byte" in sensitive_check.detail


def test_quality_audit_warns_when_expected_markdown_contains_invalid_utf8(tmp_path):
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
    markdown.write_bytes(b"# Generic Evidence\n\xff\n")
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[markdown])
    check = next(item for item in report.checks if item.name == "expected_evidence_present")

    assert report.status == "warn"
    assert check.status == "warn"
    assert "invalid_text: " in check.detail
    assert "generic-evidence.md" in check.detail
    assert "invalid UTF-8 at byte" in check.detail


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
    assert (
        tmp_path / "study" / "outputs" / "lightweight" / "plugin_asset_details_query_fixture.json"
    ).resolve() in expected
    assert (
        tmp_path / "study" / "outputs" / "lightweight" / "g_liquigen_script_reference_details_query.json"
    ).resolve() in expected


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


def test_quality_audit_reports_invalid_utf8_in_queue_summary_consistency_gate(tmp_path):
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
    summary.write_text(json.dumps({"total_files": 1, "by_kind": {"asset": 1}}), encoding="utf-8")
    queue = evidence_dir / "all_sources_queue.json"
    queue.write_bytes(b'[{"item_id":"asset_\xff","kind":"asset","content_hash":"sha256:asset"}]')
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary, queue])
    check = next(item for item in report.checks if item.name == "all_sources_queue_summary_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "all_sources_queue is invalid JSON" in check.detail
    assert "invalid UTF-8 at byte" in check.detail


def test_quality_audit_fails_when_all_sources_archive_summary_is_inconsistent(tmp_path):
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
    archive_dir = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_archive_reports"
    archive_dir.mkdir(parents=True)
    summary = archive_dir / "summary.json"
    summary.write_text(
        json.dumps(
            {
                "archives_total": 3,
                "archives_done": 2,
                "archives_blocked": 2,
                "cards_written": 3,
                "assets_cataloged": 1,
                "blocker_paths": ["study/outputs/blockers/missing.md"],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary])
    check = next(item for item in report.checks if item.name == "all_sources_archive_summary_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "archives_done + archives_blocked must equal archives_total" in check.detail
    assert "cards_written cannot exceed archives_done" in check.detail
    assert "blocker_paths[0] does not resolve to a non-empty blocker report" in check.detail


def test_quality_audit_accepts_all_sources_archive_summary_with_existing_blockers(tmp_path):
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
    blocker = tmp_path / "study" / "outputs" / "blockers" / "blocked-archive.md"
    blocker.parent.mkdir(parents=True)
    blocker.write_text(
        "\n".join(
            [
                "# Ingest Blocker",
                "",
                "- source: `E:/source/archive.zip`",
                "- kind: `project_zip`",
                "- content_hash: `sha256:abc`",
                "- reason: missing hython",
            ]
        ),
        encoding="utf-8",
    )
    archive_dir = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_archive_reports"
    archive_dir.mkdir(parents=True)
    summary = archive_dir / "summary.json"
    summary.write_text(
        json.dumps(
            {
                "archives_total": 3,
                "archives_done": 2,
                "archives_blocked": 1,
                "cards_written": 2,
                "assets_cataloged": 4,
                "blocker_paths": ["study/outputs/blockers/blocked-archive.md"],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[summary])
    check = next(item for item in report.checks if item.name == "all_sources_archive_summary_consistent")

    assert check.status == "pass"
    assert "All-source archive summary is consistent: 2/3 done; 1 blocked; 2 cards; 4 assets; blocker reports=1." in check.detail


def test_quality_audit_fails_when_all_sources_archive_reports_do_not_roll_up_to_summary(tmp_path):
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
    blocker = tmp_path / "study" / "outputs" / "blockers" / "no-card.md"
    blocker.parent.mkdir(parents=True)
    blocker.write_text(
        "\n".join(
            [
                "# Ingest Blocker",
                "",
                "- source: `E:/source/no-card.zip`",
                "- kind: `project_zip`",
                "- content_hash: `sha256:no-card`",
                "- reason: no lightweight project or document files found in archive",
            ]
        ),
        encoding="utf-8",
    )
    archive_dir = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_archive_reports"
    archive_dir.mkdir(parents=True)
    (archive_dir / "summary.json").write_text(
        json.dumps(
            {
                "archives_total": 2,
                "archives_done": 2,
                "archives_blocked": 0,
                "cards_written": 2,
                "assets_cataloged": 1,
                "blocker_paths": [],
            }
        ),
        encoding="utf-8",
    )
    (archive_dir / "done.archive_report.json").write_text(
        json.dumps(
            {
                "item": {"item_id": "done", "kind": "project_zip", "content_hash": "sha256:done"},
                "status": "done",
                "card_ids": ["project/water"],
                "assets": [],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    (archive_dir / "no-card.archive_report.json").write_text(
        json.dumps(
            {
                "item": {"item_id": "no-card", "kind": "project_zip", "content_hash": "sha256:no-card"},
                "status": "done",
                "card_ids": [],
                "assets": [],
                "blockers": ["study/outputs/blockers/no-card.md"],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[archive_dir / "summary.json"])
    check = next(item for item in report.checks if item.name == "all_sources_archive_reports_rollup_consistent")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "rollup archives_done 1 != summary archives_done 2" in check.detail
    assert "rollup archives_blocked 1 != summary archives_blocked 0" in check.detail
    assert "rollup cards_written 1 != summary cards_written 2" in check.detail
    assert "rollup assets_cataloged 0 != summary assets_cataloged 1" in check.detail
    assert "report blocker refs do not match summary blocker_paths" in check.detail


def test_quality_audit_accepts_all_sources_archive_reports_that_roll_up_to_summary(tmp_path):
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
    blocker = tmp_path / "study" / "outputs" / "blockers" / "no-card.md"
    blocker.parent.mkdir(parents=True)
    blocker.write_text(
        "\n".join(
            [
                "# Ingest Blocker",
                "",
                "- source: `E:/source/no-card.zip`",
                "- kind: `project_zip`",
                "- content_hash: `sha256:no-card`",
                "- reason: no lightweight project or document files found in archive",
            ]
        ),
        encoding="utf-8",
    )
    archive_dir = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_archive_reports"
    archive_dir.mkdir(parents=True)
    (archive_dir / "summary.json").write_text(
        json.dumps(
            {
                "archives_total": 2,
                "archives_done": 1,
                "archives_blocked": 1,
                "cards_written": 1,
                "assets_cataloged": 1,
                "blocker_paths": ["study/outputs/blockers/no-card.md"],
            }
        ),
        encoding="utf-8",
    )
    (archive_dir / "done.archive_report.json").write_text(
        json.dumps(
            {
                "item": {"item_id": "done", "kind": "project_zip", "content_hash": "sha256:done"},
                "status": "done",
                "card_ids": ["project/water"],
                "assets": [{"asset_path": "/Game/AI_Assets/water"}],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    (archive_dir / "no-card.archive_report.json").write_text(
        json.dumps(
            {
                "item": {"item_id": "no-card", "kind": "project_zip", "content_hash": "sha256:no-card"},
                "status": "done",
                "card_ids": [],
                "assets": [],
                "blockers": ["study/outputs/blockers/no-card.md"],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[archive_dir / "summary.json"])
    check = next(item for item in report.checks if item.name == "all_sources_archive_reports_rollup_consistent")

    assert check.status == "pass"
    assert (
        "All-source archive reports roll up to summary: reports=2; effective_done=1; "
        "effective_blocked=1; cards=1; assets=1; blocker refs=1."
    ) in check.detail


def test_quality_audit_fails_when_current_archive_has_stale_unreferenced_blocker(tmp_path):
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
    blocker = tmp_path / "study" / "outputs" / "blockers" / "asset-only.md"
    blocker.parent.mkdir(parents=True)
    blocker.write_text(
        "\n".join(
            [
                "# Ingest Blocker",
                "",
                "- source: `E:/source/asset-only.zip`",
                "- kind: `project_zip`",
                "- content_hash: `sha256:asset-only`",
                "- reason: no lightweight project or document files found in archive",
            ]
        ),
        encoding="utf-8",
    )
    archive_dir = tmp_path / "study" / "outputs" / "lightweight" / "all_sources_archive_reports"
    archive_dir.mkdir(parents=True)
    (archive_dir / "summary.json").write_text(
        json.dumps(
            {
                "archives_total": 1,
                "archives_done": 1,
                "archives_blocked": 0,
                "cards_written": 0,
                "assets_cataloged": 1,
                "blocker_paths": [],
            }
        ),
        encoding="utf-8",
    )
    (archive_dir / "asset-only.archive_report.json").write_text(
        json.dumps(
            {
                "item": {
                    "item_id": "asset-only",
                    "kind": "project_zip",
                    "path": "E:/source/asset-only.zip",
                    "content_hash": "sha256:asset-only",
                },
                "status": "done",
                "card_ids": [],
                "assets": [{"asset_path": "/Game/AI_Assets/NM_Lightning"}],
                "blockers": [],
            }
        ),
        encoding="utf-8",
    )
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[archive_dir / "summary.json"])
    check = next(item for item in report.checks if item.name == "archive_blocker_reports_current")

    assert report.status == "fail"
    assert check.status == "fail"
    assert "asset-only.md is stale for current archive report asset-only.archive_report.json" in check.detail


@pytest.mark.parametrize(
    ("relative_path", "check_names", "payload"),
    [
        (
            "study/outputs/lightweight/all_sources_queue.json",
            ["all_sources_queue_lightweight_scope", "all_sources_queue_integrity"],
            b'[{"item_id":"asset_\xff","kind":"asset","content_hash":"sha256:asset"}]',
        ),
        (
            "study/outputs/lightweight/typed_asset_details_query.json",
            ["typed_asset_query_payload_compact"],
            (
                b'{"query":"texture_\xff","results":[{"card_id":"project/AzielArts_Material/be4b24c519e3",'
                b'"asset_details_total":1,"asset_details_filtered_total":1,"asset_details_truncated":false,'
                b'"asset_details":[{"reference":"Content/Textures/T_Ripple.uasset","source":"content",'
                b'"content_source":"project","inferred_type":"texture"}]}]}'
            ),
        ),
        (
            "study/outputs/lightweight/store_refresh_cards_summary.json",
            ["store_refresh_summary_consistent"],
            (
                b'{"cards_total":1,"cards_refreshed":1,"cards_skipped":0,"cards_pruned":0,'
                b'"refreshed_card_ids":["card_\xff"],"pruned_card_ids":[],"skipped":[]}'
            ),
        ),
        (
            "study/outputs/lightweight/store_stats_summary.json",
            ["store_stats_observability_payload"],
            (
                b'{"cards_total":1,"by_source_kind":{"project_file":1},"by_executable_confidence":{"low":1},'
                b'"by_review_status":{"auto":1},"by_tool":{"UE5":1},"by_template":{"ue.material_lookdev":1},'
                b'"asset_details_total":1,"cards_with_asset_details":1,"by_asset_detail_source":{"content":1},'
                b'"by_asset_detail_content_source":{"project":1},"by_asset_detail_plugin_name":{},'
                b'"by_asset_detail_inferred_type":{"texture":1},"embedding_refs_total":1,'
                b'"persisted_embeddings_total":1,"by_embedding_ref_provider":{"local-\xff":1},'
                b'"by_persisted_embedding_ref_provider":{"local-hash":1},"cards_missing_embedding_ref":0,'
                b'"cards_missing_persisted_embedding":0,'
                b'"feedback":{"cards_with_feedback":0,"uses":0,"review_passes":0,"review_failures":0}}'
            ),
        ),
        (
            "study/outputs/video/phase_v2_batch_process_mixed_summary.json",
            ["video_v2_batch_summary_consistent"],
            (
                b'{"status":"complete","jobs_total":1,"jobs_selected":1,"max_jobs":1,'
                b'"job_summaries":[{"job_id":"job_\xff","status":"done","summary_path":"summary.json",'
                b'"card_id":"card","cost":{"video_minutes":0,"frames_sampled":0,"ocr_entries":0,"vlm_calls":0}}],'
                b'"status_counts":{"done":1},'
                b'"cost":{"video_minutes":0,"frames_sampled":0,"ocr_entries":0,"vlm_calls":0}}'
            ),
        ),
    ],
)
def test_quality_audit_reports_invalid_utf8_in_json_gate_payloads(tmp_path, relative_path, check_names, payload):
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
    evidence = tmp_path / relative_path
    evidence.parent.mkdir(parents=True)
    evidence.write_bytes(payload)
    settings = StudySettings.from_project_root(tmp_path, source_dirs=[source])

    report = run_quality_audit(settings, expected_evidence=[evidence])

    assert report.status == "fail"
    for check_name in check_names:
        check = next(item for item in report.checks if item.name == check_name)
        assert check.status == "fail"
        assert "invalid" in check.detail
        assert "invalid UTF-8 at byte" in check.detail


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
                        "asset_details_total": 2,
                        "cards_with_asset_details": 1,
                        "by_asset_detail_source": {"content": 1, "config": 1},
                        "by_asset_detail_content_source": {"project": 1},
                        "by_asset_detail_plugin_name": {},
                        "by_asset_detail_inferred_type": {"texture": 1, "map": 1},
                        "script_reference_details_total": 1,
                        "cards_with_script_reference_details": 1,
                        "by_script_reference_source": {"config": 1},
                        "by_script_reference_module": {"WorldPartitionEditor": 1},
                        "by_script_reference_domain": {"unknown": 1},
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
        elif evidence_path.name == "g_liquigen_script_reference_details_query.json":
            evidence_path.write_text(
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
        elif evidence_path.name == "plugin_asset_details_query_fixture.json":
            evidence_path.write_text(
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
        elif evidence_path.name == "g_liquigen_azielarts_uproject_manifest.json":
            evidence_path.write_text(
                json.dumps(
                    {
                        "metadata": {
                            "ue_assets_count": 3,
                            "ue_asset_content_source_summary": {"plugin": 1, "project": 2},
                            "ue_asset_plugin_name_summary": {"FXTools": 1},
                            "ue_asset_type_by_content_source": {
                                "plugin": {"niagara_system": 1},
                                "project": {"material": 1, "texture": 1},
                            },
                            "ue_asset_type_by_plugin_name": {"FXTools": {"niagara_system": 1}},
                        }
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
                        "- Batch cost: video_minutes=0.334, supplied_ocr_entries=1, vlm_calls=0.",
                        "- OCR entries are read from explicit local OCR JSON evidence; no OCR engine is run by this pack.",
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
        elif evidence_path.name == "amara_local_all_sources_asset_query.json":
            asset = {
                "asset_path": "/Game/AI_Assets/fountain",
                "type": "StaticMeshCandidate",
                "source": {"content_hash": "sha256:fountain"},
            }
            (evidence_path.parent / "asteroids_asset_catalog.json").write_text(
                json.dumps([asset]),
                encoding="utf-8",
            )
            (evidence_path.parent / "all_sources_asset_catalog.json").write_text(
                json.dumps([]),
                encoding="utf-8",
            )
            evidence_path.write_text(
                json.dumps(
                    {
                        "catalog_paths": [
                            "study/outputs/lightweight/asteroids_asset_catalog.json",
                            "study/outputs/lightweight/all_sources_asset_catalog.json",
                        ],
                        "records_total": 1,
                        "query": "fountain fbx",
                        "results": [asset],
                    }
                ),
                encoding="utf-8",
            )
        elif evidence_path.parent.name == "all_sources_archive_reports":
            evidence_path.write_text(
                json.dumps(
                    {
                        "archives_total": 1,
                        "archives_done": 1,
                        "archives_blocked": 0,
                        "cards_written": 1,
                        "assets_cataloged": 2,
                        "blocker_paths": [],
                    }
                ),
                encoding="utf-8",
            )
            (evidence_path.parent / "project-zip.archive_report.json").write_text(
                json.dumps(
                    {
                        "item": {
                            "item_id": "project-zip",
                            "kind": "project_zip",
                            "content_hash": "sha256:project-zip",
                        },
                        "status": "done",
                        "card_ids": ["project/water"],
                        "assets": [{"asset_path": "/Game/AI_Assets/water"}, {"asset_path": "/Game/AI_Assets/ripple"}],
                        "blockers": [],
                    }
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
        == "Video V2 batch acceptance pack is complete and matches summary: "
        "BVSG1-BVSG7 pass; summary-matched evidence; vlm_calls=0; supplied_ocr_entries rendered."
    )
    assert any(check["name"] == "incremental_summary_pair_consistent" for check in payload["checks"])
    assert any(check["name"] == "all_sources_queue_summary_consistent" for check in payload["checks"])
    assert any(check["name"] == "all_sources_archive_summary_consistent" for check in payload["checks"])
    assert any(check["name"] == "all_sources_archive_reports_rollup_consistent" for check in payload["checks"])
    archive_blocker_current_check = next(
        check for check in payload["checks"] if check["name"] == "archive_blocker_reports_current"
    )
    assert "lightweight archive report directories" in archive_blocker_current_check["detail"]
    assert "report_dirs=1; reports=1; blocker_files=0" in archive_blocker_current_check["detail"]
    assert any(check["name"] == "store_refresh_summary_consistent" for check in payload["checks"])
    assert any(check["name"] == "store_stats_observability_payload" for check in payload["checks"])
    assert any(check["name"] == "typed_asset_query_payload_compact" for check in payload["checks"])
    assert any(check["name"] == "typed_asset_query_matches_store_stats" for check in payload["checks"])
    assert any(check["name"] == "script_reference_query_payload_compact" for check in payload["checks"])
    assert any(check["name"] == "script_reference_query_matches_store_stats" for check in payload["checks"])
    assert any(check["name"] == "store_content_origin_within_manifest" for check in payload["checks"])
    combined_asset_check = next(
        check for check in payload["checks"] if check["name"] == "combined_asset_catalog_query_consistent"
    )
    assert "unique_catalog_paths=2" in combined_asset_check["detail"]
    assert "deduped_records=1 path/hash record(s)" in combined_asset_check["detail"]
    assert "Study Quality/IP Audit" in markdown
