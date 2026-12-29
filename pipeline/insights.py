"""Content ideas from recurring buyer questions + which content attracts qualified enquiries.
Usage: python pipeline/insights.py [--opps opportunities.csv] [--leads leads.csv]   (or reads the Sheet if Google env vars are set)
Counts come only from your data; with no data it says so."""
import argparse, csv, os, sys, collections
IDEAS = {
 "Price enquiry": "Price & payment-plan explainer (brochure plan: 15% at booking, stage-wise; quote prices only from the builder's sheet)",
 "Location enquiry": "Beltarodi location & map walkthrough (D-Mart, schools, hospitals, bus stand, railway as shown on the brochure map)",
 "Availability enquiry": "2 BHK vs 3 BHK layouts video from the brochure floor plans (+ availability once the builder confirms)",
 "Area research": "'Is Beltarodi a good place to live?' / Beltarodi vs Besa vs Manish Nagar guide (verified facts only)",
 "Contact request": "Pinned comment / bio line with how to enquire; brochure share post",
 "Site visit request": "Site-visit walkthrough reel + weekend visit slots post"}
QUAL = {"Qualified", "Visit scheduled", "Visit done", "Booked"}; VISIT = {"Visit done", "Booked"}

def load(path, kind):
    if path: return list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    if os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"):
        sys.path.insert(0, os.path.dirname(__file__)); import sheet
        import gspread, json
        from google.oauth2.service_account import Credentials
        c = Credentials.from_service_account_info(json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]), scopes=sheet.SCOPES)
        return gspread.authorize(c).open_by_key(os.environ["GOOGLE_SHEET_ID"]).worksheet(kind).get_all_records(default_blank="")
    return []

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--opps", default=""); ap.add_argument("--leads", default=""); a = ap.parse_args()
    opps, leads = load(a.opps, "Opportunities"), load(a.leads, "Leads")
    print("# Content & conversion insights\n")
    useful = [o for o in opps if o.get("intent") in ("Medium", "High", "Very high")]
    if not useful: print("No qualifying engagement data yet. Nothing to recommend.\n")
    else:
        c = collections.Counter(o["engagement_type"] for o in useful)
        print("## Recurring questions -> content ideas (by count)")
        for typ, n in c.most_common():
            if typ in IDEAS: print(f"- **{typ}** x{n}: {IDEAS[typ]}")
        loc = collections.Counter(o["location"] for o in useful if o.get("location") not in ("", "Unknown"))
        if loc: print("\nMentioned areas:", ", ".join(f"{k} ({v})" for k, v in loc.most_common()))
    print("\n## Which content attracts qualified enquiries (from Leads.content_ref)")
    by = collections.defaultdict(lambda: [0, 0, 0])
    for l in leads:
        ref = (l.get("content_ref") or "").strip()
        if not ref: continue
        by[ref][0] += 1; by[ref][1] += l.get("stage") in QUAL; by[ref][2] += l.get("stage") in VISIT
    if not by: print("No leads tagged with a content_ref yet.")
    for ref, (n, q, v) in sorted(by.items(), key=lambda kv: (-kv[1][1], -kv[1][0])): print(f"- {ref}: {n} enquiries, {q} qualified, {v} visits done")

main()
