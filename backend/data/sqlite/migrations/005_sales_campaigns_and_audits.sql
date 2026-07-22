CREATE TABLE IF NOT EXISTS sales_campaigns(
    campaign_id TEXT PRIMARY KEY,
    agency_id TEXT NOT NULL,
    name TEXT NOT NULL,
    playbook_id TEXT NOT NULL DEFAULT 'website_modernization',
    status TEXT NOT NULL DEFAULT 'draft',
    countries_json TEXT DEFAULT '[]',
    regions_json TEXT DEFAULT '[]',
    industries_json TEXT DEFAULT '[]',
    employee_ranges_json TEXT DEFAULT '[]',
    currencies_json TEXT DEFAULT '[]',
    minimum_project_value INTEGER DEFAULT 0,
    language TEXT DEFAULT 'en',
    discovery_provider TEXT DEFAULT 'manual',
    search_queries_json TEXT DEFAULT '[]',
    allowed_contact_types_json TEXT DEFAULT '[]',
    compliance_policy TEXT DEFAULT 'manual_review',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(agency_id) REFERENCES agency_profiles(agency_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sales_campaigns_status
    ON sales_campaigns(status, updated_at DESC);

CREATE TABLE IF NOT EXISTS website_audits(
    audit_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    campaign_id TEXT,
    version INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'completed',
    requested_url TEXT NOT NULL,
    final_url TEXT DEFAULT '',
    checked_at TEXT NOT NULL,
    http_status INTEGER DEFAULT 0,
    response_ms INTEGER DEFAULT 0,
    content_type TEXT DEFAULT '',
    page_title TEXT DEFAULT '',
    meta_description TEXT DEFAULT '',
    viewport_present INTEGER DEFAULT 0,
    https_enabled INTEGER DEFAULT 0,
    h1_count INTEGER DEFAULT 0,
    form_count INTEGER DEFAULT 0,
    link_count INTEGER DEFAULT 0,
    image_count INTEGER DEFAULT 0,
    images_without_alt INTEGER DEFAULT 0,
    quality_score INTEGER DEFAULT 0,
    quality_gate_status TEXT DEFAULT 'review',
    quality_gate_reasons_json TEXT DEFAULT '[]',
    signals_json TEXT DEFAULT '[]',
    evidence_json TEXT DEFAULT '{}',
    content_hash TEXT DEFAULT '',
    error TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(account_id) REFERENCES sales_accounts(account_id) ON DELETE CASCADE,
    FOREIGN KEY(campaign_id) REFERENCES sales_campaigns(campaign_id) ON DELETE SET NULL,
    UNIQUE(account_id, version)
);

CREATE INDEX IF NOT EXISTS idx_website_audits_account
    ON website_audits(account_id, version DESC);
CREATE INDEX IF NOT EXISTS idx_website_audits_campaign
    ON website_audits(campaign_id, created_at DESC);
