import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase0_inventory_uses_empty_asset_name_filter_for_all_assets() -> None:
    script = REPO_ROOT / "amara-research" / "scripts" / "Invoke-Ue58McpPhase0Inventory.ps1"
    content = script.read_text(encoding="utf-8")

    match = re.search(
        r'\$assets\s*=\s*Invoke-McpToolText\s+-Session\s+\$session\s+'
        r'-Name\s+"toolset_registry\.toolsets\.core\.asset\.AssetTools\.find_assets"\s+'
        r"-Arguments\s+@\{(?P<arguments>.*?)\n\}",
        content,
        re.DOTALL,
    )

    assert match, "Phase 0 inventory script should call AssetTools.find_assets."
    arguments = match.group("arguments")
    assert 'name = "*"' not in arguments
    assert re.search(r'name\s*=\s*""', arguments)
