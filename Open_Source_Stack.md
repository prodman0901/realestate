# Open-source research for the Shree Jalaram Vatika 2 lead system

Constraint from you: **Claude Code + Google Sheets**. Every tool below is judged against that.
"Verified" means I cloned and read the repo this session. Everything else is background knowledge; licenses and features may have changed, so check before adopting.

## Reference repos (verified by reading the code)
| Repo | License | What it really is | Fit |
|---|---|---|---|
| SarmadSalee/LeadEngine (v0.2.0) | MIT | Chrome extension and packages that collect *businesses* from Google Maps/Bing/Yelp/OSM, enrich emails from company sites, AI-score 0-100 and export to CRMs or **Google Sheets** (`packages/exporters/src/sheets.ts`) | B2B, wrong target (we need home buyers, not companies). Scraping maps/social conflicts with our "public, permitted only" rule. **Reuse ideas only**: score-with-reasons, dedup and checkpointing, the Sheets exporter pattern. |
| Mehdi-Ks/leadscout-pipeline | MIT | Supabase + React app: define an ICP, discover companies via Google Places, AI-qualify against 1-3 custom signals (Cold/Warm/Hot), find LinkedIn decision-makers, Apollo enrichment | B2B again. **Reuse ideas**: ICP as data, Cold/Warm/Hot from matched signals, `icps` + `leads` schema. Skip LinkedIn/Apollo contact hunting (private-contact risk). |
| "ultralytics/crawlee" | n/a | **Wrong link.** Crawlee is `apify/crawlee` (Apache-2.0). Ultralytics makes YOLO vision models. | |
| n8n-io/n8n, twentyhq/twenty | not opened | see table below | |

## Category verdicts
| Function | Candidates | Verdict for us |
|---|---|---|
| Lead discovery | LeadEngine, LeadScout | **Don't adopt** (B2B). Our `lead-system/lead_engine.py` already parses intent, ICP, location and budget from B2C posts and dedups. Borrow the ideas above. |
| Public web research | Crawlee (Apache-2.0), Scrapy (BSD-3) | **Not now.** Facebook, LinkedIn and Instagram prohibit scraping, and Marketplace/groups are login-walled. Legit machine sources: Reddit official API, Google Alerts/RSS for "flats Beltarodi / Wardha Road", portal enquiries sent to you. Everything else: Claude Code reads posts you open or paste. |
| Workflow automation | n8n (fair-code Sustainable Use License; self-host free for internal use), Node-RED (Apache-2.0) | **Phase 2.** First use **Google Apps Script** (free, inside Sheets) for form-to-row, reminders, email/Calendar. n8n later for WhatsApp Cloud API flows; Node-RED is lighter but has fewer ready SaaS nodes. |
| CRM | Twenty (AGPL-3.0 core), Frappe CRM (AGPL-3.0) | **Not yet.** Both need hosting and upkeep. Sheets handles the first ~100-200 leads. Revisit when follow-ups get messy. Zoho CRM free tier is the zero-ops alternative. |
| Lead database | Supabase (Apache-2.0; hosted free tier pauses idle projects) | **Not yet.** Sheets is enough. Move when you need multi-user access, an API, or tens of thousands of rows. |
| SEO research | Google Search Console, Bing Webmaster Tools, Google Keyword Planner/Trends, Ahrefs Webmaster Tools (free for your own verified site) | **Use the free official tools** plus Google autosuggest / "People also ask". I know no open-source SEO suite worth recommending, so I'm not naming one. |
| Social content | Penpot (MPL-2.0), Inkscape, Kdenlive/Shotcut | Canva free tier is simpler and already in the plan. Claude Code drafts scripts and captions; assets come from brochure renders. |
| AI classification | Ollama (MIT), LangChain (MIT) | **Skip.** Claude Code is the classifier and the rules in `lead_engine.py` are the cheap first pass. Ollama only if you later need free offline bulk tagging. |
| Dashboard | Next.js (MIT), Tailwind (MIT) | **Skip** (you asked for no web app). Sheets dashboards cover it; Looker Studio (free) if you want charts. |

## Adoption order
1. Now: Claude Code + `lead_engine.py` + Google Sheet (+ Google Alerts, Reddit API if wanted).
2. After ~30 leads: Google Apps Script for reminders and form intake.
3. After first bookings: n8n for WhatsApp/automation; consider Twenty or Frappe CRM if Sheets strains.
4. At scale: Supabase as the lead database.

---
## Addendum: your 4-part repo list (licenses/features from background knowledge, not verified this session)

**Blocker found:** this session cannot reach Reddit (`www.reddit.com` is blocked, and the environment tool refuses to add it). Reddit lead discovery needs either (a) you allow the host in your environment's network settings, or (b) running the tool on your own machine.

| Tool | Verdict |
|---|---|
| PRAW | **Best fit now.** Official Reddit API wrapper; read public r/nagpur, r/IndianRealEstate-type posts. Needs a free Reddit API app (client id/secret) and Reddit's rate limits/terms. |
| changedetection.io | **Useful, small.** Watches public pages (competitor project pages, portal listing pages) for price/availability changes. Self-host. |
| RSS-Bridge | **Optional.** Turns permitted sites into feeds; Google Alerts RSS covers most of this already. Don't use it to bypass Facebook/Instagram restrictions. |
| Scrapy / Crawlee / Playwright | **Only for permitted public pages.** Facebook, LinkedIn, Instagram and most property portals prohibit automated scraping. Playwright is already available here for checking pages. |
| google-search-results-python | The library is open source, but it calls SerpApi, a paid service with a small free tier. Optional. |
| Penpot, Shotcut | Fine for creatives/video. Olive is still early-stage; prefer Shotcut/Kdenlive. |
| Mautic | Email/marketing automation, **not** social scheduling. Needs consent and hosting; later. |
| Matomo | Website analytics, **not** SEO research; use Google Search Console for SEO. |
| WordPress | Works, but a Google Site or single static page is enough for the enquiry page at first. |
| Ollama, LangChain | Not needed; Claude Code does the classification. |
| Twenty, Frappe CRM, Dittofeed | CRM/CDP: revisit after ~100 active leads. Dittofeed is messaging-oriented and overkill now. |
| n8n, Node-RED | Phase 2, after Google Apps Script. |
| Supabase, Metabase | Later. Metabase needs a real database; Looker Studio connects to Sheets directly. |

**Trimmed shortlist for now:** PRAW, changedetection.io, Penpot or Canva, then n8n and Twenty once leads exist. Not Scrapy/Crawlee/Ollama/Supabase yet.

---
## Audit of the Instagram/Facebook collector proposal (read from the repos, Dec 2026)
| Repo | License / activity | What it really does | Verdict |
|---|---|---|---|
| instaloader/instaloader | MIT, committed Dec 2026 | Downloads public profile posts/metadata. Its own docs say **hashtags, locations and feed require login**; frequent 429 rate limits | Anonymous keyword discovery is not possible; with a login it is automated scraping on a real account (ban risk). Test with `poc-instaloader.yml` before building on it. |
| UncleSocks/FBIntelPy | MIT, last commit May 2026 | A desktop GUI that **generates Facebook search URLs** (clipboard -> you paste in a logged-in browser). Built for OSINT/people-tracing CTFs; the README says some filters stopped working in 2025 | **Not a collector.** It retrieves nothing and cannot run headless in an automated pipeline. Not adopted. |
| obris-dev/openmagpie | Apache-2.0, active | Self-hosted keyword monitoring with LLM relevance scoring. Reddit, Hacker News, RSS available; X/YouTube via unofficial cookie route; **Facebook, Instagram, TikTok listed as "next"**; anonymous telemetry on by default | Good engine pattern for Reddit/RSS/YouTube, but **no IG/FB connectors exist**, and it needs hosting + an LLM. Our rule-based classifier already covers the scoring need; revisit only for the Reddit/RSS side. |
Conclusion: the proposed stack cannot automatically find other people's Instagram/Facebook buyer posts from a zero-login, zero-cost setup. The proposal itself says the same. No IG/FB coverage is claimed until `poc-instaloader.yml` (or the opt-in Apify job) returns real public data.
