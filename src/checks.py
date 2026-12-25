"""P62 verification suite (SAMPLE). Independent paths:
1. plain csv/dict-loop recomputation from raw CSVs (own tenure/risk/
   cost/KM code — hr_model NOT imported for headline maths);
2. SQL files executed against the SQLite DB;
3. output CSVs reconciled row by row (dept/tenure/manager/segment/
   monthly/funnel/retention/cost/risk);
4. hand-computed variant inputs incl. edge cases (empty department,
   zero leavers, zero denominator, band boundaries, KM by hand);
5. workbook formulas, PDF/charts, docs-vs-summary, LICENSE, DQ rules.
Prints pass count; exits nonzero on any failure.
"""
import csv
import hashlib
import json
import sqlite3
from collections import defaultdict
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
AS_OF = date(2025, 12, 31)
BANDS = {"L1": (80000, 120000), "L2": (120000, 180000),
         "L3": (180000, 270000), "L4": (270000, 400000),
         "L5": (400000, 600000), "L6": (600000, 900000)}
FACTOR = {"L1": 0.5, "L2": 0.5, "L3": 0.75, "L4": 0.75, "L5": 1.0,
          "L6": 1.5}
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))


def close(a, b, tol=0.011):
    return abs(float(a) - float(b)) <= tol


def d(s):
    return date.fromisoformat(s) if s else None


def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def rate(leavers, start, end):  # independent reimplementation
    avg = (start + end) / 2
    return 0.0 if avg <= 0 else round(100.0 * leavers / avg, 2)


def tband(years):
    return ("<1 year" if years < 1 else "1-2 years" if years < 2 else
            "2-4 years" if years < 4 else "4-6 years" if years < 6
            else "6+ years")


def risk(e, tenure_y, mgr_rate):
    score = 0
    score += 1 if tenure_y < 0.5 else 2 if tenure_y < 2 else \
        1 if tenure_y < 4 else 0
    ot, lag, km = (int(e["overtime_hours_month"]),
                   int(e["months_since_promotion"]),
                   int(e["commute_km"]))
    score += 2 if ot >= 15 else 1 if ot >= 10 else 0
    score += 2 if lag >= 30 else 1 if lag >= 18 else 0
    score += 2 if km >= 30 else 1 if km >= 20 else 0
    perf = int(e["performance_rating"])
    if perf >= 4 and lag >= 18:
        score += 2
    if perf <= 2:
        score += 1
    lo, hi = BANDS[e["level"]]
    compa = int(e["monthly_salary_pkr"]) / ((lo + hi) / 2)
    score += 2 if compa < 0.90 else 1 if compa < 0.97 else 0
    score += 2 if mgr_rate >= 25 else 1 if mgr_rate >= 15 else 0
    return score


def band_of(score):
    return ("Critical" if score >= 8 else "High" if score >= 6 else
            "Medium" if score >= 3 else "Low")


def group_stats(emp, key_fn, year=2025):
    """key_fn(employee, on_date) -> group. Returns dict group ->
    [start, end, leavers, regretted, voluntary]."""
    out = defaultdict(lambda: [0, 0, 0, 0, 0])
    for e in emp:
        hire, exit_ = d(e["hire_date"]), d(e["exit_date"])
        for idx, on in ((0, date(year - 1, 12, 31)),
                        (1, date(year, 12, 31))):
            if hire <= on and (exit_ is None or exit_ > on):
                out[key_fn(e, on)][idx] += 1
        if exit_ is not None and exit_.year == year:
            g = out[key_fn(e, exit_)]
            g[2] += 1
            g[3] += e["regretted"] == "Yes"
            g[4] += e["exit_type"] == "Voluntary"
    return out


def run_checks():
    RESULTS.clear()
    emp = read_csv(ROOT / "data/raw/employees_SAMPLE.csv")
    req = read_csv(ROOT / "data/raw/requisitions_SAMPLE.csv")
    app = read_csv(ROOT / "data/raw/applications_SAMPLE.csv")
    s = json.loads((OUT / "hr_summary_SAMPLE.json").read_text())

    def hc(on):
        return sum(1 for e in emp if d(e["hire_date"]) <= on and
                   (not e["exit_date"] or d(e["exit_date"]) > on))

    # ---- headlines, independent -------------------------------------
    check("employee records", s["employee_records"] == len(emp), len(emp))
    check("headcount start 2023", s["headcount_start_2023"] ==
          hc(date(2022, 12, 31)))
    check("headcount end 2025", s["headcount_end_2025"] == hc(AS_OF))
    for y in (2023, 2024, 2025):
        st, en = hc(date(y - 1, 12, 31)), hc(date(y, 12, 31))
        lev = [e for e in emp if e["exit_date"][:4] == str(y)]
        join = sum(1 for e in emp if e["hire_date"][:4] == str(y))
        check(f"{y} leavers/joiners reconcile HC",
              en == st + join - len(lev), f"{st}+{join}-{len(lev)}={en}")
        check(f"{y} attrition", close(s[f"attrition_{y}_pct"],
                                      rate(len(lev), st, en)))
    lev25 = [e for e in emp if e["exit_date"][:4] == "2025"]
    check("leavers 2025", s["leavers_2025"] == len(lev25))
    check("voluntary 2025", s["voluntary_leavers_2025"] ==
          sum(e["exit_type"] == "Voluntary" for e in lev25))
    check("regretted 2025", s["regretted_leavers_2025"] ==
          sum(e["regretted"] == "Yes" for e in lev25))
    check("regretted share", close(
        s["regretted_share_of_leavers_2025_pct"],
        round(100 * s["regretted_leavers_2025"] / len(lev25), 2)))

    # ---- department / tenure / manager / segment rows ----------------
    dept_stats = group_stats(emp, lambda e, on: e["department"])
    for row in read_csv(OUT / "attrition_by_department_SAMPLE.csv"):
        g = dept_stats[row["department"]]
        check(f"dept {row['department']} HC/leavers",
              (int(row["start_hc"]), int(row["end_hc"]),
               int(row["leavers"])) == (g[0], g[1], g[2]))
        check(f"dept {row['department']} rate",
              close(row["attrition_rate_pct"], rate(g[2], g[0], g[1])))
        check(f"dept {row['department']} regretted",
              int(row["regretted_leavers"]) == g[3] and
              close(row["regretted_rate_pct"], rate(g[3], g[0], g[1])))
    check("dept leavers sum to total",
          sum(g[2] for g in dept_stats.values()) == len(lev25))

    tenure_stats = group_stats(
        emp, lambda e, on: tband((on - d(e["hire_date"])).days / 365.25))
    for row in read_csv(OUT / "attrition_by_tenure_SAMPLE.csv"):
        g = tenure_stats[row["tenure_band"]]
        check(f"tenure {row['tenure_band']}",
              int(row["leavers"]) == g[2] and
              close(row["attrition_rate_pct"], rate(g[2], g[0], g[1])))

    mgr_stats = group_stats(emp, lambda e, on: e["manager_id"])
    mgr_rows = read_csv(OUT / "attrition_by_manager_SAMPLE.csv")
    check("manager rows complete", len(mgr_rows) == len(mgr_stats) ==
          s["managers"])
    for row in mgr_rows:
        g = mgr_stats[row["manager_id"]]
        check(f"manager {row['manager_id']} counts",
              (int(row["start_hc"]), int(row["end_hc"]),
               int(row["leavers"])) == (g[0], g[1], g[2]))
        check(f"manager {row['manager_id']} rate",
              close(row["attrition_rate_pct"], rate(g[2], g[0], g[1])))

    def perf_band(e, on):
        p = int(e["performance_rating"])
        return "Low (1-2)" if p <= 2 else "Solid (3)" if p == 3 \
            else "High (4-5)"

    def band_fn(field, cuts, labels):
        def fn(e, on):
            v = int(e[field])
            return labels[0] if v >= cuts[0] else \
                labels[1] if v >= cuts[1] else labels[2]
        return fn

    seg_defs = {
        "Level": lambda e, on: e["level"], "Performance": perf_band,
        "Overtime": band_fn("overtime_hours_month", (15, 10),
                            ("15+ h", "10-14 h", "<10 h")),
        "Promotion lag": band_fn("months_since_promotion", (30, 18),
                                 ("30+ months", "18-29 months",
                                  "<18 months")),
        "Commute": band_fn("commute_km", (30, 20),
                           ("30+ km", "20-29 km", "<20 km")),
        "Work mode": lambda e, on: e["work_mode"],
        "Location": lambda e, on: e["location"]}
    seg_cache = {dim: group_stats(emp, fn) for dim, fn in seg_defs.items()}
    for row in read_csv(OUT / "attrition_by_segment_SAMPLE.csv"):
        g = seg_cache[row["dimension"]][row["segment"]]
        check(f"segment {row['dimension']}/{row['segment']}",
              int(row["leavers"]) == g[2] and
              close(row["attrition_rate_pct"], rate(g[2], g[0], g[1])))

    # ---- exit reasons --------------------------------------------------
    reason_counts = defaultdict(int)
    for e in lev25:
        reason_counts[(e["exit_type"], e["exit_reason"],
                       e["regretted"])] += 1
    for row in read_csv(OUT / "leavers_by_reason_SAMPLE.csv"):
        check(f"reason {row['exit_reason']}/{row['regretted']}",
              int(row["leavers_2025"]) == reason_counts[
                  (row["exit_type"], row["exit_reason"], row["regretted"])])

    # ---- flight risk -----------------------------------------------------
    mgr_rate = {m: rate(g[2], g[0], g[1]) for m, g in mgr_stats.items()}
    active = [e for e in emp if not e["exit_date"]]
    check("active employees", s["active_employees"] == len(active))
    check("monthly payroll", s["monthly_payroll_pkr"] ==
          sum(int(e["monthly_salary_pkr"]) for e in active))
    expected_risk = {}
    for e in active:
        tenure_y = (AS_OF - d(e["hire_date"])).days / 365.25
        expected_risk[e["employee_id"]] = risk(
            e, tenure_y, mgr_rate[e["manager_id"]])
    risk_rows = read_csv(OUT / "flight_risk_employees_SAMPLE.csv")
    check("risk rows = active", len(risk_rows) == len(active))
    for row in risk_rows:
        check(f"risk score {row['employee_id']}",
              int(row["risk_score"]) == expected_risk[row["employee_id"]]
              and row["risk_band"] == band_of(int(row["risk_score"])))
    band_counts = defaultdict(int)
    for v in expected_risk.values():
        band_counts[band_of(v)] += 1
    for row in read_csv(OUT / "flight_risk_segments_SAMPLE.csv"):
        check(f"risk band {row['risk_band']} count",
              int(row["employees"]) == band_counts[row["risk_band"]])
    check("high+critical headline", s["flight_risk_high_critical"] ==
          band_counts["High"] + band_counts["Critical"])

    # ---- turnover cost ---------------------------------------------------
    cost_by_dept = defaultdict(int)
    reg_cost_by_dept = defaultdict(int)
    for e in lev25:
        c = int(round(FACTOR[e["level"]] * 12 *
                      int(e["monthly_salary_pkr"])))
        cost_by_dept[e["department"]] += c
        if e["regretted"] == "Yes":
            reg_cost_by_dept[e["department"]] += c
    for row in read_csv(OUT / "turnover_cost_SAMPLE.csv"):
        check(f"cost {row['department']}",
              int(row["turnover_cost_pkr"]) == cost_by_dept[row["department"]]
              and int(row["regretted_cost_pkr"]) ==
              reg_cost_by_dept[row["department"]])
    check("turnover cost headline", s["turnover_cost_2025_pkr"] ==
          sum(cost_by_dept.values()))
    check("regretted cost headline", s["regretted_cost_2025_pkr"] ==
          sum(reg_cost_by_dept.values()))

    # ---- funnel ------------------------------------------------------------
    def funnel_counts(rows):
        return [len(rows)] + [sum(1 for r in rows if r[c]) for c in
                              ("screen_date", "interview_date",
                               "offer_date", "joined_date")]

    overall = funnel_counts(app)
    check("funnel overall", [s["applications"], s["reached_screen"],
                             s["reached_interview"], s["reached_offer"],
                             s["joined"]] == overall, overall)
    check("funnel monotonic", overall == sorted(overall, reverse=True))
    check("joined reconciles to hires", overall[4] ==
          sum(1 for e in emp if e["hire_date"] >= "2023-01-01"))
    for fname, key in (("funnel_by_department_SAMPLE.csv", "department"),
                       ("funnel_by_channel_SAMPLE.csv", "channel")):
        for row in read_csv(OUT / fname):
            c = funnel_counts([a for a in app if a[key] == row[key]])
            check(f"funnel {row[key]}",
                  [int(row[k]) for k in ("applications", "screen",
                                         "interview", "offer",
                                         "joined")] == c)
    filled = [r for r in req if r["status"] == "Filled"]
    check("requisitions", (s["requisitions"], s["requisitions_filled"],
                           s["requisitions_open"],
                           s["requisitions_cancelled"]) ==
          (len(req), len(filled),
           sum(r["status"] == "Open" for r in req),
           sum(r["status"] == "Cancelled" for r in req)))
    for row in read_csv(OUT / "time_to_fill_SAMPLE.csv"):
        ttfs = sorted(int(r["time_to_fill_days"]) for r in filled
                      if r["department"] == row["department"])
        check(f"ttf {row['department']}",
              int(row["filled_requisitions"]) == len(ttfs) and
              close(row["mean_days"], round(sum(ttfs) / len(ttfs), 1),
                    0.051) and int(row["min_days"]) == ttfs[0] and
              int(row["max_days"]) == ttfs[-1])

    # ---- retention KM, independent ---------------------------------------
    cohort = [e for e in emp if e["hire_date"] >= "2023-01-01"]
    durations = [((d(e["exit_date"]) or AS_OF) -
                  d(e["hire_date"])).days // 30 for e in cohort]
    exited = [bool(e["exit_date"]) for e in cohort]
    survival = 1.0
    km_expected = {}
    for m in range(0, 37):
        if m > 0:
            at_risk = sum(1 for x in durations if x >= m - 1)
            exits = sum(1 for x, ex in zip(durations, exited)
                        if ex and x == m - 1)
            if at_risk:
                survival *= 1 - exits / at_risk
        km_expected[m] = round(100 * survival, 2)
    for row in read_csv(OUT / "retention_curve_SAMPLE.csv"):
        check(f"KM month {row['month']}",
              close(row["survival_pct"], km_expected[int(row["month"])]))
    for m in (6, 12, 24, 36):
        check(f"retention {m}m headline",
              close(s[f"retention_{m}m_pct"], km_expected[m]))

    # ---- monthly ------------------------------------------------------------
    for row in read_csv(OUT / "monthly_headcount_SAMPLE.csv"):
        y, m = int(row["month"][:4]), int(row["month"][5:])
        join = sum(1 for e in emp if e["hire_date"][:7] == row["month"])
        lev = sum(1 for e in emp if e["exit_date"][:7] == row["month"])
        check(f"monthly {row['month']}",
              int(row["joiners"]) == join and int(row["leavers"]) == lev
              and int(row["end_hc"]) ==
              int(row["start_hc"]) + join - lev)

    # ---- SQL against the DB ---------------------------------------------------
    con = sqlite3.connect(ROOT / "data/processed/ravisoft_SAMPLE.db")
    sql_results = {}
    for fname in ("01_attrition.sql", "02_managers_segments_cost.sql",
                  "03_funnel_retention.sql"):
        stmts = [x.strip() for x in
                 (ROOT / "sql" / fname).read_text().split(";")
                 if x.strip() and "SELECT" in x.upper()]
        sql_results[fname] = [con.execute(x).fetchall() for x in stmts]
        check(f"SQL {fname} executes ({len(stmts)} statements)",
              len(stmts) >= 4)
    by_year = sql_results["01_attrition.sql"][0]
    for row, y in zip(by_year, (2023, 2024, 2025)):
        check(f"SQL {y} attrition", close(row[5], s[f"attrition_{y}_pct"])
              and row[4] == sum(1 for e in emp
                                if e["exit_date"][:4] == str(y)))
    sql_dept = {r[0]: r for r in sql_results["01_attrition.sql"][1]}
    for dept, g in dept_stats.items():
        check(f"SQL dept {dept}", sql_dept[dept][1:5] ==
              (g[0], g[1], g[2], g[3]))
    sql_cost = {r[0]: r for r in
                sql_results["02_managers_segments_cost.sql"][4]}
    for dept in dept_stats:
        check(f"SQL cost {dept}",
              abs(sql_cost[dept][3] - cost_by_dept[dept]) <= len(lev25))
    sql_funnel = sql_results["03_funnel_retention.sql"][0][0]
    check("SQL funnel overall", list(sql_funnel) == overall)
    sql_chan = {r[0]: r for r in sql_results["03_funnel_retention.sql"][1]}
    for ch in {a["channel"] for a in app}:
        check(f"SQL funnel channel {ch}", list(sql_chan[ch][1:]) ==
              funnel_counts([a for a in app if a["channel"] == ch]))
    con.close()

    # ---- hand-computed variants / edge cases --------------------------------
    import hr_model as model
    check("variant empty department rate", model.attrition_rate_pct(0, 0, 0)
          == 0.0)
    check("variant zero leavers rate", model.attrition_rate_pct(0, 50, 60)
          == 0.0)
    check("variant rate hand calc", model.attrition_rate_pct(11, 100, 120)
          == 10.0)
    check("variant rate one-person team", model.attrition_rate_pct(1, 1, 0)
          == 200.0)  # avg HC 0.5 — why small teams are flagged noisy
    for years, band in ((0.0, "<1 year"), (0.99, "<1 year"),
                        (1.0, "1-2 years"), (1.99, "1-2 years"),
                        (2.0, "2-4 years"), (3.99, "2-4 years"),
                        (4.0, "4-6 years"), (5.99, "4-6 years"),
                        (6.0, "6+ years"), (20.0, "6+ years")):
        check(f"variant tenure band {years}",
              model.tenure_band(years) == band)
    for score, band in ((0, "Low"), (2, "Low"), (3, "Medium"),
                        (5, "Medium"), (6, "High"), (7, "High"),
                        (8, "Critical"), (15, "Critical")):
        check(f"variant risk band {score}", model.risk_band(score) == band)
    # risk score by hand: tenure 1y(+2) ot16(+2) lag31(+2) commute35(+2)
    # perf5+lag(+2) compa 0.8(+2) mgr 30%(+2) = 14
    sc, why = model.risk_score(1.0, 16, 31, 35, 5, 0.8, 30.0)
    check("variant risk score max-ish", sc == 14 and len(why) == 7, why)
    sc, why = model.risk_score(7.0, 2, 3, 5, 3, 1.05, 5.0)
    check("variant risk score zero", sc == 0 and why == [])
    sc, _ = model.risk_score(0.4, 10, 18, 20, 2, 0.95, 15.0)
    check("variant risk score boundaries", sc == 1 + 1 + 1 + 1 + 1 + 1 + 1)
    check("variant replacement cost L3",
          model.replacement_cost_pkr("L3", 200000) == 1800000)
    check("variant replacement cost L6",
          model.replacement_cost_pkr("L6", 700000) == 12600000)
    check("variant compa midpoint",
          close(model.compa_ratio("L3", 225000), 1.0, 1e-9))
    check("variant conversion zero denominator",
          model.conversion_pct(5, 0) == 0.0)
    check("variant conversion hand calc",
          model.conversion_pct(1, 4) == 25.0)
    # KM by hand: 4 people, exits at durations 0 and 2, censored 5, 5.
    # S(1)=1-1/4=0.75; S(2)=0.75; S(3)=0.75*(1-1/3)=0.50.
    km = model.km_curve([0, 2, 5, 5], [True, True, False, False], 6)
    check("variant KM hand calc",
          [r["survival_pct"] for r in km] ==
          [100.0, 75.0, 75.0, 50.0, 50.0, 50.0, 50.0], km)
    check("variant KM empty cohort",
          model.km_curve([], [], 2)[2]["survival_pct"] == 100.0)
    check("variant KM all exit month 0",
          model.km_curve([0, 0], [True, True], 2)[1]["survival_pct"]
          == 0.0)

    # ---- workbook / PDF / charts / docs / licence / DQ -----------------------
    wb = load_workbook(OUT / "hr_workbook_SAMPLE.xlsx")
    check("workbook sheets", {"Dashboard", "Departments", "Tenure",
                              "Managers", "Segments", "Flight risk",
                              "Turnover cost", "Funnel",
                              "Funnel by channel", "Time to fill",
                              "Retention", "Monthly", "Data quality",
                              "Notes & definitions"} <= set(wb.sheetnames),
          wb.sheetnames)
    dash = wb["Dashboard"]
    formulas = [dash.cell(row=r, column=2).value for r in range(4, 19)]
    check("dashboard live formulas",
          sum(isinstance(v, str) and v.startswith("=")
              for v in formulas) >= 12, formulas)
    check("no post-2007 functions in workbook",
          not any(isinstance(c.value, str) and
                  any(f in c.value.upper() for f in
                      ("_XLFN", "MINIFS", "MAXIFS", "AGGREGATE",
                       "XLOOKUP", "IFS("))
                  for ws in wb.worksheets for row in ws.iter_rows()
                  for c in row))
    pdf = (OUT / "hr_report_SAMPLE.pdf").read_bytes()
    check("PDF header and size", pdf[:4] == b"%PDF" and len(pdf) > 50000,
          len(pdf))
    check("PDF page count >= 5", pdf.count(b"/Type /Page") >= 5,
          pdf.count(b"/Type /Page"))
    for name in ("attrition_by_department_SAMPLE.png",
                 "monthly_headcount_SAMPLE.png",
                 "hiring_funnel_SAMPLE.png",
                 "retention_curve_SAMPLE.png"):
        p = OUT / name
        check(f"chart {name}", p.exists() and p.stat().st_size > 15000
              and p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n",
              p.stat().st_size if p.exists() else "missing")
    dq = read_csv(OUT / "data_quality_SAMPLE.csv")
    check("DQ rules all pass", len(dq) >= 20 and
          all(r["passed"] == "True" for r in dq), len(dq))
    lic = (ROOT / "LICENSE").read_bytes()
    check("LICENSE canonical 270 bytes", len(lic) == 270 and
          hashlib.sha1(b"blob 270\0" + lic).hexdigest()
          .startswith("c21c637a"))
    readme = (ROOT / "README.md").read_text()
    pkg = (ROOT / "PACKAGE-NOTE.md").read_text()
    for label, needle in (
            ("attrition 2025", f"{s['attrition_2025_pct']:.2f}%"),
            ("leavers 2025", f"{s['leavers_2025']} leavers"),
            ("headcount end", f"{s['headcount_end_2025']}"),
            ("worst dept rate",
             f"{s['worst_department_attrition_pct']:.2f}%"),
            ("turnover cost", f"{s['turnover_cost_2025_pkr']:,}"),
            ("applications", f"{s['applications']:,}"),
            ("retention 12m", f"{s['retention_12m_pct']:.2f}%"),
            ("flight risk count", f"{s['flight_risk_high_critical']}"),
            ("check count", f"{s['verification_checks']}"
             if s["verification_checks"] else "checks")):
        check(f"README states {label}", needle in readme, needle)
    for tier in ("$20", "$65", "$140"):
        check(f"PACKAGE-NOTE tier {tier}", tier in pkg)
    check("README honesty: heuristic not ML",
          "not" in readme.lower() and "heuristic" in readme.lower())
    check("summary check count recorded",
          s["verification_checks"] in (0, len(RESULTS) + 1),
          s["verification_checks"])
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failures = [f"{n}: {d}" for n, ok, d in RESULTS if not ok]
    return passed, len(RESULTS), failures


if __name__ == "__main__":
    passed, total, failures = run_checks()
    for f in failures:
        print("FAIL:", f)
    print(f"{'ALL CHECKS PASSED' if not failures else 'CHECKS FAILED'}: "
          f"{passed}/{total} checks, {len(failures)} failures")
    raise SystemExit(1 if failures else 0)
