-- P62 HR Attrition & Workforce Analytics (SAMPLE) — schema.
-- RaviSoft Systems, Lahore (fictional). Period 2023-2025, as of 2025-12-31.
-- Empty CSV fields load as NULL (exit fields for active employees).
DROP VIEW IF EXISTS employee_spells;
DROP TABLE IF EXISTS applications;
DROP TABLE IF EXISTS requisitions;
DROP TABLE IF EXISTS employees;

CREATE TABLE employees (
    employee_id TEXT PRIMARY KEY,
    department TEXT NOT NULL,
    level TEXT NOT NULL,
    salary_band TEXT NOT NULL,
    monthly_salary_pkr INTEGER NOT NULL,
    manager_id TEXT NOT NULL,
    location TEXT NOT NULL,
    work_mode TEXT NOT NULL,
    hire_date TEXT NOT NULL,
    exit_date TEXT,
    exit_type TEXT,
    exit_reason TEXT,
    regretted TEXT,
    performance_rating INTEGER NOT NULL,
    overtime_hours_month INTEGER NOT NULL,
    commute_km INTEGER NOT NULL,
    months_since_promotion INTEGER NOT NULL
);

CREATE TABLE requisitions (
    requisition_id TEXT PRIMARY KEY,
    department TEXT NOT NULL,
    opened_date TEXT NOT NULL,
    filled_date TEXT,
    status TEXT NOT NULL,
    time_to_fill_days INTEGER
);

CREATE TABLE applications (
    application_id TEXT PRIMARY KEY,
    requisition_id TEXT NOT NULL REFERENCES requisitions(requisition_id),
    department TEXT NOT NULL,
    channel TEXT NOT NULL,
    applied_date TEXT NOT NULL,
    stage_reached TEXT NOT NULL,
    screen_date TEXT,
    interview_date TEXT,
    offer_date TEXT,
    joined_date TEXT
);

-- One row per employee with tenure helpers. Headcount at a date D:
-- hire_date <= D AND (exit_date IS NULL OR exit_date > D).
CREATE VIEW employee_spells AS
SELECT
    *,
    COALESCE(exit_date, '2025-12-31') AS spell_end,
    (julianday(COALESCE(exit_date, '2025-12-31')) - julianday(hire_date))
        / 365.25 AS tenure_years,
    CASE
        WHEN (julianday(COALESCE(exit_date, '2025-12-31'))
              - julianday(hire_date)) / 365.25 < 1 THEN '<1 year'
        WHEN (julianday(COALESCE(exit_date, '2025-12-31'))
              - julianday(hire_date)) / 365.25 < 2 THEN '1-2 years'
        WHEN (julianday(COALESCE(exit_date, '2025-12-31'))
              - julianday(hire_date)) / 365.25 < 4 THEN '2-4 years'
        WHEN (julianday(COALESCE(exit_date, '2025-12-31'))
              - julianday(hire_date)) / 365.25 < 6 THEN '4-6 years'
        ELSE '6+ years'
    END AS tenure_band_at_end
FROM employees;
