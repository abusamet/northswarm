# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque
"""MCP server mode over stdio (JSON-RPC 2.0, newline-delimited)."""
import json, sys
from .core import SharedMemory, route, estimate_cost
from .queen import decompose, plan_summary
from .workers import list_workers
from .orchestrator import Swarm

_memory = SharedMemory()
TOOLS = {
 "swarm_plan": ("Decompose a goal into a queen-led task DAG", lambda a: {"tasks": decompose(a["goal"]), "summary": plan_summary(decompose(a["goal"]))}),
 "swarm_run": ("Run the swarm in mock mode", lambda a: Swarm(memory=_memory).run(a["goal"], a.get("parallel_width", 0))),
 "list_workers": ("List worker roles, optionally by team", lambda a: [w.to_dict() for w in list_workers(a.get("team"))]),
 "route_task": ("Complexity-based model routing", lambda a: route(a["task"])),
 "estimate_cost": ("Token/cost estimate", lambda a: estimate_cost(a["task"])),
 "memory_remember": ("Store in shared collective memory", lambda a: _memory.remember(a["key"], a["value"], a.get("author", "mcp"))),
 "memory_search": ("Search shared collective memory", lambda a: _memory.search(a["query"])),
}

def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": "2024-11-05",
                "serverInfo": {"name": "northswarm", "version": "0.1.0"}, "capabilities": {"tools": {}}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": [
            {"name": n, "description": d, "inputSchema": {"type": "object", "properties": {}}}
            for n, (d, _) in TOOLS.items()]}}
    if method == "tools/call":
        p = msg.get("params", {})
        fn = TOOLS.get(p.get("name"), (None, None))[1]
        if not fn:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "unknown tool"}}
        result = fn(p.get("arguments", {}))
        return {"jsonrpc": "2.0", "id": mid, "result": {"content": [
            {"type": "text", "text": json.dumps(result, default=str)}]}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}

def serve():
    for line in sys.stdin:
        line = line.strip()
        if line:
            print(json.dumps(handle(json.loads(line))), flush=True)
