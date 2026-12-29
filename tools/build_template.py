"""Builds Social_Engagement_Dashboard_Template.xlsx: import its tabs into your Google Sheet (File > Import > Insert new sheet(s)).
Two separate sections: Opportunities (public engagement, NOT leads) and Leads (actual buyers)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lead-system")); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as L
import lead_engine as E
from sources import REGISTRY

wb = openpyxl.Workbook(); wb.remove(wb.active)
H, HF = PatternFill("solid", fgColor="1F3A5F"), Font(bold=True, color="FFFFFF")
N = 3000
ICPS = ["First-time buyer","Family upgrader","Working professional","Nagpur-origin outstation","Investor","Unclassified"]
LOCS = ["Beltarodi","Besa","Manish Nagar","Somalwada","Wardha Road","Other Nagpur","Outside Nagpur","Unknown"]
STAGES = ["Discovered","Replied","Enquired","Qualified","Visit scheduled","Visit done","Booked","Lost","Opted out"]

def data_tab(name, cols, lists):
    ws = wb.create_sheet(name); ws.append(cols)
    for c in ws[1]: c.fill, c.font = H, HF
    ws.freeze_panes = "A2"; ws.auto_filter.ref = f"A1:{L(len(cols))}{N}"
    for col, opts in lists.items():
        d = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True); ws.add_data_validation(d); d.add(f"{L(cols.index(col)+1)}2:{L(cols.index(col)+1)}{N}")
    return ws
OPP_INTENT = ["Very high","High","Medium","Low","Irrelevant"]
opp = data_tab("Opportunities", E.OPP_COLS, {"status": ["New","Replied","Became lead","Ignored"], "intent": OPP_INTENT, "icp": ICPS})
lead = data_tab("Leads", E.COLS, {"stage": STAGES, "icp": ICPS, "intent": ["High","Medium","Low"], "consent_to_contact": ["Y","N"], "genuine_buyer": ["Y","N"]})
st = wb.create_sheet("Source_Status"); st.append(["source","access","status","last_run_utc","scanned","added","note"])
for c in st[1]: c.fill, c.font = H, HF
for s, a, d, n in REGISTRY: st.append([s, a, d, "", "", "", n])
for c, w in zip("ABCDEFG", (34, 30, 20, 18, 10, 10, 90)): st.column_dimensions[c].width = w

def dash(name, src, title, filters, tables, kpis):
    """filters: [(label, [options], column_in_src)]; kpis: [(label, extra_criteria_pairs)]; tables: [(title, column, [items])]"""
    d = wb.create_sheet(name); d["A1"] = title; d["A1"].font = Font(bold=True, size=14)
    d["A2"] = "Filters: pick 'All' to ignore."
    col = lambda c, cols: f"{src}!${L(cols.index(c)+1)}$2:${L(cols.index(c)+1)}${N}"
    cols = E.OPP_COLS if src == "Opportunities" else E.COLS
    crit = []
    for i, (lab, opts, c) in enumerate(filters):
        r = 3 + i; d[f"A{r}"] = lab; d[f"B{r}"] = "All"; d[f"B{r}"].fill = PatternFill("solid", fgColor="FFF2CC")
        v = DataValidation(type="list", formula1='"All,' + ",".join(opts) + '"'); d.add_data_validation(v); v.add(f"B{r}")
        d[f"C{r}"] = f'=IF(B{r}="All","*",B{r})'; d[f"C{r}"].font = Font(color="999999"); crit.append(f"{col(c, cols)},$C${r}")
    base = ",".join(crit) + (f',{col("duplicate_of", cols)},""' if src == "Leads" else "")
    def cnt(extra=""): return f"COUNTIFS({base}" + (f",{extra}" if extra else "") + ")"
    def multi(c, vals, extra=""): return "SUM(" + f"COUNTIFS({base}" + (f",{extra}" if extra else "") + f",{col(c, cols)}," + "{" + ",".join(f'"{v}"' for v in vals) + "}))"
    r0 = 3 + len(filters) + 1; d[f"A{r0}"] = "SUMMARY"; d[f"A{r0}"].font = Font(bold=True)
    for i, (lab, kind, args) in enumerate(kpis): d[f"A{r0+1+i}"] = lab; d[f"B{r0+1+i}"] = "=" + (cnt() if kind == "all" else multi(*args))
    row = r0 + len(kpis) + 3
    for ttl, c, items, heads, extras in tables:
        d[f"A{row}"] = ttl; d[f"A{row}"].font = Font(bold=True)
        for j, h in enumerate(heads): x = d.cell(row, 2 + j, h); x.font, x.fill = HF, H
        for it in items:
            row += 1; d[f"A{row}"] = it; e = f"{col(c, cols)},$A{row}"
            for j, (kind, args) in enumerate(extras): d.cell(row, 2 + j, "=" + (cnt(e) if kind == "all" else multi(args[0], args[1], e)))
        row += 3
    d.column_dimensions["A"].width = 40
    for c in "BCDEF": d.column_dimensions[c].width = 14

PLAT = ["YouTube","Reddit","Instagram","Facebook","Quora","Telegram","Manual import"]
ETYPES = [r[0] for r in E.ENG_RULES] + ["Other", "Ignore (spam/too short)"]
dash("Dash_Opportunities", "Opportunities", "ENGAGEMENT OPPORTUNITIES (public comments/questions - NOT leads)",
  [("Platform", PLAT, "platform"), ("ICP", ICPS, "icp"), ("Intent", OPP_INTENT, "intent"), ("Location", LOCS, "location")],
  [("By platform", "platform", PLAT, ["Opportunities"], [("all", None)]), ("By engagement type", "engagement_type", ETYPES, ["Opportunities"], [("all", None)]),
   ("By ICP", "icp", ICPS, ["Opportunities"], [("all", None)]), ("By intent", "intent", OPP_INTENT, ["Opportunities"], [("all", None)]), ("By location", "location", LOCS, ["Opportunities"], [("all", None)])],
  [("Opportunities (all)", "all", None), ("High / Very high intent", "multi", ("intent", ["High","Very high"])), ("Medium intent", "multi", ("intent", ["Medium"])),
   ("Became a lead", "multi", ("status", ["Became lead"])), ("Replied", "multi", ("status", ["Replied", "Became lead"]))])
QUAL = ["Qualified","Visit scheduled","Visit done","Booked"]; ENQ = ["Enquired"] + QUAL
LCH = E.WITHOUT + E.WITH
LHEADS = ["Records","Enquiries","Qualified","Visits done","Bookings"]
LEX = [("all", None), ("multi", ("stage", ENQ)), ("multi", ("stage", QUAL)), ("multi", ("stage", ["Visit done","Booked"])), ("multi", ("stage", ["Booked"]))]
dash("Dash_Leads", "Leads", "ACTUAL BUYER LEADS (explicit enquiries / consent) - likes, views and comments alone never count",
  [("ICP", ICPS, "icp"), ("Channel", LCH, "channel"), ("Location", LOCS, "location"), ("Intent", ["High","Medium","Low"], "intent")],
  [("By channel", "channel", LCH, LHEADS, LEX), ("By ICP", "icp", ICPS, LHEADS, LEX), ("By location", "location", LOCS, LHEADS, LEX), ("By stage", "stage", STAGES, ["Records"], [("all", None)])],
  [("Lead records", "all", None), ("Genuine buyers", "multi", ("genuine_buyer", ["Y"])), ("Enquiries (contacted / responded)", "multi", ("stage", ENQ)),
   ("Qualified", "multi", ("stage", QUAL)), ("Visits scheduled+", "multi", ("stage", QUAL[1:])), ("Visits completed", "multi", ("stage", ["Visit done","Booked"])), ("Bookings", "multi", ("stage", ["Booked"]))])
wb._sheets = [wb[n] for n in ("Dash_Opportunities","Dash_Leads","Opportunities","Leads","Source_Status")]
out = os.path.join(os.path.dirname(__file__), "..", "Social_Engagement_Dashboard_Template.xlsx"); wb.save(out); print("saved", os.path.abspath(out), wb.sheetnames)
