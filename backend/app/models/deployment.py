"""
Deployment Request and Recommendation SQLAlchemy Models
"""
from sqlalchemy import Column, String, Integer, DateTime, Numeric, JSON, ARRAY, ForeignKey, Date, func
from sqlalchemy.dialects.postgresql import UUID, ENUM, JSONB
from sqlalchemy.orm import relationship
import uuid

from app.database import Base
from app.models.enums import (
    FieldTypeEnum, PhysicalRequirementLevelEnum,
    UrgencyLevelEnum, DeploymentStatusEnum
)


class DeploymentRequest(Base):
    """DeploymentRequest model for new posting requests

    All fields are optional except request_name to support LLM-based
    flexible scoring with partial criteria.
    """

    __tablename__ = "deployment_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Only required field
    request_name = Column(String(255), nullable=False)

    # All other fields are optional for LLM-based flexible scoring
    location_name = Column(String(255), nullable=True)
    field_type = Column(ENUM(FieldTypeEnum, name="field_type", create_type=True), nullable=True)

    # Required ranks as JSON array (optional)
    required_rank = Column(JSONB, nullable=True, default=None)

    # Experience and age requirements (optional)
    min_experience_years = Column(Integer, nullable=True, default=None)
    max_age = Column(Integer, nullable=True)

    # Physical requirement level (optional)
    physical_requirement_level = Column(
        ENUM(PhysicalRequirementLevelEnum, name="physical_requirement_level", create_type=True),
        nullable=True
    )

    # Required courses as UUID array (optional)
    required_courses = Column(ARRAY(UUID), nullable=True, default=None)

    # Urgency level (optional)
    urgency_level = Column(
        ENUM(UrgencyLevelEnum, name="urgency_level", create_type=True),
        nullable=True
    )

    # Internal status field (required, not user-facing)
    status = Column(
        ENUM(DeploymentStatusEnum, name="deployment_status", create_type=True),
        nullable=False,
        default=DeploymentStatusEnum.PENDING
    )

    # Requester information (optional)
    requested_by = Column(String(255), nullable=True)

    # Custom weight configuration for this deployment request (optional)
    weight_config = Column(JSONB, nullable=True)

    # Date by which deployment is needed (optional)
    required_by = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    recommendations = relationship("DeploymentRecommendation", back_populates="deployment_request", cascade="all, delete-orphan")


class DeploymentRecommendation(Base):
    """DeploymentRecommendation model for system suggestions"""

    __tablename__ = "deployment_recommendations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deployment_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("deployment_requests.id", ondelete="CASCADE"),
        nullable=False
    )
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)

    match_score = Column(Numeric(5, 2), nullable=False)  # 0.00 to 100.00

    # Detailed match reasons as JSON
    match_reasons = Column(JSON, nullable=False, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    deployment_request = relationship("DeploymentRequest", back_populates="recommendations")
    candidate = relationship("Candidate", back_populates="recommendations")
