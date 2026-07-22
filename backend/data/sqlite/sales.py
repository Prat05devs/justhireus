from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import uuid4

from data.sqlite.connection import DEFAULT_DB_PATH, connect, init_sql


ACCOUNT_JSON_FIELDS = {"technologies": "technologies_json", "source_refs": "source_refs_json"}
OPPORTUNITY_JSON_FIELDS = {"matched_case_studies": "matched_case_studies_json"}
PROFILE_JSON_FIELDS = {
    "locations": "locations_json",
    "time_zones": "time_zones_json",
    "services": "services_json",
    "technologies": "technologies_json",
    "industries": "industries_json",
    "preferred_markets": "preferred_markets_json",
    "currencies": "currencies_json",
    "engagement_models": "engagement_models_json",
    "differentiators": "differentiators_json",
    "exclusions": "exclusions_json",
}
CASE_STUDY_JSON_FIELDS = {
    "services": "services_json",
    "technologies": "technologies_json",
    "measured_outcomes": "measured_outcomes_json",
}
CAMPAIGN_JSON_FIELDS = {
    "countries": "countries_json",
    "regions": "regions_json",
    "industries": "industries_json",
    "employee_ranges": "employee_ranges_json",
    "currencies": "currencies_json",
    "search_queries": "search_queries_json",
    "allowed_contact_types": "allowed_contact_types_json",
}
AUDIT_JSON_FIELDS = {
    "quality_gate_reasons": "quality_gate_reasons_json",
    "signals": "signals_json",
    "evidence": "evidence_json",
}
IMPORT_BATCH_JSON_FIELDS = {"field_mapping": "field_mapping_json", "warnings": "warnings_json"}
SOURCE_INTENT_JSON_FIELDS = {
    "secondary_offers": "secondary_offers_json",
    "warnings": "warnings_json",
    "raw_record": "raw_record_json",
}

ACCOUNT_UPDATE_FIELDS = {
    "name", "website_url", "industry", "description", "country", "region", "city",
    "employee_range", "revenue_range", "business_type", "funding_stage", "data_confidence",
    "account_status", "last_enriched_at", *ACCOUNT_JSON_FIELDS,
}
CONTACT_UPDATE_FIELDS = {
    "name", "role", "role_category", "business_email", "phone", "public_profile_url",
    "source_url", "verification_status", "verification_provider", "verified_at", "jurisdiction",
    "contact_type", "outreach_eligibility", "eligibility_reason",
}
OPPORTUNITY_UPDATE_FIELDS = {
    "owner_id", "name", "service_line", "problem_summary", "trigger_summary", "estimated_value",
    "currency", "fit_score", "need_score", "timing_score", "reachability_score", "score_reason",
    "probability", "next_action", "next_action_due_at", *OPPORTUNITY_JSON_FIELDS,
}
CAMPAIGN_UPDATE_FIELDS = {
    "name", "status", "minimum_project_value", "language", "discovery_provider",
    "compliance_policy", *CAMPAIGN_JSON_FIELDS,
}
SOURCE_INTENT_UPDATE_FIELDS = {
    "company_name", "company_domain", "website_url", "poster_name", "poster_role",
    "primary_offer", "source_kind", "posted_at", "deadline_text", "review_status", "review_note",
}


def _id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_domain(value: str) -> str:
    raw = str(value or "").strip().lower()
    if not raw:
        raise ValueError("domain is required")
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = (parsed.hostname or "").strip(".").lower()
    if host.startswith("www."):
        host = host[4:]
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError("invalid domain") from exc
    if not host or "." not in host or len(host) > 253 or not re.fullmatch(r"[a-z0-9.-]+", host):
        raise ValueError("invalid domain")
    if any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-") for label in host.split(".")):
        raise ValueError("invalid domain")
    return host


def _ensure(db_path: str) -> None:
    init_sql(db_path)


def _open(db_path: str):
    conn = connect(db_path)
    conn.row_factory = __import__("sqlite3").Row
    return conn


def _decode_row(row, json_fields: dict[str, str] | None = None) -> dict | None:
    if row is None:
        return None
    data = dict(row)
    for public, stored in (json_fields or {}).items():
        raw = data.pop(stored, "[]")
        try:
            data[public] = json.loads(raw or "[]")
        except (TypeError, json.JSONDecodeError):
            data[public] = []
    for key in ("approved_for_outreach",):
        if key in data:
            data[key] = bool(data[key])
    return data


def _encode_fields(payload: dict, mapping: dict[str, str]) -> dict:
    encoded = dict(payload)
    for public, stored in mapping.items():
        if public in encoded:
            encoded[stored] = json.dumps(encoded.pop(public) or [], ensure_ascii=False)
    return encoded


def _event(conn, entity_type: str, entity_id: str, event_type: str, data: dict | None = None) -> None:
    conn.execute(
        "INSERT INTO sales_events(entity_type,entity_id,event_type,data_json) VALUES(?,?,?,?)",
        (entity_type, entity_id, event_type, json.dumps(data or {}, ensure_ascii=False)),
    )


def _insert(conn, table: str, payload: dict) -> None:
    keys = list(payload)
    placeholders = ",".join("?" for _ in keys)
    conn.execute(
        f"INSERT INTO {table}({','.join(keys)}) VALUES({placeholders})",
        tuple(payload[key] for key in keys),
    )


def _update(conn, table: str, id_field: str, entity_id: str, payload: dict) -> None:
    if not payload:
        return
    keys = list(payload)
    assignments = ",".join(f"{key}=?" for key in keys)
    conn.execute(
        f"UPDATE {table} SET {assignments}, updated_at=datetime('now') WHERE {id_field}=?",
        (*[payload[key] for key in keys], entity_id),
    )


def upsert_agency_profile(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = _encode_fields(data, PROFILE_JSON_FIELDS)
    agency_id = payload.get("agency_id") or "default"
    payload["agency_id"] = agency_id
    conn = _open(db_path)
    try:
        existing = conn.execute("SELECT 1 FROM agency_profiles WHERE agency_id=?", (agency_id,)).fetchone()
        if existing:
            update = {key: value for key, value in payload.items() if key != "agency_id"}
            _update(conn, "agency_profiles", "agency_id", agency_id, update)
            event_type = "agency_profile_updated"
        else:
            _insert(conn, "agency_profiles", payload)
            event_type = "agency_profile_created"
        _event(conn, "agency_profile", agency_id, event_type)
        conn.commit()
        return get_agency_profile(agency_id, db_path) or {}
    finally:
        conn.close()


def get_agency_profile(agency_id: str = "default", db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        row = conn.execute("SELECT * FROM agency_profiles WHERE agency_id=?", (agency_id,)).fetchone()
        return _decode_row(row, PROFILE_JSON_FIELDS)
    finally:
        conn.close()


def create_case_study(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = _encode_fields(data, CASE_STUDY_JSON_FIELDS)
    case_study_id = payload.pop("case_study_id", None) or _id("case")
    payload["case_study_id"] = case_study_id
    payload["approved_for_outreach"] = int(bool(payload.get("approved_for_outreach")))
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM agency_profiles WHERE agency_id=?", (payload["agency_id"],)).fetchone():
            raise LookupError("agency profile not found")
        _insert(conn, "case_studies", payload)
        _event(conn, "case_study", case_study_id, "case_study_created")
        conn.commit()
        return get_case_study(case_study_id, db_path) or {}
    finally:
        conn.close()


def get_case_study(case_study_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(
            conn.execute("SELECT * FROM case_studies WHERE case_study_id=?", (case_study_id,)).fetchone(),
            CASE_STUDY_JSON_FIELDS,
        )
    finally:
        conn.close()


def list_case_studies(agency_id: str = "default", db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM case_studies WHERE agency_id=? ORDER BY created_at DESC", (agency_id,)
        ).fetchall()
        return [_decode_row(row, CASE_STUDY_JSON_FIELDS) or {} for row in rows]
    finally:
        conn.close()


def create_account(data: dict, db_path: str = DEFAULT_DB_PATH) -> tuple[dict, bool]:
    _ensure(db_path)
    domain = normalize_domain(data.get("domain") or data.get("website_url") or "")
    payload = _encode_fields(data, ACCOUNT_JSON_FIELDS)
    payload.pop("domain", None)
    payload["canonical_domain"] = domain
    account_id = payload.pop("account_id", None) or _id("acct")
    payload["account_id"] = account_id
    if not payload.get("website_url"):
        payload["website_url"] = f"https://{domain}"
    conn = _open(db_path)
    try:
        existing = conn.execute("SELECT * FROM sales_accounts WHERE canonical_domain=?", (domain,)).fetchone()
        if existing:
            return _decode_row(existing, ACCOUNT_JSON_FIELDS) or {}, True
        _insert(conn, "sales_accounts", payload)
        _event(conn, "account", account_id, "account_created", {"canonical_domain": domain})
        conn.commit()
        return get_account(account_id, db_path) or {}, False
    finally:
        conn.close()


def get_account(account_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(
            conn.execute("SELECT * FROM sales_accounts WHERE account_id=?", (account_id,)).fetchone(),
            ACCOUNT_JSON_FIELDS,
        )
    finally:
        conn.close()


def list_accounts(*, country: str = "", status: str = "", limit: int = 200, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    clauses: list[str] = []
    params: list[object] = []
    if country:
        clauses.append("lower(country)=lower(?)")
        params.append(country)
    if status:
        clauses.append("account_status=?")
        params.append(status)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(int(limit), 1000)))
    conn = _open(db_path)
    try:
        rows = conn.execute(f"SELECT * FROM sales_accounts{where} ORDER BY created_at DESC LIMIT ?", params).fetchall()
        return [_decode_row(row, ACCOUNT_JSON_FIELDS) or {} for row in rows]
    finally:
        conn.close()


def update_account(account_id: str, changes: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = {key: value for key, value in changes.items() if key in ACCOUNT_UPDATE_FIELDS}
    payload = _encode_fields(payload, ACCOUNT_JSON_FIELDS)
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sales_accounts WHERE account_id=?", (account_id,)).fetchone():
            raise LookupError("account not found")
        _update(conn, "sales_accounts", "account_id", account_id, payload)
        _event(conn, "account", account_id, "account_updated", {"fields": sorted(changes)})
        conn.commit()
        return get_account(account_id, db_path) or {}
    finally:
        conn.close()


def is_suppressed(*, email: str = "", domain: str = "", contact_id: str = "", db_path: str = DEFAULT_DB_PATH) -> bool:
    _ensure(db_path)
    clauses: list[str] = []
    params: list[str] = []
    if email:
        clauses.append("lower(email)=lower(?)")
        params.append(email.strip())
    if domain:
        clauses.append("lower(domain)=lower(?)")
        params.append(normalize_domain(domain))
    if contact_id:
        clauses.append("contact_id=?")
        params.append(contact_id)
    if not clauses:
        return False
    conn = _open(db_path)
    try:
        return conn.execute(f"SELECT 1 FROM sales_suppressions WHERE {' OR '.join(clauses)} LIMIT 1", params).fetchone() is not None
    finally:
        conn.close()


def create_contact(data: dict, db_path: str = DEFAULT_DB_PATH) -> tuple[dict, bool]:
    _ensure(db_path)
    payload = dict(data)
    contact_id = payload.pop("contact_id", None) or _id("contact")
    payload["contact_id"] = contact_id
    email = str(payload.get("business_email") or "").strip().lower()
    payload["business_email"] = email
    conn = _open(db_path)
    try:
        account = conn.execute("SELECT * FROM sales_accounts WHERE account_id=?", (payload["account_id"],)).fetchone()
        if not account:
            raise LookupError("account not found")
        if email:
            existing = conn.execute(
                "SELECT * FROM sales_contacts WHERE account_id=? AND lower(business_email)=lower(?)",
                (payload["account_id"], email),
            ).fetchone()
            if existing:
                return _decode_row(existing) or {}, True
        if is_suppressed(email=email, domain=account["canonical_domain"], db_path=db_path):
            payload["outreach_eligibility"] = "do_not_contact"
            payload["eligibility_reason"] = "Matched the suppression list"
        _insert(conn, "sales_contacts", payload)
        _event(conn, "contact", contact_id, "contact_created", {"account_id": payload["account_id"]})
        conn.commit()
        return get_contact(contact_id, db_path) or {}, False
    finally:
        conn.close()


def get_contact(contact_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(conn.execute("SELECT * FROM sales_contacts WHERE contact_id=?", (contact_id,)).fetchone())
    finally:
        conn.close()


def list_contacts(account_id: str, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return [
            _decode_row(row) or {}
            for row in conn.execute(
                "SELECT * FROM sales_contacts WHERE account_id=? ORDER BY created_at DESC", (account_id,)
            ).fetchall()
        ]
    finally:
        conn.close()


def update_contact(contact_id: str, changes: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = {key: value for key, value in changes.items() if key in CONTACT_UPDATE_FIELDS}
    if "business_email" in payload:
        payload["business_email"] = str(payload["business_email"] or "").strip().lower()
    conn = _open(db_path)
    try:
        row = conn.execute("SELECT * FROM sales_contacts WHERE contact_id=?", (contact_id,)).fetchone()
        if not row:
            raise LookupError("contact not found")
        account = conn.execute("SELECT canonical_domain FROM sales_accounts WHERE account_id=?", (row["account_id"],)).fetchone()
        email = payload.get("business_email", row["business_email"])
        if is_suppressed(email=email, domain=account["canonical_domain"] if account else "", contact_id=contact_id, db_path=db_path):
            payload["outreach_eligibility"] = "do_not_contact"
            payload["eligibility_reason"] = "Matched the suppression list"
        _update(conn, "sales_contacts", "contact_id", contact_id, payload)
        _event(conn, "contact", contact_id, "contact_updated", {"fields": sorted(changes)})
        conn.commit()
        return get_contact(contact_id, db_path) or {}
    finally:
        conn.close()


def _total_score(data: dict) -> int:
    return sum(int(data.get(key) or 0) for key in ("fit_score", "need_score", "timing_score", "reachability_score"))


def create_opportunity(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = _encode_fields(data, OPPORTUNITY_JSON_FIELDS)
    opportunity_id = payload.pop("opportunity_id", None) or _id("opp")
    payload["opportunity_id"] = opportunity_id
    payload["currency"] = str(payload.get("currency") or "USD").upper()
    payload["total_score"] = _total_score(payload)
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sales_accounts WHERE account_id=?", (payload["account_id"],)).fetchone():
            raise LookupError("account not found")
        _insert(conn, "sales_opportunities", payload)
        _event(conn, "opportunity", opportunity_id, "opportunity_created", {"stage": payload.get("stage", "discovered")})
        conn.commit()
        return get_opportunity(opportunity_id, db_path) or {}
    finally:
        conn.close()


def get_opportunity(opportunity_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(
            conn.execute("SELECT * FROM sales_opportunities WHERE opportunity_id=?", (opportunity_id,)).fetchone(),
            OPPORTUNITY_JSON_FIELDS,
        )
    finally:
        conn.close()


def list_opportunities(*, stage: str = "", account_id: str = "", limit: int = 200, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    clauses: list[str] = []
    params: list[object] = []
    if stage:
        clauses.append("stage=?")
        params.append(stage)
    if account_id:
        clauses.append("account_id=?")
        params.append(account_id)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(int(limit), 1000)))
    conn = _open(db_path)
    try:
        rows = conn.execute(
            f"SELECT * FROM sales_opportunities{where} ORDER BY total_score DESC, created_at DESC LIMIT ?", params
        ).fetchall()
        return [_decode_row(row, OPPORTUNITY_JSON_FIELDS) or {} for row in rows]
    finally:
        conn.close()


def update_opportunity(opportunity_id: str, changes: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = {key: value for key, value in changes.items() if key in OPPORTUNITY_UPDATE_FIELDS}
    payload = _encode_fields(payload, OPPORTUNITY_JSON_FIELDS)
    conn = _open(db_path)
    try:
        row = conn.execute("SELECT * FROM sales_opportunities WHERE opportunity_id=?", (opportunity_id,)).fetchone()
        if not row:
            raise LookupError("opportunity not found")
        score_data = dict(row)
        score_data.update(payload)
        payload["total_score"] = _total_score(score_data)
        if "currency" in payload:
            payload["currency"] = str(payload["currency"]).upper()
        _update(conn, "sales_opportunities", "opportunity_id", opportunity_id, payload)
        _event(conn, "opportunity", opportunity_id, "opportunity_updated", {"fields": sorted(changes)})
        conn.commit()
        return get_opportunity(opportunity_id, db_path) or {}
    finally:
        conn.close()


def _approval_contact(conn, account_id: str, domain: str) -> bool:
    rows = conn.execute(
        """
        SELECT contact_id,business_email FROM sales_contacts
        WHERE account_id=? AND verification_status='valid'
          AND outreach_eligibility IN ('eligible','eligible_with_notice')
        """,
        (account_id,),
    ).fetchall()
    for row in rows:
        suppressed = conn.execute(
            """
            SELECT 1 FROM sales_suppressions
            WHERE contact_id=? OR lower(email)=lower(?) OR lower(domain)=lower(?)
            LIMIT 1
            """,
            (row["contact_id"], row["business_email"], domain),
        ).fetchone()
        if not suppressed:
            return True
    return False


def set_opportunity_stage(opportunity_id: str, stage: str, reason: str = "", db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        row = conn.execute(
            """SELECT o.*,a.canonical_domain FROM sales_opportunities o
               JOIN sales_accounts a ON a.account_id=o.account_id WHERE o.opportunity_id=?""",
            (opportunity_id,),
        ).fetchone()
        if not row:
            raise LookupError("opportunity not found")
        if stage in {"lost", "disqualified", "do_not_contact"} and not reason.strip():
            raise ValueError(f"a reason is required for {stage}")
        if stage == "won" and int(row["estimated_value"] or 0) <= 0:
            raise ValueError("estimated value is required before marking an opportunity won")
        if stage == "approved" and not _approval_contact(conn, row["account_id"], row["canonical_domain"]):
            raise ValueError("an eligible, verified, non-suppressed business contact is required for approval")
        previous = row["stage"]
        conn.execute(
            "UPDATE sales_opportunities SET stage=?,updated_at=datetime('now') WHERE opportunity_id=?",
            (stage, opportunity_id),
        )
        if stage == "do_not_contact":
            conn.execute(
                "INSERT OR IGNORE INTO sales_suppressions(suppression_id,domain,reason,source) VALUES(?,?,?,?)",
                (_id("sup"), row["canonical_domain"], reason, "opportunity_stage"),
            )
            conn.execute(
                "UPDATE sales_accounts SET account_status='do_not_contact',updated_at=datetime('now') WHERE account_id=?",
                (row["account_id"],),
            )
            conn.execute(
                "UPDATE sales_contacts SET outreach_eligibility='do_not_contact',eligibility_reason=?,updated_at=datetime('now') WHERE account_id=?",
                (reason, row["account_id"]),
            )
        _event(conn, "opportunity", opportunity_id, "opportunity_stage_changed", {"from": previous, "to": stage, "reason": reason})
        conn.commit()
        return get_opportunity(opportunity_id, db_path) or {}
    finally:
        conn.close()


def create_signal(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = dict(data)
    signal_id = payload.pop("signal_id", None) or _id("signal")
    payload["signal_id"] = signal_id
    payload["raw_evidence_json"] = json.dumps(payload.pop("raw_evidence", {}) or {}, ensure_ascii=False)
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sales_accounts WHERE account_id=?", (payload["account_id"],)).fetchone():
            raise LookupError("account not found")
        _insert(conn, "sales_signals", payload)
        _event(conn, "account", payload["account_id"], "signal_created", {"signal_id": signal_id, "signal_type": payload["signal_type"]})
        conn.commit()
        return get_signal(signal_id, db_path) or {}
    finally:
        conn.close()


def get_signal(signal_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        row = conn.execute("SELECT * FROM sales_signals WHERE signal_id=?", (signal_id,)).fetchone()
        data = _decode_row(row)
        if data:
            try:
                data["raw_evidence"] = json.loads(data.pop("raw_evidence_json", "{}") or "{}")
            except json.JSONDecodeError:
                data["raw_evidence"] = {}
        return data
    finally:
        conn.close()


def list_signals(account_id: str, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        rows = conn.execute("SELECT signal_id FROM sales_signals WHERE account_id=? ORDER BY observed_at DESC", (account_id,)).fetchall()
        return [get_signal(row["signal_id"], db_path) or {} for row in rows]
    finally:
        conn.close()


def create_interaction(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = dict(data)
    interaction_id = payload.pop("interaction_id", None) or _id("interaction")
    payload["interaction_id"] = interaction_id
    conn = _open(db_path)
    try:
        opportunity = conn.execute("SELECT * FROM sales_opportunities WHERE opportunity_id=?", (payload["opportunity_id"],)).fetchone()
        if not opportunity:
            raise LookupError("opportunity not found")
        if payload.get("contact_id") and not conn.execute("SELECT 1 FROM sales_contacts WHERE contact_id=?", (payload["contact_id"],)).fetchone():
            raise LookupError("contact not found")
        if payload["direction"] == "outbound" and payload.get("contact_id"):
            contact = conn.execute("SELECT * FROM sales_contacts WHERE contact_id=?", (payload["contact_id"],)).fetchone()
            account = conn.execute("SELECT canonical_domain FROM sales_accounts WHERE account_id=?", (opportunity["account_id"],)).fetchone()
            if contact["outreach_eligibility"] not in {"eligible", "eligible_with_notice"}:
                raise ValueError("contact is not eligible for outbound communication")
            if contact["verification_status"] != "valid":
                raise ValueError("contact must be verified before outbound communication")
            if is_suppressed(email=contact["business_email"], domain=account["canonical_domain"], contact_id=contact["contact_id"], db_path=db_path):
                raise ValueError("contact or account is suppressed")
        _insert(conn, "sales_interactions", payload)
        if payload["direction"] == "outbound":
            conn.execute(
                "UPDATE sales_opportunities SET stage='contacted',updated_at=datetime('now') WHERE opportunity_id=? AND stage IN ('approved','drafted','qualified')",
                (payload["opportunity_id"],),
            )
            if payload.get("contact_id"):
                conn.execute(
                    "UPDATE sales_contacts SET last_contacted_at=?,updated_at=datetime('now') WHERE contact_id=?",
                    (payload["occurred_at"], payload["contact_id"]),
                )
        _event(conn, "opportunity", payload["opportunity_id"], "interaction_created", {"interaction_id": interaction_id, "direction": payload["direction"]})
        conn.commit()
        return get_interaction(interaction_id, db_path) or {}
    finally:
        conn.close()


def get_interaction(interaction_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(conn.execute("SELECT * FROM sales_interactions WHERE interaction_id=?", (interaction_id,)).fetchone())
    finally:
        conn.close()


def list_interactions(opportunity_id: str, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return [
            _decode_row(row) or {}
            for row in conn.execute(
                "SELECT * FROM sales_interactions WHERE opportunity_id=? ORDER BY occurred_at DESC", (opportunity_id,)
            ).fetchall()
        ]
    finally:
        conn.close()


def create_suppression(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = dict(data)
    suppression_id = payload.pop("suppression_id", None) or _id("sup")
    payload["suppression_id"] = suppression_id
    payload["email"] = str(payload.get("email") or "").strip().lower()
    payload["domain"] = normalize_domain(payload["domain"]) if payload.get("domain") else ""
    conn = _open(db_path)
    try:
        try:
            _insert(conn, "sales_suppressions", payload)
        except __import__("sqlite3").IntegrityError:
            clauses, params = [], []
            if payload["email"]:
                clauses.append("lower(email)=lower(?)")
                params.append(payload["email"])
            if payload["domain"]:
                clauses.append("lower(domain)=lower(?)")
                params.append(payload["domain"])
            existing = conn.execute(f"SELECT * FROM sales_suppressions WHERE {' OR '.join(clauses)} LIMIT 1", params).fetchone()
            return _decode_row(existing) or {}
        if payload.get("contact_id"):
            conn.execute(
                "UPDATE sales_contacts SET outreach_eligibility='do_not_contact',eligibility_reason=?,updated_at=datetime('now') WHERE contact_id=?",
                (payload["reason"], payload["contact_id"]),
            )
        if payload["email"]:
            conn.execute(
                "UPDATE sales_contacts SET outreach_eligibility='do_not_contact',eligibility_reason=?,updated_at=datetime('now') WHERE lower(business_email)=lower(?)",
                (payload["reason"], payload["email"]),
            )
        if payload["domain"]:
            conn.execute(
                "UPDATE sales_contacts SET outreach_eligibility='do_not_contact',eligibility_reason=?,updated_at=datetime('now') WHERE account_id IN (SELECT account_id FROM sales_accounts WHERE canonical_domain=?)",
                (payload["reason"], payload["domain"]),
            )
            conn.execute(
                "UPDATE sales_accounts SET account_status='do_not_contact',updated_at=datetime('now') WHERE canonical_domain=?",
                (payload["domain"],),
            )
        _event(conn, "suppression", suppression_id, "suppression_created", {"reason": payload["reason"]})
        conn.commit()
        return get_suppression(suppression_id, db_path) or {}
    finally:
        conn.close()


def get_suppression(suppression_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(conn.execute("SELECT * FROM sales_suppressions WHERE suppression_id=?", (suppression_id,)).fetchone())
    finally:
        conn.close()


def list_suppressions(db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return [_decode_row(row) or {} for row in conn.execute("SELECT * FROM sales_suppressions ORDER BY created_at DESC").fetchall()]
    finally:
        conn.close()


def list_events(entity_type: str, entity_id: str, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM sales_events WHERE entity_type=? AND entity_id=? ORDER BY event_id DESC",
            (entity_type, entity_id),
        ).fetchall()
        result = []
        for row in rows:
            data = dict(row)
            try:
                data["data"] = json.loads(data.pop("data_json", "{}") or "{}")
            except json.JSONDecodeError:
                data["data"] = {}
            result.append(data)
        return result
    finally:
        conn.close()


def list_activity(limit: int = 200, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM sales_events ORDER BY event_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        result = []
        for row in rows:
            data = dict(row)
            try:
                data["data"] = json.loads(data.pop("data_json", "{}") or "{}")
            except json.JSONDecodeError:
                data["data"] = {}
            result.append(data)
        return result
    finally:
        conn.close()


def create_campaign(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = _encode_fields(dict(data), CAMPAIGN_JSON_FIELDS)
    campaign_id = payload.pop("campaign_id", None) or _id("campaign")
    payload["campaign_id"] = campaign_id
    conn = _open(db_path)
    try:
        agency_id = payload.get("agency_id", "default")
        if not conn.execute("SELECT 1 FROM agency_profiles WHERE agency_id=?", (agency_id,)).fetchone():
            raise ValueError("agency profile is required before creating a campaign")
        _insert(conn, "sales_campaigns", payload)
        _event(conn, "campaign", campaign_id, "campaign_created", {"status": payload.get("status", "draft")})
        conn.commit()
        return get_campaign(campaign_id, db_path) or {}
    finally:
        conn.close()


def get_campaign(campaign_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        row = conn.execute("SELECT * FROM sales_campaigns WHERE campaign_id=?", (campaign_id,)).fetchone()
        return _decode_row(row, CAMPAIGN_JSON_FIELDS)
    finally:
        conn.close()


def list_campaigns(status: str = "", limit: int = 200, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        clauses, params = [], []
        if status:
            clauses.append("status=?")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        rows = conn.execute(
            f"SELECT * FROM sales_campaigns {where} ORDER BY updated_at DESC LIMIT ?",
            params,
        ).fetchall()
        return [_decode_row(row, CAMPAIGN_JSON_FIELDS) or {} for row in rows]
    finally:
        conn.close()


def update_campaign(campaign_id: str, changes: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    invalid = set(changes) - CAMPAIGN_UPDATE_FIELDS
    if invalid:
        raise ValueError(f"unsupported campaign fields: {', '.join(sorted(invalid))}")
    encoded = _encode_fields(dict(changes), CAMPAIGN_JSON_FIELDS)
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sales_campaigns WHERE campaign_id=?", (campaign_id,)).fetchone():
            raise LookupError("campaign not found")
        if encoded:
            assignments = ",".join(f"{key}=?" for key in encoded)
            conn.execute(
                f"UPDATE sales_campaigns SET {assignments},updated_at=datetime('now') WHERE campaign_id=?",
                (*encoded.values(), campaign_id),
            )
            _event(conn, "campaign", campaign_id, "campaign_updated", {"fields": sorted(changes)})
            conn.commit()
        return get_campaign(campaign_id, db_path) or {}
    finally:
        conn.close()


def create_website_audit(data: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    payload = _encode_fields(dict(data), AUDIT_JSON_FIELDS)
    audit_id = payload.pop("audit_id", None) or _id("audit")
    payload["audit_id"] = audit_id
    for field in ("viewport_present", "https_enabled"):
        if field in payload:
            payload[field] = int(bool(payload[field]))
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sales_accounts WHERE account_id=?", (payload["account_id"],)).fetchone():
            raise LookupError("account not found")
        if payload.get("campaign_id") and not conn.execute("SELECT 1 FROM sales_campaigns WHERE campaign_id=?", (payload["campaign_id"],)).fetchone():
            raise LookupError("campaign not found")
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT COALESCE(MAX(version),0)+1 FROM website_audits WHERE account_id=?", (payload["account_id"],)).fetchone()
        payload["version"] = int(row[0])
        _insert(conn, "website_audits", payload)
        _event(conn, "account", payload["account_id"], "website_audit_created", {
            "audit_id": audit_id,
            "version": payload["version"],
            "quality_gate_status": payload.get("quality_gate_status", "review"),
        })
        conn.commit()
        return get_website_audit(audit_id, db_path) or {}
    finally:
        conn.close()


def _decode_audit(row) -> dict | None:
    data = _decode_row(row, AUDIT_JSON_FIELDS)
    if data is not None:
        data["viewport_present"] = bool(data.get("viewport_present"))
        data["https_enabled"] = bool(data.get("https_enabled"))
    return data


def get_website_audit(audit_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_audit(conn.execute("SELECT * FROM website_audits WHERE audit_id=?", (audit_id,)).fetchone())
    finally:
        conn.close()


def list_website_audits(account_id: str = "", campaign_id: str = "", limit: int = 200, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        clauses, params = [], []
        if account_id:
            clauses.append("account_id=?")
            params.append(account_id)
        if campaign_id:
            clauses.append("campaign_id=?")
            params.append(campaign_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        rows = conn.execute(
            f"SELECT * FROM website_audits {where} ORDER BY created_at DESC,version DESC LIMIT ?",
            params,
        ).fetchall()
        return [_decode_audit(row) or {} for row in rows]
    finally:
        conn.close()


def create_intent_import(
    batch: dict,
    records: list[dict],
    *,
    rejected_count: int = 0,
    batch_warnings: list[str] | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> dict:
    _ensure(db_path)
    import_batch_id = batch.get("import_batch_id") or _id("import")
    batch_payload = _encode_fields({
        "import_batch_id": import_batch_id,
        "source_name": batch.get("source_name") or "user_import",
        "original_filename": batch.get("original_filename") or "",
        "input_format": batch.get("input_format") or "records",
        "input_count": int(batch.get("input_count") or len(records) + rejected_count),
        "accepted_count": 0,
        "duplicate_count": 0,
        "rejected_count": int(rejected_count),
        "status": "processing",
        "field_mapping": batch.get("field_mapping") or {},
        "warnings": batch_warnings or [],
    }, IMPORT_BATCH_JSON_FIELDS)
    accepted = 0
    duplicates = 0
    imported_ids: list[str] = []
    conn = _open(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        _insert(conn, "sales_import_batches", batch_payload)
        for record in records:
            existing = conn.execute(
                "SELECT intent_id FROM sales_source_intents WHERE fingerprint=?",
                (record["fingerprint"],),
            ).fetchone()
            if existing:
                duplicates += 1
                continue
            payload = _encode_fields(dict(record), SOURCE_INTENT_JSON_FIELDS)
            intent_id = payload.pop("intent_id", None) or _id("intent")
            payload["intent_id"] = intent_id
            payload["import_batch_id"] = import_batch_id
            _insert(conn, "sales_source_intents", payload)
            _event(conn, "source_intent", intent_id, "source_intent_imported", {
                "import_batch_id": import_batch_id,
                "source_name": record.get("source_name", ""),
                "primary_offer": record.get("primary_offer", "unknown"),
            })
            imported_ids.append(intent_id)
            accepted += 1
        conn.execute(
            """UPDATE sales_import_batches
               SET accepted_count=?,duplicate_count=?,status='completed',completed_at=?
               WHERE import_batch_id=?""",
            (accepted, duplicates, _now(), import_batch_id),
        )
        _event(conn, "import_batch", import_batch_id, "intent_import_completed", {
            "accepted_count": accepted,
            "duplicate_count": duplicates,
            "rejected_count": rejected_count,
        })
        conn.commit()
    finally:
        conn.close()
    return {
        "batch": get_import_batch(import_batch_id, db_path) or {},
        "imported_intent_ids": imported_ids,
    }


def get_import_batch(import_batch_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(
            conn.execute("SELECT * FROM sales_import_batches WHERE import_batch_id=?", (import_batch_id,)).fetchone(),
            IMPORT_BATCH_JSON_FIELDS,
        )
    finally:
        conn.close()


def list_import_batches(limit: int = 100, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM sales_import_batches ORDER BY created_at DESC LIMIT ?",
            (max(1, min(int(limit), 500)),),
        ).fetchall()
        return [_decode_row(row, IMPORT_BATCH_JSON_FIELDS) or {} for row in rows]
    finally:
        conn.close()


def get_source_intent(intent_id: str, db_path: str = DEFAULT_DB_PATH) -> dict | None:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        return _decode_row(
            conn.execute("SELECT * FROM sales_source_intents WHERE intent_id=?", (intent_id,)).fetchone(),
            SOURCE_INTENT_JSON_FIELDS,
        )
    finally:
        conn.close()


def list_source_intents(
    *,
    review_status: str = "",
    primary_offer: str = "",
    limit: int = 500,
    db_path: str = DEFAULT_DB_PATH,
) -> list[dict]:
    _ensure(db_path)
    clauses: list[str] = []
    params: list[object] = []
    if review_status:
        clauses.append("review_status=?")
        params.append(review_status)
    if primary_offer:
        clauses.append("primary_offer=?")
        params.append(primary_offer)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(int(limit), 1000)))
    conn = _open(db_path)
    try:
        rows = conn.execute(
            f"SELECT * FROM sales_source_intents {where} ORDER BY created_at DESC LIMIT ?",
            params,
        ).fetchall()
        return [_decode_row(row, SOURCE_INTENT_JSON_FIELDS) or {} for row in rows]
    finally:
        conn.close()


def update_source_intent(intent_id: str, changes: dict, db_path: str = DEFAULT_DB_PATH) -> dict:
    _ensure(db_path)
    invalid = set(changes) - SOURCE_INTENT_UPDATE_FIELDS
    if invalid:
        raise ValueError(f"unsupported source-intent fields: {', '.join(sorted(invalid))}")
    payload = dict(changes)
    if payload.get("company_domain"):
        payload["company_domain"] = normalize_domain(payload["company_domain"])
    if payload.get("website_url") and not payload.get("company_domain"):
        payload["company_domain"] = normalize_domain(payload["website_url"])
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sales_source_intents WHERE intent_id=?", (intent_id,)).fetchone():
            raise LookupError("source intent not found")
        _update(conn, "sales_source_intents", "intent_id", intent_id, payload)
        _event(conn, "source_intent", intent_id, "source_intent_updated", {"fields": sorted(changes)})
        conn.commit()
        return get_source_intent(intent_id, db_path) or {}
    finally:
        conn.close()


def mark_source_intent_promoted(
    intent_id: str,
    account_id: str,
    opportunity_id: str,
    db_path: str = DEFAULT_DB_PATH,
) -> dict:
    _ensure(db_path)
    conn = _open(db_path)
    try:
        if not conn.execute("SELECT 1 FROM sales_source_intents WHERE intent_id=?", (intent_id,)).fetchone():
            raise LookupError("source intent not found")
        conn.execute(
            """UPDATE sales_source_intents
               SET review_status='promoted',account_id=?,opportunity_id=?,updated_at=datetime('now')
               WHERE intent_id=?""",
            (account_id, opportunity_id, intent_id),
        )
        _event(conn, "source_intent", intent_id, "source_intent_promoted", {
            "account_id": account_id,
            "opportunity_id": opportunity_id,
        })
        conn.commit()
        return get_source_intent(intent_id, db_path) or {}
    finally:
        conn.close()
