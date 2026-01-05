"""
Course Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime, date
from uuid import UUID
from decimal import Decimal

from app.schemas import TimestampedSchema


class CourseBase(BaseModel):
    """Base course schema"""
    course_name: str = Field(..., min_length=1, max_length=255)
    course_duration: int = Field(..., gt=0)  # in days
    description: Optional[str] = None
    is_active: bool = True


class CourseCreate(CourseBase):
    """Schema for creating a course"""
    pass


class CourseUpdate(BaseModel):
    """Schema for updating a course"""
    course_name: Optional[str] = Field(None, min_length=1, max_length=255)
    course_duration: Optional[int] = Field(None, gt=0)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CourseResponse(CourseBase, TimestampedSchema):
    """Schema for course response"""
    course_id: UUID

    model_config = ConfigDict(from_attributes=True)


class CourseCompletionBase(BaseModel):
    """Base course completion schema"""
    course_id: UUID
    completion_date: date
    grade_achieved: Optional[str] = None
    completion_percentage: Decimal = Field(..., ge=0, le=100)


class CourseCompletionCreate(CourseCompletionBase):
    """Schema for creating a course completion"""
    pass


class CourseCompletionUpdate(BaseModel):
    """Schema for updating a course completion"""
    grade_achieved: Optional[str] = None
    completion_percentage: Optional[Decimal] = Field(None, ge=0, le=100)


class CourseCompletionResponse(CourseCompletionBase):
    """Schema for course completion response"""
    id: UUID
    candidate_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CourseWithCompletionsResponse(CourseResponse):
    """Schema for course with completions"""
    completions: list[CourseCompletionResponse] = []
