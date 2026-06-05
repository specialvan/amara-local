from amara_local import config


def test_config_constants_match_shared_contract():
    assert config.WRITE_SCOPE == "/Game/AI_Drafts/"
    assert config.ACTOR_PREFIX == "AI_Draft_"
    assert config.PROTECTED_ASSETS == ["/Game/Sequencer/MetaHumanSample_Sequence"]
    assert config.DRY_RUN_DEFAULT is True
    assert config.EMBEDDING_PROVIDER == "local"
    assert config.MCP_URL == "http://127.0.0.1:8586/mcp"
