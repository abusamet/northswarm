# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque
"""Queen planner: decompose a goal into a task DAG and assign workers."""
import re
from .core import route, estimate_cost
from .workers import WORKERS

_PHASES = [
 ("research", "Research context and constraints for: {g}"),
 ("code", "Design and implement: {g}"),
 ("test", "Write and run tests for: {g}"),
 ("review", "Review quality, security and docs for: {g}"),
]

def decompose(goal: str, phases=None) -> list:
    phases = phases or _PHASES
    tasks, prev = [], None
    for i, (team, tpl) in enumerate(phases):
        workers = [w for w in WORKERS if w.team == team]
        worker = workers[i % len(workers)]
        desc = tpl.format(g=goal)
        tasks.append({"id": f"t{i+1}", "team": team, "worker": worker.name,
                      "task": desc, "depends_on": [prev] if prev else [],
                      **route(desc), "est_cost_usd": estimate_cost(desc)["cost_usd"]})
        prev = f"t{i+1}"
    return tasks

def topo_levels(tasks):
    """Group tasks into parallel levels; raises on cycle."""
    done, levels, remaining = set(), [], list(tasks)
    while remaining:
        ready = [t for t in remaining if all(d in done for d in t["depends_on"])]
        if not ready: raise ValueError("cycle in task DAG")
        levels.append(ready)
        done.update(t["id"] for t in ready)
        remaining = [t for t in remaining if t not in ready]
    return levels

def parallel_plan(goal: str, width=4) -> list:
    """Fan-out plan: research once, then `width` parallel workers, then review."""
    tasks = decompose(goal, [("research", "Research: {g}")])
    code_workers = [w for w in WORKERS if w.team in ("code", "data", "content", "business")]
    for i in range(width):
        w = code_workers[i % len(code_workers)]
        desc = f"Parallel slice {i+1}/{width} of: {goal}"
        tasks.append({"id": f"p{i+1}", "team": w.team, "worker": w.name, "task": desc,
                      "depends_on": ["t1"], **route(desc),
                      "est_cost_usd": estimate_cost(desc)["cost_usd"]})
    desc = f"Merge and review all slices of: {goal}"
    tasks.append({"id": "merge", "team": "review", "worker": "quality-gate", "task": desc,
                  "depends_on": [f"p{i+1}" for i in range(width)], **route(desc),
                  "est_cost_usd": estimate_cost(desc)["cost_usd"]})
    return tasks

def plan_summary(tasks):
    return {"tasks": len(tasks), "workers": sorted({t['worker'] for t in tasks}),
            "levels": len(topo_levels(tasks)),
            "est_total_usd": round(sum(t['est_cost_usd'] for t in tasks), 6)}
