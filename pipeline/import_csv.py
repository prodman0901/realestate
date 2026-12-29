"""Manual import for sources with no permitted API (Telegram, Quora, Facebook groups, Instagram you browse as a normal user, referrals).
Usage:
  python pipeline/import_csv.py opportunities file.csv [--platform Quora]   columns: url, text (aliases: comment, question), title (optional), platform (optional)
  python pipeline/import_csv.py leads file.csv                              columns: channel, text, handle, url, phone, consent(Y/N), enquiry(Y/N), content_ref
With Google env vars set it appends to the Sheet; otherwise it writes import_output/*.csv to import yourself (File > Import > Append).
Phone numbers are dropped unless consent=Y. Nothing is invented: rows are only what you supply."""
import argparse, csv, os, sys, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lead-system"))
import lead_engine as E
from sources import IMPORT_ALIASES

def pick(r, *names):
    for n in names:
        for k in r:
            if k and k.strip().lower() == n and (r[k] or "").strip(): return r[k].strip()
    return ""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("kind", choices=["opportunities", "leads"]); ap.add_argument("file")
    ap.add_argument("--platform", default=""); ap.add_argument("--local", action="store_true"); a = ap.parse_args()
    rows_in = list(csv.DictReader(open(a.file, newline="", encoding="utf-8-sig")))
    use_sheet = bool(os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")) and not a.local
    cols = E.OPP_COLS if a.kind == "opportunities" else E.COLS
    existing, ws = [], None
    if use_sheet:
        import sheet; ws = sheet.open_tab("Opportunities" if a.kind == "opportunities" else "Leads", cols); existing = sheet.existing_rows(ws)
    seen = {r["source_url"] for r in existing if r.get("source_url")}; out, skipped = [], 0
    for r in rows_in:
        text = pick(r, "text", "comment", "question", "message")
        if not text: skipped += 1; continue
        url = pick(r, "url", "link", "source_url"); plat = pick(r, "platform") or a.platform or "Manual import"
        if url and url in seen: skipped += 1; continue
        if a.kind == "opportunities":
            row = E.opp_row(plat, url, pick(r, "title"), text, len(existing) + len(out) + 1)
        else:
            ch = pick(r, "channel") or a.platform
            if ch not in E.WITHOUT + E.WITH: print(f"skipped row: channel '{ch}' not one of {E.WITHOUT + E.WITH}"); skipped += 1; continue
            consent = pick(r, "consent").upper() == "Y"
            row = E.build_row(ch, url, pick(r, "handle", "name"), text, pick(r, "enquiry").upper() == "Y", pick(r, "content_ref"),
                              pick(r, "phone") if consent else "", consent, "", len(existing) + len(out) + 1)
            if E.find_dup(row, existing + out): skipped += 1; continue
        if url: seen.add(url)
        out.append(row)
    if use_sheet and out: sheet.append(ws, cols, out)
    elif out:
        os.makedirs("import_output", exist_ok=True); path = f"import_output/{a.kind}_{dt.datetime.now():%Y%m%d_%H%M%S}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(out)
        print("written:", path)
    if use_sheet:
        src = IMPORT_ALIASES.get((a.platform or "").lower().split()[0] if a.platform else "")
        if src: sheet.record_status(ws, src, "Manual import only", len(rows_in), len(out), "last manual import")
    print(f"{a.kind}: read {len(rows_in)}, added {len(out)}, skipped {skipped}")

main()
