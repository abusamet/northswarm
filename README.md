<p align="center"><img src="assets/banner.svg" alt="NorthSwarm" width="100%"></p>

<h1 align="center">🐝 NorthSwarm</h1>
<p align="center"><b>Queen-led agent swarm — 64 workers, shared memory, smart model routing, hard token budgets.</b></p>

<p align="center">
<img src="https://img.shields.io/badge/license-MIT-C9A227" alt="MIT">
<img src="https://img.shields.io/badge/version-0.1.0-0A1F44" alt="v0.1.0">
<img src="https://img.shields.io/badge/python-3.11%2B-0A1F44" alt="Python">
<img src="https://img.shields.io/badge/deps-zero-C9A227" alt="Zero deps">
<img src="https://img.shields.io/badge/PRs-welcome-0A1F44" alt="PRs welcome">
</p>

## Why This Exists
One agent doing everything is slow and expensive. NorthSwarm's **Queen** decomposes a goal into a task DAG, fans it out to **64 specialist workers across 8 teams** in parallel, routes simple tasks to cheap models and hard tasks to frontier models, keeps a **shared collective memory**, enforces a **token budget**, and learns **lessons from every run**. Zero dependencies, stdlib Python, offline mock mode included.

<p align="center"><img src="assets/architecture.svg" alt="Architecture" width="100%"></p>

## Key Features
- 👑 **Queen planner** — goal → DAG (research → parallel slices → merge/review), cycle detection, parallel levels
- 🐝 **64 workers, 8 teams** — research, code, test, review, data, ops, content, business (incl. Bangla roles)
- 🧠 **Shared collective memory** — JSON store, keyword search, every worker reads/writes
- 🎚️ **Complexity model routing** — cheap / standard / heavy tiers scored per task
- 💰 **Token budget optimizer** — cost estimates, greedy tier downgrade until the plan fits your budget
- 📈 **Self-improving ledger** — run history, failure/cost lessons extracted automatically
- 🖥️ **Navy/gold dashboard** — worker registry + lessons at `http://127.0.0.1:8795`
- 🔌 **MCP server mode + Claude Code plugin manifest** — `swarm_plan`, `swarm_run`, memory tools
- 🤖 **Pluggable LLM** — offline mock by default; set `OPENAI_API_KEY` for real workers

## Quick Start
```bash
git clone https://github.com/abusamet/northswarm && cd northswarm
PYTHONPATH=src python3 -m northswarm plan "Launch a landing page" --parallel 6
PYTHONPATH=src python3 -m northswarm run "Launch a landing page" --parallel 6 --budget 0.50
PYTHONPATH=src python3 -m northswarm workers --team code
PYTHONPATH=src python3 -m northswarm route "summarize this report"
PYTHONPATH=src python3 -m northswarm dashboard
python3 examples/demo.py
```
Not on PyPI — install from git: `pip install git+https://github.com/abusamet/northswarm`

## Live workers
```bash
export OPENAI_API_KEY=...   # your own key, never committed
PYTHONPATH=src python3 -m northswarm run "Build a CRM" --parallel 8 --live
```

## MCP / Claude Code
```bash
PYTHONPATH=src python3 -m northswarm mcp   # stdio MCP server, 7 tools
```
Plugin manifest example in `plugin/.claude-plugin/plugin.json`.

## Agentic Prompts & Automation
See `prompts/system_agent.md` (Queen system prompt) and `prompts/automation_workflow.md`.

## Honest limitations
- Mock workers simulate output offline — real work needs an LLM API key and costs real tokens.
- Routing/cost figures are estimates with indicative prices; verify your provider's pricing.
- Thread-pool parallelism suits I/O-bound LLM calls, not CPU-heavy local compute.
- Memory search is keyword-based, not embeddings.

## Roadmap
- Embedding memory, more LLM providers, persistent swarm state, web run controls.

## Contributing
PRs welcome — run `PYTHONPATH=src python3 -m unittest discover -s tests`.

## License
MIT © 2026 Abu Samet Ibna Haque
