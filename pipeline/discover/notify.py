"""Telegram notifications for hot leads (sent once each). Plain text only (no markdown parsing issues)."""
import os, json, urllib.request, urllib.error

def configured(): return bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))

def format_lead(r):
    return (f"🔥 NEW HOT LEAD\n\nName: {r['name'] or 'Unknown'}\nPlatform: {r['platform']}\nRequirement: {r['requirement'] or 'n/a'}"
            f"{' in ' + r['location'] if r['location'] else ''}\nBudget: {r['budget'] or 'Not stated'}\nIntent score: {r['score']}/100\n"
            f"Type: {'RENT (outside current project)' if r['kind'] == 'rent' else 'BUY'}\n\nPost: {r['url']}\n\nSuggested reply:\n\"{r['reply']}\"")

def send(text):
    base = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org")
    url = f"{base}/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
    body = json.dumps({"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text[:4000], "disable_web_page_preview": False}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}), timeout=20) as r: return r.status == 200
    except Exception: return False

def notify_hot(c, limit=10):
    if not configured(): return {"status": "not_configured", "sent": 0}
    sent = fail = 0
    for r in c.execute("SELECT * FROM leads WHERE category='Hot' AND notified=0 ORDER BY score DESC LIMIT ?", (limit,)).fetchall():
        if send(format_lead(r)): c.execute("UPDATE leads SET notified=1 WHERE url=?", (r["url"],)); sent += 1
        else: fail += 1
    c.commit(); return {"status": "ok" if not fail else "partial", "sent": sent, "failed": fail}
