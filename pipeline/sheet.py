"""Google Sheet access via a service account (secrets come from GitHub Actions env)."""
import json, os, gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

def open_tab(name, cols):
    creds = Credentials.from_service_account_info(json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]), scopes=SCOPES)
    sh = gspread.authorize(creds).open_by_key(os.environ["GOOGLE_SHEET_ID"])
    try: ws = sh.worksheet(name)
    except gspread.WorksheetNotFound: ws = sh.add_worksheet(name, rows=2000, cols=len(cols))
    if ws.row_values(1)[:len(cols)] != cols:
        if ws.row_values(1): raise SystemExit(f"{name} tab headers differ from expected columns - refusing to write")
        ws.update(range_name="A1", values=[cols])
    return ws

def existing_rows(ws):
    return ws.get_all_records(default_blank="")

def append(ws, cols, rows):
    # RAW so post text starting with "=" can never run as a formula
    ws.append_rows([[r[c] for c in cols] for r in rows], value_input_option="RAW")

def open_leads_tab(cols): return open_tab("Leads", cols)

# ---- Source status tab: shows which sources are live, unconfigured, manual-only or blocked ----
STATUS_COLS = ["source", "access", "status", "last_run_utc", "scanned", "added", "note"]

def record_status(ws_any, source, status, scanned="", added="", note=""):
    import datetime as dt
    from sources import REGISTRY
    sh = ws_any.spreadsheet
    try: ws = sh.worksheet("Source_Status")
    except gspread.WorksheetNotFound: ws = sh.add_worksheet("Source_Status", rows=50, cols=len(STATUS_COLS))
    if not ws.row_values(1): ws.update(range_name="A1", values=[STATUS_COLS])
    rows = ws.get_all_records(default_blank=""); have = {r["source"]: i + 2 for i, r in enumerate(rows)}
    missing = [[s, a, st, "", "", "", n] for s, a, st, n in REGISTRY if s not in have]
    if missing: ws.append_rows(missing, value_input_option="RAW"); rows = ws.get_all_records(default_blank=""); have = {r["source"]: i + 2 for i, r in enumerate(rows)}
    if source in have:
        r = have[source]; stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
        ws.update(range_name=f"C{r}:G{r}", values=[[status, stamp, scanned, added, note]], value_input_option="RAW")
