# P62 Documentation (SAMPLE)

## What this pack is
An HR attrition and workforce analysis for a fictional Pakistani
software/services firm (RaviSoft Systems, Lahore): 1,360 employee
records, 650 requisitions, 23,409 applications, 2023–2025, as of
31 Dec 2025, synthetic data (seed 62). It demonstrates the method a
client would receive on their own HRIS/ATS extracts.

## Pipeline
`python src/run_all.py` runs, in order: generate_data (seeded SAMPLE
CSVs) → metrics (SQLite DB from sql/00_schema.sql, attrition,
managers, segments, flight risk, turnover cost, funnel, retention,
summary JSON + CSVs) → data_quality (24 rules as code) → charts
(4 PNG) → build_workbook (live-formula xlsx) → build_report (PDF) →
checks (independent verification; count recorded in the summary,
workbook/report rebuilt, checks re-run).

## Key outputs
- outputs/hr_summary_SAMPLE.json — headline numbers
- outputs/attrition_by_year_SAMPLE.csv,
  attrition_by_department_SAMPLE.csv, attrition_by_tenure_SAMPLE.csv,
  attrition_by_manager_SAMPLE.csv, attrition_by_segment_SAMPLE.csv,
  leavers_by_reason_SAMPLE.csv, flight_risk_segments_SAMPLE.csv,
  flight_risk_employees_SAMPLE.csv, turnover_cost_SAMPLE.csv,
  hiring_funnel_SAMPLE.csv, funnel_by_department_SAMPLE.csv,
  funnel_by_channel_SAMPLE.csv, time_to_fill_SAMPLE.csv,
  retention_curve_SAMPLE.csv, cohort_retention_SAMPLE.csv,
  monthly_headcount_SAMPLE.csv, data_quality_SAMPLE.csv
- outputs/hr_workbook_SAMPLE.xlsx — Dashboard (live formulas),
  Departments, Tenure, Managers, Segments, Flight risk, Turnover
  cost, Funnel (live conversion formulas), Funnel by channel,
  Time to fill, Retention, Monthly, Data quality, Notes & definitions
- outputs/hr_report_SAMPLE.pdf + 4 chart PNGs (department attrition,
  monthly joiners/leavers/headcount, hiring funnel, retention curve)

## Definitions
See docs/method.md (attrition, regretted, flight-risk points,
turnover-cost assumptions, funnel, Kaplan–Meier retention) and
docs/data_dictionary.md (every raw column). Package tiers:
PACKAGE-NOTE.md. Data provenance: data/README.md.

## Honesty
SAMPLE synthetic data, fictional company, planted patterns stated in
README.md. Never real client work. Flight-risk score is a heuristic,
not a prediction; turnover cost uses stated assumptions.
