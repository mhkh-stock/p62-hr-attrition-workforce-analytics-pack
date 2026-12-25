-- P62 managers, segments and turnover cost (SAMPLE), headline year 2025.
-- Replacement-cost factors (share of annual salary): L1/L2 0.50,
-- L3/L4 0.75, L5 1.00, L6 1.50 — stated assumptions, see method doc.

-- 1) Manager teams 2025 (rate needs average HC, computed in metrics
--    from these counts — small teams are noisy, see method doc).
SELECT manager_id, department,
       SUM(CASE WHEN hire_date <= '2024-12-31'
                 AND (exit_date IS NULL OR exit_date > '2024-12-31')
                THEN 1 ELSE 0 END) AS start_hc,
       SUM(CASE WHEN hire_date <= '2025-12-31'
                 AND (exit_date IS NULL OR exit_date > '2025-12-31')
                THEN 1 ELSE 0 END) AS end_hc,
       SUM(CASE WHEN substr(exit_date, 1, 4) = '2025'
                THEN 1 ELSE 0 END) AS leavers_2025,
       SUM(CASE WHEN substr(exit_date, 1, 4) = '2025'
                 AND regretted = 'Yes' THEN 1 ELSE 0 END)
           AS regretted_2025
FROM employees
GROUP BY manager_id, department
ORDER BY leavers_2025 DESC;

-- 2) Segment leavers 2025: performance, overtime, promotion lag.
SELECT performance_rating, COUNT(*) AS leavers_2025
FROM employees WHERE substr(exit_date, 1, 4) = '2025'
GROUP BY performance_rating ORDER BY performance_rating;

SELECT CASE WHEN overtime_hours_month >= 15 THEN '15+ h'
            WHEN overtime_hours_month >= 10 THEN '10-14 h'
            ELSE '<10 h' END AS overtime_band,
       COUNT(*) AS leavers_2025
FROM employees WHERE substr(exit_date, 1, 4) = '2025'
GROUP BY overtime_band;

SELECT CASE WHEN months_since_promotion >= 30 THEN '30+ months'
            WHEN months_since_promotion >= 18 THEN '18-29 months'
            ELSE '<18 months' END AS promotion_lag_band,
       COUNT(*) AS leavers_2025
FROM employees WHERE substr(exit_date, 1, 4) = '2025'
GROUP BY promotion_lag_band;

-- 3) Turnover cost 2025 by department under the stated assumptions.
SELECT department,
       COUNT(*) AS leavers_2025,
       SUM(CASE WHEN regretted = 'Yes' THEN 1 ELSE 0 END)
           AS regretted_2025,
       CAST(ROUND(SUM(12 * monthly_salary_pkr *
           CASE level WHEN 'L1' THEN 0.50 WHEN 'L2' THEN 0.50
                      WHEN 'L3' THEN 0.75 WHEN 'L4' THEN 0.75
                      WHEN 'L5' THEN 1.00 ELSE 1.50 END)) AS INTEGER)
           AS turnover_cost_pkr,
       CAST(ROUND(SUM(CASE WHEN regretted = 'Yes'
                           THEN 12 * monthly_salary_pkr *
           CASE level WHEN 'L1' THEN 0.50 WHEN 'L2' THEN 0.50
                      WHEN 'L3' THEN 0.75 WHEN 'L4' THEN 0.75
                      WHEN 'L5' THEN 1.00 ELSE 1.50 END
                           ELSE 0 END)) AS INTEGER)
           AS regretted_cost_pkr
FROM employees
WHERE substr(exit_date, 1, 4) = '2025'
GROUP BY department
ORDER BY turnover_cost_pkr DESC;

-- 4) Active headcount and monthly payroll at as-of, by department.
SELECT department, COUNT(*) AS active_hc,
       SUM(monthly_salary_pkr) AS monthly_payroll_pkr
FROM employees
WHERE exit_date IS NULL
GROUP BY department
ORDER BY active_hc DESC;
