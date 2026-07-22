export type ConnSt = "disconnected" | "connecting" | "connected";
export type PipelineTab = "all" | "hot" | "found" | "evaluated" | "generated" | "applied" | "discarded";
export type PipelineViewId =
  | "pipeline"
  | "pipeline-hot"
  | "pipeline-found"
  | "pipeline-evaluated"
  | "pipeline-generated"
  | "pipeline-applied"
  | "pipeline-discarded";
export type View = "sales-dashboard" | "sales-leads" | "sales-pipeline" | "sales-campaigns" | "agency-profile" | "sales-activity" | "apply" | "dashboard" | PipelineViewId | "graph" | "activity" | "profile" | "ingestion";
export type LeadSort = "recommended" | "newest" | "signal" | "match" | "company";
export type SeniorityFilter = "all" | "beginner" | "fresher" | "junior" | "mid" | "senior" | "unknown";

export interface KeywordCoverage {
  jd_terms?: string[];
  covered_terms?: string[];
  missing_terms?: string[];
  incorporated_terms?: string[];
  coverage_pct?: number;
}

export interface ContactLookup {
  status?: string;
  domain?: string;
  message?: string;
  primary_contact?: {
    name?: string;
    first_name?: string;
    title?: string;
    email?: string;
    linkedin_url?: string;
    confidence?: number;
    personalized_email?: string;
  };
  contacts?: {
    name?: string;
    title?: string;
    email?: string;
    linkedin_url?: string;
    confidence?: number;
  }[];
}

export interface Lead {
  job_id: string; title: string; company: string;
  url: string; platform: string; status: string; asset: string;
  resume_asset?: string; cover_letter_asset?: string; selected_projects?: string[];
  resume_version?: number;
  keyword_coverage?: KeywordCoverage;
  contact_lookup?: ContactLookup;
  score: number; reason: string; match_points: string[]; gaps?: string[];
  description?: string; kind?: string; budget?: string;
  signal_score?: number; signal_reason?: string; signal_tags?: string[];
  base_signal_score?: number; learning_delta?: number; learning_reason?: string;
  outreach_reply?: string; outreach_dm?: string; outreach_email?: string; proposal_draft?: string;
  fit_bullets?: string[]; followup_sequence?: string[]; proof_snippet?: string;
  tech_stack?: string[]; location?: string; urgency?: string;
  seniority_level?: string;
  lead_quality_score?: number; lead_quality_reason?: string;
  source_meta?: Record<string, any>; feedback?: string; feedback_note?: string;
  followup_due_at?: string; last_contacted_at?: string;
  events?: { action: string; ts: string }[];
}
export interface GraphStats {
  candidate: number; skill: number; project: number;
  experience: number; joblead: number;
  available?: boolean; status?: "live" | "degraded"; error?: string;
  loading?: boolean; loaded?: boolean; request_error?: string;
  sync?: { status?: string; synced?: number; refreshed_at?: string; error?: string };
  graph?: {
    nodes: { id: string; label: string; type: string; subtitle?: string }[];
    edges: { source: string; target: string; type: string }[];
    available?: boolean;
    error?: string;
  };
  embedding?: {
    available?: boolean;
    points: { id: string; label: string; type: string; x: number; y: number; z?: number }[];
    error?: string;
  };
}
export interface LogLine {
  id: number; ts: string; msg: string; src: string;
  kind: "heartbeat" | "agent" | "system";
}

export type ApiFetchOptions = RequestInit & {
  timeoutMs?: number;
};

export type ApiFetch = (path: string, opts?: ApiFetchOptions) => Promise<Response>;

export type OpportunityStage =
  | "discovered" | "enriched" | "audited" | "qualified" | "drafted" | "approved"
  | "contacted" | "replied" | "meeting_booked" | "proposal_sent" | "negotiation"
  | "won" | "lost" | "nurture" | "disqualified" | "do_not_contact";

export interface SalesAccount {
  account_id: string;
  name: string;
  canonical_domain: string;
  website_url: string;
  industry: string;
  description: string;
  country: string;
  region: string;
  city: string;
  employee_range: string;
  revenue_range: string;
  business_type: string;
  funding_stage: string;
  technologies: string[];
  source_refs: Record<string, unknown>[];
  data_confidence: number;
  account_status: string;
  first_seen_at: string;
  last_enriched_at: string;
}

export interface SalesOpportunity {
  opportunity_id: string;
  account_id: string;
  playbook_id: string;
  owner_id: string;
  name: string;
  service_line: string;
  problem_summary: string;
  trigger_summary: string;
  estimated_value: number;
  currency: string;
  fit_score: number;
  need_score: number;
  timing_score: number;
  reachability_score: number;
  total_score: number;
  score_reason: string;
  matched_case_studies: string[];
  stage: OpportunityStage;
  probability: number;
  next_action: string;
  next_action_due_at: string;
  created_at: string;
  updated_at: string;
}

export interface AgencyProfile {
  agency_id: string;
  name: string;
  summary: string;
  website: string;
  locations: string[];
  time_zones: string[];
  services: string[];
  technologies: string[];
  industries: string[];
  preferred_markets: string[];
  minimum_project_value: number;
  preferred_project_value: number;
  currencies: string[];
  delivery_capacity: string;
  engagement_models: string[];
  differentiators: string[];
  exclusions: string[];
}

export interface CaseStudy {
  case_study_id: string;
  agency_id: string;
  title: string;
  client_name: string;
  industry: string;
  problem: string;
  solution: string;
  services: string[];
  technologies: string[];
  measured_outcomes: string[];
  reference_url: string;
  approved_for_outreach: boolean;
}

export interface SalesEvent {
  event_id: number;
  entity_type: string;
  entity_id: string;
  event_type: string;
  data: Record<string, unknown>;
  created_at: string;
}

export interface SalesContact {
  contact_id: string;
  account_id: string;
  name: string;
  role: string;
  role_category: string;
  business_email: string;
  phone: string;
  public_profile_url: string;
  source_url: string;
  verification_status: "unverified" | "valid" | "risky" | "invalid";
  verification_provider: string;
  verified_at: string;
  jurisdiction: string;
  contact_type: "corporate" | "sole_trader" | "partnership" | "personal" | "unknown";
  outreach_eligibility: "eligible" | "eligible_with_notice" | "consent_required" | "manual_review" | "do_not_contact";
  eligibility_reason: string;
  last_contacted_at: string;
  created_at: string;
  updated_at: string;
}

export interface SalesInteraction {
  interaction_id: string;
  opportunity_id: string;
  contact_id: string | null;
  channel: "email" | "phone" | "meeting" | "social" | "form" | "proposal" | "note";
  direction: "outbound" | "inbound" | "internal";
  subject: string;
  body: string;
  occurred_at: string;
  outcome: string;
  reply_classification: string;
  next_action: string;
  external_message_id: string;
  created_at: string;
}

export interface SalesCampaign {
  campaign_id: string;
  agency_id: string;
  name: string;
  playbook_id: "website_modernization";
  status: "draft" | "active" | "paused" | "completed";
  countries: string[];
  regions: string[];
  industries: string[];
  employee_ranges: string[];
  currencies: string[];
  minimum_project_value: number;
  language: string;
  discovery_provider: "manual" | "google_places";
  search_queries: string[];
  allowed_contact_types: ("corporate" | "sole_trader" | "partnership")[];
  compliance_policy: "legitimate_interest" | "consent_required" | "manual_review";
  created_at: string;
  updated_at: string;
}

export interface WebsiteAuditSignal {
  code: string;
  severity: "critical" | "high" | "medium" | "low";
  label: string;
  evidence: string;
  source_url: string;
}

export interface PageSpeedAuditEvidence {
  status: "completed" | "unavailable";
  provider: "google_pagespeed_insights_v5";
  strategy?: "mobile" | "desktop";
  fetched_at?: string;
  lighthouse_version?: string;
  scores?: Partial<Record<"performance" | "accessibility" | "best-practices" | "seo", number>>;
  metrics?: Record<string, number>;
  opportunities?: { id: string; title: string; score: number; display_value: string }[];
  warnings?: string[];
  error?: string;
}

export interface WebsiteAudit {
  audit_id: string;
  account_id: string;
  campaign_id: string | null;
  version: number;
  status: "completed" | "failed";
  requested_url: string;
  final_url: string;
  checked_at: string;
  http_status: number;
  response_ms: number;
  content_type: string;
  page_title: string;
  meta_description: string;
  viewport_present: boolean;
  https_enabled: boolean;
  h1_count: number;
  form_count: number;
  link_count: number;
  image_count: number;
  images_without_alt: number;
  quality_score: number;
  quality_gate_status: "accepted" | "review" | "rejected";
  quality_gate_reasons: string[];
  signals: WebsiteAuditSignal[];
  evidence: Record<string, unknown> & { pagespeed?: PageSpeedAuditEvidence };
  content_hash: string;
  error: string;
  created_at: string;
}

export interface GooglePlaceCandidate {
  provider: "google_places";
  place_id: string;
  name: string;
  formatted_address: string;
  website_url: string;
  primary_type: string;
  business_status: string;
  google_maps_url: string;
  attributions: { provider: string; uri: string }[];
  query: string;
}

export interface CampaignDiscoveryResult {
  provider: "google_places";
  campaign_id: string;
  queries: string[];
  results: GooglePlaceCandidate[];
  errors: string[];
  transient: true;
  storage_notice: string;
}

export type SourceIntentOffer =
  | "website" | "mobile_app" | "web_app" | "custom_software" | "chatbot_ai"
  | "automation_integration" | "modernization" | "delivery_partnership" | "unknown";

export interface ImportBatch {
  import_batch_id: string;
  source_name: string;
  original_filename: string;
  input_format: "records" | "csv" | "json" | "jsonl" | "text" | "paste" | "api";
  input_count: number;
  accepted_count: number;
  duplicate_count: number;
  rejected_count: number;
  status: "processing" | "completed" | "failed";
  field_mapping: Record<string, string>;
  warnings: string[];
  created_at: string;
  completed_at: string;
}

export interface SourceIntent {
  intent_id: string;
  import_batch_id: string | null;
  source_name: string;
  source_record_id: string;
  source_url: string;
  source_kind: "explicit_request" | "procurement" | "building_signal" | "growth_signal" | "partnership" | "unknown";
  poster_name: string;
  poster_role: string;
  poster_company: string;
  company_name: string;
  company_domain: string;
  website_url: string;
  public_contact_email: string;
  public_contact_phone: string;
  public_profile_url: string;
  raw_text: string;
  evidence_excerpt: string;
  primary_offer: SourceIntentOffer;
  secondary_offers: SourceIntentOffer[];
  budget_text: string;
  budget_min: number;
  budget_max: number;
  currency: string;
  deadline_text: string;
  location: string;
  posted_at: string;
  observed_at: string;
  freshness_status: "hot" | "fresh" | "recent" | "date_unverified" | "stale" | "expired";
  age_days: number | null;
  is_actionable: boolean;
  freshness_reason: string;
  confidence: number;
  review_status: "new" | "reviewed" | "promoted" | "rejected";
  review_note: string;
  warnings: string[];
  raw_record: Record<string, unknown>;
  account_id: string | null;
  opportunity_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface IntentImportResult {
  batch: ImportBatch;
  imported_intent_ids: string[];
}

export interface FormField {
  type: string;
  label: string;
  selector: string;
  answer: string;
  found_on_page: boolean;
  confidence: "high" | "medium" | "low";
}

export interface FormReadResult {
  platform: string | null;
  platform_label: string;
  screenshot_b64: string;
  fields: FormField[];
  unmatched_labels: string[];
  error: string | null;
}
