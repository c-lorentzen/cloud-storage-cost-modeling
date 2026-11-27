-- Honors Independent Study Project - College Algebra
-- Purpose: Compare Cloudflare R2 pricing parameters horizontally.

USE cloud_storage_cost_db;

-- Transform pricing columns into individual parameter rows
WITH pricing_parameters AS (

    SELECT 1 AS display_order,
           'Storage rate ($/GB-month)' AS parameter,
           storage_class,
           FORMAT(storage_rate_per_gb_month, 3) AS pricing_value
    FROM storage_pricing

    UNION ALL

    SELECT 2, 'Class A ($/million requests)',
           storage_class, FORMAT(class_a_rate_per_million, 2)
    FROM storage_pricing

    UNION ALL

    SELECT 3, 'Class B ($/million requests)',
           storage_class, FORMAT(class_b_rate_per_million, 2)
    FROM storage_pricing

    UNION ALL

    SELECT 4, 'Retrieval rate ($/GB)',
           storage_class, FORMAT(retrieval_rate_per_gb, 3)
    FROM storage_pricing

    UNION ALL

    SELECT 5, 'Egress rate ($/GB)',
           storage_class, FORMAT(egress_rate_per_gb, 3)
    FROM storage_pricing

    UNION ALL

    SELECT 6, 'Free storage (GB-month)',
           storage_class, FORMAT(free_storage_gb_month, 0)
    FROM storage_pricing

    UNION ALL

    SELECT 7, 'Free Class A requests',
           storage_class, FORMAT(free_class_a_requests, 0)
    FROM storage_pricing

    UNION ALL

    SELECT 8, 'Free Class B requests',
           storage_class, FORMAT(free_class_b_requests, 0)
    FROM storage_pricing

    UNION ALL

    SELECT 9, 'Minimum storage days',
           storage_class, FORMAT(min_storage_days, 0)
    FROM storage_pricing
)

-- Display storage classes as separate columns
SELECT
    parameter AS 'Pricing Parameter',

    MAX(CASE
        WHEN storage_class = 'Standard'
        THEN pricing_value
    END) AS 'Standard',

    MAX(CASE
        WHEN storage_class = 'Infrequent Access'
        THEN pricing_value
    END) AS 'Infrequent Access'

FROM pricing_parameters
GROUP BY display_order, parameter
ORDER BY display_order;