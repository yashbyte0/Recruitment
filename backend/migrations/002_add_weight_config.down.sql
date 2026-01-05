-- Rollback Migration: Remove weight_config column from deployment_requests
-- Description: Removes custom weight configuration feature
-- Date: 2025-01-XX

-- Drop the index
DROP INDEX IF EXISTS idx_deployment_requests_weight_config;

-- Remove weight_config column
ALTER TABLE deployment_requests
DROP COLUMN IF EXISTS weight_config;
