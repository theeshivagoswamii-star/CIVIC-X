export type RoleName =
  | "citizen"
  | "department_officer"
  | "field_worker"
  | "municipal_admin"
  | "ngo_observer"
  | "researcher"
  | "super_admin";

export interface User {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  status: string;
  preferred_language: string;
  roles: RoleName[];
  created_at: string;
}

export interface Issue {
  id: string;
  issue_code: string;
  title: string;
  description: string;
  category_name: string;
  subcategory_name?: string | null;
  priority: "low" | "medium" | "high" | "critical";
  status: string;
  latitude?: number | null;
  longitude?: number | null;
  address?: string | null;
  city: string;
  state_code: string;
  country_code: string;
  is_anonymous_public: boolean;
  department_id?: string | null;
  department_name?: string | null;
  master_issue_id?: string | null;
  reported_by_name: string;
  ai_confidence?: number | null;
  ai_summary?: string | null;
  ai_provider_mode?: string | null;
  human_review_required: boolean;
  supporter_count: number;
  sla_ack_due_at?: string | null;
  sla_resolve_due_at?: string | null;
  acknowledged_at?: string | null;
  resolved_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface IssueDetail extends Issue {
  media: Array<{
    id: string;
    media_type: string;
    original_filename: string;
    mime_type: string;
    size_bytes: number;
    url: string;
    ai_analysis_json?: Record<string, unknown> | null;
    created_at: string;
  }>;
  history: Array<{
    id: string;
    previous_status?: string | null;
    new_status: string;
    changed_by?: string | null;
    remarks?: string | null;
    created_at: string;
  }>;
  work_orders: Array<{
    id: string;
    issue_id: string;
    department_id: string;
    assigned_worker_id: string;
    description: string;
    status: string;
    started_at?: string | null;
    completed_at?: string | null;
    created_at: string;
  }>;
  evidence: Array<{
    id: string;
    evidence_type: string;
    notes?: string | null;
    latitude?: number | null;
    longitude?: number | null;
    submitted_at: string;
  }>;
  sdg_mappings: Array<{
    sdg_goal: string;
    sdg_title: string;
    sdg_target: string;
    explanation: string;
    confidence_score: number;
    methodology: string;
  }>;
  duplicate_candidates: Array<{
    id: string;
    master_issue_id: string;
    duplicate_issue_id: string;
    confidence_score: number;
    review_status: string;
    similarity_breakdown?: Record<string, unknown>;
  }>;
}

export interface Department {
  id: string;
  name: string;
  code: string;
  category: string;
  organization_id: string;
  organization_name?: string | null;
  city?: string | null;
}

export interface PlatformAnalytics {
  total_issues: number;
  resolved_issues: number;
  pending_issues: number;
  overdue_issues: number;
  disputed_or_reopened: number;
  verified_resolution_pct: number;
  avg_acknowledgement_hours: number;
  avg_resolution_hours: number;
  citizen_satisfaction_avg: number;
  status_distribution: Record<string, number>;
  priority_distribution: Record<string, number>;
  trends: Array<{ date: string; reported: number; resolved: number }>;
}

