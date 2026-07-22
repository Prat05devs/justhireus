from __future__ import annotations

import importlib
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.dependencies import get_sales_service  # noqa: E402
from api.routers.sales import router  # noqa: E402
from core.errors import DiscoveryError  # noqa: E402
from data.sqlite import sales  # noqa: E402
from sales.intent import normalize_intent_record, parse_budget  # noqa: E402
from sales.freshness import evaluate_freshness  # noqa: E402
from sales.procurement import (  # noqa: E402
    SAMOpportunityDiscovery,
    SAM_TECH_QUERIES,
    TEDOpportunityDiscovery,
    TED_SEARCH_URL,
)
from sales.public_feeds import WORDPRESS_JOBS_FEED_URL, WordPressJobsDiscovery  # noqa: E402
from sales.source_contracts import IntentDiscoveryBatch  # noqa: E402
from sales.service import create_sales_service  # noqa: E402


class SalesIntentTestCase(unittest.TestCase):
    def setUp(self):
        candidate = sys.modules.get("sqlite3")
        if candidate is None or not hasattr(candidate, "Row"):
            sys.modules.pop("sqlite3", None)
            candidate = importlib.import_module("sqlite3")
        from data.sqlite import connection

        connection.sqlite3 = candidate
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tempdir.name) / "crm.db")
        self.service = create_sales_service(db_path=self.db_path)
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_sales_service] = lambda: self.service
        self.client = TestClient(app)

    def tearDown(self):
        self.tempdir.cleanup()


class TestIntentNormalization(SalesIntentTestCase):
    def test_classifies_explicit_software_need_and_preserves_budget(self):
        intent = normalize_intent_record({
            "company": "Northstar Labs",
            "website": "https://northstar.example/about",
            "post_url": "https://community.example/posts/42",
            "description": "We are looking for a team to build an iOS and Android app with an AI chatbot.",
            "budget": "USD $25k - $40k",
        }, "customer_community")

        self.assertEqual(intent["source_kind"], "explicit_request")
        self.assertEqual(intent["primary_offer"], "chatbot_ai")
        self.assertIn("mobile_app", intent["secondary_offers"])
        self.assertEqual(intent["company_domain"], "northstar.example")
        self.assertEqual((intent["budget_min"], intent["budget_max"], intent["currency"]), (25000, 40000, "USD"))

    def test_missing_budget_is_not_inferred(self):
        intent = normalize_intent_record({
            "company": "Acme",
            "website": "https://acme.example",
            "description": "We are building a marketplace and need a development partner.",
        }, "manual")

        self.assertEqual(intent["budget_text"], "")
        self.assertEqual(intent["budget_min"], 0)
        self.assertEqual(intent["budget_max"], 0)
        self.assertEqual(intent["currency"], "")

    def test_budget_parser_handles_international_formats(self):
        self.assertEqual(parse_budget("£10k–£15k"), (10000, 15000, "GBP"))
        self.assertEqual(parse_budget("EUR 50,000"), (50000, 50000, "EUR"))

    def test_freshness_bands_and_expired_deadline(self):
        now = datetime(2026, 7, 22, tzinfo=timezone.utc)
        hot = evaluate_freshness({"posted_at": "2026-07-20", "deadline_text": ""}, now=now)
        recent = evaluate_freshness({"posted_at": "2026-06-01", "deadline_text": ""}, now=now)
        expired = evaluate_freshness({"posted_at": "2026-07-20", "deadline_text": "2026-07-21"}, now=now)

        self.assertEqual(hot["freshness_status"], "hot")
        self.assertEqual(recent["freshness_status"], "recent")
        self.assertEqual(expired["freshness_status"], "expired")
        self.assertFalse(expired["is_actionable"])

    def test_discovery_metadata_cannot_override_canonical_contract_fields(self):
        batch = IntentDiscoveryBatch(
            provider="trusted-provider",
            records=[{"source_record_id": "one"}],
            errors=["provider warning"],
            metadata={"provider": "spoofed", "records": ["leak"], "errors": [], "cursor": "next"},
        )

        self.assertEqual(batch.api_metadata(), {
            "cursor": "next",
            "provider": "trusted-provider",
            "errors": ["provider warning"],
        })


class TestIntentImportAndPromotion(SalesIntentTestCase):
    def _record(self):
        return {
            "id": "post-123",
            "company": "Northstar Labs",
            "website": "https://northstar.example",
            "post_url": "https://community.example/posts/123",
            "author": "Jordan Lee",
            "email": "jordan@northstar.example",
            "description": "Looking for a development team to build a SaaS MVP. Budget USD 30k-50k.",
            "budget": "USD 30k-50k",
            "posted_at": datetime.now(timezone.utc).date().isoformat(),
        }

    def test_records_import_deduplicates_and_keeps_provenance(self):
        first = self.client.post("/api/v1/sales/imports/records", json={
            "source_name": "partner_export",
            "records": [self._record()],
        })
        second = self.client.post("/api/v1/sales/imports/records", json={
            "source_name": "partner_export",
            "records": [self._record()],
        })

        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(first.json()["batch"]["accepted_count"], 1)
        self.assertEqual(second.json()["batch"]["duplicate_count"], 1)
        intents = self.client.get("/api/v1/sales/source-intents").json()
        self.assertEqual(len(intents), 1)
        self.assertEqual(intents[0]["source_url"], "https://community.example/posts/123")
        self.assertEqual(intents[0]["public_contact_email"], "jordan@northstar.example")

    def test_csv_upload_and_paste_import(self):
        csv_body = (
            "company,website,description,budget,source_url\n"
            "Orbit,https://orbit.example,Need a new ecommerce website,GBP 12k,https://briefs.example/1\n"
        )
        upload = self.client.post(
            "/api/v1/sales/imports/file",
            data={"source_name": "brief_export"},
            files={"file": ("leads.csv", csv_body, "text/csv")},
        )
        paste = self.client.post("/api/v1/sales/imports/paste", json={
            "source_name": "manual_notes",
            "text": "We are looking for a team to build a mobile app for https://example.org",
        })

        self.assertEqual(upload.status_code, 201, upload.text)
        self.assertEqual(upload.json()["batch"]["input_format"], "csv")
        self.assertEqual(paste.status_code, 201, paste.text)
        self.assertEqual(len(self.client.get("/api/v1/sales/source-intents").json()), 2)

    def test_promotion_creates_evidence_linked_pipeline_entities_and_manual_contact(self):
        imported = self.client.post("/api/v1/sales/imports/records", json={
            "source_name": "partner_export",
            "records": [self._record()],
        }).json()
        intent_id = imported["imported_intent_ids"][0]

        response = self.client.post(f"/api/v1/sales/source-intents/{intent_id}/promote", json={})

        self.assertEqual(response.status_code, 200, response.text)
        promoted = response.json()
        self.assertEqual(promoted["intent"]["review_status"], "promoted")
        self.assertEqual(promoted["opportunity"]["playbook_id"], "product_engineering")
        self.assertEqual(promoted["opportunity"]["estimated_value"], 30000)
        contacts = sales.list_contacts(promoted["account"]["account_id"], self.db_path)
        self.assertEqual(len(contacts), 1)
        self.assertEqual(contacts[0]["verification_status"], "unverified")
        self.assertEqual(contacts[0]["outreach_eligibility"], "manual_review")
        signals = sales.list_signals(promoted["account"]["account_id"], self.db_path)
        self.assertEqual(signals[0]["raw_evidence"]["intent_id"], intent_id)

    def test_promotion_requires_company_identity(self):
        imported = self.client.post("/api/v1/sales/imports/paste", json={
            "source_name": "manual_notes",
            "text": "Looking for a developer to build a website",
        }).json()
        intent_id = imported["imported_intent_ids"][0]

        response = self.client.post(f"/api/v1/sales/source-intents/{intent_id}/promote", json={})

        self.assertEqual(response.status_code, 409)
        self.assertIn("company name", response.json()["detail"])

    def test_stale_and_expired_records_are_rejected_during_ingestion(self):
        stale_date = (datetime.now(timezone.utc) - timedelta(days=61)).date().isoformat()
        yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()
        today = datetime.now(timezone.utc).date().isoformat()
        response = self.client.post("/api/v1/sales/imports/records", json={
            "source_name": "public_project_board",
            "records": [
                {**self._record(), "id": "stale", "posted_at": stale_date},
                {**self._record(), "id": "expired", "posted_at": today, "deadline": yesterday},
            ],
        })

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["batch"]["accepted_count"], 0)
        self.assertEqual(response.json()["batch"]["rejected_count"], 2)
        self.assertEqual(self.client.get("/api/v1/sales/source-intents").json(), [])

    def test_undated_record_is_flagged_and_cannot_be_promoted(self):
        record = self._record()
        record.pop("posted_at")
        imported = self.client.post("/api/v1/sales/imports/records", json={
            "source_name": "manual_research", "records": [record],
        }).json()
        intent_id = imported["imported_intent_ids"][0]

        intent = self.client.get(f"/api/v1/sales/source-intents/{intent_id}").json()
        blocked = self.client.post(f"/api/v1/sales/source-intents/{intent_id}/promote", json={})

        self.assertEqual(intent["freshness_status"], "date_unverified")
        self.assertFalse(intent["is_actionable"])
        self.assertEqual(blocked.status_code, 409)
        self.assertIn("posting date", blocked.json()["detail"])


class TestWordPressJobsDiscovery(SalesIntentTestCase):
    def test_adapter_keeps_project_listings_and_excludes_employment_posts(self):
        feed = """<?xml version="1.0"?><rss version="2.0"
          xmlns:content="http://purl.org/rss/1.0/modules/content/"
          xmlns:wpfeed="com-wordpress:feed-additions:1"><channel>
          <item><title>Build a membership website</title><link>https://jobs.wordpress.net/job/project-one/</link>
          <pubDate>Tue, 21 Jul 2026 16:38:36 +0000</pubDate><wpfeed:post-id>64635</wpfeed:post-id>
          <content:encoded><![CDATA[We need a WordPress ecommerce and membership website.]]></content:encoded></item>
          <item><title>Full-time WordPress developer</title><link>https://jobs.wordpress.net/job/full-time/</link>
          <pubDate>Tue, 21 Jul 2026 16:37:54 +0000</pubDate><wpfeed:post-id>64636</wpfeed:post-id>
          <content:encoded><![CDATA[Join our engineering team as an employee.]]></content:encoded></item>
          </channel></rss>"""
        project_detail = """
          <a href="mailto:projects@example-agency.com">Apply via Email</a>
          <span class="job-sidebar__detail-label">Company</span><span class="job-sidebar__detail-value">Example Agency LLC</span>
          <span class="job-sidebar__detail-label">Job Type</span><span class="job-sidebar__detail-value">Project</span>
          <span class="job-sidebar__detail-label">Location</span><span class="job-sidebar__detail-value">United States</span>
          <span class="job-sidebar__detail-label">Budget</span><span class="job-sidebar__detail-value">USD 10k–15k</span>
        """
        employment_detail = """
          <span class="job-sidebar__detail-label">Company</span><span class="job-sidebar__detail-value">Employer Inc</span>
          <span class="job-sidebar__detail-label">Job Type</span><span class="job-sidebar__detail-value">Full Time</span>
        """

        def handler(request: httpx.Request):
            if str(request.url) == WORDPRESS_JOBS_FEED_URL:
                return httpx.Response(200, text=feed)
            if request.url.path.endswith("/project-one/"):
                return httpx.Response(200, text=project_detail)
            return httpx.Response(200, text=employment_detail)

        adapter = WordPressJobsDiscovery(transport=httpx.MockTransport(handler))
        result = __import__("asyncio").run(adapter.discover(max_results=20))

        self.assertEqual(result.metadata["feed_item_count"], 2)
        self.assertEqual(result.metadata["project_count"], 1)
        intent = result.records[0]
        self.assertEqual(intent["company_name"], "Example Agency LLC")
        self.assertEqual(intent["company_domain"], "example-agency.com")
        self.assertEqual(intent["budget_min"], 10000)
        self.assertEqual(intent["public_contact_email"], "projects@example-agency.com")
        self.assertEqual(intent["source_kind"], "explicit_request")

    def test_scan_api_saves_wordpress_projects_in_lead_inbox(self):
        class FakeWordPressJobs:
            async def discover(self, *, max_results: int):
                self.max_results = max_results
                record = normalize_intent_record({
                    "id": "wp-project-9",
                    "source_url": "https://jobs.wordpress.net/job/project-9/",
                    "company": "Fresh Web Buyer",
                    "domain": "freshbuyer.example",
                    "source_kind": "explicit_request",
                    "description": "Need an agency to build a WordPress ecommerce website",
                    "posted_at": datetime.now(timezone.utc).date().isoformat(),
                }, "WordPress Jobs")
                return IntentDiscoveryBatch(
                    provider="wordpress-jobs",
                    records=[record],
                    metadata={
                        "feed_url": WORDPRESS_JOBS_FEED_URL,
                        "feed_item_count": 1,
                        "project_count": 1,
                    },
                )

        fake = FakeWordPressJobs()
        self.service.wordpress_jobs_discovery = fake
        scanned = self.client.post("/api/v1/sales/sources/wordpress-jobs/scan", json={"max_results": 25})

        self.assertEqual(scanned.status_code, 201, scanned.text)
        self.assertEqual(fake.max_results, 25)
        self.assertEqual(scanned.json()["batch"]["accepted_count"], 1)
        intent = self.client.get("/api/v1/sales/source-intents").json()[0]
        self.assertEqual(intent["source_name"], "WordPress Jobs")
        self.assertTrue(intent["is_actionable"])

    def test_scan_contract_preserves_metadata_and_rejection_diagnostics(self):
        class FakeWordPressJobs:
            async def discover(self, *, max_results: int):
                stale_date = (datetime.now(timezone.utc) - timedelta(days=61)).date().isoformat()
                stale = normalize_intent_record({
                    "id": "stale-project",
                    "source_url": "https://jobs.wordpress.net/job/stale-project/",
                    "company": "Old Buyer",
                    "domain": "old-buyer.example",
                    "description": "Need a new company website",
                    "posted_at": stale_date,
                }, "WordPress Jobs")
                return IntentDiscoveryBatch(
                    provider="wordpress-jobs",
                    records=[stale],
                    errors=["one listing could not be read"],
                    metadata={
                        "feed_url": WORDPRESS_JOBS_FEED_URL,
                        "feed_item_count": 2,
                        "project_count": 1,
                    },
                )

        self.service.wordpress_jobs_discovery = FakeWordPressJobs()
        response = self.client.post("/api/v1/sales/sources/wordpress-jobs/scan", json={"max_results": 10})

        self.assertEqual(response.status_code, 201, response.text)
        payload = response.json()
        self.assertEqual(payload["batch"]["accepted_count"], 0)
        self.assertEqual(payload["batch"]["rejected_count"], 1)
        self.assertIn("one listing could not be read", payload["batch"]["warnings"])
        self.assertTrue(any("older than" in warning for warning in payload["batch"]["warnings"]))
        self.assertEqual(payload["discovery"]["feed_item_count"], 2)
        self.assertNotIn("records", payload["discovery"])

    def test_provider_failure_is_reported_as_bad_gateway(self):
        class FailingWordPressJobs:
            async def discover(self, *, max_results: int):
                raise DiscoveryError("WordPress Jobs is temporarily unavailable")

        self.service.wordpress_jobs_discovery = FailingWordPressJobs()
        response = self.client.post("/api/v1/sales/sources/wordpress-jobs/scan", json={"max_results": 10})

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"], "WordPress Jobs is temporarily unavailable")


class TestSAMOpportunityDiscovery(SalesIntentTestCase):
    def test_official_sam_adapter_normalizes_and_deduplicates_tech_notices(self):
        calls = []

        def handler(request: httpx.Request):
            calls.append(request)
            self.assertEqual(f"{request.url.scheme}://{request.url.host}{request.url.path}", "https://api.sam.gov/opportunities/v2/search")
            self.assertEqual(request.url.params.get("api_key"), "secret-key")
            self.assertEqual(request.url.params.get_list("ptype"), ["p", "o", "r", "s", "k"])
            return httpx.Response(200, json={"opportunitiesData": [{
                "noticeId": "notice-1",
                "title": "Customer portal software development",
                "solicitationNumber": "ABC-123",
                "fullParentPathName": "AGENCY.SUBTIER.DIGITAL OFFICE",
                "postedDate": "2026-07-20",
                "responseDeadLine": "2026-08-20",
                "type": "Solicitation",
                "uiLink": "https://sam.gov/opp/notice-1/view",
                "pointOfContact": [{"type": "primary", "fullName": "Casey Buyer", "title": "Contracting Officer", "email": "casey@agency.gov"}],
                "placeOfPerformance": {"city": {"name": "Washington"}, "state": {"code": "DC"}, "country": {"code": "USA"}},
            }]})

        adapter = SAMOpportunityDiscovery(transport=httpx.MockTransport(handler))
        result = __import__("asyncio").run(adapter.discover("secret-key", days=14, max_results=20))

        self.assertEqual(len(calls), len(SAM_TECH_QUERIES))
        self.assertEqual(len(result.records), 1)
        intent = result.records[0]
        self.assertEqual(intent["source_kind"], "procurement")
        self.assertEqual(intent["primary_offer"], "web_app")
        self.assertIn("custom_software", intent["secondary_offers"])
        self.assertEqual(intent["public_contact_email"], "casey@agency.gov")
        self.assertEqual(intent["source_url"], "https://sam.gov/opp/notice-1/view")

    def test_sam_scan_api_saves_results_in_lead_inbox(self):
        class FakeSAM:
            async def discover(self, api_key: str, *, days: int, max_results: int):
                self.api_key = api_key
                record = normalize_intent_record({
                    "id": "sam-notice-9", "source_url": "https://sam.gov/opp/9/view",
                    "company": "US DIGITAL OFFICE", "source_kind": "procurement",
                    "description": "Solicitation for website redesign and content management software",
                    "email": "procurement@agency.gov",
                }, "SAM.gov")
                return IntentDiscoveryBatch(
                    provider="sam.gov",
                    records=[record],
                    metadata={
                        "queries": ["website"],
                        "posted_from": "07/01/2026",
                        "posted_to": "07/22/2026",
                    },
                )

        fake = FakeSAM()
        self.service.sam_discovery = fake
        saved = self.client.put("/api/v1/sales/providers/sam-gov", json={"api_key": "local-sam-key"})
        scanned = self.client.post("/api/v1/sales/sources/sam-gov/scan", json={"days": 21, "max_results": 50})

        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(scanned.status_code, 201, scanned.text)
        self.assertEqual(fake.api_key, "local-sam-key")
        self.assertEqual(scanned.json()["batch"]["accepted_count"], 1)
        self.assertEqual(self.client.get("/api/v1/sales/source-intents").json()[0]["source_name"], "SAM.gov")


class TestTEDOpportunityDiscovery(SalesIntentTestCase):
    def test_official_ted_adapter_uses_recent_software_cpv_query_and_normalizes_notice(self):
        calls = []

        def handler(request: httpx.Request):
            calls.append(request)
            self.assertEqual(str(request.url), TED_SEARCH_URL)
            payload = json.loads(request.content)
            self.assertIn("PC = 722*", payload["query"])
            self.assertIn("PD >=", payload["query"])
            self.assertEqual(payload["scope"], "ACTIVE")
            self.assertTrue(payload["onlyLatestVersions"])
            self.assertNotIn("checkQuerySyntax", payload)
            return httpx.Response(200, json={
                "notices": [{
                    "publication-number": "424665-2026",
                    "publication-date": "2026-06-22+02:00",
                    "notice-title": {
                        "hrv": "Nabava održavanja sustava",
                        "eng": "Software maintenance and application development services",
                    },
                    "buyer-name": {"hrv": ["HBOR"]},
                    "classification-cpv": ["72262000", "72267000"],
                    "deadline-receipt-tender-date-lot": ["2026-08-25+02:00"],
                    "organisation-email-buyer": ["procurement@hbor.example"],
                    "links": {"html": {"ENG": "https://ted.europa.eu/en/notice/-/detail/424665-2026"}},
                }],
                "totalNoticeCount": 1,
                "timedOut": False,
            })

        adapter = TEDOpportunityDiscovery(transport=httpx.MockTransport(handler))
        result = __import__("asyncio").run(adapter.discover(days=30, max_results=20))

        self.assertEqual(len(calls), 1)
        self.assertEqual(result.provider, "eu-ted")
        self.assertEqual(result.metadata["total_notice_count"], 1)
        intent = result.records[0]
        self.assertEqual(intent["source_kind"], "procurement")
        self.assertEqual(intent["primary_offer"], "custom_software")
        self.assertEqual(intent["company_name"], "HBOR")
        self.assertEqual(intent["public_contact_email"], "procurement@hbor.example")
        self.assertEqual(intent["deadline_text"], "2026-08-25+02:00")
        self.assertEqual(intent["source_url"], "https://ted.europa.eu/en/notice/-/detail/424665-2026")

    def test_ted_scan_api_saves_results_in_lead_inbox_without_credentials(self):
        class FakeTED:
            async def discover(self, *, days: int, max_results: int):
                self.days = days
                self.max_results = max_results
                record = normalize_intent_record({
                    "id": "ted-notice-9",
                    "source_url": "https://ted.europa.eu/en/notice/-/detail/9-2026",
                    "company": "European Digital Agency",
                    "source_kind": "procurement",
                    "description": "Tender for a customer portal web application",
                    "email": "buyer@agency.eu",
                }, "EU TED")
                return IntentDiscoveryBatch(
                    provider="eu-ted",
                    records=[record],
                    metadata={
                        "query": "PC = 722*",
                        "published_from": "20260701",
                        "total_notice_count": 1,
                    },
                )

        fake = FakeTED()
        self.service.ted_discovery = fake
        scanned = self.client.post("/api/v1/sales/sources/eu-ted/scan", json={"days": 21, "max_results": 50})

        self.assertEqual(scanned.status_code, 201, scanned.text)
        self.assertEqual((fake.days, fake.max_results), (21, 50))
        self.assertEqual(scanned.json()["batch"]["accepted_count"], 1)
        self.assertEqual(self.client.get("/api/v1/sales/source-intents").json()[0]["source_name"], "EU TED")


if __name__ == "__main__":
    unittest.main()
