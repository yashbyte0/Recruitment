"""
Pydantic Schemas
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class BaseSchema(BaseModel):
    """Base schema with common fields"""

    class Config:
        from_attributes = True


class TimestampedSchema(BaseSchema):
    """Schema with timestamp fields"""

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
