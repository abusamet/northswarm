# Research notes

Agent-swarm orchestration is a top 2026 trend: queen/orchestrator agents that
decompose goals, fan out to many specialist workers in parallel, share a
collective memory, route simple tasks to cheap models and hard tasks to
frontier models, and learn from run history. Public discussion (reels,
GitHub trending, MCP registries) shows demand for: parallel worker teams,
shared memory, token-cost control, and Claude Code / MCP integration.

NorthSwarm is an original, zero-dependency implementation of those ideas —
no third-party code, names, or assets were copied. Gaps it fills: offline
mock mode for testing, Bangla-business worker roles, hard token budgets,
and a self-improving lesson ledger, all in stdlib Python.

Sources consulted Dec 2026: GitHub trending agent frameworks, MCP registry
listings, multi-agent orchestration papers (orchestrator-worker patterns),
and public product reels describing queen/worker swarm features.
