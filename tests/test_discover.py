"""End-to-end tests with local fake servers (no internet, no real keys). Run: python3 tests/test_discover.py"""
import os, sys, json, tempfile, threading, http.server, sqlite3
ROOT = os.path.join(os.path.dirname(__file__), ".."); sys.path.insert(0, ROOT)
from pipeline.discover import run, store, notify, extract, qualify, providers

SENT = []; MODE = {"cse": "ok"}
FIX = json.load(open(os.path.join(ROOT, "tests/fixtures/sample_results.json")))
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj=None, raw=None):
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(raw if raw is not None else json.dumps(obj or {}).encode())
    def do_GET(self):
        if self.path.startswith("/cse"):
            if MODE["cse"] == "quota": return self._send(429, {})
            items = [{"title": f["title"], "snippet": f["snippet"], "link": f["url"], "pagemap": {"metatags": [{"article:published_time": f["date"]}]}} for f in FIX if f["platform"] == "Instagram"]
            return self._send(200, {"items": items})
        if self.path.startswith("/ddg"): return self._send(202, raw=b"<html>anomaly captcha</html>")
        self._send(404)
    def do_POST(self):
        n = int(self.headers["Content-Length"]); body = json.loads(self.rfile.read(n))
        if "/bot" in self.path: SENT.append(body["text"]); return self._send(200, {"ok": True})
        if "generateContent" in self.path:
            ans = {"category": "Hot", "score": 91, "kind": "rent", "requirement": "2BHK rent", "budget": "₹15,000/month", "location": "Dharampeth"}
            return self._send(200, {"candidates": [{"content": {"parts": [{"text": json.dumps(ans)}]}}]})
        self._send(404)
srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
B = f"http://127.0.0.1:{srv.server_port}"
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name, extra)

for k in ("GOOGLE_CSE_KEY", "GOOGLE_CSE_CX", "TELEGRAM_BOT_TOKEN", "GEMINI_API_KEY"): os.environ.pop(k, None)
os.environ["REQUEST_DELAY_SECONDS"] = "0"; tmp = tempfile.mkdtemp(); fx = os.path.join(ROOT, "tests/fixtures/sample_results.json")

# 1. extraction + qualification on fixtures
c = lambda i: extract.to_candidate(FIX[i], "kw")
check("profile URL rejected", extract.to_candidate(FIX[5], "kw") is None)
check("name parsed from IG title", c(0)["name"] == "Rahul Mehta")
check("tracking params stripped", c(0)["url"] == "https://instagram.com/p/aaa111")
cats = {i: qualify.qualify(c(i))["category"] for i in (0, 1, 2, 3, 4)}
check("hot/warm/irrelevant classes", cats[0] == "Hot" and cats[1] in ("Hot", "Warm") and cats[3] == "Irrelevant" and cats[4] in ("Irrelevant", "Cold"), str(cats))
q0 = qualify.qualify(c(0)); check("budget/requirement extracted, not invented", q0["budget"] == "₹15,000/month" and q0["bhk"] == "2", f"{q0['budget']} {q0['requirement']}")
check("no budget invented when absent", qualify.qualify(c(2))["budget"] == "")

# 2. full pipeline on fixtures (DB #1), incl. duplicates
db = os.path.join(tmp, "a.db"); csvp = os.path.join(tmp, "o.csv"); os.environ["MAX_QUERIES"] = "2"
st, ps = run.main(["--fixtures", fx, "--db", db, "--out", csvp])
con = sqlite3.connect(db); n = con.execute("select count(*) from leads").fetchone()[0]
check("duplicate URL + near-duplicate dropped", st["seen"] + st["duplicate"] >= 2, str({k: st[k] for k in ("seen", "duplicate")}))
check("ads/news/irrelevant not saved", st["irrelevant"] >= 2 and n == st["new"], f"saved={n} irrelevant={st['irrelevant']}")
check("fixture run labelled FIXTURE", ps == {"FIXTURE": "ok"})
st2, _ = run.main(["--fixtures", fx, "--db", db, "--out", csvp])
check("second run adds nothing (idempotent)", st2["new"] == 0, str(st2["new"]))
check("CSV written with URLs", os.path.getsize(csvp) > 100 and "https://" in open(csvp).read())

# 3. Telegram (fake server): hot leads sent once
os.environ.update({"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "1", "TELEGRAM_API_BASE": B})
con = store.connect(db); r1 = notify.notify_hot(con); r2 = notify.notify_hot(con)
check("telegram sends hot leads once", r1["sent"] >= 1 and r2["sent"] == 0 and any("NEW HOT LEAD" in s and "Post: https://" in s for s in SENT), str((r1, r2)))
check("telegram not_configured handled", (os.environ.pop("TELEGRAM_BOT_TOKEN"), notify.notify_hot(con))[1]["status"] == "not_configured")

# 4. providers: Google CSE (fake), quota-blocked, DuckDuckGo CAPTCHA -> blocked not bypassed
os.environ.update({"GOOGLE_CSE_KEY": "k", "GOOGLE_CSE_CX": "x", "GOOGLE_CSE_BASE": B + "/cse", "DDG_BASE": B + "/ddg", "PROVIDERS": "google_cse"})
db2 = os.path.join(tmp, "b.db"); st3, ps3 = run.main(["--db", db2, "--out", csvp])
check("live path via CSE finds posts", ps3.get("google_cse") == "ok" and st3["new"] >= 1, str(st3["new"]))
MODE["cse"] = "quota"; db3 = os.path.join(tmp, "c.db"); st4, ps4 = run.main(["--db", db3, "--out", csvp])
check("CSE quota -> reported blocked, nothing claimed", ps4.get("google_cse") == "blocked" and st4["queries"] == 0)
os.environ["PROVIDERS"] = "duckduckgo"; db4 = os.path.join(tmp, "d.db"); st5, ps5 = run.main(["--db", db4, "--out", csvp])
check("DuckDuckGo CAPTCHA -> blocked, not bypassed", ps5.get("duckduckgo") == "blocked" and st5["queries"] == 0)
for k in ("GOOGLE_CSE_KEY", "GOOGLE_CSE_CX"): os.environ.pop(k)
os.environ["PROVIDERS"] = "google_cse"; db5 = os.path.join(tmp, "e.db"); st6, ps6 = run.main(["--db", db5, "--out", csvp])
check("no keys -> not_configured", ps6.get("google_cse") == "not_configured")

# 5. Gemini refinement (fake) + fallback
os.environ.update({"GEMINI_API_KEY": "g", "GEMINI_API_BASE": B + "/v1beta"})
a = {}; qa = qualify.qualify(c(0), a); check("gemini refines category", qa["method"] == "gemini" and qa["score"] == 91 and a["ai_calls"] == 1)
os.environ["GEMINI_API_BASE"] = "http://127.0.0.1:9"; a = {}; qa = qualify.qualify(c(0), a)
check("gemini failure falls back to rules", qa["method"] == "rules" and a["ai_failed"] == 1)
check("rotation uses different queries per run", [x["keyword"] for x in __import__("pipeline.discover.queries", fromlist=["x"]).slice_for_run(0, 3)] != [x["keyword"] for x in __import__("pipeline.discover.queries", fromlist=["x"]).slice_for_run(1, 3)])
print("\nALL PASSED" if ok else "\nSOME FAILED"); sys.exit(0 if ok else 1)
