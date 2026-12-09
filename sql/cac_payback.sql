-- CAC Payback Period Calculation (PostgreSQL/DuckDB compatible)
-- Parameters: blended_cac, gross_margin_pct

WITH monthly_revenue AS (
    SELECT
        user_id,
        DATE_TRUNC('month', transaction_date)::date AS month,
        SUM(amount) AS monthly_amount
    FROM transactions
    GROUP BY user_id, DATE_TRUNC('month', transaction_date)
),
user_unit_economics AS (
    SELECT
        u.user_id,
        u.signup_date,
        u.acquisition_channel,
        u.plan,
        u.region,
        AVG(mr.monthly_amount) AS avg_monthly_revenue,
        45.00 AS blended_cac,  -- Replace with actual CAC per channel
        0.70 AS gross_margin   -- 70% gross margin
    FROM users u
    LEFT JOIN monthly_revenue mr ON u.user_id = mr.user_id
    GROUP BY u.user_id, u.signup_date, u.acquisition_channel, u.plan, u.region
),
payback_calc AS (
    SELECT
        user_id,
        signup_date,
        acquisition_channel,
        plan,
        region,
        avg_monthly_revenue,
        blended_cac,
        gross_margin,
        avg_monthly_revenue * gross_margin AS monthly_gross_profit,
        CASE
            WHEN avg_monthly_revenue * gross_margin > 0
            THEN blended_cac / (avg_monthly_revenue * gross_margin)
            ELSE NULL
        END AS payback_months
    FROM user_unit_economics
)
SELECT
    acquisition_channel,
    COUNT(*) AS users,
    ROUND(AVG(avg_monthly_revenue)::numeric, 2) AS avg_monthly_revenue,
    ROUND(AVG(monthly_gross_profit)::numeric, 2) AS avg_monthly_gross_profit,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY payback_months)::numeric, 1) AS median_payback_months,
    ROUND(100.0 * COUNT(CASE WHEN payback_months <= 12 THEN 1 END) / NULLIF(COUNT(*), 0), 1) AS pct_payback_12mo
FROM payback_calc
GROUP BY acquisition_channel
ORDER BY median_payback_months;