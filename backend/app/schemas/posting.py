"""
Posting Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime, date
from uuid import UUID

from app.models.enums import FieldTypeEnum
from app.schemas import TimestampedSchema


class PostingBase(BaseModel):
    """Base posting schema"""
    location_name: str = Field(..., min_length=1, max_length=255)
    field_type: FieldTypeEnum
    start_date: date
    end_date: Optional[date] = None
    is_active: bool = True


class PostingCreate(PostingBase):
    """Schema for creating a posting"""
    candidate_id: UUID


class PostingUpdate(BaseModel):
    """Schema for updating a posting"""
    location_name: Optional[str] = Field(None, min_length=1, max_length=255)
    field_type: Optional[FieldTypeEnum] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None


class PostingResponse(PostingBase):
    """Schema for posting response"""
    id: UUID
    candidate_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PostingHistoryResponse(BaseModel):
    """Schema for candidate posting history"""
    candidate_id: UUID
    candidate_name: str
    postings: list[PostingResponse]
    total_postings: int
