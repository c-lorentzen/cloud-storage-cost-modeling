-- Honors Independent Study Project - College Algebra
-- Purpose: Analyze monthly costs, crossover points and cumulative costs.

USE cloud_storage_cost_db;


-- QUERY 1: Compare monthly costs between storage classes

SELECT
    bs.scenario_name AS 'Scenario',
    s.month_number AS 'Month',
    ROUND(s.storage_volume_gb, 2) AS 'Storage GB',
    ROUND(s.total_monthly_cost, 2) AS 'Standard',
    ROUND(ia.total_monthly_cost, 2) AS 'Infrequent Access',
    ROUND(
        s.total_monthly_cost - ia.total_monthly_cost, 2
    ) AS 'IA Savings'
FROM monthly_projections AS s

JOIN monthly_projections AS ia
    ON s.scenario_id = ia.scenario_id
    AND s.month_number = ia.month_number

JOIN business_scenarios AS bs
    ON s.scenario_id = bs.scenario_id

WHERE s.storage_class = 'Standard'
    AND ia.storage_class = 'Infrequent Access'

ORDER BY bs.retrieval_rate, s.month_number;


-- QUERY 2: Identify the first cheaper month for Infrequent Access

SELECT
    bs.scenario_name AS 'Scenario',

    MIN(
        CASE
            WHEN ia.total_monthly_cost < s.total_monthly_cost
            THEN s.month_number
        END
    ) AS 'First Cheaper Month'

FROM monthly_projections AS s

JOIN monthly_projections AS ia
    ON s.scenario_id = ia.scenario_id
    AND s.month_number = ia.month_number

JOIN business_scenarios AS bs
    ON s.scenario_id = bs.scenario_id

WHERE s.storage_class = 'Standard'
    AND ia.storage_class = 'Infrequent Access'

GROUP BY bs.scenario_id, bs.scenario_name
ORDER BY MIN(bs.retrieval_rate);


-- QUERY 3: Compare cumulative costs over the projection period

SELECT
    bs.scenario_name AS 'Scenario',

    ROUND(SUM(s.total_monthly_cost), 2)
        AS 'Standard Total',

    ROUND(SUM(ia.total_monthly_cost), 2)
        AS 'IA Total',

    ROUND(
        SUM(s.total_monthly_cost - ia.total_monthly_cost), 2
    ) AS 'IA Savings',

    CASE
        WHEN SUM(s.total_monthly_cost) < SUM(ia.total_monthly_cost)
            THEN 'Standard'
        WHEN SUM(ia.total_monthly_cost) < SUM(s.total_monthly_cost)
            THEN 'Infrequent Access'
        ELSE 'Equal Cost'
    END AS 'Cheaper Class'

FROM monthly_projections AS s

JOIN monthly_projections AS ia
    ON s.scenario_id = ia.scenario_id
    AND s.month_number = ia.month_number

JOIN business_scenarios AS bs
    ON s.scenario_id = bs.scenario_id

WHERE s.storage_class = 'Standard'
    AND ia.storage_class = 'Infrequent Access'
    AND s.month_number > 0

GROUP BY bs.scenario_id, bs.scenario_name
ORDER BY MIN(bs.retrieval_rate);