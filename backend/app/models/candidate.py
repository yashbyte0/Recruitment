"""
Candidate SQLAlchemy Model
"""
from sqlalchemy import Column, String, Integer, ARRAY, JSON, DateTime, Date, func
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import relationship
import uuid

from app.database import Base
from app.models.enums import (
    ArmyRankEnum, CandidateStatusEnum, FieldTypeEnum
)


class Candidate(Base):
    """Candidate model"""

    __tablename__ = "candidates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    date_of_birth = Column(Date, nullable=True)  # NEW: DOB for auto-calculating age
    age = Column(Integer, nullable=True)  # Computed from date_of_birth
    rank = Column(ENUM(ArmyRankEnum, name="army_rank", create_type=True), nullable=False)
    experience_years = Column(Integer, nullable=False, default=0)
    experience_by_field = Column(JSON, nullable=False, default=lambda: {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0})  # NEW
    current_status = Column(
        ENUM(CandidateStatusEnum, name="candidate_status", create_type=True),
        nullable=False,
        default=CandidateStatusEnum.AVAILABLE
    )
    medical_fitness_status = Column(JSON, nullable=False, default=lambda: {"overall": "FIT"})
    preferred_fields = Column(
        ARRAY(ENUM(FieldTypeEnum, name="field_type", create_type=True)),
        nullable=False,
        default=list
    )
    medical_contraindications = Column(
        ARRAY(ENUM(FieldTypeEnum, name="field_type", create_type=True)),
        nullable=False,
        default=list
    )
    last_posting_field = Column(ENUM(FieldTypeEnum, name="field_type", create_type=True), nullable=True)  # NEW
    last_posting_date = Column(Date, nullable=True)  # NEW
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    course_completions = relationship("CourseCompletion", back_populates="candidate", cascade="all, delete-orphan")
    postings = relationship("Posting", back_populates="candidate", cascade="all, delete-orphan")
    recommendations = relationship("DeploymentRecommendation", back_populates="candidate", cascade="all, delete-orphan")
