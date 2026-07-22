from __future__ import annotations

import asyncio
from typing import Any

import httpx


GOOGLE_TEXT_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
GOOGLE_FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.formattedAddress",
    "places.websiteUri",
    "places.primaryType",
    "places.businessStatus",
    "places.googleMapsUri",
    "places.attributions",
])


def campaign_queries(campaign: dict) -> list[str]:
    configured = [str(item).strip() for item in campaign.get("search_queries", []) if str(item).strip()]
    if configured:
        return configured[:5]
    industries = [str(item).strip() for item in campaign.get("industries", []) if str(item).strip()] or [
        "software companies",
        "professional services",
        "hotels",
        "ecommerce businesses",
        "real estate companies",
    ]
    locations = [str(item).strip() for item in campaign.get("regions", []) if str(item).strip()]
    if not locations:
        locations = [str(item).strip() for item in campaign.get("countries", []) if str(item).strip()]
    return [f"{industry} in {location}" for location in locations[:3] for industry in industries[:3]][:5]


def _attributions(place: dict[str, Any]) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for item in place.get("attributions") or []:
        if not isinstance(item, dict):
            continue
        provider = item.get("provider") or item.get("displayName") or "Google Maps contributor"
        if isinstance(provider, dict):
            provider = provider.get("text") or "Google Maps contributor"
        uri = item.get("providerUri") or item.get("uri") or ""
        result.append({"provider": str(provider), "uri": str(uri)})
    return result


class GooglePlacesDiscovery:
    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.transport = transport

    async def discover(self, campaign: dict, api_key: str, *, max_results: int = 20) -> dict:
        if not api_key.strip():
            raise ValueError("Google Places API key is not configured")
        queries = campaign_queries(campaign)
        if not queries:
            raise ValueError("campaign needs at least one search query, industry, and market")
        results: list[dict] = []
        errors: list[str] = []
        seen: set[str] = set()
        per_query = max(1, min(20, max_results))
        timeout = httpx.Timeout(15.0, connect=6.0)
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": GOOGLE_FIELD_MASK,
        }
        async with httpx.AsyncClient(timeout=timeout, transport=self.transport) as client:
            for query in queries:
                if len(results) >= max_results:
                    break
                try:
                    response = None
                    for attempt in range(2):
                        response = await client.post(
                            GOOGLE_TEXT_SEARCH_URL,
                            headers=headers,
                            json={
                                "textQuery": query,
                                "pageSize": min(per_query, max_results - len(results)),
                                "languageCode": campaign.get("language", "en") or "en",
                            },
                        )
                        if response.status_code not in {429, 500, 502, 503, 504} or attempt == 1:
                            break
                        await asyncio.sleep(0.4)
                    assert response is not None
                    if response.status_code in {401, 403}:
                        raise ValueError("Google Places rejected the API key or project configuration")
                    response.raise_for_status()
                    payload = response.json()
                    for place in payload.get("places", []):
                        place_id = str(place.get("id") or "").strip()
                        if not place_id or place_id in seen:
                            continue
                        seen.add(place_id)
                        display_name = place.get("displayName") or {}
                        results.append({
                            "provider": "google_places",
                            "place_id": place_id,
                            "name": str(display_name.get("text") or ""),
                            "formatted_address": str(place.get("formattedAddress") or ""),
                            "website_url": str(place.get("websiteUri") or ""),
                            "primary_type": str(place.get("primaryType") or ""),
                            "business_status": str(place.get("businessStatus") or ""),
                            "google_maps_url": str(place.get("googleMapsUri") or ""),
                            "attributions": _attributions(place),
                            "query": query,
                        })
                        if len(results) >= max_results:
                            break
                except ValueError:
                    raise
                except (httpx.HTTPError, ValueError) as exc:
                    errors.append(f"{query}: {str(exc) or type(exc).__name__}")
        return {
            "provider": "google_places",
            "campaign_id": campaign.get("campaign_id", ""),
            "queries": queries,
            "results": results,
            "errors": errors,
            "transient": True,
            "storage_notice": "Google Places content is shown for review and is not persisted by JustHireUs. Place IDs may be retained when you explicitly promote a reviewed company.",
        }
