"""Configuration contract for local Amara integration."""

WRITE_SCOPE = "/Game/AI_Drafts/"
ACTOR_PREFIX = "AI_Draft_"
PROTECTED_ASSETS = ["/Game/Sequencer/MetaHumanSample_Sequence"]
DRY_RUN_DEFAULT = True
EMBEDDING_PROVIDER = "local"
MCP_URL = "http://127.0.0.1:8586/mcp"
