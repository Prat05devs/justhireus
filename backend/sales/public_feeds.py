from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx

from core.errors import DiscoveryError
from sales.intent import normalize_intent_record
from sales.source_contracts import IntentDiscoveryBatch, IntentRecord


WORDPRESS_JOBS_FEED_URL = "https://jobs.wordpress.net/feed/"
MAX_SOURCE_BYTES = 2 * 1024 * 1024
_CONTENT_TAG = "{http://purl.org/rss/1.0/modules/content/}encoded"
_POST_ID_TAG = "{com-wordpress:feed-additions:1}post-id"
_PROJECT_TYPES = frozenset({"project", "freelance", "contract"})
_PUBLIC_EMAIL_DOMAINS = frozenset({
    "aol.com", "gmail.com", "googlemail.com", "hotmail.com", "icloud.com",
    "live.com", "outlook.com", "proton.me", "protonmail.com", "yahoo.com",
})


@dataclass(frozen=True, slots=True)
class WordPressFeedItem:
    source_record_id: str
    source_url: str
    title: str
    description: str
    posted_at: str


@dataclass(frozen=True, slots=True)
class WordPressJobDetail:
    company_name: str = ""
    job_type: str = ""
    location: str = ""
    budget_text: str = ""
    public_contact_email: str = ""


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.parts.append(data.strip())

    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.parts)).strip()


class _WordPressJobDetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.details: dict[str, str] = {}
        self.application_email = ""
        self._capture: str | None = None
        self._parts: list[str] = []
        self._pending_label = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key: value or "" for key, value in attrs}
        classes = set(attributes.get("class", "").split())
        if tag == "a" and attributes.get("href", "").lower().startswith("mailto:"):
            self.application_email = attributes["href"][7:].split("?", 1)[0].strip().lower()
        if tag == "span" and "job-sidebar__detail-label" in classes:
            self._capture = "label"
            self._parts = []
        elif tag == "span" and "job-sidebar__detail-value" in classes:
            self._capture = "value"
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._capture and data.strip():
            self._parts.append(data.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag != "span" or not self._capture:
            return
        value = re.sub(r"\s+", " ", " ".join(self._parts)).strip()
        if self._capture == "label":
            self._pending_label = value.lower()
        elif self._pending_label:
            self.details[self._pending_label] = value
        self._capture = None
        self._parts = []


def _element_text(item: ET.Element, tag: str) -> str:
    element = item.find(tag)
    return str(element.text or "").strip() if element is not None else ""


def _plain_text(markup: str) -> str:
    parser = _TextExtractor()
    parser.feed(html.unescape(markup or ""))
    return parser.text()


def parse_wordpress_feed(xml_text: str) -> list[WordPressFeedItem]:
    """Parse the stable RSS fields without depending on a general feed library."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise DiscoveryError("WordPress Jobs returned an invalid RSS feed") from exc
    records: list[WordPressFeedItem] = []
    for item in root.findall("./channel/item"):
        published = _element_text(item, "pubDate")
        try:
            posted_at = parsedate_to_datetime(published).isoformat() if published else ""
        except (TypeError, ValueError, OverflowError):
            posted_at = published
        records.append(WordPressFeedItem(
            source_record_id=_element_text(item, _POST_ID_TAG) or _element_text(item, "guid"),
            source_url=_element_text(item, "link"),
            title=_element_text(item, "title"),
            description=_plain_text(_element_text(item, _CONTENT_TAG) or _element_text(item, "description")),
            posted_at=posted_at,
        ))
    return records


def parse_wordpress_job_detail(html_text: str) -> WordPressJobDetail:
    """Extract the labelled project metadata exposed by a public job page."""
    parser = _WordPressJobDetailParser()
    parser.feed(html_text)
    return WordPressJobDetail(
        company_name=parser.details.get("company", ""),
        job_type=parser.details.get("job type", ""),
        location=parser.details.get("location", ""),
        budget_text=parser.details.get("budget", ""),
        public_contact_email=parser.application_email,
    )


def _corporate_domain_from_email(email: str) -> str:
    """Infer a review-only company domain while excluding consumer mailboxes."""

    domain = email.rsplit("@", 1)[-1].lower() if "@" in email else ""
    return "" if not domain or domain in _PUBLIC_EMAIL_DOMAINS else domain


def _is_wordpress_jobs_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and (parsed.hostname or "").lower() == "jobs.wordpress.net"


def _is_project_listing(job_type: str) -> bool:
    normalized = re.sub(r"[^a-z]+", " ", job_type.lower()).strip()
    return normalized in _PROJECT_TYPES


class WordPressJobsDiscovery:
    """Discover explicit website projects from the official WordPress Jobs feed."""

    def __init__(
        self,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout_seconds: float = 20.0,
    ) -> None:
        self.transport = transport
        self.timeout_seconds = timeout_seconds

    async def discover(self, *, max_results: int = 30) -> IntentDiscoveryBatch:
        max_results = max(1, min(int(max_results), 50))
        errors: list[str] = []
        async with httpx.AsyncClient(
            transport=self.transport,
            timeout=httpx.Timeout(self.timeout_seconds),
            follow_redirects=False,
            headers={
                "Accept": "application/rss+xml, application/xml, text/xml",
                "User-Agent": "JustHireUs/1.0 public-project-feed",
            },
        ) as client:
            try:
                feed_response = await client.get(WORDPRESS_JOBS_FEED_URL)
            except httpx.HTTPError as exc:
                raise DiscoveryError("WordPress Jobs could not be reached") from exc
            if feed_response.status_code == 429:
                raise DiscoveryError("WordPress Jobs rate limit reached; wait before scanning again")
            if feed_response.status_code != 200:
                raise DiscoveryError(f"WordPress Jobs returned HTTP {feed_response.status_code}")
            if len(feed_response.content) > MAX_SOURCE_BYTES:
                raise DiscoveryError("WordPress Jobs RSS feed exceeded the 2 MB safety limit")
            feed_items = parse_wordpress_feed(feed_response.text)
            normalized: list[IntentRecord] = []
            for item in feed_items:
                if len(normalized) >= max_results:
                    break
                source_url = item.source_url
                if not _is_wordpress_jobs_url(source_url):
                    errors.append(f"Skipped non-WordPress listing URL: {source_url or 'missing URL'}")
                    continue
                try:
                    detail_response = await client.get(source_url, headers={"Accept": "text/html"})
                    if detail_response.status_code != 200:
                        errors.append(f"{source_url}: HTTP {detail_response.status_code}")
                        continue
                    if len(detail_response.content) > MAX_SOURCE_BYTES:
                        errors.append(f"{source_url}: listing exceeded the 2 MB safety limit")
                        continue
                    detail = parse_wordpress_job_detail(detail_response.text)
                except httpx.HTTPError as exc:
                    errors.append(f"{source_url}: {str(exc)[:160]}")
                    continue
                if not _is_project_listing(detail.job_type):
                    continue
                email = detail.public_contact_email
                record = {
                    "source_record_id": item.source_record_id,
                    "source_url": item.source_url,
                    "source_kind": "explicit_request",
                    "primary_offer": "website",
                    "company_name": detail.company_name,
                    "company_domain": _corporate_domain_from_email(email),
                    "public_contact_email": email,
                    "budget_text": detail.budget_text,
                    "location": detail.location,
                    "posted_at": item.posted_at,
                    "raw_text": ". ".join(part for part in (item.title, item.description) if part),
                    "provider_record": {
                        "job_type": detail.job_type,
                        "feed": WORDPRESS_JOBS_FEED_URL,
                    },
                }
                intent = normalize_intent_record(record, "WordPress Jobs")
                if intent["company_domain"]:
                    intent["warnings"].append("Company domain was inferred from the public application email; verify it before promotion")
                normalized.append(intent)
        return IntentDiscoveryBatch(
            provider="wordpress-jobs",
            records=normalized,
            errors=errors,
            metadata={
                "feed_url": WORDPRESS_JOBS_FEED_URL,
                "feed_item_count": len(feed_items),
                "project_count": len(normalized),
            },
        )
