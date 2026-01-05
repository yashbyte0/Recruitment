"""
Recommendations API Endpoints
"""
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any

from app.database import get_db
from app.crud.deployment import deployment_recommendation_crud, deployment_request_crud
from app.services.recommendation_engine import RecommendationEngine
from app.services.llm_service import get_llm_service
from app.schemas.deployment import DeploymentRecommendationResponse, DeploymentRecommendationListResponse
from app.models.candidate import Candidate
from app.models.deployment import DeploymentRequest

router = APIRouter()


@router.post("/generate/{request_id}", response_model=list[DeploymentRecommendationResponse])
def generate_recommendations(
    request_id: str,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    Generate AI-powered recommendations for a deployment request.

    This analyzes all available candidates and scores them based on:
    1. Experience by Field (25%) - Field-specific experience matching
    2. Rank (20%) - Appropriate rank for position
    3. Field Rotation (15%) - Prefer different field from last posting
    4. Age (15%) - Auto-calculated from DOB, age appropriateness for field type
    5. Medical Fitness (15%) - Must meet field requirements
    6. Posting History (5%) - Avoid same location 3+ times
    7. Course Requirements (5%) - Required course completions
    """
    # Check if deployment request exists
    deployment_request = deployment_request_crud.get(db, request_id)
    if not deployment_request:
        raise HTTPException(status_code=404, detail="Deployment request not found")

    # Delete existing recommendations
    deployment_recommendation_crud.delete_by_request(db, request_id)

    # Generate new recommendations
    engine = RecommendationEngine(db)
    recommendations = engine.generate_recommendations(request_id, limit)

    # Return with candidate details
    result = []
    for rec in recommendations:
        # Get candidate details
        candidate = db.query(Candidate).filter(Candidate.id == rec.candidate_id).first()

        rec_response = DeploymentRecommendationResponse(
            id=rec.id,
            deployment_request_id=rec.deployment_request_id,
            candidate_id=rec.candidate_id,
            match_score=float(rec.match_score),
            match_reasons=rec.match_reasons,
            created_at=rec.created_at,
            candidate={
                "id": candidate.id,
                "name": candidate.name,
                "rank": candidate.rank.value,
                "experience_years": candidate.experience_years,
                "age": candidate.age,
                "current_status": candidate.current_status.value
            } if candidate else None
        )
        result.append(rec_response)

    return result


@router.get("/request/{request_id}", response_model=DeploymentRecommendationListResponse)
def get_recommendations(
    request_id: str,
    db: Session = Depends(get_db)
):
    """Get existing recommendations for a deployment request"""
    # Check if deployment request exists
    deployment_request = deployment_request_crud.get(db, request_id)
    if not deployment_request:
        raise HTTPException(status_code=404, detail="Deployment request not found")

    recommendations = deployment_recommendation_crud.get_by_request(db, request_id)

    # Add candidate details
    result = []
    for rec in recommendations:
        candidate = db.query(Candidate).filter(Candidate.id == rec.candidate_id).first()

        rec_response = DeploymentRecommendationResponse(
            id=rec.id,
            deployment_request_id=rec.deployment_request_id,
            candidate_id=rec.candidate_id,
            match_score=float(rec.match_score),
            match_reasons=rec.match_reasons,
            created_at=rec.created_at,
            candidate={
                "id": candidate.id,
                "name": candidate.name,
                "rank": candidate.rank.value,
                "experience_years": candidate.experience_years,
                "age": candidate.age,
                "current_status": candidate.current_status.value
            } if candidate else None
        )
        result.append(rec_response)

    return DeploymentRecommendationListResponse(
        deployment_request_id=request_id,
        recommendations=result,
        total=len(result)
    )


@router.post("/generate-with-llm/{request_id}", response_model=dict)
def generate_recommendations_with_llm(
    request_id: str,
    limit: int = 20,
    use_llm: bool = True,
    db: Session = Depends(get_db)
):
    """
    Generate AI-powered recommendations with LLM explanations.

    This endpoint:
    1. Calculates data-driven scores using the algorithm
    2. Passes top candidates to GPT-OSS for explanations
    3. Returns both scores and LLM explanations

    Scoring factors:
    1. Experience by Field (25%) - Field-specific experience matching
    2. Rank (20%) - Appropriate rank for position
    3. Field Rotation (15%) - Prefer different field from last posting
    4. Age (15%) - Auto-calculated from DOB
    5. Medical Fitness (15%) - Must meet field requirements
    6. Posting History (5%) - Avoid same location 3+ times
    7. Course Requirements (5%) - Required course completions
    """
    # Check if deployment request exists
    deployment_request = deployment_request_crud.get(db, request_id)
    if not deployment_request:
        raise HTTPException(status_code=404, detail="Deployment request not found")

    # Delete existing recommendations
    deployment_recommendation_crud.delete_by_request(db, request_id)

    # Generate new recommendations with LLM
    engine = RecommendationEngine(db)
    result = engine.generate_recommendations_with_llm(request_id, limit, use_llm)

    return result


@router.get("/{request_id}/beneficial-areas", response_model=dict)
def get_beneficial_areas_analysis(
    request_id: str,
    include_tie_breaking: bool = True,
    db: Session = Depends(get_db)
):
    """
    Get LLM-based beneficial areas analysis for deployment recommendations.

    This endpoint provides critical thinking analysis of:
    1. Score trade-offs between candidates
    2. Breakdown of how each factor contributes to the score
    3. Which candidate is better for specific scenarios
    4. Analysis of how weight configuration affects rankings
    5. Tie-breaking recommendations when candidates have equal scores (optional)

    Example: If Candidate A has higher experience but lower courses,
    and Candidate B has lower experience but higher courses,
    the LLM explains the trade-offs for different scenarios.
    """
    # Check if deployment request exists
    deployment_request = db.query(DeploymentRequest).filter(
        DeploymentRequest.id == request_id
    ).first()
    if not deployment_request:
        raise HTTPException(status_code=404, detail="Deployment request not found")

    # Get existing recommendations for this deployment request
    recommendations = deployment_recommendation_crud.get_by_request(db, request_id)

    if not recommendations:
        raise HTTPException(
            status_code=404,
            detail="No recommendations found. Please generate recommendations first."
        )

    # Extract provided criteria for this deployment request
    provided_criteria = {
        k: v for k, v in {
            "location_name": deployment_request.location_name,
            "field_type": deployment_request.field_type.value if deployment_request.field_type else None,
            "required_rank": deployment_request.required_rank,
            "min_experience_years": deployment_request.min_experience_years,
            "max_age": deployment_request.max_age,
            "physical_requirement_level": deployment_request.physical_requirement_level.value if deployment_request.physical_requirement_level else None,
            "required_courses": deployment_request.required_courses,
            "urgency_level": deployment_request.urgency_level.value if deployment_request.urgency_level else None,
        }.items() if v is not None and k != 'request_name'
    }

    # Build deployment request dict for LLM
    request_dict = {
        "location_name": deployment_request.location_name,
        "field_type": deployment_request.field_type.value if hasattr(deployment_request.field_type, 'value') else str(deployment_request.field_type) if deployment_request.field_type else None,
        "min_experience_years": deployment_request.min_experience_years,
        "required_rank": deployment_request.required_rank or [],
        "physical_requirement_level": deployment_request.physical_requirement_level.value if hasattr(deployment_request.physical_requirement_level, 'value') else str(deployment_request.physical_requirement_level) if deployment_request.physical_requirement_level else None,
        "max_age": deployment_request.max_age,
        "required_courses": deployment_request.required_courses or []
    }

    # Build scored candidates list from recommendations
    scored_candidates = []
    for rec in recommendations[:10]:  # Top 10 candidates
        candidate = db.query(Candidate).filter(Candidate.id == rec.candidate_id).first()
        if candidate and rec.match_reasons:
            # Ensure match_reasons has the structure needed
            scored_candidates.append(rec.match_reasons)

    # Get weight config if available
    weight_config = deployment_request.weight_config

    # Call LLM service for beneficial areas analysis
    llm_service = get_llm_service()
    result = llm_service.generate_beneficial_areas_analysis(
        request_dict,
        scored_candidates,
        weight_config
    )

    # Add tie-breaking analysis if requested
    if include_tie_breaking and scored_candidates:
        # Find candidates with the same max score
        max_score = max(c.get("total_score", 0) for c in scored_candidates)
        tied_candidates = [c for c in scored_candidates if c.get("total_score", 0) == max_score]

        # Need full candidate data for tie-breaking
        tied_candidates_with_data = []
        for tied_data in tied_candidates:
            candidate_summary = tied_data.get("candidate_summary", {})
            candidate = db.query(Candidate).filter(
                Candidate.name == candidate_summary.get("name", "")
            ).first()
            if candidate:
                tied_candidates_with_data.append({
                    "id": str(candidate.id),
                    "name": candidate.name,
                    "rank": candidate.rank.value,
                    "experience_years": candidate.experience_years,
                    "experience_by_field": candidate.experience_by_field or {},
                    "age": candidate.age,
                    "medical_fitness_status": candidate.medical_fitness_status or {},
                    "last_posting_field": candidate.last_posting_field.value if candidate.last_posting_field else None,
                    "course_completions": candidate.course_completions or [],
                })

        if len(tied_candidates_with_data) > 1:
            tie_break_result = llm_service.generate_tie_breaking_analysis(
                request_dict,
                tied_candidates_with_data,
                primary_criteria=list(provided_criteria.keys())
            )
            result["tie_breaking"] = tie_break_result

    return result
