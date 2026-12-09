-- Simple LTV Calculation (PostgreSQL/DuckDB compatible)
-- Uses: avg_monthly_revenue * gross_margin / monthly_churn_rate

WITH monthly_revenue AS (
    SELECT
        user_id,
        DATE_TRUNC('month', transaction_date)::date AS month,
        SUM(amount) AS monthly_amount
    FROM transactions
    GROUP BY user_id, DATE_TRUNC('month', transaction_date)
),
user_metrics AS (
    SELECT
        u.user_id,
        u.signup_date,
        u.acquisition_channel,
        u.plan,
        u.region,
        AVG(mr.monthly_amount) AS avg_monthly_revenue,
        COUNT(DISTINCT mr.month) AS active_months,
        MAX(mr.month) - MIN(mr.month) AS lifespan_months
    FROM users u
    LEFT JOIN monthly_revenue mr ON u.user_id = mr.user_id
    GROUP BY u.user_id, u.signup_date, u.acquisition_channel, u.plan, u.region
),
ltv_calc AS (
    SELECT
        user_id,
        signup_date,
        acquisition_channel,
        plan,
        region,
        avg_monthly_revenue,
        active_months,
        COALESCE(lifespan_months, 1) AS lifespan_months,
        CASE
            WHEN COALESCE(lifespan_months, 1) > 0 THEN 1.0 / COALESCE(lifespan_months, 1)
            ELSE 0.5
        END AS monthly_churn_rate,
        0.70 AS gross_margin
    FROM user_metrics
)
SELECT
    user_id,
    signup_date,
    DATE_TRUNC('month', signup_date)::date AS cohort,
    acquisition_channel,
    plan,
    region,
    avg_monthly_revenue,
    monthly_churn_rate,
    gross_margin,
    CASE
        WHEN monthly_churn_rate > 0 THEN avg_monthly_revenue * gross_margin / monthly_churn_rate
        ELSE 0
    END AS predicted_ltv
FROM ltv_calc
ORDER BY predicted_ltv DESC;