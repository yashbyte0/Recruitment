/**
 * TypeScript Type Definitions
 */

// Weight Configuration Types
export interface WeightConfig {
  experience_by_field: number;
  rank: number;
  field_rotation: number;
  age: number;
  medical: number;
  posting_history: number;
  courses: number;
}

export interface WeightTemplate {
  id: string;
  name: string;
  description: string;
  weights: WeightConfig;
  tags: string[];
}

export interface CriteriaInfo {
  id: string;
  name: string;
  description: string;
  default_weight: number;
  weight_range: [number, number];
}

export interface WeightConfigResponse {
  templates: WeightTemplate[];
  criteria_info: {
    criteria: CriteriaInfo[];
  };
}

export interface Candidate {
  id: string;
  name: string;
  date_of_birth?: string; // ISO date string
  age?: number;
  rank: ArmyRank;
  experience_years: number;
  experience_by_field?: {
    HIGH_ALTITUDE: number;
    ON_FIELD: number;
    PEACE: number;
  };
  current_status: CandidateStatus;
  medical_fitness_status: Record<string, any>;
  preferred_fields: FieldType[];
  medical_contraindications: FieldType[];
  last_posting_field?: FieldType;
  last_posting_date?: string;
  created_at: string;
  updated_at: string;
}

export interface CandidateCreateInput {
  name: string;
  date_of_birth?: string;
  rank: ArmyRank;
  experience_years?: number;
  experience_by_field?: {
    HIGH_ALTITUDE: number;
    ON_FIELD: number;
    PEACE: number;
  };
  current_status?: CandidateStatus;
  medical_fitness_status?: Record<string, any>;
  preferred_fields?: FieldType[];
  medical_contraindications?: FieldType[];
}

export interface Course {
  course_id: string;
  course_name: string;
  course_duration: number;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Course Completion Types
export interface CourseCompletion {
  id: string;
  candidate_id: string;
  course_id: string;
  completion_date: string;
  grade_achieved?: string | null;
  completion_percentage: number;
  created_at: string;
}

export interface CourseCompletionCreateInput {
  course_id: string;
  completion_date: string;
  grade_achieved?: string;
  completion_percentage: number;
}

export interface CourseCompletionUpdateInput {
  grade_achieved?: string;
  completion_percentage?: number;
}

export interface CourseWithDetails extends Course {
  completions?: CourseCompletion[];
}

export interface CourseCreateInput {
  course_name: string;
  course_duration: number;
  description?: string;
  is_active?: boolean;
}

export interface CourseUpdateInput {
  course_name?: string;
  course_duration?: number;
  description?: string;
  is_active?: boolean;
}

export interface CandidateUpdateInput {
  name?: string;
  date_of_birth?: string;
  rank?: ArmyRank;
  experience_years?: number;
  experience_by_field?: {
    HIGH_ALTITUDE: number;
    ON_FIELD: number;
    PEACE: number;
  };
  current_status?: CandidateStatus;
  medical_fitness_status?: Record<string, any>;
  preferred_fields?: FieldType[];
  medical_contraindications?: FieldType[];
}

export interface Posting {
  id: string;
  candidate_id: string;
  location_name: string;
  field_type: FieldType;
  start_date: string;
  end_date: string | null;
  is_active: boolean;
  created_at: string;
}

export interface DeploymentRequest {
  id: string;
  request_name: string;
  location_name: string | null;
  field_type: FieldType | null;
  required_rank: string[];
  min_experience_years: number | null;
  max_age: number | null;
  physical_requirement_level: PhysicalRequirementLevel | null;
  required_courses: string[];
  urgency_level: UrgencyLevel | null;
  status: DeploymentStatus;
  requested_by: string | null;
  weight_config?: WeightConfig | null;
  required_by?: string | null;
  created_at: string;
  updated_at: string;
}

export interface DeploymentRequestCreateInput {
  request_name: string;  // Only required field
  location_name?: string | null;
  field_type?: FieldType | null;
  required_rank?: string[];
  min_experience_years?: number | null;
  max_age?: number | null;
  physical_requirement_level?: PhysicalRequirementLevel | null;
  required_courses?: string[];
  urgency_level?: UrgencyLevel | null;
  requested_by?: string | null;
  weight_config?: WeightConfig | null;
  required_by?: string | null;
}

export interface DeploymentRecommendation {
  id: string;
  deployment_request_id: string;
  candidate_id: string;
  match_score: number;
  match_reasons: Record<string, any>;
  created_at: string;
  candidate?: {
    id: string;
    name: string;
    rank: string;
    experience_years: number;
    age: number;
    current_status: string;
  };
}

export interface LocationSlot {
  id: string;
  location_name: string;
  field_type: FieldType;
  slots_available: number;
  rank_required: string[];
  priority: UrgencyLevel;
  valid_from: string;
  valid_until?: string | null;
  is_active: boolean;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface LocationSlotCreateInput {
  location_name: string;
  field_type: FieldType;
  slots_available?: number;
  rank_required?: string[];
  priority?: UrgencyLevel;
  valid_from: string;
  valid_until?: string | null;
  is_active?: boolean;
  notes?: string | null;
}

export interface LocationSlotSummary {
  location_name: string;
  field_type: string;
  total_slots: number;
  available_slots: number;
  required_ranks: string[];
}

export interface LocationDemandAnalysis {
  location_name: string;
  field_type: string;
  avg_posting_duration_months: number;
  total_postings: number;
  rank_distribution: Record<string, number>;
  demand_trend: 'increasing' | 'stable' | 'decreasing';
}

export enum ArmyRank {
  SEPOY = 'SEPOY',
  LANCE_NAIK = 'LANCE_NAIK',
  NAIK = 'NAIK',
  HAVILDAR = 'HAVILDAR',
  NAIB_SUBEDAR = 'NAIB_SUBEDAR',
  SUBEDAR = 'SUBEDAR',
  SUBEDAR_MAJOR = 'SUBEDAR_MAJOR',
  LIEUTENANT = 'LIEUTENANT',
  CAPTAIN = 'CAPTAIN',
  MAJOR = 'MAJOR',
  LIEUTENANT_COLONEL = 'LIEUTENANT_COLONEL',
  COLONEL = 'COLONEL',
  BRIGADIER = 'BRIGADIER',
  MAJOR_GENERAL = 'MAJOR_GENERAL',
  LIEUTENANT_GENERAL = 'LIEUTENANT_GENERAL',
  GENERAL = 'GENERAL',
}

export enum CandidateStatus {
  AVAILABLE = 'AVAILABLE',
  DEPLOYED = 'DEPLOYED',
  ON_LEAVE = 'ON_LEAVE',
  MEDICAL = 'MEDICAL',
  RETIRED = 'RETIRED',
}

export enum FieldType {
  HIGH_ALTITUDE = 'HIGH_ALTITUDE',
  ON_FIELD = 'ON_FIELD',
  PEACE = 'PEACE',
}

export enum PhysicalRequirementLevel {
  LOW = 'LOW',
  MEDIUM = 'MEDIUM',
  HIGH = 'HIGH',
}

export enum UrgencyLevel {
  LOW = 'LOW',
  MEDIUM = 'MEDIUM',
  HIGH = 'HIGH',
  CRITICAL = 'CRITICAL',
}

export enum DeploymentStatus {
  PENDING = 'PENDING',
  IN_PROGRESS = 'IN_PROGRESS',
  COMPLETED = 'COMPLETED',
  CANCELLED = 'CANCELLED',
}
