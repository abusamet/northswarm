# Automation workflow
1. `northswarm plan "<goal>" --parallel 6` — inspect DAG + budget fit.
2. `northswarm run "<goal>" --parallel 6 --budget 0.50` — mock mode offline.
3. Add `OPENAI_API_KEY` to `.env` and `--live` for real LLM workers.
4. `northswarm dashboard` — watch workers, lessons, costs.
5. MCP: `northswarm mcp` exposes swarm_plan/swarm_run/memory tools to any MCP client.
