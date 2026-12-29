"""OPT-IN, UNOFFICIAL: public Instagram/Facebook comments via Apify actors (third-party scrapers). No login, no cookies.
This is outside Meta's official API and against Meta's terms; Apify (not your accounts) makes the requests and actors can break or get blocked.
Stores comment text + link only: usernames in the scraper output are never read or saved. Logs counts only. Posting replies stays manual (no DMs)."""
import os, sys, json, hashlib, datetime as dt, urllib.request, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lead-system"))
import lead_engine as E

ROOT = os.path.join(os.path.dirname(__file__), "..")
IG_COMMENTS = os.environ.get("APIFY_IG_COMMENTS_ACTOR", "apify~instagram-comment-scraper")
IG_HASHTAGS = os.environ.get("APIFY_IG_HASHTAG_ACTOR", "apify~instagram-hashtag-scraper")      # unverified name: check on Apify Store
FB_COMMENTS = os.environ.get("APIFY_FB_COMMENTS_ACTOR", "apify~facebook-comments-scraper")     # unverified name: check on Apify Store
HASHTAGS = [h for h in os.environ.get("INSTAGRAM_HASHTAGS", "nagpurrealestate,nagpurproperty,nagpurflats,nagpur2bhk").split(",") if h]
MAX_POSTS = int(os.environ.get("MAX_POSTS", "15")); COMMENTS_PER_POST = int(os.environ.get("COMMENTS_PER_POST", "50"))
MIN_OPP = int(os.environ.get("MIN_OPP", "40")); DRY = os.environ.get("DRY_RUN") == "1"

def run_actor(actor, payload, max_items):
    req = urllib.request.Request(f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?maxItems={max_items}&timeout=240",
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["APIFY_TOKEN"]})
    try:
        with urllib.request.urlopen(req, timeout=300) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        print(f"apify error {e.code} for {actor}"); return []

def targets(fname):
    p = os.path.join(ROOT, "targets", fname)
    return [l.strip() for l in open(p) if l.strip() and not l.startswith("#")] if os.path.exists(p) else []

def ig_posts():
    urls = targets("instagram_posts.txt")
    if HASHTAGS:
        for it in run_actor(IG_HASHTAGS, {"hashtags": HASHTAGS, "resultsLimit": 10}, 60):
            u = it.get("url") or ""
            if "/p/" in u or "/reel/" in u: urls.append(u)
    return list(dict.fromkeys(urls))[:MAX_POSTS]

def comment_items(platform, actor, payload, limit):
    for it in run_actor(actor, payload, limit):
        text = it.get("text") or it.get("message") or ""
        post = it.get("postUrl") or it.get("inputUrl") or it.get("facebookUrl") or it.get("url") or ""
        cid = str(it.get("id") or hashlib.sha1((post + text).encode()).hexdigest()[:12])   # never read username fields
        yield platform, f"{post}#c{cid}", (it.get("postTitle") or platform + " post"), text

def gather():
    ig = ig_posts()
    if ig: yield from comment_items("Instagram", IG_COMMENTS, {"directUrls": ig, "resultsLimit": COMMENTS_PER_POST}, len(ig) * COMMENTS_PER_POST)
    fb = targets("facebook_posts.txt")[:MAX_POSTS]
    if fb: yield from comment_items("Facebook", FB_COMMENTS, {"startUrls": [{"url": u} for u in fb], "resultsLimit": COMMENTS_PER_POST}, len(fb) * COMMENTS_PER_POST)

def run(gen, existing, seq):
    stats = {"comments": 0, "kept": 0, "duplicate": 0, "low_or_spam": 0}; new = []
    for platform, url, title, text in gen:
        stats["comments"] += 1
        if url in existing: stats["duplicate"] += 1; continue
        row = E.opp_row(platform, url, title, text, seq + len(new) + 1)
        if int(row["intent_score"]) < MIN_OPP: stats["low_or_spam"] += 1; continue
        row["notes"] = "unofficial third-party scraper (public post, no login)"
        existing.add(url); new.append(row); stats["kept"] += 1
    return new, stats

def main():
    if not os.environ.get("APIFY_TOKEN"):
        print("apify: APIFY_TOKEN not set -> sources marked 'Not configured'"); return
    existing, seq, ws = set(), 0, None
    if not DRY:
        import sheet
        ws = sheet.open_tab("Opportunities", E.OPP_COLS); rows = sheet.existing_rows(ws); existing = {r["source_url"] for r in rows}; seq = len(rows)
    new, stats = run(gather(), existing, seq)
    if new and not DRY: sheet.append(ws, E.OPP_COLS, new)
    if not DRY:
        for plat, src in (("Instagram", "Instagram - public posts (unofficial scraper)"), ("Facebook", "Facebook public pages (unofficial scraper)")):
            sheet.record_status(ws, src, "Active (unofficial)", "", sum(1 for r in new if r["platform"] == plat), "third-party scraper; may break or be blocked")
    print(("DRY RUN " if DRY else "") + "apify run:", stats)

if __name__ == "__main__": main()
