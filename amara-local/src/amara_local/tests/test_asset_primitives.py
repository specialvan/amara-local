import pytest

from amara_local.assets.primitives import (
    asset_primitive_gaps,
    normalize_toon_capabilities,
)


def test_normalize_toon_capabilities_dedupes_known_values():
    assert normalize_toon_capabilities(
        ["toon_outline", "niagara_fx_attach", "toon_outline"]
    ) == ["toon_outline", "niagara_fx_attach"]


def test_normalize_toon_capabilities_rejects_unknown_values():
    with pytest.raises(ValueError, match="unsupported toon shot capability"):
        normalize_toon_capabilities(["vendor_case_study"])


def test_asset_primitive_allows_technique_only_notes_until_live_apply():
    primitive = {
        "primitive_id": "outline_pattern_note",
        "claim_kind": "technique_only",
        "capabilities": ["toon_outline"],
        "source": {
            "kind": "study.technique_card",
            "card_id": "project/toon-outline/1234",
        },
        "notes": "Pattern reference only; do not copy assets.",
    }

    assert asset_primitive_gaps(primitive) == []
    assert asset_primitive_gaps(primitive, require_live_ready=True) == [
        "AssetPrimitive outline_pattern_note is technique_only and cannot be "
        "used for live asset apply"
    ]


def test_asset_primitive_blocks_external_live_asset_without_license_source():
    primitive = {
        "primitive_id": "manga_slash_arc",
        "capabilities": ["niagara_fx_attach", "mrq_preview_render"],
        "inputs": {"effect_role": "slash_arc", "duration_frames": 48},
        "ue_asset_path": "/Game/AI_Drafts/FX/NS_MangaSlashArc",
        "preview_level": "/Game/AI_Drafts/Maps/LV_MangaSlashArcPreview",
        "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
        "acceptance_image": "outputs/toon/mrq/s63/frame_0001.png",
        "source": {"origin": "external_repo"},
        "license": {"commercial_use": "unknown"},
    }

    assert asset_primitive_gaps(primitive, require_live_ready=True) == [
        "AssetPrimitive manga_slash_arc external live asset requires "
        "source.path, source.url, or source.id",
        "AssetPrimitive manga_slash_arc external live asset requires license.name",
    ]


def test_asset_primitive_accepts_project_owned_live_asset_without_external_license():
    primitive = {
        "primitive_id": "focus_burst_proxy",
        "capabilities": ["toon_npr_material", "mrq_preview_render"],
        "inputs": {"palette_ref": "toon.cool_ink", "shot_role": "impact_accent"},
        "ue_asset_path": "/Game/AI_Drafts/FX/M_FocusBurstProxy",
        "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
        "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
        "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
        "source": {"origin": "project_owned"},
    }

    assert asset_primitive_gaps(primitive, require_live_ready=True) == []


def test_asset_primitive_blocks_live_asset_without_inputs():
    primitive = {
        "primitive_id": "focus_burst_proxy",
        "capabilities": ["toon_npr_material", "mrq_preview_render"],
        "ue_asset_path": "/Game/AI_Drafts/FX/M_FocusBurstProxy",
        "preview_level": "/Game/AI_Drafts/Maps/LV_FocusBurstPreview",
        "mrq_preset": "/Game/AI_Drafts/MRQ/MRQ_ToonPreview",
        "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
        "source": {"origin": "project_owned"},
    }

    assert asset_primitive_gaps(primitive, require_live_ready=True) == [
        "AssetPrimitive focus_burst_proxy live asset requires non-empty inputs object"
    ]


def test_asset_primitive_blocks_live_paths_outside_ai_drafts():
    primitive = {
        "primitive_id": "focus_burst_proxy",
        "capabilities": ["toon_npr_material", "mrq_preview_render"],
        "inputs": {"palette_ref": "toon.cool_ink", "shot_role": "impact_accent"},
        "ue_asset_path": "/Game/Production/FX/M_FocusBurstProxy",
        "preview_level": "/Game/Production/Maps/LV_FocusBurstPreview",
        "mrq_preset": "/Game/Production/MRQ/MRQ_ToonPreview",
        "acceptance_image": "outputs/toon/mrq/s63/frame_0000.png",
        "source": {"origin": "project_owned"},
    }

    assert asset_primitive_gaps(primitive, require_live_ready=True) == [
        "AssetPrimitive focus_burst_proxy ue_asset_path must be under "
        "/Game/AI_Drafts/: /Game/Production/FX/M_FocusBurstProxy",
        "AssetPrimitive focus_burst_proxy preview_level must be under "
        "/Game/AI_Drafts/: /Game/Production/Maps/LV_FocusBurstPreview",
        "AssetPrimitive focus_burst_proxy mrq_preset must be under "
        "/Game/AI_Drafts/: /Game/Production/MRQ/MRQ_ToonPreview",
    ]
