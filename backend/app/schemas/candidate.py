"""
Candidate Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime, date
from uuid import UUID

from app.models.enums import ArmyRankEnum, CandidateStatusEnum, FieldTypeEnum
from app.schemas import TimestampedSchema


class CandidateBase(BaseModel):
    """Base candidate schema"""
    name: str = Field(..., min_length=1, max_length=255)
    date_of_birth: Optional[date] = None  # DOB for auto-calculating age
    age: Optional[int] = Field(None, ge=18, le=60)  # Computed from date_of_birth
    rank: ArmyRankEnum
    experience_years: int = Field(default=0, ge=0)
    experience_by_field: dict = Field(default_factory=lambda: {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0})
    current_status: CandidateStatusEnum = CandidateStatusEnum.AVAILABLE
    medical_fitness_status: dict = Field(default_factory=lambda: {"overall": "FIT"})
    preferred_fields: List[FieldTypeEnum] = Field(default_factory=list)
    medical_contraindications: List[FieldTypeEnum] = Field(default_factory=list)
    last_posting_field: Optional[FieldTypeEnum] = None  # DB-calculated only
    last_posting_date: Optional[date] = None  # DB-calculated only


class CandidateCreate(BaseModel):
    """Schema for creating a candidate - last_posting fields excluded (DB-calculated)"""
    name: str = Field(..., min_length=1, max_length=255)
    date_of_birth: Optional[date] = None  # DOB for auto-calculating age
    age: Optional[int] = Field(None, ge=18, le=60)  # Computed from date_of_birth
    rank: ArmyRankEnum
    experience_years: int = Field(default=0, ge=0)
    experience_by_field: dict = Field(default_factory=lambda: {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0})
    current_status: CandidateStatusEnum = CandidateStatusEnum.AVAILABLE
    medical_fitness_status: dict = Field(default_factory=lambda: {"overall": "FIT"})
    preferred_fields: List[FieldTypeEnum] = Field(default_factory=list)
    medical_contraindications: List[FieldTypeEnum] = Field(default_factory=list)


class CandidateUpdate(BaseModel):
    """Schema for updating a candidate - last_posting fields excluded (DB-calculated)"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    date_of_birth: Optional[date] = None  # DOB for auto-calculating age
    age: Optional[int] = Field(None, ge=18, le=60)  # Will be recalculated if DOB changes
    rank: Optional[ArmyRankEnum] = None
    experience_years: Optional[int] = Field(None, ge=0)
    experience_by_field: Optional[dict] = None
    current_status: Optional[CandidateStatusEnum] = None
    medical_fitness_status: Optional[dict] = None
    preferred_fields: Optional[List[FieldTypeEnum]] = None
    medical_contraindications: Optional[List[FieldTypeEnum]] = None


class CandidateResponse(CandidateBase, TimestampedSchema):
    """Schema for candidate response"""
    id: UUID

    model_config = ConfigDict(from_attributes=True)


class CandidateListResponse(BaseModel):
    """Schema for candidate list response"""
    items: List[CandidateResponse]
    total: int
    skip: int
    limit: int
