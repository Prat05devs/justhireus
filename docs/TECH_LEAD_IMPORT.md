# Tech Lead Import Format

Open **Lead Inbox** in JustHireUs to upload a file or paste records. Supported files are CSV, JSON, JSONL/NDJSON, and TXT up to 5 MB or 5,000 records per batch.

The importer automatically recognizes common column names, so a perfect template is not required. It preserves the complete original row beside the normalized lead.

## Recommended Fields

| Meaning | Recommended column | Also recognized |
| --- | --- | --- |
| Unique source ID | `source_record_id` | `record_id`, `post_id`, `external_id`, `id` |
| Reference | `source_url` | `post_url`, `reference_url`, `url`, `link` |
| Company | `company_name` | `company`, `organization`, `business_name` |
| Official website | `website_url` | `company_website`, `official_website`, `website` |
| Company domain | `company_domain` | `domain` |
| Person/poster | `poster_name` | `author`, `contact_name`, `person_name` |
| Person's role | `poster_role` | `contact_role`, `job_title`, `title`, `role` |
| Business email | `public_contact_email` | `business_email`, `contact_email`, `email` |
| Phone | `public_contact_phone` | `contact_phone`, `phone`, `telephone` |
| Public profile | `public_profile_url` | `profile_url`, `profile`, `linkedin_url` |
| Project or signal text | `raw_text` | `project_description`, `description`, `requirements`, `content`, `post`, `text`, `brief` |
| Published budget | `budget_text` | `project_budget`, `budget`, `price_range` |
| Deadline | `deadline_text` | `deadline`, `timeline`, `due_date` |
| Location | `location` | `country`, `region`, `city` |
| Post date | `posted_at` | `published_at`, `created_at`, `date`, `posted_date` |
| Product work | `primary_offer` | `project_type`, `service`, `service_needed`, `offer` |

Accepted `primary_offer` values are `website`, `mobile_app`, `web_app`, `custom_software`, `chatbot_ai`, `automation_integration`, `modernization`, `delivery_partnership`, and `unknown`. The importer also classifies records from their text.

## CSV Example

```csv
source_record_id,source_url,company_name,website_url,poster_name,poster_role,public_contact_email,raw_text,budget_text,deadline_text,location,posted_at
brief-104,https://briefs.example/104,Northstar Labs,https://northstar.example,Jordan Lee,Founder,jordan@northstar.example,"Looking for a delivery team to build an iOS and Android app with an AI chatbot","USD 25k-40k","2026-08-30","United States","2026-07-20"
```

## JSON Example

```json
[
  {
    "id": "brief-104",
    "post_url": "https://briefs.example/104",
    "company": "Northstar Labs",
    "website": "https://northstar.example",
    "author": "Jordan Lee",
    "description": "Looking for a delivery team to build an iOS and Android app with an AI chatbot",
    "budget": "USD 25k-40k",
    "posted_at": "2026-07-20"
  }
]
```

## Safety and Review

- Record the real origin in the **source label** field before importing.
- Do not import leaked, private, or purchased data without documented permitted use.
- A public profile or email is not treated as outreach permission.
- Imported contact routes start as `unverified` and `manual_review`.
- Missing budgets remain unknown; JustHireUs does not estimate them from company size.
- Dates older than 60 days and records with passed deadlines are rejected during ingestion.
- Missing or unreadable posting dates enter the **Date needs verification** view and must be confirmed from the original source before promotion.
- LinkedIn is manual-link-only. Reddit collection remains disabled without commercial approval.
