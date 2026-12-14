import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ.setdefault("MCP_INVOCATIONS_DB_PATH", "/tmp/mcp-incidents-inventory-test-invocations.sqlite")
