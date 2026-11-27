-- Honors Independent Study Project - College Algebra
-- Purpose: Create the table for fictional business scenarios.

USE cloud_storage_cost_db;

-- Create the business scenarios table
CREATE TABLE IF NOT EXISTS business_scenarios (

    -- Unique identifier and name for each scenario
    scenario_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    scenario_name VARCHAR(50) NOT NULL UNIQUE,

    -- Data growth parameters
    initial_storage_gb DECIMAL(12,4) NOT NULL,
    monthly_growth_rate DECIMAL(8,6) NOT NULL,
    projection_months INT UNSIGNED NOT NULL,

    -- Monthly data access parameters
    retrieval_rate DECIMAL(8,6) NOT NULL,
    class_a_requests INT UNSIGNED NOT NULL,
    class_b_requests INT UNSIGNED NOT NULL,

    -- Validate data growth parameters
    CONSTRAINT chk_growth_parameters CHECK (
        initial_storage_gb > 0 AND
        monthly_growth_rate > 0 AND
        projection_months > 0
    ),

    -- Restrict retrieval rates to our modeled range
    CONSTRAINT chk_retrieval_rate CHECK (
        retrieval_rate BETWEEN 0 AND 1
    )
);



