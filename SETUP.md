# Setup: GitHub Actions -> Google Sheet (no Claude connection needed)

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
