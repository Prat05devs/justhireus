from __future__ import annotations

import hashlib
import ipaddress
import socket
import time
from copy import deepcopy
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx


MAX_HTML_BYTES = 1_500_000
MAX_REDIRECTS = 4
PAGESPEED_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
PAGESPEED_CATEGORIES = ("performance", "accessibility", "best-practices", "seo")


def _public_address(host: str) -> None:
    try:
        literal = ipaddress.ip_address(host.strip("[]"))
        addresses = [literal]
    except ValueError:
        try:
            addresses = [ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host, None)]
        except socket.gaierror as exc:
            raise ValueError("website hostname could not be resolved") from exc
    if not addresses or any(not address.is_global for address in addresses):
        raise ValueError("website audit only permits public internet addresses")


def validate_public_website_url(value: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("website URL is required")
    parsed = urlsplit(raw)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("website URL must use http or https")
    if parsed.username or parsed.password:
        raise ValueError("website URL must not contain credentials")
    host = (parsed.hostname or "").rstrip(".").lower()
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError("website URL has an invalid hostname") from exc
    if not host or "." not in host or host.endswith((".local", ".internal", ".localhost")):
        raise ValueError("website URL must use a public hostname")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("website URL has an invalid port") from exc
    if port not in {None, 80, 443}:
        raise ValueError("website audits are restricted to ports 80 and 443")
    _public_address(host)
    display_host = f"[{host}]" if ":" in host else host
    netloc = display_host if port is None else f"{display_host}:{port}"
    return urlunsplit((parsed.scheme.lower(), netloc, parsed.path or "/", parsed.query, ""))


class _PageFacts(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.title_parts: list[str] = []
        self.meta_description = ""
        self.viewport_present = False
        self.h1_count = 0
        self.form_count = 0
        self.link_count = 0
        self.image_count = 0
        self.images_without_alt = 0
        self.generator = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): (value or "").strip() for key, value in attrs}
        tag = tag.lower()
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = values.get("name", "").lower()
            if name == "description" and not self.meta_description:
                self.meta_description = values.get("content", "")
            elif name == "viewport":
                self.viewport_present = bool(values.get("content"))
            elif name == "generator":
                self.generator = values.get("content", "")
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "form":
            self.form_count += 1
        elif tag == "a" and values.get("href"):
            self.link_count += 1
        elif tag == "img":
            self.image_count += 1
            if not values.get("alt"):
                self.images_without_alt += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title and data.strip():
            self.title_parts.append(data.strip())

    @property
    def title(self) -> str:
        return " ".join(self.title_parts).strip()[:500]


def analyze_html(*, url: str, status_code: int, response_ms: int, content_type: str, body: bytes, headers: dict[str, str] | None = None) -> dict:
    parser = _PageFacts()
    text = body.decode("utf-8", errors="replace")
    parser.feed(text)
    signals: list[dict] = []

    def signal(code: str, severity: str, label: str, evidence: str) -> None:
        signals.append({"code": code, "severity": severity, "label": label, "evidence": evidence, "source_url": url})

    if status_code >= 400:
        signal("http_error", "critical", "Website returned an error", f"HTTP status {status_code}")
    if not url.lower().startswith("https://"):
        signal("no_https", "high", "Website is not using HTTPS", f"Final URL uses {urlsplit(url).scheme.upper()}")
    if not parser.viewport_present:
        signal("missing_viewport", "high", "Mobile viewport metadata is missing", "No populated meta viewport tag was found")
    if not parser.title:
        signal("missing_title", "medium", "Page title is missing", "No non-empty title element was found")
    if not parser.meta_description:
        signal("missing_description", "low", "Meta description is missing", "No populated meta description was found")
    if parser.h1_count == 0:
        signal("missing_h1", "medium", "Primary page heading is missing", "No H1 element was found")
    elif parser.h1_count > 1:
        signal("multiple_h1", "low", "Multiple primary headings detected", f"Found {parser.h1_count} H1 elements")
    if parser.images_without_alt:
        severity = "medium" if parser.images_without_alt >= max(2, parser.image_count // 3) else "low"
        signal("missing_image_alt", severity, "Images are missing alternative text", f"{parser.images_without_alt} of {parser.image_count} images have no alt text")
    if response_ms >= 2500:
        signal("slow_html_response", "medium", "Initial HTML response is slow", f"Measured {response_ms} ms from the local auditor")
    if parser.form_count == 0:
        signal("no_conversion_form", "low", "No form was found on the audited page", "The HTML contains no form element")

    deductions = {"critical": 35, "high": 20, "medium": 10, "low": 4}
    quality_score = max(0, 100 - sum(deductions[item["severity"]] for item in signals))
    strong = sum(item["severity"] in {"critical", "high"} for item in signals)
    medium = sum(item["severity"] == "medium" for item in signals)
    gate = "accepted" if status_code < 400 and (strong >= 1 or medium >= 2) else "review"
    if status_code >= 400:
        gate = "rejected"
    reasons = [item["label"] for item in signals if item["severity"] in {"critical", "high", "medium"}]
    if not reasons:
        reasons = ["No strong website-modernization signal was found on this page"]

    response_headers = {key.lower(): value for key, value in (headers or {}).items()}
    return {
        "status": "completed",
        "final_url": url,
        "http_status": status_code,
        "response_ms": response_ms,
        "content_type": content_type[:200],
        "page_title": parser.title,
        "meta_description": parser.meta_description[:1000],
        "viewport_present": parser.viewport_present,
        "https_enabled": url.lower().startswith("https://"),
        "h1_count": parser.h1_count,
        "form_count": parser.form_count,
        "link_count": parser.link_count,
        "image_count": parser.image_count,
        "images_without_alt": parser.images_without_alt,
        "quality_score": quality_score,
        "quality_gate_status": gate,
        "quality_gate_reasons": reasons,
        "signals": signals,
        "evidence": {
            "auditor": "justhireus_html_v1",
            "content_bytes": len(body),
            "generator": parser.generator,
            "server": response_headers.get("server", ""),
            "x_powered_by": response_headers.get("x-powered-by", ""),
        },
        "content_hash": hashlib.sha256(body).hexdigest(),
        "error": "",
    }


class WebsiteAuditor:
    async def inspect(self, url: str) -> dict:
        current = validate_public_website_url(url)
        timeout = httpx.Timeout(18.0, connect=7.0)
        headers = {"User-Agent": "JustHireUs website auditor/1.0 (+local human-reviewed research)"}
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, headers=headers) as client:
            for redirect_index in range(MAX_REDIRECTS + 1):
                started = time.perf_counter()
                try:
                    async with client.stream("GET", current) as response:
                        elapsed = int((time.perf_counter() - started) * 1000)
                        if response.status_code in {301, 302, 303, 307, 308}:
                            location = response.headers.get("location", "")
                            if not location:
                                raise RuntimeError("website redirect did not provide a destination")
                            if redirect_index >= MAX_REDIRECTS:
                                raise RuntimeError("website exceeded the redirect limit")
                            current = validate_public_website_url(urljoin(current, location))
                            continue
                        content_type = response.headers.get("content-type", "").lower()
                        if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                            raise RuntimeError(f"website returned unsupported content type: {content_type or 'unknown'}")
                        chunks: list[bytes] = []
                        size = 0
                        async for chunk in response.aiter_bytes():
                            size += len(chunk)
                            if size > MAX_HTML_BYTES:
                                raise RuntimeError("website HTML exceeds the 1.5 MB audit limit")
                            chunks.append(chunk)
                        return analyze_html(
                            url=current,
                            status_code=response.status_code,
                            response_ms=elapsed,
                            content_type=content_type,
                            body=b"".join(chunks),
                            headers=dict(response.headers),
                        )
                except httpx.TimeoutException as exc:
                    raise RuntimeError("website audit timed out") from exc
                except httpx.NetworkError as exc:
                    raise RuntimeError("website could not be reached") from exc
        raise RuntimeError("website audit did not complete")


def _lighthouse_score(value) -> int | None:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return None
    return max(0, min(100, round(score * 100)))


class PageSpeedAuditor:
    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None, timeout_seconds: float = 50.0) -> None:
        self.transport = transport
        self.timeout_seconds = timeout_seconds

    async def inspect(self, url: str, api_key: str = "") -> dict:
        public_url = validate_public_website_url(url)
        params = [("url", public_url), ("strategy", "mobile"), *(('category', item) for item in PAGESPEED_CATEGORIES)]
        if api_key.strip():
            params.append(("key", api_key.strip()))
        async with httpx.AsyncClient(
            transport=self.transport,
            timeout=httpx.Timeout(self.timeout_seconds),
            headers={"Accept": "application/json", "User-Agent": "JustHireUs/1.0 evidence-audit"},
        ) as client:
            response = await client.get(PAGESPEED_URL, params=params)
        if response.status_code == 429:
            raise RuntimeError("PageSpeed quota is temporarily exhausted")
        if response.is_error:
            raise RuntimeError(f"PageSpeed returned HTTP {response.status_code}")
        payload = response.json()
        lighthouse = payload.get("lighthouseResult") or {}
        runtime_error = lighthouse.get("runtimeError") or {}
        if runtime_error.get("message"):
            raise RuntimeError("PageSpeed Lighthouse could not analyze this page")
        categories = lighthouse.get("categories") or {}
        scores = {
            name: score
            for name in PAGESPEED_CATEGORIES
            if (score := _lighthouse_score((categories.get(name) or {}).get("score"))) is not None
        }
        if not scores:
            raise RuntimeError("PageSpeed returned no Lighthouse category scores")
        audits = lighthouse.get("audits") or {}
        metric_ids = {
            "first_contentful_paint_ms": "first-contentful-paint",
            "largest_contentful_paint_ms": "largest-contentful-paint",
            "total_blocking_time_ms": "total-blocking-time",
            "cumulative_layout_shift": "cumulative-layout-shift",
            "speed_index_ms": "speed-index",
        }
        metrics = {}
        for label, audit_id in metric_ids.items():
            value = (audits.get(audit_id) or {}).get("numericValue")
            if isinstance(value, (int, float)):
                metrics[label] = round(value, 3)
        opportunities = []
        for audit_id, item in audits.items():
            score = item.get("score") if isinstance(item, dict) else None
            if not isinstance(score, (int, float)) or score >= 0.9:
                continue
            if item.get("scoreDisplayMode") in {"notApplicable", "manual", "informative"}:
                continue
            opportunities.append({
                "id": audit_id,
                "title": str(item.get("title") or audit_id)[:300],
                "score": round(float(score), 3),
                "display_value": str(item.get("displayValue") or "")[:300],
            })
        opportunities.sort(key=lambda item: item["score"])
        return {
            "status": "completed",
            "provider": "google_pagespeed_insights_v5",
            "strategy": "mobile",
            "fetched_at": str(lighthouse.get("fetchTime") or ""),
            "lighthouse_version": str(lighthouse.get("lighthouseVersion") or ""),
            "scores": scores,
            "metrics": metrics,
            "opportunities": opportunities[:10],
            "warnings": [str(item)[:500] for item in (lighthouse.get("runWarnings") or [])[:10]],
        }


def merge_pagespeed_evidence(audit_result: dict, pagespeed: dict) -> dict:
    result = deepcopy(audit_result)
    evidence = dict(result.get("evidence") or {})
    evidence["pagespeed"] = pagespeed
    result["evidence"] = evidence
    signals = list(result.get("signals") or [])
    scores = pagespeed.get("scores") or {}
    thresholds = {
        "performance": (50, 75),
        "accessibility": (70, 85),
        "best-practices": (70, 85),
        "seo": (70, 85),
    }
    labels = {
        "performance": "Mobile performance needs improvement",
        "accessibility": "Lighthouse found accessibility gaps",
        "best-practices": "Web best-practice score needs improvement",
        "seo": "Technical SEO score needs improvement",
    }
    page_url = result.get("final_url") or result.get("requested_url") or ""
    for category, score in scores.items():
        high_below, medium_below = thresholds.get(category, (50, 75))
        if score >= medium_below:
            continue
        severity = "high" if score < high_below else "medium"
        signals.append({
            "code": f"pagespeed_{category.replace('-', '_')}",
            "severity": severity,
            "label": labels.get(category, f"{category.title()} score needs improvement"),
            "evidence": f"Google PageSpeed mobile Lighthouse score: {score}/100",
            "source_url": page_url,
        })
    result["signals"] = signals
    score_values = [value for value in scores.values() if isinstance(value, int)]
    if score_values:
        result["quality_score"] = round((int(result.get("quality_score") or 0) + sum(score_values) / len(score_values)) / 2)
    strong = sum(item.get("severity") in {"critical", "high"} for item in signals)
    medium = sum(item.get("severity") == "medium" for item in signals)
    if result.get("http_status", 0) >= 400:
        result["quality_gate_status"] = "rejected"
    elif strong >= 1 or medium >= 2:
        result["quality_gate_status"] = "accepted"
    reasons = list(result.get("quality_gate_reasons") or [])
    reasons.extend(item["label"] for item in signals if item.get("code", "").startswith("pagespeed_") and item["label"] not in reasons)
    result["quality_gate_reasons"] = reasons
    return result
