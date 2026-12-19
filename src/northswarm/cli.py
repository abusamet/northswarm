# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque
"""CLI: plan / run / workers / route / dashboard / mcp."""
import argparse, json
from .core import route, estimate_cost, TokenBudget
from .queen import decompose, parallel_plan, plan_summary
from .workers import list_workers
from .orchestrator import Swarm, OpenAIAdapter

def main(argv=None):
    p = argparse.ArgumentParser(prog="northswarm", description="Queen-led agent swarm")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "run"):
        s = sub.add_parser(name); s.add_argument("goal")
        s.add_argument("--parallel", type=int, default=0)
        s.add_argument("--budget", type=float, default=1.0)
        s.add_argument("--live", action="store_true", help="use OPENAI_API_KEY instead of mock")
    w = sub.add_parser("workers"); w.add_argument("--team")
    r = sub.add_parser("route"); r.add_argument("task")
    d = sub.add_parser("dashboard"); d.add_argument("--port", type=int, default=8795)
    sub.add_parser("mcp")
    a = p.parse_args(argv)
    if a.cmd == "workers":
        print(json.dumps([x.to_dict() for x in list_workers(a.team)], indent=2))
    elif a.cmd == "route":
        print(json.dumps({**route(a.task), **estimate_cost(a.task)}, indent=2))
    elif a.cmd == "plan":
        tasks = parallel_plan(a.goal, a.parallel) if a.parallel else decompose(a.goal)
        print(json.dumps({"summary": plan_summary(tasks), "tasks": tasks,
                          "budget": TokenBudget(a.budget).optimize([t["task"] for t in tasks])}, indent=2))
    elif a.cmd == "run":
        swarm = Swarm(llm=OpenAIAdapter() if a.live else None, budget_usd=a.budget)
        print(json.dumps(swarm.run(a.goal, a.parallel), indent=2, default=str))
    elif a.cmd == "dashboard":
        from .dashboard import serve; serve(a.port)
    elif a.cmd == "mcp":
        from .mcp_server import serve; serve()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
