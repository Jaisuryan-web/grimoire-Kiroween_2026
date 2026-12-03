"""MCP bridge (stdio): spec in, verified plan + ledger anchor out. Works with Kiro, Claude Code, Claude Desktop."""
import logging

from mcp.server import MCPServer

from backend import db, service
from backend.config import settings

logging.basicConfig(level=logging.WARNING)
mcp = MCPServer("grimoire")


@mcp.tool()
def ping() -> str:
    """Health check."""
    return "grimoire ok"


@mcp.tool()
def import_spec(path: str) -> dict:
    """Import a requirements.md (inside the workspace, e.g. demo/specs/auth/requirements.md) as L0 facts."""
    name = service.spec_import.safe_path(path).parent.name or "spec"
    return service.create_session(name, settings().llm_mode, path=path)


@mcp.tool()
def run_session(session_id: str, max_ksis: int = 20) -> dict:
    """Run the blackboard scheduler for a session; returns metrics."""
    return service.run(session_id, max(1, min(max_ksis, 60)))


@mcp.tool()
def get_verified_plan(session_id: str, out_path: str | None = None) -> str:
    """Accepted decisions as tasks.md checklist lines with rule evidence and a ledger anchor line.
    If out_path (a .md inside the workspace) is given, the plan is appended to it."""
    return service.write_plan(session_id, out_path) if out_path else service.verified_plan(session_id)


@mcp.tool()
def verify_ledger(anchor_seq: int | None = None, anchor_hash: str | None = None) -> dict:
    """Recompute the hash chain; optionally check an anchor (e.g. from tasks.md)."""
    return service.verify(anchor_seq, anchor_hash)


if __name__ == "__main__":
    db.init_schema()
    mcp.run("stdio")
