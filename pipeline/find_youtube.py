"""Find public YouTube comments on Nagpur property videos that show early buying intent -> 'Opportunities' tab.
Uses the official YouTube Data API v3 (free quota). Stores comment text + link only (no commenter names): reply publicly as a human.
Logs counts only."""
import os, sys, json, time, datetime as dt, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lead-system"))
import lead_engine as E

API = "https://www.googleapis.com/youtube/v3/"
CHANNELS = os.environ.get("YT_CHANNELS", "UCEyvZKC8-4Z607-lW7KA84Q,UCpmc3Dns1qymn_ri7AYRtLg").split(",")  # Dharna Property, NagpurProperty.com
QUERIES = ["Nagpur flat walkthrough", "Nagpur 2bhk 3bhk apartment", "Beltarodi Besa flats", "Wardha Road Nagpur property"]
MAX_AGE_DAYS = int(os.environ.get("MAX_AGE_DAYS", "60")); MIN_OPP = int(os.environ.get("MIN_OPP", "40")); DRY = os.environ.get("DRY_RUN") == "1"

def get(path, **p):
    p["key"] = os.environ["YOUTUBE_API_KEY"]
    with urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)

def videos():
    vids = {}
    for ch in CHANNELS:  # uploads playlist = UU + channel id minus "UC"  (1 quota unit)
        try:
            for it in get("playlistItems", part="snippet", playlistId="UU" + ch.strip()[2:], maxResults=10).get("items", []):
                vids[it["snippet"]["resourceId"]["videoId"]] = it["snippet"]["title"]
        except urllib.error.HTTPError as e: print("playlist skipped", e.code)
    after = (dt.datetime.utcnow() - dt.timedelta(days=365)).strftime("%Y-%m-%dT00:00:00Z")
    for q in QUERIES:  # 100 quota units each
        try:
            for it in get("search", part="snippet", q=q, type="video", maxResults=10, publishedAfter=after, regionCode="IN").get("items", []):
                vids[it["id"]["videoId"]] = it["snippet"]["title"]
        except urllib.error.HTTPError as e: print("search skipped", e.code)
    return vids

def main():
    if not os.environ.get("YOUTUBE_API_KEY"):
        print("youtube: YOUTUBE_API_KEY not set -> source marked 'Not configured'")
        if not DRY and os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"):
            import sheet; sheet.record_status(sheet.open_tab("Opportunities", E.OPP_COLS), "YouTube", "Not configured", note="Add YOUTUBE_API_KEY secret")
        return
    stats = {"videos": 0, "comments": 0, "kept": 0, "duplicate": 0, "low_or_spam": 0}
    ws = None; existing = set(); seq = 0
    if not DRY:
        import sheet
        ws = sheet.open_tab("Opportunities", E.OPP_COLS); rows = sheet.existing_rows(ws)
        existing = {r["source_url"] for r in rows}; seq = len(rows)
    new, cutoff = [], (dt.datetime.utcnow() - dt.timedelta(days=MAX_AGE_DAYS)).isoformat()
    for vid, title in videos().items():
        stats["videos"] += 1
        try: d = get("commentThreads", part="snippet", videoId=vid, maxResults=100, order="time", textFormat="plainText")
        except urllib.error.HTTPError: continue   # comments disabled / quota
        for th in d.get("items", []):
            s = th["snippet"]["topLevelComment"]["snippet"]; stats["comments"] += 1
            if s["publishedAt"] < cutoff: continue
            url = f"https://www.youtube.com/watch?v={vid}&lc={th['id']}"
            if url in existing: stats["duplicate"] += 1; continue
            row = E.opp_row("YouTube", url, title, s["textDisplay"], seq + len(new) + 1)
            if int(row["intent_score"]) < MIN_OPP: stats["low_or_spam"] += 1; continue
            existing.add(url); new.append(row); stats["kept"] += 1
        time.sleep(0.3)
    if new and not DRY: sheet.append(ws, E.OPP_COLS, new)
    if not DRY: sheet.record_status(ws, "YouTube", "Active", stats["comments"], stats["kept"])
    print(("DRY RUN " if DRY else "") + "youtube run:", stats)

main()
