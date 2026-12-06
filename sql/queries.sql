
-- AFRICA FOODWATCH
-- SQL ANALYTICS

-- QUERY 1: Total recorded crop production by country

SELECT
    country,
    SUM(production_total) AS total_production,
    SUM(records) AS total_records
FROM country_crop_year
GROUP BY country
ORDER BY total_production DESC;


-- QUERY 2: Compare crop yields

SELECT
    product,
    AVG(yield_mean) AS average_yield,
    COUNT(DISTINCT harvest_year) AS years_covered
FROM country_crop_year
WHERE yield_mean IS NOT NULL
GROUP BY product
HAVING COUNT(DISTINCT harvest_year) >= 5
ORDER BY average_yield DESC;


-- QUERY 3: Identify regions with low average yields

SELECT
    country,
    admin_1,
    product,
    AVG(yield_mean) AS average_yield,
    COUNT(DISTINCT harvest_year) AS years_observed
FROM region_crop_year
WHERE yield_mean IS NOT NULL
GROUP BY country, admin_1, product
HAVING COUNT(DISTINCT harvest_year) >= 4
ORDER BY average_yield ASC;


-- QUERY 4: JOIN regional trends with vulnerability screening

SELECT
    t.country,
    t.admin_1,
    t.product,
    t.yield_trend_slope_per_year,
    t.yield_change_percent,
    p.yield_cv,
    p.screening_priority_score
FROM regional_yield_trends AS t
INNER JOIN agricultural_screening_priorities AS p
    ON t.country = p.country
    AND t.admin_1 = p.admin_1
    AND t.product = p.product
ORDER BY p.screening_priority_score DESC
LIMIT 50;


-- QUERY 5: Rank vulnerable agricultural regions by country

SELECT
    country,
    admin_1,
    product,
    screening_priority_score,
    RANK() OVER (
        PARTITION BY country
        ORDER BY screening_priority_score DESC
    ) AS priority_rank
FROM agricultural_screening_priorities
ORDER BY country, priority_rank;
