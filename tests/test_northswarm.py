import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from northswarm import *
from northswarm.core import MODELS, estimate_tokens
from northswarm.queen import topo_levels
from northswarm.dashboard import render_html
from northswarm.mcp_server import handle, TOOLS
from northswarm.cli import main

class Workers(unittest.TestCase):
    def test_count_60_plus(self): self.assertGreaterEqual(len(WORKERS), 60)
    def test_unique_names(self): self.assertEqual(len({w.name for w in WORKERS}), len(WORKERS))
    def test_teams(self): self.assertEqual(len({w.team for w in WORKERS}), 8)
    def test_filter(self): self.assertTrue(all(w.team=="code" for w in list_workers("code")))
    def test_get(self): self.assertEqual(get_worker("bug-hunter").team, "code")
    def test_get_missing(self): self.assertRaises(KeyError, get_worker, "nope")
    def test_tiers_valid(self): self.assertTrue(all(w.tier in MODELS for w in WORKERS))
    def test_to_dict(self): self.assertIn("skill", WORKERS[0].to_dict())

class Memory(unittest.TestCase):
    def setUp(self): self.m = SharedMemory()
    def test_remember_recall(self):
        self.m.remember("k", "v"); self.assertEqual(self.m.recall("k"), "v")
    def test_overwrite(self):
        self.m.remember("k", "1"); self.m.remember("k", "2"); self.assertEqual(self.m.recall("k"), "2")
    def test_recall_missing(self): self.assertIsNone(self.m.recall("x"))
    def test_search(self):
        self.m.remember("price", "plot 4 lakh per katha", tags=["real-estate"])
        self.assertEqual(len(self.m.search("katha price")), 1)
    def test_search_no_match(self): self.assertEqual(self.m.search("zzz"), [])
    def test_forget(self):
        self.m.remember("k", "v"); self.assertTrue(self.m.forget("k")); self.assertIsNone(self.m.recall("k"))
    def test_persist(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "mem.json")
            SharedMemory(p).remember("a", "b")
            self.assertEqual(SharedMemory(p).recall("a"), "b")
    def test_stats(self):
        self.m.remember("k", "v", author="w1"); self.assertEqual(self.m.stats()["authors"], 1)

class Router(unittest.TestCase):
    def test_cheap_task(self): self.assertEqual(route("summarize and format this list")["tier"], "cheap")
    def test_heavy_task(self):
        self.assertEqual(route("architect complex security migration algorithm design " * 3)["tier"], "heavy")
    def test_complexity_range(self):
        self.assertTrue(0 <= complexity_score("anything at all here") <= 1)
    def test_budget_downgrade(self):
        self.assertNotEqual(route("architect complex security design " * 3, budget_usd=0.001)["tier"], "heavy")
    def test_estimate_tokens(self): self.assertEqual(estimate_tokens("abcd"), 1)
    def test_cost_positive(self): self.assertGreater(estimate_cost("hello world")["cost_usd"], 0)
    def test_heavy_costs_more(self):
        self.assertGreater(estimate_cost("x", "heavy")["cost_usd"], estimate_cost("x", "cheap")["cost_usd"])

class Budget(unittest.TestCase):
    def test_charge(self):
        b = TokenBudget(1.0); b.charge("t", 0.25); self.assertEqual(b.remaining(), 0.75)
    def test_can_afford(self): self.assertFalse(TokenBudget(0.01).can_afford(1.0))
    def test_optimize_fits(self):
        plan = TokenBudget(1.0).optimize(["summarize a", "format b", "translate c"])
        self.assertTrue(plan["fits"])
    def test_optimize_downgrades(self):
        plan = TokenBudget(0.0001).optimize(["architect complex security migration design " * 5])
        self.assertEqual(plan["plan"][0]["tier"], "cheap")

class Queen(unittest.TestCase):
    def test_decompose_phases(self): self.assertEqual(len(decompose("build app")), 4)
    def test_dag_chain(self):
        t = decompose("x"); self.assertEqual(t[1]["depends_on"], ["t1"])
    def test_workers_assigned(self): self.assertTrue(all(t["worker"] for t in decompose("x")))
    def test_parallel_width(self): self.assertEqual(len(parallel_plan("x", 4)), 6)
    def test_parallel_levels(self):
        levels = topo_levels(parallel_plan("x", 4)); self.assertEqual(len(levels[1]), 4)
    def test_cycle_detected(self):
        bad = [{"id":"a","depends_on":["b"]},{"id":"b","depends_on":["a"]}]
        self.assertRaises(ValueError, topo_levels, bad)
    def test_summary(self):
        s = plan_summary(decompose("x")); self.assertEqual(s["tasks"], 4); self.assertGreater(s["est_total_usd"], 0)

class SwarmRun(unittest.TestCase):
    def test_mock_run(self):
        r = Swarm().run("build a landing page")
        self.assertEqual(r["failed"], 0); self.assertEqual(r["tasks"], 4)
    def test_parallel_run(self):
        r = Swarm().run("research market", parallel_width=6)
        self.assertEqual(r["tasks"], 8); self.assertEqual(r["failed"], 0)
    def test_memory_written(self):
        s = Swarm(); s.run("goal one"); self.assertGreater(s.memory.stats()["entries"], 0)
    def test_budget_skip(self):
        r = Swarm(budget_usd=0.0).run("anything")
        self.assertTrue(any(v["status"] == "skipped-budget" for v in r["results"].values()))
    def test_ledger_lessons(self):
        s = Swarm(); s.run("g"); self.assertTrue(s.ledger.lessons())
    def test_ledger_stats(self):
        s = Swarm(); s.run("g"); self.assertEqual(s.ledger.stats()["runs"], 1)
    def test_worker_failure_is_data(self):
        class Boom:
            def complete(self, *a): raise RuntimeError("boom")
        r = Swarm(llm=Boom()).run("x"); self.assertEqual(r["failed"], 4)
    def test_openai_no_key(self):
        os.environ.pop("OPENAI_API_KEY", None)
        self.assertRaises(RuntimeError, OpenAIAdapter().complete, "w", "t")
    def test_cost_tracked(self):
        r = Swarm().run("x"); self.assertGreater(r["cost_usd"], 0)

class DashboardMcpCli(unittest.TestCase):
    def test_dashboard_html(self):
        h = render_html(); self.assertIn("NorthSwarm", h); self.assertIn("#C9A227", h)
    def test_dashboard_lists_workers(self): self.assertIn("bug-hunter", render_html())
    def test_mcp_initialize(self):
        self.assertEqual(handle({"method":"initialize","id":1})["result"]["serverInfo"]["name"], "northswarm")
    def test_mcp_tools_list(self):
        self.assertEqual(len(handle({"method":"tools/list","id":1})["result"]["tools"]), len(TOOLS))
    def test_mcp_call_route(self):
        r = handle({"method":"tools/call","id":1,"params":{"name":"route_task","arguments":{"task":"summarize"}}})
        self.assertIn("cheap", r["result"]["content"][0]["text"])
    def test_mcp_unknown_tool(self):
        r = handle({"method":"tools/call","id":1,"params":{"name":"nope","arguments":{}}})
        self.assertIn("error", r)
    def test_mcp_ping(self): self.assertEqual(handle({"method":"ping","id":1})["result"], {})
    def test_cli_workers(self): self.assertEqual(main(["workers", "--team", "code"]), 0)
    def test_cli_route(self): self.assertEqual(main(["route", "summarize this"]), 0)
    def test_cli_plan(self): self.assertEqual(main(["plan", "build app", "--parallel", "3"]), 0)
    def test_cli_run(self): self.assertEqual(main(["run", "build app"]), 0)
    def test_version(self): self.assertEqual(__version__, "0.1.0")

if __name__ == "__main__":
    unittest.main()
