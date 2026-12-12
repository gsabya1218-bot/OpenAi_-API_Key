"""Build a review-ready Excel workbook from the public-signal discovery output."""
import csv, json, os
from datetime import datetime, timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

INPUT = "output/discovery_candidates.json"
OUT = "output/Apex_Lead_Radar.xlsx"

with open(INPUT, encoding="utf-8") as f:
    payload = json.load(f)
rows = payload.get("candidates", [])

wb = Workbook()
summary = wb.active
summary.title = "Executive Summary"
summary.append(["APEX METRICS — LEAD RADAR"])
summary.append(["Generated (UTC)", payload.get("generated_at", "")])
summary.append(["Important qualification note", "Discovery candidates are NOT verified buyers. No P1/P2 status is assigned by this discovery script."])
summary.append(["Raw public signals", payload.get("raw_results", 0)])
summary.append(["Discovery candidates", len(rows)])
summary.append(["Database writes", payload.get("database_writes", 0)])
summary.append(["Rejected", payload.get("rejected", 0)])
summary.append(["Stale / undated", payload.get("undated_or_stale", 0)])
summary.append(["Duplicates", payload.get("duplicates", 0)])
summary.append(["P1 qualified buyers", 0])
summary.append(["P2 qualified buyers", 0])
summary.append(["Review rule", "Promote only after source verification, buyer/owner verification, urgency, Apex fit and legitimate contact route are checked."])
summary.append(["Source mode", payload.get("search_provider", "Not stated")])

headers = ["Company (extracted; verify)", "Country / region", "Signal type", "Public signal / fact", "Deadline stated in source", "Unverified data gap / questions", "Original source URL", "Source date", "Qualification status", "P1/P2 status", "Apex fit / proposed workstream", "Verified decision-maker", "Public business contact route", "Next verification action"]
ws = wb.create_sheet("Discovery Candidates")
ws.append(headers)
for r in rows:
    ws.append([
        r.get("company",""), r.get("country",""), r.get("signal_class",""),
        r.get("fact",""), r.get("decision_deadline",""), r.get("unknown_gap",""),
        r.get("source_url",""), r.get("source_date",""),
        "UNVERIFIED — discovery candidate only", "NOT ASSIGNED",
        "Assess only after reviewing original source and company context",
        "Not verified", "Not verified",
        "Open original source; verify company, date, live need, owner, route and urgency"
    ])

watch = wb.create_sheet("Validation Queue")
watch.append(["Company", "Country", "Source date", "Source URL", "Why it is not yet a qualified lead", "Required validation"])
for r in rows:
    watch.append([r.get("company",""), r.get("country",""), r.get("source_date",""), r.get("source_url",""),
                  "Public signal only; active buying requirement and procurement readiness not established",
                  "Verify original source, current status, executive owner, immediate decision, Apex workstream and contact route"])

notes = wb.create_sheet("Scoring & Definitions")
for row in [
    ["Field", "Definition"],
    ["P1", "80+ only when all hard gates pass: current need, explicit urgency, verified company and buyer authority, open buying route, strong Apex fit."],
    ["P2", "65–79 only when company, requirement, urgency, buyer role and legitimate route are verified; no freshness, identity or urgency failure."],
    ["P3 / Watchlist", "Evidence-backed commercial hypothesis or strategic signal; not represented as an active purchase."],
    ["Evidence classes", "Confirmed buying requirement; strong executive buying signal; qualified commercial hypothesis; watchlist."],
    ["Source discipline", "Use original source URLs and dates. Search snippets alone are not verification."],
    ["Commercial discipline", "Never infer buyer budget, procurement approval, project award or willingness to pay."],
    ["Geography", "USA and continental Europe including Ireland; exclude UK and India."],
]:
    notes.append(row)

for sh in wb.worksheets:
    sh.freeze_panes = "A2" if sh.title not in ("Executive Summary",) else "A1"
    sh.sheet_view.showGridLines = False
    for cell in sh[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17365D")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    sh.row_dimensions[1].height = 32
    for row in sh.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for col in sh.columns:
        letter = get_column_letter(col[0].column)
        maxlen = max((len(str(c.value or "")) for c in list(col)[:100]), default=12)
        sh.column_dimensions[letter].width = min(max(maxlen + 2, 14), 48)
    if sh.max_row > 1 and sh.title not in ("Executive Summary",):
        ref = f"A1:{get_column_letter(sh.max_column)}{sh.max_row}"
        tab = Table(displayName="T" + "".join(ch for ch in sh.title if ch.isalnum())[:20], ref=ref)
        tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
        sh.add_table(tab)

os.makedirs("output", exist_ok=True)
wb.save(OUT)
print(f"Workbook created: {OUT}; discovery_candidates={len(rows)}; P1=0; P2=0 (not assigned by discovery stage)")
