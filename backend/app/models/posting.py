"""
Posting SQLAlchemy Model
"""
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import relationship
import uuid

from app.database import Base
from app.models.enums import FieldTypeEnum


class Posting(Base):
    """Posting model for deployment history"""

    __tablename__ = "postings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    location_name = Column(String(255), nullable=False)
    field_type = Column(ENUM(FieldTypeEnum, name="field_type", create_type=True), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)  # NULL if current deployment
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    candidate = relationship("Candidate", back_populates="postings")
