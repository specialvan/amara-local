import pytest
from jsonschema import ValidationError

from ue5_mangju_pipeline.data.validators.schema_registry import SchemaRegistry
from ue5_mangju_pipeline.tasks.t1_script_structuring import ScriptStructuringService


def test_schema_registry_validates_t1_output() -> None:
    payload = ScriptStructuringService().parse_script(
        "场景：竹林\n角色：阿青\n情绪：紧张\n冲突：拦截\n节拍：\n1. 阿青拔剑。"
    )
    registry = SchemaRegistry("schemas")

    registry.validate("script", payload)


def test_schema_registry_rejects_missing_required_field() -> None:
    invalid_payload = {"schema_version": "1.0.0"}
    registry = SchemaRegistry("schemas")

    with pytest.raises(ValidationError):
        registry.validate("script", invalid_payload)

