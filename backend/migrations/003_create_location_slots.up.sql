-- Migration: Create location_slots table
-- Description: Tracks available deployment slots at different locations
-- Date: 2025-01-26

-- Create location_slots table
CREATE TABLE IF NOT EXISTS location_slots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    location_name VARCHAR(255) NOT NULL,
    field_type VARCHAR(50) NOT NULL,
    slots_available INTEGER NOT NULL DEFAULT 1,
    rank_required JSONB DEFAULT '[]'::jsonb,
    priority VARCHAR(20) DEFAULT 'MEDIUM',
    valid_from DATE NOT NULL,
    valid_until DATE,
    is_active BOOLEAN DEFAULT TRUE,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_location_slots_location
ON location_slots(location_name);

CREATE INDEX IF NOT EXISTS idx_location_slots_field_type
ON location_slots(field_type);

CREATE INDEX IF NOT EXISTS idx_location_slots_active_valid
ON location_slots(is_active, valid_until)
WHERE is_active = TRUE;

-- Create a composite index for location + field type queries
CREATE INDEX IF NOT EXISTS idx_location_slots_location_field
ON location_slots(location_name, field_type, is_active)
WHERE is_active = TRUE;

-- Add comments
COMMENT ON TABLE location_slots IS 'Tracks available deployment slots at different locations with rank requirements and validity periods';

COMMENT ON COLUMN location_slots.location_name IS 'Name of the location where deployment is needed';

COMMENT ON COLUMN location_slots.field_type IS 'Type of field (HIGH_ALTITUDE, ON_FIELD, PEACE)';

COMMENT ON COLUMN location_slots.slots_available IS 'Number of positions available at this location';

COMMENT ON COLUMN location_slots.rank_required IS 'JSON array of required ranks for this slot';

COMMENT ON COLUMN location_slots.priority IS 'Urgency level for this slot requirement (LOW, MEDIUM, HIGH, CRITICAL)';

COMMENT ON COLUMN location_slots.valid_from IS 'Start date when this slot becomes available';

COMMENT ON COLUMN location_slots.valid_until IS 'End date for slot availability (NULL = ongoing)';

COMMENT ON COLUMN location_slots.is_active IS 'Whether this slot entry is currently active';

COMMENT ON COLUMN location_slots.notes IS 'Additional notes about this slot requirement';
