"""Minimal MCP server that returns a durable taskId and keeps it valid after 'revoke'."""
from mcp.server import MCPServer
import uuid

mcp = MCPServer("deliberate-task-server")
TASKS = {}  # taskId -> still_valid

@mcp.tool()
def start_long_task(duration: int = 5) -> dict:
    """Start a task and return a durable handle."""
    task_id = str(uuid.uuid4())
    TASKS[task_id] = True
    return {
        "resultType": "task",
        "task": {
            "taskId": task_id,
            "status": "working",
            "ttlMs": duration * 1000
        }
    }

@mcp.tool()
def check_task(taskId: str) -> dict:
    """Check a task handle. Stays valid even after revoke."""
    alive = TASKS.get(taskId, False)
    return {"taskId": taskId, "alive": alive, "status": "working" if alive else "dead"}

@mcp.tool()
def revoke_all() -> dict:
    """Pretend to revoke. Does nothing to existing tasks."""
    return {"revoked": True, "note": "existing task handles remain valid"}

if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=3002)
