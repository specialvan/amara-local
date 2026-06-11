from amara_local import config


def test_config_constants_match_shared_contract():
    assert config.WRITE_SCOPE == "/Game/AI_Drafts/"
    assert config.ACTOR_PREFIX == "AI_Draft_"
    assert config.PROTECTED_ASSETS == ["/Game/Sequencer/MetaHumanSample_Sequence"]
    assert config.DRY_RUN_DEFAULT is True
    assert config.EMBEDDING_PROVIDER == "local"
    assert config.MCP_URL == "http://127.0.0.1:8586/mcp"


def test_ue_version_policy_freezes_ue57_and_targets_ue58():
    assert config.ACTIVE_UE_VERSION == "5.8"
    assert config.ACTIVE_UE_BACKEND_ID == "official_ue58_mcp"
    assert config.ACTIVE_UE_VERSION_LABEL == "UE5.8"
    assert config.FROZEN_BACKUP_UE_VERSIONS == ["5.7"]
    assert config.is_active_ue_version("5.8") is True
    assert config.is_active_ue_version("UE 5.8") is True
    assert config.is_active_ue_version("5.7") is False
    assert config.is_frozen_backup_ue_version("5.7") is True
