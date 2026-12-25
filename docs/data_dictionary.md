# P62 Data Dictionary (SAMPLE)

All data is synthetic for the fictional RaviSoft Systems, Lahore
(seed 62). No real employee, applicant or company is described.

## data/raw/employees_SAMPLE.csv (1,360 rows)
| Column | Meaning |
|---|---|
| employee_id | E0001-style label, ordered by hire date |
| department | Engineering, Product, Sales, Customer Support, Operations, Finance, People & Culture, Marketing |
| level | L1 (junior) to L6 (executive) |
| salary_band | Band label for the level, e.g. `L3 (180-270k)` PKR/month |
| monthly_salary_pkr | Snapshot salary at exit/as-of, inside the band |
| manager_id | M-XXX-NN label; each manager sits in one department |
| location | Lahore, Karachi, Islamabad or Remote |
| work_mode | Remote, Hybrid or On-site |
| hire_date | Start date (2018–2025; opening workforce pre-2023) |
| exit_date | Blank if still active at 31 Dec 2025 |
| exit_type | Voluntary, Involuntary, End of contract, Retirement (blank if active) |
| exit_reason | Career growth, Better pay, Workload, Manager, Relocation / commute, Personal, Performance, Contract ended, Retirement (blank if active) |
| regretted | Yes/No for leavers (voluntary only can be Yes); blank if active |
| performance_rating | Latest rating 1–5 (snapshot) |
| overtime_hours_month | Typical overtime hours/month (snapshot) |
| commute_km | One-way commute distance |
| months_since_promotion | Months since last promotion or hire, at exit/as-of |

## data/raw/requisitions_SAMPLE.csv (650 rows)
| Column | Meaning |
|---|---|
| requisition_id | R0001-style label; one filled position each |
| department | Hiring department |
| opened_date | Requisition opened |
| filled_date | Joining date of the hire; blank if Open/Cancelled |
| status | Filled (600), Open (28), Cancelled (22) |
| time_to_fill_days | filled − opened, filled requisitions only |

## data/raw/applications_SAMPLE.csv (23,409 rows)
| Column | Meaning |
|---|---|
| application_id | A00001-style label |
| requisition_id | Requisition applied to |
| department | Matches the requisition's department |
| channel | Referral, LinkedIn, Job board, Agency, Direct |
| applied_date | Application date |
| stage_reached | Furthest stage: Applied, Screen, Interview, Offer, Joined |
| screen_date / interview_date / offer_date / joined_date | Stage dates, present exactly up to stage_reached, in order |

## Key outputs
- `outputs/hr_summary_SAMPLE.json` — every headline number.
- Attrition CSVs share columns: start_hc, end_hc, avg_hc, leavers,
  regretted_leavers, voluntary_leavers, attrition_rate_pct,
  regretted_rate_pct (2025 unless the file says otherwise).
- `flight_risk_employees_SAMPLE.csv` — one row per active employee:
  score, band and the exact reasons that produced the score.
- `retention_curve_SAMPLE.csv` — month, at_risk, exits, survival_pct
  (Kaplan–Meier, hires from Jan 2023).
- `data_quality_SAMPLE.csv` — rule, passed, detail for every
  data-quality rule run over the raw files.
