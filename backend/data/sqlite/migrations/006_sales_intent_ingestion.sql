CREATE TABLE IF NOT EXISTS sales_import_batches(
    import_batch_id TEXT PRIMARY KEY,
    source_name TEXT NOT NULL,
    original_filename TEXT DEFAULT '',
    input_format TEXT NOT NULL DEFAULT 'records',
    input_count INTEGER NOT NULL DEFAULT 0,
    accepted_count INTEGER NOT NULL DEFAULT 0,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    rejected_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'processing',
    field_mapping_json TEXT DEFAULT '{}',
    warnings_json TEXT DEFAULT '[]',
    created_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_sales_import_batches_created
    ON sales_import_batches(created_at DESC);

CREATE TABLE IF NOT EXISTS sales_source_intents(
    intent_id TEXT PRIMARY KEY,
    import_batch_id TEXT,
    source_name TEXT NOT NULL,
    source_record_id TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    source_kind TEXT NOT NULL DEFAULT 'unknown',
    poster_name TEXT DEFAULT '',
    poster_role TEXT DEFAULT '',
    poster_company TEXT DEFAULT '',
    company_name TEXT DEFAULT '',
    company_domain TEXT DEFAULT '',
    website_url TEXT DEFAULT '',
    public_contact_email TEXT DEFAULT '',
    public_contact_phone TEXT DEFAULT '',
    public_profile_url TEXT DEFAULT '',
    raw_text TEXT NOT NULL DEFAULT '',
    evidence_excerpt TEXT DEFAULT '',
    primary_offer TEXT NOT NULL DEFAULT 'unknown',
    secondary_offers_json TEXT DEFAULT '[]',
    budget_text TEXT DEFAULT '',
    budget_min INTEGER DEFAULT 0,
    budget_max INTEGER DEFAULT 0,
    currency TEXT DEFAULT '',
    deadline_text TEXT DEFAULT '',
    location TEXT DEFAULT '',
    posted_at TEXT DEFAULT '',
    observed_at TEXT NOT NULL,
    confidence INTEGER NOT NULL DEFAULT 0,
    review_status TEXT NOT NULL DEFAULT 'new',
    review_note TEXT DEFAULT '',
    warnings_json TEXT DEFAULT '[]',
    raw_record_json TEXT DEFAULT '{}',
    fingerprint TEXT NOT NULL,
    duplicate_of TEXT DEFAULT '',
    account_id TEXT,
    opportunity_id TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY(import_batch_id) REFERENCES sales_import_batches(import_batch_id) ON DELETE SET NULL,
    FOREIGN KEY(account_id) REFERENCES sales_accounts(account_id) ON DELETE SET NULL,
    FOREIGN KEY(opportunity_id) REFERENCES sales_opportunities(opportunity_id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_sales_source_intents_fingerprint
    ON sales_source_intents(fingerprint);
CREATE INDEX IF NOT EXISTS idx_sales_source_intents_review
    ON sales_source_intents(review_status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_sales_source_intents_offer
    ON sales_source_intents(primary_offer, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_sales_source_intents_batch
    ON sales_source_intents(import_batch_id, created_at DESC);
