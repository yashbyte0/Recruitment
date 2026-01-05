"""
Enum definitions for SQLAlchemy
"""
import enum


class ArmyRankEnum(str, enum.Enum):
    SEPOY = "SEPOY"
    LANCE_NAIK = "LANCE_NAIK"
    NAIK = "NAIK"
    HAVILDAR = "HAVILDAR"
    NAIB_SUBEDAR = "NAIB_SUBEDAR"
    SUBEDAR = "SUBEDAR"
    SUBEDAR_MAJOR = "SUBEDAR_MAJOR"
    LIEUTENANT = "LIEUTENANT"
    CAPTAIN = "CAPTAIN"
    MAJOR = "MAJOR"
    LIEUTENANT_COLONEL = "LIEUTENANT_COLONEL"
    COLONEL = "COLONEL"
    BRIGADIER = "BRIGADIER"
    MAJOR_GENERAL = "MAJOR_GENERAL"
    LIEUTENANT_GENERAL = "LIEUTENANT_GENERAL"
    GENERAL = "GENERAL"


class CandidateStatusEnum(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    DEPLOYED = "DEPLOYED"
    ON_LEAVE = "ON_LEAVE"
    MEDICAL = "MEDICAL"
    RETIRED = "RETIRED"


class FieldTypeEnum(str, enum.Enum):
    HIGH_ALTITUDE = "HIGH_ALTITUDE"
    ON_FIELD = "ON_FIELD"
    PEACE = "PEACE"


class PhysicalRequirementLevelEnum(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class UrgencyLevelEnum(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DeploymentStatusEnum(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
