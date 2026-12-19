# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque
"""Shared collective memory, complexity router, token budget optimizer."""
import json, math, os, re, time
from dataclasses import dataclass, field

class SharedMemory:
    """JSON-backed collective memory every worker can read/write."""
    def __init__(self, path=None):
        self.path = path
        self.entries = []
        if path and os.path.exists(path):
            self.entries = json.loads(open(path).read() or "[]")
    def remember(self, key, value, author="queen", tags=None):
        e = {"key": key, "value": value, "author": author, "tags": tags or [], "ts": time.time()}
        self.entries = [x for x in self.entries if x["key"] != key] + [e]
        self._save(); return e
    def recall(self, key):
        for e in reversed(self.entries):
            if e["key"] == key: return e["value"]
        return None
    def search(self, query, limit=10):
        q = set(re.findall(r"[a-z0-9]+", query.lower()))
        scored = []
        for e in self.entries:
            text = f"{e['key']} {e['value']} {' '.join(e['tags'])}".lower()
            score = sum(1 for w in q if w in text)
            if score: scored.append((score, e))
        return [e for _, e in sorted(scored, key=lambda x: -x[0])[:limit]]
    def forget(self, key):
        before = len(self.entries)
        self.entries = [e for e in self.entries if e["key"] != key]
        self._save(); return len(self.entries) < before
    def _save(self):
        if self.path:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            open(self.path, "w").write(json.dumps(self.entries, indent=2))
    def stats(self): return {"entries": len(self.entries), "authors": len({e['author'] for e in self.entries})}

MODELS = {  # indicative USD per 1M tokens (in, out); override via config
 "cheap":    {"name": "fast-mini",  "in": 0.30, "out": 1.20},
 "standard": {"name": "balanced",   "in": 2.00, "out": 8.00},
 "heavy":    {"name": "frontier",   "in": 8.00, "out": 40.00},
}
_HEAVY_WORDS = {"architect","design","debug","security","optimize","refactor","prove","research","strategy","complex","migration","algorithm"}
_CHEAP_WORDS = {"summarize","format","translate","caption","list","rename","extract","classify","tag","convert"}

def complexity_score(task: str) -> float:
    words = re.findall(r"[a-z]+", task.lower())
    score = min(len(words) / 60, 0.4)
    score += 0.12 * sum(1 for w in words if w in _HEAVY_WORDS)
    score -= 0.08 * sum(1 for w in words if w in _CHEAP_WORDS)
    if any(c in task for c in "{}[]<>") or "```" in task: score += 0.15
    return max(0.0, min(1.0, score))

def route(task: str, budget_usd=None) -> dict:
    s = complexity_score(task)
    tier = "heavy" if s >= 0.55 else "standard" if s >= 0.25 else "cheap"
    if budget_usd is not None and budget_usd < 0.01 and tier == "heavy":
        tier = "standard"
    return {"tier": tier, "model": MODELS[tier]["name"], "complexity": round(s, 3)}

def estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 4))

def estimate_cost(task: str, tier=None, expected_out_tokens=800) -> dict:
    tier = tier or route(task)["tier"]
    m = MODELS[tier]
    tin = estimate_tokens(task)
    cost = tin / 1e6 * m["in"] + expected_out_tokens / 1e6 * m["out"]
    return {"tier": tier, "model": m["name"], "input_tokens": tin,
            "output_tokens": expected_out_tokens, "cost_usd": round(cost, 6)}

@dataclass
class TokenBudget:
    limit_usd: float
    spent_usd: float = 0.0
    entries: list = field(default_factory=list)
    def charge(self, label, cost):
        self.spent_usd += cost
        self.entries.append({"label": label, "cost_usd": round(cost, 6)})
        return self.remaining()
    def remaining(self): return round(self.limit_usd - self.spent_usd, 6)
    def can_afford(self, cost): return cost <= self.remaining()
    def optimize(self, tasks):
        """Greedy: sort by complexity desc, downgrade tiers until plan fits budget."""
        plan = []
        for t in sorted(tasks, key=complexity_score, reverse=True):
            est = estimate_cost(t)
            while not self.can_afford(est["cost_usd"] + sum(p["cost_usd"] for p in plan)) and est["tier"] != "cheap":
                nxt = "standard" if est["tier"] == "heavy" else "cheap"
                est = estimate_cost(t, tier=nxt)
            plan.append({"task": t, **est})
        total = round(sum(p["cost_usd"] for p in plan), 6)
        return {"plan": plan, "total_usd": total, "fits": total <= self.limit_usd}
