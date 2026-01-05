"""
Deployment Request Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from uuid import UUID

from app.models.enums import (
    FieldTypeEnum, PhysicalRequirementLevelEnum,
    UrgencyLevelEnum, DeploymentStatusEnum
)
from app.schemas import TimestampedSchema
from app.schemas.weight_config import WeightConfig


class DeploymentRequestBase(BaseModel):
    """Base deployment request schema with all fields optional except request_name"""
    # Only required field
    request_name: str = Field(..., min_length=1, max_length=255)

    # All other fields are optional for LLM-based flexible scoring
    location_name: Optional[str] = Field(None, min_length=1, max_length=255)
    field_type: Optional[FieldTypeEnum] = None
    required_rank: Optional[List[str]] = Field(default_factory=list)
    min_experience_years: Optional[int] = Field(None, ge=0)
    max_age: Optional[int] = Field(None, ge=18, le=60)
    physical_requirement_level: Optional[PhysicalRequirementLevelEnum] = None
    required_courses: Optional[List[UUID]] = Field(default_factory=list)
    urgency_level: Optional[UrgencyLevelEnum] = None
    requested_by: Optional[str] = None
    weight_config: Optional[WeightConfig] = None
    required_by: Optional[date] = None


class DeploymentRequestCreate(DeploymentRequestBase):
    """Schema for creating a deployment request"""
    pass


class DeploymentRequestUpdate(BaseModel):
    """Schema for updating a deployment request"""
    request_name: Optional[str] = Field(None, min_length=1, max_length=255)
    location_name: Optional[str] = Field(None, min_length=1, max_length=255)
    field_type: Optional[FieldTypeEnum] = None
    required_rank: Optional[List[str]] = None
    min_experience_years: Optional[int] = Field(None, ge=0)
    max_age: Optional[int] = Field(None, ge=18, le=60)
    physical_requirement_level: Optional[PhysicalRequirementLevelEnum] = None
    required_courses: Optional[List[UUID]] = None
    urgency_level: Optional[UrgencyLevelEnum] = None
    status: Optional[DeploymentStatusEnum] = None
    requested_by: Optional[str] = None
    weight_config: Optional[WeightConfig] = None
    required_by: Optional[date] = None


class DeploymentRequestResponse(DeploymentRequestBase, TimestampedSchema):
    """Schema for deployment request response"""
    id: UUID
    status: DeploymentStatusEnum
    weight_config: Optional[WeightConfig] = None
    required_by: Optional[date] = None

    model_config = ConfigDict(from_attributes=True)


class DeploymentRecommendationBase(BaseModel):
    """Base deployment recommendation schema"""
    deployment_request_id: UUID
    candidate_id: UUID
    match_score: float = Field(..., ge=0, le=100)
    match_reasons: dict = Field(default_factory=dict)


class DeploymentRecommendationResponse(DeploymentRecommendationBase):
    """Schema for deployment recommendation response"""
    id: UUID
    created_at: datetime

    # Include candidate details for convenience
    candidate: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)


class DeploymentRecommendationListResponse(BaseModel):
    """Schema for recommendation list response"""
    deployment_request_id: UUID
    recommendations: List[DeploymentRecommendationResponse]
    total: int
