# Setup: GitHub Actions -> Google Sheet (no Claude connection needed)

> **Reddit is skipped for now.** `find-leads.yml` has its schedule removed (manual run only); you do NOT need the Reddit app or its two secrets. Required now: Google service account (section 1), `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_SHEET_ID`, and `YOUTUBE_API_KEY` (see the YouTube section below).

The job `.github/workflows/find-leads.yml` runs daily on GitHub's servers, reads public Reddit posts through Reddit's official API,
scores them with `lead-system/lead_engine.py`, skips sellers/ads/duplicates, and appends rows to the **Leads** tab of your Sheet.
Logs show counts only. Lead rows never go into this (public) repo.

## 1. Google service account (once)
1. Google Cloud Console -> new project -> enable **Google Sheets API**.
2. IAM & Admin -> Service Accounts -> create one -> Keys -> Add key -> JSON. Download it.
3. Open your Sheet -> Share -> add the service account's `client_email` as **Editor**.
4. The Sheet needs a tab named `Leads` whose row 1 is exactly the 27 headers in `lead-system/lead_engine.py` (`COLS`), or an empty tab (the job writes headers).

## 2. Reddit API app (once)
reddit.com/prefs/apps -> create app, type **script** -> note client id and secret. (Reddit's API access rules change; if app creation is blocked for your account, tell me and we'll switch source.)

## 3. Repo secrets (Settings -> Secrets and variables -> Actions)
| Secret | Value |
|---|---|
| `GOOGLE_SERVICE_ACCOUNT_JSON` | full contents of the JSON key |
| `GOOGLE_SHEET_ID` | `1uNcSm1zYLMuOfM2vhXLWy2sQj9tNsbaryoZ1_zvd9nI` (the long id in your sheet URL) |
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` | from step 2 |

## 4. Run
Actions -> **Find leads (Reddit)** -> Run workflow. First run with `dry_run = 1` (no sheet writes) and check the counts line, then run with `0`.

## Notes
- Search terms/subreddits are in `pipeline/find_reddit.py` (env `SUBREDDITS`, `MAX_AGE_DAYS`, `MIN_SCORE`).
- Posts are only recorded; replying to them is done by a human using the drafted `suggested_reply`. No DMs.
- Sheet writes use RAW mode so post text can never execute as a formula.

---
# Engagement intelligence (two databases)

| Sheet tab | What it holds | Who writes it |
|---|---|---|
| **Opportunities** (Database A) | Public comments/questions showing early interest: platform, link, comment text, engagement type, intent, suggested public reply, status | `find_youtube.py`, `find_reddit.py` |
| **Leads** (Database B) | Real enquiries / explicit buyers with consent: budget, BHK, timeline, stage, visit | `find_reddit.py` (explicit "looking to buy" posts), you (anyone who contacts you or opts in) |

Opportunities are **not** leads. Move one to Leads only after the person contacts you or opts in. Commenter names are deliberately not stored; reply publicly as a human using the suggested response, no DMs, no cold lists.

Intent scale (`lead_engine.engagement`): site-visit request 90 (Very high) · contact request 80 · price / availability 75 · location 70 (High) · area-research question 45 (Medium) · praise 10 / spam 0 (dropped).

## Extra secret for YouTube
Google Cloud Console -> same project -> enable **YouTube Data API v3** -> Credentials -> API key (restrict to that API) -> repo secret `YOUTUBE_API_KEY`.
Workflow: **Find opportunities (YouTube)** (daily; also run manually with `dry_run=1` first). It reads comments on the uploads of Dharna Property and NagpurProperty.com (channel ids from your list; change via `YT_CHANNELS`) plus 4 search queries (~400 of the free 10,000 daily quota units).

## What can and cannot be automated
- **YouTube, Reddit:** automated via official APIs (above). Posting replies stays manual.
- **Instagram / Facebook:** Meta's API only reads comments on pages/accounts **you own or manage**. It cannot read comments under other creators' posts, and scraping them breaks platform terms, so I don't automate it. Once your own Reels/Page have comments, we can add a Graph API job; until then paste a comment you see into:
  `python3 lead-system/lead_engine.py engage --platform Instagram --url <link> --text "<comment>"` to get its intent and a suggested reply.
- **Telegram:** a bot only sees groups where it is a member and allowed. Reading others' groups needs a personal login (user API), which I don't recommend automating. Manual paste via the `engage` command.
- **Referral partners** (loan consultants, designers, relocation): manual relationships, tracked in Leads with channel "Referral partner".

The 30/25/20/15/10 effort split in the brief is a suggestion, not measured conversion data; review after ~30 real enquiries.
