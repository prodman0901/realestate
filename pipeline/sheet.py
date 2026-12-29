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
