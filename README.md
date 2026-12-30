# Social Engagement Intelligence & Lead Discovery - Shree Jalaram Vatika 2 (Beltarodi, Nagpur)

Finds people engaging with Nagpur property content, separates **public engagement** from **actual buyer leads**, and drafts helpful replies.
Free tools only. Official APIs / permitted access / manual imports. No scraping of prohibited platforms, no private-contact harvesting, no automated DMs. Nothing is invented: rows contain only what a source returned or what you imported.

```
YouTube API ─┐                                  ┌─> Opportunities tab  (Database A: comment, type, ICP, intent, suggested reply)
Reddit API ──┤  pipeline/*.py  +  lead_engine ──┤
Meta (own) ──┤  (GitHub Actions, daily)         ├─> Leads tab          (Database B: consented/explicit buyers, stage, visit)
CSV import ──┘  classify -> ICP -> intent       └─> Source_Status tab  (what is live / not configured / manual / blocked)
                                                   Dash_Opportunities, Dash_Leads  (Google Sheet formulas)
```

## Source status (honest)
| Source | Mode |
|---|---|
| YouTube comments | Automated, official API (needs key) |
| Reddit | Automated via PRAW (needs API app; currently skipped) |
| Instagram / Facebook **own** account | Automated via Graph API (needs token; only your own content) |
| Instagram / Facebook **public posts by others** | **Opt-in, unofficial** third-party scraper (Apify); breaks Meta terms; text + link only, no usernames, no login |
| Facebook groups | **Not scraped** (login-walled): screenshots / manual CSV import |
| Telegram, Quora, referrals | **Manual import only** |
The Source_Status tab shows this live; unconfigured sources say "Not configured", never "monitoring".

## Intent classes
Very high (site visit/booking) · High (price, availability, contact, location) · Medium (area/neighbourhood research) · Low (praise) · Irrelevant (spam / no property context).
Budget, BHK and timeline are extracted **only if written** in the text. A like, view or comment is never a lead; a person becomes a lead only after contacting you or opting in.

## Quick start
1. Create the Google service account + share your Sheet with it (see `SETUP.md`), add secrets (names in `.env.example`).
2. Import `Social_Engagement_Dashboard_Template.xlsx` into your Sheet (File > Import > Insert new sheet(s)). Rebuild it with `python3 tools/build_template.py`.
3. Run workflows from the Actions tab with `dry_run=1`, then `0`.
4. Local/manual:
```bash
pip install -r pipeline/requirements.txt
python3 lead-system/lead_engine.py engage --platform Quora --url <link> --text "<question>"      # classify one comment
python3 pipeline/import_csv.py opportunities questions.csv --platform Telegram                   # batch, manual sources
python3 pipeline/import_csv.py leads enquiries.csv                                               # real enquiries (phone kept only if consent=Y)
python3 pipeline/insights.py --opps opportunities.csv --leads leads.csv                          # content ideas + which content converts
```

## Stack decisions (minimal on purpose)
Used: Python, PRAW, Google Sheets (storage + dashboard), GitHub Actions (scheduler).
**Not built now:** Next.js/Tailwind dashboard, Supabase, Ollama, n8n, Twenty, Crawlee, Playwright, changedetection.io. Reasons: you chose Sheets earlier, no hosting is needed, the rule-based classifier covers English/Hinglish at this volume, and Crawlee/Playwright would only be for platforms that forbid automated access.
Extension points: `pipeline/sheet.py` is the only storage module (swap for Supabase); `lead_engine.engagement()` is the only classifier (swap for an Ollama call); n8n can call the same scripts. Add those when Sheets or the rules actually strain.

## Layout
`lead-system/lead_engine.py` classifier + CLI · `pipeline/` source jobs, importers, insights · `tools/build_template.py` dashboard template · `.github/workflows/` daily jobs · `Project_Knowledge_Base.md` brochure facts (source of truth).


---
## Search-engine discovery (Instagram + Facebook public posts)  `pipeline/discover/`
Finds people publicly posting that they need a flat/house (buy or rent) in Nagpur, **without logging in to Instagram/Facebook**, by searching what Google has indexed (`site:instagram.com` / `site:facebook.com`). Runs every 3 hours via `.github/workflows/discover-leads.yml`.

Flow: rotating keyword queries -> search -> keep only public post URLs -> dedup (URL, same text, 80% similar text) -> classify Hot/Warm/Cold/Irrelevant with a 0-100 score (rules, optional Gemini) -> SQLite (`leads.db`, kept in the Actions cache) -> `leads_export.csv` -> Telegram for each new Hot lead -> optional Google Sheet tab `Discovery`.

**Honest limits**
- Search engines index only a **small, random slice** of Instagram/Facebook. Expect a trickle of leads, not full coverage. Private groups and anything behind login are never reachable.
- Google Programmable Search (official, free ~100 queries/day) is the dependable provider. DuckDuckGo is best-effort; if it returns a CAPTCHA it is reported as `blocked` and skipped, never bypassed. A run where nothing was scanned says so.
- Names come only from the public result title; nothing is invented, no contact details are collected.
- Rent/flatmate posts are tagged `kind=rent` (not the Jalaram Vatika product); keep or ignore them.
- Logs show counts only. **Keep this repo private** if you can: leads live in the Actions cache (not committed), and no artifact is uploaded.

Test everything offline: `python3 tests/test_discover.py`. Dry run: `python -m pipeline.discover.run --dry-run`.
