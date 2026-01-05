"""
Smart Recommendation Engine for Candidate Deployment
Implements priority-based matching algorithm with field rotation
"""
import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from datetime import date

from app.models.candidate import Candidate
from app.models.deployment import DeploymentRequest, DeploymentRecommendation
from app.models.posting import Posting
from app.models.course import CourseCompletion
from app.config import settings
from app.models.enums import (
    CandidateStatusEnum, FieldTypeEnum, PhysicalRequirementLevelEnum
)
from app.services.llm_service import get_llm_service

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """
    Smart recommendation engine for matching candidates to deployment requests
    based on validation rules with priority ordering
    """

    def __init__(self, db: Session, custom_weights: dict | None = None):
        """
        Initialize recommendation engine with optional custom weights.

        Args:
            db: Database session
            custom_weights: Optional dict with custom weight configuration.
                          If provided, overrides default weights from settings.
                          Expected keys: experience_by_field, rank, field_rotation,
                                        age, medical, posting_history, courses
        """
        self.db = db
        # Use custom weights if provided, otherwise use defaults from settings
        if custom_weights:
            self.weights = custom_weights
        else:
            self.weights = {
                'experience_by_field': settings.WEIGHT_EXPERIENCE_BY_FIELD,
                'rank': settings.WEIGHT_RANK,
                'field_rotation': settings.WEIGHT_FIELD_ROTATION,
                'age': settings.WEIGHT_AGE,
                'medical': settings.WEIGHT_MEDICAL,
                'posting_history': settings.WEIGHT_POSTING_HISTORY,
                'courses': settings.WEIGHT_COURSES,
            }

    def generate_recommendations(
        self,
        deployment_request_id: str,
        limit: int = 20
    ) -> List[DeploymentRecommendation]:
        """
        Generate candidate recommendations for a deployment request

        Uses custom weights from deployment request if available,
        otherwise uses default weights from settings.

        Priority Order:
        1. Experience by Field - Field-specific experience matching
        2. Rank
        3. Field Rotation - Prefer different field from last posting
        4. Age - Auto-calculated from DOB
        5. Medical Fitness
        6. Posting History - Avoid same location
        7. Course Requirements
        """

        # Get deployment request details
        deployment_request = self.db.query(DeploymentRequest).filter(
            DeploymentRequest.id == deployment_request_id
        ).first()
        if not deployment_request:
            raise ValueError(f"Deployment request {deployment_request_id} not found")

        # Use custom weights if available, otherwise use current weights
        custom_weights = deployment_request.weight_config if deployment_request.weight_config else None

        # If custom weights exist, create a new engine instance with those weights
        if custom_weights:
            # Convert weight_config to dict format expected by engine
            weight_dict = {
                'experience_by_field': custom_weights.get('experience_by_field', settings.WEIGHT_EXPERIENCE_BY_FIELD),
                'rank': custom_weights.get('rank', settings.WEIGHT_RANK),
                'field_rotation': custom_weights.get('field_rotation', settings.WEIGHT_FIELD_ROTATION),
                'age': custom_weights.get('age', settings.WEIGHT_AGE),
                'medical': custom_weights.get('medical', settings.WEIGHT_MEDICAL),
                'posting_history': custom_weights.get('posting_history', settings.WEIGHT_POSTING_HISTORY),
                'courses': custom_weights.get('courses', settings.WEIGHT_COURSES),
            }
            engine = RecommendationEngine(self.db, weight_dict)
        else:
            engine = self

        # Get available candidates
        candidates = engine._get_eligible_candidates(deployment_request)

        recommendations = []
        for candidate in candidates:
            match_score, match_reasons = engine._calculate_match_score(
                candidate, deployment_request
            )

            if match_score > 0:  # Only include candidates with positive match
                recommendation = DeploymentRecommendation(
                    deployment_request_id=deployment_request_id,
                    candidate_id=candidate.id,
                    match_score=round(match_score, 2),
                    match_reasons=match_reasons
                )
                self.db.add(recommendation)
                recommendations.append(recommendation)

        self.db.commit()

        # Sort by match score descending and return top N
        recommendations.sort(key=lambda x: x.match_score, reverse=True)
        return recommendations[:limit]

    def _get_eligible_candidates(
        self,
        request: DeploymentRequest
    ) -> List[Candidate]:
        """
        Get base set of eligible candidates.

        Includes:
        - Candidates with AVAILABLE status
        - Deployed candidates whose current posting ends before the required_by date
        """
        logger.info(f"[_get_eligible_candidates] START - required_by: {request.required_by}")

        from sqlalchemy import or_, and_
        from app.models.posting import Posting

        # Base query
        query = self.db.query(Candidate)

        # If required_by date is specified, include deployed candidates whose posting ends before that date
        if request.required_by:
            # Subquery to find deployed candidates with postings ending before required_by date
            deployed_available_ids = self.db.query(Posting.candidate_id).filter(
                Posting.is_active == True,
                Posting.end_date <= request.required_by
            ).distinct()

            query = query.filter(
                or_(
                    Candidate.current_status == CandidateStatusEnum.AVAILABLE,
                    and_(
                        Candidate.current_status == CandidateStatusEnum.DEPLOYED,
                        Candidate.id.in_(deployed_available_ids)
                    )
                )
            )
            logger.info(f"[_get_eligible_candidates] Including deployed candidates with postings ending before {request.required_by}")
        else:
            # No date specified, only AVAILABLE candidates
            query = query.filter(Candidate.current_status == CandidateStatusEnum.AVAILABLE)
            logger.info("[_get_eligible_candidates] Only AVAILABLE candidates (no required_by date)")

        candidates = query.all()
        logger.info(f"[_get_eligible_candidates] END - Found {len(candidates)} eligible candidates")
        return candidates

    def _has_sufficient_criteria(self, request: DeploymentRequest) -> bool:
        """
        Determine if request has sufficient criteria for algorithmic scoring.

        Critical fields: field_type, location_name
        If either is missing, use LLM scoring.
        """
        if not request.field_type or not request.location_name:
            return False
        return True

    def _generate_llm_recommendations(
        self,
        deployment_request: DeploymentRequest,
        deployment_request_id: str,
        limit: int
    ) -> List[DeploymentRecommendation]:
        """Generate recommendations using LLM-based scoring for partial criteria"""
        logger.info(f"[_generate_llm_recommendations] START - request_id: {deployment_request_id}, limit: {limit}")

        llm_service = get_llm_service()

        # Get eligible candidates
        candidates = self._get_eligible_candidates(deployment_request)
        logger.info(f"[_generate_llm_recommendations] Found {len(candidates)} candidates for LLM scoring")

        # Build candidate dicts for LLM
        candidate_dicts = []
        for candidate in candidates:
            candidate_dict = {
                "id": str(candidate.id),
                "name": candidate.name,
                "rank": candidate.rank.value,
                "experience_years": candidate.experience_years,
                "experience_by_field": candidate.experience_by_field or {},
                "age": candidate.age,
                "medical_fitness_status": candidate.medical_fitness_status or {},
                "last_posting_field": candidate.last_posting_field.value if candidate.last_posting_field else None,
                "current_status": candidate.current_status.value,
                "medical_contraindications": candidate.medical_contraindications or [],
            }
            candidate_dicts.append(candidate_dict)

        # Build request dict with provided criteria only
        request_dict = {
            "request_name": deployment_request.request_name,
            "location_name": deployment_request.location_name,
            "field_type": deployment_request.field_type.value if deployment_request.field_type else None,
            "required_rank": deployment_request.required_rank or [],
            "min_experience_years": deployment_request.min_experience_years,
            "max_age": deployment_request.max_age,
            "physical_requirement_level": deployment_request.physical_requirement_level.value if deployment_request.physical_requirement_level else None,
            "required_courses": [str(cid) for cid in (deployment_request.required_courses or [])],
            "urgency_level": deployment_request.urgency_level.value if deployment_request.urgency_level else None,
        }
        logger.info(f"[_generate_llm_recommendations] Request criteria: {request_dict}")

        # Get LLM scores
        llm_result = llm_service.generate_llm_scores(request_dict, candidate_dicts)
        logger.info(f"[_generate_llm_recommendations] LLM returned scores for {len(llm_result.get('scores', {}))} candidates")

        # Create recommendations from LLM scores
        recommendations = []
        for candidate_id, score in llm_result.get("scores", {}).items():
            explanation = llm_result.get("explanations", {}).get(candidate_id, "")
            recommendation = DeploymentRecommendation(
                deployment_request_id=deployment_request_id,
                candidate_id=candidate_id,
                match_score=score,
                match_reasons={
                    "scoring_method": "llm_based",
                    "total_score": score,
                    "explanation": explanation,
                    "provided_criteria": llm_result.get("provided_criteria", []),
                    "missing_criteria": llm_result.get("missing_criteria", []),
                }
            )
            self.db.add(recommendation)
            recommendations.append(recommendation)

        self.db.commit()

        # Sort and limit
        recommendations.sort(key=lambda x: x.match_score, reverse=True)
        result = recommendations[:limit]
        logger.info(f"[_generate_llm_recommendations] END - Returning {len(result)} recommendations")
        return result

    def _calculate_match_score(
        self,
        candidate: Candidate,
        request: DeploymentRequest
    ) -> tuple[float, Dict[str, Any]]:
        """
        Calculate match score for candidate against deployment request
        Returns: (total_score, detailed_reasons)
        """

        scores = {}
        reasons = {}

        # 1. EXPERIENCE BY FIELD SCORE (25% weight) - NEW
        exp_score, exp_details = self._score_experience_by_field(candidate, request)
        scores['experience_by_field'] = exp_score * self.weights['experience_by_field']
        reasons['experience_match'] = exp_details

        # 2. RANK SCORE (20% weight)
        rank_score, rank_details = self._score_rank(candidate, request)
        scores['rank'] = rank_score * self.weights['rank']
        reasons['rank_match'] = rank_details

        # 3. FIELD ROTATION SCORE (15% weight) - NEW
        rotation_score, rotation_details = self._score_field_rotation(candidate, request)
        scores['field_rotation'] = rotation_score * self.weights['field_rotation']
        reasons['field_rotation_match'] = rotation_details

        # 4. AGE SCORE (15% weight)
        age_score, age_details = self._score_age(candidate, request)
        scores['age'] = age_score * self.weights['age']
        reasons['age_match'] = age_details

        # 5. MEDICAL FITNESS SCORE (15% weight)
        medical_score, medical_details = self._score_medical_fitness(candidate, request)
        scores['medical'] = medical_score * self.weights['medical']
        reasons['medical_fitness_match'] = medical_details

        # 6. POSTING HISTORY SCORE (5% weight) - Reduced from 10%
        history_score, history_details = self._score_posting_history(candidate, request)
        scores['posting_history'] = history_score * self.weights['posting_history']
        reasons['posting_history_match'] = history_details

        # 7. COURSE COMPLETION SCORE (5% weight)
        course_score, course_details = self._score_course_completion(candidate, request)
        scores['courses'] = course_score * self.weights['courses']
        reasons['course_completion_match'] = course_details

        # Calculate total score
        total_score = sum(scores.values())

        # Build detailed reasons
        match_reasons = {
            "score_breakdown": {k: round(v, 2) for k, v in scores.items()},
            "total_score": round(total_score, 2),
            "details": reasons,
            "candidate_summary": {
                "name": candidate.name,
                "rank": candidate.rank.value,
                "experience_years": candidate.experience_years,
                "experience_by_field": candidate.experience_by_field or {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0},
                "age": candidate.age,
                "current_status": candidate.current_status.value,
                "last_posting_field": candidate.last_posting_field.value if candidate.last_posting_field else None
            }
        }

        return total_score, match_reasons

    def _score_experience_by_field(self, candidate: Candidate, request: DeploymentRequest) -> tuple[float, Dict]:
        """
        Score: Field-specific experience matching
        - Scores based on experience in the requested field type
        - Bonus for diverse field experience
        """
        min_required = request.min_experience_years or 0
        experience_by_field = candidate.experience_by_field or {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0}

        # Get experience in the requested field
        requested_field = request.field_type.value if hasattr(request.field_type, 'value') else str(request.field_type)
        field_experience = experience_by_field.get(requested_field, 0)

        # Calculate base score based on field-specific experience
        if field_experience >= min_required:
            base_score = 100.0
        elif (min_required - field_experience) <= 2:
            # Partial credit if within 2 years
            base_score = 50 + ((field_experience / min_required) * 50) if min_required > 0 else 100
        else:
            base_score = (field_experience / min_required) * 50 if min_required > 0 else 0

        # Bonus for diverse field experience (up to 10% extra)
        total_exp = sum(experience_by_field.values())
        diversity_bonus = 0
        if total_exp > 0:
            # Count how many fields have significant experience (>1 year)
            diverse_fields = sum(1 for exp in experience_by_field.values() if exp > 1)
            if diverse_fields >= 3:
                diversity_bonus = 10
            elif diverse_fields >= 2:
                diversity_bonus = 5

        final_score = min(base_score + diversity_bonus, 100.0)

        return final_score, {
            "score": round(final_score, 2),
            "field_experience": round(field_experience, 1),
            "required_experience": min_required,
            "experience_by_field": experience_by_field,
            "diversity_bonus": diversity_bonus,
            "meets_requirement": field_experience >= min_required
        }

    def _score_field_rotation(self, candidate: Candidate, request: DeploymentRequest) -> tuple[float, Dict]:
        """
        Score: Field rotation preference
        - After HIGH_ALTITUDE → prefer PEACE (100), ON_FIELD (80)
        - After ON_FIELD → prefer PEACE (100), HIGH_ALTITUDE (70)
        - After PEACE → prefer ON_FIELD (100), HIGH_ALTITUDE (90)
        - No last posting → neutral score (80)
        """
        last_posting_field = candidate.last_posting_field
        requested_field = request.field_type

        if not last_posting_field:
            return 80.0, {
                "score": 80,
                "note": "No previous posting field recorded",
                "last_posting_field": None
            }

        # Define rotation preferences
        # Higher score = better rotation preference
        rotation_preferences = {
            FieldTypeEnum.HIGH_ALTITUDE: {
                FieldTypeEnum.PEACE: 100,      # Best: Recovery from high altitude
                FieldTypeEnum.ON_FIELD: 80,    # Good: Medium difficulty
                FieldTypeEnum.HIGH_ALTITUDE: 40  # Poor: Same field again
            },
            FieldTypeEnum.ON_FIELD: {
                FieldTypeEnum.PEACE: 100,      # Best: Variety/rest
                FieldTypeEnum.HIGH_ALTITUDE: 70, # Acceptable: Harder posting
                FieldTypeEnum.ON_FIELD: 40     # Poor: Same field again
            },
            FieldTypeEnum.PEACE: {
                FieldTypeEnum.ON_FIELD: 100,   # Best: Back to active duty
                FieldTypeEnum.HIGH_ALTITUDE: 90, # Good: Challenging assignment
                FieldTypeEnum.PEACE: 40        # Poor: Same field again
            }
        }

        score = rotation_preferences.get(last_posting_field, {}).get(requested_field, 60)

        return score, {
            "score": score,
            "last_posting_field": last_posting_field.value if hasattr(last_posting_field, 'value') else str(last_posting_field),
            "requested_field": requested_field.value if hasattr(requested_field, 'value') else str(requested_field),
            "rotation_note": self._get_rotation_note(last_posting_field, requested_field)
        }

    def _get_rotation_note(self, last_field: FieldTypeEnum, requested_field: FieldTypeEnum) -> str:
        """Get a human-readable note about field rotation"""
        if last_field == requested_field:
            return "Candidate's last posting was in the same field type"

        rotation_map = {
            (FieldTypeEnum.HIGH_ALTITUDE, FieldTypeEnum.PEACE): "Good rotation: Recovery from high altitude to peace posting",
            (FieldTypeEnum.HIGH_ALTITUDE, FieldTypeEnum.ON_FIELD): "Acceptable rotation: High altitude to on-field posting",
            (FieldTypeEnum.ON_FIELD, FieldTypeEnum.PEACE): "Good rotation: Field to peace posting",
            (FieldTypeEnum.ON_FIELD, FieldTypeEnum.HIGH_ALTITUDE): "Acceptable rotation: Field to high altitude",
            (FieldTypeEnum.PEACE, FieldTypeEnum.ON_FIELD): "Good rotation: Peace to active field duty",
            (FieldTypeEnum.PEACE, FieldTypeEnum.HIGH_ALTITUDE): "Good rotation: Peace to challenging high altitude",
        }

        return rotation_map.get((last_field, requested_field), "Different field type from last posting")

    def _score_rank(self, candidate: Candidate, request: DeploymentRequest) -> tuple[float, Dict]:
        """
        Score: Rank matching
        - 100 if candidate rank is in required ranks
        - 50 if rank is close (one level difference)
        - 0 otherwise
        """
        required_ranks = request.required_rank or []

        if not required_ranks:
            return 100.0, {"score": 100, "note": "No specific rank requirement"}

        candidate_rank = candidate.rank.value

        if candidate_rank in required_ranks:
            return 100.0, {
                "score": 100,
                "candidate_rank": candidate_rank,
                "required_ranks": required_ranks,
                "meets_requirement": True
            }

        # Check if rank is close (one level difference in hierarchy)
        rank_order = [
            "SEPOY", "LANCE_NAIK", "NAIK", "HAVILDAR", "NAIB_SUBEDAR",
            "SUBEDAR", "SUBEDAR_MAJOR", "LIEUTENANT", "CAPTAIN", "MAJOR",
            "LIEUTENANT_COLONEL", "COLONEL", "BRIGADIER", "MAJOR_GENERAL",
            "LIEUTENANT_GENERAL", "GENERAL"
        ]

        try:
            candidate_idx = rank_order.index(candidate_rank)
            for req_rank in required_ranks:
                if req_rank in rank_order:
                    req_idx = rank_order.index(req_rank)
                    if abs(candidate_idx - req_idx) <= 1:
                        return 50.0, {
                            "score": 50,
                            "candidate_rank": candidate_rank,
                            "required_ranks": required_ranks,
                            "meets_requirement": False,
                            "note": "Rank is close to requirement"
                        }
        except ValueError:
            pass

        return 0.0, {
            "score": 0,
            "candidate_rank": candidate_rank,
            "required_ranks": required_ranks,
            "meets_requirement": False
        }

    def _score_age(self, candidate: Candidate, request: DeploymentRequest) -> tuple[float, Dict]:
        """
        Score: Age appropriateness
        - HIGH_ALTITUDE: Prefer younger candidates (age < 40)
        - ON_FIELD: Middle-aged acceptable (age < 50)
        - PEACE: Older candidates acceptable (age < 60)
        """
        candidate_age = candidate.age
        max_age = request.max_age or 60

        # Field-specific age guidelines
        field_guidelines = {
            FieldTypeEnum.HIGH_ALTITUDE: {"preferred": 35, "acceptable": 45},
            FieldTypeEnum.ON_FIELD: {"preferred": 45, "acceptable": 52},
            FieldTypeEnum.PEACE: {"preferred": 55, "acceptable": 60}
        }

        guidelines = field_guidelines.get(request.field_type, {"preferred": 45, "acceptable": 55})

        if candidate_age <= guidelines["preferred"]:
            return 100.0, {
                "score": 100,
                "candidate_age": candidate_age,
                "max_age": max_age,
                "field_type": request.field_type.value,
                "note": "Ideal age for this field type"
            }
        elif candidate_age <= guidelines["acceptable"]:
            # Linear decrease from preferred to acceptable
            range_span = guidelines["acceptable"] - guidelines["preferred"]
            age_over = candidate_age - guidelines["preferred"]
            score = 100 - ((age_over / range_span) * 30)
            return score, {
                "score": round(score, 2),
                "candidate_age": candidate_age,
                "max_age": max_age,
                "field_type": request.field_type.value,
                "note": "Acceptable age for this field type"
            }
        elif candidate_age <= max_age:
            return 30.0, {
                "score": 30,
                "candidate_age": candidate_age,
                "max_age": max_age,
                "field_type": request.field_type.value,
                "note": "Above recommended age but under maximum"
            }
        else:
            return 0.0, {
                "score": 0,
                "candidate_age": candidate_age,
                "max_age": max_age,
                "field_type": request.field_type.value,
                "note": "Exceeds maximum age limit"
            }

    def _score_medical_fitness(
        self,
        candidate: Candidate,
        request: DeploymentRequest
    ) -> tuple[float, Dict]:
        """
        Score: Medical fitness
        - Check if candidate meets physical requirement level
        - Check medical contraindications
        """
        # Check if field is in contraindications
        contraindications = candidate.medical_contraindications or []
        if request.field_type in contraindications:
            return 0.0, {
                "score": 0,
                "field_type": request.field_type.value,
                "contraindications": [f.value for f in contraindications],
                "note": "Field is in medical contraindications"
            }

        # Check physical requirement level
        medical_status = candidate.medical_fitness_status or {}
        overall_fitness = medical_status.get("overall", "UNKNOWN")

        # Map physical requirement levels to medical fitness
        fitness_requirements = {
            PhysicalRequirementLevelEnum.LOW: ["FIT", "LIMITED"],
            PhysicalRequirementLevelEnum.MEDIUM: ["FIT", "LIMITED"],
            PhysicalRequirementLevelEnum.HIGH: ["FIT"]
        }

        required_fitness = fitness_requirements.get(request.physical_requirement_level, ["FIT"])

        if overall_fitness in required_fitness:
            return 100.0, {
                "score": 100,
                "overall_fitness": overall_fitness,
                "required_level": request.physical_requirement_level.value,
                "meets_requirement": True
            }
        else:
            return 0.0, {
                "score": 0,
                "overall_fitness": overall_fitness,
                "required_level": request.physical_requirement_level.value,
                "meets_requirement": False,
                "note": f"{overall_fitness} fitness does not meet {request.physical_requirement_level.value} requirement"
            }

    def _score_posting_history(
        self,
        candidate: Candidate,
        request: DeploymentRequest
    ) -> tuple[float, Dict]:
        """
        Score: Posting history
        - Penalize if posted to same location 3+ times
        - Prefer variety in postings
        """
        # Get candidate's posting history at this location
        posting_count = self.db.query(Posting).filter(
            Posting.candidate_id == candidate.id,
            Posting.location_name == request.location_name
        ).count()

        if posting_count == 0:
            return 100.0, {
                "score": 100,
                "location_posting_count": 0,
                "location": request.location_name,
                "note": "New location for candidate"
            }
        elif posting_count < 3:
            # Reduce score based on previous postings
            score = 100 - (posting_count * 20)
            return max(score, 20.0), {
                "score": round(max(score, 20.0), 2),
                "location_posting_count": posting_count,
                "location": request.location_name,
                "note": f"Previously posted to this location {posting_count} time(s)"
            }
        else:
            return 0.0, {
                "score": 0,
                "location_posting_count": posting_count,
                "location": request.location_name,
                "note": "Posted to this location 3+ times, should be reassigned"
            }

    def _score_course_completion(
        self,
        candidate: Candidate,
        request: DeploymentRequest
    ) -> tuple[float, Dict]:
        """
        Score: Course completion requirements
        - Check if candidate has completed required courses
        - Score based on completion percentage
        """
        required_courses = request.required_courses or []

        if not required_courses:
            return 100.0, {
                "score": 100,
                "note": "No specific course requirements"
            }

        # Get candidate's completed courses
        completed_courses = self.db.query(CourseCompletion).filter(
            CourseCompletion.candidate_id == candidate.id,
            CourseCompletion.course_id.in_(required_courses)
        ).all()

        # Count courses with 75%+ completion
        completed_count = sum(1 for c in completed_courses if float(c.completion_percentage) >= 75)
        required_count = len(required_courses)

        if completed_count == required_count:
            return 100.0, {
                "score": 100,
                "completed_courses": completed_count,
                "required_courses": required_count,
                "meets_requirement": True
            }
        else:
            score = (completed_count / required_count) * 100 if required_count > 0 else 100
            return score, {
                "score": round(score, 2),
                "completed_courses": completed_count,
                "required_courses": required_count,
                "meets_requirement": False,
                "note": f"{required_count - completed_count} course(s) still pending"
            }

    def generate_recommendations(
        self,
        deployment_request_id: str,
        limit: int = 20,
        use_llm_fallback: bool = True
    ) -> List[DeploymentRecommendation]:
        """
        Generate candidate recommendations for a deployment request

        Enhanced to handle optional fields:
        - If all required fields present: uses algorithmic scoring
        - If critical fields missing: uses LLM-based intelligent scoring

        Uses custom weights from deployment request if available,
        otherwise uses default weights from settings.
        """
        logger.info(f"[generate_recommendations] START - request_id: {deployment_request_id}, limit: {limit}, use_llm_fallback: {use_llm_fallback}")

        # Get deployment request details
        deployment_request = self.db.query(DeploymentRequest).filter(
            DeploymentRequest.id == deployment_request_id
        ).first()
        if not deployment_request:
            logger.error(f"[generate_recommendations] Deployment request {deployment_request_id} not found")
            raise ValueError(f"Deployment request {deployment_request_id} not found")

        # Log criteria check
        has_sufficient = self._has_sufficient_criteria(deployment_request)
        logger.info(f"[generate_recommendations] Has sufficient criteria: {has_sufficient} (field_type: {deployment_request.field_type}, location_name: {deployment_request.location_name})")

        # Check if we have sufficient criteria for algorithmic scoring
        if has_sufficient:
            logger.info("[generate_recommendations] Using ALGORITHMIC scoring (sufficient criteria)")
            result = self._generate_algorithmic_recommendations(
                deployment_request, deployment_request_id, limit
            )
        elif use_llm_fallback:
            logger.info("[generate_recommendations] Using LLM-BASED scoring (partial criteria)")
            result = self._generate_llm_recommendations(
                deployment_request, deployment_request_id, limit
            )
        else:
            logger.info("[generate_recommendations] Using SIMPLE algorithmic fallback")
            result = self._generate_simple_recommendations(
                deployment_request, deployment_request_id, limit
            )

        logger.info(f"[generate_recommendations] END - Generated {len(result)} recommendations")
        return result

    def _generate_algorithmic_recommendations(
        self,
        deployment_request: DeploymentRequest,
        deployment_request_id: str,
        limit: int
    ) -> List[DeploymentRecommendation]:
        """
        Generate recommendations using standard algorithmic scoring.
        Used when we have sufficient criteria (field_type and location_name).
        """
        logger.info(f"[_generate_algorithmic_recommendations] START - request_id: {deployment_request_id}, limit: {limit}")

        # Use custom weights if available, otherwise use current weights
        custom_weights = deployment_request.weight_config if deployment_request.weight_config else None

        # If custom weights exist, create a new engine instance with those weights
        if custom_weights:
            # Convert weight_config to dict format expected by engine
            weight_dict = {
                'experience_by_field': custom_weights.get('experience_by_field', settings.WEIGHT_EXPERIENCE_BY_FIELD),
                'rank': custom_weights.get('rank', settings.WEIGHT_RANK),
                'field_rotation': custom_weights.get('field_rotation', settings.WEIGHT_FIELD_ROTATION),
                'age': custom_weights.get('age', settings.WEIGHT_AGE),
                'medical': custom_weights.get('medical', settings.WEIGHT_MEDICAL),
                'posting_history': custom_weights.get('posting_history', settings.WEIGHT_POSTING_HISTORY),
                'courses': custom_weights.get('courses', settings.WEIGHT_COURSES),
            }
            engine = RecommendationEngine(self.db, weight_dict)
        else:
            engine = self

        # Get available candidates
        candidates = engine._get_eligible_candidates(deployment_request)

        recommendations = []
        for candidate in candidates:
            match_score, match_reasons = engine._calculate_match_score(
                candidate, deployment_request
            )

            if match_score > 0:  # Only include candidates with positive match
                recommendation = DeploymentRecommendation(
                    deployment_request_id=deployment_request_id,
                    candidate_id=candidate.id,
                    match_score=round(match_score, 2),
                    match_reasons=match_reasons
                )
                self.db.add(recommendation)
                recommendations.append(recommendation)

        self.db.commit()

        # Sort by match score descending and return top N
        recommendations.sort(key=lambda x: x.match_score, reverse=True)
        result = recommendations[:limit]
        logger.info(f"[_generate_algorithmic_recommendations] END - Generated {len(result)} recommendations (positive matches)")
        return result

    def _generate_simple_recommendations(
        self,
        deployment_request: DeploymentRequest,
        deployment_request_id: str,
        limit: int
    ) -> List[DeploymentRecommendation]:
        """
        Fallback scoring when LLM is unavailable.
        Uses sensible defaults for missing fields.
        """
        logger.info(f"[_generate_simple_recommendations] START - request_id: {deployment_request_id}, limit: {limit}")

        candidates = self._get_eligible_candidates(deployment_request)
        logger.info(f"[_generate_simple_recommendations] Found {len(candidates)} eligible candidates")

        recommendations = []
        for candidate in candidates:
            match_score, match_reasons = self._calculate_match_score_safe(
                candidate, deployment_request
            )

            if match_score > 0:
                recommendation = DeploymentRecommendation(
                    deployment_request_id=deployment_request_id,
                    candidate_id=candidate.id,
                    match_score=match_score,
                    match_reasons=match_reasons
                )
                self.db.add(recommendation)
                recommendations.append(recommendation)

        self.db.commit()
        recommendations.sort(key=lambda x: x.match_score, reverse=True)
        result = recommendations[:limit]
        logger.info(f"[_generate_simple_recommendations] END - Generated {len(result)} recommendations (positive matches)")
        return result

    def _calculate_match_score_safe(
        self,
        candidate: Candidate,
        request: DeploymentRequest
    ) -> tuple[float, Dict[str, Any]]:
        """
        Safe scoring that handles None/missing fields gracefully.
        Returns neutral scores when criteria are missing.
        """
        scores = {}
        reasons = {}

        # Each scoring method checks if its criteria exist
        # If missing, returns neutral score (e.g., 50 or skips entirely)

        # Experience by field - only if field_type specified
        if request.field_type:
            exp_score, exp_details = self._score_experience_by_field(candidate, request)
            scores['experience_by_field'] = exp_score * self.weights['experience_by_field']
            reasons['experience_match'] = exp_details
        else:
            scores['experience_by_field'] = 0
            reasons['experience_match'] = {"note": "No field type specified"}

        # Rank - only if required_rank specified and not empty
        if request.required_rank:
            rank_score, rank_details = self._score_rank(candidate, request)
            scores['rank'] = rank_score * self.weights['rank']
            reasons['rank_match'] = rank_details
        else:
            scores['rank'] = 0
            reasons['rank_match'] = {"note": "No rank requirement specified"}

        # Field rotation - only if field_type specified
        if request.field_type:
            rotation_score, rotation_details = self._score_field_rotation(candidate, request)
            scores['field_rotation'] = rotation_score * self.weights['field_rotation']
            reasons['field_rotation_match'] = rotation_details
        else:
            scores['field_rotation'] = 0
            reasons['field_rotation_match'] = {"note": "No field type specified"}

        # Age - only if max_age specified
        if request.max_age is not None:
            age_score, age_details = self._score_age(candidate, request)
            scores['age'] = age_score * self.weights['age']
            reasons['age_match'] = age_details
        else:
            scores['age'] = 0
            reasons['age_match'] = {"note": "No age limit specified"}

        # Medical - only if physical_requirement_level specified
        if request.physical_requirement_level:
            medical_score, medical_details = self._score_medical_fitness(candidate, request)
            scores['medical'] = medical_score * self.weights['medical']
            reasons['medical_fitness_match'] = medical_details
        else:
            scores['medical'] = 0
            reasons['medical_fitness_match'] = {"note": "No physical requirement specified"}

        # Posting history - only if location_name specified
        if request.location_name:
            history_score, history_details = self._score_posting_history(candidate, request)
            scores['posting_history'] = history_score * self.weights['posting_history']
            reasons['posting_history_match'] = history_details
        else:
            scores['posting_history'] = 0
            reasons['posting_history_match'] = {"note": "No location specified"}

        # Courses - only if required_courses specified
        if request.required_courses:
            course_score, course_details = self._score_course_completion(candidate, request)
            scores['courses'] = course_score * self.weights['courses']
            reasons['course_completion_match'] = course_details
        else:
            scores['courses'] = 0
            reasons['course_completion_match'] = {"note": "No course requirements specified"}

        # Calculate total
        total_score = sum(scores.values())

        # Normalize if no criteria were specified (avoid 0 score)
        if total_score == 0:
            total_score = 50.0  # Neutral score
            reasons['note'] = "No specific criteria provided - all candidates equally suitable"

        match_reasons = {
            "score_breakdown": {k: round(v, 2) for k, v in scores.items()},
            "total_score": round(total_score, 2),
            "details": reasons,
            "candidate_summary": {
                "name": candidate.name,
                "rank": candidate.rank.value,
                "experience_years": candidate.experience_years,
                "experience_by_field": candidate.experience_by_field or {},
                "age": candidate.age,
                "current_status": candidate.current_status.value,
            },
            "scoring_method": "algorithmic_fallback"
        }

        return total_score, match_reasons

    def generate_recommendations_with_llm(
        self,
        deployment_request_id: str,
        limit: int = 20,
        use_llm: bool = True
    ) -> Dict[str, Any]:
        """
        Generate candidate recommendations with LLM explanations.

        This method:
        1. Calculates data-driven scores using the algorithm
        2. Passes top candidates to LLM for explanations
        3. Returns both scores and LLM explanations

        Uses custom weights from deployment request if available.

        Args:
            deployment_request_id: ID of the deployment request
            limit: Maximum number of recommendations to return
            use_llm: Whether to use LLM for explanations

        Returns:
            Dict with recommendations and LLM explanations
        """
        logger.info(f"[generate_recommendations_with_llm] START - request_id: {deployment_request_id}, limit: {limit}, use_llm: {use_llm}")

        # Get deployment request details
        deployment_request = self.db.query(DeploymentRequest).filter(
            DeploymentRequest.id == deployment_request_id
        ).first()
        if not deployment_request:
            raise ValueError(f"Deployment request {deployment_request_id} not found")

        # Use custom weights if available, otherwise use current weights
        custom_weights = deployment_request.weight_config if deployment_request.weight_config else None

        # If custom weights exist, create a new engine instance with those weights
        if custom_weights:
            # Convert weight_config to dict format expected by engine
            weight_dict = {
                'experience_by_field': custom_weights.get('experience_by_field', settings.WEIGHT_EXPERIENCE_BY_FIELD),
                'rank': custom_weights.get('rank', settings.WEIGHT_RANK),
                'field_rotation': custom_weights.get('field_rotation', settings.WEIGHT_FIELD_ROTATION),
                'age': custom_weights.get('age', settings.WEIGHT_AGE),
                'medical': custom_weights.get('medical', settings.WEIGHT_MEDICAL),
                'posting_history': custom_weights.get('posting_history', settings.WEIGHT_POSTING_HISTORY),
                'courses': custom_weights.get('courses', settings.WEIGHT_COURSES),
            }
            engine = RecommendationEngine(self.db, weight_dict)
        else:
            engine = self

        # Get eligible candidates
        candidates = engine._get_eligible_candidates(deployment_request)

        # Score all candidates
        scored_candidates = []
        for candidate in candidates:
            match_score, match_reasons = engine._calculate_match_score(
                candidate, deployment_request
            )

            if match_score > 0:  # Only include candidates with positive match
                scored_candidates.append(match_reasons)

        # Sort by score descending
        scored_candidates.sort(key=lambda x: x["total_score"], reverse=True)

        # Take top candidates
        top_candidates = scored_candidates[:limit]

        # Create database records
        recommendations = []
        for candidate_data in top_candidates:
            # Find the actual candidate from the database
            candidate_name = candidate_data["candidate_summary"]["name"]
            candidate = self.db.query(Candidate).filter(
                Candidate.name == candidate_name
            ).first()

            if candidate:
                recommendation = DeploymentRecommendation(
                    deployment_request_id=deployment_request_id,
                    candidate_id=candidate.id,
                    match_score=candidate_data["total_score"],
                    match_reasons=candidate_data
                )
                self.db.add(recommendation)
                recommendations.append(recommendation)

        self.db.commit()

        # Generate LLM explanations if requested
        llm_explanations = {}
        if use_llm and top_candidates:
            try:
                llm_service = get_llm_service()
                request_dict = {
                    "location_name": deployment_request.location_name,
                    "field_type": deployment_request.field_type.value if hasattr(deployment_request.field_type, 'value') else str(deployment_request.field_type),
                    "min_experience_years": deployment_request.min_experience_years,
                    "required_rank": deployment_request.required_rank or [],
                    "physical_requirement_level": deployment_request.physical_requirement_level.value if hasattr(deployment_request.physical_requirement_level, 'value') else str(deployment_request.physical_requirement_level),
                    "max_age": deployment_request.max_age,
                    "required_courses": deployment_request.required_courses or [],
                    "weight_config": custom_weights  # Pass weight config to LLM for analysis
                }

                llm_result = llm_service.generate_recommendation_explanation(
                    request_dict,
                    top_candidates,
                    top_n=10
                )
                llm_explanations = llm_result.get("explanations", {})
            except Exception as e:
                llm_explanations = {"error": f"LLM service error: {str(e)}"}

        # Return combined result
        return {
            "deployment_request_id": str(deployment_request_id),
            "total_candidates_evaluated": len(candidates),
            "candidates_with_positive_score": len(scored_candidates),
            "recommendations": [
                {
                    "candidate_id": str(rec.candidate_id),
                    "match_score": rec.match_score,
                    "match_reasons": rec.match_reasons,
                    "llm_explanation": llm_explanations.get(
                        rec.match_reasons.get("candidate_summary", {}).get("name", ""),
                        "No explanation available"
                    ) if use_llm else None
                }
                for rec in recommendations
            ],
            "llm_success": use_llm and "error" not in llm_explanations
        }

        logger.info(f"[generate_recommendations_with_llm] END - Generated {len(recommendations)} recommendations, llm_success: {result['llm_success']}")
        return result
