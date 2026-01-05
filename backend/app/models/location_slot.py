"""
Location Slot SQLAlchemy Model
Tracks available deployment slots at different locations
"""
from sqlalchemy import Column, String, Integer, Date, Boolean, Text, DateTime, func
from sqlalchemy.dialects.postgresql import UUID, ENUM, JSONB
from sqlalchemy.orm import relationship
import uuid

from app.database import Base
from app.models.enums import FieldTypeEnum, UrgencyLevelEnum


class LocationSlot(Base):
    """
    LocationSlot model for tracking available deployment positions

    Tracks current and future slot availability at different locations
    with rank requirements and validity periods.
    """

    __tablename__ = "location_slots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    location_name = Column(String(255), nullable=False)
    field_type = Column(
        ENUM(FieldTypeEnum, name="field_type", create_type=True),
        nullable=False
    )

    # Number of positions available
    slots_available = Column(Integer, nullable=False, default=1)

    # Required ranks as JSON array: ["MAJOR", "CAPTAIN", "LIEUTENANT"]
    rank_required = Column(JSONB, nullable=False, default=list)

    # Priority level for this slot
    priority = Column(
        ENUM(UrgencyLevelEnum, name="urgency_level", create_type=True),
        nullable=False,
        default=UrgencyLevelEnum.MEDIUM
    )

    # Validity period
    valid_from = Column(Date, nullable=False)
    valid_until = Column(Date, nullable=True)

    # Status
    is_active = Column(Boolean, nullable=False, default=True)
    notes = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
