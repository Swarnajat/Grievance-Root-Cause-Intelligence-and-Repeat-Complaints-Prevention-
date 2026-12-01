import type {
  AuditLogResponse,
  ClusterItem,
  DashboardOverviewResponse,
  DataImportJobResponse,
  GeographicHotspotsResponse,
  GrievanceListResponse,
  ImpactTrackerResponse,
  InterventionPriority,
  InterventionResponse,
  InterventionStatus,
  LoginResponse,
  ModelVersionResponse,
  ReferenceDataResponse,
  RepeatAnalyticsResponse,
  ReviewDecision,
  RootCauseHypothesisResponse,
  UserProfile,
} from '../types';

const API_BASE = '/api/v1';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function getStoredToken(): string | null {
  return sessionStorage.getItem('jd_token');
}

function getStoredCsrf(): string | null {
  return sessionStorage.getItem('jd_csrf');
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  isFormData = false
): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getStoredToken();
  const csrf = getStoredCsrf();

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (csrf && options.method && !['GET', 'HEAD'].includes(options.method)) {
    headers.set('X-CSRF-Token', csrf);
  }
  if (!isFormData && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: 'include',
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const payload = (await res.json()) as { detail?: string };
      if (payload.detail) detail = payload.detail;
    } catch {
      // keep generic error
    }
    throw new ApiError(res.status, detail);
  }

  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('text/markdown') || contentType.includes('text/plain')) {
    return (await res.text()) as unknown as T;
  }
  return (await res.json()) as T;
}

function buildQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') {
      qs.set(k, String(v));
    }
  });
  const str = qs.toString();
  return str ? `?${str}` : '';
}

export const apiClient = {
  login: (username: string, password: string) =>
    request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  me: () => request<UserProfile>('/auth/me'),

  referenceData: () => request<ReferenceDataResponse>('/reference-data'),

  dashboardOverview: (params: {
    department_id?: string;
    district_id?: string;
    date_from?: string;
    date_to?: string;
  }) => request<DashboardOverviewResponse>(`/dashboard/overview${buildQuery(params)}`),

  grievances: (params: {
    search?: string;
    department_id?: string;
    district_id?: string;
    category_id?: string;
    status?: string;
    language?: string;
    is_repeat?: string;
    repeat_type?: string;
    cluster_id?: string;
    date_from?: string;
    date_to?: string;
    page?: number;
    page_size?: number;
  }) => request<GrievanceListResponse>(`/grievances${buildQuery(params)}`),

  clusters: (params: { department_id?: string; district_id?: string }) =>
    request<ClusterItem[]>(`/clusters${buildQuery(params)}`),

  rootCauses: (params: {
    department_id?: string;
    district_id?: string;
    verification_status?: string;
    cluster_id?: string;
  }) => request<RootCauseHypothesisResponse[]>(`/root-causes${buildQuery(params)}`),

  reviewHypothesis: (
    hypothesisId: string,
    payload: {
      decision: ReviewDecision;
      justification: string;
      amended_description?: string;
    }
  ) =>
    request<RootCauseHypothesisResponse>(`/root-causes/${hypothesisId}/review`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  exportHypothesisReport: (hypothesisId: string) =>
    request<string>(`/root-causes/${hypothesisId}/report`),

  repeatAnalytics: (params: { department_id?: string; district_id?: string }) =>
    request<RepeatAnalyticsResponse>(`/analytics/repeat-complaints${buildQuery(params)}`),

  geographicHotspots: (params: {
    department_id?: string;
    district_id?: string;
    category_id?: string;
  }) => request<GeographicHotspotsResponse>(`/analytics/geographic-hotspots${buildQuery(params)}`),

  impactTracker: (params: { department_id?: string; district_id?: string }) =>
    request<ImpactTrackerResponse>(`/analytics/impact-tracker${buildQuery(params)}`),

  interventions: (params: {
    department_id?: string;
    district_id?: string;
    status?: string;
  }) => request<InterventionResponse[]>(`/interventions${buildQuery(params)}`),

  createIntervention: (payload: {
    hypothesis_id: string;
    title: string;
    problem_summary: string;
    recommended_action: string;
    priority: InterventionPriority;
    verification_process: string;
    expected_outcome: string;
    monitoring_period_days: number;
  }) =>
    request<InterventionResponse>('/interventions', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateIntervention: (
    id: string,
    payload: {
      status?: InterventionStatus;
      notes: string;
      evidence_reference?: string;
      assigned_to_name?: string;
      assigned_to_role?: string;
      due_date?: string;
      post_repeat_count?: number;
    }
  ) =>
    request<InterventionResponse>(`/interventions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  uploadCsv: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<DataImportJobResponse>(
      '/data/import',
      { method: 'POST', body: form },
      true
    );
  },

  importJobs: () => request<DataImportJobResponse[]>('/data/imports'),
  modelVersions: () => request<ModelVersionResponse[]>('/models/versions'),
  auditLogs: (limit = 60) => request<AuditLogResponse[]>(`/audit-logs?limit=${limit}`),
};
