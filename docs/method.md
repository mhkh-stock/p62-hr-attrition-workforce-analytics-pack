# P62 Method (SAMPLE)

## Attrition
Attrition % = leavers in the year ÷ average headcount, where average
headcount = (headcount at 31 Dec of the prior year + headcount at
31 Dec of the year) ÷ 2. Headcount at a date D counts employees with
hire_date ≤ D and (no exit, or exit_date > D). The same formula is
applied per department, tenure band, manager and segment; for those
cuts, group membership for the two headcounts is evaluated on the two
dates (so tenure bands move as people age), and leavers are grouped
by membership at exit. People who join and leave inside the same
year appear in neither headcount — a known property of the
average-headcount convention, stated rather than hidden. An empty
group (average headcount 0) reports 0.00% with its headcounts printed
alongside, never a divide-by-zero. Small groups are noisy: a
one-person team losing its only member reads 200% — manager tables
must be read with team size, and the headline weakest-manager figure
requires ≥8 average reports.

## Regretted loss
Regretted = a voluntary exit the company wanted to prevent. In this
SAMPLE it is generated for voluntary leavers rated 4–5 (and some
rated 3); involuntary, contract-end and retirement exits are never
regretted. In a real engagement the definition is agreed with the
client (often manager-flagged at exit) before any number is trusted,
because the regretted rate is only as honest as that flag.

## Flight-risk score (heuristic triage)
Active employees only. Published points: tenure 6 months–2 years +2
(under 6 months, or 2–4 years, +1); overtime 15+ h/month +2
(10–14 h +1); months since promotion 30+ +2 (18–29 +1); commute
30+ km +2 (20–29 km +1); performance 4–5 with promotion lag 18m+ +2;
performance 1–2 +1; salary below 90% of band midpoint +2 (90–97% +1);
manager-team 2025 attrition 25%+ +2 (15–24% +1). Maximum 14 in
practice (15 if both performance rules could fire, which they
cannot). Bands: Low 0–2, Medium 3–5, High 6–7, Critical 8+. This is
a transparent rule-based heuristic for prioritising retention
conversations. It is **not** a fitted ML model, not a probability of
leaving, and not validated against future exits; thresholds are
conventions to agree with the client. Never use it for automated
action on an individual.

## Cost of turnover
Replacement cost per leaver = factor × annual salary, by level:
L1/L2 50%, L3/L4 75%, L5 100%, L6 150% — covering recruiting,
onboarding/ramp-up and lost productivity. These are **stated
planning assumptions, not measured costs**; in a real engagement
they are calibrated to the client's agency fees, time-to-productivity
and vacancy cover, then agreed before use. Sensitivity: ±25% on
every factor moves the total by ±25%. Salary is the snapshot at exit;
no notice-period, severance, accrued-leave or vacancy-revenue loss
beyond the factor is modelled.

## Hiring funnel and time-to-fill
Stage counts are cumulative reach: an application at Offer also
passed Screen and Interview (stage dates prove the order, and a
data-quality rule checks it on every row). Conversions are reported
from the previous stage and from Applied. Joined reconciles exactly
to hires in the period (one joined application per filled
requisition; each requisition is one filled position). Time-to-fill
= filled_date − opened_date on filled requisitions only; open
requisitions are excluded (their eventual fill time is censored, so
including them at current age would flatter the average) and
cancelled requisitions are reported separately.

## Retention curve
Kaplan–Meier survival by whole month since hire, on hires from
January 2023 only, censored at 31 Dec 2025. The pre-2023 opening
workforce is excluded because it is left-truncated (only survivors
to 2023 are observed; including them would overstate early-tenure
retention). Survival at month m is the estimate of still being
employed after m completed months. The cohort table
(`cohort_retention_SAMPLE.csv`) shows raw retained counts at
6/12/24 months per hire year; cohorts without full follow-up to a
milestone include still-active people in the retained count, so
read the KM curve for the censoring-safe comparison.

## What is not modelled
Absence and leave, engagement surveys, exit-interview text, internal
transfers/promotions history (promotion lag is a snapshot), pay
history, external market benchmarks, diversity cuts, and
notice-period behaviour. Each would change interpretation if
present; treatments must be agreed first in a real engagement.

## Verification
Headlines are recomputed by pandas, by the SQL in `sql/` against the
SQLite DB, and by an independent dict-loop in `src/checks.py`
(including every department/manager/segment/month/funnel row, every
active employee's risk score, and hand-computed variant inputs with
edge cases). Data-quality rules run as code over every raw row.
