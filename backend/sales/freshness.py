from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Literal, Mapping, TypedDict


MAX_LEAD_AGE_DAYS = 60
HOT_LEAD_MAX_AGE_DAYS = 7
FRESH_LEAD_MAX_AGE_DAYS = 30
FreshnessStatus = Literal["hot", "fresh", "recent", "date_unverified", "stale", "expired"]

_FRESHNESS_ORDER: dict[FreshnessStatus, int] = {
    "hot": 0,
    "fresh": 1,
    "recent": 2,
    "date_unverified": 3,
    "expired": 4,
    "stale": 5,
}


class FreshnessAssessment(TypedDict):
    freshness_status: FreshnessStatus
    age_days: int | None
    is_actionable: bool
    freshness_reason: str


def parse_source_datetime(value: Any) -> datetime | None:
    """Parse source dates without adding a third-party date dependency.

    Accepted inputs are ISO-8601, RFC-2822 (used by RSS), compact YYYYMMDD,
    and the US date format returned by some procurement APIs. Ambiguous
    day-first numeric dates are intentionally left unparsed for manual review.
    """
    text = str(value or "").strip()
    if not text:
        return None

    candidates = [text]
    if text.endswith("Z"):
        candidates.insert(0, f"{text[:-1]}+00:00")
    for candidate in candidates:
        try:
            parsed = datetime.fromisoformat(candidate)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            continue

    try:
        parsed = parsedate_to_datetime(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        pass

    for pattern in ("%m/%d/%Y", "%Y%m%d", "%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(text, pattern).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def evaluate_freshness(
    intent: Mapping[str, Any],
    *,
    now: datetime | None = None,
) -> FreshnessAssessment:
    """Return a deterministic freshness assessment for a normalized lead."""
    current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    posted = parse_source_datetime(intent.get("posted_at"))
    deadline = parse_source_datetime(intent.get("deadline_text"))

    if deadline is not None and deadline.date() < current.date():
        return {
            "freshness_status": "expired",
            "age_days": (current.date() - posted.date()).days if posted else None,
            "is_actionable": False,
            "freshness_reason": f"The response deadline passed on {deadline.date().isoformat()}.",
        }
    if posted is None:
        return {
            "freshness_status": "date_unverified",
            "age_days": None,
            "is_actionable": False,
            "freshness_reason": "The original posting date is missing or could not be verified.",
        }

    age_days = (current.date() - posted.date()).days
    if age_days < -1:
        return {
            "freshness_status": "date_unverified",
            "age_days": age_days,
            "is_actionable": False,
            "freshness_reason": "The posting date is in the future and needs verification.",
        }
    if age_days <= HOT_LEAD_MAX_AGE_DAYS:
        status: FreshnessStatus = "hot"
    elif age_days <= FRESH_LEAD_MAX_AGE_DAYS:
        status = "fresh"
    elif age_days <= MAX_LEAD_AGE_DAYS:
        status = "recent"
    else:
        status = "stale"
    return {
        "freshness_status": status,
        "age_days": max(age_days, 0),
        "is_actionable": status in {"hot", "fresh", "recent"},
        "freshness_reason": (
            f"Posted {max(age_days, 0)} days ago; within the {MAX_LEAD_AGE_DAYS}-day lead window."
            if status != "stale"
            else f"Posted {age_days} days ago; older than the {MAX_LEAD_AGE_DAYS}-day lead window."
        ),
    }


def annotate_freshness(intent: Mapping[str, Any], *, now: datetime | None = None) -> dict[str, Any]:
    return {**intent, **evaluate_freshness(intent, now=now)}


def enforce_ingestion_freshness(
    intent: Mapping[str, Any],
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Reject stale/closed leads and flag records whose date needs review."""
    freshness = evaluate_freshness(intent, now=now)
    status = freshness["freshness_status"]
    if status in {"stale", "expired"}:
        raise ValueError(freshness["freshness_reason"])
    result: dict[str, Any] = dict(intent)
    if status == "date_unverified":
        warnings = list(result.get("warnings") or [])
        warning = "Posting date is unverified; add the date from the original source before promotion"
        if warning not in warnings:
            warnings.append(warning)
        result["warnings"] = warnings
    return result


def freshness_sort_key(intent: Mapping[str, Any]) -> tuple[int, float]:
    """Sort actionable leads first, newest-first within each freshness band."""
    status = intent.get("freshness_status", "date_unverified")
    rank = _FRESHNESS_ORDER.get(status, len(_FRESHNESS_ORDER))
    posted = parse_source_datetime(intent.get("posted_at"))
    return rank, -(posted.timestamp() if posted else 0.0)
