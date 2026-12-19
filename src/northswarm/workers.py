# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque
"""Worker role registry: 64 specialist templates across 8 teams."""
from dataclasses import dataclass

@dataclass(frozen=True)
class WorkerRole:
    name: str
    team: str
    skill: str
    tier: str  # cheap | standard | heavy
    def to_dict(self): return {"name": self.name, "team": self.team, "skill": self.skill, "tier": self.tier}

_TEAMS = {
 "research": ["web-scout","paper-reader","trend-analyst","competitor-mapper","fact-checker","data-miner","survey-designer","source-ranker"],
 "code": ["backend-dev","frontend-dev","api-builder","db-designer","refactorer","bug-hunter","perf-tuner","script-writer"],
 "test": ["unit-tester","integration-tester","e2e-tester","fuzz-tester","load-tester","a11y-auditor","security-scanner","regression-guard"],
 "review": ["code-reviewer","arch-reviewer","doc-reviewer","ux-reviewer","copy-editor","compliance-checker","risk-assessor","quality-gate"],
 "data": ["etl-builder","analyst","visualizer","ml-engineer","prompt-engineer","embedding-smith","report-writer","forecaster"],
 "ops": ["devops","ci-engineer","release-manager","monitor","incident-responder","cost-optimizer","backup-keeper","deploy-pilot"],
 "content": ["blog-writer","social-writer","seo-specialist","translator-bn","caption-writer","script-creator","brand-guardian","newsletter-editor"],
 "business": ["lead-qualifier","sales-writer","support-agent","pricing-analyst","crm-keeper","proposal-writer","market-researcher","ops-planner"],
}
_TIER = {"research":"standard","code":"heavy","test":"standard","review":"heavy","data":"standard","ops":"standard","content":"cheap","business":"cheap"}

WORKERS = [WorkerRole(n, team, f"{n.replace('-',' ')} specialist", _TIER[team])
           for team, names in _TEAMS.items() for n in names]

def list_workers(team=None):
    return [w for w in WORKERS if team is None or w.team == team]

def get_worker(name):
    for w in WORKERS:
        if w.name == name: return w
    raise KeyError(f"unknown worker: {name}")

def teams(): return sorted(_TEAMS)
