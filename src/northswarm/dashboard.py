# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Abu Samet Ibna Haque
"""Navy/gold swarm dashboard (stdlib http.server)."""
import html, json
from http.server import BaseHTTPRequestHandler, HTTPServer
from .workers import WORKERS, teams
from .orchestrator import Swarm

def render_html(swarm=None):
    swarm = swarm or Swarm()
    cards = "".join(
        f"<div class=card><b>{html.escape(w.name)}</b><span>{w.team} · {w.tier}</span></div>"
        for w in WORKERS)
    lessons = "".join(f"<li>{html.escape(l)}</li>" for l in swarm.ledger.lessons()) or "<li>No runs yet</li>"
    return f"""<!doctype html><html><head><meta charset=utf-8><title>NorthSwarm</title>
<style>body{{font-family:system-ui;background:#0A1F44;color:#fff;margin:0;padding:24px}}
h1{{color:#C9A227}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px}}
.card{{background:#12295c;border:1px solid #C9A22755;border-radius:12px;padding:12px}}
.card span{{display:block;color:#bcd;font-size:12px;margin-top:4px}}</style></head>
<body><h1>🐝 NorthSwarm</h1><p>{len(WORKERS)} workers · {len(teams())} teams · queen-led parallel agents</p>
<h2>Lessons from run history</h2><ul>{lessons}</ul><h2>Worker registry</h2><div class=grid>{cards}</div>
</body></html>"""

def serve(port=8795):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = render_html().encode()
            self.send_response(200); self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a): pass
    print(f"NorthSwarm dashboard: http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), H).serve_forever()
