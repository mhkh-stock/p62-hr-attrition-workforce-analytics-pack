-- P62 attrition headlines (SAMPLE). Rate = leavers in year /
-- average headcount ((headcount 31 Dec prior year + 31 Dec year)/2).

-- 1) Overall by year: start HC, end HC, joiners, leavers, rate %.
SELECT y.year,
       (SELECT COUNT(*) FROM employees
         WHERE hire_date <= (y.year - 1) || '-12-31'
           AND (exit_date IS NULL OR exit_date > (y.year - 1) || '-12-31'))
           AS start_hc,
       (SELECT COUNT(*) FROM employees
         WHERE hire_date <= y.year || '-12-31'
           AND (exit_date IS NULL OR exit_date > y.year || '-12-31'))
           AS end_hc,
       (SELECT COUNT(*) FROM employees
         WHERE substr(hire_date, 1, 4) = CAST(y.year AS TEXT)) AS joiners,
       (SELECT COUNT(*) FROM employees
         WHERE substr(exit_date, 1, 4) = CAST(y.year AS TEXT)) AS leavers,
       ROUND(100.0 *
         (SELECT COUNT(*) FROM employees
           WHERE substr(exit_date, 1, 4) = CAST(y.year AS TEXT)) /
         (((SELECT COUNT(*) FROM employees
             WHERE hire_date <= (y.year - 1) || '-12-31'
               AND (exit_date IS NULL
                    OR exit_date > (y.year - 1) || '-12-31'))
           +
           (SELECT COUNT(*) FROM employees
             WHERE hire_date <= y.year || '-12-31'
               AND (exit_date IS NULL OR exit_date > y.year || '-12-31')))
          / 2.0), 2) AS attrition_rate_pct
FROM (SELECT 2023 AS year UNION SELECT 2024 UNION SELECT 2025) y
ORDER BY y.year;

-- 2) 2025 by department (same definition, per department).
SELECT d.department,
       (SELECT COUNT(*) FROM employees e WHERE e.department = d.department
          AND e.hire_date <= '2024-12-31'
          AND (e.exit_date IS NULL OR e.exit_date > '2024-12-31'))
           AS start_hc,
       (SELECT COUNT(*) FROM employees e WHERE e.department = d.department
          AND e.hire_date <= '2025-12-31'
          AND (e.exit_date IS NULL OR e.exit_date > '2025-12-31'))
           AS end_hc,
       (SELECT COUNT(*) FROM employees e WHERE e.department = d.department
          AND substr(e.exit_date, 1, 4) = '2025') AS leavers_2025,
       (SELECT COUNT(*) FROM employees e WHERE e.department = d.department
          AND substr(e.exit_date, 1, 4) = '2025'
          AND e.regretted = 'Yes') AS regretted_2025
FROM (SELECT DISTINCT department FROM employees) d
ORDER BY leavers_2025 DESC;

-- 3) 2025 leavers by tenure band at exit, and exit type / reason.
SELECT tenure_band_at_end, COUNT(*) AS leavers_2025
FROM employee_spells
WHERE substr(exit_date, 1, 4) = '2025'
GROUP BY tenure_band_at_end;

SELECT exit_type, regretted, COUNT(*) AS leavers_2025
FROM employees
WHERE substr(exit_date, 1, 4) = '2025'
GROUP BY exit_type, regretted
ORDER BY leavers_2025 DESC;

SELECT exit_reason, COUNT(*) AS leavers_2025
FROM employees
WHERE substr(exit_date, 1, 4) = '2025'
GROUP BY exit_reason
ORDER BY leavers_2025 DESC;
