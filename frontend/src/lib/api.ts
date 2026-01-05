/**
 * API Client for Candidate Deployment System
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8002';

export interface ApiResponse<T> {
  data?: T;
  error?: string;
  message?: string;
}

// Helper function for API calls
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const url = `${API_BASE_URL}${endpoint}`;

  const defaultHeaders: HeadersInit = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  try {
    const response = await fetch(url, {
      ...options,
      headers: defaultHeaders,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
      return { error: error.detail || 'An error occurred' };
    }

    const data = await response.json();
    return { data };
  } catch (error) {
    return { error: 'Network error or server unavailable' };
  }
}

// Enum definitions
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

// Candidates API
export const candidatesApi = {
  list: (params?: { skip?: number; limit?: number; status?: string }) =>
    apiRequest(`/api/candidates${params ? `?${new URLSearchParams(params as any)}` : ''}`),

  get: (id: string) =>
    apiRequest(`/api/candidates/${id}`),

  create: (data: any) =>
    apiRequest('/api/candidates', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: any) =>
    apiRequest(`/api/candidates/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    apiRequest(`/api/candidates/${id}`, { method: 'DELETE' }),

  bulkImport: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return apiRequest('/api/candidates/bulk-import', {
      method: 'POST',
      headers: {},
      body: formData,
    });
  },

  search: (params: any) =>
    apiRequest(`/api/candidates/search/available?${new URLSearchParams(params)}`),

  recalculate: (id: string) =>
    apiRequest(`/api/candidates/${id}/recalculate`, {
      method: 'POST',
    }),

  getFieldExperience: (id: string) =>
    apiRequest(`/api/candidates/${id}/field-experience`),
};

// Courses API
export const coursesApi = {
  list: () => apiRequest('/api/courses'),
  get: (id: string) => apiRequest(`/api/courses/${id}`),
  create: (data: any) =>
    apiRequest('/api/courses', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: string, data: any) =>
    apiRequest(`/api/courses/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  delete: (id: string) => apiRequest(`/api/courses/${id}`, { method: 'DELETE' }),

  // Course Completions
  getCandidateCompletions: (candidateId: string) =>
    apiRequest(`/api/courses/candidate/${candidateId}`),

  addCompletion: (candidateId: string, data: any) =>
    apiRequest(`/api/courses/candidate/${candidateId}/courses`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateCompletion: (candidateId: string, completionId: string, data: any) =>
    apiRequest(`/api/courses/candidate/${candidateId}/courses/${completionId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  deleteCompletion: (candidateId: string, completionId: string) =>
    apiRequest(`/api/courses/candidate/${candidateId}/courses/${completionId}`, { method: 'DELETE' }),
};

// Deployment Requests API
export const deploymentsApi = {
  list: () => apiRequest('/api/deployment-requests'),
  get: (id: string) => apiRequest(`/api/deployment-requests/${id}`),
  create: (data: any) =>
    apiRequest('/api/deployment-requests', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: string, data: any) =>
    apiRequest(`/api/deployment-requests/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  updateStatus: (id: string, status: string) =>
    apiRequest(`/api/deployment-requests/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  delete: (id: string) =>
    apiRequest(`/api/deployment-requests/${id}`, { method: 'DELETE' }),
};

// Recommendations API
export const recommendationsApi = {
  generate: (requestId: string) =>
    apiRequest(`/api/recommendations/generate/${requestId}`, {
      method: 'POST',
    }),
  get: (requestId: string) =>
    apiRequest(`/api/recommendations/request/${requestId}`),
  beneficialAreas: (requestId: string) =>
    apiRequest(`/api/recommendations/${requestId}/beneficial-areas`),
};

// Weight Configuration API
export const weightConfigApi = {
  getAll: () => apiRequest('/api/weight-config'),
  getTemplates: () => apiRequest('/api/weight-config/templates'),
  getTemplate: (templateId: string) =>
    apiRequest(`/api/weight-config/templates/${templateId}`),
  getCriteria: () => apiRequest('/api/weight-config/criteria'),
};

// Postings API
export const postingsApi = {
  list: (candidateId?: string) =>
    apiRequest(`/api/postings${candidateId ? `?candidate_id=${candidateId}` : ''}`),
  create: (data: any) =>
    apiRequest('/api/postings', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  history: (candidateId: string) =>
    apiRequest(`/api/postings/candidate/${candidateId}/history`),
};

// Location Slots API
export const locationSlotsApi = {
  list: (params?: { location_name?: string; field_type?: string; is_active?: boolean }) =>
    apiRequest(`/api/location-slots${params ? `?${new URLSearchParams(params as any)}` : ''}`),
  get: (id: string) => apiRequest(`/api/location-slots/${id}`),
  create: (data: any) =>
    apiRequest('/api/location-slots', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: string, data: any) =>
    apiRequest(`/api/location-slots/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  delete: (id: string) =>
    apiRequest(`/api/location-slots/${id}`, { method: 'DELETE' }),
  getSummary: (locationName?: string) =>
    apiRequest(`/api/location-slots/summary${locationName ? `?location_name=${locationName}` : ''}`),
  getDemandAnalysis: (locationName: string, years?: number) =>
    apiRequest(`/api/location-slots/demand/${locationName}${years ? `?years=${years}` : ''}`),
  predictDemand: (locationName: string, fieldType: string) =>
    apiRequest(`/api/location-slots/predict/${locationName}/${fieldType}`),
};

export const healthApi = {
  check: () => apiRequest('/health'),
};

// Re-export types from types.ts for convenience
export {
  PhysicalRequirementLevel,
  UrgencyLevel,
  DeploymentStatus,
} from './types';
