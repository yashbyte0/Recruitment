"""
Application Configuration
"""
from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    """Application settings"""

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgrespassword@postgres:5432/candidate_deployment"

    # API
    API_V1_PREFIX: str = "/api"
    PROJECT_NAME: str = "Candidate Deployment System"

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3003", "http://localhost:3000", "http://192.168.3.115:3003"]

    # Pagination
    DEFAULT_PAGE_SIZE: int = 50
    MAX_PAGE_SIZE: int = 200

    # LLM Configuration
    LLM_ENDPOINT: str = "http://localhost:4001/generate"

    # Recommendation Engine Weights (Updated for new scoring)
    WEIGHT_EXPERIENCE_BY_FIELD: float = 0.25  # 25% - Field-specific experience
    WEIGHT_RANK: float = 0.20                  # 20% - Appropriate rank
    WEIGHT_FIELD_ROTATION: float = 0.15         # 15% - Prefer different field from last posting
    WEIGHT_AGE: float = 0.15                     # 15% - Auto-calculated from DOB
    WEIGHT_MEDICAL: float = 0.15                 # 15% - Physical requirements
    WEIGHT_POSTING_HISTORY: float = 0.05         # 5% - Avoid same location
    WEIGHT_COURSES: float = 0.05                  # 5% - Required course completions

    @property
    def WEIGHT_EXPERIENCE(self) -> float:
        """Legacy property for backward compatibility"""
        return self.WEIGHT_EXPERIENCE_BY_FIELD

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
