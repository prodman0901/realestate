"""Find public Reddit posts from people looking to buy a flat around Beltarodi/Nagpur and append them to the Sheet.
Reads public posts via Reddit's official API (PRAW). Never messages anyone. Logs COUNTS ONLY (no names/post text)."""
import os, sys, time, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lead-system"))
import lead_engine as E

SUBS = os.environ.get("SUBREDDITS", "nagpur+propertyinnagpur+IndianRealEstate+india+IndiaInvestments").split("+")
QUERIES = ["flat Nagpur", "2bhk Nagpur", "3bhk Nagpur", "apartment Nagpur buy", "Beltarodi", "Besa Nagpur", "Manish Nagar", "Wardha Road flat"]
MAX_AGE_DAYS = int(os.environ.get("MAX_AGE_DAYS", "30"))
MIN_SCORE = int(os.environ.get("MIN_SCORE", "20"))
DRY = os.environ.get("DRY_RUN") == "1"

def candidates():
    import praw
    r = praw.Reddit(client_id=os.environ["REDDIT_CLIENT_ID"], client_secret=os.environ["REDDIT_CLIENT_SECRET"],
                    user_agent=os.environ.get("REDDIT_USER_AGENT", "beltarodi-lead-research/0.1 (read-only)"))
    r.read_only = True
    seen, cutoff = set(), time.time() - MAX_AGE_DAYS * 86400
    for sub in SUBS:
        for q in QUERIES:
            for p in r.subreddit(sub).search(q, sort="new", time_filter="month", limit=25):
                if p.id in seen or p.created_utc < cutoff or p.over_18: continue
                seen.add(p.id); yield sub, p
            time.sleep(1)

def main():
    if not os.environ.get("REDDIT_CLIENT_ID"):
        print("reddit: credentials not set -> source marked 'Not configured'")
        if not DRY and os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"):
            import sheet, lead_engine as _E; sheet.record_status(sheet.open_tab("Opportunities", E.OPP_COLS), "Reddit", "Not configured", note="Skipped by choice / no API app")
        return
    stats = {"scanned": 0, "not_buyer": 0, "no_nagpur": 0, "low_intent": 0, "duplicate": 0, "added": 0, "opportunities": 0}
    rows_new = []
    ws = ws_o = None; opps = []; opp_seen = set(); opp_n = 0
    if not DRY:
        import sheet
        ws = sheet.open_leads_tab(E.COLS); existing = sheet.existing_rows(ws)
        ws_o = sheet.open_tab('Opportunities', E.OPP_COLS); o = sheet.existing_rows(ws_o); opp_seen = {r['source_url'] for r in o}; opp_n = len(o)
    else: existing = []
    for sub, p in candidates():
        stats["scanned"] += 1
        text = f"{p.title}\n{p.selftext or ''}".strip()
        a = E.analyze(text)
        if a["genuine_buyer"] and not a["asks_to_buy"] and ("nagpur" in text.lower() or a["location"] not in ("Unknown", "Outside Nagpur")):
            url = f"https://www.reddit.com{p.permalink}"   # early-stage question -> Opportunities (not a lead)
            orow = E.opp_row("Reddit", url, p.title, text, opp_n + len(opps) + 1)
            if int(orow["intent_score"]) >= 40 and url not in opp_seen: opps.append(orow); opp_seen.add(url); stats["opportunities"] += 1
        if not a["genuine_buyer"] or not a["asks_to_buy"]: stats["not_buyer"] += 1; continue
        if "nagpur" not in text.lower() and a["location"] in ("Unknown", "Outside Nagpur") and sub.lower() != "nagpur": stats["no_nagpur"] += 1; continue
        row = E.build_row("Reddit", f"https://www.reddit.com{p.permalink}", f"u/{p.author}" if p.author else "", text[:2000], seq=len(existing) + len(rows_new) + 1)
        if int(row["intent_score"]) < MIN_SCORE: stats["low_intent"] += 1; continue
        if E.find_dup(row, existing + rows_new): stats["duplicate"] += 1; continue
        rows_new.append(row); stats["added"] += 1
    if rows_new and not DRY: sheet.append(ws, E.COLS, rows_new)
    if opps and not DRY: sheet.append(ws_o, E.OPP_COLS, opps)
    if not DRY: sheet.record_status(ws, "Reddit", "Active", stats["scanned"], stats["added"] + stats["opportunities"])
    print(("DRY RUN " if DRY else "") + "reddit run:", stats)   # counts only: no personal data in logs

main()
