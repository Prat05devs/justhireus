from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


OpportunityStage = Literal[
    "discovered",
    "enriched",
    "audited",
    "qualified",
    "drafted",
    "approved",
    "contacted",
    "replied",
    "meeting_booked",
    "proposal_sent",
    "negotiation",
    "won",
    "lost",
    "nurture",
    "disqualified",
    "do_not_contact",
]
OutreachEligibility = Literal[
    "eligible",
    "eligible_with_notice",
    "consent_required",
    "manual_review",
    "do_not_contact",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AgencyProfileUpsert(StrictModel):
    agency_id: str = Field(default="default", min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=8000)
    website: str = Field(default="", max_length=1000)
    locations: list[str] = Field(default_factory=list, max_length=50)
    time_zones: list[str] = Field(default_factory=list, max_length=50)
    services: list[str] = Field(default_factory=list, max_length=100)
    technologies: list[str] = Field(default_factory=list, max_length=200)
    industries: list[str] = Field(default_factory=list, max_length=100)
    preferred_markets: list[str] = Field(default_factory=list, max_length=100)
    minimum_project_value: int = Field(default=0, ge=0)
    preferred_project_value: int = Field(default=0, ge=0)
    currencies: list[str] = Field(default_factory=lambda: ["USD"], max_length=20)
    delivery_capacity: str = Field(default="", max_length=2000)
    engagement_models: list[str] = Field(default_factory=list, max_length=50)
    differentiators: list[str] = Field(default_factory=list, max_length=100)
    exclusions: list[str] = Field(default_factory=list, max_length=100)


class CaseStudyCreate(StrictModel):
    case_study_id: str | None = Field(default=None, max_length=80)
    agency_id: str = Field(default="default", min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=300)
    client_name: str = Field(default="", max_length=300)
    industry: str = Field(default="", max_length=160)
    problem: str = Field(default="", max_length=8000)
    solution: str = Field(default="", max_length=8000)
    services: list[str] = Field(default_factory=list, max_length=100)
    technologies: list[str] = Field(default_factory=list, max_length=200)
    measured_outcomes: list[str] = Field(default_factory=list, max_length=100)
    project_scale: str = Field(default="", max_length=500)
    region: str = Field(default="", max_length=160)
    reference_url: str = Field(default="", max_length=1000)
    approved_for_outreach: bool = False


class AccountCreate(StrictModel):
    account_id: str | None = Field(default=None, max_length=80)
    name: str = Field(min_length=1, max_length=300)
    domain: str = Field(default="", max_length=500)
    website_url: str = Field(default="", max_length=1000)
    industry: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=12000)
    country: str = Field(default="", max_length=120)
    region: str = Field(default="", max_length=160)
    city: str = Field(default="", max_length=160)
    employee_range: str = Field(default="", max_length=80)
    revenue_range: str = Field(default="", max_length=80)
    business_type: str = Field(default="", max_length=120)
    funding_stage: str = Field(default="", max_length=120)
    technologies: list[str] = Field(default_factory=list, max_length=200)
    source_refs: list[dict] = Field(default_factory=list, max_length=100)
    data_confidence: int = Field(default=0, ge=0, le=100)
    account_status: Literal["active", "archived", "disqualified", "do_not_contact"] = "active"
    last_enriched_at: str = Field(default="", max_length=80)

    @model_validator(mode="after")
    def require_domain_or_website(self):
        if not self.domain and not self.website_url:
            raise ValueError("domain or website_url is required")
        return self


class AccountUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=300)
    website_url: str | None = Field(default=None, max_length=1000)
    industry: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=12000)
    country: str | None = Field(default=None, max_length=120)
    region: str | None = Field(default=None, max_length=160)
    city: str | None = Field(default=None, max_length=160)
    employee_range: str | None = Field(default=None, max_length=80)
    revenue_range: str | None = Field(default=None, max_length=80)
    business_type: str | None = Field(default=None, max_length=120)
    funding_stage: str | None = Field(default=None, max_length=120)
    technologies: list[str] | None = Field(default=None, max_length=200)
    source_refs: list[dict] | None = Field(default=None, max_length=100)
    data_confidence: int | None = Field(default=None, ge=0, le=100)
    account_status: Literal["active", "archived", "disqualified", "do_not_contact"] | None = None
    last_enriched_at: str | None = Field(default=None, max_length=80)


class SignalCreate(StrictModel):
    signal_id: str | None = Field(default=None, max_length=80)
    account_id: str = Field(min_length=1, max_length=80)
    signal_type: str = Field(min_length=1, max_length=120)
    value: str = Field(default="", max_length=12000)
    severity: int = Field(default=0, ge=0, le=100)
    confidence: int = Field(default=0, ge=0, le=100)
    source_url: str = Field(default="", max_length=1000)
    observed_at: str = Field(min_length=1, max_length=80)
    expires_at: str = Field(default="", max_length=80)
    raw_evidence: dict = Field(default_factory=dict)


class ContactCreate(StrictModel):
    contact_id: str | None = Field(default=None, max_length=80)
    account_id: str = Field(min_length=1, max_length=80)
    name: str = Field(default="", max_length=300)
    role: str = Field(default="", max_length=300)
    role_category: str = Field(default="", max_length=120)
    business_email: str = Field(default="", max_length=320)
    phone: str = Field(default="", max_length=100)
    public_profile_url: str = Field(default="", max_length=1000)
    source_url: str = Field(min_length=1, max_length=1000)
    verification_status: Literal["unverified", "valid", "risky", "invalid"] = "unverified"
    verification_provider: str = Field(default="", max_length=120)
    verified_at: str = Field(default="", max_length=80)
    jurisdiction: str = Field(default="", max_length=120)
    contact_type: Literal["corporate", "sole_trader", "partnership", "personal", "unknown"] = "corporate"
    outreach_eligibility: OutreachEligibility = "manual_review"
    eligibility_reason: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def require_contact_route(self):
        if not self.business_email and not self.phone and not self.public_profile_url:
            raise ValueError("at least one contact route is required")
        return self


class ContactUpdate(StrictModel):
    name: str | None = Field(default=None, max_length=300)
    role: str | None = Field(default=None, max_length=300)
    role_category: str | None = Field(default=None, max_length=120)
    business_email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=100)
    public_profile_url: str | None = Field(default=None, max_length=1000)
    source_url: str | None = Field(default=None, min_length=1, max_length=1000)
    verification_status: Literal["unverified", "valid", "risky", "invalid"] | None = None
    verification_provider: str | None = Field(default=None, max_length=120)
    verified_at: str | None = Field(default=None, max_length=80)
    jurisdiction: str | None = Field(default=None, max_length=120)
    contact_type: Literal["corporate", "sole_trader", "partnership", "personal", "unknown"] | None = None
    outreach_eligibility: OutreachEligibility | None = None
    eligibility_reason: str | None = Field(default=None, max_length=2000)


class OpportunityCreate(StrictModel):
    opportunity_id: str | None = Field(default=None, max_length=80)
    account_id: str = Field(min_length=1, max_length=80)
    playbook_id: str = Field(min_length=1, max_length=120)
    owner_id: str = Field(default="", max_length=120)
    name: str = Field(min_length=1, max_length=300)
    service_line: str = Field(default="", max_length=300)
    problem_summary: str = Field(default="", max_length=12000)
    trigger_summary: str = Field(default="", max_length=8000)
    estimated_value: int = Field(default=0, ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    fit_score: int = Field(default=0, ge=0, le=35)
    need_score: int = Field(default=0, ge=0, le=35)
    timing_score: int = Field(default=0, ge=0, le=20)
    reachability_score: int = Field(default=0, ge=0, le=10)
    score_reason: str = Field(default="", max_length=12000)
    matched_case_studies: list[str] = Field(default_factory=list, max_length=100)
    stage: OpportunityStage = "discovered"
    probability: int = Field(default=0, ge=0, le=100)
    next_action: str = Field(default="", max_length=1000)
    next_action_due_at: str = Field(default="", max_length=80)


class OpportunityUpdate(StrictModel):
    owner_id: str | None = Field(default=None, max_length=120)
    name: str | None = Field(default=None, min_length=1, max_length=300)
    service_line: str | None = Field(default=None, max_length=300)
    problem_summary: str | None = Field(default=None, max_length=12000)
    trigger_summary: str | None = Field(default=None, max_length=8000)
    estimated_value: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    fit_score: int | None = Field(default=None, ge=0, le=35)
    need_score: int | None = Field(default=None, ge=0, le=35)
    timing_score: int | None = Field(default=None, ge=0, le=20)
    reachability_score: int | None = Field(default=None, ge=0, le=10)
    score_reason: str | None = Field(default=None, max_length=12000)
    matched_case_studies: list[str] | None = Field(default=None, max_length=100)
    probability: int | None = Field(default=None, ge=0, le=100)
    next_action: str | None = Field(default=None, max_length=1000)
    next_action_due_at: str | None = Field(default=None, max_length=80)


class OpportunityStageUpdate(StrictModel):
    stage: OpportunityStage
    reason: str = Field(default="", max_length=2000)


class InteractionCreate(StrictModel):
    interaction_id: str | None = Field(default=None, max_length=80)
    opportunity_id: str = Field(min_length=1, max_length=80)
    contact_id: str | None = Field(default=None, max_length=80)
    channel: Literal["email", "phone", "meeting", "social", "form", "proposal", "note"]
    direction: Literal["outbound", "inbound", "internal"]
    subject: str = Field(default="", max_length=1000)
    body: str = Field(default="", max_length=30000)
    occurred_at: str = Field(min_length=1, max_length=80)
    outcome: str = Field(default="", max_length=1000)
    reply_classification: str = Field(default="", max_length=120)
    next_action: str = Field(default="", max_length=1000)
    external_message_id: str = Field(default="", max_length=500)


class SuppressionCreate(StrictModel):
    suppression_id: str | None = Field(default=None, max_length=80)
    email: str = Field(default="", max_length=320)
    domain: str = Field(default="", max_length=500)
    contact_id: str | None = Field(default=None, max_length=80)
    reason: str = Field(min_length=1, max_length=2000)
    source: str = Field(default="manual", max_length=200)
    jurisdiction: str = Field(default="", max_length=120)

    @model_validator(mode="after")
    def require_target(self):
        if not self.email and not self.domain and not self.contact_id:
            raise ValueError("email, domain, or contact_id is required")
        return self


class CampaignCreate(StrictModel):
    campaign_id: str | None = Field(default=None, max_length=80)
    agency_id: str = Field(default="default", min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=300)
    playbook_id: Literal["website_modernization"] = "website_modernization"
    status: Literal["draft", "active", "paused", "completed"] = "draft"
    countries: list[str] = Field(min_length=1, max_length=50)
    regions: list[str] = Field(default_factory=list, max_length=100)
    industries: list[str] = Field(default_factory=list, max_length=100)
    employee_ranges: list[str] = Field(default_factory=list, max_length=30)
    currencies: list[str] = Field(default_factory=lambda: ["USD"], max_length=20)
    minimum_project_value: int = Field(default=0, ge=0)
    language: str = Field(default="en", min_length=2, max_length=20)
    discovery_provider: Literal["manual", "google_places"] = "manual"
    search_queries: list[str] = Field(default_factory=list, max_length=100)
    allowed_contact_types: list[Literal["corporate", "sole_trader", "partnership"]] = Field(
        default_factory=lambda: ["corporate"], max_length=3
    )
    compliance_policy: Literal["legitimate_interest", "consent_required", "manual_review"] = "manual_review"


class CampaignUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=300)
    status: Literal["draft", "active", "paused", "completed"] | None = None
    countries: list[str] | None = Field(default=None, min_length=1, max_length=50)
    regions: list[str] | None = Field(default=None, max_length=100)
    industries: list[str] | None = Field(default=None, max_length=100)
    employee_ranges: list[str] | None = Field(default=None, max_length=30)
    currencies: list[str] | None = Field(default=None, max_length=20)
    minimum_project_value: int | None = Field(default=None, ge=0)
    language: str | None = Field(default=None, min_length=2, max_length=20)
    discovery_provider: Literal["manual", "google_places"] | None = None
    search_queries: list[str] | None = Field(default=None, max_length=100)
    allowed_contact_types: list[Literal["corporate", "sole_trader", "partnership"]] | None = Field(default=None, max_length=3)
    compliance_policy: Literal["legitimate_interest", "consent_required", "manual_review"] | None = None


class WebsiteAuditRequest(StrictModel):
    campaign_id: str | None = Field(default=None, max_length=80)
    url: str = Field(default="", max_length=1000)


class GooglePlacesSettingsUpdate(StrictModel):
    api_key: str = Field(default="", max_length=1000)


class CampaignDiscoverRequest(StrictModel):
    max_results: int = Field(default=20, ge=1, le=60)


class IntentRecordsImport(StrictModel):
    source_name: str = Field(default="user_import", min_length=1, max_length=200)
    original_filename: str = Field(default="", max_length=500)
    records: list[dict] = Field(min_length=1, max_length=5000)


class IntentPasteImport(StrictModel):
    source_name: str = Field(default="user_paste", min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=5 * 1024 * 1024)


class SourceIntentUpdate(StrictModel):
    company_name: str | None = Field(default=None, max_length=300)
    company_domain: str | None = Field(default=None, max_length=500)
    website_url: str | None = Field(default=None, max_length=1000)
    poster_name: str | None = Field(default=None, max_length=300)
    poster_role: str | None = Field(default=None, max_length=300)
    primary_offer: Literal[
        "website", "mobile_app", "web_app", "custom_software", "chatbot_ai",
        "automation_integration", "modernization", "delivery_partnership", "unknown",
    ] | None = None
    source_kind: Literal[
        "explicit_request", "procurement", "building_signal", "growth_signal", "partnership", "unknown",
    ] | None = None
    posted_at: str | None = Field(default=None, max_length=80)
    deadline_text: str | None = Field(default=None, max_length=500)
    review_status: Literal["new", "reviewed", "promoted", "rejected"] | None = None
    review_note: str | None = Field(default=None, max_length=4000)


class SourceIntentPromote(StrictModel):
    company_name: str = Field(default="", max_length=300)
    company_domain: str = Field(default="", max_length=500)
    website_url: str = Field(default="", max_length=1000)
    posted_at: str = Field(default="", max_length=80)
    deadline_text: str = Field(default="", max_length=500)


class SAMSettingsUpdate(StrictModel):
    api_key: str = Field(default="", max_length=1000)


class SAMOpportunityScanRequest(StrictModel):
    days: int = Field(default=30, ge=1, le=60)
    max_results: int = Field(default=80, ge=1, le=200)


class TEDOpportunityScanRequest(StrictModel):
    days: int = Field(default=30, ge=1, le=60)
    max_results: int = Field(default=80, ge=1, le=200)


class WordPressJobsScanRequest(StrictModel):
    max_results: int = Field(default=30, ge=1, le=50)
