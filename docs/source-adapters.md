# Source Adapter Contracts

JustHireUs uses source-specific adapters to produce evidence-backed
`SourceIntent` records for the B2B sales pipeline.

## Sales Discovery Adapters

A sales adapter owns network access and source-specific parsing. It does not
write to SQLite, decide CRM stages, or implement its own freshness policy.

Every adapter returns an `IntentDiscoveryBatch` from
`backend/sales/source_contracts.py`. The contract contains:

- `provider`: stable machine-readable provider name
- `records`: normalized SourceIntent dictionaries
- `errors`: non-fatal record/query diagnostics
- a `metadata` dictionary suitable for the scan response

`api_metadata()` strips reserved keys before returning metadata to the API, so
a provider cannot override `provider`, leak `records`, or replace `errors`.

Recoverable per-query or per-record failures belong in `errors`. A failure that
prevents the source from returning a usable batch raises `DiscoveryError`; the
sales API translates it to HTTP 502 without exposing a traceback or pretending
that an upstream outage is a client validation error.

Each normalized record should include, when the source exposes it:

- `source_record_id`
- `source_url`
- `source_kind`
- `company_name`
- `company_domain` or `website_url`
- `raw_text`
- `primary_offer`
- `posted_at`
- `deadline_text`
- published budget, location, and public application/contact route

`SalesService._store_discovery_import` is the shared orchestration boundary. It
applies the 60-day and open-deadline policy, writes the import batch, preserves
provider diagnostics, removes raw records from the HTTP response, publishes the
completion event, and relies on the repository for fingerprint deduplication.

To add a provider:

1. Implement a small adapter returning `IntentDiscoveryBatch`.
2. Normalize records with `normalize_intent_record`.
3. Add an `IntentSourceImportSpec` describing the source and completion event.
4. Inject the adapter into `SalesService` for deterministic tests.
5. Call `_store_discovery_import` from the provider-specific scan method.
6. Add one parser/filter test and one API persistence test.
7. Document source terms, attribution, rate limits, and contact restrictions in `plan.md`.

The WordPress Jobs adapter in `backend/sales/public_feeds.py` is the reference
implementation for a bounded public feed. SAM.gov and EU TED in
`backend/sales/procurement.py` are the reference implementations for APIs.

## New Source Checklist

- [ ] Adapter returns normalized fields.
- [ ] URLs are canonical and dedupable.
- [ ] Dates are parsed or passed through.
- [ ] No credentials are required for basic tests.
- [ ] At least one good fixture passes.
- [ ] At least one noisy fixture is filtered.
- [ ] README or settings docs explain how to enable the source.

Prefer official APIs and permitted public feeds over broad search-result scraping. Use broad search only as a bounded, human-reviewed fallback.
