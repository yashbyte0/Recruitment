-- Rollback Migration 004: Restore Deployment Request Field Constraints

-- First, update NULL values with defaults for existing records
UPDATE deployment_requests
SET location_name = 'Unspecified'
WHERE location_name IS NULL;

UPDATE deployment_requests
SET field_type = 'PEACE'
WHERE field_type IS NULL;

UPDATE deployment_requests
SET required_rank = '[]'::jsonb
WHERE required_rank IS NULL;

UPDATE deployment_requests
SET min_experience_years = 0
WHERE min_experience_years IS NULL;

UPDATE deployment_requests
SET physical_requirement_level = 'MEDIUM'
WHERE physical_requirement_level IS NULL;

UPDATE deployment_requests
SET urgency_level = 'MEDIUM'
WHERE urgency_level IS NULL;

UPDATE deployment_requests
SET required_courses = ARRAY[]::UUID[]
WHERE required_courses IS NULL;

-- Now restore NOT NULL constraints
ALTER TABLE deployment_requests
  ALTER COLUMN location_name SET NOT NULL,
  ALTER COLUMN field_type SET NOT NULL,
  ALTER COLUMN required_rank SET NOT NULL,
  ALTER COLUMN min_experience_years SET NOT NULL,
  ALTER COLUMN physical_requirement_level SET NOT NULL,
  ALTER COLUMN required_courses SET NOT NULL,
  ALTER COLUMN urgency_level SET NOT NULL;
