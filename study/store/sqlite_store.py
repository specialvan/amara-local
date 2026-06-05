"""SQLite persistence for cards and local vector references."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from study.store.models import TechniqueCard


class StudyStore:
    """Small SQLite-backed store for early Study tasks."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS technique_cards (
                    card_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS card_embeddings (
                    card_id TEXT PRIMARY KEY,
                    vector_json TEXT NOT NULL,
                    FOREIGN KEY(card_id) REFERENCES technique_cards(card_id)
                )
                """
            )
            self._create_feedback_table(connection)

    def upsert_card(self, card: TechniqueCard, *, embedding: list[float] | None = None) -> None:
        payload_json = card.model_dump_json()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO technique_cards(card_id, payload_json)
                VALUES(?, ?)
                ON CONFLICT(card_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (card.card_id, payload_json),
            )
            if embedding is not None:
                connection.execute(
                    """
                    INSERT INTO card_embeddings(card_id, vector_json)
                    VALUES(?, ?)
                    ON CONFLICT(card_id) DO UPDATE SET vector_json = excluded.vector_json
                    """,
                    (card.card_id, json.dumps(embedding)),
                )

    def get_card(self, card_id: str) -> TechniqueCard | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload_json FROM technique_cards WHERE card_id = ?",
                (card_id,),
            ).fetchone()
        if row is None:
            return None
        return TechniqueCard.model_validate_json(str(row["payload_json"]))

    def get_embedding(self, card_id: str) -> list[float] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT vector_json FROM card_embeddings WHERE card_id = ?",
                (card_id,),
            ).fetchone()
        if row is None:
            return None
        values = json.loads(str(row["vector_json"]))
        return [float(value) for value in values]

    def delete_card(self, card_id: str) -> None:
        with self._connect() as connection:
            self._create_feedback_table(connection)
            connection.execute("DELETE FROM card_feedback WHERE card_id = ?", (card_id,))
            connection.execute("DELETE FROM card_embeddings WHERE card_id = ?", (card_id,))
            connection.execute("DELETE FROM technique_cards WHERE card_id = ?", (card_id,))

    def list_cards(self) -> list[TechniqueCard]:
        with self._connect() as connection:
            rows = connection.execute("SELECT payload_json FROM technique_cards ORDER BY card_id").fetchall()
        return [TechniqueCard.model_validate_json(str(row["payload_json"])) for row in rows]

    def record_feedback(
        self,
        card_id: str,
        *,
        template_id: str = "",
        used: bool = False,
        review_passed: bool | None = None,
        note: str = "",
    ) -> dict[str, object]:
        card = self.get_card(card_id)
        if card is None:
            raise ValueError(f"unknown card_id for feedback: {card_id}")
        with self._connect() as connection:
            self._create_feedback_table(connection)
            current = self._get_feedback_summary(connection, card_id)
            template_ids = set(str(item) for item in current["template_ids"])
            if template_id:
                template_ids.add(template_id)
            uses = int(current["uses"]) + (1 if used else 0)
            review_passes = int(current["review_passes"]) + (1 if review_passed is True else 0)
            review_failures = int(current["review_failures"]) + (1 if review_passed is False else 0)
            connection.execute(
                """
                INSERT INTO card_feedback(
                    card_id, uses, review_passes, review_failures, template_ids_json, last_note, updated_at
                )
                VALUES(?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(card_id) DO UPDATE SET
                    uses = excluded.uses,
                    review_passes = excluded.review_passes,
                    review_failures = excluded.review_failures,
                    template_ids_json = excluded.template_ids_json,
                    last_note = excluded.last_note,
                    updated_at = excluded.updated_at
                """,
                (
                    card_id,
                    uses,
                    review_passes,
                    review_failures,
                    json.dumps(sorted(template_ids), ensure_ascii=False),
                    note,
                    datetime.now(UTC).isoformat(),
                ),
            )
        if review_passed is True and card.review_status != "curated":
            card.review_status = "curated"
            self.upsert_card(card)
        if review_passed is False and "feedback.needs_curation" not in card.technique_tags:
            card.technique_tags.append("feedback.needs_curation")
            self.upsert_card(card)
        return self.get_feedback_summary(card_id)

    def get_feedback_summary(self, card_id: str) -> dict[str, object]:
        with self._connect() as connection:
            self._create_feedback_table(connection)
            return self._get_feedback_summary(connection, card_id)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _create_feedback_table(self, connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS card_feedback (
                card_id TEXT PRIMARY KEY,
                uses INTEGER NOT NULL DEFAULT 0,
                review_passes INTEGER NOT NULL DEFAULT 0,
                review_failures INTEGER NOT NULL DEFAULT 0,
                template_ids_json TEXT NOT NULL DEFAULT '[]',
                last_note TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(card_id) REFERENCES technique_cards(card_id)
            )
            """
        )

    def _get_feedback_summary(self, connection: sqlite3.Connection, card_id: str) -> dict[str, object]:
        row = connection.execute(
            """
            SELECT uses, review_passes, review_failures, template_ids_json
            FROM card_feedback
            WHERE card_id = ?
            """,
            (card_id,),
        ).fetchone()
        if row is None:
            return {
                "card_id": card_id,
                "uses": 0,
                "review_passes": 0,
                "review_failures": 0,
                "template_ids": [],
            }
        return {
            "card_id": card_id,
            "uses": int(row["uses"]),
            "review_passes": int(row["review_passes"]),
            "review_failures": int(row["review_failures"]),
            "template_ids": [str(item) for item in json.loads(str(row["template_ids_json"]))],
        }
