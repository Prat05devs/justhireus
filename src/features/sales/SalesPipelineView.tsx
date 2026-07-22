import { useMemo, useState, type FormEvent } from "react";
import { createSalesAccount, createSalesOpportunity, updateOpportunityStage } from "../../api/sales";
import Icon from "../../shared/components/Icon";
import { openExternal } from "../../shared/lib/runtime";
import type { ApiFetch, OpportunityStage, SalesAccount, SalesOpportunity } from "../../types";
import { OpportunityWorkspace } from "./OpportunityWorkspace";

const stages: OpportunityStage[] = [
  "discovered", "enriched", "audited", "qualified", "drafted", "approved", "contacted",
  "replied", "meeting_booked", "proposal_sent", "negotiation", "won", "lost", "nurture",
  "disqualified", "do_not_contact",
];

function stageLabel(stage: string) {
  return stage.replace(/_/g, " ").replace(/\b\w/g, (letter: string) => letter.toUpperCase());
}

function money(value: number, currency = "USD") {
  return new Intl.NumberFormat("en-US", { style: "currency", currency, maximumFractionDigits: 0 }).format(value || 0);
}

export function SalesPipelineView({
  api,
  accounts,
  opportunities,
  loading,
  error,
  refresh,
}: {
  api: ApiFetch;
  accounts: SalesAccount[];
  opportunities: SalesOpportunity[];
  loading: boolean;
  error: string | null;
  refresh: () => void;
}) {
  const [search, setSearch] = useState("");
  const [stage, setStage] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [saving, setSaving] = useState(false);
  const [actionError, setActionError] = useState("");
  const [selectedOpportunityId, setSelectedOpportunityId] = useState<string | null>(null);
  const accountById = useMemo(() => new Map(accounts.map(account => [account.account_id, account])), [accounts]);
  const selectedOpportunity = opportunities.find(opportunity => opportunity.opportunity_id === selectedOpportunityId) || null;
  const filtered = useMemo(() => opportunities.filter(opportunity => {
    const account = accountById.get(opportunity.account_id);
    const haystack = `${opportunity.name} ${opportunity.service_line} ${account?.name || ""} ${account?.country || ""}`.toLowerCase();
    return (!search || haystack.includes(search.toLowerCase())) && (!stage || opportunity.stage === stage);
  }), [opportunities, accountById, search, stage]);

  const createProspect = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setActionError("");
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    try {
      const account = await createSalesAccount(api, {
        name: form.get("company"),
        website_url: form.get("website"),
        country: form.get("country"),
        industry: form.get("industry"),
        source_refs: [{ source: "manual", url: form.get("website") }],
        data_confidence: 80,
      });
      await createSalesOpportunity(api, {
        account_id: account.account_id,
        playbook_id: "website_modernization",
        name: `${form.get("company")} opportunity`,
        service_line: form.get("service_line"),
        estimated_value: Number(form.get("estimated_value") || 0),
        currency: form.get("currency") || "USD",
        next_action: "Research the account and capture a concrete buying signal",
      });
      formElement.reset();
      setShowCreate(false);
      refresh();
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Could not create prospect");
    } finally {
      setSaving(false);
    }
  };

  const changeStage = async (opportunity: SalesOpportunity, nextStage: OpportunityStage) => {
    let reason = "";
    if (["lost", "disqualified", "do_not_contact"].includes(nextStage)) {
      reason = window.prompt(`Reason for ${stageLabel(nextStage)}:`) || "";
      if (!reason) return;
    }
    setActionError("");
    try {
      await updateOpportunityStage(api, opportunity.opportunity_id, nextStage, reason);
      refresh();
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : "Could not update stage");
    }
  };

  return (
    <div className="sales-page sales-pipeline-page">
      <div className="sales-toolbar">
        <div className="sales-search"><Icon name="search" size={14} /><input value={search} onChange={event => setSearch(event.target.value)} placeholder="Search company, country, or service" /></div>
        <select value={stage} onChange={event => setStage(event.target.value)}>
          <option value="">All stages</option>
          {stages.map(item => <option key={item} value={item}>{stageLabel(item)}</option>)}
        </select>
        <span className="pill">{filtered.length} opportunities</span>
        <div className="grow" />
        <button className="btn btn-accent" onClick={() => setShowCreate(value => !value)}><Icon name={showCreate ? "x" : "plus"} size={13} /> {showCreate ? "Close" : "Add prospect"}</button>
      </div>

      {(error || actionError) && <div className="sales-notice error"><Icon name="alert-circle" size={14} /> {actionError || error}</div>}

      {showCreate && (
        <form className="sales-create-form" onSubmit={createProspect}>
          <div className="sales-form-heading"><div><div className="eyebrow">Manual intake</div><h3>Add an international prospect</h3></div><span>Use this for a company you already researched outside the Lead Inbox.</span></div>
          <label>Company<input name="company" required placeholder="Acme Inc." /></label>
          <label>Website<input name="website" type="url" required placeholder="https://acme.com" /></label>
          <label>Country<input name="country" required placeholder="United States" /></label>
          <label>Industry<input name="industry" placeholder="B2B SaaS" /></label>
          <label>Service opportunity<input name="service_line" placeholder="Product engineering" /></label>
          <label>Estimated value<input name="estimated_value" type="number" min="0" placeholder="25000" /></label>
          <label>Currency<select name="currency" defaultValue="USD"><option>USD</option><option>GBP</option><option>EUR</option><option>CAD</option><option>AUD</option></select></label>
          <button className="btn btn-accent" disabled={saving}>{saving ? "Creating..." : "Create opportunity"}</button>
        </form>
      )}

      <div className="sales-pipeline-content scroll">
        {loading ? (
          <div className="sales-empty"><div className="spinner" /><p>Loading local sales pipeline...</p></div>
        ) : filtered.length === 0 ? (
          <div className="sales-empty"><Icon name="brief" size={20} /><h3>No opportunities match</h3><p>Add a prospect or clear the filters.</p></div>
        ) : (
          <div className="sales-opportunity-grid">
            {filtered.map(opportunity => {
              const account = accountById.get(opportunity.account_id);
              return (
                <article className="sales-opportunity-card" key={opportunity.opportunity_id}>
                  <div className="sales-opportunity-top">
                    <div><div className="eyebrow">{account?.country || "Market not set"}</div><h3>{account?.name || opportunity.name}</h3><p>{account?.industry || opportunity.service_line || "Unclassified opportunity"}</p></div>
                    <div className={`sales-score score-${opportunity.total_score >= 70 ? "high" : opportunity.total_score >= 55 ? "mid" : "low"}`}>{opportunity.total_score}</div>
                  </div>
                  <div className="sales-score-breakdown">
                    <span>Fit <b>{opportunity.fit_score}/35</b></span>
                    <span>Need <b>{opportunity.need_score}/35</b></span>
                    <span>Timing <b>{opportunity.timing_score}/20</b></span>
                    <span>Reach <b>{opportunity.reachability_score}/10</b></span>
                  </div>
                  <div className="sales-opportunity-meta">
                    <span><Icon name="brief" size={12} /> {opportunity.service_line || opportunity.playbook_id.replace(/_/g, " ")}</span>
                    <span><Icon name="trending" size={12} /> {money(opportunity.estimated_value, opportunity.currency)}</span>
                  </div>
                  <div className="sales-next-action"><small>Next action</small><p data-pretext>{opportunity.next_action || "Research and qualify this account"}</p></div>
                  <div className="sales-card-actions">
                    <select value={opportunity.stage} onChange={event => changeStage(opportunity, event.target.value as OpportunityStage)} aria-label="Opportunity stage">
                      {stages.map(item => <option key={item} value={item}>{stageLabel(item)}</option>)}
                    </select>
                    <button className="btn sales-manage-btn" onClick={() => setSelectedOpportunityId(opportunity.opportunity_id)}>Manage</button>
                    {account?.website_url && <button className="btn btn-icon" onClick={() => openExternal(account.website_url)} title="Open company website"><Icon name="external" size={13} /></button>}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
      {selectedOpportunity && <OpportunityWorkspace api={api} account={accountById.get(selectedOpportunity.account_id)} opportunity={selectedOpportunity} onClose={() => setSelectedOpportunityId(null)} refresh={refresh} />}
    </div>
  );
}
