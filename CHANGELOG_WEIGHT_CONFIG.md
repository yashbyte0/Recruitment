# Changelog - Weight Configuration & LLM Beneficial Areas Analysis

**Date**: 2025-01-26
**Session**: Deployment/LLM Enhancements

## Overview

This session implemented a comprehensive weight configuration system for candidate recommendation scoring and added LLM-powered beneficial areas analysis with critical thinking capabilities.

---

## Database Changes

### Migration: `002_add_weight_config.up.sql`

Added `weight_config` JSONB column to `deployment_requests` table to store custom scoring weights per deployment.

```sql
ALTER TABLE deployment_requests ADD COLUMN IF NOT EXISTS weight_config JSONB;
```

---

## Backend Changes

### 1. New Files Created

#### `/backend/app/schemas/weight_config.py`
- **WeightConfig**: Schema for 7-factor weight configuration (experience_by_field, rank, field_rotation, age, medical, posting_history, courses)
- **WeightTemplate**: Schema for predefined weight templates
- **WeightConfigResponse**: Response schema containing templates and criteria info

#### `/backend/app/services/weight_templates.py`
- **6 Predefined Weight Templates**:
  - `standard` - Balanced scoring (25/20/15/15/15/5/5)
  - `high_altitude_priority` - Emphasizes experience (35%) and medical (20%)
  - `emergency` - Prioritizes rank (30%) and medical (25%)
  - `training` - Focuses on field rotation (25%) and courses (15%)
  - `experience_focused` - Heavily prioritizes field experience (50%)
  - `medical_critical` - Emphasizes medical fitness (35%)

#### `/backend/app/api/weight_config.py`
- `GET /api/weight-config` - Get all templates and criteria info
- `GET /api/weight-config/templates` - Get all weight templates
- `GET /api/weight-config/templates/{id}` - Get specific template
- `GET /api/weight-config/criteria` - Get criteria information

### 2. Modified Files

#### `/backend/app/models/deployment.py`
- Added `weight_config` JSONB column to `DeploymentRequest` model
- Added import for `JSONB` from sqlalchemy.dialects.postgresql

#### `/backend/app/schemas/deployment.py`
- Added `WeightConfig` import
- Added `weight_config: Optional[WeightConfig]` to `DeploymentRequestBase`
- Added `weight_config` to `DeploymentRequestUpdate`
- Added `weight_config` to `DeploymentRequestResponse`

#### `/backend/app/services/recommendation_engine.py`
- Modified `__init__()` to accept optional `custom_weights` parameter
- Updated `generate_recommendations()` to use custom weights from deployment request
- Updated `generate_recommendations_with_llm()` to use custom weights and pass to LLM
- Weight config is now read from deployment request and applied to scoring

#### `/backend/app/services/llm_service.py`
- Added `generate_beneficial_areas_analysis()` method for critical thinking analysis
- Added `_build_beneficial_areas_prompt()` method to construct detailed prompts
- Added `_create_fallback_beneficial_analysis()` for LLM failure scenarios
- LLM now analyzes score trade-offs, scenario-based recommendations, and weight impact

#### `/backend/app/api/recommendations.py`
- Added `GET /{request_id}/beneficial-areas` endpoint
- Provides LLM-based critical thinking analysis of candidate scores
- Returns: summary, score_analysis, candidate_insights, scenario_recommendations, critical_findings

#### `/backend/app/main.py`
- Added `weight_config` router import
- Registered `weight_config.router` at `/api/weight-config`

---

## Frontend Changes

### 1. Type Definitions (`/frontend/src/lib/types.ts`)

**New Types Added:**
```typescript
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

export interface WeightConfigResponse {
  templates: WeightTemplate[];
  criteria_info: { criteria: CriteriaInfo[] };
}
```

**Updated Types:**
- `DeploymentRequest` - Added `weight_config?: WeightConfig | null`
- `DeploymentRequestCreateInput` - Added `weight_config?: WeightConfig | null`

### 2. API Client (`/frontend/src/lib/api.ts`)

**New API Methods:**
```typescript
export const weightConfigApi = {
  getAll: () => apiRequest('/api/weight-config'),
  getTemplates: () => apiRequest('/api/weight-config/templates'),
  getTemplate: (templateId: string) =>
    apiRequest(`/api/weight-config/templates/${templateId}`),
  getCriteria: () => apiRequest('/api/weight-config/criteria'),
};

export const recommendationsApi = {
  // ... existing methods
  beneficialAreas: (requestId: string) =>
    apiRequest(`/api/recommendations/${requestId}/beneficial-areas`),
};
```

### 3. Deployment Form (`/frontend/src/app/deployments/create/page.tsx`)

**New Components:**
- `WeightSlider` - Range slider for adjusting individual weight factors (0-100%)

**New Features:**
1. **Field Type Auto-Fill** - Selecting field type auto-populates:
   - Physical Requirement Level (HIGH_ALTITUDE→High, PEACE→Low, ON_FIELD→Medium)
   - Min Experience Years (HIGH_ALTITUDE→5, ON_FIELD→3, PEACE→1)
   - Max Age (HIGH_ALTITUDE→45, ON_FIELD→52, PEACE→60)
   - Weight Template (auto-selects appropriate template)

2. **Weight Configuration Section:**
   - Template selector dropdown
   - "Customize Weights" toggle button
   - 7 individual weight sliders for fine-tuning

3. **State Management:**
   - `weightTemplates` - Stores available templates
   - `selectedTemplate` - Currently selected template
   - `customWeights` - Customized weight values
   - `showCustomWeights` - Toggle for custom weight UI

---

## Migration Instructions

### Using Docker (PostgreSQL in container):

```bash
# Copy migration to container
docker cp 002_add_weight_config.up.sql <postgres_container_id>:/tmp/

# Execute migration
docker exec -it <postgres_container_id> psql -U postgres -d candidate_deployment -f /tmp/002_add_weight_config.up.sql

# Cleanup
docker exec -it <postgres_container_id> rm /tmp/002_add_weight_config.up.sql
```

### Direct execution (if running locally):

```bash
cd /home/sttl/project/candidate_deployment/backend
psql -h localhost -U postgres -d candidate_deployment -f migrations/002_add_weight_config.up.sql
```

### Rollback (if needed):

```bash
psql -h localhost -U postgres -d candidate_deployment -f migrations/002_add_weight_config.down.sql
```

---

## API Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/weight-config` | Get all templates and criteria info |
| GET | `/api/weight-config/templates` | Get all weight templates |
| GET | `/api/weight-config/templates/{id}` | Get specific template |
| GET | `/api/weight-config/criteria` | Get scoring criteria info |
| GET | `/api/recommendations/{request_id}/beneficial-areas` | Get LLM beneficial areas analysis |

---

## Weight Templates Reference

| Template ID | Name | Experience | Rank | Rotation | Age | Medical | Posting | Courses |
|--------------|------|------------|------|----------|-----|--------|---------|---------|
| standard | Standard Balanced | 25% | 20% | 15% | 15% | 15% | 5% | 5% |
| high_altitude_priority | High Altitude Priority | 35% | 15% | 10% | 15% | 20% | 3% | 2% |
| emergency | Emergency Deployment | 15% | 30% | 5% | 10% | 25% | 5% | 10% |
| training | Training/Development | 15% | 10% | 25% | 15% | 15% | 5% | 15% |
| experience_focused | Experience Focused | 50% | 15% | 10% | 10% | 10% | 3% | 2% |
| medical_critical | Medical Critical | 20% | 15% | 10% | 10% | 35% | 5% | 5% |

---

## Field Type Auto-Fill Presets

| Field Type | Physical Requirement | Min Experience | Max Age | Recommended Template |
|------------|---------------------|----------------|---------|---------------------|
| HIGH_ALTITUDE | HIGH | 5 years | 45 | high_altitude_priority |
| ON_FIELD | MEDIUM | 3 years | 52 | standard |
| PEACE | LOW | 1 year | 60 | standard |

---

## Testing Checklist

- [ ] Verify weight templates API returns all 6 templates
- [ ] Test field type auto-fill on deployment form
- [ ] Create deployment request with custom weights
- [ ] Verify recommendations use custom weights
- [ ] Test beneficial areas analysis endpoint
- [ ] Verify LLM integration works correctly

---

## Files Changed Summary

### Created:
- `/backend/app/schemas/weight_config.py`
- `/backend/app/services/weight_templates.py`
- `/backend/app/api/weight_config.py`
- `/backend/migrations/002_add_weight_config.up.sql`
- `/backend/migrations/002_add_weight_config.down.sql`

### Modified:
- `/backend/app/models/deployment.py`
- `/backend/app/schemas/deployment.py`
- `/backend/app/services/recommendation_engine.py`
- `/backend/app/services/llm_service.py`
- `/backend/app/api/recommendations.py`
- `/backend/app/main.py`
- `/frontend/src/lib/types.ts`
- `/frontend/src/lib/api.ts`
- `/frontend/src/app/deployments/create/page.tsx`

---

## Notes

- Custom weights are stored as JSONB in the database
- If no custom weights are provided, default weights from `config.py` are used
- LLM beneficial areas analysis includes fallback logic if LLM service is unavailable
- Weight normalization is handled at the recommendation engine level
- The 7-factor scoring system remains consistent: experience_by_field (25%), rank (20%), field_rotation (15%), age (15%), medical (15%), posting_history (5%), courses (5%)
