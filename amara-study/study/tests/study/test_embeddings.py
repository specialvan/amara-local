from study.cards.embeddings import _card_text, local_card_embedding
from study.store.models import TechniqueCard


def _large_asset_card(asset_tail: list[str]) -> TechniqueCard:
    shared_assets = [f"Content/Shared/Filler_{index:03d}.uasset" for index in range(64)]
    return TechniqueCard(
        card_id="project/large-ue",
        title="Large UE Niagara Splash",
        source={"path": "study/work/LargeUE.uproject", "kind": "project_file"},
        content_hash="sha256:" + "a" * 64,
        tools=["UE5", "Niagara"],
        technique_tags=["project.ue_project", "ue.niagara", "ue.materials"],
        project_graph={
            "project_type": "ue_project",
            "metadata": {
                "source_code_details": [
                    {
                        "relative_path": "Source/LargeUE/SplashActor.cpp",
                        "api_tokens": ["UNiagaraSystem", "UMaterialInstanceDynamic"],
                        "parameter_signals": ["User.SplashStrength"],
                    }
                ],
            },
        },
        assets=[*shared_assets, *asset_tail],
        asset_details=[
            {
                "reference": "/Game/FX/NS_Splash.NS_Splash",
                "source": "config",
                "inferred_type": "niagara_system",
            }
        ],
        maps_to_templates=["niagara.fx_system", "ue.material_lookdev"],
        executable_confidence="low",
        embedding_ref="vec://study/local-hash/project/large-ue",
    )


def test_card_embedding_text_is_bounded_and_keeps_semantic_signals():
    tail = [f"Content/Tail/TailOnly_{index:03d}.uasset" for index in range(300)]
    text = _card_text(_large_asset_card(tail))

    assert len(text) < 8000
    assert "Large UE Niagara Splash" in text
    assert "UNiagaraSystem" in text
    assert "User.SplashStrength" in text
    assert "niagara.fx_system" in text
    assert '"assets"' not in text
    assert "TailOnly_299" not in text


def test_local_card_embedding_ignores_low_signal_asset_tail_beyond_limit():
    first_tail = [f"Content/TailA/TailA_{index:03d}.uasset" for index in range(300)]
    second_tail = [f"Content/TailB/TailB_{index:03d}.uasset" for index in range(300)]

    assert local_card_embedding(_large_asset_card(first_tail)) == local_card_embedding(_large_asset_card(second_tail))
