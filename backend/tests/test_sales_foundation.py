from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import unittest
import importlib
from pathlib import Path
from unittest.mock import patch

import httpx


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.dependencies import get_sales_service  # noqa: E402
from api.routers.sales import router  # noqa: E402
from data.sqlite import sales  # noqa: E402
from sales.service import create_sales_service  # noqa: E402
from sales.audit import PageSpeedAuditor, analyze_html, merge_pagespeed_evidence, validate_public_website_url  # noqa: E402
from sales.discovery import GOOGLE_FIELD_MASK, GooglePlacesDiscovery, campaign_queries  # noqa: E402


class FakeWebsiteAuditor:
    async def inspect(self, url: str):
        return analyze_html(
            url=url,
            status_code=200,
            response_ms=3200,
            content_type="text/html",
            body=b"<html><head><title>Prospect</title></head><body><img src='hero.jpg'><p>Welcome</p></body></html>",
        )


class FakePageSpeedAuditor:
    async def inspect(self, url: str, api_key: str = ""):
        return {
            "status": "completed",
            "provider": "google_pagespeed_insights_v5",
            "strategy": "mobile",
            "fetched_at": "2026-07-22T08:00:00Z",
            "lighthouse_version": "13.0.1",
            "scores": {"performance": 42, "accessibility": 88, "best-practices": 78, "seo": 91},
            "metrics": {"largest_contentful_paint_ms": 4100},
            "opportunities": [{"id": "render-blocking-resources", "title": "Render blocking requests", "score": 0.3, "display_value": "1.2 s"}],
            "warnings": [],
        }


class FakePlacesDiscovery:
    async def discover(self, campaign: dict, api_key: str, *, max_results: int = 20):
        if not api_key:
            raise ValueError("Google Places API key is not configured")
        return {
            "provider": "google_places",
            "campaign_id": campaign["campaign_id"],
            "queries": campaign_queries(campaign),
            "results": [{
                "provider": "google_places", "place_id": "place_1", "name": "Acme Hotel",
                "formatted_address": "Austin, TX", "website_url": "https://acme.example",
                "primary_type": "hotel", "business_status": "OPERATIONAL",
                "google_maps_url": "https://maps.google.com/?cid=1", "attributions": [], "query": "hotels in Austin",
            }][:max_results],
            "errors": [], "transient": True, "storage_notice": "Transient",
        }


class SalesFoundationTestCase(unittest.TestCase):
    def setUp(self):
        # test_api installs a process-wide sqlite fake during collection. Restore
        # the standard library module because these tests intentionally exercise
        # real migrations and SQLite constraints against a temporary database.
        candidate = sys.modules.get("sqlite3")
        if candidate is None or not hasattr(candidate, "Row"):
            sys.modules.pop("sqlite3", None)
            candidate = importlib.import_module("sqlite3")
        from data.sqlite import connection

        connection.sqlite3 = candidate
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tempdir.name) / "nested" / "crm.db")

    def tearDown(self):
        self.tempdir.cleanup()

    def create_account(self, **overrides):
        payload = {
            "name": "Acme Software",
            "domain": "www.Acme.example",
            "country": "US",
            "industry": "SaaS",
            "source_refs": [{"source": "manual", "url": "https://acme.example"}],
        }
        payload.update(overrides)
        return sales.create_account(payload, self.db_path)[0]

    def create_profile(self):
        return sales.upsert_agency_profile(
            {"agency_id": "default", "name": "Delivery Agency", "preferred_markets": ["United States"]},
            self.db_path,
        )

    def create_opportunity(self, account_id: str, **overrides):
        payload = {
            "account_id": account_id,
            "playbook_id": "website_modernization",
            "name": "Website modernization",
            "fit_score": 30,
            "need_score": 25,
            "timing_score": 10,
            "reachability_score": 0,
        }
        payload.update(overrides)
        return sales.create_opportunity(payload, self.db_path)

    def create_contact(self, account_id: str, **overrides):
        payload = {
            "account_id": account_id,
            "name": "Alex Buyer",
            "business_email": "alex@acme.example",
            "source_url": "https://acme.example/team",
            "verification_status": "valid",
            "outreach_eligibility": "eligible",
        }
        payload.update(overrides)
        return sales.create_contact(payload, self.db_path)[0]


class TestSalesPersistence(SalesFoundationTestCase):
    def test_sales_migration_preserves_existing_job_leads(self):
        import sqlite3

        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("CREATE TABLE leads(job_id TEXT PRIMARY KEY, title TEXT)")
            conn.execute("INSERT INTO leads(job_id,title) VALUES(?,?)", ("legacy-job-1", "Legacy role"))
            conn.commit()
        finally:
            conn.close()

        account = self.create_account()

        conn = sqlite3.connect(self.db_path)
        try:
            legacy = conn.execute("SELECT title FROM leads WHERE job_id='legacy-job-1'").fetchone()
            sales_table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='sales_accounts'"
            ).fetchone()
        finally:
            conn.close()
        self.assertEqual(legacy[0], "Legacy role")
        self.assertIsNotNone(sales_table)
        self.assertEqual(account["canonical_domain"], "acme.example")

    def test_sales_migration_bootstraps_a_fresh_nested_database(self):
        account = self.create_account()

        self.assertTrue(Path(self.db_path).exists())
        self.assertEqual(account["canonical_domain"], "acme.example")

    def test_account_domain_is_normalized_and_deduplicated(self):
        first, first_duplicate = sales.create_account(
            {"name": "Acme", "domain": "WWW.Acme.example"}, self.db_path
        )
        second, second_duplicate = sales.create_account(
            {"name": "Acme duplicate", "website_url": "https://acme.example/about"}, self.db_path
        )

        self.assertFalse(first_duplicate)
        self.assertTrue(second_duplicate)
        self.assertEqual(first["account_id"], second["account_id"])
        self.assertEqual(len(sales.list_accounts(db_path=self.db_path)), 1)

    def test_profile_and_approved_case_study_round_trip(self):
        profile = sales.upsert_agency_profile(
            {
                "agency_id": "default",
                "name": "Delivery Agency",
                "services": ["Web applications", "Product engineering"],
                "preferred_markets": ["US", "UK"],
                "currencies": ["USD", "GBP"],
            },
            self.db_path,
        )
        case_study = sales.create_case_study(
            {
                "agency_id": "default",
                "title": "Customer operations portal",
                "services": ["Product engineering"],
                "measured_outcomes": ["Reduced manual processing"],
                "approved_for_outreach": True,
            },
            self.db_path,
        )

        self.assertEqual(profile["preferred_markets"], ["US", "UK"])
        self.assertTrue(case_study["approved_for_outreach"])
        self.assertEqual(len(sales.list_case_studies(db_path=self.db_path)), 1)

    def test_opportunity_score_is_derived_from_bounded_components(self):
        account = self.create_account()
        opportunity = self.create_opportunity(account["account_id"])

        self.assertEqual(opportunity["total_score"], 65)

        updated = sales.update_opportunity(
            opportunity["opportunity_id"],
            {"reachability_score": 8, "currency": "gbp"},
            self.db_path,
        )
        self.assertEqual(updated["total_score"], 73)
        self.assertEqual(updated["currency"], "GBP")

    def test_approval_requires_verified_eligible_non_suppressed_contact(self):
        account = self.create_account()
        opportunity = self.create_opportunity(account["account_id"])

        with self.assertRaisesRegex(ValueError, "eligible, verified"):
            sales.set_opportunity_stage(opportunity["opportunity_id"], "approved", db_path=self.db_path)

        contact = self.create_contact(account["account_id"])
        approved = sales.set_opportunity_stage(opportunity["opportunity_id"], "approved", db_path=self.db_path)
        self.assertEqual(approved["stage"], "approved")

        sales.create_suppression(
            {"email": contact["business_email"], "reason": "Recipient opted out"}, self.db_path
        )
        sales.set_opportunity_stage(opportunity["opportunity_id"], "qualified", db_path=self.db_path)
        with self.assertRaisesRegex(ValueError, "eligible, verified"):
            sales.set_opportunity_stage(opportunity["opportunity_id"], "approved", db_path=self.db_path)

    def test_suppression_blocks_outbound_and_updates_contact(self):
        account = self.create_account()
        opportunity = self.create_opportunity(account["account_id"])
        contact = self.create_contact(account["account_id"])
        sales.set_opportunity_stage(opportunity["opportunity_id"], "approved", db_path=self.db_path)

        first = sales.create_interaction(
            {
                "opportunity_id": opportunity["opportunity_id"],
                "contact_id": contact["contact_id"],
                "channel": "email",
                "direction": "outbound",
                "occurred_at": "2026-07-13T10:00:00Z",
            },
            self.db_path,
        )
        self.assertTrue(first["interaction_id"])
        self.assertEqual(sales.get_opportunity(opportunity["opportunity_id"], self.db_path)["stage"], "contacted")

        sales.create_suppression(
            {"domain": "acme.example", "reason": "Account requested no further contact"}, self.db_path
        )
        self.assertEqual(sales.get_contact(contact["contact_id"], self.db_path)["outreach_eligibility"], "do_not_contact")
        with self.assertRaisesRegex(ValueError, "not eligible|suppressed"):
            sales.create_interaction(
                {
                    "opportunity_id": opportunity["opportunity_id"],
                    "contact_id": contact["contact_id"],
                    "channel": "email",
                    "direction": "outbound",
                    "occurred_at": "2026-07-14T10:00:00Z",
                },
                self.db_path,
            )

    def test_terminal_stages_require_reasons_and_won_requires_value(self):
        account = self.create_account()
        opportunity = self.create_opportunity(account["account_id"])

        with self.assertRaisesRegex(ValueError, "reason is required"):
            sales.set_opportunity_stage(opportunity["opportunity_id"], "lost", db_path=self.db_path)
        with self.assertRaisesRegex(ValueError, "estimated value"):
            sales.set_opportunity_stage(opportunity["opportunity_id"], "won", db_path=self.db_path)

        sales.update_opportunity(opportunity["opportunity_id"], {"estimated_value": 25000}, self.db_path)
        won = sales.set_opportunity_stage(opportunity["opportunity_id"], "won", db_path=self.db_path)
        self.assertEqual(won["stage"], "won")

    def test_activity_returns_recent_events_across_entities(self):
        account = self.create_account()
        opportunity = self.create_opportunity(account["account_id"])
        sales.set_opportunity_stage(
            opportunity["opportunity_id"],
            "qualified",
            db_path=self.db_path,
        )

        activity = sales.list_activity(limit=2, db_path=self.db_path)

        self.assertEqual(len(activity), 2)
        self.assertEqual(activity[0]["event_type"], "opportunity_stage_changed")
        self.assertEqual(activity[0]["data"]["to"], "qualified")
        self.assertEqual(activity[1]["event_type"], "opportunity_created")

    def test_campaign_and_versioned_website_audits_round_trip(self):
        self.create_profile()
        account = self.create_account()
        campaign = sales.create_campaign(
            {
                "agency_id": "default",
                "name": "US hospitality modernization",
                "countries": ["United States"],
                "industries": ["Hospitality"],
                "currencies": ["USD"],
                "allowed_contact_types": ["corporate"],
            },
            self.db_path,
        )
        base_audit = {
            "account_id": account["account_id"],
            "campaign_id": campaign["campaign_id"],
            "status": "completed",
            "requested_url": account["website_url"],
            "final_url": account["website_url"],
            "checked_at": "2026-07-13T10:00:00Z",
            "quality_gate_status": "accepted",
            "quality_gate_reasons": ["Mobile viewport metadata is missing"],
            "signals": [{"code": "missing_viewport"}],
            "evidence": {"auditor": "justhireus_html_v1"},
        }

        first = sales.create_website_audit(base_audit, self.db_path)
        second = sales.create_website_audit(base_audit, self.db_path)

        self.assertEqual(campaign["countries"], ["United States"])
        self.assertEqual(first["version"], 1)
        self.assertEqual(second["version"], 2)
        self.assertEqual(second["signals"][0]["code"], "missing_viewport")
        self.assertEqual(len(sales.list_website_audits(account_id=account["account_id"], db_path=self.db_path)), 2)

    def test_website_audit_analysis_is_evidence_based_and_deterministic(self):
        html = b"<html><head><title>Acme</title></head><body><img src='hero.jpg'><h1>Welcome</h1></body></html>"
        first = analyze_html(url="http://acme.example/", status_code=200, response_ms=3000, content_type="text/html", body=html)
        second = analyze_html(url="http://acme.example/", status_code=200, response_ms=3000, content_type="text/html", body=html)

        self.assertEqual(first, second)
        self.assertEqual(first["quality_gate_status"], "accepted")
        self.assertIn("no_https", [item["code"] for item in first["signals"]])
        self.assertIn("missing_viewport", [item["code"] for item in first["signals"]])
        self.assertEqual(first["evidence"]["content_bytes"], len(html))

    def test_website_audit_rejects_private_network_targets(self):
        for url in ("http://127.0.0.1", "http://10.0.0.5", "http://169.254.169.254/latest/meta-data"):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "public"):
                validate_public_website_url(url)

        with patch("sales.audit.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 0))]):
            self.assertEqual(validate_public_website_url("HTTPS://Example.com/about#team"), "https://example.com/about")

    def test_pagespeed_adapter_keeps_compact_lighthouse_evidence(self):
        def handler(request: httpx.Request):
            self.assertEqual(f"{request.url.scheme}://{request.url.host}{request.url.path}", "https://www.googleapis.com/pagespeedonline/v5/runPagespeed")
            self.assertEqual(request.url.params.get_list("category"), ["performance", "accessibility", "best-practices", "seo"])
            self.assertEqual(request.url.params.get("strategy"), "mobile")
            self.assertEqual(request.url.params.get("key"), "test-key")
            return httpx.Response(200, json={"lighthouseResult": {
                "fetchTime": "2026-07-22T08:00:00Z",
                "lighthouseVersion": "13.0.1",
                "categories": {
                    "performance": {"score": 0.42}, "accessibility": {"score": 0.88},
                    "best-practices": {"score": 0.78}, "seo": {"score": 0.91},
                },
                "audits": {
                    "largest-contentful-paint": {"numericValue": 4100, "score": 0.3, "scoreDisplayMode": "numeric", "title": "Largest Contentful Paint", "displayValue": "4.1 s"},
                    "manual-audit": {"score": 0, "scoreDisplayMode": "manual", "title": "Manual check"},
                },
                "runWarnings": [],
            }})

        adapter = PageSpeedAuditor(transport=httpx.MockTransport(handler))
        with patch("sales.audit.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 0))]):
            result = asyncio.run(adapter.inspect("https://acme.example", "test-key"))

        self.assertEqual(result["scores"]["performance"], 42)
        self.assertEqual(result["metrics"]["largest_contentful_paint_ms"], 4100)
        self.assertEqual(result["opportunities"][0]["title"], "Largest Contentful Paint")
        merged = merge_pagespeed_evidence(analyze_html(
            url="https://acme.example/", status_code=200, response_ms=200,
            content_type="text/html", body=b"<title>Acme</title><meta name='viewport' content='width=device-width'><h1>Hi</h1>",
        ), result)
        self.assertIn("pagespeed_performance", [item["code"] for item in merged["signals"]])
        self.assertEqual(merged["evidence"]["pagespeed"]["lighthouse_version"], "13.0.1")

    def test_google_places_adapter_uses_official_text_search_shape_and_deduplicates(self):
        def handler(request: httpx.Request):
            self.assertEqual(str(request.url), "https://places.googleapis.com/v1/places:searchText")
            self.assertEqual(request.headers["x-goog-fieldmask"], GOOGLE_FIELD_MASK)
            self.assertNotIn("secret-key", str(request.url))
            payload = json.loads(request.content)
            self.assertEqual(payload["textQuery"], "hotels in Austin")
            return httpx.Response(200, json={"places": [
                {"id": "place_1", "displayName": {"text": "Acme Hotel"}, "formattedAddress": "Austin, TX", "websiteUri": "https://acme.example"},
                {"id": "place_1", "displayName": {"text": "Duplicate"}},
            ]})

        adapter = GooglePlacesDiscovery(transport=httpx.MockTransport(handler))
        result = asyncio.run(adapter.discover(
            {"campaign_id": "campaign_1", "search_queries": ["hotels in Austin"], "language": "en"},
            "secret-key",
            max_results=10,
        ))

        self.assertTrue(result["transient"])
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["place_id"], "place_1")


class TestSalesApi(SalesFoundationTestCase):
    def setUp(self):
        super().setUp()
        app = FastAPI()
        app.include_router(router)
        self.service = create_sales_service(db_path=self.db_path)
        app.dependency_overrides[get_sales_service] = lambda: self.service
        self.client = TestClient(app)

    def test_account_and_opportunity_api_flow(self):
        account_response = self.client.post(
            "/api/v1/sales/accounts",
            json={
                "name": "International Prospect",
                "website_url": "https://prospect.example/products",
                "country": "US",
                "source_refs": [{"source": "manual", "url": "https://prospect.example"}],
            },
        )
        self.assertEqual(account_response.status_code, 201, account_response.text)
        account = account_response.json()
        self.assertFalse(account["deduplicated"])

        duplicate_response = self.client.post(
            "/api/v1/sales/accounts",
            json={"name": "Same account", "domain": "www.prospect.example"},
        )
        self.assertEqual(duplicate_response.status_code, 201, duplicate_response.text)
        self.assertTrue(duplicate_response.json()["deduplicated"])

        opportunity_response = self.client.post(
            "/api/v1/sales/opportunities",
            json={
                "account_id": account["account_id"],
                "playbook_id": "website_modernization",
                "name": "Conversion redesign",
                "fit_score": 32,
                "need_score": 28,
                "timing_score": 12,
                "reachability_score": 0,
            },
        )
        self.assertEqual(opportunity_response.status_code, 201, opportunity_response.text)
        self.assertEqual(opportunity_response.json()["total_score"], 72)

        listing = self.client.get("/api/v1/sales/opportunities")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()), 1)

    def test_api_rejects_approval_without_contact(self):
        account = self.create_account()
        opportunity = self.create_opportunity(account["account_id"])

        response = self.client.put(
            f"/api/v1/sales/opportunities/{opportunity['opportunity_id']}/stage",
            json={"stage": "approved", "reason": ""},
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn("eligible, verified", response.json()["detail"])

    def test_activity_api_lists_cross_entity_events(self):
        account = self.create_account()
        self.create_opportunity(account["account_id"])

        response = self.client.get("/api/v1/sales/activity?limit=10")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()[0]["event_type"], "opportunity_created")

    def test_campaign_and_audit_api_flow(self):
        self.create_profile()
        account = self.create_account()
        self.service.website_auditor = FakeWebsiteAuditor()
        self.service.pagespeed_auditor = FakePageSpeedAuditor()
        campaign_response = self.client.post(
            "/api/v1/sales/campaigns",
            json={
                "name": "US services website modernization",
                "countries": ["United States"],
                "industries": ["Professional services"],
                "minimum_project_value": 15000,
            },
        )
        self.assertEqual(campaign_response.status_code, 201, campaign_response.text)
        campaign = campaign_response.json()

        audit_response = self.client.post(
            f"/api/v1/sales/accounts/{account['account_id']}/audits",
            json={"campaign_id": campaign["campaign_id"]},
        )

        self.assertEqual(audit_response.status_code, 201, audit_response.text)
        audit = audit_response.json()
        self.assertEqual(audit["version"], 1)
        self.assertEqual(audit["quality_gate_status"], "accepted")
        self.assertIn("slow_html_response", [item["code"] for item in audit["signals"]])
        self.assertEqual(audit["evidence"]["pagespeed"]["scores"]["performance"], 42)

    def test_transient_google_places_discovery_api_flow(self):
        self.create_profile()
        self.service.places_discovery = FakePlacesDiscovery()
        key_response = self.client.put("/api/v1/sales/providers/google-places", json={"api_key": "test-key"})
        self.assertEqual(key_response.status_code, 200, key_response.text)
        self.assertTrue(key_response.json()["configured"])
        campaign_response = self.client.post("/api/v1/sales/campaigns", json={
            "name": "Austin hotels",
            "countries": ["United States"],
            "regions": ["Austin"],
            "industries": ["Hotels"],
            "discovery_provider": "google_places",
            "search_queries": ["hotels in Austin"],
        })
        campaign = campaign_response.json()

        response = self.client.post(f"/api/v1/sales/campaigns/{campaign['campaign_id']}/discover", json={"max_results": 10})

        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["transient"])
        self.assertEqual(response.json()["results"][0]["name"], "Acme Hotel")
        self.assertEqual(sales.list_accounts(db_path=self.db_path), [])


if __name__ == "__main__":
    unittest.main()
