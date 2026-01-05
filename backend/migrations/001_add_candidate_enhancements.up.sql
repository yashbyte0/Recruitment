-- Migration 001: Add Candidate Enhancement Fields
-- Description: Add date_of_birth, experience_by_field, last_posting_field, last_posting_date
-- to candidates table for enhanced field tracking and automatic calculations

-- Add date_of_birth column for auto-calculating age
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS date_of_birth DATE;

-- Add experience_by_field column to track years in each field type
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS experience_by_field JSONB DEFAULT '{"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0}';

-- Add last_posting_field to track the field type of last posting
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS last_posting_field field_type;

-- Add last_posting_date to track when the last posting started
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS last_posting_date DATE;

-- Add comments for documentation
COMMENT ON COLUMN candidates.date_of_birth IS 'Candidate date of birth - age is auto-calculated from this';
COMMENT ON COLUMN candidates.experience_by_field IS 'JSONB storing years of experience in each field type (HIGH_ALTITUDE, ON_FIELD, PEACE) - calculated from posting records';
COMMENT ON COLUMN candidates.last_posting_field IS 'Field type of the most recent posting';
COMMENT ON COLUMN candidates.last_posting_date IS 'Start date of the most recent posting';
