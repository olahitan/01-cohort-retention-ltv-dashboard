-- Cohort Retention Calculation (PostgreSQL/DuckDB compatible)
-- Returns: cohort, period, cohort_size, active_users, retention_rate

WITH user_cohorts AS (
    SELECT
        user_id,
        DATE_TRUNC('month', signup_date)::date AS cohort_month
    FROM users
),
txn_periods AS (
    SELECT
        t.user_id,
        uc.cohort_month,
        (DATE_TRUNC('month', t.transaction_date) - uc.cohort_month) / INTERVAL '1 month' AS period
    FROM transactions t
    JOIN user_cohorts uc ON t.user_id = uc.user_id
    WHERE t.transaction_date >= uc.cohort_month
),
active_users AS (
    SELECT
        cohort_month,
        period,
        COUNT(DISTINCT user_id) AS active_users
    FROM txn_periods
    WHERE period BETWEEN 0 AND 12
    GROUP BY cohort_month, period
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT user_id) AS cohort_size
    FROM user_cohorts
    GROUP BY cohort_month
)
SELECT
    a.cohort_month AS cohort,
    a.period,
    c.cohort_size,
    a.active_users,
    CASE WHEN c.cohort_size > 0 THEN a.active_users::float / c.cohort_size ELSE 0 END AS retention_rate
FROM active_users a
JOIN cohort_sizes c ON a.cohort_month = c.cohort_month
ORDER BY a.cohort_month, a.period;