-- Migration 001 Rollback: Remove Candidate Enhancement Fields
-- Description: Rollback script to remove the enhancement columns

-- Remove columns in reverse order of addition
ALTER TABLE candidates DROP COLUMN IF EXISTS last_posting_date;
ALTER TABLE candidates DROP COLUMN IF EXISTS last_posting_field;
ALTER TABLE candidates DROP COLUMN IF EXISTS experience_by_field;
ALTER TABLE candidates DROP COLUMN IF EXISTS date_of_birth;
