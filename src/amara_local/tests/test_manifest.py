import json

import pytest

from amara_local.manifest import RunManifest


def make_manifest(trace_id="trace-a", mode="dry_run"):
    return RunManifest(
        trace_id=trace_id,
        mode=mode,
        shot_id="shot-001",
        plan_path="plans/shot-001.json",
        tool_calls=[{"tool": "apply_plan", "status": "ok"}],
        writes=[{"path": "/Game/AI_Drafts/Shot001/FX", "asserted_scope": True}],
        screenshots=["outputs/trace-a/screenshots/shot-001.png"],
        rollback={"available": True, "path": "outputs/trace-a/rollback.json"},
        blockers=[],
        human_review=["confirm timing"],
    )


def test_manifest_round_trips_all_fields(tmp_path):
    manifest = make_manifest()
    path = tmp_path / "outputs" / manifest.trace_id / "manifest.json"

    manifest.to_json(path)

    assert RunManifest.from_json(path) == manifest


def test_manifest_rejects_illegal_mode():
    with pytest.raises(ValueError):
        make_manifest(mode="preview")


def test_manifest_requires_all_fields():
    with pytest.raises(TypeError):
        RunManifest(trace_id="trace-a", mode="dry_run")


def test_manifest_json_file_can_be_read_back(tmp_path):
    manifest = make_manifest()
    path = tmp_path / "outputs" / manifest.trace_id / "manifest.json"

    manifest.to_json(path)

    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    assert payload["trace_id"] == manifest.trace_id
    assert payload["writes"] == manifest.writes


def test_distinct_trace_ids_remain_distinct_after_round_trip(tmp_path):
    first = make_manifest(trace_id="trace-a")
    second = make_manifest(trace_id="trace-b", mode="execute")
    first_path = tmp_path / "outputs" / first.trace_id / "manifest.json"
    second_path = tmp_path / "outputs" / second.trace_id / "manifest.json"

    first.to_json(first_path)
    second.to_json(second_path)

    assert RunManifest.from_json(first_path).trace_id == "trace-a"
    assert RunManifest.from_json(second_path).trace_id == "trace-b"
    assert RunManifest.from_json(first_path) != RunManifest.from_json(second_path)
