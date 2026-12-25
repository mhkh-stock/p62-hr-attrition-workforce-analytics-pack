"""Compute P62 metrics, build SQLite DB, write CSVs + summary (SAMPLE)."""
import json
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

from hr_model import (AS_OF, CHANNELS, DEPARTMENTS, REPLACEMENT_FACTOR,
                      RISK_BANDS, STAGES, TENURE_BANDS, attrition_rate_pct,
                      compa_ratio, conversion_pct, km_curve,
                      replacement_cost_pkr, risk_band, risk_score,
                      tenure_band)

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "outputs"
DB = ROOT / "data" / "processed" / "ravisoft_SAMPLE.db"


def _d(s):
    return date.fromisoformat(s) if isinstance(s, str) and s else None


def load():
    emp = pd.read_csv(RAW / "employees_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    for c in ("monthly_salary_pkr", "performance_rating",
              "overtime_hours_month", "commute_km",
              "months_since_promotion"):
        emp[c] = emp[c].astype(int)
    emp["hire"] = emp["hire_date"].map(_d)
    emp["exit"] = emp["exit_date"].map(_d)
    emp["end"] = emp["exit"].fillna(AS_OF)
    emp["tenure_years_end"] = [(e - h).days / 365.25
                               for e, h in zip(emp["end"], emp["hire"])]
    req = pd.read_csv(RAW / "requisitions_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    app = pd.read_csv(RAW / "applications_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    return emp, req, app


def hc(emp, on):
    return int(((emp["hire"] <= on) &
                (emp["exit"].isna() | (emp["exit"] > on))).sum())


def _group_attrition(emp, key_fn, year=2025):
    """Leavers / average HC per group; membership for start/end HC is
    evaluated at 31 Dec prior year / 31 Dec year (tenure bands move)."""
    start_on, end_on = date(year - 1, 12, 31), date(year, 12, 31)
    rows = {}
    for _, e in emp.iterrows():
        for label, on in (("start", start_on), ("end", end_on)):
            if e["hire"] <= on and (e["exit"] is None or e["exit"] > on):
                g = key_fn(e, on)
                rows.setdefault(g, [0, 0, 0, 0, 0])
                rows[g][0 if label == "start" else 1] += 1
        if e["exit"] is not None and e["exit"].year == year:
            g = key_fn(e, e["exit"])
            rows.setdefault(g, [0, 0, 0, 0, 0])
            rows[g][2] += 1
            rows[g][3] += e["regretted"] == "Yes"
            rows[g][4] += e["exit_type"] == "Voluntary"
    out = []
    for g, (s, en, lev, reg, vol) in rows.items():
        out.append({"group": g, "start_hc": s, "end_hc": en,
                    "avg_hc": round((s + en) / 2, 1), "leavers": lev,
                    "regretted_leavers": reg, "voluntary_leavers": vol,
                    "attrition_rate_pct": attrition_rate_pct(lev, s, en),
                    "regretted_rate_pct": attrition_rate_pct(reg, s, en)})
    return out


def build_db(emp, req, app):
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql/00_schema.sql").read_text())
    emp_cols = ["employee_id", "department", "level", "salary_band",
                "monthly_salary_pkr", "manager_id", "location",
                "work_mode", "hire_date", "exit_date", "exit_type",
                "exit_reason", "regretted", "performance_rating",
                "overtime_hours_month", "commute_km",
                "months_since_promotion"]
    raw = pd.read_csv(RAW / "employees_SAMPLE.csv", dtype=str,
                      keep_default_na=False)[emp_cols]
    raw = raw.replace("", None)
    con.executemany(
        f"INSERT INTO employees VALUES ({','.join('?' * len(emp_cols))})",
        raw.itertuples(index=False, name=None))
    for table, df in (("requisitions", req), ("applications", app)):
        d = df.replace("", None)
        if table == "requisitions":
            d["time_to_fill_days"] = [int(x) if x else None
                                      for x in df["time_to_fill_days"]]
        con.executemany(
            f"INSERT INTO {table} VALUES ({','.join('?' * len(d.columns))})",
            d.itertuples(index=False, name=None))
    con.commit()
    con.close()


def build():
    emp, req, app = load()
    OUT.mkdir(parents=True, exist_ok=True)
    build_db(emp, req, app)
    summary = {"company": "RaviSoft Systems, Lahore (SAMPLE, fictional)",
               "as_of": str(AS_OF), "period": "2023-2025", "seed": 62,
               "verification_checks": 0}

    # ---- overall by year -------------------------------------------
    years = []
    for y in (2023, 2024, 2025):
        s, en = hc(emp, date(y - 1, 12, 31)), hc(emp, date(y, 12, 31))
        lev = emp[emp["exit"].map(lambda x: x is not None and x.year == y)]
        join = int((emp["hire"].map(lambda x: x.year) == y).sum())
        years.append({"year": y, "start_hc": s, "end_hc": en,
                      "avg_hc": round((s + en) / 2, 1), "joiners": join,
                      "leavers": len(lev),
                      "voluntary_leavers":
                          int((lev["exit_type"] == "Voluntary").sum()),
                      "regretted_leavers":
                          int((lev["regretted"] == "Yes").sum()),
                      "attrition_rate_pct":
                          attrition_rate_pct(len(lev), s, en)})
    ydf = pd.DataFrame(years)
    ydf.to_csv(OUT / "attrition_by_year_SAMPLE.csv", index=False)
    y25 = years[-1]
    summary.update({
        "employee_records": len(emp), "headcount_start_2023": years[0]["start_hc"],
        "headcount_end_2025": y25["end_hc"],
        "joiners_2023_2025": int(ydf["joiners"].sum()),
        "leavers_2023_2025": int(ydf["leavers"].sum()),
        "attrition_2023_pct": years[0]["attrition_rate_pct"],
        "attrition_2024_pct": years[1]["attrition_rate_pct"],
        "attrition_2025_pct": y25["attrition_rate_pct"],
        "leavers_2025": y25["leavers"], "joiners_2025": y25["joiners"],
        "avg_hc_2025": y25["avg_hc"],
        "voluntary_leavers_2025": y25["voluntary_leavers"],
        "regretted_leavers_2025": y25["regretted_leavers"],
        "regretted_share_of_leavers_2025_pct": conversion_pct(
            y25["regretted_leavers"], y25["leavers"]),
        "voluntary_attrition_2025_pct": attrition_rate_pct(
            y25["voluntary_leavers"], y25["start_hc"], y25["end_hc"]),
        "regretted_attrition_2025_pct": attrition_rate_pct(
            y25["regretted_leavers"], y25["start_hc"], y25["end_hc"])})

    # ---- department / tenure / manager ------------------------------
    dept = pd.DataFrame(_group_attrition(
        emp, lambda e, on: e["department"])).rename(
        columns={"group": "department"})
    dept = dept.set_index("department").reindex(DEPARTMENTS).reset_index()
    dept.to_csv(OUT / "attrition_by_department_SAMPLE.csv", index=False)
    worst = dept.loc[dept["attrition_rate_pct"].idxmax()]
    best = dept.loc[dept["attrition_rate_pct"].idxmin()]
    summary.update({
        "worst_department": worst["department"],
        "worst_department_attrition_pct": float(worst["attrition_rate_pct"]),
        "worst_department_leavers": int(worst["leavers"]),
        "best_department": best["department"],
        "best_department_attrition_pct": float(best["attrition_rate_pct"])})

    tenure = pd.DataFrame(_group_attrition(
        emp, lambda e, on: tenure_band((on - e["hire"]).days / 365.25))
    ).rename(columns={"group": "tenure_band"})
    tenure = tenure.set_index("tenure_band").reindex(TENURE_BANDS).reset_index()
    tenure.to_csv(OUT / "attrition_by_tenure_SAMPLE.csv", index=False)
    early = tenure.iloc[0]
    summary.update({
        "attrition_under_1y_pct": float(early["attrition_rate_pct"]),
        "leavers_under_1y_2025": int(early["leavers"]),
        "share_leavers_under_1y_pct": conversion_pct(
            int(early["leavers"]), y25["leavers"])})

    mgr = pd.DataFrame(_group_attrition(
        emp, lambda e, on: e["manager_id"])).rename(
        columns={"group": "manager_id"})
    mgr_dept = emp.groupby("manager_id")["department"].first()
    mgr["department"] = mgr["manager_id"].map(mgr_dept)
    mgr = mgr[["manager_id", "department", "start_hc", "end_hc", "avg_hc",
               "leavers", "regretted_leavers", "voluntary_leavers",
               "attrition_rate_pct", "regretted_rate_pct"]]
    mgr = mgr.sort_values(["attrition_rate_pct", "leavers"],
                          ascending=False)
    mgr.to_csv(OUT / "attrition_by_manager_SAMPLE.csv", index=False)
    big = mgr[mgr["avg_hc"] >= 8]
    weak = big.iloc[0]
    summary.update({
        "managers": int(emp["manager_id"].nunique()),
        "weakest_manager_min8": weak["manager_id"],
        "weakest_manager_department": weak["department"],
        "weakest_manager_attrition_pct": float(weak["attrition_rate_pct"]),
        "weakest_manager_leavers": int(weak["leavers"]),
        "weakest_manager_avg_hc": float(weak["avg_hc"]),
        "managers_attrition_ge25_min8": int(
            (big["attrition_rate_pct"] >= 25).sum())})

    # ---- segments ----------------------------------------------------
    def perf_band(e, on):
        return ("Low (1-2)" if e["performance_rating"] <= 2 else
                "Solid (3)" if e["performance_rating"] == 3
                else "High (4-5)")

    def ot_band(e, on):
        h = e["overtime_hours_month"]
        return "15+ h" if h >= 15 else "10-14 h" if h >= 10 else "<10 h"

    def lag_band(e, on):
        m = e["months_since_promotion"]
        return ("30+ months" if m >= 30 else
                "18-29 months" if m >= 18 else "<18 months")

    def commute_band(e, on):
        k = e["commute_km"]
        return "30+ km" if k >= 30 else "20-29 km" if k >= 20 else "<20 km"

    seg_rows = []
    for dim, fn in (("Level", lambda e, on: e["level"]),
                    ("Performance", perf_band), ("Overtime", ot_band),
                    ("Promotion lag", lag_band), ("Commute", commute_band),
                    ("Work mode", lambda e, on: e["work_mode"]),
                    ("Location", lambda e, on: e["location"])):
        for r in _group_attrition(emp, fn):
            seg_rows.append({"dimension": dim, "segment": r["group"],
                             **{k: r[k] for k in r if k != "group"}})
    seg = pd.DataFrame(seg_rows)
    seg.to_csv(OUT / "attrition_by_segment_SAMPLE.csv", index=False)
    for dim, seg_name, key in (
            ("Overtime", "15+ h", "attrition_overtime_15plus_pct"),
            ("Promotion lag", "30+ months", "attrition_lag_30plus_pct"),
            ("Performance", "High (4-5)", "attrition_high_performers_pct"),
            ("Performance", "Low (1-2)", "attrition_low_performers_pct")):
        summary[key] = float(seg[(seg.dimension == dim) &
                                 (seg.segment == seg_name)]
                             ["attrition_rate_pct"].iloc[0])

    # ---- exit reasons -------------------------------------------------
    lev25 = emp[emp["exit"].map(lambda x: x is not None and x.year == 2025)]
    reasons = (lev25.groupby(["exit_type", "exit_reason", "regretted"])
               .size().reset_index(name="leavers_2025")
               .sort_values("leavers_2025", ascending=False))
    reasons["share_of_leavers_pct"] = [
        conversion_pct(n, len(lev25)) for n in reasons["leavers_2025"]]
    reasons.to_csv(OUT / "leavers_by_reason_SAMPLE.csv", index=False)
    top_reason = (lev25.groupby("exit_reason").size()
                  .sort_values(ascending=False))
    summary.update({"top_exit_reason": top_reason.index[0],
                    "top_exit_reason_leavers": int(top_reason.iloc[0]),
                    "median_tenure_leavers_2025_years": round(float(
                        lev25["tenure_years_end"].median()), 2),
                    "median_tenure_active_years": round(float(
                        emp[emp["exit"].isna()]["tenure_years_end"]
                        .median()), 2)})

    # ---- flight risk (active employees, rule-based) -------------------
    mgr_rate = dict(zip(mgr["manager_id"], mgr["attrition_rate_pct"]))
    active = emp[emp["exit"].isna()].copy()
    risk_rows = []
    for _, e in active.iterrows():
        score, why = risk_score(
            e["tenure_years_end"], e["overtime_hours_month"],
            e["months_since_promotion"], e["commute_km"],
            e["performance_rating"],
            compa_ratio(e["level"], e["monthly_salary_pkr"]),
            mgr_rate.get(e["manager_id"], 0.0))
        risk_rows.append({
            "employee_id": e["employee_id"], "department": e["department"],
            "level": e["level"], "manager_id": e["manager_id"],
            "tenure_years": round(e["tenure_years_end"], 2),
            "monthly_salary_pkr": e["monthly_salary_pkr"],
            "risk_score": score, "risk_band": risk_band(score),
            "risk_reasons": "; ".join(why)})
    risk = pd.DataFrame(risk_rows).sort_values(
        ["risk_score", "employee_id"], ascending=[False, True])
    risk.to_csv(OUT / "flight_risk_employees_SAMPLE.csv", index=False)
    payroll = int(active["monthly_salary_pkr"].sum())
    band_rows = []
    for b in RISK_BANDS:
        sub = risk[risk["risk_band"] == b]
        band_rows.append({
            "risk_band": b, "employees": len(sub),
            "share_of_active_pct": conversion_pct(len(sub), len(active)),
            "monthly_payroll_pkr": int(sub["monthly_salary_pkr"].sum()),
            "share_of_payroll_pct": conversion_pct(
                int(sub["monthly_salary_pkr"].sum()), payroll)})
    bands = pd.DataFrame(band_rows)
    bands.to_csv(OUT / "flight_risk_segments_SAMPLE.csv", index=False)
    hi = bands[bands["risk_band"].isin(["High", "Critical"])]
    summary.update({
        "active_employees": len(active), "monthly_payroll_pkr": payroll,
        "flight_risk_high_critical": int(hi["employees"].sum()),
        "flight_risk_high_critical_pct": conversion_pct(
            int(hi["employees"].sum()), len(active)),
        "flight_risk_critical": int(
            bands.loc[bands.risk_band == "Critical", "employees"].iloc[0])})

    # ---- turnover cost -------------------------------------------------
    lev25 = lev25.copy()
    lev25["cost"] = [replacement_cost_pkr(l, s) for l, s in
                     zip(lev25["level"], lev25["monthly_salary_pkr"])]
    cost_rows = []
    for d in DEPARTMENTS:
        sub = lev25[lev25["department"] == d]
        reg = sub[sub["regretted"] == "Yes"]
        cost_rows.append({
            "department": d, "leavers_2025": len(sub),
            "regretted_leavers": len(reg),
            "leavers_annual_salary_pkr":
                int(12 * sub["monthly_salary_pkr"].sum()),
            "turnover_cost_pkr": int(sub["cost"].sum()),
            "regretted_cost_pkr": int(reg["cost"].sum()),
            "avg_cost_per_leaver_pkr":
                int(round(sub["cost"].mean())) if len(sub) else 0})
    cost = pd.DataFrame(cost_rows)
    cost.to_csv(OUT / "turnover_cost_SAMPLE.csv", index=False)
    total_cost = int(cost["turnover_cost_pkr"].sum())
    summary.update({
        "turnover_cost_2025_pkr": total_cost,
        "regretted_cost_2025_pkr": int(cost["regretted_cost_pkr"].sum()),
        "avg_cost_per_leaver_pkr": int(round(
            total_cost / max(1, len(lev25)))),
        "turnover_cost_sensitivity_25pct_pkr": int(round(total_cost * 0.25)),
        "replacement_factors": REPLACEMENT_FACTOR})

    # ---- hiring funnel --------------------------------------------------
    def funnel(df, label):
        counts = [len(df)] + [int((df[c] != "").sum()) for c in
                              ("screen_date", "interview_date",
                               "offer_date", "joined_date")]
        return counts

    overall = funnel(app, "All")
    frows = []
    for i, stage in enumerate(STAGES):
        frows.append({
            "stage": stage, "applications_reaching": overall[i],
            "conversion_from_previous_pct":
                100.0 if i == 0 else conversion_pct(overall[i],
                                                    overall[i - 1]),
            "conversion_from_applied_pct":
                conversion_pct(overall[i], overall[0])})
    pd.DataFrame(frows).to_csv(OUT / "hiring_funnel_SAMPLE.csv", index=False)

    def funnel_table(key, order):
        rows = []
        for g in order:
            c = funnel(app[app[key] == g], g)
            rows.append({key: g, "applications": c[0], "screen": c[1],
                         "interview": c[2], "offer": c[3], "joined": c[4],
                         "applied_to_joined_pct": conversion_pct(c[4], c[0]),
                         "offer_to_joined_pct": conversion_pct(c[4], c[3])})
        return pd.DataFrame(rows)

    fdept = funnel_table("department", DEPARTMENTS)
    fdept.to_csv(OUT / "funnel_by_department_SAMPLE.csv", index=False)
    fchan = funnel_table("channel", CHANNELS)
    fchan.to_csv(OUT / "funnel_by_channel_SAMPLE.csv", index=False)
    summary.update({
        "applications": overall[0], "reached_screen": overall[1],
        "reached_interview": overall[2], "reached_offer": overall[3],
        "joined": overall[4],
        "applied_to_joined_pct": conversion_pct(overall[4], overall[0]),
        "offer_to_joined_pct": conversion_pct(overall[4], overall[3]),
        "applications_per_join": round(overall[0] / max(1, overall[4]), 1),
        "best_channel": fchan.loc[fchan["applied_to_joined_pct"]
                                  .idxmax(), "channel"],
        "best_channel_conversion_pct": float(
            fchan["applied_to_joined_pct"].max()),
        "requisitions": len(req),
        "requisitions_filled": int((req["status"] == "Filled").sum()),
        "requisitions_open": int((req["status"] == "Open").sum()),
        "requisitions_cancelled": int((req["status"] == "Cancelled").sum())})

    filled = req[req["status"] == "Filled"].copy()
    filled["ttf"] = filled["time_to_fill_days"].astype(int)
    ttf_rows = []
    for d in DEPARTMENTS:
        sub = filled[filled["department"] == d]["ttf"]
        ttf_rows.append({"department": d, "filled_requisitions": len(sub),
                         "mean_days": round(float(sub.mean()), 1),
                         "median_days": float(sub.median()),
                         "min_days": int(sub.min()),
                         "max_days": int(sub.max())})
    ttf = pd.DataFrame(ttf_rows)
    ttf.to_csv(OUT / "time_to_fill_SAMPLE.csv", index=False)
    summary.update({
        "time_to_fill_mean_days": round(float(filled["ttf"].mean()), 1),
        "time_to_fill_median_days": float(filled["ttf"].median()),
        "slowest_department_ttf": ttf.loc[ttf["mean_days"].idxmax(),
                                          "department"],
        "slowest_department_ttf_days": float(ttf["mean_days"].max())})

    # ---- retention: KM (hires 2023+) + cohorts --------------------------
    cohort_emp = emp[emp["hire"] >= date(2023, 1, 1)]
    durations = [int((e - h).days // 30) for e, h in
                 zip(cohort_emp["end"], cohort_emp["hire"])]
    exited = [x is not None for x in cohort_emp["exit"]]
    km = pd.DataFrame(km_curve(durations, exited, 36))
    km.to_csv(OUT / "retention_curve_SAMPLE.csv", index=False)
    for m in (6, 12, 24, 36):
        summary[f"retention_{m}m_pct"] = float(
            km.loc[km["month"] == m, "survival_pct"].iloc[0])
    coh_rows = []
    for y in (2023, 2024, 2025):
        sub = cohort_emp[cohort_emp["hire"].map(lambda x: x.year) == y]
        row = {"hire_cohort": y, "hires": len(sub),
               "still_active": int(sub["exit"].isna().sum())}
        for m, days in ((6, 182), (12, 365), (24, 730)):
            kept = int(((sub["exit"].isna()) |
                        ((sub["end"] - sub["hire"]).map(
                            lambda t: t.days) > days)).sum())
            row[f"retained_{m}m"] = kept
            row[f"retained_{m}m_pct"] = conversion_pct(kept, len(sub))
        coh_rows.append(row)
    pd.DataFrame(coh_rows).to_csv(OUT / "cohort_retention_SAMPLE.csv",
                                  index=False)

    # ---- monthly headcount ----------------------------------------------
    mrows, prev = [], hc(emp, date(2022, 12, 31))
    for y in (2023, 2024, 2025):
        for m in range(1, 13):
            end_on = (date(y, 12, 31) if m == 12
                      else date(y, m + 1, 1) - pd.Timedelta(days=1))
            join = int(((emp["hire"].map(lambda x: (x.year, x.month))
                         == (y, m))).sum())
            lev = int((emp["exit"].map(
                lambda x: x is not None and (x.year, x.month) == (y, m))
            ).sum())
            end_hc = hc(emp, end_on)
            mrows.append({"month": f"{y}-{m:02d}", "start_hc": prev,
                          "joiners": join, "leavers": lev,
                          "end_hc": end_hc})
            prev = end_hc
    pd.DataFrame(mrows).to_csv(OUT / "monthly_headcount_SAMPLE.csv",
                               index=False)

    (OUT / "hr_summary_SAMPLE.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
