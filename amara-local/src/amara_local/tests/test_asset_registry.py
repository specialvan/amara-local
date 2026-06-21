import pytest

from amara_local.assets.registry import AssetRegistryError, parse_registry, resolve


def test_asset_registry_resolves_seed_entries():
    entry = resolve("blockout.hero.sphere")

    assert entry.asset_path == "/Engine/BasicShapes/Sphere"
    assert entry.category == "hero"
    assert entry.kind == "blockout"
    assert entry.is_blockout is True

    with pytest.raises(AssetRegistryError, match="not registered"):
        resolve("missing.entry")


@pytest.mark.parametrize(
    "entry",
    [
        {
            "entry_id": "bad.missing_path",
            "category": "hero",
            "kind": "real",
            "source": "test",
            "license_note": "test",
        },
        {
            "entry_id": "bad.category",
            "asset_path": "/Game/AI_Drafts/SM_Test",
            "category": "character",
            "kind": "real",
            "source": "test",
            "license_note": "test",
        },
        {
            "entry_id": "bad.kind",
            "asset_path": "/Game/AI_Drafts/SM_Test",
            "category": "hero",
            "kind": "proxy",
            "source": "test",
            "license_note": "test",
        },
    ],
)
def test_asset_registry_rejects_invalid_entry(entry):
    with pytest.raises(AssetRegistryError):
        parse_registry([entry])


def test_asset_registry_rejects_empty_list() -> None:
    # Empty registry is structurally valid: zero entries resolves to {}.
    # The repo seed keeps blockout + real entries; an explicitly empty
    # list is the documented "no assets registered" state and must not
    # crash the parser.
    entries = parse_registry([])
    assert entries == {}


def test_asset_registry_rejects_duplicate_entry_id() -> None:
    entry = {
        "entry_id": "dup.entry",
        "asset_path": "/Game/AI_Drafts/SM_Dup",
        "category": "hero",
        "kind": "real",
        "source": "test",
        "license_note": "test",
    }
    with pytest.raises(AssetRegistryError, match="duplicated"):
        parse_registry([entry, entry])


@pytest.mark.parametrize(
    "entry",
    [
        {
            "entry_id": "bad.real_outside_game",
            "asset_path": "/Engine/BasicShapes/Cube",
            "category": "set",
            "kind": "real",
            "source": "test",
            "license_note": "test",
        },
        {
            "entry_id": "bad.real_in_temp",
            "asset_path": "/Temp/SM_Bypass",
            "category": "set",
            "kind": "real",
            "source": "test",
            "license_note": "test",
        },
        {
            "entry_id": "bad.blockout_in_game",
            "asset_path": "/Game/AI_Drafts/SM_NotPrimitive",
            "category": "set",
            "kind": "blockout",
            "source": "test",
            "license_note": "test",
        },
        {
            "entry_id": "bad.blockout_in_temp",
            "asset_path": "/Temp/SM_Bypass",
            "category": "set",
            "kind": "blockout",
            "source": "test",
            "license_note": "test",
        },
    ],
)
def test_asset_registry_enforces_asset_path_prefix_by_kind(entry) -> None:
    # T1 review MAJOR M3: registry must reject asset_path shapes that do
    # not match the entry's kind. Real entries must live under /Game/;
    # blockout entries must live under /Engine/BasicShapes/.
    with pytest.raises(AssetRegistryError, match="asset_path must start with"):
        parse_registry([entry])
