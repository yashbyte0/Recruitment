"""
Location Slot Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime, date
from uuid import UUID

from app.models.enums import FieldTypeEnum, UrgencyLevelEnum
from app.schemas import TimestampedSchema


class LocationSlotBase(BaseModel):
    """Base location slot schema"""
    location_name: str = Field(..., min_length=1, max_length=255)
    field_type: FieldTypeEnum
    slots_available: int = Field(default=1, ge=1)
    rank_required: List[str] = Field(default_factory=list)
    priority: UrgencyLevelEnum = UrgencyLevelEnum.MEDIUM
    valid_from: date
    valid_until: Optional[date] = None
    is_active: bool = True
    notes: Optional[str] = None


class LocationSlotCreate(LocationSlotBase):
    """Schema for creating a location slot"""
    pass


class LocationSlotUpdate(BaseModel):
    """Schema for updating a location slot"""
    location_name: Optional[str] = Field(None, min_length=1, max_length=255)
    field_type: Optional[FieldTypeEnum] = None
    slots_available: Optional[int] = Field(None, ge=1)
    rank_required: Optional[List[str]] = None
    priority: Optional[UrgencyLevelEnum] = None
    valid_from: Optional[date] = None
    valid_until: Optional[date] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class LocationSlotResponse(LocationSlotBase, TimestampedSchema):
    """Schema for location slot response"""
    id: UUID

    model_config = ConfigDict(from_attributes=True)


class LocationSlotSummary(BaseModel):
    """Summary schema for location slot information"""
    location_name: str
    field_type: str
    total_slots: int
    available_slots: int
    required_ranks: List[str]


class LocationDemandAnalysis(BaseModel):
    """Schema for historical demand analysis"""
    location_name: str
    field_type: str
    avg_posting_duration_months: float
    total_postings: int
    rank_distribution: dict[str, int]
    demand_trend: str  # "increasing", "stable", "decreasing"
