CREATE TABLE IF NOT EXISTS agency_profiles(
    agency_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    summary TEXT DEFAULT '',
    website TEXT DEFAULT '',
    locations_json TEXT DEFAULT '[]',
    time_zones_json TEXT DEFAULT '[]',
    services_json TEXT DEFAULT '[]',
    technologies_json TEXT DEFAULT '[]',
    industries_json TEXT DEFAULT '[]',
    preferred_markets_json TEXT DEFAULT '[]',
    minimum_project_value INTEGER DEFAULT 0,
    preferred_project_value INTEGER DEFAULT 0,
    currencies_json TEXT DEFAULT '[]',
    delivery_capacity TEXT DEFAULT '',
    engagement_models_json TEXT DEFAULT '[]',
    differentiators_json TEXT DEFAULT '[]',
    exclusions_json TEXT DEFAULT '[]',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS case_studies(
    case_study_id TEXT PRIMARY KEY,
    agency_id TEXT NOT NULL,
    title TEXT NOT NULL,
    client_name TEXT DEFAULT '',
    industry TEXT DEFAULT '',
    problem TEXT DEFAULT '',
    solution TEXT DEFAULT '',
    services_json TEXT DEFAULT '[]',
    technologies_json TEXT DEFAULT '[]',
    measured_outcomes_json TEXT DEFAULT '[]',
    project_scale TEXT DEFAULT '',
    region TEXT DEFAULT '',
    reference_url TEXT DEFAULT '',
    approved_for_outreach INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(agency_id) REFERENCES agency_profiles(agency_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sales_accounts(
    account_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    canonical_domain TEXT NOT NULL UNIQUE,
    website_url TEXT DEFAULT '',
    industry TEXT DEFAULT '',
    description TEXT DEFAULT '',
    country TEXT DEFAULT '',
    region TEXT DEFAULT '',
    city TEXT DEFAULT '',
    employee_range TEXT DEFAULT '',
    revenue_range TEXT DEFAULT '',
    business_type TEXT DEFAULT '',
    funding_stage TEXT DEFAULT '',
    technologies_json TEXT DEFAULT '[]',
    source_refs_json TEXT DEFAULT '[]',
    data_confidence INTEGER DEFAULT 0,
    account_status TEXT DEFAULT 'active',
    first_seen_at TEXT DEFAULT (datetime('now')),
    last_enriched_at TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_sales_accounts_country ON sales_accounts(country);
CREATE INDEX IF NOT EXISTS idx_sales_accounts_status ON sales_accounts(account_status);

CREATE TABLE IF NOT EXISTS sales_signals(
    signal_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    signal_type TEXT NOT NULL,
    value TEXT DEFAULT '',
    severity INTEGER DEFAULT 0,
    confidence INTEGER DEFAULT 0,
    source_url TEXT DEFAULT '',
    observed_at TEXT NOT NULL,
    expires_at TEXT DEFAULT '',
    raw_evidence_json TEXT DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(account_id) REFERENCES sales_accounts(account_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sales_signals_account ON sales_signals(account_id);
CREATE INDEX IF NOT EXISTS idx_sales_signals_type ON sales_signals(signal_type);

CREATE TABLE IF NOT EXISTS sales_contacts(
    contact_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    name TEXT DEFAULT '',
    role TEXT DEFAULT '',
    role_category TEXT DEFAULT '',
    business_email TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    public_profile_url TEXT DEFAULT '',
    source_url TEXT NOT NULL,
    verification_status TEXT DEFAULT 'unverified',
    verification_provider TEXT DEFAULT '',
    verified_at TEXT DEFAULT '',
    jurisdiction TEXT DEFAULT '',
    contact_type TEXT DEFAULT 'corporate',
    outreach_eligibility TEXT DEFAULT 'manual_review',
    eligibility_reason TEXT DEFAULT '',
    last_contacted_at TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(account_id) REFERENCES sales_accounts(account_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_sales_contacts_account_email
    ON sales_contacts(account_id, lower(business_email))
    WHERE business_email != '';
CREATE INDEX IF NOT EXISTS idx_sales_contacts_account ON sales_contacts(account_id);

CREATE TABLE IF NOT EXISTS sales_opportunities(
    opportunity_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    playbook_id TEXT NOT NULL,
    owner_id TEXT DEFAULT '',
    name TEXT NOT NULL,
    service_line TEXT DEFAULT '',
    problem_summary TEXT DEFAULT '',
    trigger_summary TEXT DEFAULT '',
    estimated_value INTEGER DEFAULT 0,
    currency TEXT DEFAULT 'USD',
    fit_score INTEGER DEFAULT 0,
    need_score INTEGER DEFAULT 0,
    timing_score INTEGER DEFAULT 0,
    reachability_score INTEGER DEFAULT 0,
    total_score INTEGER DEFAULT 0,
    score_reason TEXT DEFAULT '',
    matched_case_studies_json TEXT DEFAULT '[]',
    stage TEXT DEFAULT 'discovered',
    probability INTEGER DEFAULT 0,
    next_action TEXT DEFAULT '',
    next_action_due_at TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(account_id) REFERENCES sales_accounts(account_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sales_opportunities_account ON sales_opportunities(account_id);
CREATE INDEX IF NOT EXISTS idx_sales_opportunities_stage ON sales_opportunities(stage);
CREATE INDEX IF NOT EXISTS idx_sales_opportunities_score ON sales_opportunities(total_score DESC);

CREATE TABLE IF NOT EXISTS sales_interactions(
    interaction_id TEXT PRIMARY KEY,
    opportunity_id TEXT NOT NULL,
    contact_id TEXT,
    channel TEXT NOT NULL,
    direction TEXT NOT NULL,
    subject TEXT DEFAULT '',
    body TEXT DEFAULT '',
    occurred_at TEXT NOT NULL,
    outcome TEXT DEFAULT '',
    reply_classification TEXT DEFAULT '',
    next_action TEXT DEFAULT '',
    external_message_id TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(opportunity_id) REFERENCES sales_opportunities(opportunity_id) ON DELETE CASCADE,
    FOREIGN KEY(contact_id) REFERENCES sales_contacts(contact_id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_sales_interactions_opportunity ON sales_interactions(opportunity_id);

CREATE TABLE IF NOT EXISTS sales_suppressions(
    suppression_id TEXT PRIMARY KEY,
    email TEXT DEFAULT '',
    domain TEXT DEFAULT '',
    contact_id TEXT,
    reason TEXT NOT NULL,
    source TEXT DEFAULT '',
    jurisdiction TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(contact_id) REFERENCES sales_contacts(contact_id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_sales_suppressions_email
    ON sales_suppressions(lower(email)) WHERE email != '';
CREATE UNIQUE INDEX IF NOT EXISTS idx_sales_suppressions_domain
    ON sales_suppressions(lower(domain)) WHERE domain != '';

CREATE TABLE IF NOT EXISTS sales_events(
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    data_json TEXT DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_sales_events_entity
    ON sales_events(entity_type, entity_id, created_at DESC);
