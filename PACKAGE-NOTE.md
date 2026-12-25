# P62 — Package Note (Fiverr-ready)

**Gig title:** I will build your HR attrition & workforce analytics pack — attrition by team/tenure/manager, regretted loss, flight-risk triage, turnover cost and hiring-funnel conversion, verified three ways

**What the client gets:** from their employee, requisition and
application extracts: attrition overall and by department, tenure
band, manager and segment (level, performance, overtime, promotion
lag, commute, work mode), regretted vs non-regretted loss, exit-reason
mix, a transparent rule-based flight-risk list with per-employee
reasons, cost of turnover under replacement-cost assumptions agreed
with the client, hiring-funnel conversion by department and channel,
time-to-fill, monthly headcount and a Kaplan–Meier retention curve —
as a live-formula Excel workbook, a PDF report, tidy CSVs, SQL that
recomputes every headline, and a rerunnable pipeline with a
verification suite.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — RaviSoft Systems, a fictional Lahore
software/services firm, 1,360 employee records and 23,409 applications
(seed 62), planted patterns stated openly. The skill and method are
real, the business is not. The sample proves the method works: 2025
attrition 16.78% (151 leavers on average headcount 900), Sales worst
at 31.63%, 83 regretted leavers costing PKR 159,588,000 of a
PKR 288,589,500 turnover bill under stated assumptions, 145 employees
flagged High/Critical flight risk by published rules, funnel
2.56% applied-to-joined with Referral best at 4.54%, and 83.21%
12-month retention.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Attrition report from the client's employee extract: overall + by department/tenure, regretted split, exit reasons, tidy CSVs, definitions sheet, reconciliation check |
| Standard | $65 | 4 days | Everything in Basic + manager/segment cuts, hiring funnel + time-to-fill, retention curve, live-formula Excel workbook, PDF report + charts, SQL recomputation of headlines |
| Premium | $140 | 6 days | Everything in Standard + flight-risk triage list with reasons, turnover-cost model with sensitivity, data-quality rules as code, rerunnable pipeline + verification suite for refresh, and 1 revision round |

**What's NOT included:** contacting or interviewing employees;
individual performance or disciplinary advice; legal/HR-policy
advice; access to production HRIS systems or credential handling —
work runs on extracts the client exports. The flight-risk score is a
transparent heuristic for human review, never an automated prediction
or a basis for action on an individual without that review.

**Delivery time note:** counts from the day the client shares the
employee/requisition/application extracts and confirms the definitions
that decide the numbers — as-of date, regretted definition,
replacement-cost assumptions, funnel stage definitions — not from
order placement.

**Proof this service works:** this repo's SAMPLE — headcount
reconciles joiners minus leavers every year and month, headlines
recomputed independently by dict-loop, SQL and pandas, every
department/manager/segment/month/funnel/retention row and every
active employee's risk score checked, hand-computed variant inputs
(empty department, zero leavers, band boundaries, Kaplan–Meier)
checked, workbook formulas live, headline numbers in the docs
machine-checked against the computed summary, data-quality rules as
code over every raw row.
