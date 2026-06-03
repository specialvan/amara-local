"""Registry for JSON schema validation."""

import json
from pathlib import Path
from typing import Any

from jsonschema import validate


class SchemaRegistry:
    """Load and validate payloads against project schemas."""

    def __init__(self, schema_dir: str | Path = "schemas") -> None:
        self.schema_dir = Path(schema_dir)
        self.schemas = self._load_schemas()

    def validate(self, schema_name: str, payload: dict[str, Any]) -> None:
        schema = self.schemas.get(schema_name)
        if schema is None:
            available = ", ".join(sorted(self.schemas.keys()))
            raise KeyError(f"Unknown schema '{schema_name}'. Available: {available}")
        validate(instance=payload, schema=schema)

    def _load_schemas(self) -> dict[str, dict[str, Any]]:
        schemas: dict[str, dict[str, Any]] = {}
        for schema_file in sorted(self.schema_dir.glob("*.schema.json")):
            schema_name = schema_file.name.replace(".schema.json", "")
            with schema_file.open("r", encoding="utf-8") as file:
                schemas[schema_name] = json.load(file)
        return schemas

