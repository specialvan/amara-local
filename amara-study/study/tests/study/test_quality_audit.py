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
    evidence_dir = tmp_path / "study" / "outputs" / "video"
    evidence_dir.mkdir(parents=True)
    markdown = evidence_dir / "VIDEO-V2-batch-acceptance-pack.md"
    markdown.write_text("# Video Phase V2 Batch Acceptance Pack\n", encoding="utf-8")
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
    assert "Study Quality/IP Audit" in markdown
