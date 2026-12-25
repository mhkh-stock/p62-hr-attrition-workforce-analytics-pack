"""Live-formula Excel workbook (P62 SAMPLE). Classic functions only
(SUM/IF/ROUND/AVERAGE/COUNTIF) — no post-2007 functions, so no
_xlfn. prefix risk in LibreOffice/Excel."""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY = "1F3864"
HDR = PatternFill("solid", fgColor=NAVY)
HDR_FONT = Font(color="FFFFFF", bold=True, size=10)
TITLE = Font(color=NAVY, bold=True, size=14)
BOLD = Font(bold=True, size=11)
YELLOW = PatternFill("solid", fgColor="FFF2CC")
PKR, PCT = '#,##0', '0.00'


def sheet_from_df(wb, title, df, widths=None, money_cols=()):
    ws = wb.create_sheet(title)
    ws["A1"] = f"{title} (SAMPLE — RaviSoft Systems, fictional)"
    ws["A1"].font = Font(color=NAVY, bold=True, size=12)
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=3, column=j, value=col)
        c.fill, c.font = HDR, HDR_FONT
        c.alignment = Alignment(horizontal="center", wrap_text=True)
    for i, row in enumerate(df.itertuples(index=False), 4):
        for j, v in enumerate(row, 1):
            c = ws.cell(row=i, column=j, value=v)
            if df.columns[j - 1] in money_cols:
                c.number_format = PKR
    for j, col in enumerate(df.columns, 1):
        w = (widths or {}).get(col, max(13, min(36, len(str(col)) + 4)))
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "A4"
    ws.auto_filter.ref = f"A3:{get_column_letter(len(df.columns))}{3 + len(df)}"
    return ws


def build():
    s = json.loads((OUT / "hr_summary_SAMPLE.json").read_text())
    dept = pd.read_csv(OUT / "attrition_by_department_SAMPLE.csv")
    tenure = pd.read_csv(OUT / "attrition_by_tenure_SAMPLE.csv")
    mgr = pd.read_csv(OUT / "attrition_by_manager_SAMPLE.csv")
    seg = pd.read_csv(OUT / "attrition_by_segment_SAMPLE.csv")
    risk = pd.read_csv(OUT / "flight_risk_segments_SAMPLE.csv")
    cost = pd.read_csv(OUT / "turnover_cost_SAMPLE.csv")
    funnel = pd.read_csv(OUT / "hiring_funnel_SAMPLE.csv")
    fchan = pd.read_csv(OUT / "funnel_by_channel_SAMPLE.csv")
    ttf = pd.read_csv(OUT / "time_to_fill_SAMPLE.csv")
    km = pd.read_csv(OUT / "retention_curve_SAMPLE.csv")
    monthly = pd.read_csv(OUT / "monthly_headcount_SAMPLE.csv")
    dq = pd.read_csv(OUT / "data_quality_SAMPLE.csv")

    wb = Workbook()
    ws = wb.active
    ws.title = "Dashboard"
    ws.column_dimensions["A"].width = 54
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 62
    ws["A1"] = "P62 HR Attrition & Workforce — Dashboard (SAMPLE)"
    ws["A1"].font = TITLE
    ws["A2"] = ("RaviSoft Systems, Lahore — fictional. Period 2023-2025, "
                "as of 31 Dec 2025. Yellow cells are live formulas.")
    nd, nm, nf, nc = len(dept), len(monthly), len(funnel), len(cost)
    # Department sheet columns: A dept B start C end D avg E leavers
    # F regretted G voluntary H rate I regretted rate.
    rows = [
        ("Headcount, 31 Dec 2025", f"=SUM(Departments!C4:C{3 + nd})", '0'),
        ("Average headcount 2025", f"=SUM(Departments!D4:D{3 + nd})", PCT),
        ("Leavers 2025", f"=SUM(Departments!E4:E{3 + nd})", '0'),
        ("Regretted leavers 2025", f"=SUM(Departments!F4:F{3 + nd})", '0'),
        ("Attrition 2025 % (leavers / avg HC)",
         "=IF(B5=0,0,ROUND(100*B6/B5,2))", PCT),
        ("Regretted attrition 2025 %",
         "=IF(B5=0,0,ROUND(100*B7/B5,2))", PCT),
        ("Joiners 2025 (monthly sheet)",
         f"=SUM(Monthly!C{4 + nm - 12}:C{3 + nm})", '0'),
        ("Turnover cost 2025 (PKR, stated assumptions)",
         f"=SUM('Turnover cost'!E4:E{3 + nc})", PKR),
        ("Regretted turnover cost 2025 (PKR)",
         f"=SUM('Turnover cost'!F4:F{3 + nc})", PKR),
        ("Applications 2023-2025", f"=Funnel!B4", '0'),
        ("Joined 2023-2025", f"=Funnel!B{3 + nf}", '0'),
        ("Applied-to-joined %",
         "=IF(B13=0,0,ROUND(100*B14/B13,2))", PCT),
        ("Retention at 12 months % (Kaplan-Meier)",
         "=Retention!D16", PCT),
        ("Flight-risk High+Critical employees",
         "=SUM('Flight risk'!B6:B7)", '0'),
        ("Verification checks passed (pipeline)",
         s["verification_checks"], '0'),
    ]
    r = 4
    for label, val, fmt in rows:
        ws.cell(row=r, column=1, value=label).font = BOLD
        c = ws.cell(row=r, column=2, value=val)
        c.number_format = fmt
        if isinstance(val, str) and val.startswith("="):
            c.fill = YELLOW
        r += 1
    ws["C4"] = "Attrition = leavers / average headcount ((start+end)/2)."
    ws["C5"] = "Flight-risk score is a transparent rule-based heuristic,"
    ws["C6"] = "not an ML prediction. Turnover cost uses stated"
    ws["C7"] = "replacement-cost assumptions (Turnover cost sheet)."
    ws["C8"] = "Edit the yellow assumption cells there and totals update."

    sheet_from_df(wb, "Departments", dept, {"department": 24})
    sheet_from_df(wb, "Tenure", tenure, {"tenure_band": 18})
    sheet_from_df(wb, "Managers", mgr, {"department": 24})
    sheet_from_df(wb, "Segments", seg,
                  {"dimension": 20, "segment": 22})
    sheet_from_df(wb, "Flight risk", risk, {"risk_band": 16},
                  money_cols=("monthly_payroll_pkr",))
    ws_cost = sheet_from_df(
        wb, "Turnover cost", cost, {"department": 24},
        money_cols=("leavers_annual_salary_pkr", "turnover_cost_pkr",
                    "regretted_cost_pkr", "avg_cost_per_leaver_pkr"))
    # Cost CSV: A dept B leavers C regretted D annual salary E cost
    # F regretted cost G avg. Add editable blended-factor check in H/I:
    # implied factor = cost / annual salary (live formula).
    ws_cost.cell(row=3, column=8, value="implied_factor_live").fill = HDR
    ws_cost.cell(row=3, column=8).font = HDR_FONT
    ws_cost.column_dimensions["H"].width = 20
    for i in range(4, 4 + len(cost)):
        c = ws_cost.cell(row=i, column=8,
                         value=f"=IF(D{i}=0,0,ROUND(E{i}/D{i},3))")
        c.fill = YELLOW
    ws_f = sheet_from_df(wb, "Funnel", funnel, {"stage": 18})
    # Live conversion formulas overwrite C/D. B = reaching count.
    for i in range(4, 4 + len(funnel)):
        prev = f"B{i - 1}" if i > 4 else f"B{i}"
        c = ws_f.cell(row=i, column=3,
                      value=f"=IF({prev}=0,0,ROUND(100*B{i}/{prev},2))")
        c.fill = YELLOW
        c = ws_f.cell(row=i, column=4,
                      value=f"=IF($B$4=0,0,ROUND(100*B{i}/$B$4,2))")
        c.fill = YELLOW
    sheet_from_df(wb, "Funnel by channel", fchan, {"channel": 18})
    sheet_from_df(wb, "Time to fill", ttf, {"department": 24})
    sheet_from_df(wb, "Retention", km)
    sheet_from_df(wb, "Monthly", monthly, {"month": 14})
    sheet_from_df(wb, "Data quality", dq, {"rule": 58, "detail": 34})

    ws = wb.create_sheet("Notes & definitions")
    ws.column_dimensions["A"].width = 112
    notes = [
        "P62 HR Attrition & Workforce Analytics Pack (SAMPLE)",
        "Business: RaviSoft Systems, Lahore — fictional software/services firm.",
        "Data: synthetic, seed 62, 2023-2025, as of 31 Dec 2025.",
        "Never real client work; no real employee is described.",
        "Attrition % = leavers in year / average headcount ((start+end)/2).",
        "Regretted = voluntary exit the company wanted to prevent",
        "  (definition in docs/method.md).",
        "Flight-risk score: transparent points heuristic (tenure, overtime,",
        "  promotion lag, commute, pay vs band, manager attrition).",
        "  Bands Low 0-2, Medium 3-5, High 6-7, Critical 8+.",
        "  It is triage for retention conversations, NOT a prediction.",
        "Turnover cost: replacement factor x annual salary by level",
        "  (L1/L2 50%, L3/L4 75%, L5 100%, L6 150%) — stated assumption.",
        "Funnel stages are cumulative reach; joined reconciles to hires.",
        "Retention: Kaplan-Meier on hires from Jan 2023 (censoring-safe).",
        "Yellow Dashboard/Funnel/Turnover-cost cells are live formulas.",
    ]
    for i, t in enumerate(notes, 1):
        c = ws.cell(row=i, column=1, value=t)
        if i == 1:
            c.font = TITLE
    path = OUT / "hr_workbook_SAMPLE.xlsx"
    wb.save(path)
    return path


if __name__ == "__main__":
    print(build())
