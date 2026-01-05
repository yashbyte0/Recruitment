-- Rollback Migration: Drop location_slots table
-- Description: Removes location slot tracking feature
-- Date: 2025-01-26

-- Drop indexes
DROP INDEX IF EXISTS idx_location_slots_location;
DROP INDEX IF EXISTS idx_location_slots_field_type;
DROP INDEX IF EXISTS idx_location_slots_active_valid;
DROP INDEX IF EXISTS idx_location_slots_location_field;

-- Drop the table
DROP TABLE IF EXISTS location_slots;
