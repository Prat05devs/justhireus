import { useMemo, useState } from "react";
import Icon from "../../shared/components/Icon";
import type { CaseStudy, SalesAccount, SalesEvent, SalesOpportunity } from "../../types";

function words(value: string) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (letter: string) => letter.toUpperCase());
}

function timestamp(value: string) {
  const normalized = value && !/[tz]$/i.test(value) ? `${value.replace(" ", "T")}Z` : value;
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) return value || "Time unavailable";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function eventDescription(event: SalesEvent) {
  const data = event.data || {};
  if (event.event_type === "opportunity_stage_changed") {
    const transition = `${words(String(data.from || "unknown"))} → ${words(String(data.to || "unknown"))}`;
    return data.reason ? `${transition} · ${String(data.reason)}` : transition;
  }
  if (event.event_type === "opportunity_updated" || event.event_type === "account_updated") {
    const fields = Array.isArray(data.fields) ? data.fields.map(value => words(String(value))).join(", ") : "record details";
    return `Updated ${fields}`;
  }
  if (event.event_type === "interaction_created") {
    return `${words(String(data.direction || "interaction"))} activity recorded`;
  }
  if (event.event_type === "signal_created") {
    return `${words(String(data.signal_type || "buying signal"))} captured`;
  }
  if (event.event_type === "suppression_created") {
    return String(data.reason || "Do-not-contact rule recorded");
  }
  return `${words(event.entity_type)} record changed`;
}

export function SalesActivityView({
  activity,
  accounts,
  opportunities,
  caseStudies,
  loading,
  error,
}: {
  activity: SalesEvent[];
  accounts: SalesAccount[];
  opportunities: SalesOpportunity[];
  caseStudies: CaseStudy[];
  loading: boolean;
  error: string | null;
}) {
  const [entityType, setEntityType] = useState("");
  const accountById = useMemo(() => new Map(accounts.map(account => [account.account_id, account])), [accounts]);
  const opportunityById = useMemo(() => new Map(opportunities.map(opportunity => [opportunity.opportunity_id, opportunity])), [opportunities]);
  const caseById = useMemo(() => new Map(caseStudies.map(item => [item.case_study_id, item])), [caseStudies]);
  const filtered = entityType ? activity.filter(event => event.entity_type === entityType) : activity;

  const entityName = (event: SalesEvent) => {
    if (event.entity_type === "account") return accountById.get(event.entity_id)?.name || "Prospect account";
    if (event.entity_type === "opportunity") {
      const opportunity = opportunityById.get(event.entity_id);
      return accountById.get(opportunity?.account_id || "")?.name || opportunity?.name || "Sales opportunity";
    }
    if (event.entity_type === "case_study") return caseById.get(event.entity_id)?.title || "Case study";
    if (event.entity_type === "agency_profile") return "Agency profile";
    if (event.entity_type === "contact") return "Prospect contact";
    if (event.entity_type === "suppression") return "Do-not-contact register";
    return words(event.entity_type);
  };

  return (
    <div className="sales-page sales-activity-page scroll">
      <section className="sales-panel sales-activity-shell">
        <div className="sales-panel-head">
          <div>
            <div className="eyebrow">Sales history</div>
            <h2>Everything that changed</h2>
            <p>A local, chronological audit trail of accounts, opportunities, proof, and outreach safeguards.</p>
          </div>
          <select value={entityType} onChange={event => setEntityType(event.target.value)} aria-label="Filter activity type">
            <option value="">All activity</option>
            <option value="opportunity">Opportunities</option>
            <option value="account">Accounts</option>
            <option value="contact">Contacts</option>
            <option value="case_study">Case studies</option>
            <option value="agency_profile">Agency profile</option>
            <option value="suppression">Do not contact</option>
          </select>
        </div>

        {error && <div className="sales-notice error"><Icon name="alert-circle" size={14} /> {error}</div>}
        {loading ? (
          <div className="sales-empty"><div className="spinner" /><p>Loading sales history...</p></div>
        ) : filtered.length === 0 ? (
          <div className="sales-empty"><Icon name="pulse" size={20} /><h3>No activity yet</h3><p>Changes appear here as you add prospects and advance opportunities.</p></div>
        ) : (
          <div className="sales-activity-list">
            {filtered.map(event => (
              <article className="sales-activity-row" key={event.event_id}>
                <div className={`sales-activity-icon entity-${event.entity_type}`}><Icon name={event.entity_type === "opportunity" ? "trending" : event.entity_type === "account" ? "brief" : event.entity_type === "suppression" ? "alert-circle" : "pulse"} size={14} /></div>
                <div className="sales-activity-copy">
                  <div className="row gap-2"><b>{entityName(event)}</b><span className="pill">{words(event.event_type)}</span></div>
                  <p>{eventDescription(event)}</p>
                  <small>{timestamp(event.created_at)}</small>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
