#!/usr/bin/env python3
"""Lead discovery helper for Shree Jalaram Vatika 2 (Beltarodi, Nagpur). Stdlib only.
Commands: analyze | add | export-new | list.   Data: leads.csv (local log used for dedup).
Only record PUBLIC posts or messages people sent you. Never store phone numbers without consent."""
import argparse, csv, json, os, re, sys, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
LOG, SYNC = os.path.join(HERE, "leads.csv"), os.path.join(HERE, ".synced_ids")
COLS = ["lead_id","date_found","source_type","channel","source_url","handle_or_name","content_ref","post_text","icp","bhk",
 "budget_lakh","location","timeline_days","asks_to_buy","funds_ready","asked_pricing","asked_visit","genuine_buyer",
 "intent_score","intent","stage","consent_to_contact","phone","next_followup","suggested_reply","duplicate_of","notes"]
WITHOUT = ["Facebook group","Facebook public post","Property portal","Reddit","Quora","LinkedIn","Referral partner","Local community"]
WITH = ["Instagram","Facebook page","YouTube Shorts","SEO / Google search","Google Business Profile"]
RERA = "PM1190002600808"

LOCS = [("Beltarodi","beltarodi|beltarodi"),("Besa","\\bbesa\\b"),("Manish Nagar","manish\\s*nagar"),("Somalwada","somalwada"),
 ("Wardha Road","wardha\\s*(road|rd)")]
OTHER_NGP = r"pratap\s*nagar|trimurti|ajni|dharampeth|manewada|hingna|narendra\s*nagar|khamla|jaitala|mihan|sadar|sitabuldi|nagpur"
OUTSIDE = r"pune|mumbai|bengaluru|bangalore|hyderabad|delhi|gurgaon|gurugram|noida|chennai|dubai|abroad|nri|usa|\bus\b|uk\b|singapore"

def detect_location(t):
    for name, rx in LOCS:
        if re.search(rx, t): return name
    if re.search(OTHER_NGP, t): return "Other Nagpur"
    if re.search(OUTSIDE, t): return "Outside Nagpur"
    return "Unknown"

def detect_budget(t):
    m = re.search(r"(\d+(?:\.\d+)?)(?:\s*(?:-|to)\s*(\d+(?:\.\d+)?))?\s*(cr|crore|crores|l|lac|lacs|lakh|lakhs|lk)\b", t)
    if not m: return ""
    v = float(m.group(2) or m.group(1)); return round(v * (100 if m.group(3).startswith("c") else 1), 1)

def detect_timeline(t):
    if re.search(r"immediately|asap|urgent|this month|next month|within a month", t): return 30
    m = re.search(r"(?:within|in|next|by|after)\s*(\d+)\s*(day|week|month|year)", t)
    if m: return int(m.group(1)) * {"day":1,"week":7,"month":30,"year":365}[m.group(2)]
    if re.search(r"this year", t): return 180
    return ""

def detect_icp(t):
    if re.search(OUTSIDE, t) and re.search(r"nri|\blive in|\blives in|living in|work(ing)? in|based in|settled|staying in|from nagpur|native|abroad|relocat|my parents", t): return "Nagpur-origin outstation"
    if re.search(r"invest|rental yield|roi\b|resale|appreciation", t): return "Investor"
    if re.search(r"upgrade|bigger|more space|growing family|currently (in|live in|living in) (a )?[12]\s*bhk|joint family", t): return "Family upgrader"
    if re.search(r"first (home|flat|house|time)|newly married|just married|\bcouple\b|starting a family|first-time", t): return "First-time buyer"
    if re.search(r"salaried|software|\bit\b (job|professional)|my job|office|commute|mihan|working professional", t): return "Working professional"
    return "Unclassified"

def analyze(text):
    t = text.lower()
    b = re.search(r"\b([1-4])\s*[- ]?\s*bhk\b", t)
    a = {
      "bhk": b.group(1) if b else "", "budget_lakh": detect_budget(t), "location": detect_location(t),
      "timeline_days": detect_timeline(t), "icp": detect_icp(t),
      "asks_to_buy": bool(re.search(r"looking (for|to buy)|want to buy|planning to buy|need (a )?(flat|apartment|[23]\s*bhk)|suggest|recommend|interested in buying|searching for|buy (a )?(flat|apartment|home|house)", t)),
      "funds_ready": bool(re.search(r"pre-?approved|loan (is )?(approved|sanctioned)|sanctioned|own funds|funds ready", t)),
      "asked_pricing": bool(re.search(r"\bprice|\bcost\b|\brate\b|per sq|quote", t)),
      "asked_visit": bool(re.search(r"site visit|schedule a visit|want to visit|can i visit|see the flat|come and see", t)),
    }
    seller = bool(re.search(r"for sale|\bresale\b|ready possession|booking open|call now|dm for|we offer|limited units|pre-?launch|for rent|on rent|to let|on lease|looking for (a )?(tenant|buyer)|\brent\b", t))
    a["genuine_buyer"] = not seller
    return a

def score(a):
    if not a["genuine_buyer"]: return 0
    tl = a["timeline_days"]
    s = 15*bool(a["budget_lakh"]) + 10*(a["location"] not in ("Unknown",)) + 10*bool(a["bhk"]) + 20*a["asks_to_buy"] \
      + (25 if tl != "" and tl <= 30 else 10 if tl != "" and tl <= 90 else 0) + 15*a["funds_ready"] + 10*a["asked_pricing"] + 20*a["asked_visit"]
    return min(100, s)
def label(s): return "High" if s >= 70 else "Medium" if s >= 40 else "Low"

def reply(a, name, enquiry):
    n = f" {name}" if name else ""
    icp_line = {
     "First-time buyer": "For a first home, the plan is stage-wise (15% at booking, rest linked to construction progress); happy to explain the full cost incl. GST and registration.",
     "Family upgrader": "It has 2 BHK (about 1120-1260 sq ft super built-up) and 3 BHK (about 1503-1550 sq ft) layouts, lift with power backup, gym and terrace garden.",
     "Working professional": "It is on the Wardha Road side; the project map shows D-Mart, schools, hospitals, bus stand and railway station close by.",
     "Nagpur-origin outstation": "I can share a video walkthrough and arrange a family site visit on your next trip to Nagpur.",
     "Investor": "I can share the brochure facts, but I can't quote return or appreciation numbers.",
    }.get(a["icp"], "It has 2 BHK and 3 BHK flats on the Wardha Road side, with commercial space on the ground and first floors.")
    intro = f"Hi{n}, I'm a channel partner for Shree Jalaram Vatika 2, Beltarodi, Nagpur (MahaRERA {RERA})."
    want = f" I see you're looking for a {a['bhk']} BHK." if a["bhk"] else ""
    public = f"{intro}{want} {icp_line} Happy to share the brochure if useful; do shortlist other projects too. (Brochure images are representative.)"
    # next qualification question for WhatsApp follow-up
    q = ("Is it a 2 BHK or 3 BHK you need?" if not a["bhk"] else "What budget range (all-in) are you considering?" if not a["budget_lakh"]
         else "Which area do you prefer: Beltarodi/Besa/Manish Nagar/Somalwada or elsewhere?" if a["location"] == "Unknown"
         else "Are you planning to buy within 1, 3 or 6 months?" if a["timeline_days"] == ""
         else "Would Saturday or Sunday suit you for a ~45-minute site visit? I'll confirm unit availability and official pricing with the builder first.")
    follow = f"Hi{n}, thanks for your interest in Shree Jalaram Vatika 2. {q} (Reply STOP to opt out.)"
    return follow if enquiry else public

def norm_phone(p): return re.sub(r"\D", "", p or "")[-10:]
def words(s): return set(re.findall(r"[a-z0-9]{3,}", (s or "").lower()))
def find_dup(row, rows):
    for r in rows:
        if row["source_url"] and row["source_url"] == r["source_url"]: return r["lead_id"], "same URL"
        if norm_phone(row["phone"]) and norm_phone(row["phone"]) == norm_phone(r["phone"]): return r["lead_id"], "same phone"
        if row["handle_or_name"] and row["channel"] == r["channel"] and row["handle_or_name"].lower() == r["handle_or_name"].lower() \
           and row["bhk"] == r["bhk"] and row["location"] == r["location"]: return r["lead_id"], "same handle+channel+requirement"
        a, b = words(row["post_text"]), words(r["post_text"])
        if len(a) > 6 and len(b) > 6 and len(a & b) / len(a | b) >= 0.8: return r["lead_id"], "near-identical text"
    return None

def load():
    if not os.path.exists(LOG): return []
    with open(LOG, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def write_rows(path, rows, header=True):
    new = not os.path.exists(path) or path != LOG
    with open(path, "w" if path != LOG else "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS); 
        if new and header: w.writeheader()
        w.writerows(rows)

# ---------- Engagement opportunities (Database A): public comments/questions, NOT leads ----------
OPP_COLS = ["opp_id","date_found","platform","source_url","source_title","comment_text","engagement_type","icp","intent_score","intent",
            "stated_requirements","location","bhk","suggested_response","status","notes"]
ENG_RULES = [  # (type, score, regex) - English + Hinglish; highest matching score wins
 ("Site visit request", 90, r"site visit|visit (kar|karna|possible|kab)|can (i|we) visit|\bbook(ing)?\b|appointment|kab (aa|mil)"),
 ("Contact request", 80, r"\bcontact\b|number|whatsapp|call me|brochure|\bdetails\b|\bdm\b|inbox|sampark|संपर्क"),
 ("Availability enquiry", 75, r"available|availability|possession|\bunits?\b|kitne (flat|unit)|ready to move"),
 ("Price enquiry", 75, r"\bprice|\brate\b|kitna|kitne ka|\bcost\b|\bemi\b|\bloan\b|kimat|कीमत|किंमत|रेट|price kya|rate kya"),
 ("Location enquiry", 70, r"location|kaha\b|kahan|where is|address|\bmap\b|कहाँ|कुठे"),
 ("Area research", 45, r"which area|best area|good area|kaisa|kaise|worth|good place|buy or rent|rent or buy|suggest|recommend|compare|connectivity|safe\b|\?"),
 ("Praise / low intent", 10, r"\bnice\b|great|\bwow\b|beautiful|awesome|superb|good project|congrat"),
]
SPAM = r"https?://|www\.|dm for|call us|contact us|\bwe (offer|provide|have)\b|subscribe|follow me"
RESP = {
 "Site visit request": "Happy to arrange a visit. I'm a channel partner for Shree Jalaram Vatika 2 (Beltarodi, Nagpur; MahaRERA %s). Message me and I'll share slots - I'll confirm unit availability with the builder first." % RERA,
 "Contact request": "Sure - I'm a channel partner for Shree Jalaram Vatika 2, Beltarodi (MahaRERA %s). Message me and I'll send the brochure and plans." % RERA,
 "Availability enquiry": "I'll confirm current availability with the builder before answering, so you get a correct answer. The project has 2 BHK and 3 BHK flats (Beltarodi, MahaRERA %s). Message me and I'll update you." % RERA,
 "Price enquiry": "Pricing depends on unit and floor, and I only quote the builder's official sheet. The brochure payment plan is 15%% at booking, then stage-wise, plus GST/registration. I'm a channel partner for Shree Jalaram Vatika 2 (MahaRERA %s); message me and I'll share the official price once confirmed." % RERA,
 "Location enquiry": "Shree Jalaram Vatika 2 is in Beltarodi on the Wardha Road side of Nagpur; the brochure map shows D-Mart, schools, hospitals, bus stand and railway station nearby. (I'm a channel partner, MahaRERA %s.)" % RERA,
 "Area research": "It depends on your priorities (commute, budget, schools). Disclosure: I'm a channel partner for Shree Jalaram Vatika 2 in Beltarodi (2 and 3 BHK, MahaRERA %s). Happy to share its details, and do compare other projects too." % RERA,
}
def engagement(text):
    t = (text or "").lower().strip()
    if len(t) < 8 or re.search(SPAM, t): return "Ignore (spam/too short)", 0
    best = ("Other", 5)
    for name, sc, rx in ENG_RULES:
        if re.search(rx, t) and sc > best[1]: best = (name, sc)
    return best
PROPERTY_WORDS = r"flat|apartment|bhk|property|house|home|nagpur|rent|buy|loan|builder|rera|sq ?ft|plot|real estate|society|beltarodi|besa|wardha|manish nagar|somalwada"
def opp_label(s, typ="", text=""):
    """High/Medium/Low/Irrelevant (+ 'Very high' for visit/booking). Irrelevant = spam, too short, or no property context."""
    if typ.startswith("Ignore"): return "Irrelevant"
    if typ == "Other" and not re.search(PROPERTY_WORDS, (text or "").lower()): return "Irrelevant"
    return "Very high" if s >= 85 else "High" if s >= 70 else "Medium" if s >= 40 else "Low"
def stated_requirements(a):
    """Only what the person explicitly wrote. Never inferred."""
    parts = []
    if a["bhk"]: parts.append(f"{a['bhk']} BHK")
    if a["budget_lakh"] != "": parts.append(f"budget ~{a['budget_lakh']}L")
    if a["timeline_days"] != "": parts.append(f"timeline ~{a['timeline_days']} days")
    return "; ".join(parts)
def opp_row(platform, url, title, text, seq):
    typ, sc = engagement(text); a = analyze(text)
    row = {c: "" for c in OPP_COLS}
    row.update(opp_id=f"OPP{seq:05d}", date_found=str(dt.date.today()), platform=platform, source_url=url, source_title=title[:150],
      comment_text=text[:500], engagement_type=typ, icp=detect_icp(text.lower()), intent_score=sc, intent=opp_label(sc, typ, text),
      stated_requirements=stated_requirements(a), location=a["location"], bhk=a["bhk"], suggested_response=RESP.get(typ, ""), status="New")
    return row

def build_row(channel, url, handle, text, enquiry=False, content_ref="", phone="", consent=False, notes="", seq=1):
    d = analyze(text); sc = score(d)
    row = {c: "" for c in COLS}
    row.update(lead_id=f"NGP{seq:04d}", date_found=str(dt.date.today()), source_type="Without content" if channel in WITHOUT else "With content",
      channel=channel, source_url=url, handle_or_name=handle, content_ref=content_ref, post_text=text, intent_score=sc, intent=label(sc),
      stage="Enquired" if enquiry else "Discovered", consent_to_contact="Y" if consent else "N", phone=phone if consent else "", notes=notes, **{k: d[k] for k in d})
    row["genuine_buyer"] = "Y" if d["genuine_buyer"] else "N"
    for k in ("asks_to_buy","funds_ready","asked_pricing","asked_visit"): row[k] = "Y" if d[k] else "N"
    row["suggested_reply"] = reply(d, handle, enquiry)
    return row

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("analyze"); s.add_argument("--text", required=True)
    s = sub.add_parser("add")
    s.add_argument("--channel", required=True); s.add_argument("--url", default=""); s.add_argument("--handle", default="")
    s.add_argument("--text", required=True); s.add_argument("--content-ref", default=""); s.add_argument("--enquiry", action="store_true", help="person contacted us (stage Enquired)")
    s.add_argument("--phone", default=""); s.add_argument("--consent", action="store_true"); s.add_argument("--notes", default=""); s.add_argument("--force", action="store_true")
    s = sub.add_parser("engage"); s.add_argument("--platform", required=True); s.add_argument("--url", default=""); s.add_argument("--title", default=""); s.add_argument("--text", required=True)
    sub.add_parser("export-new"); sub.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "analyze":
        d = analyze(a.text); d["intent_score"] = score(d); d["intent"] = label(d["intent_score"]); print(json.dumps(d, indent=1)); return
    if a.cmd == "engage":
        print(json.dumps(opp_row(a.platform, a.url, a.title, a.text, 1), indent=1, ensure_ascii=False)); return
    rows = load()
    if a.cmd == "list":
        for r in rows: print(r["lead_id"], r["channel"], r["icp"], r["location"], r["intent"], r["stage"], r["handle_or_name"]); return
    if a.cmd == "export-new":
        done = set(open(SYNC).read().split()) if os.path.exists(SYNC) else set()
        new = [r for r in rows if r["lead_id"] not in done]
        if not new: print("nothing new"); return
        out = os.path.join(HERE, f"new_leads_{dt.date.today()}.csv"); write_rows(out, new)
        open(SYNC, "a").write("\n".join(r["lead_id"] for r in new) + "\n"); print(f"{len(new)} rows -> {out}"); return
    # add
    if a.channel not in WITHOUT + WITH: sys.exit(f"channel must be one of: {WITHOUT+WITH}")
    if a.phone and not a.consent: print("WARNING: phone dropped (no consent flag)", file=sys.stderr); a.phone = ""
    row = build_row(a.channel, a.url, a.handle, a.text, a.enquiry, a.content_ref, a.phone, a.consent, a.notes, len(rows) + 1)
    dup = find_dup(row, rows)
    if dup and not a.force: print(json.dumps({"saved": False, "duplicate_of": dup[0], "reason": dup[1]})); return
    write_rows(LOG, [row], header=not os.path.exists(LOG) or os.path.getsize(LOG) == 0)
    print(json.dumps({"saved": True, **{k: row[k] for k in ("lead_id","source_type","icp","bhk","budget_lakh","location","timeline_days","genuine_buyer","intent_score","intent","stage","suggested_reply")}}, indent=1, ensure_ascii=False))
if __name__ == "__main__": main()
