"""Generate SAMPLE HR data for RaviSoft Systems, Lahore (fictional).

Seed 62, deterministic. ~1,300 employee records employed at some
point 2023-2025, requisitions that reconcile to hires, and an
application-level hiring funnel. Planted patterns (stated openly in
the README): Customer Support / Sales attrition highest; overtime,
promotion lag, long commute, below-band pay and a few weak managers
raise exit hazard; high performers with promotion lag leave
regretted; referrals convert best in the funnel.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from hr_model import SALARY_BANDS

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 62

# dept: (share of hires, base monthly exit hazard, managers,
#        level weights L1..L6, typical overtime h/mo, remote share)
DEPT = {
    "Engineering":      (0.30, 0.0062, 12, [3, 5, 6, 4, 2, 1], 8, 0.55),
    "Product":          (0.08, 0.0058, 4,  [1, 3, 5, 4, 2, 1], 7, 0.50),
    "Sales":            (0.14, 0.0092, 6,  [4, 5, 4, 2, 1, 0], 11, 0.25),
    "Customer Support": (0.16, 0.0105, 7,  [6, 5, 3, 1, 0, 0], 14, 0.30),
    "Operations":       (0.12, 0.0070, 5,  [4, 5, 4, 2, 1, 0], 12, 0.15),
    "Finance":          (0.07, 0.0048, 3,  [2, 4, 5, 3, 1, 1], 6, 0.35),
    "People & Culture": (0.05, 0.0052, 2,  [2, 4, 4, 3, 1, 0], 5, 0.40),
    "Marketing":        (0.08, 0.0076, 4,  [3, 5, 4, 2, 1, 0], 9, 0.45),
}
LEVELS = ["L1", "L2", "L3", "L4", "L5", "L6"]
LOCATIONS = ["Lahore", "Karachi", "Islamabad", "Remote"]
CHANNEL_W = {"Referral": 18, "LinkedIn": 30, "Job board": 28,
             "Agency": 9, "Direct": 15}
# channel: (screen, interview|screen, offer|interview, joined|offer)
CHANNEL_CONV = {"Referral": (0.55, 0.65, 0.16, 0.88),
                "LinkedIn": (0.42, 0.55, 0.11, 0.80),
                "Job board": (0.34, 0.48, 0.09, 0.74),
                "Agency": (0.48, 0.58, 0.13, 0.82),
                "Direct": (0.45, 0.52, 0.11, 0.78)}
TTF_BASE = {"Engineering": 52, "Product": 48, "Sales": 36,
            "Customer Support": 28, "Operations": 34, "Finance": 44,
            "People & Culture": 40, "Marketing": 38}
APPS_BASE = {"Engineering": 46, "Product": 38, "Sales": 34,
             "Customer Support": 42, "Operations": 30, "Finance": 26,
             "People & Culture": 24, "Marketing": 34}


def _choice(rng, weights):
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def _managers(rng):
    mgrs, weak = {}, {}
    for dept, (_, _, n, *_ ) in DEPT.items():
        code = {"Engineering": "ENG", "Product": "PRD", "Sales": "SAL",
                "Customer Support": "SUP", "Operations": "OPS",
                "Finance": "FIN", "People & Culture": "PPL",
                "Marketing": "MKT"}[dept]
        mgrs[dept] = [f"M-{code}-{i + 1:02d}" for i in range(n)]
        for m in mgrs[dept]:
            weak[m] = min(2.2, max(0.55, rng.lognormvariate(0, 0.28)))
    # three planted weak managers (stated openly)
    for m in ("M-SUP-03", "M-SAL-02", "M-ENG-07"):
        weak[m] = 1.80
    return mgrs, weak


def _employee(rng, emp_no, hire, mgrs):
    dept = _choice(rng, {d: v[0] for d, v in DEPT.items()})
    _, _, _, level_w, ot_base, remote_share = DEPT[dept]
    level = rng.choices(LEVELS, weights=level_w)[0]
    lo, hi = SALARY_BANDS[level]
    salary = int(round(min(hi, max(lo, rng.gauss((lo + hi) / 2,
                                                 (hi - lo) / 4.2))) / 500) * 500)
    perf = rng.choices([1, 2, 3, 4, 5], weights=[4, 12, 44, 28, 12])[0]
    overtime = max(0, int(round(rng.gauss(ot_base, 5))))
    commute = int(round(min(55, rng.lognormvariate(2.55, 0.62))))
    mode = "Remote" if rng.random() < remote_share else (
        "Hybrid" if rng.random() < 0.55 else "On-site")
    location = "Remote" if mode == "Remote" else rng.choices(
        LOCATIONS[:3], weights=[62, 20, 18])[0]
    if mode == "Remote":
        commute = int(round(commute * 0.25))
    return {
        "employee_id": f"E{emp_no:04d}", "department": dept,
        "level": level, "salary_band": f"{level} ({lo // 1000}-{hi // 1000}k)",
        "monthly_salary_pkr": salary,
        "manager_id": rng.choice(mgrs[dept]),
        "location": location, "work_mode": mode,
        "hire_date": hire.isoformat(), "exit_date": "",
        "exit_type": "", "exit_reason": "", "regretted": "",
        "performance_rating": perf,
        "overtime_hours_month": overtime, "commute_km": commute,
        "_lag_frac": rng.betavariate(2.0, 1.8),  # filled in at the end
    }


def _hazard(emp, mgr_effect, tenure_years):
    p = DEPT[emp["department"]][1] * mgr_effect
    if emp["overtime_hours_month"] >= 15:
        p *= 1.35
    elif emp["overtime_hours_month"] >= 10:
        p *= 1.12
    lag = emp["_lag_months"]
    if lag >= 30:
        p *= 1.55
    elif lag >= 18:
        p *= 1.28
    if emp["commute_km"] >= 30:
        p *= 1.28
    elif emp["commute_km"] >= 20:
        p *= 1.10
    perf = emp["performance_rating"]
    if perf <= 2:
        p *= 2.2
    elif perf >= 4 and lag >= 18:
        p *= 1.45
    elif perf == 5:
        p *= 0.85
    lo, hi = SALARY_BANDS[emp["level"]]
    if emp["monthly_salary_pkr"] < 0.90 * (lo + hi) / 2:
        p *= 1.22
    if tenure_years < 1:
        p *= 1.35
    elif tenure_years < 2:
        p *= 1.15
    elif tenure_years > 5:
        p *= 0.7
    if emp["work_mode"] == "Remote":
        p *= 0.85
    return min(p, 0.09)


def _exit_fields(rng, emp, mgr_effect):
    perf, lag = emp["performance_rating"], emp["_lag_months"]
    r = rng.random()
    if perf <= 2 and r < 0.62:
        etype, reason = "Involuntary", "Performance"
    elif r < 0.03:
        etype, reason = "End of contract", "Contract ended"
    elif emp["level"] in ("L5", "L6") and r < 0.045:
        etype, reason = "Retirement", "Retirement"
    else:
        etype = "Voluntary"
        if lag >= 24 and rng.random() < 0.55:
            reason = "Career growth"
        elif mgr_effect >= 1.6 and rng.random() < 0.45:
            reason = "Manager"
        elif emp["overtime_hours_month"] >= 15 and rng.random() < 0.45:
            reason = "Workload"
        elif emp["commute_km"] >= 30 and rng.random() < 0.4:
            reason = "Relocation / commute"
        else:
            reason = rng.choices(
                ["Better pay", "Career growth", "Personal",
                 "Relocation / commute", "Workload"],
                weights=[34, 28, 16, 10, 12])[0]
    regretted = "Yes" if (etype == "Voluntary" and
                          (perf >= 4 or (perf == 3 and rng.random() < 0.35))
                          ) else "No"
    return etype, reason, regretted


def generate():
    rng = random.Random(SEED)
    mgrs, mgr_effect = _managers(rng)
    employees, emp_no = [], 0
    # Opening workforce at 1 Jan 2023 (hired 2018-2022, weighted recent).
    for _ in range(760):
        emp_no += 1
        year = rng.choices([2018, 2019, 2020, 2021, 2022],
                           weights=[8, 12, 18, 27, 35])[0]
        hire = date(year, rng.randint(1, 12), rng.randint(1, 28))
        employees.append(_employee(rng, emp_no, hire, mgrs))
    # Hires during 2023-2025.
    for year, n in ((2023, 185), (2024, 200), (2025, 215)):
        for _ in range(n):
            emp_no += 1
            hire = date(year, rng.randint(1, 12), rng.randint(1, 28))
            employees.append(_employee(rng, emp_no, hire, mgrs))

    # Promotion lag snapshot (months since last promotion or hire,
    # capped by tenure at exit/as-of; set after exit simulation needs
    # a provisional value, so use tenure to 31 Dec 2025 first).
    for emp in employees:
        hire = date.fromisoformat(emp["hire_date"])
        tenure_m = max(1, (date(2025, 12, 31) - hire).days // 30)
        emp["_lag_months"] = int(round(emp["_lag_frac"] * min(tenure_m, 54)))

    # Monthly exit simulation, Jan 2023 - Dec 2025.
    for emp in employees:
        hire = date.fromisoformat(emp["hire_date"])
        start = max(hire, date(2023, 1, 1))
        y, m = start.year, start.month
        while (y, m) <= (2025, 12):
            tenure_y = (date(y, m, 15) - hire).days / 365.25
            if rng.random() < _hazard(emp, mgr_effect[emp["manager_id"]],
                                      tenure_y):
                day = rng.randint(1, 28)
                exit_d = max(date(y, m, day), hire + timedelta(days=14))
                if exit_d <= date(2025, 12, 31):
                    emp["exit_date"] = exit_d.isoformat()
                    (emp["exit_type"], emp["exit_reason"],
                     emp["regretted"]) = _exit_fields(
                        rng, emp, mgr_effect[emp["manager_id"]])
                break
            m += 1
            if m == 13:
                y, m = y + 1, 1
        end = (date.fromisoformat(emp["exit_date"]) if emp["exit_date"]
               else date(2025, 12, 31))
        tenure_m = max(0, (end - hire).days // 30)
        emp["months_since_promotion"] = min(emp["_lag_months"], tenure_m)
        del emp["_lag_frac"], emp["_lag_months"]

    employees.sort(key=lambda e: (e["hire_date"], e["employee_id"]))
    for i, emp in enumerate(employees, 1):  # stable ids by hire order
        emp["employee_id"] = f"E{i:04d}"

    # --- requisitions + funnel, reconciled to hires -----------------
    hires = [e for e in employees if e["hire_date"] >= "2023-01-01"]
    reqs, apps = [], []
    app_no = 0
    req_specs = [(e["department"], date.fromisoformat(e["hire_date"]),
                  "Filled") for e in hires]
    for _ in range(28):  # still open at as-of
        dept = _choice(rng, {d: v[0] for d, v in DEPT.items()})
        req_specs.append((dept, None, "Open"))
    for _ in range(22):  # cancelled during the period
        dept = _choice(rng, {d: v[0] for d, v in DEPT.items()})
        req_specs.append((dept, None, "Cancelled"))
    req_specs.sort(key=lambda t: (t[1] or date(2025, 12, 31), t[0]))

    for i, (dept, filled, status) in enumerate(req_specs, 1):
        rid = f"R{i:04d}"
        if status == "Filled":
            ttf = max(9, int(round(rng.gauss(TTF_BASE[dept], 13))))
            opened = filled - timedelta(days=ttf)
        elif status == "Open":
            opened = date(2025, rng.randint(9, 12), rng.randint(1, 28))
            filled = None
        else:
            opened = date(rng.randint(2023, 2025), rng.randint(1, 12),
                          rng.randint(1, 28))
            filled = None
        reqs.append({"requisition_id": rid, "department": dept,
                     "opened_date": opened.isoformat(),
                     "filled_date": filled.isoformat() if filled else "",
                     "status": status,
                     "time_to_fill_days": (filled - opened).days
                     if filled else ""})
        # Funnel counts for this requisition (monotonic by construction).
        n_apps = max(8, int(round(rng.gauss(APPS_BASE[dept], 14))))
        if status != "Filled":
            n_apps = max(5, n_apps // 3)
        channels = rng.choices(list(CHANNEL_W),
                               weights=list(CHANNEL_W.values()), k=n_apps)
        # Stage reach per application from channel conversion rates;
        # then force exactly one Joined on filled requisitions.
        reach = []
        for ch in channels:
            s, iv, of, jo = CHANNEL_CONV[ch]
            stage = 0
            if rng.random() < s:
                stage = 1
                if rng.random() < iv:
                    stage = 2
                    if rng.random() < of:
                        stage = 3
                        if rng.random() < jo:
                            stage = 4
            reach.append(stage)
        if status == "Filled":
            joined_idx = [j for j, st in enumerate(reach) if st == 4]
            if not joined_idx:  # promote the furthest-along applicant
                best = max(range(n_apps), key=lambda j: reach[j])
                reach[best] = 4
                joined_idx = [best]
            for j in joined_idx[1:]:  # one hire per requisition
                reach[j] = 3
        else:
            reach = [min(st, 3) for st in reach]
        span_end = filled or min(date(2025, 12, 31),
                                 opened + timedelta(days=75))
        for ch, stage in zip(channels, reach):
            app_no += 1
            span = max(1, (span_end - opened).days)
            applied = opened + timedelta(days=rng.randint(0, span))
            dates = ["", "", "", ""]
            cur = applied
            cap = filled or date(2025, 12, 31)
            for k in range(stage):
                cur = min(cur + timedelta(days=rng.randint(2, 14)), cap)
                if k == 3 and filled:
                    cur = filled
                dates[k] = cur.isoformat()
            apps.append({
                "application_id": f"A{app_no:05d}", "requisition_id": rid,
                "department": dept, "channel": ch,
                "applied_date": applied.isoformat(),
                "stage_reached": ["Applied", "Screen", "Interview",
                                  "Offer", "Joined"][stage],
                "screen_date": dates[0], "interview_date": dates[1],
                "offer_date": dates[2], "joined_date": dates[3]})

    RAW.mkdir(parents=True, exist_ok=True)
    _write(RAW / "employees_SAMPLE.csv", employees)
    _write(RAW / "requisitions_SAMPLE.csv", reqs)
    _write(RAW / "applications_SAMPLE.csv", apps)
    return {"employees": len(employees), "requisitions": len(reqs),
            "applications": len(apps)}


def _write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    print(generate())
