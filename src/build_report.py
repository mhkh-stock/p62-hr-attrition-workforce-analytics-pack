"""PDF report (P62 SAMPLE) via reportlab."""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY = colors.HexColor("#1F3864")


def fmt(n):
    return f"{int(round(n)):,}"


def table(df, cols, headers, money=()):
    data = [headers]
    for r in df.itertuples(index=False):
        d = r._asdict()
        data.append([fmt(d[c]) if c in money else
                     (f"{d[c]:.2f}" if isinstance(d[c], float) else str(d[c]))
                     for c in cols])
    t = Table(data, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B9C4D4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EDF1F7")]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ]))
    return t


def build():
    s = json.loads((OUT / "hr_summary_SAMPLE.json").read_text())
    dept = pd.read_csv(OUT / "attrition_by_department_SAMPLE.csv")
    tenure = pd.read_csv(OUT / "attrition_by_tenure_SAMPLE.csv")
    risk = pd.read_csv(OUT / "flight_risk_segments_SAMPLE.csv")
    cost = pd.read_csv(OUT / "turnover_cost_SAMPLE.csv")
    funnel = pd.read_csv(OUT / "hiring_funnel_SAMPLE.csv")
    fchan = pd.read_csv(OUT / "funnel_by_channel_SAMPLE.csv")
    ttf = pd.read_csv(OUT / "time_to_fill_SAMPLE.csv")
    st = getSampleStyleSheet()
    h1, h2, body = st["Title"], st["Heading2"], st["BodyText"]
    body.leading = 15
    story = [
        Paragraph("HR Attrition &amp; Workforce Analytics (SAMPLE)", h1),
        Paragraph("RaviSoft Systems, Lahore — fictional software/services "
                  "firm. Synthetic data (seed 62), 2023–2025, as of "
                  "31 December 2025. This is a sample delivery on demo "
                  "data, never real client work and no real employee "
                  "is described.", body),
        Spacer(1, 4 * mm),
        Paragraph("Headlines", h2),
        Paragraph(
            f"Headcount grew from {fmt(s['headcount_start_2023'])} at the "
            f"start of 2023 to {fmt(s['headcount_end_2025'])} at the end "
            f"of 2025 ({fmt(s['employee_records'])} employee records, "
            f"{fmt(s['joiners_2023_2025'])} joiners and "
            f"{fmt(s['leavers_2023_2025'])} leavers over three years). "
            f"2025 attrition was {s['attrition_2025_pct']:.2f}% "
            f"({fmt(s['leavers_2025'])} leavers on average headcount "
            f"{s['avg_hc_2025']:.0f}), of which voluntary "
            f"{s['voluntary_attrition_2025_pct']:.2f}% and regretted "
            f"{s['regretted_attrition_2025_pct']:.2f}% "
            f"({fmt(s['regretted_leavers_2025'])} regretted leavers, "
            f"{s['regretted_share_of_leavers_2025_pct']:.2f}% of all "
            f"leavers). Worst department: {s['worst_department']} at "
            f"{s['worst_department_attrition_pct']:.2f}%; best: "
            f"{s['best_department']} at "
            f"{s['best_department_attrition_pct']:.2f}%. Under the stated "
            f"replacement-cost assumptions, 2025 turnover cost about "
            f"PKR {fmt(s['turnover_cost_2025_pkr'])} "
            f"(PKR {fmt(s['avg_cost_per_leaver_pkr'])} per leaver; "
            f"regretted PKR {fmt(s['regretted_cost_2025_pkr'])}).", body),
        Spacer(1, 3 * mm),
        Paragraph("Attrition by department, 2025", h2),
        table(dept, ["department", "avg_hc", "leavers",
                     "regretted_leavers", "attrition_rate_pct"],
              ["Department", "Avg HC", "Leavers", "Regretted",
               "Attrition %"]),
        Image(str(OUT / "attrition_by_department_SAMPLE.png"),
              width=160 * mm, height=93 * mm),
        PageBreak(),
        Paragraph("Where people leave: tenure, segments, managers", h2),
        Paragraph(
            f"Early-tenure attrition is the sharpest cut: employees in "
            f"their first year left at {s['attrition_under_1y_pct']:.2f}% "
            f"and supplied {s['share_leavers_under_1y_pct']:.2f}% of "
            f"2025 leavers. Overtime of 15+ hours/month sits at "
            f"{s['attrition_overtime_15plus_pct']:.2f}% attrition and a "
            f"promotion lag of 30+ months at "
            f"{s['attrition_lag_30plus_pct']:.2f}%, against a company "
            f"rate of {s['attrition_2025_pct']:.2f}%. High performers "
            f"(rating 4–5) left at "
            f"{s['attrition_high_performers_pct']:.2f}% — almost all of "
            f"it regretted — while low performers (1–2) left at "
            f"{s['attrition_low_performers_pct']:.2f}%, mostly "
            f"involuntary. Top exit reason: {s['top_exit_reason']} "
            f"({fmt(s['top_exit_reason_leavers'])} leavers). The weakest "
            f"manager team with at least 8 average reports is "
            f"{s['weakest_manager_min8']} ({s['weakest_manager_department']}) "
            f"at {s['weakest_manager_attrition_pct']:.2f}% "
            f"({fmt(s['weakest_manager_leavers'])} leavers); "
            f"{fmt(s['managers_attrition_ge25_min8'])} manager teams are "
            f"at 25% or above. Manager rates are not adjusted for team "
            f"mix — they flag where to look, not who to blame.", body),
        Spacer(1, 3 * mm),
        table(tenure, ["tenure_band", "avg_hc", "leavers",
                       "attrition_rate_pct"],
              ["Tenure band", "Avg HC", "Leavers 2025", "Attrition %"]),
        Spacer(1, 3 * mm),
        Image(str(OUT / "monthly_headcount_SAMPLE.png"),
              width=170 * mm, height=85 * mm),
        PageBreak(),
        Paragraph("Flight risk — transparent heuristic, not a prediction",
                  h2),
        Paragraph(
            f"Active employees are scored with published points for "
            f"tenure, overtime, promotion lag, commute, pay against band "
            f"midpoint, performance-with-lag and manager-team attrition "
            f"(docs/method.md). {fmt(s['flight_risk_high_critical'])} "
            f"employees ({s['flight_risk_high_critical_pct']:.2f}% of "
            f"active headcount, {fmt(s['flight_risk_critical'])} of them "
            f"Critical) sit in High/Critical. This is triage for "
            f"retention conversations — a rule-based score, never an ML "
            f"probability, and it must be reviewed by a human before "
            f"any individual action.", body),
        Spacer(1, 3 * mm),
        table(risk, ["risk_band", "employees", "share_of_active_pct",
                     "monthly_payroll_pkr", "share_of_payroll_pct"],
              ["Risk band", "Employees", "Share %", "Payroll PKR/mo",
               "Payroll %"], money=("monthly_payroll_pkr",)),
        Spacer(1, 3 * mm),
        Paragraph("Cost of turnover, 2025 (stated assumptions)", h2),
        Paragraph(
            "Replacement cost = factor × annual salary by level "
            "(L1/L2 50%, L3/L4 75%, L5 100%, L6 150%), covering "
            "recruiting, onboarding/ramp and lost productivity. These "
            "are planning assumptions agreed with the client in a real "
            f"engagement, not measured costs: shifting every factor by "
            f"25% moves the 2025 total by about PKR "
            f"{fmt(s['turnover_cost_sensitivity_25pct_pkr'])} either way.",
            body),
        Spacer(1, 3 * mm),
        table(cost, ["department", "leavers_2025", "turnover_cost_pkr",
                     "regretted_cost_pkr", "avg_cost_per_leaver_pkr"],
              ["Department", "Leavers", "Cost PKR", "Regretted PKR",
               "Avg/leaver PKR"],
              money=("turnover_cost_pkr", "regretted_cost_pkr",
                     "avg_cost_per_leaver_pkr")),
        PageBreak(),
        Paragraph("Hiring funnel and time-to-fill", h2),
        Paragraph(
            f"{fmt(s['applications'])} applications for "
            f"{fmt(s['requisitions_filled'])} filled requisitions "
            f"produced {fmt(s['joined'])} joiners — "
            f"{s['applied_to_joined_pct']:.2f}% applied-to-joined, "
            f"{s['applications_per_join']:.1f} applications per join, "
            f"offer-to-joined {s['offer_to_joined_pct']:.2f}%. "
            f"{s['best_channel']} converts best at "
            f"{s['best_channel_conversion_pct']:.2f}% applied-to-joined. "
            f"Median time-to-fill is {s['time_to_fill_median_days']:.0f} "
            f"days (mean {s['time_to_fill_mean_days']:.1f}); slowest is "
            f"{s['slowest_department_ttf']} at "
            f"{s['slowest_department_ttf_days']:.1f} days mean. "
            f"{fmt(s['requisitions_open'])} requisitions were still open "
            f"and {fmt(s['requisitions_cancelled'])} cancelled.", body),
        Spacer(1, 3 * mm),
        table(funnel, ["stage", "applications_reaching",
                       "conversion_from_previous_pct",
                       "conversion_from_applied_pct"],
              ["Stage", "Reaching", "From previous %", "From applied %"]),
        Spacer(1, 3 * mm),
        table(fchan, ["channel", "applications", "joined",
                      "applied_to_joined_pct", "offer_to_joined_pct"],
              ["Channel", "Applications", "Joined", "Applied→joined %",
               "Offer→joined %"]),
        Spacer(1, 3 * mm),
        Image(str(OUT / "hiring_funnel_SAMPLE.png"),
              width=160 * mm, height=88 * mm),
        PageBreak(),
        Paragraph("Retention curve", h2),
        Paragraph(
            f"Kaplan–Meier retention on hires from January 2023 "
            f"(censoring-safe; the pre-2023 opening workforce is "
            f"left-truncated and excluded): "
            f"{s['retention_6m_pct']:.2f}% still employed at 6 months, "
            f"{s['retention_12m_pct']:.2f}% at 12, "
            f"{s['retention_24m_pct']:.2f}% at 24 and "
            f"{s['retention_36m_pct']:.2f}% at 36. Median tenure is "
            f"{s['median_tenure_active_years']:.2f} years among active "
            f"employees and {s['median_tenure_leavers_2025_years']:.2f} "
            f"years among 2025 leavers.", body),
        Spacer(1, 3 * mm),
        Image(str(OUT / "retention_curve_SAMPLE.png"),
              width=160 * mm, height=88 * mm),
        Spacer(1, 3 * mm),
        table(ttf, ["department", "filled_requisitions", "mean_days",
                    "median_days"],
              ["Department", "Filled reqs", "Mean TTF days",
               "Median TTF days"]),
        Spacer(1, 4 * mm),
        Paragraph("Limits", h2),
        Paragraph(
            "SAMPLE synthetic data for a fictional company; planted "
            "patterns are stated in the README, so finding them proves "
            "the method, not that any real firm has them. The "
            "flight-risk score is a transparent heuristic, not a fitted "
            "model. Turnover cost rests on stated replacement-factor "
            "assumptions. Manager and segment rates are unadjusted for "
            "mix and small teams are noisy. Attributes (overtime, "
            "promotion lag, performance) are snapshots at exit/as-of, "
            "not histories. No absence, engagement-survey, exit-"
            "interview text or external market-pay data is modelled.",
            body),
        Spacer(1, 3 * mm),
        Paragraph(
            f"Verification: {fmt(s['verification_checks'])} independent "
            f"checks recompute every headline from the raw CSVs, run "
            f"the SQL in sql/ against the SQLite database, reconcile "
            f"every output row and test hand-computed edge cases "
            f"(src/checks.py).", body),
    ]
    path = OUT / "hr_report_SAMPLE.pdf"
    SimpleDocTemplate(str(path), pagesize=A4,
                      title="P62 HR Attrition & Workforce Analytics (SAMPLE)",
                      author="Muhammad Hashir").build(story)
    return path


if __name__ == "__main__":
    print(build())
