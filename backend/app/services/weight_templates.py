"""
Weight Templates Service
Provides predefined weight templates for recommendation scoring
"""
from app.schemas.weight_config import WeightConfig, WeightTemplate


# Predefined weight templates
WEIGHT_TEMPLATES = [
    WeightTemplate(
        id="standard",
        name="Standard Balanced",
        description="Balanced scoring across all factors for general deployments",
        weights=WeightConfig(
            experience_by_field=0.25,
            rank=0.20,
            field_rotation=0.15,
            age=0.15,
            medical=0.15,
            posting_history=0.05,
            courses=0.05
        ),
        tags=["general", "balanced"]
    ),
    WeightTemplate(
        id="high_altitude_priority",
        name="High Altitude Priority",
        description="Emphasizes experience, medical fitness, and age for high altitude deployments",
        weights=WeightConfig(
            experience_by_field=0.35,  # Higher emphasis on field experience
            rank=0.15,
            field_rotation=0.10,
            age=0.15,
            medical=0.20,              # Higher emphasis on medical
            posting_history=0.03,
            courses=0.02
        ),
        tags=["high_altitude", "medical"]
    ),
    WeightTemplate(
        id="emergency",
        name="Emergency Deployment",
        description="Prioritizes availability, medical fitness, and rank over experience",
        weights=WeightConfig(
            experience_by_field=0.15,
            rank=0.30,                 # Higher emphasis on rank
            field_rotation=0.05,
            age=0.10,
            medical=0.25,              # Critical for emergency
            posting_history=0.05,
            courses=0.10
        ),
        tags=["emergency", "urgent"]
    ),
    WeightTemplate(
        id="training",
        name="Training/Development",
        description="Focuses on field rotation and course completion for development",
        weights=WeightConfig(
            experience_by_field=0.15,
            rank=0.10,
            field_rotation=0.25,       # High rotation preference
            age=0.15,
            medical=0.15,
            posting_history=0.05,
            courses=0.15               # Higher emphasis on courses
        ),
        tags=["training", "development"]
    ),
    WeightTemplate(
        id="experience_focused",
        name="Experience Focused",
        description="Heavily prioritizes field-specific experience for critical roles",
        weights=WeightConfig(
            experience_by_field=0.50,  # Heavy emphasis on experience
            rank=0.15,
            field_rotation=0.10,
            age=0.10,
            medical=0.10,
            posting_history=0.03,
            courses=0.02
        ),
        tags=["experience", "critical"]
    ),
    WeightTemplate(
        id="medical_critical",
        name="Medical Critical",
        description="For roles with high physical demands, emphasizes medical fitness",
        weights=WeightConfig(
            experience_by_field=0.20,
            rank=0.15,
            field_rotation=0.10,
            age=0.10,
            medical=0.35,              # Very high medical emphasis
            posting_history=0.05,
            courses=0.05
        ),
        tags=["medical", "physical"]
    ),
]


def get_all_templates() -> list[WeightTemplate]:
    """Get all available weight templates"""
    return WEIGHT_TEMPLATES


def get_template_by_id(template_id: str) -> WeightTemplate | None:
    """Get a specific template by ID"""
    for template in WEIGHT_TEMPLATES:
        if template.id == template_id:
            return template
    return None


def get_criteria_info() -> dict:
    """Get information about all scoring criteria"""
    return {
        "criteria": [
            {
                "id": "experience_by_field",
                "name": "Experience by Field",
                "description": "Field-specific experience matching the deployment type (HIGH_ALTITUDE, ON_FIELD, PEACE)",
                "default_weight": 0.25,
                "weight_range": [0, 1]
            },
            {
                "id": "rank",
                "name": "Rank",
                "description": "Candidate's rank matching deployment requirements",
                "default_weight": 0.20,
                "weight_range": [0, 1]
            },
            {
                "id": "field_rotation",
                "name": "Field Rotation",
                "description": "Preference for different field from last posting (promotes variety and recovery)",
                "default_weight": 0.15,
                "weight_range": [0, 1]
            },
            {
                "id": "age",
                "name": "Age",
                "description": "Age appropriateness for the field type (younger for high altitude)",
                "default_weight": 0.15,
                "weight_range": [0, 1]
            },
            {
                "id": "medical",
                "name": "Medical Fitness",
                "description": "Meeting physical requirement levels (LOW, MEDIUM, HIGH)",
                "default_weight": 0.15,
                "weight_range": [0, 1]
            },
            {
                "id": "posting_history",
                "name": "Posting History",
                "description": "Variety in location assignments (avoids repeated same location)",
                "default_weight": 0.05,
                "weight_range": [0, 1]
            },
            {
                "id": "courses",
                "name": "Course Completion",
                "description": "Completion of required courses for the deployment",
                "default_weight": 0.05,
                "weight_range": [0, 1]
            }
        ]
    }
