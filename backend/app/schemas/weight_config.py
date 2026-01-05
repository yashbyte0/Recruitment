"""
Weight Configuration Schemas
Defines schemas for weight configuration in recommendation scoring
"""
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, Dict, Any


class WeightConfig(BaseModel):
    """Weight configuration for scoring factors"""
    experience_by_field: float = Field(default=0.25, ge=0, le=1)
    rank: float = Field(default=0.20, ge=0, le=1)
    field_rotation: float = Field(default=0.15, ge=0, le=1)
    age: float = Field(default=0.15, ge=0, le=1)
    medical: float = Field(default=0.15, ge=0, le=1)
    posting_history: float = Field(default=0.05, ge=0, le=1)
    courses: float = Field(default=0.05, ge=0, le=1)

    @field_validator('*')
    @classmethod
    def check_weights(cls, v: float) -> float:
        """Validate that weights are between 0 and 1"""
        if not (0 <= v <= 1):
            raise ValueError('Weights must be between 0 and 1')
        return v

    @model_validator(mode='after')
    def validate_total_weight(self) -> 'WeightConfig':
        """Optional: Warn if weights don't sum to 1.0 (but don't enforce)"""
        total = (
            self.experience_by_field + self.rank + self.field_rotation +
            self.age + self.medical + self.posting_history + self.courses
        )
        # Allow some floating point tolerance
        if abs(total - 1.0) > 0.01:
            # We don't raise an error, but note that weights will be normalized
            pass
        return self


class WeightTemplate(BaseModel):
    """Weight template with predefined configurations"""
    id: str
    name: str
    description: str
    weights: WeightConfig
    tags: list[str] = []


class WeightConfigResponse(BaseModel):
    """Response containing available templates and criteria info"""
    templates: list[WeightTemplate]
    criteria_info: Dict[str, Any]
