import json

from study import cli
from study.feedback.learning import record_feedback
from study.store.models import TechniqueCard
from study.store.retrieval import query_cards
from study.store.sqlite_store import StudyStore


def test_feedback_boosts_matching_card_ranking_and_marks_curated(tmp_path):
    store_db = tmp_path / "study.sqlite"
    store = StudyStore(store_db)
    store.initialize()
    first = _card("doc/a", "Alpha Water")
    second = _card("doc/b", "Beta Water")
    store.upsert_card(first)
    store.upsert_card(second)

    before = [result.card.card_id for result in query_cards(store_db, "water", limit=2)]
    record_feedback(
        store_db,
        card_id=second.card_id,
        template_id="niagara.water_attack",
        used=True,
        review_passed=True,
        note="passed local review",
    )
    after_results = query_cards(store_db, "water", limit=2)
    reloaded = StudyStore(store_db).get_card(second.card_id)

    assert before == [first.card_id, second.card_id]
    assert [result.card.card_id for result in after_results] == [second.card_id, first.card_id]
    assert after_results[0].feedback_score > 0
    assert reloaded is not None
    assert reloaded.review_status == "curated"


def test_feedback_failures_apply_bounded_penalty_without_hiding_matching_cards(tmp_path):
    store_db = tmp_path / "study.sqlite"
    store = StudyStore(store_db)
    store.initialize()
    first = _card("doc/a", "Alpha Water")
    second = _card("doc/b", "Beta Water")
    store.upsert_card(first)
    store.upsert_card(second)
    for index in range(50):
        store.record_feedback(
            second.card_id,
            template_id="niagara.water_attack",
            used=False,
            review_passed=False,
            note=f"failed local review {index}",
        )

    results = query_cards(store_db, "water", limit=2)

    assert [result.card.card_id for result in results] == [first.card_id, second.card_id]
    assert results[1].feedback_score == -5.0
    assert results[1].score > -10.0


def test_feedback_cli_records_event_and_outputs_summary(tmp_path, capsys):
    store_db = tmp_path / "study.sqlite"
    store = StudyStore(store_db)
    store.initialize()
    card = _card("doc/water", "Water Attack")
    store.upsert_card(card)

    exit_code = cli.main(
        [
            "feedback",
            "record",
            "--store-db",
            str(store_db),
            "--card-id",
            card.card_id,
            "--template-id",
            "niagara.water_attack",
            "--used",
            "--review-passed",
            "--note",
            "usable",
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    summary = StudyStore(store_db).get_feedback_summary(card.card_id)

    assert exit_code == 0
    assert payload["card_id"] == card.card_id
    assert payload["uses"] == 1
    assert payload["review_passes"] == 1
    assert summary["template_ids"] == ["niagara.water_attack"]


def _card(card_id: str, title: str) -> TechniqueCard:
    return TechniqueCard(
        card_id=card_id,
        title=title,
        source={"path": title, "kind": "doc"},
        content_hash=f"sha256:{card_id}",
        technique_tags=["doc.lightweight"],
        narration=[{"t": "doc", "text": f"{title} reusable water technique"}],
        executable_confidence="low",
    )
