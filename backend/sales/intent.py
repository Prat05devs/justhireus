from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse, urlunparse

from data.sqlite.sales import normalize_domain


MAX_IMPORT_BYTES = 5 * 1024 * 1024
MAX_IMPORT_RECORDS = 5000

ALIASES: dict[str, tuple[str, ...]] = {
    "source_record_id": ("source_record_id", "record_id", "post_id", "external_id", "id"),
    "source_url": ("source_url", "post_url", "reference_url", "reference", "url", "link"),
    "poster_name": ("poster_name", "author", "contact_name", "person_name", "name"),
    "poster_role": ("poster_role", "contact_role", "job_title", "title", "role"),
    "poster_company": ("poster_company", "employer"),
    "company_name": ("company_name", "company", "organization", "organisation", "business_name", "business"),
    "company_domain": ("company_domain", "domain"),
    "website_url": ("website_url", "company_website", "official_website", "website"),
    "public_contact_email": ("public_contact_email", "business_email", "contact_email", "email"),
    "public_contact_phone": ("public_contact_phone", "contact_phone", "phone", "telephone"),
    "public_profile_url": ("public_profile_url", "profile_url", "profile", "linkedin_url"),
    "raw_text": (
        "raw_text", "project_description", "description", "requirements", "requirement", "content",
        "post_text", "post", "text", "need", "brief", "summary",
    ),
    "budget_text": ("budget_text", "project_budget", "budget", "price_range"),
    "deadline_text": ("deadline_text", "deadline", "timeline", "due_date"),
    "location": ("location", "country", "region", "city"),
    "posted_at": ("posted_at", "published_at", "created_at", "date", "posted_date"),
    "primary_offer": ("primary_offer", "project_type", "service", "service_needed", "offer"),
    "source_kind": ("source_kind", "intent_type", "lead_type"),
}

OFFER_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("chatbot_ai", ("chatbot", "chat bot", "ai assistant", "llm", "generative ai", "rag ", "ai agent", "artificial intelligence")),
    ("mobile_app", ("mobile app", "ios app", "android app", "iphone app", "flutter", "react native")),
    ("automation_integration", ("automation", "integrat", "api connection", "workflow", "zapier", "make.com", "internal tool")),
    ("modernization", ("moderniz", "digital transformation", "replatform", "re-platform", "legacy system", "redesign", "performance", "accessibility", "migration")),
    ("delivery_partnership", ("white label", "white-label", "delivery partner", "development partner", "overflow", "dedicated team", "staff augmentation")),
    ("website", ("website", "web site", "landing page", "ecommerce", "e-commerce", "shopify", "wordpress", "web design", "online store")),
    ("web_app", ("web app", "web application", "customer portal", "dashboard", "marketplace", "browser-based")),
    ("custom_software", ("custom software", "software", "information technology system", "saas", "mvp", "platform", "product development", "bespoke software", "application development")),
)

VALID_OFFERS = {name for name, _ in OFFER_PATTERNS} | {"unknown"}
VALID_SOURCE_KINDS = {"explicit_request", "procurement", "building_signal", "growth_signal", "partnership", "unknown"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clean(value: Any, limit: int = 12000) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return re.sub(r"\s+", " ", str(value)).strip()[:limit]


def _first(record: dict[str, Any], field: str) -> str:
    lowered = {str(key).strip().lower(): value for key, value in record.items()}
    for alias in ALIASES[field]:
        value = _clean(lowered.get(alias))
        if value:
            return value
    return ""


def _normalize_url(value: str) -> str:
    value = _clean(value, 1000)
    if not value:
        return ""
    parsed = urlparse(value if "://" in value else f"https://{value}")
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        return value
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path or "", "", parsed.query, ""))


def classify_offers(text: str, declared: str = "") -> tuple[str, list[str]]:
    declared_key = re.sub(r"[^a-z0-9]+", "_", declared.lower()).strip("_")
    alias_map = {
        "app": "mobile_app", "application": "custom_software", "software": "custom_software",
        "ai": "chatbot_ai", "chatbot": "chatbot_ai", "integration": "automation_integration",
        "automation": "automation_integration", "partnership": "delivery_partnership",
    }
    declared_key = alias_map.get(declared_key, declared_key)
    matches: list[str] = []
    haystack = f" {text.lower()} "
    if declared_key in VALID_OFFERS and declared_key != "unknown":
        matches.append(declared_key)
    for offer, patterns in OFFER_PATTERNS:
        if offer not in matches and any(pattern in haystack for pattern in patterns):
            matches.append(offer)
    return (matches[0] if matches else "unknown", matches[1:])


def classify_source_kind(text: str, source_name: str, declared: str = "") -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", declared.lower()).strip("_")
    if normalized in VALID_SOURCE_KINDS:
        return normalized
    haystack = f" {text.lower()} "
    source = source_name.lower()
    if source in {"sam.gov", "sam", "ted", "eu ted"} or any(term in haystack for term in ("request for proposal", " rfp ", "tender", "solicitation", "procurement")):
        return "procurement"
    if any(term in haystack for term in ("looking for", "seeking", "need a developer", "need someone", "want to build", "want a website", "hire a", "hiring a", "project brief")):
        return "explicit_request"
    if any(term in haystack for term in ("delivery partner", "development partner", "white label", "white-label", "overflow partner")):
        return "partnership"
    if any(term in haystack for term in ("we are building", "we're building", "working on", "launching", "new product", "our mvp")):
        return "building_signal"
    if any(term in haystack for term in ("funding", "raised", "expanding", "new locations", "hiring engineers", "growth")):
        return "growth_signal"
    return "unknown"


def parse_budget(budget_text: str) -> tuple[int, int, str]:
    text = _clean(budget_text, 500)
    if not text:
        return 0, 0, ""
    upper = text.upper()
    currency = ""
    if "GBP" in upper or "£" in text:
        currency = "GBP"
    elif "EUR" in upper or "€" in text:
        currency = "EUR"
    elif "INR" in upper or "₹" in text:
        currency = "INR"
    elif "CAD" in upper:
        currency = "CAD"
    elif "AUD" in upper:
        currency = "AUD"
    elif "USD" in upper or "$" in text:
        currency = "USD"

    values: list[int] = []
    for raw, suffix in re.findall(r"(?<![A-Za-z])(?:USD|EUR|GBP|INR|CAD|AUD|US\$|CA\$|AU\$|[$€£₹])?\s*(\d[\d,]*(?:\.\d+)?)\s*([kKmM]?)", text):
        number = float(raw.replace(",", ""))
        if suffix.lower() == "k":
            number *= 1_000
        elif suffix.lower() == "m":
            number *= 1_000_000
        value = int(number)
        if value > 0:
            values.append(value)
    if not values:
        return 0, 0, currency
    return min(values), max(values), currency


def normalize_intent_record(record: dict[str, Any], source_name: str, observed_at: str = "") -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("each imported record must be an object")
    source_name = _clean(source_name, 200) or "user_import"
    raw_text = _first(record, "raw_text")
    company_name = _first(record, "company_name")
    poster_name = _first(record, "poster_name")
    # A generic `name` is more often the company when no explicit company/person columns exist.
    if not company_name and poster_name and not any(key.lower() in {"poster_name", "author", "contact_name", "person_name"} for key in record):
        company_name, poster_name = poster_name, ""
    source_url = _normalize_url(_first(record, "source_url"))
    website_url = _normalize_url(_first(record, "website_url"))
    company_domain = _first(record, "company_domain")
    warnings: list[str] = []
    if company_domain:
        try:
            company_domain = normalize_domain(company_domain)
        except ValueError:
            warnings.append("Company domain is invalid and needs review")
            company_domain = ""
    if not company_domain and website_url:
        try:
            company_domain = normalize_domain(website_url)
        except ValueError:
            warnings.append("Website URL could not be converted to a company domain")

    declared_offer = _first(record, "primary_offer")
    classification_text = " ".join(_clean(value, 4000) for value in (raw_text, declared_offer, company_name, _first(record, "poster_role")))
    primary_offer, secondary_offers = classify_offers(classification_text, declared_offer)
    source_kind = classify_source_kind(classification_text, source_name, _first(record, "source_kind"))
    budget_text = _first(record, "budget_text")
    if not budget_text and re.search(r"\bbudget\b", raw_text, re.I):
        match = re.search(r".{0,60}\bbudget\b.{0,100}", raw_text, re.I)
        budget_text = _clean(match.group(0), 200) if match else ""
    budget_min, budget_max, currency = parse_budget(budget_text)
    if not source_url:
        warnings.append("No source URL was supplied")
    if not company_domain:
        warnings.append("Company website or domain is required before promotion")
    if primary_offer == "unknown":
        warnings.append("Service need could not be classified")
    if source_kind == "unknown":
        warnings.append("Buying intent is not explicit and needs review")
    if not raw_text:
        warnings.append("No project or signal text was supplied")
    if not any((raw_text, company_name, source_url, website_url)):
        raise ValueError("record has no company, source, website, or evidence text")

    source_record_id = _first(record, "source_record_id")
    fingerprint_basis = source_record_id and f"id:{source_name.lower()}:{source_record_id.lower()}"
    if not fingerprint_basis and source_url:
        fingerprint_basis = f"url:{source_url.lower()}"
    if not fingerprint_basis:
        fingerprint_basis = f"content:{source_name.lower()}:{company_name.lower()}:{raw_text.lower()[:4000]}"
    fingerprint = hashlib.sha256(fingerprint_basis.encode("utf-8")).hexdigest()
    confidence = 20
    confidence += 20 if source_url else 0
    confidence += 20 if company_domain else 0
    confidence += 20 if source_kind in {"explicit_request", "procurement"} else 10 if source_kind != "unknown" else 0
    confidence += 20 if primary_offer != "unknown" else 0

    email = _first(record, "public_contact_email").lower()
    if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        warnings.append("Contact email format is invalid")
        email = ""

    return {
        "source_name": source_name,
        "source_record_id": source_record_id,
        "source_url": source_url,
        "source_kind": source_kind,
        "poster_name": poster_name,
        "poster_role": _first(record, "poster_role"),
        "poster_company": _first(record, "poster_company"),
        "company_name": company_name,
        "company_domain": company_domain,
        "website_url": website_url,
        "public_contact_email": email,
        "public_contact_phone": _first(record, "public_contact_phone"),
        "public_profile_url": _normalize_url(_first(record, "public_profile_url")),
        "raw_text": raw_text,
        "evidence_excerpt": raw_text[:600],
        "primary_offer": primary_offer,
        "secondary_offers": secondary_offers,
        "budget_text": budget_text,
        "budget_min": budget_min,
        "budget_max": budget_max,
        "currency": currency,
        "deadline_text": _first(record, "deadline_text"),
        "location": _first(record, "location"),
        "posted_at": _first(record, "posted_at"),
        "observed_at": observed_at or _now(),
        "confidence": min(confidence, 100),
        "review_status": "new",
        "warnings": warnings,
        "raw_record": record,
        "fingerprint": fingerprint,
    }


def parse_import_file(filename: str, content: bytes) -> tuple[str, list[dict[str, Any]]]:
    if len(content) > MAX_IMPORT_BYTES:
        raise ValueError("import file is larger than 5 MB")
    text = content.decode("utf-8-sig", errors="strict")
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else "txt"
    if suffix == "csv":
        records = [dict(row) for row in csv.DictReader(io.StringIO(text))]
        input_format = "csv"
    elif suffix == "json":
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            parsed = parsed.get("records", parsed.get("leads", [parsed]))
        if not isinstance(parsed, list):
            raise ValueError("JSON import must contain an object, a list, or a records/leads list")
        records = parsed
        input_format = "json"
    elif suffix in {"jsonl", "ndjson"}:
        records = [json.loads(line) for line in text.splitlines() if line.strip()]
        input_format = "jsonl"
    elif suffix in {"txt", "text"}:
        records = [{"raw_text": block.strip()} for block in re.split(r"\n\s*\n", text) if block.strip()]
        input_format = "text"
    else:
        raise ValueError("supported import formats are CSV, JSON, JSONL, and TXT")
    if len(records) > MAX_IMPORT_RECORDS:
        raise ValueError("an import can contain at most 5,000 records")
    if any(not isinstance(item, dict) for item in records):
        raise ValueError("every imported record must be an object")
    return input_format, records


def parse_pasted_text(text: str) -> list[dict[str, Any]]:
    if len(text.encode("utf-8")) > MAX_IMPORT_BYTES:
        raise ValueError("pasted data is larger than 5 MB")
    stripped = text.strip()
    if not stripped:
        raise ValueError("paste some lead or project data first")
    if stripped.startswith("[") or stripped.startswith("{"):
        return parse_import_file("pasted.json", stripped.encode("utf-8"))[1]
    return [{"raw_text": block.strip()} for block in re.split(r"\n\s*\n", stripped) if block.strip()]
