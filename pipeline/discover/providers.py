"""Search providers. Each returns (status, results, api_calls). status: ok | not_configured | blocked | error.
NEVER bypasses CAPTCHAs or blocks: a block is reported as 'blocked' and the source is NOT counted as scanned."""
import os, re, json, time, html, urllib.request, urllib.parse, urllib.error
UA = "Mozilla/5.0 (compatible; lead-discovery/1.0; polite; +respects-robots)"
DELAY = float(os.environ.get("REQUEST_DELAY_SECONDS", "3"))

def _get(url, headers=None, timeout=25, retries=2):
    last = None
    for a in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 403, 202) : return e.code, ""          # blocked / rate limited: do not retry hard
            last = e.code
        except Exception as e: last = type(e).__name__
        time.sleep(2 ** a)
    return 0, str(last)

def google_cse(q, platform):
    """Official Google Programmable Search JSON API. Free tier ~100 queries/day. Needs GOOGLE_CSE_KEY + GOOGLE_CSE_CX."""
    key, cx = os.environ.get("GOOGLE_CSE_KEY"), os.environ.get("GOOGLE_CSE_CX")
    if not (key and cx): return "not_configured", [], 0
    base = os.environ.get("GOOGLE_CSE_BASE", "https://www.googleapis.com/customsearch/v1")
    url = base + "?" + urllib.parse.urlencode({"key": key, "cx": cx, "q": q, "num": 10, "gl": "in", "dateRestrict": os.environ.get("DATE_RESTRICT", "m3")})
    st, body = _get(url); time.sleep(DELAY)
    if st in (403, 429): return "blocked", [], 1               # quota used up or API not enabled
    if st != 200: return "error", [], 1
    items = json.loads(body).get("items", [])
    out = []
    for it in items:
        meta = (it.get("pagemap", {}).get("metatags") or [{}])[0]
        out.append({"title": it.get("title", ""), "snippet": it.get("snippet", ""), "url": it.get("link", ""),
                    "date": meta.get("article:published_time") or meta.get("og:updated_time") or ""})
    return "ok", out, 1

def duckduckgo(q, platform):
    """Best-effort, unofficial HTML endpoint. Often serves a CAPTCHA to cloud IPs -> reported as blocked, never bypassed."""
    if os.environ.get("USE_DUCKDUCKGO", "1") != "1": return "not_configured", [], 0
    base = os.environ.get("DDG_BASE", "https://html.duckduckgo.com/html/")
    st, body = _get(base + "?" + urllib.parse.urlencode({"q": q, "kl": "in-en"}), retries=0); time.sleep(DELAY)
    if st in (202, 403, 429) or re.search(r"anomaly|captcha|unusual traffic", body, re.I): return "blocked", [], 1
    if st != 200: return "error", [], 1
    out = []
    for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>', body, re.S):
        href = html.unescape(m.group(1)); u = urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("uddg", [href])[0]
        strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
        out.append({"title": strip(m.group(2)), "snippet": strip(m.group(3)), "url": u, "date": ""})
    return "ok", out, 1

PROVIDERS = {"google_cse": google_cse, "duckduckgo": duckduckgo}
