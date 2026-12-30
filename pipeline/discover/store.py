"""SQLite store: dedup (URL, same text, near-duplicate text), keyword metrics, run log, CSV export."""
import os, re, csv, sqlite3, hashlib, datetime as dt
DB = os.environ.get("LEADS_DB", "leads.db")
LEAD_COLS = ["found_at", "name", "platform", "post_date", "url", "text", "location", "requirement", "kind", "budget", "score", "category", "reply", "keyword", "method"]

def connect(path=None):
    c = sqlite3.connect(path or DB); c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS leads(url TEXT PRIMARY KEY, text_hash TEXT, found_at TEXT, name TEXT, platform TEXT, post_date TEXT, text TEXT,
      location TEXT, requirement TEXT, kind TEXT, budget TEXT, score INT, category TEXT, reply TEXT, keyword TEXT, method TEXT, notified INT DEFAULT 0);
    CREATE TABLE IF NOT EXISTS seen(url TEXT PRIMARY KEY, first_seen TEXT);
    CREATE TABLE IF NOT EXISTS keyword_stats(keyword TEXT PRIMARY KEY, queries INT DEFAULT 0, results INT DEFAULT 0, new_posts INT DEFAULT 0, hot INT DEFAULT 0, warm INT DEFAULT 0);
    CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, provider TEXT, status TEXT, queries INT, results INT, new_leads INT, api_calls INT, note TEXT);
    """); return c

def run_index(c): return c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
def _norm(t): return re.sub(r"[^a-z0-9 ]", "", (t or "").lower())
def _hash(t): return hashlib.sha1(" ".join(_norm(t).split()).encode()).hexdigest()
def _words(t): return set(re.findall(r"[a-z0-9]{3,}", _norm(t)))

def is_seen(c, url): return c.execute("SELECT 1 FROM seen WHERE url=?", (url,)).fetchone() is not None
def mark_seen(c, url): c.execute("INSERT OR IGNORE INTO seen VALUES(?,?)", (url, dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")))

def duplicate_reason(c, cand):
    if c.execute("SELECT 1 FROM leads WHERE url=?", (cand["url"],)).fetchone(): return "same_url"
    h = _hash(cand["text"])
    if c.execute("SELECT 1 FROM leads WHERE text_hash=?", (h,)).fetchone(): return "same_text"
    w = _words(cand["text"])
    for r in c.execute("SELECT text FROM leads ORDER BY found_at DESC LIMIT 500"):
        o = _words(r["text"])
        if w and o and len(w & o) / len(w | o) >= 0.8: return "near_duplicate"
    return ""

def save_lead(c, cand, q):
    c.execute("INSERT INTO leads(url,text_hash,found_at,name,platform,post_date,text,location,requirement,kind,budget,score,category,reply,keyword,method) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
      (cand["url"], _hash(cand["text"]), dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds"), cand["name"], cand["platform"], cand["post_date"], cand["text"],
       q["location"], q["requirement"], q["kind"], q["budget"], q["score"], q["category"], q["reply"], cand["keyword"], q["method"]))

def bump_keyword(c, kw, queries=0, results=0, new=0, cat=""):
    c.execute("INSERT OR IGNORE INTO keyword_stats(keyword) VALUES(?)", (kw,))
    c.execute("UPDATE keyword_stats SET queries=queries+?, results=results+?, new_posts=new_posts+?, hot=hot+?, warm=warm+? WHERE keyword=?",
              (queries, results, new, int(cat == "Hot"), int(cat == "Warm"), kw))

def log_run(c, provider, status, queries, results, new, api_calls, note=""):
    c.execute("INSERT INTO runs(ts,provider,status,queries,results,new_leads,api_calls,note) VALUES(?,?,?,?,?,?,?,?)",
              (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds"), provider, status, queries, results, new, api_calls, note)); c.commit()

def export_csv(c, path, only_new_since=None):
    q = "SELECT * FROM leads" + (" WHERE found_at>=?" if only_new_since else "") + " ORDER BY score DESC, found_at DESC"
    rows = c.execute(q, (only_new_since,) if only_new_since else ()).fetchall()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(LEAD_COLS)
        for r in rows: w.writerow([("'" + str(r[k]) if str(r[k])[:1] in "=+-@" else r[k]) if k in ("text", "name") else r[k] for k in LEAD_COLS])
    return len(rows)
