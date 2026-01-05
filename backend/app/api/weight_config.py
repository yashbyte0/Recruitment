"""
Weight Configuration API Endpoints
Provides weight templates and criteria information for recommendation scoring
"""
from fastapi import APIRouter, HTTPException

from app.services.weight_templates import get_all_templates, get_template_by_id, get_criteria_info
from app.schemas.weight_config import WeightConfigResponse, WeightTemplate

router = APIRouter(prefix="/weight-config", tags=["weight-config"])


@router.get("", response_model=WeightConfigResponse)
def get_weight_configuration():
    """
    Get all weight templates and criteria information

    Returns a list of predefined weight templates and information about
    all scoring criteria that can be used for candidate recommendations.
    """
    return WeightConfigResponse(
        templates=get_all_templates(),
        criteria_info=get_criteria_info()
    )


@router.get("/templates", response_model=list[WeightTemplate])
def get_weight_templates():
    """
    Get all available weight templates

    Returns a list of all predefined weight templates that can be used
    as starting points for custom weight configurations.
    """
    return get_all_templates()


@router.get("/templates/{template_id}", response_model=WeightTemplate)
def get_weight_template(template_id: str):
    """
    Get a specific weight template by ID

    Retrieves a single weight template with its predefined configuration.
    Common template IDs include:
    - standard: Standard Balanced weights
    - high_altitude_priority: Emphasizes medical and experience for high altitude
    - emergency: Prioritizes rank and medical fitness for urgent deployments
    - training: Focuses on field rotation and course completion
    - experience_focused: Heavily prioritizes field-specific experience
    - medical_critical: For roles with high physical demands
    """
    template = get_template_by_id(template_id)
    if not template:
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
    return template


@router.get("/criteria", response_model=dict)
def get_criteria_information():
    """
    Get information about all scoring criteria

    Returns detailed information about each scoring factor including:
    - ID and name
    - Description of what the criterion measures
    - Default weight value
    - Valid weight range
    """
    return get_criteria_info()
