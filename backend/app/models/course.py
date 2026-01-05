"""
Course and CourseCompletion SQLAlchemy Models
"""
from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, Date, Numeric, ForeignKey, func, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.database import Base


class Course(Base):
    """Course model for reference data"""

    __tablename__ = "courses"

    course_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    course_name = Column(String(255), nullable=False, unique=True)
    course_duration = Column(Integer, nullable=False)  # in days
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    completions = relationship("CourseCompletion", back_populates="course", cascade="all, delete-orphan")


class CourseCompletion(Base):
    """CourseCompletion model tracking courses completed by candidates"""

    __tablename__ = "course_completions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.course_id", ondelete="CASCADE"), nullable=False)
    completion_date = Column(Date, nullable=False)
    grade_achieved = Column(String(50), nullable=True)
    completion_percentage = Column(Numeric(5, 2), nullable=False)  # 0.00 to 100.00
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    candidate = relationship("Candidate", back_populates="course_completions")
    course = relationship("Course", back_populates="completions")

    __table_args__ = (
        UniqueConstraint('candidate_id', 'course_id', 'completion_date', name='uq_candidate_course_date'),
    )
