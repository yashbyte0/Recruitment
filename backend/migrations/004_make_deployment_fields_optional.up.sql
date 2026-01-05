-- Migration 004: Make Deployment Request Fields Optional
-- This migration makes all deployment request fields nullable except request_name
-- to support flexible criteria with LLM-based scoring

-- Make all deployment request fields nullable except request_name
ALTER TABLE deployment_requests
  ALTER COLUMN location_name DROP NOT NULL,
  ALTER COLUMN field_type DROP NOT NULL,
  ALTER COLUMN min_experience_years DROP NOT NULL,
  ALTER COLUMN physical_requirement_level DROP NOT NULL,
  ALTER COLUMN urgency_level DROP NOT NULL;

-- For JSON and ARRAY columns, we need to handle defaults differently
-- First, update any existing records that might have empty arrays
-- Using text comparison for JSONB empty array check
UPDATE deployment_requests
SET required_rank = NULL
WHERE required_rank::text = '[]';

UPDATE deployment_requests
SET required_courses = NULL
WHERE required_courses IS NOT NULL AND array_length(required_courses, 1) IS NULL;

-- Now make the columns nullable
ALTER TABLE deployment_requests
  ALTER COLUMN required_rank DROP NOT NULL,
  ALTER COLUMN required_courses DROP NOT NULL;

-- Add comments to document the change
COMMENT ON COLUMN deployment_requests.location_name IS 'Optional location for deployment. If not specified, LLM-based scoring considers all locations.';
COMMENT ON COLUMN deployment_requests.field_type IS 'Optional field type. If not specified, LLM considers all field types.';
COMMENT ON COLUMN deployment_requests.required_rank IS 'Optional list of required ranks. If not specified, any rank is acceptable.';
COMMENT ON COLUMN deployment_requests.min_experience_years IS 'Optional minimum experience in years. If not specified, experience is considered but not filtered.';
COMMENT ON COLUMN deployment_requests.physical_requirement_level IS 'Optional physical requirement. If not specified, general fitness is considered.';
COMMENT ON COLUMN deployment_requests.urgency_level IS 'Optional urgency level. If not specified, treated as MEDIUM.';
COMMENT ON COLUMN deployment_requests.required_courses IS 'Optional list of required course IDs. If not specified, course diversity is considered.';
