-- Migration: Add weight_config column to deployment_requests
-- Description: Allows custom weight configuration per deployment request
-- Date: 2025-01-26

-- Add weight_config column to deployment_requests table
-- This stores custom scoring weights for each deployment request
ALTER TABLE deployment_requests
ADD COLUMN IF NOT EXISTS weight_config JSONB;

-- Add comment for documentation
COMMENT ON COLUMN deployment_requests.weight_config IS 'Custom weight configuration for candidate scoring. Contains keys: experience_by_field, rank, field_rotation, age, medical, posting_history, courses';

-- Create GIN index for faster JSON queries on weight_config
CREATE INDEX IF NOT EXISTS idx_deployment_requests_weight_config
ON deployment_requests
USING gin (weight_config jsonb_path_ops);
