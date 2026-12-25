# P62 Data (SAMPLE)

Everything here is SAMPLE data for the fictional RaviSoft Systems,
Lahore. Never real client or employee data.

- `raw/employees_SAMPLE.csv` — 1,360 SAMPLE employee records employed
  at some point in 2023–2025 (760 opening workforce hired 2018–2022,
  600 hires during 2023–2025), with department, level, salary band and
  monthly salary, manager, location/work mode, hire/exit dates, exit
  type/reason, regretted flag, performance rating, overtime,
  commute and months since promotion. Employee IDs are E0001-style
  labels, not people.
- `raw/requisitions_SAMPLE.csv` — 650 SAMPLE requisitions (one filled
  position each): 600 filled (reconciling exactly to 2023–2025
  hires), 28 open at as-of, 22 cancelled, with opened/filled dates
  and time-to-fill.
- `raw/applications_SAMPLE.csv` — 23,409 SAMPLE applications with
  department, channel, applied date, furthest stage reached and stage
  dates (screen/interview/offer/joined).
- `processed/ravisoft_SAMPLE.db` — SQLite database rebuilt by
  `python src/run_all.py` from `sql/00_schema.sql`; rebuildable and
  not shipped.

Generation is deterministic: `src/generate_data.py`, seed 62, with
planted patterns stated in the project README (Sales/Customer
Support attrition highest; overtime, promotion lag, commute,
below-band pay and weak managers raising exit risk; referrals
converting best). Attributes such as overtime, promotion lag,
performance and salary are snapshots at exit/as-of, not histories.
