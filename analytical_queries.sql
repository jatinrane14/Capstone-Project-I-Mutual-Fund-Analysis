
-- 1. Top 10 schemes by 3-year returns
SELECT
    f.scheme_name,
    f.category,
    p.return_3yr_pct,
    p.sharpe_ratio
FROM fact_performance p
JOIN dim_fund f ON p.fund_key = f.fund_key
WHERE p.return_3yr_pct IS NOT NULL
ORDER BY p.return_3yr_pct DESC
LIMIT 10;


-- 2. Average returns by fund category
SELECT
    f.category,
    ROUND(AVG(p.return_1yr_pct), 2) AS avg_1yr_return,
    ROUND(AVG(p.return_3yr_pct), 2) AS avg_3yr_return,
    ROUND(AVG(p.return_5yr_pct), 2) AS avg_5yr_return
FROM fact_performance p
JOIN dim_fund f ON p.fund_key = f.fund_key
GROUP BY f.category
ORDER BY avg_3yr_return DESC;


-- 3. Transaction count and amount by transaction type
SELECT
    transaction_type,
    COUNT(*) AS transaction_count,
    ROUND(SUM(amount_inr), 2) AS total_amount_inr,
    ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM fact_transactions
GROUP BY transaction_type
ORDER BY total_amount_inr DESC;


-- 4. Monthly SIP transaction trend
SELECT
    d.year,
    d.month,
    d.month_name,
    COUNT(*) AS sip_count,
    ROUND(SUM(t.amount_inr), 2) AS total_sip_amount
FROM fact_transactions t
JOIN dim_date d ON t.date_key = d.date_key
WHERE t.transaction_type = 'SIP'
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;


-- 5. Top 10 schemes by net transaction flow
SELECT
    f.scheme_name,
    ROUND(SUM(
        CASE
            WHEN t.transaction_type IN ('SIP', 'Lumpsum')
                THEN t.amount_inr
            WHEN t.transaction_type = 'Redemption'
                THEN -t.amount_inr
            ELSE 0
        END
    ), 2) AS net_flow_inr
FROM fact_transactions t
JOIN dim_fund f ON t.fund_key = f.fund_key
GROUP BY f.scheme_name
ORDER BY net_flow_inr DESC
LIMIT 10;


-- 6. Distribution of transactions by KYC status
SELECT
    kyc_status,
    COUNT(*) AS transaction_count,
    ROUND(
        COUNT(*) * 100.0 / (SELECT COUNT(*) FROM fact_transactions),
        2
    ) AS percentage
FROM fact_transactions
GROUP BY kyc_status
ORDER BY transaction_count DESC;


-- 7. Investor transaction distribution by city tier
SELECT
    city_tier,
    COUNT(*) AS transaction_count,
    ROUND(SUM(amount_inr), 2) AS total_investment_inr,
    ROUND(AVG(amount_inr), 2) AS avg_transaction_inr
FROM fact_transactions
GROUP BY city_tier
ORDER BY total_investment_inr DESC;


-- 8. Average transaction amount by age group and gender
SELECT
    age_group,
    gender,
    COUNT(*) AS transaction_count,
    ROUND(AVG(amount_inr), 2) AS average_transaction_inr
FROM fact_transactions
GROUP BY age_group, gender
ORDER BY age_group, gender;


-- 9. Latest available NAV for each scheme
WITH ranked_nav AS (
    SELECT
        f.scheme_name,
        n.nav,
        d.full_date,
        ROW_NUMBER() OVER (
            PARTITION BY n.fund_key
            ORDER BY d.full_date DESC
        ) AS rn
    FROM fact_nav n
    JOIN dim_fund f ON n.fund_key = f.fund_key
    JOIN dim_date d ON n.date_key = d.date_key
    WHERE n.is_imputed = 0
)
SELECT
    scheme_name,
    nav AS latest_nav,
    full_date AS nav_date
FROM ranked_nav
WHERE rn = 1
ORDER BY scheme_name;


-- 10. Scheme returns compared with benchmark
SELECT
    f.scheme_name,
    f.category,
    p.return_3yr_pct,
    p.benchmark_3yr_pct,
    ROUND(
        p.return_3yr_pct - p.benchmark_3yr_pct,
        2
    ) AS excess_return_pct
FROM fact_performance p
JOIN dim_fund f ON p.fund_key = f.fund_key
WHERE p.return_3yr_pct IS NOT NULL
  AND p.benchmark_3yr_pct IS NOT NULL
ORDER BY excess_return_pct DESC;
