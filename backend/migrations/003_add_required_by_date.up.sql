-- Migration: Add required_by date to deployment_requests
-- Description: Allows specifying when deployment is needed for date-based availability
-- Date: 2025-01-26

-- Add required_by column to deployment_requests table
ALTER TABLE deployment_requests
ADD COLUMN IF NOT EXISTS required_by DATE;

-- Add index for date-based queries
CREATE INDEX IF NOT EXISTS idx_deployment_requests_required_by
ON deployment_requests(required_by);

-- Add comment for documentation
COMMENT ON COLUMN deployment_requests.required_by IS 'Date by which deployment is needed. Used to determine candidate availability based on posting end dates. Correlates with urgency (far date = less urgent, urgent = immediate).';
