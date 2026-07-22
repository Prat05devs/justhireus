# JustHireUs to International Agency Sales Platform

## Purpose of This Document

This file is the source of truth for converting JustHireUs from a job-opportunity workbench into a local-first, international B2B sales intelligence and agency CRM platform.

All implementation decisions should be checked against this document. If the product direction changes, update this file first and record the decision in the Decision Log before changing code. Do not add features merely because they existed in the hiring product.

The working product name in this plan is **JustHireUs**. The final brand can change later without changing the architecture.

---

## 1. Product Objective

Build a local-first sales workbench that helps a software and design agency:

1. Define its services, delivery capacity, ideal customers, and case studies.
2. Discover international companies with observable software or website needs.
3. Enrich each company with public business information and buying signals.
4. Audit websites and public product surfaces for specific, verifiable problems.
5. Rank opportunities using explainable fit, need, timing, and reachability criteria.
6. Match prospects with relevant agency capabilities and previous work.
7. Generate evidence-based outreach, audit documents, and proposal outlines.
8. Require human approval before any external communication.
9. Track contacts, replies, meetings, proposals, wins, losses, and follow-ups.
10. Learn which sources, signals, offers, and messages produce revenue.
11. Accept company and intent-post datasets supplied by the user, normalize them into the same review queue, and preserve their provenance.

The core workflow is:

```text
Agency profile
  -> one-time setup completion
  -> international account and project-intent discovery
  -> user-data import
  -> lead inbox review
  -> normalization and deduplication
  -> website/product audit
  -> company and contact enrichment
  -> compliance and quality gate
  -> opportunity scoring
  -> case-study matching
  -> outreach package generation
  -> human approval
  -> contact and follow-up tracking
  -> meeting / proposal / won / lost
```

---

## 2. Product Principles

### 2.1 International-first, not international-only

The default prospecting experience should prioritize higher-value foreign markets. Indian companies remain supported, particularly funded companies, exporters, global businesses, and buyers with a credible software budget. Geography alone must not determine quality; budget, need, intent, and ability to buy are the deciding signals.

### 2.2 Evidence before outreach

Every outreach claim must be traceable to a captured source, audit result, or manually entered fact. The application must never invent a broken feature, technology, budget, funding event, contact, or business problem.

### 2.3 Accounts before people

The primary entity is a company account. Personal contacts are added only after the company passes the quality gate. The system must not become a database of scraped individuals.

### 2.4 Human-controlled communication

Discovery, auditing, scoring, and drafting may be automated. Sending email, submitting a form, messaging on a platform, or scheduling a sequence requires explicit user approval until a later decision changes this policy.

### 2.5 Local-first and explainable

Company research, contacts, interaction history, scoring, generated documents, and settings remain local by default. Every score and disqualification must show its reasons.

### 2.6 Source and jurisdiction aware

Every imported fact and contact must retain its source and observation date. Outreach eligibility must consider the contact type, recipient jurisdiction, source terms, opt-out history, and applicable communication rules.

### 2.7 Broad discovery, focused qualification

Default discovery may search relevant business categories across all company sizes without requiring repeated campaign details. It must still use the agency's preferred foreign markets and a defined service playbook. No company enters the active pipeline or receives outreach until a user reviews it and a specific, evidenced development opportunity is recorded; a generic pitch is not acceptable.

### 2.8 One-time business setup

Agency identity, services, capabilities, markets, minimum values, differentiators, and case studies are persistent business configuration. The application asks for them during initial setup, stores them locally, and does not repeatedly request them during discovery. The profile remains editable from Agency Profile, and onboarding reappears only when no saved profile exists or the user explicitly restarts setup.

### 2.9 Product work at any credible scale

The lead model must cover websites, ecommerce, mobile applications, web applications, custom software, SaaS and MVP development, chatbots and AI automation, integrations, modernization, internal tools, and delivery partnerships. It must not assume a maximum project size. Published budgets are preserved as evidence; missing budgets remain unknown rather than being invented. Configurable minimum-value preferences rank leads but do not erase smaller credible opportunities from the review inbox.

---

## 3. Initial International Market Strategy

### 3.1 Priority market groups

#### Tier 1: United States and Canada

Best for:

- SaaS and technology companies
- professional services businesses
- multi-location local businesses
- funded startups
- ecommerce and marketplace businesses
- public procurement opportunities

Primary offers:

- product engineering and MVP delivery
- internal tools and workflow automation
- web application modernization
- mobile application development
- ecommerce and conversion improvements
- AI-enabled business workflows

#### Tier 2: United Kingdom and Ireland

Best for:

- established SMEs
- agencies needing a delivery partner
- professional services firms
- ecommerce businesses
- public and private tenders

The system must distinguish incorporated companies from sole traders and some partnerships before allowing unsolicited electronic outreach.

#### Tier 3: Western and Northern Europe

Initial countries:

- Germany
- Netherlands
- Sweden
- Denmark
- Norway
- Finland
- France
- Belgium
- Switzerland

Best for:

- B2B SaaS
- manufacturing and logistics software
- ecommerce
- climate and energy technology
- public tenders

EU campaigns require a documented data-processing basis, first-contact transparency, and immediate enforcement of objections.

#### Tier 4: Australia and New Zealand

These can be valuable markets, but unsolicited electronic marketing rules are stricter. The system should default these contacts to `manual_review` or `consent_required` unless the recorded source and context support outreach.

#### Tier 5: Singapore and the Gulf

Initial locations:

- Singapore
- United Arab Emirates
- Saudi Arabia
- Qatar

Best for:

- digital transformation
- internal business software
- premium websites
- ecommerce
- hospitality and real estate systems

These markets should be added after the Tier 1 playbook works reliably.

### 3.2 Indian prospects that remain desirable

Do not exclude India globally. Prioritize Indian accounts only when at least one high-value signal is present:

- recognized funding or strong revenue signal
- international customer base
- explicit software procurement or project brief
- credible published budget
- substantial hiring or expansion
- multi-location operations
- existing paid software stack
- strategic partnership potential

### 3.3 Market configuration

Market priority must be stored in settings rather than hardcoded. A campaign configuration should contain:

```text
countries
regions or cities
time zones
industries
company-size range
preferred currencies
minimum estimated project value
allowed contact types
compliance policy
language
offer playbook
```

---

## 4. Initial Sales Playbooks

The product must support separate playbooks because different buying signals require different discovery sources, scores, and messages.

### Playbook A: Website and Conversion Modernization

Ideal accounts:

- established service businesses
- hospitality and travel companies
- clinics and healthcare businesses where outreach is legally appropriate
- real estate businesses
- ecommerce brands
- multi-location businesses
- professional services firms

Observable signals:

- poor mobile performance
- broken navigation, forms, booking, quotation, or checkout flow
- weak accessibility
- obsolete or visibly unmaintained website
- no clear conversion path
- missing online booking, payment, customer portal, or localization
- poor mobile layout
- technology that creates a relevant modernization opportunity

Default offer:

- a short evidence-based audit
- redesign or conversion sprint
- booking, payment, portal, or workflow integration

### Playbook B: Product and Software Engineering

Ideal accounts:

- recently funded startups
- companies launching or expanding a digital product
- companies hiring across engineering or product roles
- businesses with manual operational workflows
- businesses with an existing but weak application
- agencies needing an engineering delivery partner

Observable signals:

- recent funding
- product launch
- engineering or product hiring
- public technical roadmap or integration demand
- growing GitHub organization
- app-store or customer complaints pointing to product gaps
- manual processes described publicly
- explicit request for a technical partner

Default offer:

- scoped product discovery
- MVP or product module delivery
- modernization or integration project
- dedicated delivery pod

### Playbook C: Explicit RFP and Procurement Opportunity

Ideal opportunities:

- software and web-development tenders
- digital transformation procurements
- public portal and application projects
- maintenance and modernization contracts
- design and development partner requests

Initial sources:

- SAM.gov
- EU TED
- approved national procurement feeds
- public company RFP pages

Default offer:

- qualification summary
- bid/no-bid recommendation
- compliance checklist
- proposal outline and evidence pack

### Playbook D: Agency and Consultancy Partnerships

Ideal accounts:

- branding and design agencies without engineering capacity
- marketing agencies that need web delivery
- consultancies needing implementation partners
- product studios needing overflow capacity

Default offer:

- white-label engineering
- overflow delivery pod

- design-to-development partnership
- specialist implementation capacity

Playbook A is the first implementation target. Playbook B follows after A produces a complete working loop. Playbooks C and D are later extensions.

### Offer taxonomy shared by all playbooks

Every discovered or imported lead is classified into one primary offer and zero or more secondary offers:

- `website` — brochure, marketing, publishing, booking, ecommerce, or conversion work
- `mobile_app` — iOS, Android, cross-platform, or companion application
- `web_app` — customer portal, dashboard, marketplace, or browser-based product
- `custom_software` — line-of-business systems, SaaS, MVPs, and bespoke platforms
- `chatbot_ai` — chatbots, assistants, retrieval, agents, and AI-enabled workflows
- `automation_integration` — workflow automation, API integration, data movement, and internal tools
- `modernization` — redesign, re-platforming, performance, accessibility, reliability, or legacy replacement
- `delivery_partnership` — white-label, overflow, embedded team, or delivery-pod engagement
- `unknown` — evidence is insufficient; the item remains in review and is not pitched generically

Classification is deterministic and explainable first. An LLM may suggest a classification later, but it must quote the supporting source excerpt and may not invent scope or budget.

---

## 5. Domain Model

The existing job-oriented `leads` table must not remain the long-term sales data model. Introduce normalized sales entities. Preserve old data through an explicit migration or archive; do not silently reinterpret job records as sales accounts.

### 5.1 AgencyProfile

Fields:

- `agency_id`
- `name`
- `summary`
- `website`
- `locations`
- `time_zones`
- `services`
- `technologies`
- `industries`
- `preferred_markets`
- `minimum_project_value`
- `preferred_project_value`
- `currencies`
- `delivery_capacity`
- `engagement_models`
- `differentiators`
- `case_studies`
- `exclusions`

### 5.2 CaseStudy

Fields:

- `case_study_id`
- `title`
- `client_name` or anonymized client label
- `industry`
- `problem`
- `solution`
- `services`
- `technologies`
- `measured_outcomes`
- `project_scale`
- `region`
- `reference_url`
- `approved_for_outreach`

Only approved and factually supported case-study claims may appear in generated outreach.

### 5.3 Account

Fields:

- `account_id`
- `name`
- `domain`
- `website_url`
- `industry`
- `description`
- `country`
- `region`
- `city`
- `employee_range`
- `revenue_range`
- `business_type`
- `funding_stage`
- `technologies`
- `source_refs`
- `first_seen_at`
- `last_enriched_at`
- `data_confidence`
- `account_status`

Normalize domains and use the canonical domain as the main deduplication key. Branch locations may link to a parent account.

### 5.4 Signal

Fields:

- `signal_id`
- `account_id`
- `signal_type`
- `value`
- `severity`
- `confidence`
- `source_url`
- `observed_at`
- `expires_at`
- `raw_evidence`

Signals must expire or be refreshed. A year-old PageSpeed result or funding announcement must not be treated as current without showing its date.

### 5.5 WebsiteAudit

Fields:

- `audit_id`
- `account_id`
- `url`
- `performance_results`
- `accessibility_results`
- `seo_results`
- `best_practice_results`
- `mobile_results`
- `form_and_cta_results`
- `technology_results`
- `screenshots`
- `observations`
- `audit_version`
- `created_at`

Audit output must distinguish tool observations from AI interpretations.

### 5.6 Contact

Fields:

- `contact_id`
- `account_id`
- `name`
- `role`
- `role_category`
- `business_email`
- `phone`
- `public_profile_url`
- `source_url`
- `verification_status`
- `verification_provider`
- `verified_at`
- `jurisdiction`
- `contact_type`
- `outreach_eligibility`
- `eligibility_reason`
- `last_contacted_at`

Do not collect unnecessary personal or sensitive data.

### 5.7 Opportunity

Fields:

- `opportunity_id`
- `account_id`
- `playbook_id`
- `owner_id`
- `name`
- `service_line`
- `problem_summary`
- `trigger_summary`
- `estimated_value`
- `currency`
- `fit_score`
- `need_score`
- `timing_score`
- `reachability_score`
- `total_score`
- `score_reason`
- `matched_case_studies`
- `stage`
- `probability`
- `next_action`
- `next_action_due_at`
- `created_at`
- `updated_at`

### 5.8 Interaction

Fields:

- `interaction_id`
- `opportunity_id`
- `contact_id`
- `channel`
- `direction`
- `subject`
- `body`
- `occurred_at`
- `outcome`
- `reply_classification`
- `next_action`
- `external_message_id`

### 5.9 Suppression

Fields:

- `suppression_id`
- `email`
- `domain`
- `contact_id`
- `reason`
- `source`
- `jurisdiction`
- `created_at`

Suppression checks must run before drafting approval and again immediately before sending or exporting a message.

### 5.10 SourceIntent

`SourceIntent` is an evidence-first inbox item representing a project request, buying signal, or credible company-building signal before it is promoted into an Account and Opportunity.

Fields:

- `intent_id`
- `import_batch_id` when supplied by the user
- `source_name` and `source_record_id`
- `source_url`
- `source_kind` (`explicit_request`, `procurement`, `building_signal`, `growth_signal`, `partnership`, `unknown`)
- `poster_name`, `poster_role`, and `poster_company` when legitimately supplied
- `company_name`, `company_domain`, and `website_url`
- `public_contact_email`, `public_contact_phone`, and `public_profile_url` with provenance
- `raw_text` and a short evidence excerpt
- `primary_offer` and `secondary_offers`
- `budget_text`, normalized numeric bounds when explicitly present, and currency
- `deadline_text`, location, posted date, and observed date
- `confidence`, `review_status`, warnings, and duplicate reason
- linked `account_id` and `opportunity_id` after promotion

The raw source remains visible beside all normalized fields. A person or profile is contextual evidence, not automatically an outreach-eligible contact.

### 5.11 ImportBatch

An `ImportBatch` records a user-provided CSV, JSON, JSONL, or pasted-text dataset. It stores the source label, filename, input count, accepted count, duplicate count, rejected count, field mapping, parsing warnings, and creation date. Imported rows enter the SourceIntent inbox and never bypass review, provenance, contact eligibility, or suppression checks.

---

## 6. Sales Pipeline

Canonical opportunity stages:

1. `discovered`
2. `enriched`
3. `audited`
4. `qualified`
5. `drafted`
6. `approved`
7. `contacted`
8. `replied`
9. `meeting_booked`
10. `proposal_sent`
11. `negotiation`
12. `won`
13. `lost`
14. `nurture`
15. `disqualified`
16. `do_not_contact`

Rules:

- A stage transition must create an event.
- `contacted` requires an interaction record.
- `meeting_booked` requires a date or external meeting reference.
- `proposal_sent` requires a proposal asset or URL.
- `won` should record value and currency.
- `lost` and `disqualified` require a reason.
- `do_not_contact` must create or reference a suppression record.
- Every open opportunity must have an owner, next action, and due date.

---

## 7. Discovery and Enrichment Sources

### 7.1 Approved initial providers

- Google Places API for business discovery and website URLs
- company websites and their public contact/about/service pages
- Google PageSpeed Insights API
- local Lighthouse audits
- public RSS and newsroom feeds
- public GitHub API data for product research only, never to harvest contacts or trigger unsolicited email
- Hunter or another approved provider for business email discovery and verification
- Wappalyzer as an optional paid technology provider
- Crunchbase as an optional paid company and funding provider
- SAM.gov public Opportunities API
- EU TED Search API
- WordPress Jobs public RSS feed and project listings
- existing ATS sources used only as company growth/hiring signals
- user-supplied datasets with recorded origin and permitted business use

### 7.2 Source policy matrix

| Source class | Initial status | Permitted product behavior |
| --- | --- | --- |
| User CSV, JSON, JSONL, and pasted records | Enabled | Normalize into the lead inbox; retain the declared origin; require review before promotion |
| SAM.gov Opportunities API | Enabled | Retrieve published US procurement opportunities with a one-time local API key, bounded searches, duplicate handling, and links to official notices |
| EU TED Search API | Enabled | Retrieve recent active software-programming and web-application procurement notices through the unauthenticated Search API; retain buyer, CPV, deadline, public procurement contact, and official notice provenance |
| WordPress Jobs | Enabled | Read the public RSS feed, inspect only its linked public listings, retain project/freelance/contract work, exclude employment posts, and preserve the listed company, budget, location, application route, and source URL |
| Company websites, public RFP pages, and explicitly configured RSS feeds | Enabled | Respect robots and site terms; collect minimal business evidence and official contact routes with URLs and timestamps |
| Google Places | Enabled with provider restrictions | Keep discovery results transient, display attribution, and independently verify persisted facts |
| PageSpeed Insights / hosted Lighthouse | Enabled | Run mobile performance, accessibility, best-practice, and SEO categories after bounded HTML inspection; store compact dated scores, metrics, improvement items, warnings, and provider failures as audit evidence, never as proof of buying intent |
| Optional local Lighthouse runner | Later enhancement | Add only if deployment packaging can provide a predictable browser runtime; do not block PageSpeed-backed audits on it |
| Hunter or another approved contact provider | Phase 5 | Reveal on demand after account qualification; preserve provider source/verification status and prefer role-based business routes |
| Hacker News public API | Research/manual only | Surface a source link for manual review; do not harvest user contact data or automate platform outreach |
| GitHub public API | Research/manual only | Company/product context only; GitHub data must not be used to send unsolicited email |
| Reddit | Disabled until commercial approval | Reddit's current terms require a separate agreement for commercial use; no API collection or scraping without it |
| LinkedIn | Manual link only | Never scrape profiles, posts, search results, or messages; store only a manually supplied link |
| Search-engine result pages, X, Upwork, and other authenticated marketplaces/forums | Disabled by default | Add only through an approved official API and a documented source-specific review; no browser scraping or access-control bypass |

Public visibility alone does not grant permission to scrape, retain, or use personal data for marketing. Every adapter has a source-policy record containing collection method, allowed fields, retention rules, attribution, contact-use restrictions, rate limits, and last review date.

Research references reviewed on 2026-07-22:

- SAM.gov Opportunities API: https://open.gsa.gov/api/get-opportunities-public-api/
- EU TED Search API: https://docs.ted.europa.eu/api/latest/search.html
- WordPress Jobs feed and posting policy: https://jobs.wordpress.net/feed/ and https://jobs.wordpress.net/faq/
- Google PageSpeed Insights API: https://developers.google.com/speed/docs/insights/v5/get-started
- Hunter API: https://hunter.io/api-documentation
- Reddit Data API Terms: https://redditinc.com/policies/data-api-terms
- GitHub Acceptable Use Policies: https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies
- Hacker News API: https://github.com/HackerNews/API
- LinkedIn User Agreement: https://www.linkedin.com/legal/user-agreement
- US CAN-SPAM business guide: https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business
- UK ICO B2B marketing guidance: https://ico.org.uk/for-organisations/direct-marketing-and-privacy-and-electronic-communications/business-to-business-marketing/

### 7.2.1 Global lead freshness policy

- The default and maximum active discovery window is 60 days.
- `hot` means posted within 7 days, `fresh` within 30 days, and `recent` within 60 days.
- A source record with a verifiable posting date older than 60 days is rejected during ingestion.
- A procurement or project record with a passed deadline is rejected even if its posting date is recent.
- A record without a verifiable posting date is retained only in the date-verification queue and cannot be promoted until the date is supplied from the original source.
- The source posting date, not a search-engine modification date or ingestion timestamp, determines freshness.
- Promotion rechecks freshness so a lead cannot remain actionable merely because it was imported earlier.

### 7.3 Source adapter contract

Each source adapter must return normalized records containing:

```text
source_name
source_record_id
account_name
domain
website_url
country
industry
description
signals
source_url
posted_at
deadline_text
observed_at
raw_metadata
```

Adapters must:

- implement timeouts and retry limits
- declare rate limits
- preserve source provenance
- support fixture-based tests
- avoid logging credentials or personal data
- implement deterministic normalization
- expose partial failures rather than silently returning empty success

Provider-specific storage terms override the generic `raw_metadata` field. For Google Places, discovery results must remain transient unless the applicable terms permit storage; Place IDs may be retained, while account facts used by JustHireUs must be independently verified from the company's public website or entered by the user. Required Google attribution must be displayed wherever Places content appears.

### 7.4 Prohibited or restricted behavior

- Do not scrape LinkedIn profiles, search results, or messages.
- Do not automate LinkedIn connection requests or messaging.
- Do not bypass authentication, CAPTCHAs, access controls, or rate limits.
- Do not scrape search-engine result pages when an approved API is available.
- Do not purchase or import contact lists without documented provenance and permitted marketing use.
- Do not collect personal email addresses merely because they are technically discoverable.
- Do not contact addresses found in leaks, private repositories, or exposed credentials.
- Do not ignore `robots.txt`, site terms, or explicit crawler restrictions.

LinkedIn may be used manually for research or through an approved official product. The application may store a manually supplied public profile URL, but it must not crawl that profile.

---

## 8. Quality Gate

An account passes the initial quality gate only when it has:

- a real company or business identity
- a canonical domain or verified official source
- a supported geography
- a plausible match to an enabled playbook
- at least one source reference
- recent enough evidence
- no suppression or exclusion match

Reject or quarantine:

- directories masquerading as companies
- duplicate domains and duplicate opportunities
- parked, dead, malicious, or irrelevant domains
- companies outside configured regions
- companies in excluded industries
- unsupported sole traders where outreach permission is unclear
- accounts without a relevant offer hypothesis
- contacts without adequate provenance
- stale or unverifiable buying signals

The quality gate returns:

```text
accepted
quality_score
reason
reason_codes
missing_fields
recommended_next_step
```

---

## 9. Opportunity Scoring

Use deterministic scoring for qualification. LLMs may summarize evidence but must not independently choose the numeric score.

### 9.1 Score weights

#### Ideal Customer Fit: 35 points

- industry match: 0–10
- geography and time-zone compatibility: 0–5
- company size and likely budget: 0–8
- service match: 0–8
- engagement model compatibility: 0–4

#### Demonstrable Need: 35 points

- severity of verified problem: 0–15
- business impact likelihood: 0–8
- number and consistency of supporting signals: 0–7
- agency ability to solve the problem: 0–5

#### Timing and Intent: 20 points

- explicit RFP or request: 0–10
- recent funding, launch, expansion, or hiring: 0–6
- freshness of trigger: 0–4

#### Reachability: 10 points

- suitable decision-maker identified: 0–4
- verified business contact route: 0–4
- outreach eligibility is clear: 0–2

### 9.2 Score bands

- `85–100`: priority opportunity
- `70–84`: qualified
- `55–69`: research or nurture
- `0–54`: low priority or disqualified

### 9.3 Hard caps and exclusions

- no canonical company identity: maximum 30
- no observable problem or buying signal: maximum 50
- stale primary evidence: maximum 60
- unverified contact only: cannot become `approved`
- unclear outreach eligibility: cannot become `approved`
- suppressed account or contact: `do_not_contact`
- unsupported source or terms violation: `disqualified`
- existing client or active opportunity duplicate: merge rather than create a new opportunity

### 9.4 Score explanation

Every score must show:

- points by category
- supporting evidence with source links and dates
- penalties and caps
- missing information
- recommended next action

Example:

```text
82/100 — Qualified
ICP 30/35: US hospitality group, correct size, strong website-modernization fit.
Need 31/35: mobile performance 38, booking CTA failure reproduced, weak accessibility.
Timing 13/20: recently opened two locations; no explicit RFP.
Reachability 8/10: verified Head of Digital business email.
Next action: review the generated two-page audit and approve first contact.
```

---

## 10. Agency Graph and Semantic Matching

Replace the candidate graph with an agency capability graph.

Important relationships:

```text
Agency -> OFFERS -> Service
Agency -> HAS_CAPABILITY -> Technology
Agency -> DELIVERED -> CaseStudy
CaseStudy -> SERVED -> Industry
CaseStudy -> USED -> Technology
CaseStudy -> SOLVED -> ProblemType
Account -> OPERATES_IN -> Industry
Account -> USES -> Technology
Account -> HAS_SIGNAL -> Signal
Opportunity -> NEEDS -> Service
Opportunity -> MATCHED_TO -> CaseStudy
Contact -> WORKS_AT -> Account
```

LanceDB should store embeddings for:

- case-study problem and outcome text
- agency service descriptions
- account descriptions
- audit observations
- RFP or project briefs

Semantic similarity proposes relevant case studies. It must not override approval flags or factual constraints.

---

## 11. Generated Assets

Replace resume and cover-letter generation with a sales package.

### 11.1 Required outputs

- account research summary
- concise opportunity brief
- evidence-based website or product audit
- personalized first email
- short manual social message
- call opener
- discovery-call questions
- two or three follow-up drafts
- relevant case-study selection
- scope hypothesis
- proposal outline
- optional branded audit PDF

### 11.2 Generation rules

- Every observation must reference stored evidence.
- Never invent metrics, clients, outcomes, budgets, technologies, contacts, or urgency.
- Clearly label estimates and hypotheses.
- Do not imply that the prospect requested contact when they did not.
- Prefer two or three strong observations over a long generic audit.
- Do not criticize or insult the prospect's existing team or vendor.
- Use the recipient's language only when the translation is reviewed or confidence is sufficient.
- Avoid exaggerated agency claims such as “we can build anything.”
- Select only case studies marked `approved_for_outreach`.
- Generated messages remain drafts until approved.

### 11.3 Message structure

```text
specific observed fact
  -> likely business effect
  -> relevant agency proof
  -> low-friction next step
```

The first contact should normally ask for a short conversation or permission to share a fuller audit, not immediately push a large contract.

---

## 12. Outreach, Privacy, and Deliverability

This section defines product safeguards, not legal advice. Obtain professional review before operating large or multi-jurisdiction campaigns.

### 12.1 Mandatory product controls

- jurisdiction and contact type stored for every contact
- source URL and collection date stored
- outreach eligibility status and reason
- human approval before first contact
- suppression list checked before approval and sending
- visible sender identity and business address
- simple opt-out mechanism
- opt-out honored immediately in the local system
- contact-frequency limits
- deletion and correction workflow
- exportable audit trail
- no silent automatic sequences
- credentials stored securely and never logged

### 12.2 Jurisdiction policy states

Each contact must resolve to one of:

- `eligible`
- `eligible_with_notice`
- `consent_required`
- `manual_review`
- `do_not_contact`

### 12.3 Initial policy behavior

- United States: commercial B2B email must follow CAN-SPAM requirements.
- Canada: default to manual review until CASL eligibility is explicitly modeled.
- United Kingdom: distinguish corporate subscribers from sole traders and protected partnerships.
- EU/EEA: record the processing basis, show first-contact transparency, and enforce objections.
- Australia: default to consent required or manual review unless permitted consent is documented.
- India: collect minimal data and prepare for the staged DPDP framework.
- Unknown jurisdiction: manual review.

Do not encode legal conclusions only in prompts. Eligibility rules must be deterministic, testable application logic.

### 12.4 Email deliverability

Before enabling email integration:

- configure SPF
- configure DKIM
- configure DMARC
- use a real monitored reply address
- maintain valid domain and sending infrastructure
- verify addresses before sending
- stop repeated sends after hard bounces
- monitor complaints and spam rate
- support visible unsubscribe handling
- avoid sudden volume spikes

The MVP may provide copy-to-clipboard and mail-client draft actions before direct sending is implemented.

---

## 13. Existing Code Conversion Map

### Frontend

| Current area | Required conversion |
| --- | --- |
| `src/types.ts` | Replace job lead types with Account, Contact, Signal, Opportunity, Interaction, and sales-stage types |
| `features/profile` | Agency profile, services, markets, capacity, and case studies |
| `features/dashboard` | Sales KPIs, due actions, hot accounts, meetings, proposals, and pipeline value |
| `features/pipeline` | Opportunity pipeline and account cards |
| `features/apply` | Manual URL/account intake and research workspace |
| `features/graph` | Agency capability and account-needs graph |
| `features/activity` | Discovery, audit, outreach, reply, and stage events |
| `ApprovalDrawer` | Account evidence, contact eligibility, generated package, and outreach approval |
| Settings | Markets, playbooks, providers, scoring, compliance, and sender configuration |

### Backend

| Current area | Required conversion |
| --- | --- |
| `profile/` | Agency and case-study ingestion |
| `discovery/` | Account discovery and public business-signal collection |
| `ranking/` | ICP, need, timing, and reachability scoring |
| `generation/` | Audit, outreach, discovery questions, and proposal generation |
| `data/sqlite/` | Normalized sales CRM schema and migrations |
| `data/graph/` | Agency capability graph |
| `data/vector/` | Case-study, account, audit, and brief embeddings |
| `automation/` | Keep experimental; no autonomous outreach in the MVP |
| `api/routers/` | Account, contact, audit, opportunity, interaction, and campaign APIs |
| WebSocket events | Account discovered, audit completed, opportunity scored, draft created, interaction recorded, stage changed |

### Tauri shell

Retain:

- local Python sidecar lifecycle
- authenticated localhost communication
- updater
- app-data directory handling
- desktop notifications

Change only product identity, bundle metadata, permissions, and notification language after the sales workflow is stable.

---

## 14. API Surface

Target API groups:

```text
/api/v1/agency-profile
/api/v1/case-studies
/api/v1/campaigns
/api/v1/accounts
/api/v1/accounts/{id}/enrich
/api/v1/accounts/{id}/audit
/api/v1/contacts
/api/v1/opportunities
/api/v1/opportunities/{id}/score
/api/v1/opportunities/{id}/generate
/api/v1/opportunities/{id}/stage
/api/v1/interactions
/api/v1/suppressions
/api/v1/providers
/api/v1/import-batches
/api/v1/source-intents
/api/v1/source-intents/{id}/promote
/api/v1/compliance/check
/api/v1/events
/ws
```

Long-running discovery, enrichment, audit, and generation operations should use the existing background job/service pattern and publish progress events.

---

## 15. Implementation Phases

### Current implementation progress

Last updated: 2026-07-22

| Phase | Status | Verified result |
| --- | --- | --- |
| Phase 0: Baseline and Product Lock | In progress | Backend and frontend suites are green. Local website mode automatically selects an installed Vite-compatible Node version, removing the machine's Node 20.10 blocker. Rust verification is still blocked because Cargo is unavailable. The existing parallel check script also selects a Windows Python path on macOS and needs a separate fix. `JustHireUs` remains a working name; the `.com` was confirmed registered on 2026-05-14, so ownership must be confirmed before final brand approval. |
| Phase 1: Sales Domain Foundation | Backend foundation complete | Added non-destructive sales migrations, contracts, repositories, service layer, authenticated gateway routes, events, account-domain deduplication, opportunity stages, interaction tracking, approval safeguards, and suppression enforcement. Existing job records are preserved by migration tests. |
| Phase 2: Frontend Sales Shell | Complete | Added sales-only navigation, dedicated agency onboarding, sales dashboard, account/opportunity pipeline, editable qualification and next actions, sourced contacts, interaction logging, stage safeguards, agency profile, case-study library, activity history, live sales refresh events, and browser-safe runtime behavior. |
| Phase 3: Playbook A Discovery and Audit | Operational; optional local runner remains | Added one-click all-size international discovery, optional advanced campaigns, transient Google Places review results with attribution, explicit promotion into Client Pipeline, public-network-only website inspection, bounded redirects and response size, deterministic HTML evidence, content hashes, repeatable audit versions, quality-gate results, provenance links, and Google PageSpeed-hosted mobile Lighthouse scores for performance, accessibility, best practices, and SEO. A separately packaged local Lighthouse runner remains optional. |
| Phase 3B: Intent Ingestion and Lead Inbox | Operational; three live sources added | Added persistent CSV/JSON/JSONL/text import batches, normalized source-intent records, deterministic offer/intent and explicit-budget parsing, duplicate fingerprints, evidence display, review/reject/promotion, manual-review contact creation, a global 60-day freshness and open-deadline gate, SAM.gov and EU TED procurement adapters, and a keyless WordPress Jobs project-feed adapter that excludes employment posts. Additional approved source adapters remain. |
| Phases 4–9 | Not started | Must follow the revised order and entry criteria below. |

Phase 1 implementation locations:

- `backend/data/sqlite/migrations/004_sales_foundation.sql`
- `backend/data/sqlite/sales.py`
- `backend/contracts/sales.py`
- `backend/sales/service.py`
- `backend/api/routers/sales.py`
- `backend/tests/test_sales_foundation.py`

The sales foundation intentionally coexists with the old job tables. Do not delete or reinterpret old job records until a later, explicit migration decision is recorded.

Phase 2 implementation locations:

- `src/features/sales/`
- `src/api/sales.ts`
- `src/shared/hooks/useSalesPipeline.ts`
- `src/shared/components/Sidebar.tsx`
- `scripts/dev-web.mjs`

Phase 3 foundation locations:

- `backend/data/sqlite/migrations/005_sales_campaigns_and_audits.sql`
- `backend/sales/audit.py`
- `backend/api/routers/sales.py`
- `src/features/sales/SalesCampaignsView.tsx`

Phase 3B implementation locations:

- `backend/data/sqlite/migrations/006_sales_intent_ingestion.sql`
- `backend/sales/intent.py`
- `backend/contracts/sales.py`
- `backend/data/sqlite/sales.py`
- `backend/api/routers/sales.py`
- `src/features/sales/SalesLeadInboxView.tsx`
- `backend/sales/procurement.py`

### Phase 0: Baseline and Product Lock

Objectives:

- preserve the current project state
- record existing test results
- decide final product name and identifiers
- inventory all job-specific terminology and schema assumptions
- design migrations before modifying persistence

Deliverables:

- baseline test report
- terminology inventory
- approved schema design
- migration and rollback strategy
- product naming decision

Exit criteria:

- existing checks are either green or all failures are documented
- no existing user changes are overwritten
- schema and stage names are approved

### Phase 1: Sales Domain Foundation

Objectives:

- create sales contracts and database migrations
- create repositories and services for agency profiles, accounts, contacts, opportunities, interactions, signals, and suppressions
- create basic API routes
- preserve import-boundary rules

Deliverables:

- new schema and migrations
- typed backend contracts
- repositories and service interfaces
- API tests
- migration tests

Exit criteria:

- accounts, contacts, and opportunities can be created, read, updated, and deduplicated
- suppression rules are enforced
- old job data is preserved or explicitly archived

### Phase 2: Frontend Sales Shell

Objectives:

- replace job terminology and navigation
- build agency profile and case-study management
- build account and opportunity pipeline views
- update dashboard and activity views

Deliverables:

- sales navigation
- agency onboarding
- opportunity cards and filters
- stage transitions
- next-action tracking

Exit criteria:

- a user can manually create and manage an opportunity from discovery through won/lost
- no job-search terminology remains in active sales screens

### Phase 3: Playbook A Discovery and Audit

Objectives:

- implement campaign configuration
- add Google Places discovery
- add safe company-site inspection
- add PageSpeed-hosted mobile Lighthouse audit evidence; keep a local Lighthouse binary as an optional later enhancement
- normalize and deduplicate accounts

Deliverables:

- provider adapters and fixtures
- audit result storage
- audit UI
- quality gate
- source provenance display

Exit criteria:

- a campaign can discover companies in a configured foreign market
- each accepted account has a canonical domain and source evidence
- an account can receive a repeatable, versioned audit

### Phase 3B: Intent Ingestion and Lead Inbox

Objectives:

- ingest user-provided CSV, JSON, JSONL, and pasted records
- normalize explicit project requests and company-building signals into SourceIntent
- classify website, app, software, chatbot/AI, automation, modernization, and partnership offers
- parse only explicitly stated budgets, dates, company identities, and contact routes
- deduplicate on source identity, source URL, and company/source evidence
- show raw evidence, provenance, warnings, and contact-use restrictions in a single lead inbox
- promote reviewed records into Account, Signal, Contact, and Opportunity without losing the source record

Deliverables:

- import batches and parsing diagnostics
- normalized intent repository and API
- deterministic classifier and budget parser with tests
- lead inbox UI with file upload, paste input, source link, review, reject, and promote controls
- bounded SAM.gov and EU TED procurement scans with official-notice provenance and duplicate handling
- a bounded WordPress Jobs scan that accepts current project/contract listings and excludes full-time employment posts
- a universal 60-day source-date gate, expired-deadline rejection, date-verification queue, and promotion-time freshness recheck
- source policy labels explaining why some forums are disabled or manual-only

Exit criteria:

- a user dataset can be imported without manually matching every column
- duplicate source records are identified instead of producing duplicate opportunities
- every displayed lead shows where it came from and what evidence supports its classification
- recent matching US and European public procurement notices and WordPress website projects can be pulled into the same inbox on demand
- promotion requires a credible company identity and creates an evidence-linked opportunity
- no scraped profile automatically becomes an outreach-eligible contact

### Phase 4: Scoring and Case-Study Matching

Objectives:

- implement deterministic opportunity scoring
- convert profile graph to agency capability graph
- index case studies and opportunity context in LanceDB
- display evidence, caps, and missing data

Deliverables:

- scoring criteria and tests
- graph migration
- vector matching
- score explanation UI

Exit criteria:

- identical evidence produces identical numeric scores
- every score links to its evidence
- semantic failure degrades visibly without changing deterministic points

### Phase 5: Contact Enrichment and Compliance

Objectives:

- add contact-provider interface
- integrate one email discovery/verification provider
- implement jurisdiction and eligibility rules
- implement suppression and deletion workflows

Deliverables:

- verified contact flow
- compliance decision service
- manual review queue
- suppression UI and API

Exit criteria:

- no opportunity can reach `approved` without an eligible, verified business contact
- opt-outs prevent future approval and sending
- unknown jurisdictions require review

### Phase 6: Sales Package Generation

Objectives:

- replace resume/cover-letter generation
- generate grounded audit and outreach assets
- add evidence citations and case-study selection
- create branded PDF output

Deliverables:

- research brief
- first email and follow-ups
- call and discovery material
- proposal outline
- audit PDF
- approval UI

Exit criteria:

- all factual generated claims can be traced to stored evidence
- regeneration produces versioned assets
- the user can edit and approve every message

### Phase 7: Interaction and Follow-Up CRM

Objectives:

- record sent/contacted actions
- manage replies, meetings, proposals, and next actions
- add pipeline value and conversion analytics

Deliverables:

- interaction timeline
- due-action dashboard
- reply classification
- revenue and source reporting

Exit criteria:

- every open opportunity has a next action
- funnel conversion can be measured by source, playbook, market, and offer

### Phase 8: Optional Sending Integrations

This phase is not part of the initial MVP.

Requirements before entry:

- compliance review completed
- sender domain authenticated
- suppression and bounce handling tested
- manual workflow has demonstrated useful reply rates
- volume and frequency policies approved

Possible integrations:

- Gmail or Google Workspace draft creation
- Microsoft Graph draft creation
- approved CRM export
- calendar and meeting synchronization

Direct sending remains human-triggered. Autonomous browser messaging remains out of scope.

### Phase 9: Additional Playbooks and Team Features

- Product and Software Engineering playbook
- RFP and Procurement playbook
- Agency Partnership playbook
- team users and ownership
- role-based access
- hosted provider catalog without uploading private CRM data
- configurable analytics and learning models

---

## 16. Testing and Verification

### 16.1 Required automated coverage

- database migration and rollback tests
- account-domain normalization and deduplication tests
- source-adapter fixture tests
- quality-gate reason-code tests
- deterministic scoring tests
- score cap and exclusion tests
- jurisdiction policy tests
- suppression enforcement tests
- evidence-grounding tests for generated packages
- API authentication tests
- WebSocket event tests
- frontend type checks and component tests
- Tauri sidecar smoke tests
- privacy tests ensuring secrets and personal data are not logged

### 16.2 Golden fixtures

Maintain sanitized fixtures representing:

- high-fit US website prospect
- weak prospect with no observable need
- UK incorporated company
- UK sole trader requiring different treatment
- EU contact with first-contact notice requirements
- Australian contact requiring consent/manual review
- duplicate company from multiple sources
- stale funding or audit signal
- opted-out contact rediscovered by a later scan
- RFP with explicit budget and deadline

### 16.3 Release gates

Before merging a phase:

- frontend typecheck passes
- frontend tests pass
- frontend production build passes
- backend tests pass
- import-boundary tests pass
- Rust check passes when Tauri code changes
- migrations are tested against a copy of existing data
- no secrets or real prospect data are committed
- documentation matches behavior

---

## 17. Success Metrics

The system should optimize for qualified conversations and revenue, not scraped-record volume.

Primary metrics:

- accounts accepted by quality gate
- qualified opportunities per 100 discovered accounts
- percentage with verified eligible contacts
- outreach approval rate
- positive reply rate
- meetings booked
- proposals sent
- win rate
- average project value
- pipeline value by market and playbook
- revenue by source
- time from discovery to first qualified conversation

Quality and safety metrics:

- duplicate rate
- bounce rate
- opt-out rate
- spam complaint rate
- unsupported or incorrect generated claims
- stale-signal rate
- manual-review rate
- false-positive audit findings

Do not treat email open rate as a primary success metric.

---

## 18. MVP Definition

The MVP is complete when a user can:

1. Configure an agency profile with approved case studies.
2. Define a website-modernization campaign for the US or UK.
3. Discover accounts through an approved business-data source.
4. Deduplicate accounts by canonical domain.
5. Run and review a website audit.
6. See an explainable deterministic opportunity score.
7. Add or verify an eligible business contact.
8. Generate a grounded outreach and audit package.
9. Edit and approve the first message.
10. Record manual contact, reply, meeting, proposal, and outcome.
11. Enforce opt-outs and do-not-contact status.
12. Review conversion performance by source and campaign.

Direct email sending, LinkedIn automation, autonomous sequences, and a universal multi-playbook crawler are not required for MVP completion.

---

## 19. Explicit Non-Goals

- scraping LinkedIn or automating LinkedIn activity
- bypassing CAPTCHAs or access controls
- creating a mass-email blasting tool
- collecting large volumes of personal data
- purchasing unverified contact databases
- fully autonomous outreach
- claiming guaranteed outcomes
- replacing legal or compliance review with an LLM
- supporting every country at launch
- supporting every industry with one generic score
- preserving job-search features in the first sales-focused product
- building a cloud multi-tenant CRM before the local product works

---

## 20. Documentation and Naming Rules

Use these canonical terms in new code and UI:

| Avoid | Use |
| --- | --- |
| candidate | agency |
| job lead | account or opportunity |
| job description | account context or project brief |
| job fit | opportunity fit |
| application | outreach or opportunity |
| resume | capability brief or audit |
| cover letter | outreach email |
| employer | prospect account |
| applied | contacted |
| rejected | lost or disqualified |

Temporary compatibility shims may retain old names during migrations, but new domain logic must use sales terminology.

Architecture and README documentation must be updated during the same phase as behavior. Stale autonomous-job-seeking language must not remain in the final sales product.

---

## 21. Licensing and Provenance

The repository is currently AGPL-3.0-only. Preserve copyright, license, and attribution notices while creating the fork. Before distributing, hosting, relicensing, or offering the modified application to customers, review AGPL obligations with qualified counsel.

Do not copy data from commercial providers beyond the rights granted by their API plan and terms. Provider credentials and retrieved prospect data must never be committed to the repository.

---

## 22. Decision Log

Record material changes here before implementing them.

| Date | Decision | Reason | Status |
| --- | --- | --- | --- |
| 2026-07-13 | Convert the hiring product into a dedicated agency sales product rather than adding a mixed job/sales mode | The existing domain assumptions are job-specific; a focused fork reduces complexity and conflicting UX | Approved |
| 2026-07-13 | Prioritize international clients while retaining high-value Indian prospects | The business wants higher project values without excluding credible Indian opportunities | Approved |
| 2026-07-13 | Implement Website and Conversion Modernization as the first playbook | The need can be observed and supported with reproducible website evidence | Approved |
| 2026-07-13 | Use deterministic qualification scores and evidence-grounded LLM generation | Scores must remain stable and outreach must not fabricate facts | Approved |
| 2026-07-13 | Require human approval before external communication | Reduces compliance, reputation, and hallucination risk | Approved |
| 2026-07-13 | Prohibit LinkedIn scraping and messaging automation | LinkedIn explicitly restricts these activities and account risk is unacceptable | Approved |
| 2026-07-13 | Model accounts, contacts, opportunities, signals, and interactions separately | A single denormalized job-lead table is insufficient for a sales CRM | Approved |
| 2026-07-13 | Support a one-command local website mode alongside the Tauri desktop shell | Browser use removes desktop startup friction while retaining the existing local-first privacy boundary and backend | Approved |
| 2026-07-13 | Store website audits as immutable versions with bounded public-network inspection | Repeatable evidence and content hashes make changes reviewable while SSRF controls prevent the audit feature from reaching local or private infrastructure | Approved |
| 2026-07-13 | Treat Google Places results as transient provider content and persist only permitted identifiers unless facts are independently verified | Google Places storage and attribution policies restrict caching of provider content; the sales database must not become an unauthorized copy | Approved |
| 2026-07-13 | Make all-size broad discovery the default and advanced segmentation optional | The agency wants relevant development prospects across company sizes without repeatedly declaring campaign details; relevance will be confirmed through user review and website evidence | Approved |
| 2026-07-22 | Treat agency setup as persistent one-time configuration | Discovery should reuse the saved agency profile; repeatedly asking for the same business details adds friction and does not improve lead quality | Approved |
| 2026-07-22 | Add a SourceIntent lead inbox and user-data import before scoring and drafting | Project posts and externally supplied company/person data need normalization, deduplication, provenance, and review before becoming CRM entities | Approved |
| 2026-07-22 | Support the full software-service taxonomy without a maximum project scale | The agency can deliver websites, apps, custom software, chatbots/AI, automation, modernization, and partnerships across budgets; missing budgets must remain unknown | Approved |
| 2026-07-22 | Disable Reddit commercial collection without an agreement and restrict GitHub/Hacker News to research context | Current platform terms do not support treating public forum/user data as a free commercial outreach database | Approved |
| 2026-07-22 | Build initial automated intent feeds from procurement APIs, configured public feeds, and official company sources | SAM.gov and TED explicitly provide published opportunity APIs for reuse and preserve strong source provenance | Approved |
| 2026-07-22 | Enforce a 60-day maximum active lead age and reject passed deadlines across every ingestion path | Old or closed requests waste review time; source dates must be verified consistently before a lead can enter the client pipeline | Approved |
| 2026-07-22 | Add WordPress Jobs as the first keyless website-project feed and exclude employment posts | Its official RSS feed and short listing lifetime provide fresh, explicit website demand while linked public pages supply project metadata and the application route | Approved |
| 2026-07-22 | Use JustHireUs as the current working product name | It preserves the existing identity while reframing the product as a direct invitation for businesses to hire the agency for software delivery | Approved as working name; final domain and trademark clearance pending |
| 2026-07-22 | Keep JustHireUs provisional after preliminary public clearance research | The exact-name `.com` is registered and registry ownership is not public; web searches did not establish a directly conflicting software product or provide sufficient trademark clearance | Working name retained; owner confirmation and formal trademark search required before launch |

---

## 23. Implementation Rule for Future Work

Before starting any implementation task:

1. Identify the relevant phase and exit criteria in this file.
2. Confirm the task does not violate an explicit non-goal or source restriction.
3. Inspect existing user changes and preserve unrelated work.
4. Update contracts and migrations before dependent UI behavior.
5. Add tests for business rules, especially scoring, eligibility, and suppression.
6. Keep generated claims tied to stored evidence.
7. Run the applicable release gates.
8. Update this plan and the Decision Log if the implementation requires a product-direction change.

If a requested feature conflicts with this plan, stop and resolve the conflict in the Decision Log rather than silently implementing a different product.
