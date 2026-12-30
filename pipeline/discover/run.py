"""Orchestrator: generate queries -> search -> extract -> dedup -> qualify -> save -> CSV -> Telegram -> (optional) Google Sheet.
Usage: python -m pipeline.discover.run   (from repo root; env vars in .env.example)
  --fixtures FILE   replay saved search results instead of live search (testing; results are labelled FIXTURE, not real coverage)
Logs counts only (Actions logs of a public repo are public): no names, no post text."""
import os, sys, json, argparse, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from pipeline.discover import queries, providers, extract, qualify, store, notify

def sheet_export(rows):
    if not (os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON") and os.environ.get("GOOGLE_SHEET_ID")) or not rows: return "not_configured"
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    import sheet
    cols = store.LEAD_COLS; ws = sheet.open_tab("Discovery", cols)
    sheet.append(ws, cols, [{k: r[k] for k in cols} for r in rows]); return "ok"

def search_all(qs, provider_names, fixtures=None):
    """Yield (provider, status, query, results). A provider that reports 'blocked' is skipped for the rest of the run."""
    if fixtures:
        data = json.load(open(fixtures))
        for q in qs: yield "FIXTURE", "ok", q, [r for r in data if r.get("platform", q["platform"]) == q["platform"]], 0
        return
    dead = {}
    for q in qs:
        for name in provider_names:
            if name in dead: continue
            st, res, calls = providers.PROVIDERS[name](q["q"], q["platform"])
            if st in ("blocked", "not_configured", "error"): dead[name] = st; yield name, st, q, [], calls; continue
            yield name, st, q, res, calls
            break
        else:
            if all(n in dead for n in provider_names): return

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--fixtures"); ap.add_argument("--db"); ap.add_argument("--out", default="leads_export.csv")
    ap.add_argument("--dry-run", action="store_true", help="classify and print counts, don't write DB/notify")
    args = ap.parse_args(argv)
    maxq = int(os.environ.get("MAX_QUERIES", "12")); provs = [p for p in os.environ.get("PROVIDERS", "google_cse,duckduckgo").split(",") if p]
    c = store.connect(args.db); started = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    qs = queries.slice_for_run(store.run_index(c), maxq)
    st = {"queries": 0, "results": 0, "not_post": 0, "seen": 0, "duplicate": 0, "irrelevant": 0, "new": 0, "Hot": 0, "Warm": 0, "Cold": 0, "api_calls": 0}
    provider_status = {}; new_rows = []; ai = {}
    for prov, status, q, results, calls in search_all(qs, provs, args.fixtures):
        provider_status[prov] = status; st["api_calls"] += calls
        if status != "ok": continue
        st["queries"] += 1; st["results"] += len(results)
        if not args.dry_run: store.bump_keyword(c, q["keyword"], queries=1, results=len(results))
        for res in results:
            cand = extract.to_candidate(res, q["keyword"])
            if not cand: st["not_post"] += 1; continue
            if store.is_seen(c, cand["url"]): st["seen"] += 1; continue
            if not args.dry_run: store.mark_seen(c, cand["url"])
            reason = store.duplicate_reason(c, cand)
            if reason: st["duplicate"] += 1; continue
            qa = qualify.qualify(cand, ai)
            if qa["category"] == "Irrelevant": st["irrelevant"] += 1; continue
            st["new"] += 1; st[qa["category"]] += 1
            if not args.dry_run: store.save_lead(c, cand, qa); store.bump_keyword(c, q["keyword"], new=1, cat=qa["category"])
            new_rows.append({**cand, **qa, "found_at": started})
    if not args.dry_run:
        c.commit()
        for prov, s in provider_status.items(): store.log_run(c, prov, s, st["queries"], st["results"], st["new"], st["api_calls"])
        n = store.export_csv(c, args.out); tg = notify.notify_hot(c); sh = sheet_export(new_rows)
    else: n, tg, sh = 0, {"status": "skipped"}, "skipped"
    print(("DRY RUN " if args.dry_run else "") + "discovery:", st)
    print("providers:", provider_status or "none ran", "| ai:", ai or "off", "| csv rows:", n, "| telegram:", tg, "| sheet:", sh)
    if not any(s == "ok" for s in provider_status.values()):
        print("NO SEARCH SOURCE SCANNED THIS RUN: coverage is NOT claimed (providers not configured or blocked).")
    return st, provider_status

if __name__ == "__main__": main()
