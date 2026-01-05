-- Rollback Migration: Remove required_by date from deployment_requests
-- Description: Removes date-based availability feature
-- Date: 2025-01-26

-- Drop the index
DROP INDEX IF EXISTS idx_deployment_requests_required_by;

-- Remove required_by column
ALTER TABLE deployment_requests
DROP COLUMN IF EXISTS required_by;
