# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque
"""Swarm orchestrator: thread-pool workers, pluggable LLM adapter, run ledger."""
import json, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from .core import SharedMemory, TokenBudget, estimate_cost
from .queen import decompose, parallel_plan, topo_levels

class MockLLM:
    """Offline deterministic worker brain — no key, no network."""
    name = "mock"
    def complete(self, worker, task, context=""):
        return (f"[{worker}] completed: {task[:90]}"
                + (f" (used {len(context)} chars of shared memory)" if context else ""))

class OpenAIAdapter:
    """Optional real LLM via OPENAI_API_KEY env. Never hardcode keys."""
    name = "openai"
    def __init__(self, model=None):
        self.key = os.environ.get("OPENAI_API_KEY")
        self.model = model or os.environ.get("NORTHSWARM_MODEL", "gpt-4o-mini")
    def complete(self, worker, task, context=""):
        if not self.key:
            raise RuntimeError("OPENAI_API_KEY not set — use mock mode or set the env var")
        body = json.dumps({"model": self.model, "messages": [
            {"role": "system", "content": f"You are the {worker} worker in a NorthSwarm team."},
            {"role": "user", "content": task + ("\nShared memory:\n" + context if context else "")}]}).encode()
        req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=body,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())["choices"][0]["message"]["content"]

class RunLedger:
    """Self-improving history: every run logged, lessons extracted."""
    def __init__(self, path=None):
        self.path, self.runs = path, []
        if path and os.path.exists(path):
            self.runs = json.loads(open(path).read() or "[]")
    def record(self, run):
        self.runs.append(run)
        if self.path:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            open(self.path, "w").write(json.dumps(self.runs, indent=2))
        return run
    def lessons(self):
        out = []
        for r in self.runs:
            if r.get("failed"):
                out.append(f"Run '{r['goal'][:50]}' had {r['failed']} failures — add review/test phase.")
            if r.get("cost_usd", 0) > 0.05:
                out.append(f"Run '{r['goal'][:50]}' cost ${r['cost_usd']} — route more tasks to cheap tier.")
        if self.runs and not out:
            out.append("All runs clean — keep current routing.")
        return out
    def stats(self):
        return {"runs": len(self.runs),
                "total_cost_usd": round(sum(r.get("cost_usd", 0) for r in self.runs), 6),
                "avg_tasks": round(sum(r.get("tasks", 0) for r in self.runs) / len(self.runs), 1) if self.runs else 0}

class Swarm:
    def __init__(self, llm=None, memory=None, ledger=None, budget_usd=1.0, max_workers=8):
        self.llm = llm or MockLLM()
        self.memory = memory or SharedMemory()
        self.ledger = ledger or RunLedger()
        self.budget = TokenBudget(budget_usd)
        self.max_workers = max_workers
    def run(self, goal, parallel_width=0):
        tasks = parallel_plan(goal, parallel_width) if parallel_width else decompose(goal)
        results, started = {}, time.time()
        for level in topo_levels(tasks):
            with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
                futs = {pool.submit(self._exec, t, results): t for t in level}
                for fut, t in futs.items():
                    results[t["id"]] = fut.result()
        failed = sum(1 for r in results.values() if r["status"] == "failed")
        run = {"goal": goal, "tasks": len(tasks), "failed": failed,
               "cost_usd": round(self.budget.spent_usd, 6),
               "seconds": round(time.time() - started, 3),
               "results": results, "lessons": self.ledger.lessons()}
        self.memory.remember(f"run:{goal[:60]}", f"{len(tasks)} tasks, {failed} failed", author="queen", tags=["run"])
        return self.ledger.record(run)
    def _exec(self, task, results):
        est = estimate_cost(task["task"], tier=task["tier"])
        if not self.budget.can_afford(est["cost_usd"]):
            return {"worker": task["worker"], "status": "skipped-budget", "output": ""}
        context = "\n".join(f"{e['key']}: {e['value']}" for e in self.memory.search(task["task"], 3))
        try:
            output = self.llm.complete(task["worker"], task["task"], context)
            status = "done"
        except Exception as exc:  # worker failure is data, not a crash
            output, status = str(exc), "failed"
        self.budget.charge(task["id"], est["cost_usd"])
        self.memory.remember(f"result:{task['id']}", output[:200], author=task["worker"], tags=[task["team"]])
        return {"worker": task["worker"], "team": task["team"], "tier": task["tier"],
                "status": status, "output": output, "cost_usd": est["cost_usd"]}
