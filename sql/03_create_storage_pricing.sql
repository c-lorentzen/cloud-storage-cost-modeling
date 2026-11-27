-- Honors Independent Study Project - College Algebra
-- Purpose: Create the table for Cloudflare R2 pricing parameters.

USE cloud_storage_cost_db;

-- Create the storage pricing table
CREATE TABLE IF NOT EXISTS storage_pricing (

    -- Unique identifier for each storage class
    storage_class VARCHAR(30) PRIMARY KEY,

    -- Storage, operation, retrieval and egress rates
    storage_rate_per_gb_month DECIMAL(10,4) NOT NULL,
    class_a_rate_per_million DECIMAL(10,4) NOT NULL,
    class_b_rate_per_million DECIMAL(10,4) NOT NULL,
    retrieval_rate_per_gb DECIMAL(10,4) NOT NULL,
    egress_rate_per_gb DECIMAL(10,4) NOT NULL,

    -- Monthly free allowances
    free_storage_gb_month INT UNSIGNED NOT NULL,
    free_class_a_requests INT UNSIGNED NOT NULL,
    free_class_b_requests INT UNSIGNED NOT NULL,

    -- Minimum storage duration in days
    min_storage_days INT UNSIGNED NOT NULL,

    -- Prevent negative pricing values
    CONSTRAINT chk_pricing_rates CHECK (
        storage_rate_per_gb_month >= 0 AND
        class_a_rate_per_million >= 0 AND
        class_b_rate_per_million >= 0 AND
        retrieval_rate_per_gb >= 0 AND
        egress_rate_per_gb >= 0
    )
);



