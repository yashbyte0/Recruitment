"""
SQLAlchemy Models
"""
from app.models.candidate import Candidate
from app.models.course import Course, CourseCompletion
from app.models.posting import Posting
from app.models.deployment import DeploymentRequest, DeploymentRecommendation

__all__ = [
    "Candidate",
    "Course",
    "CourseCompletion",
    "Posting",
    "DeploymentRequest",
    "DeploymentRecommendation",
]
