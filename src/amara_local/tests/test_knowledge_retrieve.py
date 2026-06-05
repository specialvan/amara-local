import logging

from amara_local.knowledge import retrieve


class StubQueryResult:
    def __init__(self, payload):
        self.payload = payload
        self.include_payload_values = []

    def to_dict(self, *, include_payload):
        self.include_payload_values.append(include_payload)
        result = {"id": self.payload["id"], "title": self.payload["title"]}
        if include_payload:
            result["payload"] = self.payload
        return result


def test_retrieve_techniques_returns_card_dicts_and_passes_limit(monkeypatch, tmp_path):
    store_db = tmp_path / "study.sqlite"
    first = StubQueryResult({"id": "card-1", "title": "Anticipation"})
    second = StubQueryResult({"id": "card-2", "title": "Follow Through"})
    calls = []

    def fake_query_cards(received_store_db, query, *, limit):
        calls.append((received_store_db, query, limit))
        return [first, second]

    monkeypatch.setattr(retrieve, "query_cards", fake_query_cards)

    cards = retrieve.retrieve_techniques(
        "motion timing",
        store_db=store_db,
        limit=2,
    )

    assert cards == [
        {
            "id": "card-1",
            "title": "Anticipation",
            "payload": {"id": "card-1", "title": "Anticipation"},
        },
        {
            "id": "card-2",
            "title": "Follow Through",
            "payload": {"id": "card-2", "title": "Follow Through"},
        },
    ]
    assert calls == [(store_db, "motion timing", 2)]
    assert first.include_payload_values == [True]
    assert second.include_payload_values == [True]


def test_retrieve_techniques_passes_include_payload_false(monkeypatch, tmp_path):
    result = StubQueryResult({"id": "card-3", "title": "Camera Arc"})

    def fake_query_cards(received_store_db, query, *, limit):
        return [result]

    monkeypatch.setattr(retrieve, "query_cards", fake_query_cards)

    cards = retrieve.retrieve_techniques(
        "camera motion",
        store_db=tmp_path / "study.sqlite",
        include_payload=False,
    )

    assert cards == [{"id": "card-3", "title": "Camera Arc"}]
    assert result.include_payload_values == [False]


def test_retrieve_techniques_logs_warning_and_returns_empty_list_on_query_error(
    monkeypatch,
    tmp_path,
    caplog,
):
    def fake_query_cards(received_store_db, query, *, limit):
        raise RuntimeError("study store unavailable")

    monkeypatch.setattr(retrieve, "query_cards", fake_query_cards)

    with caplog.at_level(logging.WARNING):
        cards = retrieve.retrieve_techniques(
            "lighting",
            store_db=tmp_path / "missing.sqlite",
            limit=4,
        )

    assert cards == []
    assert "study store unavailable" in caplog.text
