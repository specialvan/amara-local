import json

from study import cli
from study.cards.lightweight import build_document_card
from study.parse.documents import extract_document_text
from study.store.retrieval import query_cards


def test_extract_srt_normalizes_timed_segments(tmp_path):
    subtitle = tmp_path / "water_attack.srt"
    subtitle.write_text(
        "\n".join(
            [
                "1",
                "00:00:01,000 --> 00:00:03,500",
                "Use a curl noise field for the splash direction.",
                "",
                "2",
                "00:00:04,000 --> 00:00:05,250",
                "Export the cache before Unreal import.",
                "",
            ]
        ),
        encoding="utf-8",
    )

    extracted = extract_document_text(subtitle)
    card = build_document_card(extracted, content_hash="sha256:test")

    assert extracted.kind == "subtitle"
    assert extracted.title == "water_attack"
    assert extracted.segments == [
        {
            "t": "00:00:01.000",
            "end": "00:00:03.500",
            "text": "Use a curl noise field for the splash direction.",
        },
        {
            "t": "00:00:04.000",
            "end": "00:00:05.250",
            "text": "Export the cache before Unreal import.",
        },
    ]
    assert card.technique_tags == ["subtitle.reuse", "fx.noise_controls"]
    assert card.narration == extracted.segments


def test_extract_vtt_ignores_header_and_keeps_timing(tmp_path):
    subtitle = tmp_path / "portal.vtt"
    subtitle.write_text(
        "\n".join(
            [
                "WEBVTT",
                "",
                "00:01.000 --> 00:02.000",
                "Create the water portal emitter.",
                "",
            ]
        ),
        encoding="utf-8",
    )

    extracted = extract_document_text(subtitle)

    assert extracted.segments == [
        {"t": "00:00:01.000", "end": "00:00:02.000", "text": "Create the water portal emitter."}
    ]


def test_learn_doc_cli_upserts_subtitle_segments(tmp_path, capsys):
    subtitle = tmp_path / "lesson.srt"
    subtitle.write_text(
        "1\n00:00:01,000 --> 00:00:02,000\nNiagara import step.\n",
        encoding="utf-8",
    )
    store_db = tmp_path / "study.sqlite"

    exit_code = cli.main(
        [
            "learn-doc",
            "--path",
            str(subtitle),
            "--store-db",
            str(store_db),
            "--json",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    result = query_cards(store_db, "Niagara import", limit=1)[0]

    assert exit_code == 0
    assert payload["status"] == "done"
    assert result.card.source["kind"] == "subtitle"
    assert result.card.narration[0]["t"] == "00:00:01.000"
