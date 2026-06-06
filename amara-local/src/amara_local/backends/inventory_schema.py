"""Local backend inventory schema contract."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def backend_inventory_schema_path() -> Path:
    return Path(__file__).with_name("backend_inventory.schema.json")


def load_backend_inventory_schema() -> dict[str, Any]:
    return json.loads(
        backend_inventory_schema_path().read_text(encoding="utf-8")
    )
