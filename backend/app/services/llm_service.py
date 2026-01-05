"""
LLM Service for Candidate Deployment Recommendations
Integrates with GPT-OSS for generating explanations behind recommendations
"""
import json
import requests
from typing import List, Dict, Any, Optional
from app.config import settings


class LLMService:
    """
    Service for integrating with GPT-OSS to provide explanations
    for candidate recommendations. The LLM explains WHY candidates
    are recommended based on their scores and data.
    """

    def __init__(self):
        self.endpoint = settings.LLM_ENDPOINT
        self.timeout = 30

    def generate_recommendation_explanation(
        self,
        deployment_request: Dict[str, Any],
        scored_candidates: List[Dict[str, Any]],
        top_n: int = 10
    ) -> Dict[str, Any]:
        """
        Generate LLM-based explanations for why candidates are recommended.

        Args:
            deployment_request: The deployment request details
            scored_candidates: List of candidates with their scores and breakdowns
            top_n: Number of top candidates to include in LLM explanation

        Returns:
            Dict with LLM explanations for each candidate
        """
        if not scored_candidates:
            return {
                "success": False,
                "message": "No candidates to explain",
                "explanations": {}
            }

        # Take only top N candidates for LLM processing
        top_candidates = scored_candidates[:top_n]

        # Build the prompt for LLM
        prompt = self._build_explanation_prompt(
            deployment_request,
            top_candidates
        )

        # Prepare payload for GPT-OSS
        payload = {
            "user_prompt": prompt,
            "system_prompt": (
                "You are an army deployment assistant. Given these scored candidates and "
                "deployment requirements, explain why each candidate is recommended. "
                "Be data-driven, specific, and concise. Focus on the scoring factors: "
                "field-specific experience (25%), rank (20%), field rotation (15%), age (15%), "
                "medical fitness (15%), posting history (5%), and courses (5%). "
                "Return your response as a JSON object with candidate names as keys and "
                "their explanations as values. Use this format: "
                '{\"Candidate Name\": \"Explanation text...\", ...}'
            ),
            "temperature": 0.3,
            "top_p": 0.8,
            "num_predict": 2000,
            "presence_penalty": 0.0,
            "frequency_penalty": 0.0,
        }

        try:
            # Call GPT-OSS endpoint
            response = requests.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            raw_result = result.get("result", "")

            # Parse the JSON response
            try:
                explanations = json.loads(raw_result)
            except json.JSONDecodeError:
                # If LLM didn't return valid JSON, create fallback explanations
                explanations = self._create_fallback_explanations(top_candidates)

            return {
                "success": True,
                "explanations": explanations,
                "raw_response": raw_result if len(raw_result) < 500 else raw_result[:500] + "..."
            }

        except requests.RequestException as e:
            # Fallback to rule-based explanations if LLM call fails
            return {
                "success": False,
                "message": f"LLM service unavailable: {str(e)}",
                "explanations": self._create_fallback_explanations(top_candidates)
            }

    def _build_explanation_prompt(
        self,
        deployment_request: Dict[str, Any],
        candidates: List[Dict[str, Any]]
    ) -> str:
        """Build the prompt for LLM explanation generation"""

        # Deployment request section
        request_section = f"""
DEPLOYMENT REQUEST:
- Location: {deployment_request.get('location_name', 'N/A')}
- Field Type: {deployment_request.get('field_type', 'N/A')}
- Required Experience: {deployment_request.get('min_experience_years', 0)} years
- Required Ranks: {', '.join(deployment_request.get('required_rank', []) or ['Any'])}
- Physical Requirement Level: {deployment_request.get('physical_requirement_level', 'MEDIUM')}
- Max Age: {deployment_request.get('max_age', 'N/A')}
- Required Courses: {deployment_request.get('required_courses', 'None specified')}
"""

        # Candidates section
        candidates_section = "\nTOP SCORED CANDIDATES:\n\n"

        for i, candidate_data in enumerate(candidates, 1):
            candidate = candidate_data.get("candidate_summary", {})
            details = candidate_data.get("details", {})
            score_breakdown = candidate_data.get("score_breakdown", {})

            # Extract key information
            name = candidate.get("name", "Unknown")
            rank = candidate.get("rank", "Unknown")
            experience = candidate.get("experience_years", 0)
            age = candidate.get("age", "Unknown")
            total_score = candidate_data.get("total_score", 0)

            # Field experience (from new feature)
            experience_by_field = candidate.get("experience_by_field", {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0})

            # Build detailed scoring info
            scoring_info = []
            for factor, score in score_breakdown.items():
                scoring_info.append(f"    - {factor.replace('_', ' ').title()}: {score}")

            candidates_section += f"""
{i}. {name} (Overall Score: {total_score}/100)
   - Rank: {rank}
   - Total Experience: {experience} years
   - Field Experience: High Altitude: {experience_by_field.get('HIGH_ALTITUDE', 0)}y, On Field: {experience_by_field.get('ON_FIELD', 0)}y, Peace: {experience_by_field.get('PEACE', 0)}y
   - Age: {age}
   - Score Breakdown:
{chr(10).join(scoring_info)}
   - Experience Match: {details.get('experience_match', {})}
   - Rank Match: {details.get('rank_match', {})}
   - Age Match: {details.get('age_match', {})}
   - Medical Fitness: {details.get('medical_fitness_match', {})}
   - Posting History: {details.get('posting_history_match', {})}
   - Course Completion: {details.get('course_completion_match', {})}
"""

        # Instructions for LLM
        instructions = """
Based on the above deployment request and scored candidates, provide a brief (2-3 sentences)
explanation for EACH candidate explaining WHY they are recommended for this position.

Focus on:
1. Field-specific experience matching the required field type
2. Rank appropriateness
3. Field rotation (if candidate's last posting field differs from requested field)
4. Age suitability for the field type
5. Medical fitness meeting physical requirements
6. Posting history variety
7. Course completion status

IMPORTANT: Return ONLY a valid JSON object with candidate names as keys and explanations as values.
Example format:
{
    "John Smith": "Strong candidate with 8 years of on-field experience directly matching the requirement. His rank of HAVILDAR is appropriate, and he meets all medical fitness standards for ON_FIELD postings.",
    "Jane Doe": "Good fit with 5 years in HIGH_ALTITUDE and 3 years in PEACE, offering diverse experience. Age 38 is ideal for HIGH_ALTITUDE duty. Completed all required courses."
}
"""

        return request_section + candidates_section + instructions

    def _create_fallback_explanations(
        self,
        candidates: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """
        Create fallback explanations based on score data when LLM is unavailable.
        This ensures the system continues to work even if LLM service is down.
        """
        explanations = {}

        for candidate_data in candidates:
            candidate = candidate_data.get("candidate_summary", {})
            details = candidate_data.get("details", {})
            total_score = candidate_data.get("total_score", 0)

            name = candidate.get("name", "Unknown")
            experience_match = details.get("experience_match", {})
            rank_match = details.get("rank_match", {})
            age_match = details.get("age_match", {})
            medical_match = details.get("medical_fitness_match", {})

            # Build explanation from score data
            explanation_parts = []

            # Experience
            if experience_match.get("meets_requirement"):
                explanation_parts.append(
                    f"Meets experience requirement ({experience_match.get('candidate_experience', 0)} years)"
                )

            # Rank
            if rank_match.get("meets_requirement"):
                explanation_parts.append(
                    f"Appropriate rank ({candidate.get('rank', 'N/A')})"
                )

            # Age
            if age_match.get("score", 0) >= 70:
                explanation_parts.append("Age suitable for field type")

            # Medical
            if medical_match.get("meets_requirement"):
                explanation_parts.append("Meets medical fitness requirements")

            # Overall score
            if total_score >= 80:
                explanation_parts.append("High overall match score")
            elif total_score >= 60:
                explanation_parts.append("Good match for this position")

            explanations[name] = ". ".join(explanation_parts) + "."

        return explanations

    def generate_field_rotation_advice(
        self,
        candidate_name: str,
        last_posting_field: str,
        current_experience: Dict[str, int]
    ) -> str:
        """
        Generate advice for field rotation preference using LLM.

        Args:
            candidate_name: Name of the candidate
            last_posting_field: The field type of last posting
            current_experience: Dict with HIGH_ALTITUDE, ON_FIELD, PEACE experience years

        Returns:
            String with field rotation advice
        """
        prompt = f"""
CANDIDATE: {candidate_name}
LAST POSTING FIELD: {last_posting_field}
CURRENT EXPERIENCE BY FIELD:
- High Altitude: {current_experience.get('HIGH_ALTITUDE', 0)} years
- On Field: {current_experience.get('ON_FIELD', 0)} years
- Peace: {current_experience.get('PEACE', 0)} years

Based on field rotation principles:
- After HIGH_ALTITUDE (hardest), prefer PEACE or ON_FIELD
- After ON_FIELD (medium), prefer PEACE or HIGH_ALTITUDE
- After PEACE (easiest), prefer ON_FIELD or HIGH_ALTITUDE

Provide a brief 1-2 sentence recommendation for which field type this candidate
should be posted to next, considering their experience balance.
"""

        payload = {
            "user_prompt": prompt,
            "system_prompt": (
                "You are an army deployment assistant. Provide concise field rotation "
                "recommendations based on candidate's posting history and experience."
            ),
            "temperature": 0.3,
            "top_p": 0.8,
            "num_predict": 200,
            "presence_penalty": 0.0,
            "frequency_penalty": 0.0,
        }

        try:
            response = requests.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            return result.get("result", "No advice available")
        except requests.RequestException:
            # Fallback to rule-based advice
            return self._fallback_rotation_advice(last_posting_field, current_experience)

    def _fallback_rotation_advice(
        self,
        last_posting_field: str,
        current_experience: Dict[str, int]
    ) -> str:
        """Fallback rule-based field rotation advice"""
        rotation_map = {
            "HIGH_ALTITUDE": "Consider PEACE or ON_FIELD posting to allow recovery from high altitude conditions.",
            "ON_FIELD": "Consider PEACE posting for variety, or HIGH_ALTITUDE if experience is limited there.",
            "PEACE": "Consider ON_FIELD posting for field experience, or HIGH_ALTITUDE if qualified.",
            None: "No previous posting data. Assign based on operational requirements."
        }
        return rotation_map.get(last_posting_field, "Assign based on operational requirements.")

    def generate_beneficial_areas_analysis(
        self,
        deployment_request: Dict[str, Any],
        scored_candidates: List[Dict[str, Any]],
        weight_config: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Generate beneficial areas analysis using LLM critical thinking.

        This method analyzes:
        1. Score trade-offs between candidates
        2. Breakdown of how each factor contributes to the score
        3. Which candidate is better for specific scenarios

        Example use case:
        - Candidate A: 68% experience, 22% course (with weights 70/30)
        - Candidate B: 65% experience, 25% course (with weights 70/30)
        - LLM explains: A is better if experience is prioritized, B if courses matter

        Args:
            deployment_request: The deployment request details
            scored_candidates: List of candidates with their scores and breakdowns
            weight_config: Optional custom weight configuration

        Returns:
            Dict with beneficial areas analysis and recommendations
        """
        if not scored_candidates:
            return {
                "success": False,
                "message": "No candidates to analyze",
                "analysis": {}
            }

        # Build prompt with weight configuration
        weights = weight_config or {
            'experience_by_field': 0.25,
            'rank': 0.20,
            'field_rotation': 0.15,
            'age': 0.15,
            'medical': 0.15,
            'posting_history': 0.05,
            'courses': 0.05,
        }

        # Take top candidates for analysis
        top_candidates = scored_candidates[:min(10, len(scored_candidates))]

        prompt = self._build_beneficial_areas_prompt(
            deployment_request,
            top_candidates,
            weights
        )

        payload = {
            "user_prompt": prompt,
            "system_prompt": (
                "You are an army deployment analyst providing critical thinking insights on candidate selection. "
                "Analyze the scored candidates and provide insights about:\n"
                "1. Score trade-offs between candidates\n"
                "2. Which candidates excel in specific areas\n"
                "3. Scenario-based recommendations (e.g., if prioritizing experience vs courses)\n"
                "4. Breakdown of how scoring weights affect the rankings\n\n"
                "Use critical thinking to explain nuances in the scoring. For example, if two candidates "
                "have similar total scores but different factor breakdowns, explain the trade-offs.\n\n"
                "Return your response as a JSON object with these keys:\n"
                "- summary: Brief overview of the analysis\n"
                "- score_analysis: Analysis of how weights affect rankings\n"
                "- candidate_insights: Dict with candidate names as keys, containing their strengths and "
                "  considerations for deployment\n"
                "- scenario_recommendations: Recommendations for different prioritization scenarios\n"
                "- critical_findings: Key observations about score trade-offs"
            ),
            "temperature": 0.4,
            "top_p": 0.9,
            "num_predict": 3000,
            "presence_penalty": 0.0,
            "frequency_penalty": 0.0,
        }

        try:
            # Call GPT-OSS endpoint
            response = requests.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            raw_result = result.get("result", "")

            # Parse the JSON response
            try:
                analysis = json.loads(raw_result)
            except json.JSONDecodeError:
                # If LLM didn't return valid JSON, create fallback analysis
                analysis = self._create_fallback_beneficial_analysis(deployment_request, top_candidates, weights)

            return {
                "success": True,
                "analysis": analysis,
                "raw_response": raw_result if len(raw_result) < 500 else raw_result[:500] + "..."
            }

        except requests.RequestException as e:
            # Fallback to rule-based analysis if LLM call fails
            return {
                "success": False,
                "message": f"LLM service unavailable: {str(e)}",
                "analysis": self._create_fallback_beneficial_analysis(deployment_request, top_candidates, weights)
            }

    def _build_beneficial_areas_prompt(
        self,
        deployment_request: Dict[str, Any],
        candidates: List[Dict[str, Any]],
        weights: Dict[str, float]
    ) -> str:
        """Build the prompt for beneficial areas analysis"""

        # Weight configuration section
        weight_section = "\nSCORING WEIGHTS:\n"
        for factor, weight in weights.items():
            weight_section += f"- {factor.replace('_', ' ').title()}: {weight * 100:.0f}%\n"

        # Deployment request section
        request_section = f"""
DEPLOYMENT REQUEST:
- Location: {deployment_request.get('location_name', 'N/A')}
- Field Type: {deployment_request.get('field_type', 'N/A')}
- Required Experience: {deployment_request.get('min_experience_years', 0)} years
- Required Ranks: {', '.join(deployment_request.get('required_rank', []) or ['Any'])}
- Physical Requirement Level: {deployment_request.get('physical_requirement_level', 'MEDIUM')}
- Max Age: {deployment_request.get('max_age', 'N/A')}
"""

        # Candidates section with detailed score breakdowns
        candidates_section = "\nCANDIDATES WITH SCORE BREAKDOWNS:\n\n"

        for i, candidate_data in enumerate(candidates, 1):
            candidate = candidate_data.get("candidate_summary", {})
            score_breakdown = candidate_data.get("score_breakdown", {})
            details = candidate_data.get("details", {})

            name = candidate.get("name", "Unknown")
            total_score = candidate_data.get("total_score", 0)

            # Build score breakdown info
            scoring_info = []
            for factor, score in score_breakdown.items():
                scoring_info.append(f"    - {factor.replace('_', ' ').title()}: {score}")

            candidates_section += f"""
{i}. {name} (Total Score: {total_score:.2f}/100)
   Score Breakdown (weighted):
{chr(10).join(scoring_info)}

   Details:
   - Experience Match: {details.get('experience_match', {})}
   - Rank Match: {details.get('rank_match', {})}
   - Field Rotation: {details.get('field_rotation_match', {})}
   - Age Match: {details.get('age_match', {})}
   - Medical Fitness: {details.get('medical_fitness_match', {})}
   - Posting History: {details.get('posting_history_match', {})}
   - Course Completion: {details.get('course_completion_match', {})}
"""

        # Instructions for LLM
        instructions = """
ANALYSIS TASK:
Based on the deployment requirements and scored candidates above, provide a critical analysis of:
1. How the scoring weights affect the candidate rankings
2. Score trade-offs between top candidates
3. Which candidates are better for different scenarios (e.g., prioritizing experience vs medical fitness)
4. Specific areas where each candidate excels or falls short

EXAMPLE ANALYSIS:
If Candidate A scores 68% in experience and 22% in courses,
while Candidate B scores 65% in experience and 25% in courses,
and experience weight is 70% while courses is 30%:
- Candidate A is better when experience is the primary concern
- Candidate B might be better for roles requiring specific course completions
- Explain the trade-offs in choosing between them

Return ONLY valid JSON.
"""

        return weight_section + request_section + candidates_section + instructions

    def _create_fallback_beneficial_analysis(
        self,
        deployment_request: Dict[str, Any],
        candidates: List[Dict[str, Any]],
        weights: Dict[str, float]
    ) -> Dict[str, Any]:
        """Create fallback beneficial areas analysis when LLM is unavailable"""
        candidate_insights = {}
        scenario_recommendations = []

        for candidate_data in candidates[:5]:  # Top 5 candidates
            candidate = candidate_data.get("candidate_summary", {})
            score_breakdown = candidate_data.get("score_breakdown", {})
            name = candidate.get("name", "Unknown")

            # Find strongest and weakest factors
            sorted_factors = sorted(score_breakdown.items(), key=lambda x: x[1], reverse=True)
            strongest = sorted_factors[0] if sorted_factors else None
            weakest = sorted_factors[-1] if sorted_factors else None

            insights = []
            if strongest:
                insights.append(f"Strongest area: {strongest[0].replace('_', ' ')} ({strongest[1]:.1f} points)")
            if weakest:
                insights.append(f"Weakest area: {weakest[0].replace('_', ' ')} ({weakest[1]:.1f} points)")

            candidate_insights[name] = {
                "total_score": candidate_data.get("total_score", 0),
                "strengths": insights,
                "considerations": []
            }

        # Generate scenario recommendations
        max_weight_factor = max(weights.items(), key=lambda x: x[1])
        scenario_recommendations.append(
            f"For deployments prioritizing {max_weight_factor[0].replace('_', ' ')}, "
            f"consider candidates with the highest scores in that area."
        )

        return {
            "summary": "Analysis based on score breakdowns (LLM unavailable)",
            "score_analysis": f"Current weights prioritize {max_weight_factor[0].replace('_', ' ')} at {max_weight_factor[1]*100:.0f}%",
            "candidate_insights": candidate_insights,
            "scenario_recommendations": scenario_recommendations,
            "critical_findings": ["Scores calculated using configured weights", "Top candidates ranked by total score"]
        }

    def analyze_location_suitability(
        self,
        deployment_request: Dict[str, Any],
        candidate_histories: List[Dict[str, Any]],
        location_slots: List[Dict[str, Any]],
        historical_demand: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze candidate suitability based on location history and slot availability.

        Considers:
        - Past postings to the same location (avoid/repeat patterns)
        - Field-specific experience at similar locations
        - Current slot availability
        - Historical demand patterns
        - Location rotation preferences

        Args:
            deployment_request: The deployment request details
            candidate_histories: List of candidate posting histories with full details
            location_slots: Current available slots at the target location
            historical_demand: Historical posting patterns for the location

        Returns:
            Dict with location suitability analysis for each candidate
        """
        if not candidate_histories:
            return {
                "success": False,
                "message": "No candidate histories provided",
                "analysis": {}
            }

        # Build prompt with location and slot information
        prompt = self._build_location_analysis_prompt(
            deployment_request,
            candidate_histories,
            location_slots,
            historical_demand
        )

        payload = {
            "user_prompt": prompt,
            "system_prompt": (
                "You are an army deployment analyst specializing in location-based candidate assessment. "
                "Analyze each candidate's suitability for the deployment location based on:\n\n"
                "1. LOCATION HISTORY:\n"
                "   - Has the candidate been posted to this location before? (avoid if recent, consider if long ago)\n"
                "   - Field-specific experience at this or similar locations\n"
                "   - Posting duration patterns (long deployments may warrant variety)\n\n"
                "2. SLOT AVAILABILITY:\n"
                "   - Current demand at the location\n"
                "   - Whether candidate's rank matches slot requirements\n"
                "   - Priority and timing considerations\n\n"
                "3. FIELD ROTATION:\n"
                "   - Recommend candidates who need field rotation for career development\n"
                "   - Consider recovery periods after high-altitude deployments\n\n"
                "4. HISTORICAL PATTERNS:\n"
                "   - Consider posting frequency trends\n"
                "   - Rank distribution patterns at the location\n\n"
                "For each candidate, provide:\n"
                "- suitability_score (0-100): Overall match for this location\n"
                "- location_familiarity: HIGH/MEDIUM/LOW/NEW based on past postings\n"
                "- recommendations: Specific reasons why they are/aren't suitable\n"
                "- considerations: Any flags or concerns\n\n"
                "Return ONLY valid JSON."
            ),
            "temperature": 0.4,
            "top_p": 0.9,
            "num_predict": 3000,
            "presence_penalty": 0.0,
            "frequency_penalty": 0.0,
        }

        try:
            # Call GPT-OSS endpoint
            response = requests.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            raw_result = result.get("result", "")

            # Parse the JSON response
            try:
                analysis = json.loads(raw_result)
            except json.JSONDecodeError:
                # If LLM didn't return valid JSON, create fallback analysis
                analysis = self._create_fallback_location_analysis(
                    deployment_request,
                    candidate_histories,
                    location_slots
                )

            return {
                "success": True,
                "analysis": analysis,
                "raw_response": raw_result if len(raw_result) < 500 else raw_result[:500] + "..."
            }

        except requests.RequestException as e:
            # Fallback to rule-based analysis if LLM call fails
            return {
                "success": False,
                "message": f"LLM service unavailable: {str(e)}",
                "analysis": self._create_fallback_location_analysis(
                    deployment_request,
                    candidate_histories,
                    location_slots
                )
            }

    def _build_location_analysis_prompt(
        self,
        deployment_request: Dict[str, Any],
        candidate_histories: List[Dict[str, Any]],
        location_slots: List[Dict[str, Any]],
        historical_demand: Optional[Dict[str, Any]] = None
    ) -> str:
        """Build the prompt for location suitability analysis"""

        # Deployment request section
        request_section = f"""
DEPLOYMENT REQUEST:
- Location: {deployment_request.get('location_name', 'N/A')}
- Field Type: {deployment_request.get('field_type', 'N/A')}
- Required By: {deployment_request.get('required_by', 'ASAP')}
- Required Ranks: {', '.join(deployment_request.get('required_rank', []) or ['Any'])}
- Priority: {deployment_request.get('urgency_level', 'MEDIUM')}
"""

        # Location slots section
        slots_section = f"\nCURRENT SLOT AVAILABILITY:\n"
        if location_slots:
            for slot in location_slots:
                slots_section += f"""
- {slot.get('location_name', 'N/A')} ({slot.get('field_type', 'N/A')})
  - Available Slots: {slot.get('slots_available', 0)}
  - Required Ranks: {', '.join(slot.get('rank_required', []) or ['Any'])}
  - Priority: {slot.get('priority', 'MEDIUM')}
  - Valid From: {slot.get('valid_from', 'N/A')}
  - Valid Until: {slot.get('valid_until', 'Ongoing')}
"""
        else:
            slots_section += "- No slot information available\n"

        # Historical demand section
        demand_section = "\nHISTORICAL DEMAND ANALYSIS:\n"
        if historical_demand:
            demand_section += f"""
- Location: {historical_demand.get('location_name', 'N/A')}
- Total Postings (last {historical_demand.get('years_analyzed', 2)} years): {historical_demand.get('total_postings', 0)}
- Average Duration: {historical_demand.get('avg_duration_months', 0)} months
- Demand Trend: {historical_demand.get('demand_trend', 'unknown')}
- Rank Distribution: {historical_demand.get('rank_distribution', {})}
"""
        else:
            demand_section += "- No historical data available\n"

        # Candidates section with posting history
        candidates_section = "\nCANDIDATES WITH POSTING HISTORY:\n\n"

        for i, candidate in enumerate(candidate_histories[:10], 1):
            candidate_summary = candidate.get("candidate", {})
            posting_history = candidate.get("posting_history", [])

            name = candidate_summary.get("name", "Unknown")
            rank = candidate_summary.get("rank", "Unknown")
            total_experience = candidate_summary.get("experience_years", 0)

            # Build posting history summary
            history_summary = []
            for posting in posting_history[:5]:  # Last 5 postings
                history_summary.append(
                    f"  - {posting.get('location_name', 'N/A')} ({posting.get('field_type', 'N/A')}) "
                    f"from {posting.get('start_date', 'N/A')} to {posting.get('end_date', 'present')}"
                )

            candidates_section += f"""
{i}. {name} (Rank: {rank}, Experience: {total_experience} years)
   Posting History:
{chr(10).join(history_summary) if history_summary else "  - No previous postings"}
"""

        # Instructions
        instructions = """
ANALYSIS TASK:
Based on the deployment requirements and candidate histories above, analyze location suitability for each candidate.

For each candidate, provide:
1. suitability_score (0-100): Overall match considering location history and slot requirements
2. location_familiarity: One of [NEW, LOW, MEDIUM, HIGH] based on past postings
3. recommendations: 2-3 sentences explaining suitability concerns
4. considerations: Any flags about posting gaps, recent deployments to same location, rank mismatch

SUITABILITY SCORING GUIDE:
- NEW to location (never posted there): +20 points (fresh perspective)
- Previously posted to location: +10 points if >2 years ago, -10 points if <1 year ago
- Rank matches slot requirements: +15 points
- Total experience matches location requirements: +10 points
- Just completed high-altitude posting: +5 points (deserves lower-stress posting)
- Posted 3+ times to same location: -10 points (needs rotation)

Return ONLY valid JSON with this structure:
{
  "candidates": {
    "Candidate Name": {
      "suitability_score": 85,
      "location_familiarity": "MEDIUM",
      "recommendations": "Candidate is suitable because...",
      "considerations": "Note that candidate was posted here 6 months ago..."
    }
  },
  "overall_summary": "Brief summary of the candidate pool for this location"
}
"""

        return request_section + slots_section + demand_section + candidates_section + instructions

    def _create_fallback_location_analysis(
        self,
        deployment_request: Dict[str, Any],
        candidate_histories: List[Dict[str, Any]],
        location_slots: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create fallback location analysis when LLM is unavailable"""
        candidates_analysis = {}
        target_location = deployment_request.get('location_name', '')

        for candidate_data in candidate_histories:
            candidate = candidate_data.get("candidate", {})
            posting_history = candidate_data.get("posting_history", [])
            name = candidate.get("name", "Unknown")
            rank = candidate.get("rank", "Unknown")

            # Count postings to target location
            location_count = sum(
                1 for p in posting_history
                if p.get('location_name') == target_location
            )

            # Determine familiarity
            if location_count == 0:
                familiarity = "NEW"
            elif location_count == 1:
                familiarity = "LOW"
            elif location_count <= 3:
                familiarity = "MEDIUM"
            else:
                familiarity = "HIGH"

            # Check rank match against slot requirements
            rank_match = False
            for slot in location_slots:
                if rank in slot.get('rank_required', []):
                    rank_match = True
                    break

            # Calculate simple score
            score = 50  # Base score
            if familiarity == "NEW":
                score += 20
            elif familiarity == "HIGH" and location_count > 3:
                score -= 10
            if rank_match:
                score += 15

            score = min(max(score, 0), 100)

            # Build recommendations
            recommendations = []
            considerations = []

            if familiarity == "NEW":
                recommendations.append("Candidate is new to this location")
            elif location_count > 2:
                considerations.append(f"Has been posted to {target_location} {location_count} times before")

            if rank_match:
                recommendations.append("Rank matches slot requirements")
            else:
                considerations.append("Rank does not match specified slot requirements")

            candidates_analysis[name] = {
                "suitability_score": score,
                "location_familiarity": familiarity,
                "recommendations": " ".join(recommendations) if recommendations else "No specific recommendations",
                "considerations": " ".join(considerations) if considerations else "No specific concerns"
            }

        return {
            "candidates": candidates_analysis,
            "overall_summary": f"Analysis based on posting history for {len(candidate_histories)} candidates (LLM unavailable)"
        }

    def generate_llm_scores(
        self,
        deployment_request: Dict[str, Any],
        candidates: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate LLM-based scores for candidates based on partial criteria.

        This method is used when deployment request has incomplete/optional fields.
        The LLM intelligently scores candidates based ONLY on provided fields,
        considering their relative importance.

        Args:
            deployment_request: Partial deployment request (may have None values)
            candidates: List of candidate dictionaries with full details

        Returns:
            Dict with:
            - scores: Dict mapping candidate_id -> score (0-100)
            - explanations: Dict mapping candidate_id -> explanation
            - provided_criteria: List of criteria that were provided
            - missing_criteria: List of criteria that were missing
        """
        # Extract provided criteria (non-None values except request_name)
        provided_criteria = {
            k: v for k, v in deployment_request.items()
            if v is not None and k != 'request_name'
        }

        if not provided_criteria:
            return self._handle_no_criteria(candidates)

        # Build prompt for intelligent scoring
        prompt = self._build_llm_scoring_prompt(deployment_request, candidates, provided_criteria)

        payload = {
            "user_prompt": prompt,
            "system_prompt": (
                "You are an army deployment scoring engine. Given a deployment request with "
                "partial criteria and a list of candidates, score each candidate 0-100 based "
                "ONLY on the provided criteria.\n\n"
                "Key Principles:\n"
                "1. Only consider fields that have values in the deployment request\n"
                "2. Higher scores indicate better match for the provided criteria\n"
                "3. If a criterion is missing (None), ignore it entirely\n"
                "4. Consider relative importance: field_type and experience are usually more important than courses\n"
                "5. Return scores as a JSON object with candidate IDs as keys\n\n"
                "Output format:\n"
                "{\n"
                '  "scores": {"candidate_id_1": 85, "candidate_id_2": 72, ...},\n'
                '  "explanations": {"candidate_id_1": "Brief explanation...", ...}\n'
                "}"
            ),
            "temperature": 0.3,
            "top_p": 0.8,
            "num_predict": 3000,
        }

        try:
            response = requests.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()

            try:
                llm_output = json.loads(result.get("result", "{}"))
                return {
                    "success": True,
                    "scores": llm_output.get("scores", {}),
                    "explanations": llm_output.get("explanations", {}),
                    "provided_criteria": list(provided_criteria.keys()),
                    "missing_criteria": [
                        k for k in deployment_request.keys()
                        if k != 'request_name' and deployment_request[k] is None
                    ]
                }
            except json.JSONDecodeError:
                return self._fallback_llm_scoring(deployment_request, candidates)

        except requests.RequestException:
            return self._fallback_llm_scoring(deployment_request, candidates)

    def _build_llm_scoring_prompt(
        self,
        deployment_request: Dict[str, Any],
        candidates: List[Dict[str, Any]],
        provided_criteria: Dict[str, Any]
    ) -> str:
        """Build prompt for LLM-based scoring with partial criteria"""

        # Criteria section
        criteria_section = "\nPROVIDED CRITERIA:\n"
        for key, value in provided_criteria.items():
            criteria_section += f"- {key}: {value}\n"

        # Missing criteria section
        all_criteria_fields = [
            'location_name', 'field_type', 'required_rank', 'min_experience_years',
            'max_age', 'physical_requirement_level', 'required_courses', 'urgency_level'
        ]
        missing_section = "\nMISSING CRITERIA (will be ignored):\n"
        for key in all_criteria_fields:
            if key not in provided_criteria:
                missing_section += f"- {key}: NOT PROVIDED\n"

        # Candidates section
        candidates_section = "\nCANDIDATES:\n"
        for i, candidate in enumerate(candidates[:20], 1):
            candidates_section += f"""
{i}. {candidate.get('name', 'Unknown')} (ID: {candidate.get('id', 'N/A')})
   - Rank: {candidate.get('rank', 'N/A')}
   - Experience: {candidate.get('experience_years', 0)} years
   - Field Experience: {candidate.get('experience_by_field', {})}
   - Age: {candidate.get('age', 'N/A')}
   - Medical Fitness: {candidate.get('medical_fitness_status', {}).get('overall', 'UNKNOWN')}
   - Last Posting Field: {candidate.get('last_posting_field', 'N/A')}
   - Completed Courses: {len(candidate.get('course_completions', []))} courses
"""

        instructions = """
TASK: Score each candidate 0-100 based ONLY on the provided criteria above.
Ignore any criteria marked as NOT PROVIDED.

Consider:
- If field_type is provided: prioritize candidates with experience in that field
- If min_experience_years is provided: prioritize candidates meeting/exceeding it
- If required_rank is provided: prioritize candidates with matching ranks
- If max_age is provided: prioritize candidates under the limit
- If physical_requirement_level is provided: check medical fitness compatibility

Return JSON with scores and brief explanations for each candidate.
Format:
{
  "scores": {
    "candidate_id_1": 85,
    "candidate_id_2": 72,
    ...
  },
  "explanations": {
    "candidate_id_1": "Strong match due to...",
    "candidate_id_2": "Good fit because...",
    ...
  }
}
"""

        return criteria_section + missing_section + candidates_section + instructions

    def _handle_no_criteria(self, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Handle case when no criteria are provided - return neutral scores"""
        scores = {}
        explanations = {}

        for candidate in candidates:
            candidate_id = candidate.get('id')
            scores[candidate_id] = 50.0  # Neutral score
            explanations[candidate_id] = "No specific criteria provided - all candidates equally suitable"

        return {
            "success": True,
            "scores": scores,
            "explanations": explanations,
            "provided_criteria": [],
            "missing_criteria": ["All criteria were omitted"],
        }

    def _fallback_llm_scoring(
        self,
        deployment_request: Dict[str, Any],
        candidates: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Fallback rule-based scoring when LLM fails"""
        provided_criteria = {
            k: v for k, v in deployment_request.items()
            if v is not None and k != 'request_name'
        }

        scores = {}
        explanations = {}

        for candidate in candidates:
            score = 50.0  # Base score
            explanation_parts = []

            # Field type matching
            if 'field_type' in provided_criteria:
                field_type = provided_criteria['field_type']
                field_exp = candidate.get('experience_by_field', {}).get(field_type, 0)
                if field_exp >= (provided_criteria.get('min_experience_years', 0)):
                    score += 20
                    explanation_parts.append(f"Has {field_exp} years in {field_type}")
                else:
                    score += 10
                    explanation_parts.append(f"Limited experience in {field_type}")

            # Rank matching
            if 'required_rank' in provided_criteria and provided_criteria['required_rank']:
                if candidate.get('rank') in provided_criteria['required_rank']:
                    score += 15
                    explanation_parts.append("Rank matches requirement")

            # Experience matching
            if 'min_experience_years' in provided_criteria:
                if candidate.get('experience_years', 0) >= provided_criteria['min_experience_years']:
                    score += 15
                    explanation_parts.append("Meets experience requirement")

            # Age matching
            if 'max_age' in provided_criteria:
                if candidate.get('age', 99) <= provided_criteria['max_age']:
                    score += 10
                    explanation_parts.append("Within age limit")

            # Medical fitness
            if 'physical_requirement_level' in provided_criteria:
                medical = candidate.get('medical_fitness_status', {}).get('overall', 'UNKNOWN')
                if medical == 'FIT':
                    score += 10
                    explanation_parts.append("Medically fit")

            scores[candidate.get('id')] = min(score, 100)
            explanations[candidate.get('id')] = ". ".join(explanation_parts) if explanation_parts else "Basic match"

        return {
            "success": False,
            "scores": scores,
            "explanations": explanations,
            "provided_criteria": list(provided_criteria.keys()),
            "missing_criteria": ["LLM service unavailable - used fallback scoring"]
        }

    def generate_tie_breaking_analysis(
        self,
        deployment_request: Dict[str, Any],
        tied_candidates: List[Dict[str, Any]],
        primary_criteria: List[str]
    ) -> Dict[str, Any]:
        """
        Generate tie-breaking analysis for candidates with identical scores.

        When candidates have the same score on primary criteria, this method
        analyzes secondary factors to recommend one over the other.

        Args:
            deployment_request: The deployment request criteria
            tied_candidates: Candidates with identical primary scores
            primary_criteria: Criteria that were already evaluated

        Returns:
            Dict with tie-breaking recommendations
        """
        if len(tied_candidates) < 2:
            return {"message": "No tie to break"}

        # Identify secondary criteria not in primary
        all_criteria = ['field_type', 'location_name', 'required_rank', 'min_experience_years',
                       'max_age', 'physical_requirement_level', 'required_courses', 'urgency_level']
        secondary_criteria = [c for c in all_criteria if c not in primary_criteria]

        prompt = f"""
TIE-BREAKING SCENARIO:
{len(tied_candidates)} candidates have identical scores on primary criteria: {', '.join(primary_criteria)}

PRIMARY CRITERIA (already evaluated, same for all):
"""
        for crit in primary_criteria:
            if crit in deployment_request and deployment_request[crit] is not None:
                prompt += f"- {crit}: {deployment_request[crit]}\n"

        prompt += "\nCANDIDATES TO COMPARE:\n"
        for i, candidate in enumerate(tied_candidates, 1):
            prompt += f"""
{i}. {candidate.get('name', 'Unknown')}
   - Total Experience: {candidate.get('experience_years', 0)} years
   - Field Experience: {candidate.get('experience_by_field', {})}
   - Rank: {candidate.get('rank', 'N/A')}
   - Age: {candidate.get('age', 'N/A')}
   - Medical Fitness: {candidate.get('medical_fitness_status', {})}
   - Last Posting Field: {candidate.get('last_posting_field', 'N/A')}
   - Completed Courses: {len(candidate.get('course_completions', []))} courses
"""

        prompt += f"""
SECONDARY CRITERIA TO CONSIDER:
{', '.join(secondary_criteria)}

TASK: Analyze these tied candidates and recommend who should be selected based on:
1. Field rotation needs (who needs a different posting type?)
2. Career development (who would benefit most?)
3. Fairness (who hasn't been deployed recently?)
4. Operational needs (if urgency is high)

Return JSON with:
- recommended_candidate_id: ID of recommended candidate
- reasoning: Detailed explanation of tie-breaking decision
- ranking: Ranking of all tied candidates with reasons
"""

        payload = {
            "user_prompt": prompt,
            "system_prompt": (
                "You are an army deployment analyst breaking ties between equally-qualified candidates. "
                "Consider field rotation, career development, fairness, and operational needs."
            ),
            "temperature": 0.4,
            "num_predict": 2000,
        }

        try:
            response = requests.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()

            try:
                analysis = json.loads(result.get("result", "{}"))
                return {
                    "success": True,
                    "analysis": analysis
                }
            except json.JSONDecodeError:
                return self._fallback_tie_breaking_analysis(tied_candidates)

        except requests.RequestException:
            return self._fallback_tie_breaking_analysis(tied_candidates)

    def _fallback_tie_breaking_analysis(
        self,
        tied_candidates: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Fallback tie-breaking when LLM is unavailable"""
        # Simple rule-based tie-breaking: prefer candidate with more total experience
        sorted_candidates = sorted(
            tied_candidates,
            key=lambda c: c.get('experience_years', 0),
            reverse=True
        )

        recommended = sorted_candidates[0]
        reasoning = f"{recommended.get('name', 'Candidate')} selected based on total experience ({recommended.get('experience_years', 0)} years)"

        return {
            "success": False,
            "analysis": {
                "recommended_candidate_id": recommended.get('id'),
                "reasoning": reasoning,
                "ranking": [
                    {
                        "candidate_id": c.get('id'),
                        "name": c.get('name'),
                        "reason": f"{c.get('experience_years', 0)} years experience"
                    }
                    for c in sorted_candidates
                ]
            }
        }


# Singleton instance
_llm_service = None


def get_llm_service() -> LLMService:
    """Get or create the LLM service singleton"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
