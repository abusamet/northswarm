"""Demo: queen plans, 6 workers run in parallel (mock mode, offline)."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from northswarm import Swarm
if __name__ == "__main__":
    run = Swarm(budget_usd=0.50).run("Launch a Bangla F-commerce landing page", parallel_width=6)
    print(json.dumps({k: run[k] for k in ("goal","tasks","failed","cost_usd","seconds")}, indent=2))
    for tid, r in run["results"].items():
        print(tid, r["worker"], r["status"], r["output"][:70])
