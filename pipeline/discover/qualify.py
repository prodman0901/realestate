"""Lead qualification. Rules always run (free, offline). If GEMINI_API_KEY is set, Gemini refines category/score; any failure falls back to rules.
Never invents contact details; budget/location come only from the post text."""
import os, re, sys, json, datetime as dt, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "lead-system"))
import lead_engine as E

SELLER = r"for sale|\bresale\b|ready possession|booking open|call now|dm for|dm me|whatsapp us|we offer|limited units|pre-?launch|available for (rent|sale)|to let|on lease|looking for (a )?(tenant|buyer)|\bbroker\b|consultant|our project|starting (at|from)|₹?\s?\d+(\.\d+)?\s*(l|lac|cr)\s*onwards|visit our|site visit (available|offer)|brokerage|property dealer|real estate (agent|agency|company)"
NEWS = r"market (is|will)|price index|report|launches|inaugurat|budget (19|20)\d{2}\b|\bnews\b|according to"
NEED = r"looking for|looking to|\bneed(ed)?\b|require[d]?|\bwant(ed)?\b|searching|suggest|recommend|anyone (know|knows|have|has)|any (good|one)|help me find|chahiye|chahie|zarurat|dhund|dhoondh|milega|flat dikhao|\bwtb\b"
PROP = r"\b[1-5]\s*-?\s*bhk\b|\bflat\b|apartment|\bhouse\b|\bhome\b|rental|room|pg\b|flatmate|roommate|villa|\bplot\b|1\s*rk"
RENT = r"\brent(al)?\b|\bkiraya|\bkiraye|\bflatmate|roommate|\bpg\b|\blease\b|per month|/month|monthly|a month"
URGENT = r"urgent|asap|immediately|this week|next week|this month|next month|within \w+ (days|weeks|month)|moving|shifting|relocat"

def rent_budget(t):
    m = re.search(r"(?:₹|rs\.?|inr)?\s*(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(k|thousand|/-|/month|per month|pm)\b", t)
    if m:
        v = float(m.group(1).replace(",", "")); v = v * 1000 if m.group(2) in ("k", "thousand") else v
        return f"₹{int(v):,}/month" if v >= 1000 else ""
    m = re.search(r"(?:₹|rs\.?)\s*(\d{1,3}(?:,\d{3})+)", t) or re.search(r"budget\s*(?:is|of|around|upto|up to|:)?\s*(?:₹|rs\.?)?\s*(\d{4,6})\b", t)
    return f"₹{int(m.group(1).replace(',', '')):,}" if m else ""

def rules(text, post_date=""):
    t = (text or "").lower()
    a = E.analyze(t); kind = "rent" if re.search(RENT, t) else "buy"
    seller = bool(re.search(SELLER, t)); news = bool(re.search(NEWS, t)); need = bool(re.search(NEED, t))
    prop = bool(re.search(PROP, t)); nagpur = a["location"] not in ("Unknown", "Outside Nagpur")
    if seller or not prop or not nagpur or len(t) < 20: cat, s = "Irrelevant", 0
    else:
        s = 35 * need + 10 + (5 if re.search(r"\bnagpur\b", t) else 3) + (5 if a["location"] not in ("Other Nagpur",) else 0)
        s += 15 * bool(a["budget_lakh"] or rent_budget(t)) + 20 * bool(re.search(URGENT, t)) + 5 * bool(a["bhk"])
        if post_date:
            try:
                age = (dt.date.today() - dt.date.fromisoformat(post_date)).days
                s += 10 if age <= 7 else 5 if age <= 30 else -10 if age > 180 else 0
            except ValueError: pass
        if news or not need: s = min(s, 30)
        s = max(0, min(100, s)); cat = "Hot" if s >= 70 else "Warm" if s >= 40 else "Cold" if s >= 15 else "Irrelevant"
    budget = rent_budget(t) if kind == "rent" else (f"₹{a['budget_lakh']} lakh" if a["budget_lakh"] else rent_budget(t))
    req = " ".join(x for x in [(a["bhk"] + "BHK") if a["bhk"] else ("flatmate" if "flatmate" in t else ""), "rent" if kind == "rent" else "buy"] if x) or kind
    return {"category": cat, "score": s, "kind": kind, "bhk": a["bhk"], "budget": budget, "location": a["location"] if a["location"] != "Unknown" else "",
            "requirement": req, "urgent": bool(re.search(URGENT, t)), "method": "rules"}

def suggested_reply(q, name):
    hi = f"Hi {name.split()[0]}, " if name else "Hi, "
    if q["kind"] == "rent":
        return hi + "saw you're looking for a place in Nagpur. Are you still searching? Happy to point you to a few options if you share area and budget."
    return (hi + "noticed you're looking for a home in Nagpur. Are you still searching? I'm a channel partner (MahaRERA PM1190002600808) "
            "and can share options in Beltarodi/Wardha Road if useful; tell me your budget and preferred size.")

GEMINI_PROMPT = ("Classify this public social post for a Nagpur real-estate lead list. Reply with JSON only: "
  '{"category":"Hot|Warm|Cold|Irrelevant","score":0-100,"kind":"buy|rent","requirement":"","budget":"","location":""}. '
  "Hot = explicit need + urgency; Warm = explicit need; Cold = general talk; Irrelevant = ads, brokers, news, unrelated. "
  "Use ONLY facts present in the text; leave fields empty if unknown. Post: ")

def gemini(text, base):
    key = os.environ.get("GEMINI_API_KEY")
    if not key: return None
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    url = os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta") + f"/models/{model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": GEMINI_PROMPT + text[:1500]}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key}), timeout=30) as r:
            j = json.loads(json.load(r)["candidates"][0]["content"]["parts"][0]["text"])
        if j.get("category") not in ("Hot", "Warm", "Cold", "Irrelevant"): return None
        return j
    except Exception: return None

def qualify(c, stats=None):
    q = rules(c["text"], c.get("post_date", ""))
    if q["category"] != "Irrelevant" and os.environ.get("GEMINI_API_KEY"):
        g = gemini(c["text"], q)
        if stats is not None: stats["ai_calls"] = stats.get("ai_calls", 0) + 1; stats["ai_failed"] = stats.get("ai_failed", 0) + (g is None)
        if g:
            q.update({"category": g["category"], "score": max(0, min(100, int(g.get("score", q["score"])))), "method": "gemini"})
            for k in ("kind", "requirement", "budget", "location"):
                if g.get(k) and (k != "kind" or g[k] in ("buy", "rent")): q[k] = g[k]
    q["reply"] = suggested_reply(q, c.get("name", "")) if q["category"] in ("Hot", "Warm") else ""
    return q
