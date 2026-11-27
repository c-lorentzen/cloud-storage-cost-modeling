-- Honors Independent Study Project - College Algebra
-- Purpose: Create a dedicated database user and assign permissions.

-- Create a local user (replace YOUR_PASSWORD before execution)
CREATE USER IF NOT EXISTS 'cloud_storage_user'@'localhost'
IDENTIFIED BY 'YOUR_PASSWORD';

-- Grant permissions exclusively to the project database
GRANT SELECT, INSERT, UPDATE, DELETE
ON cloud_storage_cost_db.*
TO 'cloud_storage_user'@'localhost';

-- Verify the assigned permissions
SHOW GRANTS FOR 'cloud_storage_user'@'localhost';







