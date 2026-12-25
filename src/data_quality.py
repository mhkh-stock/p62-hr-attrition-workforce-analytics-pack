"""Data-quality rules as code over every raw row (P62 SAMPLE)."""
from datetime import date
from pathlib import Path

import pandas as pd

from hr_model import CHANNELS, DEPARTMENTS, SALARY_BANDS

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "outputs"


def run():
    emp = pd.read_csv(RAW / "employees_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    req = pd.read_csv(RAW / "requisitions_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    app = pd.read_csv(RAW / "applications_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    rules = []

    def rule(name, ok, detail):
        rules.append({"rule": name, "passed": bool(ok), "detail": detail})

    rule("employee_id unique", emp["employee_id"].is_unique,
         f"{len(emp)} rows")
    rule("departments in agreed list",
         set(emp["department"]) <= set(DEPARTMENTS),
         ", ".join(sorted(set(emp["department"]))))
    rule("levels in L1-L6", set(emp["level"]) <= set(SALARY_BANDS),
         ", ".join(sorted(set(emp["level"]))))
    sal = emp["monthly_salary_pkr"].astype(int)
    in_band = all(SALARY_BANDS[l][0] <= s <= SALARY_BANDS[l][1]
                  for l, s in zip(emp["level"], sal))
    rule("salary inside stated band for level", in_band,
         f"PKR {sal.min():,}-{sal.max():,}/month")
    rule("hire_date parses and <= as-of",
         all(date.fromisoformat(h) <= date(2025, 12, 31)
             for h in emp["hire_date"]), "as-of 2025-12-31")
    leavers = emp[emp["exit_date"] != ""]
    rule("exit_date after hire_date for every leaver",
         all(e > h for e, h in zip(leavers["exit_date"],
                                   leavers["hire_date"])),
         f"{len(leavers)} leavers")
    rule("exit fields complete for leavers, blank for active",
         all((r.exit_type and r.exit_reason and r.regretted in ("Yes", "No"))
             if r.exit_date else
             not (r.exit_type or r.exit_reason or r.regretted)
             for r in emp.itertuples()), "exit_type/reason/regretted")
    rule("regretted only on voluntary exits",
         all(r.regretted == "No" for r in leavers.itertuples()
             if r.exit_type != "Voluntary"), "definition check")
    rule("performance rating 1-5",
         emp["performance_rating"].astype(int).between(1, 5).all(), "1-5")
    rule("overtime and commute non-negative",
         (emp["overtime_hours_month"].astype(int) >= 0).all()
         and (emp["commute_km"].astype(int) >= 0).all(), ">= 0")
    rule("promotion lag non-negative and <= tenure months",
         all(int(r.months_since_promotion) >= 0 and
             int(r.months_since_promotion) <=
             ((date.fromisoformat(r.exit_date or "2025-12-31") -
               date.fromisoformat(r.hire_date)).days // 30) + 1
             for r in emp.itertuples()), "snapshot at exit/as-of")
    rule("every manager belongs to one department",
         emp.groupby("manager_id")["department"].nunique().max() == 1,
         f"{emp['manager_id'].nunique()} managers")
    rule("requisition_id unique", req["requisition_id"].is_unique,
         f"{len(req)} requisitions")
    rule("filled requisitions have filled_date and time-to-fill",
         all(r.filled_date and r.time_to_fill_days
             for r in req.itertuples() if r.status == "Filled"),
         f"{(req['status'] == 'Filled').sum()} filled")
    rule("time_to_fill = filled - opened on filled requisitions",
         all(int(r.time_to_fill_days) ==
             (date.fromisoformat(r.filled_date) -
              date.fromisoformat(r.opened_date)).days
             for r in req.itertuples() if r.status == "Filled"),
         "days")
    rule("open/cancelled requisitions have no filled_date",
         all(not r.filled_date for r in req.itertuples()
             if r.status != "Filled"), "status hygiene")
    rule("application_id unique", app["application_id"].is_unique,
         f"{len(app)} applications")
    rule("channels in agreed list",
         set(app["channel"]) <= set(CHANNELS),
         ", ".join(sorted(set(app["channel"]))))
    rule("applications reference known requisitions",
         set(app["requisition_id"]) <= set(req["requisition_id"]),
         "referential integrity")
    rule("application department matches its requisition",
         app.merge(req, on="requisition_id",
                   suffixes=("_app", "_req"))
         .eval("department_app == department_req").all(), "join check")

    def stage_ok(r):
        dates = [r.applied_date, r.screen_date, r.interview_date,
                 r.offer_date, r.joined_date]
        reached = ["Applied", "Screen", "Interview", "Offer",
                   "Joined"].index(r.stage_reached)
        filled = [bool(d) for d in dates]
        if filled != [i <= reached for i in range(5)]:
            return False
        present = [d for d in dates if d]
        return present == sorted(present)

    rule("stage dates present exactly up to stage_reached, in order",
         all(stage_ok(r) for r in app.itertuples()), "funnel hygiene")
    joined_per_req = (app[app["joined_date"] != ""]
                      .groupby("requisition_id").size())
    rule("exactly one joined application per filled requisition",
         len(joined_per_req) == (req["status"] == "Filled").sum()
         and (joined_per_req == 1).all(), "one hire per requisition")
    hires_23_25 = int((emp["hire_date"] >= "2023-01-01").sum())
    rule("joined applications reconcile to 2023-2025 hires",
         int((app["joined_date"] != "").sum()) == hires_23_25,
         f"{hires_23_25} hires")
    rule("no exit after as-of date",
         all(e <= "2025-12-31" for e in leavers["exit_date"]),
         "as-of 2025-12-31")
    df = pd.DataFrame(rules)
    df.to_csv(OUT / "data_quality_SAMPLE.csv", index=False)
    return df


if __name__ == "__main__":
    d = run()
    print(f"{int(d['passed'].sum())}/{len(d)} rules pass")
