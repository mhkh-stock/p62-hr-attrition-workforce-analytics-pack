-- P62 hiring funnel, time-to-fill and retention cohorts (SAMPLE).
-- Funnel stage counts are cumulative reach: an application counted at
-- Offer also passed Screen and Interview (stage dates prove it).

-- 1) Overall funnel 2023-2025.
SELECT COUNT(*) AS applications,
       SUM(screen_date IS NOT NULL) AS reached_screen,
       SUM(interview_date IS NOT NULL) AS reached_interview,
       SUM(offer_date IS NOT NULL) AS reached_offer,
       SUM(joined_date IS NOT NULL) AS joined
FROM applications;

-- 2) Funnel by channel.
SELECT channel, COUNT(*) AS applications,
       SUM(screen_date IS NOT NULL) AS reached_screen,
       SUM(interview_date IS NOT NULL) AS reached_interview,
       SUM(offer_date IS NOT NULL) AS reached_offer,
       SUM(joined_date IS NOT NULL) AS joined
FROM applications
GROUP BY channel
ORDER BY applications DESC;

-- 3) Funnel by department.
SELECT department, COUNT(*) AS applications,
       SUM(screen_date IS NOT NULL) AS reached_screen,
       SUM(interview_date IS NOT NULL) AS reached_interview,
       SUM(offer_date IS NOT NULL) AS reached_offer,
       SUM(joined_date IS NOT NULL) AS joined
FROM applications
GROUP BY department
ORDER BY applications DESC;

-- 4) Time-to-fill on filled requisitions, by department.
SELECT department, COUNT(*) AS filled_requisitions,
       CAST(ROUND(AVG(time_to_fill_days), 1) AS REAL) AS mean_days,
       MIN(time_to_fill_days) AS min_days,
       MAX(time_to_fill_days) AS max_days
FROM requisitions
WHERE status = 'Filled'
GROUP BY department
ORDER BY mean_days DESC;

-- 5) Requisition status mix.
SELECT status, COUNT(*) AS requisitions
FROM requisitions GROUP BY status ORDER BY requisitions DESC;

-- 6) Hire-cohort retention milestones (hires 2023-2025 only, the
--    pre-2023 opening workforce is left-truncated and excluded).
--    Retained at N months = exit_date is NULL or exit is after
--    hire_date + N months. Cohorts without full follow-up to the
--    milestone are still shown with their denominator — read the
--    Kaplan-Meier curve in outputs for the censoring-safe view.
SELECT substr(hire_date, 1, 4) AS hire_cohort, COUNT(*) AS hires,
       SUM(exit_date IS NULL
           OR julianday(exit_date) - julianday(hire_date) > 182)
           AS retained_6m,
       SUM(exit_date IS NULL
           OR julianday(exit_date) - julianday(hire_date) > 365)
           AS retained_12m,
       SUM(exit_date IS NULL
           OR julianday(exit_date) - julianday(hire_date) > 730)
           AS retained_24m
FROM employees
WHERE hire_date >= '2023-01-01'
GROUP BY hire_cohort
ORDER BY hire_cohort;
