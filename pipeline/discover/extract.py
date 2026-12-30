"""Turn a search result into a candidate post. Only PUBLIC post URLs are kept; names come only from the result title (never invented)."""
import re, datetime as dt
IG = re.compile(r"^https?://(www\.)?instagram\.com/(p|reel|reels|tv)/[\w-]+", re.I)
FB = re.compile(r"^https?://(www\.|m\.|web\.)?facebook\.com/(?:[\w.\-]+/(?:posts|videos|photos)/|groups/[\w.\-]+/(?:posts|permalink)/|permalink\.php|story\.php|photo(?:\.php)?|watch/|reel/|share/p/)", re.I)

def norm_url(u):
    u = re.sub(r"[?#].*$", "", u.strip()); u = re.sub(r"^https?://(www\.|m\.|web\.)", "https://", u, flags=re.I)
    return u.rstrip("/").lower()

def platform_of(url):
    return "Instagram" if IG.match(url) else "Facebook" if FB.match(url) else ""

def parse_name_text(platform, title, snippet):
    t = re.sub(r"\s+", " ", title or "").strip(); s = re.sub(r"\s+", " ", snippet or "").strip()
    name, text = "", ""
    m = re.match(r'^(.{2,60}?) on Instagram:?\s*["“]?(.*)$', t)
    if m: name, text = m.group(1), m.group(2).rstrip('"”')
    else:
        m = re.match(r"^(.{2,60}?)\s+[-|–]\s+(.*?)(?:\s+[-|–]\s+Facebook)?$", t)
        if m and "facebook" not in m.group(1).lower() and platform == "Facebook": name, text = m.group(1), m.group(2)
        else: text = re.sub(r"\s*[|\-–]\s*(Facebook|Instagram)\s*$", "", t)
    full = (text + " " + s).strip() if s and s not in text else text
    return name, full

def parse_date(d):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", d or "")
    if m:
        try: return dt.date(int(m[1]), int(m[2]), int(m[3])).isoformat()
        except ValueError: pass
    return ""

def to_candidate(res, keyword):
    url = res.get("url", ""); p = platform_of(url)
    if not p: return None
    name, text = parse_name_text(p, res.get("title"), res.get("snippet"))
    return {"url": norm_url(url), "raw_url": url, "platform": p, "name": name, "text": text, "post_date": parse_date(res.get("date")), "keyword": keyword}
