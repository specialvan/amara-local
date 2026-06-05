import json

from amara_local.knowledge.ingest import build_ingest_request


def test_build_ingest_request_records_sources_and_missing_blockers(tmp_path):
    existing_video = tmp_path / "tutorial.mp4"
    existing_video.write_bytes(b"video")
    missing_video = tmp_path / "missing.mp4"

    request = build_ingest_request(
        sources=[existing_video, missing_video],
        store_db=tmp_path / "study.sqlite",
        output_path=tmp_path / "requests" / "kb-ingest.json",
        trace_id="trace-kb-001",
        embedding_provider="local",
    )

    assert request == {
        "request_type": "amara_local.kb_ingest_handoff",
        "trace_id": "trace-kb-001",
        "status": "blocked",
        "embedding_provider": "local",
        "store_db": str(tmp_path / "study.sqlite"),
        "output_path": str(tmp_path / "requests" / "kb-ingest.json"),
        "sources": [
            {
                "path": str(existing_video),
                "exists": True,
                "extension": ".mp4",
            },
            {
                "path": str(missing_video),
                "exists": False,
                "extension": ".mp4",
            },
        ],
        "blockers": [f"source not found: {missing_video}"],
        "next_step": "Run the Study ingest producer with these sources, then query the resulting store from amara_local.",
    }
    json.dumps(request)

