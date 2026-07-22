from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from core.errors import DiscoveryError
from sales.intent import normalize_intent_record
from sales.source_contracts import IntentDiscoveryBatch, IntentRecord


SAM_OPPORTUNITIES_URL = "https://api.sam.gov/opportunities/v2/search"
TED_SEARCH_URL = "https://api.ted.europa.eu/v3/notices/search"
TED_TECH_CPV_QUERY = "(PC = 722* OR PC = 72413000 OR PC = 72421000)"
TED_FIELDS = (
    "publication-number",
    "publication-date",
    "notice-title",
    "buyer-name",
    "classification-cpv",
    "deadline-receipt-tender-date-lot",
    "touchpoint-email-buyer",
    "organisation-email-buyer",
)
SAM_TECH_QUERIES = (
    "software",
    "website",
    "web application",
    "mobile application",
    "digital transformation",
    "chatbot",
    "workflow automation",
    "information technology system",
)


def _text(value: Any) -> str:
    return str(value or "").strip()


def _values(value: Any) -> list[str]:
    if isinstance(value, dict):
        ordered = []
        for key in ("eng", "ENG"):
            if key in value:
                ordered.extend(_values(value[key]))
        for key, nested in value.items():
            if key not in {"eng", "ENG"}:
                ordered.extend(_values(nested))
        return list(dict.fromkeys(item for item in ordered if item))
    if isinstance(value, list):
        items: list[str] = []
        for nested in value:
            items.extend(_values(nested))
        return list(dict.fromkeys(item for item in items if item))
    text = _text(value)
    return [text] if text else []


def _first_value(value: Any) -> str:
    values = _values(value)
    return values[0] if values else ""


def _location(item: dict[str, Any]) -> str:
    place = item.get("placeOfPerformance") or {}
    city = place.get("city") or {}
    state = place.get("state") or {}
    country = place.get("country") or {}
    parts = [
        _text(city.get("name") if isinstance(city, dict) else city),
        _text(state.get("code") if isinstance(state, dict) else state),
        _text(country.get("code") if isinstance(country, dict) else country),
    ]
    return ", ".join(part for part in parts if part)


def sam_item_to_record(item: dict[str, Any]) -> IntentRecord:
    notice_id = _text(item.get("noticeId"))
    ui_link = _text(item.get("uiLink"))
    if not ui_link or ui_link.lower() == "null":
        ui_link = f"https://sam.gov/opp/{notice_id}/view"
    contacts = item.get("pointOfContact") or []
    if not isinstance(contacts, list):
        contacts = []
    primary = next((contact for contact in contacts if _text(contact.get("type")).lower() == "primary"), contacts[0] if contacts else {})
    organization = _text(item.get("fullParentPathName")) or " · ".join(
        value for value in (_text(item.get("department")), _text(item.get("subTier")), _text(item.get("office"))) if value
    )
    title = _text(item.get("title"))
    notice_type = _text(item.get("type"))
    solicitation = _text(item.get("solicitationNumber"))
    raw_text = ". ".join(value for value in (
        title,
        f"Notice type: {notice_type}" if notice_type else "",
        f"Solicitation: {solicitation}" if solicitation else "",
        f"Buyer: {organization}" if organization else "",
    ) if value)
    return {
        "source_record_id": notice_id,
        "source_url": ui_link,
        "source_kind": "procurement",
        "company_name": organization,
        "poster_name": _text(primary.get("fullName") or primary.get("fullname")),
        "poster_role": _text(primary.get("title")) or "Procurement contact",
        "public_contact_email": _text(primary.get("email")),
        "public_contact_phone": _text(primary.get("phone")),
        "raw_text": raw_text,
        "deadline_text": _text(item.get("responseDeadLine") or item.get("reponseDeadLine")),
        "location": _location(item),
        "posted_at": _text(item.get("postedDate")),
    }


def ted_item_to_record(item: dict[str, Any]) -> IntentRecord:
    publication_number = _text(item.get("publication-number"))
    title = _first_value(item.get("notice-title"))
    buyer = _first_value(item.get("buyer-name"))
    cpv_codes = _values(item.get("classification-cpv"))
    deadlines = sorted(_values(item.get("deadline-receipt-tender-date-lot")))
    emails = _values(item.get("touchpoint-email-buyer")) or _values(item.get("organisation-email-buyer"))
    links = item.get("links") if isinstance(item.get("links"), dict) else {}
    html_links = links.get("html") if isinstance(links.get("html"), dict) else {}
    source_url = _text(html_links.get("ENG") or html_links.get("eng"))
    if not source_url:
        source_url = f"https://ted.europa.eu/en/notice/-/detail/{publication_number}"
    raw_text = ". ".join(value for value in (
        title,
        f"Buyer: {buyer}" if buyer else "",
        f"CPV: {', '.join(cpv_codes)}" if cpv_codes else "",
    ) if value)
    return {
        "source_record_id": publication_number,
        "source_url": source_url,
        "source_kind": "procurement",
        "company_name": buyer,
        "poster_role": "Procurement contact",
        "public_contact_email": emails[0] if emails else "",
        "raw_text": raw_text,
        "deadline_text": deadlines[0] if deadlines else "",
        "posted_at": _text(item.get("publication-date")),
        "provider_record": item,
    }


class SAMOpportunityDiscovery:
    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None, timeout_seconds: float = 20.0) -> None:
        self.transport = transport
        self.timeout_seconds = timeout_seconds

    async def _search(
        self,
        client: httpx.AsyncClient,
        api_key: str,
        query: str,
        start: str,
        end: str,
        limit: int,
    ) -> list[dict[str, Any]]:
        params = [
            ("api_key", api_key), ("postedFrom", start), ("postedTo", end), ("title", query),
            ("status", "active"), ("limit", str(limit)), ("offset", "0"),
            *(("ptype", code) for code in ("p", "o", "r", "s", "k")),
        ]
        response = await client.get(SAM_OPPORTUNITIES_URL, params=params)
        if response.status_code in {401, 403}:
            raise ValueError("SAM.gov rejected the API key")
        if response.is_error:
            raise DiscoveryError(f"SAM.gov returned HTTP {response.status_code}")
        try:
            payload = response.json()
        except ValueError as exc:
            raise DiscoveryError("SAM.gov returned an invalid JSON response") from exc
        rows = payload.get("opportunitiesData") or []
        return rows if isinstance(rows, list) else []

    async def discover(self, api_key: str, *, days: int = 30, max_results: int = 80) -> IntentDiscoveryBatch:
        api_key = api_key.strip()
        if not api_key:
            raise ValueError("SAM.gov API key is not configured")
        days = max(1, min(int(days), 60))
        max_results = max(1, min(int(max_results), 200))
        today = datetime.now(timezone.utc).date()
        start = (today - timedelta(days=days)).strftime("%m/%d/%Y")
        end = today.strftime("%m/%d/%Y")
        per_query = max(5, min(50, (max_results + len(SAM_TECH_QUERIES) - 1) // len(SAM_TECH_QUERIES) + 2))
        limits = httpx.Limits(max_connections=4, max_keepalive_connections=4)
        async with httpx.AsyncClient(
            transport=self.transport,
            timeout=httpx.Timeout(self.timeout_seconds),
            limits=limits,
            headers={"Accept": "application/json", "User-Agent": "JustHireUs/1.0 public-opportunity-research"},
        ) as client:
            results = await asyncio.gather(
                *(self._search(client, api_key, query, start, end, per_query) for query in SAM_TECH_QUERIES),
                return_exceptions=True,
            )
        by_id: dict[str, dict[str, Any]] = {}
        errors: list[str] = []
        for query, result in zip(SAM_TECH_QUERIES, results):
            if isinstance(result, Exception):
                errors.append(f"{query}: {str(result)[:200]}")
                continue
            for item in result:
                notice_id = _text(item.get("noticeId"))
                if notice_id:
                    by_id.setdefault(notice_id, item)
        if not by_id and errors and len(errors) == len(SAM_TECH_QUERIES):
            if any("rejected the API key" in error for error in errors):
                raise ValueError("SAM.gov rejected the API key")
            raise DiscoveryError("SAM.gov opportunity searches could not complete")
        normalized: list[IntentRecord] = []
        for item in by_id.values():
            intent = normalize_intent_record(sam_item_to_record(item), "SAM.gov")
            if intent["primary_offer"] != "unknown":
                normalized.append(intent)
            if len(normalized) >= max_results:
                break
        return IntentDiscoveryBatch(
            provider="sam.gov",
            records=normalized,
            errors=errors,
            metadata={
                "queries": list(SAM_TECH_QUERIES),
                "posted_from": start,
                "posted_to": end,
            },
        )


class TEDOpportunityDiscovery:
    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None, timeout_seconds: float = 30.0) -> None:
        self.transport = transport
        self.timeout_seconds = timeout_seconds

    async def discover(self, *, days: int = 30, max_results: int = 80) -> IntentDiscoveryBatch:
        days = max(1, min(int(days), 60))
        max_results = max(1, min(int(max_results), 200))
        cutoff = (datetime.now(timezone.utc).date() - timedelta(days=days)).strftime("%Y%m%d")
        query = f"{TED_TECH_CPV_QUERY} AND PD >= {cutoff}"
        body = {
            "query": query,
            "fields": list(TED_FIELDS),
            "page": 1,
            "limit": min(250, max_results * 2),
            "scope": "ACTIVE",
            "paginationMode": "PAGE_NUMBER",
            "onlyLatestVersions": True,
        }
        try:
            async with httpx.AsyncClient(
                transport=self.transport,
                timeout=httpx.Timeout(self.timeout_seconds),
                headers={"Accept": "application/json", "User-Agent": "JustHireUs/1.0 public-opportunity-research"},
            ) as client:
                response = await client.post(TED_SEARCH_URL, json=body)
        except httpx.HTTPError as exc:
            raise DiscoveryError("EU TED could not be reached") from exc
        if response.status_code == 429:
            raise DiscoveryError("EU TED rate limit reached; wait before scanning again")
        if response.is_error:
            raise DiscoveryError(f"EU TED returned HTTP {response.status_code}")
        try:
            payload = response.json()
        except ValueError as exc:
            raise DiscoveryError("EU TED returned an invalid JSON response") from exc
        notices = payload.get("notices") or []
        if not isinstance(notices, list):
            notices = []
        normalized: list[IntentRecord] = []
        seen: set[str] = set()
        for item in notices:
            if not isinstance(item, dict):
                continue
            publication_number = _text(item.get("publication-number"))
            if not publication_number or publication_number in seen:
                continue
            seen.add(publication_number)
            record = ted_item_to_record(item)
            intent = normalize_intent_record(record, "EU TED")
            if intent["primary_offer"] == "unknown":
                record["primary_offer"] = "custom_software"
                intent = normalize_intent_record(record, "EU TED")
            normalized.append(intent)
            if len(normalized) >= max_results:
                break
        warnings = ["TED reported a partial result because the search timed out"] if payload.get("timedOut") else []
        return IntentDiscoveryBatch(
            provider="eu-ted",
            records=normalized,
            errors=warnings,
            metadata={
                "query": query,
                "published_from": cutoff,
                "total_notice_count": payload.get("totalNoticeCount"),
            },
        )
