"""Comments on YOUR OWN Facebook Page posts and Instagram business-account media -> 'Opportunities' tab.
Official Meta Graph API only (it cannot read other people's pages). Stores comment text + link, no commenter names.
Token goes in an Authorization header, never in URLs/logs. Logs counts only."""
import os, sys, json, time, datetime as dt, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lead-system"))
import lead_engine as E

V = os.environ.get("GRAPH_VERSION", "v21.0")          # bump if Meta retires it
BASE = f"https://graph.facebook.com/{V}/"
MAX_AGE_DAYS = int(os.environ.get("MAX_AGE_DAYS", "60")); MIN_OPP = int(os.environ.get("MIN_OPP", "40")); DRY = os.environ.get("DRY_RUN") == "1"
POSTS = int(os.environ.get("POSTS_PER_RUN", "25"))

def get(path, **p):
    req = urllib.request.Request(BASE + path + "?" + urllib.parse.urlencode(p), headers={"Authorization": "Bearer " + os.environ["META_ACCESS_TOKEN"]})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        msg = ""
        try: msg = json.load(e).get("error", {}).get("message", "")[:120]
        except Exception: pass
        print(f"graph error {e.code} on {path.split('/')[-1]}: {msg}"); return {}

def fetch_fb(page_id):
    for post in get(f"{page_id}/posts", fields="id,message,permalink_url,created_time", limit=POSTS).get("data", []):
        title = (post.get("message") or "Facebook post")
        for c in get(f"{post['id']}/comments", fields="id,message,created_time,permalink_url", filter="stream", limit=100).get("data", []):
            yield "Facebook", c.get("permalink_url") or f"{post['permalink_url']}#c{c['id']}", title, c.get("message", ""), c.get("created_time", "")

def fetch_ig(ig_id):
    for m in get(f"{ig_id}/media", fields="id,caption,permalink,timestamp", limit=POSTS).get("data", []):
        title = m.get("caption") or "Instagram post"
        for c in get(f"{m['id']}/comments", fields="id,text,timestamp", limit=100).get("data", []):
            yield "Instagram", f"{m['permalink']}#c{c['id']}", title, c.get("text", ""), c.get("timestamp", "")

def sources():
    if os.environ.get("META_PAGE_ID"): yield from fetch_fb(os.environ["META_PAGE_ID"])
    if os.environ.get("META_IG_USER_ID"): yield from fetch_ig(os.environ["META_IG_USER_ID"])

def run(gen, existing, seq):
    by = {}
    stats = {"comments": 0, "kept": 0, "duplicate": 0, "low_or_spam": 0, "old": 0}
    new, cutoff = [], (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=MAX_AGE_DAYS)).strftime("%Y-%m-%dT%H:%M:%S")
    for platform, url, title, text, when in gen:
        stats["comments"] += 1; by[platform] = by.get(platform, 0) + 1
        if when and when[:19] < cutoff: stats["old"] += 1; continue
        if url in existing: stats["duplicate"] += 1; continue
        row = E.opp_row(platform, url, title, text, seq + len(new) + 1)
        if int(row["intent_score"]) < MIN_OPP: stats["low_or_spam"] += 1; continue
        existing.add(url); new.append(row); stats["kept"] += 1
    stats['by'] = by
    return new, stats

def main():
    if not os.environ.get("META_ACCESS_TOKEN"):
        print("meta: META_ACCESS_TOKEN not set -> sources marked 'Not configured'")
        if not DRY and os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"):
            import sheet; ws0 = sheet.open_tab("Opportunities", E.OPP_COLS)
            for s in ("Instagram - own account", "Facebook Page - own"): sheet.record_status(ws0, s, "Not configured", note="Add Meta token/ids")
        return
    existing, seq, ws = set(), 0, None
    if not DRY:
        import sheet
        ws = sheet.open_tab("Opportunities", E.OPP_COLS); rows = sheet.existing_rows(ws)
        existing = {r["source_url"] for r in rows}; seq = len(rows)
    new, stats = run(sources(), existing, seq)
    if new and not DRY: sheet.append(ws, E.OPP_COLS, new)
    if not DRY:
        kept = {}
        for r in new: kept[r["platform"]] = kept.get(r["platform"], 0) + 1
        for plat, src, env in (("Instagram", "Instagram - own account", "META_IG_USER_ID"), ("Facebook", "Facebook Page - own", "META_PAGE_ID")):
            if os.environ.get(env): sheet.record_status(ws, src, "Active", stats["by"].get(plat, 0), kept.get(plat, 0))
    print(("DRY RUN " if DRY else "") + "meta run:", stats)

if __name__ == "__main__": main()
