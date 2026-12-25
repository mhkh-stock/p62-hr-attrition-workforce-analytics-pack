# P62 — HR Attrition & Workforce Analytics Pack: who leaves, why, what it costs, and where hiring leaks

**Client (SAMPLE):** RaviSoft Systems, Lahore — fictional Pakistani
software/services firm · **Data:** 1,360 employee records, 650
requisitions, 23,409 applications, 2023–2025, as of 31 Dec 2025 ·
**Status: SAMPLE delivery on DEMO data**
**Tools:** Python (pandas) · SQLite SQL · Excel live formulas ·
reportlab · matplotlib
**Deliverable:** attrition overall/by department/tenure/manager/
segment, regretted vs non-regretted loss, exit reasons, a transparent
rule-based flight-risk triage, assumption-based cost of turnover,
hiring-funnel conversion + time-to-fill, and a Kaplan–Meier retention
curve — as CSVs + summary JSON +
`outputs/hr_workbook_SAMPLE.xlsx` (live-formula dashboard) +
`outputs/hr_report_SAMPLE.pdf` + 4 charts + rerunnable pipeline with
an independent verification suite (1307 checks)

> ⚠️ **What this is and is not.** RaviSoft Systems is a fictional
> company and every number comes from synthetic data (seed 62) with
> openly planted patterns: Sales/Customer Support attrition highest,
> overtime, promotion lag, long commute, below-band pay and a few weak
> managers raising exit risk, and referrals converting best in the
> funnel. This is never claimed as real client work and no real
> employee is described. The flight-risk score is a **transparent
> rule-based heuristic, not an ML prediction**; turnover cost uses
> **stated replacement-cost assumptions** (see `docs/method.md`).

Every headline is computed three ways — pandas, the SQL in `sql/` run
against the SQLite database, and a plain dict-loop recomputation in
`src/checks.py` — plus hand-computed variant inputs (empty department,
zero leavers, tenure/risk band boundaries, cost and Kaplan–Meier
arithmetic).

## Business question it answers

> "How many people are we losing, from which teams and segments, how
> much of it is regretted, what does it cost us — who should we talk
> to before they resign, and where does our hiring funnel leak?"

## Findings (computed from the SAMPLE data)

- **Scale:** headcount grew 760 → 932 over 2023–2025 (600 joiners,
  428 leavers). **2025 attrition 16.78%** — 151 leavers on average
  headcount 900 — down from 19.58% in 2023 and 15.05% in 2024.
  Voluntary attrition 14.67%; **regretted attrition 9.22%**
  (83 regretted leavers, 54.97% of all leavers).
- **Departments:** Sales is worst at **31.63%** (34 leavers, regretted
  rate 18.60%), then Marketing 29.41% and Customer Support 23.36%.
  People & Culture (8.08%) and Finance (8.38%) are most stable;
  Engineering, the largest department, sits at 10.79%.
- **Tenure & segments:** first-year attrition is **20.83%** and
  supplies 26.49% of 2025 leavers. Overtime 15+ h/month: 24.24%
  (vs 12.86% under 10 h). Promotion lag 18–29 months: 18.98%;
  30+ months: 18.28% (vs 15.21% under 18). Commute 30+ km: 27.72%.
  High performers (rating 4–5) leave at 16.36%, almost all regretted
  (regretted rate 16.08%); low performers (1–2) leave at 20.91%,
  mostly involuntary. Top exit reason: Career growth (53 leavers),
  then Better pay (26) and Workload (19).
- **Managers:** the weakest team with ≥8 average reports is M-SAL-06
  (Sales) at 56.25% (9 leavers), then M-SUP-03 (Customer Support)
  52.63%; 11 of 43 manager teams are at 25%+. Rates are unadjusted
  for team mix and small teams are noisy — flags, not verdicts.
- **Flight risk (heuristic triage):** 145 active employees (15.56%)
  score High/Critical, 24 of them Critical, out of 932 active.
  Every employee's score and reasons are listed in
  `outputs/flight_risk_employees_SAMPLE.csv`.
- **Cost of turnover:** under the stated assumptions, 2025 turnover
  cost **PKR 288,589,500** (PKR 1,911,189 per leaver), of which
  regretted loss is PKR 159,588,000. Shifting every replacement
  factor by 25% moves the total by about PKR 72,147,375 either way.
- **Hiring funnel:** 23,409 applications → 10,197 screen → 5,590
  interview → 916 offer → **600 joined** (2.56% applied-to-joined,
  39.0 applications per join, offer-to-joined 65.50%). Referral
  converts best at 4.54%; Job board worst at 1.20%. Median
  time-to-fill 41 days (mean 40.9); Engineering slowest at 51.9 days
  mean, Customer Support fastest at 28.9. 28 requisitions still open,
  22 cancelled.
- **Retention:** Kaplan–Meier on hires from Jan 2023 — 91.82% still
  employed at 6 months, **83.21% at 12 months**, 72.21% at 24 and
  67.14% at 36. Median tenure: 2.90 years active, 2.76 years among
  2025 leavers.

## Definitions that decide the numbers

Attrition % = leavers in year ÷ average headcount ((headcount 31 Dec
prior year + 31 Dec year) ÷ 2), applied identically per department,
tenure band, manager and segment (group membership for the two
headcounts is evaluated on those two dates). Regretted = voluntary
exit the company wanted to prevent. Flight-risk points (active
employees): tenure 6m–2y +2 (under 6m or 2–4y +1); overtime 15+ h +2
(10–14 h +1); promotion lag 30m+ +2 (18–29m +1); commute 30+ km +2
(20–29 km +1); high performer with lag 18m+ +2; low rating +1; pay
below 90% of band midpoint +2 (90–97% +1); manager-team attrition
25%+ +2 (15–24% +1). Bands: Low 0–2, Medium 3–5, High 6–7,
Critical 8+. Replacement-cost factors (share of annual salary):
L1/L2 50%, L3/L4 75%, L5 100%, L6 150%. Retention is Kaplan–Meier
with censoring at 31 Dec 2025, hires from Jan 2023 only (the
pre-2023 opening workforce is left-truncated). Full definitions:
`docs/method.md`.

## Structure

```
data/raw/       SAMPLE employees + requisitions + applications CSVs
data/processed/ SQLite DB (rebuildable, not shipped)
sql/            00 schema, 01 attrition, 02 managers/segments/cost,
                03 funnel/retention
src/            hr_model, generate_data, metrics, data_quality,
                charts, build_workbook, build_report, checks, run_all
outputs/        summary JSON, CSVs, workbook, PDF report, 4 charts
docs/           data_dictionary.md, method.md
```

## How to rebuild

```bash
python src/run_all.py
```

Generates the SAMPLE data (seed 62), builds the SQLite database from
`sql/00_schema.sql`, computes attrition/managers/segments/flight
risk/cost/funnel/retention, runs data-quality rules, writes
CSVs/JSON/charts/workbook/report, then runs the verification suite.

## Honesty notes

- SAMPLE synthetic data, fictional company; never real client work.
- The flight-risk score is a transparent heuristic for retention
  triage — not a fitted model, not a probability, and never a basis
  for automated action on an individual.
- Turnover cost rests on stated replacement-factor assumptions, not
  measured recruiting/onboarding spend; sensitivity is reported.
- Manager/segment rates are unadjusted for mix; small teams are
  noisy (a one-person team losing its only member reads 200% on the
  average-headcount formula — the checks pin this behaviour openly).
- Overtime, promotion lag, performance and salary are snapshots at
  exit/as-of, not histories; segment cuts inherit that limit.
- No absence, engagement-survey, exit-interview text, internal
  mobility or external market-pay data is modelled.
- Planted patterns are stated openly; finding them proves the method
  detects them, not that any real firm has them.
