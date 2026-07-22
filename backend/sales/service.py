from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from typing import Any

from core.events import EventBus
from data.repository import Repository, create_repository
from data.sqlite.connection import DEFAULT_DB_PATH
from sales.audit import PageSpeedAuditor, WebsiteAuditor, merge_pagespeed_evidence
from sales.discovery import GooglePlacesDiscovery
from sales.freshness import annotate_freshness, enforce_ingestion_freshness, evaluate_freshness, freshness_sort_key
from sales.intent import normalize_intent_record, parse_import_file, parse_pasted_text
from sales.procurement import SAMOpportunityDiscovery, TEDOpportunityDiscovery
from sales.public_feeds import WordPressJobsDiscovery
from sales.source_contracts import IntentDiscoveryBatch, IntentRecord, IntentSourceImportSpec


SAM_IMPORT = IntentSourceImportSpec(
    source_name="SAM.gov",
    source_description="official Opportunities API",
    completion_event="sam_opportunity_scan_completed",
)
TED_IMPORT = IntentSourceImportSpec(
    source_name="EU TED",
    source_description="official Search API v3",
    completion_event="ted_opportunity_scan_completed",
)
WORDPRESS_JOBS_IMPORT = IntentSourceImportSpec(
    source_name="WordPress Jobs",
    source_description="public RSS feed and project listings",
    completion_event="wordpress_jobs_scan_completed",
)


class SalesService:
    def __init__(
        self,
        repo: Repository | None = None,
        *,
        event_bus: EventBus | None = None,
        website_auditor: WebsiteAuditor | None = None,
        pagespeed_auditor: PageSpeedAuditor | None = None,
        places_discovery: GooglePlacesDiscovery | None = None,
        sam_discovery: SAMOpportunityDiscovery | None = None,
        ted_discovery: TEDOpportunityDiscovery | None = None,
        wordpress_jobs_discovery: WordPressJobsDiscovery | None = None,
        db_path: str = DEFAULT_DB_PATH,
    ) -> None:
        self.repo = repo or create_repository()
        self.event_bus = event_bus
        self.website_auditor = website_auditor or WebsiteAuditor()
        self.pagespeed_auditor = pagespeed_auditor or PageSpeedAuditor()
        self.places_discovery = places_discovery or GooglePlacesDiscovery()
        self.sam_discovery = sam_discovery or SAMOpportunityDiscovery()
        self.ted_discovery = ted_discovery or TEDOpportunityDiscovery()
        self.wordpress_jobs_discovery = wordpress_jobs_discovery or WordPressJobsDiscovery()
        self.db_path = db_path

    async def _call(self, name: str, *args, **kwargs):
        kwargs["db_path"] = self.db_path
        return await asyncio.to_thread(getattr(self.repo.sales, name), *args, **kwargs)

    async def _publish(self, event_type: str, data: dict[str, Any]) -> None:
        if self.event_bus is not None:
            await self.event_bus.publish(event_type, {"type": event_type.upper(), "data": data})

    async def get_agency_profile(self, agency_id: str = "default"):
        return await self._call("get_agency_profile", agency_id)

    async def save_agency_profile(self, data: dict):
        profile = await self._call("upsert_agency_profile", data)
        await self._publish("agency_profile_updated", profile)
        return profile

    async def list_case_studies(self, agency_id: str = "default"):
        return await self._call("list_case_studies", agency_id)

    async def create_case_study(self, data: dict):
        case_study = await self._call("create_case_study", data)
        await self._publish("case_study_created", case_study)
        return case_study

    async def list_accounts(self, *, country: str = "", status: str = "", limit: int = 200):
        return await self._call("list_accounts", country=country, status=status, limit=limit)

    async def get_account(self, account_id: str):
        return await self._call("get_account", account_id)

    async def create_account(self, data: dict):
        account, deduplicated = await self._call("create_account", data)
        result = {**account, "deduplicated": deduplicated}
        if not deduplicated:
            await self._publish("account_created", account)
        return result

    async def update_account(self, account_id: str, changes: dict):
        account = await self._call("update_account", account_id, changes)
        await self._publish("account_updated", account)
        return account

    async def list_contacts(self, account_id: str):
        return await self._call("list_contacts", account_id)

    async def get_contact(self, contact_id: str):
        return await self._call("get_contact", contact_id)

    async def create_contact(self, data: dict):
        contact, deduplicated = await self._call("create_contact", data)
        result = {**contact, "deduplicated": deduplicated}
        if not deduplicated:
            await self._publish("contact_created", contact)
        return result

    async def update_contact(self, contact_id: str, changes: dict):
        contact = await self._call("update_contact", contact_id, changes)
        await self._publish("contact_updated", contact)
        return contact

    async def list_opportunities(self, *, stage: str = "", account_id: str = "", limit: int = 200):
        return await self._call("list_opportunities", stage=stage, account_id=account_id, limit=limit)

    async def get_opportunity(self, opportunity_id: str):
        return await self._call("get_opportunity", opportunity_id)

    async def create_opportunity(self, data: dict):
        opportunity = await self._call("create_opportunity", data)
        await self._publish("opportunity_created", opportunity)
        return opportunity

    async def update_opportunity(self, opportunity_id: str, changes: dict):
        opportunity = await self._call("update_opportunity", opportunity_id, changes)
        await self._publish("opportunity_updated", opportunity)
        return opportunity

    async def set_opportunity_stage(self, opportunity_id: str, stage: str, reason: str = ""):
        opportunity = await self._call("set_opportunity_stage", opportunity_id, stage, reason)
        await self._publish("opportunity_stage_changed", opportunity)
        return opportunity

    async def list_signals(self, account_id: str):
        return await self._call("list_signals", account_id)

    async def create_signal(self, data: dict):
        signal = await self._call("create_signal", data)
        await self._publish("account_signal_created", signal)
        return signal

    async def list_interactions(self, opportunity_id: str):
        return await self._call("list_interactions", opportunity_id)

    async def create_interaction(self, data: dict):
        interaction = await self._call("create_interaction", data)
        await self._publish("interaction_created", interaction)
        return interaction

    async def list_suppressions(self):
        return await self._call("list_suppressions")

    async def create_suppression(self, data: dict):
        suppression = await self._call("create_suppression", data)
        await self._publish("suppression_created", suppression)
        return suppression

    async def list_events(self, entity_type: str, entity_id: str):
        return await self._call("list_events", entity_type, entity_id)

    async def list_activity(self, limit: int = 200):
        return await self._call("list_activity", limit)

    async def list_campaigns(self, *, status: str = "", limit: int = 200):
        return await self._call("list_campaigns", status=status, limit=limit)

    async def get_campaign(self, campaign_id: str):
        return await self._call("get_campaign", campaign_id)

    async def create_campaign(self, data: dict):
        campaign = await self._call("create_campaign", data)
        await self._publish("campaign_created", campaign)
        return campaign

    async def update_campaign(self, campaign_id: str, changes: dict):
        campaign = await self._call("update_campaign", campaign_id, changes)
        await self._publish("campaign_updated", campaign)
        return campaign

    async def list_website_audits(self, *, account_id: str = "", campaign_id: str = "", limit: int = 200):
        return await self._call("list_website_audits", account_id=account_id, campaign_id=campaign_id, limit=limit)

    async def audit_account_website(self, account_id: str, *, campaign_id: str | None = None, url: str = ""):
        account = await self.get_account(account_id)
        if account is None:
            raise LookupError("account not found")
        if campaign_id and await self.get_campaign(campaign_id) is None:
            raise LookupError("campaign not found")
        requested_url = url.strip() or account.get("website_url", "")
        checked_at = datetime.now(timezone.utc).isoformat()
        try:
            result = await self.website_auditor.inspect(requested_url)
        except ValueError:
            raise
        except RuntimeError as exc:
            result = {
                "status": "failed",
                "final_url": "",
                "http_status": 0,
                "response_ms": 0,
                "content_type": "",
                "page_title": "",
                "meta_description": "",
                "viewport_present": False,
                "https_enabled": requested_url.lower().startswith("https://"),
                "h1_count": 0,
                "form_count": 0,
                "link_count": 0,
                "image_count": 0,
                "images_without_alt": 0,
                "quality_score": 0,
                "quality_gate_status": "rejected",
                "quality_gate_reasons": [str(exc)],
                "signals": [],
                "evidence": {"auditor": "justhireus_html_v1"},
                "content_hash": "",
                "error": str(exc),
            }
        if result.get("status") == "completed" and result.get("final_url"):
            try:
                pagespeed = await self.pagespeed_auditor.inspect(
                    result["final_url"],
                    str(os.environ.get("PAGESPEED_API_KEY", "")).strip(),
                )
                result = merge_pagespeed_evidence(result, pagespeed)
            except (ValueError, RuntimeError) as exc:
                evidence = dict(result.get("evidence") or {})
                evidence["pagespeed"] = {
                    "status": "unavailable",
                    "provider": "google_pagespeed_insights_v5",
                    "error": str(exc),
                }
                result["evidence"] = evidence
        audit = await self._call("create_website_audit", {
            "account_id": account_id,
            "campaign_id": campaign_id,
            "requested_url": requested_url,
            "checked_at": checked_at,
            **result,
        })
        await self._publish("website_audit_created", audit)
        return audit

    def _google_places_key(self) -> str:
        return str(
            os.environ.get("GOOGLE_PLACES_API_KEY", "")
            or self.repo.settings.get_setting("google_places_api_key", "", db_path=self.db_path)
            or ""
        ).strip()

    async def google_places_status(self):
        key = self._google_places_key()
        return {"configured": bool(key), "source": "environment" if os.environ.get("GOOGLE_PLACES_API_KEY") else "local_settings" if key else ""}

    async def save_google_places_key(self, api_key: str):
        await asyncio.to_thread(
            self.repo.settings.save_settings,
            {"google_places_api_key": api_key.strip()},
            self.db_path,
        )
        return {"configured": bool(api_key.strip()), "source": "local_settings" if api_key.strip() else ""}

    async def discover_campaign(self, campaign_id: str, *, max_results: int = 20):
        campaign = await self.get_campaign(campaign_id)
        if campaign is None:
            raise LookupError("campaign not found")
        if campaign.get("discovery_provider") != "google_places":
            raise ValueError("campaign discovery provider must be google_places")
        return await self.places_discovery.discover(campaign, self._google_places_key(), max_results=max_results)

    async def import_intent_records(
        self,
        *,
        source_name: str,
        records: list[dict],
        original_filename: str = "",
        input_format: str = "records",
    ):
        normalized: list[dict] = []
        rejected: list[str] = []
        batch_warnings: list[str] = []
        restricted_sources = {"reddit", "linkedin", "x", "twitter", "upwork"}
        if source_name.strip().lower() in restricted_sources:
            batch_warnings.append(
                "This source is restricted for automated commercial collection. Confirm the dataset's origin and permitted use before outreach."
            )
        for index, record in enumerate(records, start=1):
            try:
                normalized.append(enforce_ingestion_freshness(normalize_intent_record(record, source_name)))
            except (TypeError, ValueError) as exc:
                rejected.append(f"Row {index}: {exc}")
        result = await self._call(
            "create_intent_import",
            {
                "source_name": source_name,
                "original_filename": original_filename,
                "input_format": input_format,
                "input_count": len(records),
            },
            normalized,
            rejected_count=len(rejected),
            batch_warnings=[*batch_warnings, *rejected[:50]],
        )
        await self._publish("intent_import_completed", result["batch"])
        return result

    async def import_intent_file(self, *, source_name: str, filename: str, content: bytes):
        input_format, records = parse_import_file(filename, content)
        return await self.import_intent_records(
            source_name=source_name,
            records=records,
            original_filename=filename,
            input_format=input_format,
        )

    async def import_intent_paste(self, *, source_name: str, text: str):
        records = parse_pasted_text(text)
        return await self.import_intent_records(
            source_name=source_name,
            records=records,
            original_filename="pasted-data",
            input_format="paste",
        )

    async def list_import_batches(self, limit: int = 100):
        return await self._call("list_import_batches", limit)

    async def list_source_intents(self, *, review_status: str = "", primary_offer: str = "", limit: int = 500):
        intents = await self._call(
            "list_source_intents",
            review_status=review_status,
            primary_offer=primary_offer,
            limit=limit,
        )
        annotated = [annotate_freshness(intent) for intent in intents]
        return sorted(annotated, key=freshness_sort_key)

    async def get_source_intent(self, intent_id: str):
        intent = await self._call("get_source_intent", intent_id)
        return annotate_freshness(intent) if intent is not None else None

    async def update_source_intent(self, intent_id: str, changes: dict):
        intent = annotate_freshness(await self._call("update_source_intent", intent_id, changes))
        await self._publish("source_intent_updated", intent)
        return intent

    async def promote_source_intent(self, intent_id: str, overrides: dict):
        intent = await self.get_source_intent(intent_id)
        if intent is None:
            raise LookupError("source intent not found")
        if intent.get("review_status") == "rejected":
            raise ValueError("a rejected source intent cannot be promoted")
        if intent.get("review_status") == "promoted":
            account = await self.get_account(intent.get("account_id", ""))
            opportunity = await self.get_opportunity(intent.get("opportunity_id", ""))
            return {"intent": intent, "account": account, "opportunity": opportunity, "deduplicated": True}

        company_name = (overrides.get("company_name") or intent.get("company_name") or intent.get("poster_company") or "").strip()
        company_domain = (overrides.get("company_domain") or intent.get("company_domain") or "").strip()
        website_url = (overrides.get("website_url") or intent.get("website_url") or "").strip()
        if not company_name:
            raise ValueError("company name is required before promotion")
        if not company_domain and not website_url:
            raise ValueError("company website or domain is required before promotion")
        freshness_candidate = {
            **intent,
            "posted_at": overrides.get("posted_at") or intent.get("posted_at", ""),
            "deadline_text": overrides.get("deadline_text") or intent.get("deadline_text", ""),
        }
        freshness = evaluate_freshness(freshness_candidate)
        if not freshness["is_actionable"]:
            raise ValueError(f"lead cannot be promoted: {freshness['freshness_reason']}")
        date_changes = {
            key: freshness_candidate[key]
            for key in ("posted_at", "deadline_text")
            if freshness_candidate.get(key) != intent.get(key)
        }
        if date_changes:
            intent = await self.update_source_intent(intent_id, date_changes)
        source_url = intent.get("source_url") or website_url
        account_result = await self.create_account({
            "name": company_name,
            "domain": company_domain,
            "website_url": website_url,
            "description": intent.get("evidence_excerpt", ""),
            "country": intent.get("location", ""),
            "source_refs": [{
                "source": intent.get("source_name", "user_import"),
                "url": intent.get("source_url", ""),
                "intent_id": intent_id,
                "observed_at": intent.get("observed_at", ""),
            }],
            "data_confidence": intent.get("confidence", 0),
        })
        account_id = account_result["account_id"]
        await self.create_signal({
            "account_id": account_id,
            "signal_type": f"source_intent:{intent.get('source_kind', 'unknown')}",
            "value": intent.get("evidence_excerpt") or intent.get("raw_text", "")[:600],
            "severity": 80 if intent.get("source_kind") in {"explicit_request", "procurement"} else 50,
            "confidence": intent.get("confidence", 0),
            "source_url": intent.get("source_url", ""),
            "observed_at": intent.get("observed_at") or datetime.now(timezone.utc).isoformat(),
            "raw_evidence": {"intent_id": intent_id, "source_record_id": intent.get("source_record_id", "")},
        })
        offer = intent.get("primary_offer", "unknown")
        playbook = (
            "rfp_procurement" if intent.get("source_kind") == "procurement"
            else "agency_partnership" if offer == "delivery_partnership"
            else "website_modernization" if offer in {"website", "modernization"}
            else "product_engineering"
        )
        label = offer.replace("_", " ").title() if offer != "unknown" else "Software opportunity"
        opportunity = await self.create_opportunity({
            "account_id": account_id,
            "playbook_id": playbook,
            "name": f"{company_name} — {label}",
            "service_line": offer,
            "problem_summary": intent.get("raw_text", "")[:12000],
            "trigger_summary": intent.get("evidence_excerpt", ""),
            "estimated_value": intent.get("budget_min", 0),
            "currency": intent.get("currency") or "USD",
            "timing_score": 18 if intent.get("source_kind") in {"explicit_request", "procurement"} else 10,
            "need_score": 25 if offer != "unknown" else 10,
            "score_reason": "Initial deterministic score from imported source intent; full scoring is still required.",
            "next_action": "Verify company identity, source evidence, and contact eligibility",
        })
        if source_url and any((intent.get("public_contact_email"), intent.get("public_contact_phone"), intent.get("public_profile_url"))):
            await self.create_contact({
                "account_id": account_id,
                "name": intent.get("poster_name", ""),
                "role": intent.get("poster_role", ""),
                "business_email": intent.get("public_contact_email", ""),
                "phone": intent.get("public_contact_phone", ""),
                "public_profile_url": intent.get("public_profile_url", ""),
                "source_url": source_url,
                "verification_status": "unverified",
                "contact_type": "unknown",
                "outreach_eligibility": "manual_review",
                "eligibility_reason": "Imported public route; verify business context, jurisdiction, and permission before outreach.",
            })
        promoted = annotate_freshness(
            await self._call("mark_source_intent_promoted", intent_id, account_id, opportunity["opportunity_id"])
        )
        await self._publish("source_intent_promoted", promoted)
        return {
            "intent": promoted,
            "account": account_result,
            "opportunity": opportunity,
            "deduplicated": bool(account_result.get("deduplicated")),
        }

    def _sam_key(self) -> str:
        return str(
            os.environ.get("SAM_GOV_API_KEY", "")
            or self.repo.settings.get_setting("sam_gov_api_key", "", db_path=self.db_path)
            or ""
        ).strip()

    async def sam_status(self):
        key = self._sam_key()
        return {"configured": bool(key), "source": "environment" if os.environ.get("SAM_GOV_API_KEY") else "local_settings" if key else ""}

    async def save_sam_key(self, api_key: str):
        await asyncio.to_thread(
            self.repo.settings.save_settings,
            {"sam_gov_api_key": api_key.strip()},
            self.db_path,
        )
        return {"configured": bool(api_key.strip()), "source": "local_settings" if api_key.strip() else ""}

    async def scan_sam_opportunities(self, *, days: int = 30, max_results: int = 80) -> dict[str, Any]:
        discovery = await self.sam_discovery.discover(self._sam_key(), days=days, max_results=max_results)
        return await self._store_discovery_import(discovery, SAM_IMPORT)

    async def scan_ted_opportunities(self, *, days: int = 30, max_results: int = 80) -> dict[str, Any]:
        discovery = await self.ted_discovery.discover(days=days, max_results=max_results)
        return await self._store_discovery_import(discovery, TED_IMPORT)

    @staticmethod
    def _filter_ingestible_records(records: list[IntentRecord]) -> tuple[list[IntentRecord], list[str]]:
        """Apply the same freshness boundary to every discovery provider."""
        accepted: list[IntentRecord] = []
        rejected: list[str] = []
        for record in records:
            try:
                accepted.append(enforce_ingestion_freshness(record))
            except ValueError as exc:
                label = record.get("source_record_id") or record.get("source_url") or "source record"
                rejected.append(f"{label}: {exc}")
        return accepted, rejected

    async def _store_discovery_import(
        self,
        discovery: IntentDiscoveryBatch,
        spec: IntentSourceImportSpec,
    ) -> dict[str, Any]:
        """Apply shared quality gates and persist a provider-neutral batch."""

        discovered_records = discovery.records
        records, rejected = self._filter_ingestible_records(discovered_records)
        result = await self._call(
            "create_intent_import",
            {
                "source_name": spec.source_name,
                "original_filename": spec.source_description,
                "input_format": "api",
                "input_count": len(discovered_records),
            },
            records,
            rejected_count=len(rejected),
            batch_warnings=[*discovery.errors, *rejected][:50],
        )
        result["discovery"] = discovery.api_metadata()
        await self._publish(spec.completion_event, result["batch"])
        return result

    async def scan_wordpress_jobs(self, *, max_results: int = 30) -> dict[str, Any]:
        discovery = await self.wordpress_jobs_discovery.discover(max_results=max_results)
        return await self._store_discovery_import(discovery, WORDPRESS_JOBS_IMPORT)


def create_sales_service(
    repo: Repository | None = None,
    *,
    event_bus: EventBus | None = None,
    website_auditor: WebsiteAuditor | None = None,
    pagespeed_auditor: PageSpeedAuditor | None = None,
    places_discovery: GooglePlacesDiscovery | None = None,
    sam_discovery: SAMOpportunityDiscovery | None = None,
    ted_discovery: TEDOpportunityDiscovery | None = None,
    wordpress_jobs_discovery: WordPressJobsDiscovery | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> SalesService:
    return SalesService(
        repo,
        event_bus=event_bus,
        website_auditor=website_auditor,
        pagespeed_auditor=pagespeed_auditor,
        places_discovery=places_discovery,
        sam_discovery=sam_discovery,
        ted_discovery=ted_discovery,
        wordpress_jobs_discovery=wordpress_jobs_discovery,
        db_path=db_path,
    )
