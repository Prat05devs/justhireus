import { useEffect, useMemo, useState, type FormEvent } from "react";
import { createSalesAccount, createSalesCampaign, createSalesOpportunity, discoverCampaignClients, getGooglePlacesStatus, runWebsiteAudit, saveGooglePlacesKey, updateSalesCampaign } from "../../api/sales";
import Icon from "../../shared/components/Icon";
import { openExternal } from "../../shared/lib/runtime";
import type { AgencyProfile, ApiFetch, CampaignDiscoveryResult, GooglePlaceCandidate, SalesAccount, SalesCampaign, WebsiteAudit } from "../../types";

const split = (value: FormDataEntryValue | null) => String(value || "").split(",").map(item => item.trim()).filter(Boolean);
const title = (value: string) => value.replace(/_/g, " ").replace(/\b\w/g, (letter: string) => letter.toUpperCase());

function checkedAt(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
}

export function SalesCampaignsView({ api, profile, accounts, campaigns, audits, loading, error, refresh }: { api: ApiFetch; profile: AgencyProfile | null; accounts: SalesAccount[]; campaigns: SalesCampaign[]; audits: WebsiteAudit[]; loading: boolean; error: string | null; refresh: () => void }) {
  const [tab, setTab] = useState<"discovery" | "campaigns" | "audits">("discovery");
  const [showCreate, setShowCreate] = useState(false);
  const [busy, setBusy] = useState(false);
  const [auditingId, setAuditingId] = useState("");
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState("");
  const [auditAccountId, setAuditAccountId] = useState("");
  const [auditCampaignId, setAuditCampaignId] = useState("");
  const [placesConfigured, setPlacesConfigured] = useState<boolean | null>(null);
  const [placesKey, setPlacesKey] = useState("");
  const [showKeySetup, setShowKeySetup] = useState(false);
  const [discovery, setDiscovery] = useState<CampaignDiscoveryResult | null>(null);
  const [discovering, setDiscovering] = useState(false);
  const [promotingId, setPromotingId] = useState("");
  const [promotedIds, setPromotedIds] = useState<Set<string>>(() => new Set());
  const accountById = useMemo(() => new Map(accounts.map(account => [account.account_id, account])), [accounts]);
  const campaignById = useMemo(() => new Map(campaigns.map(campaign => [campaign.campaign_id, campaign])), [campaigns]);

  useEffect(() => {
    getGooglePlacesStatus(api)
      .then(status => setPlacesConfigured(status.configured))
      .catch(() => setPlacesConfigured(false));
  }, [api]);

  const configurePlaces = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true); setActionError("");
    try {
      const status = await saveGooglePlacesKey(api, placesKey.trim());
      setPlacesConfigured(status.configured); setPlacesKey(""); setShowKeySetup(false);
      setNotice("Google Places key saved locally. Billing and Places API (New) must be enabled in the Google project.");
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Could not save Google Places key");
    } finally { setBusy(false); }
  };

  const discover = async (campaign: SalesCampaign) => {
    if (!placesConfigured) { setShowKeySetup(true); setActionError("Configure a Google Places API key before discovery."); return; }
    setDiscovering(true); setActionError(""); setNotice(""); setTab("discovery");
    try {
      const result = await discoverCampaignClients(api, campaign.campaign_id, 30);
      setDiscovery(result);
      setNotice(`${result.results.length} transient results found. Review and add relevant companies to Client Pipeline.`);
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Client discovery failed");
    } finally { setDiscovering(false); }
  };

  const quickDiscover = async () => {
    if (!profile) { setActionError("Complete the one-time Agency Profile before running discovery."); return; }
    if (!placesConfigured) { setShowKeySetup(true); setActionError("Add your Google Places API key once to enable company discovery."); return; }
    setDiscovering(true); setActionError(""); setNotice("");
    try {
      let campaign = campaigns.find(item => item.discovery_provider === "google_places" && item.status !== "completed");
      if (!campaign) {
        campaign = await createSalesCampaign(api, {
          name: "Broad international client discovery",
          status: "active",
          countries: profile.preferred_markets.length ? profile.preferred_markets : ["United States", "United Kingdom", "Canada"],
          regions: [], industries: [], employee_ranges: [], currencies: profile.currencies.length ? profile.currencies : ["USD"],
          minimum_project_value: 0, language: "en", discovery_provider: "google_places", search_queries: [],
          allowed_contact_types: ["corporate"], compliance_policy: "manual_review",
        });
        refresh();
      }
      const result = await discoverCampaignClients(api, campaign.campaign_id, 30);
      setDiscovery(result); setTab("discovery");
      setNotice(`${result.results.length} companies found across all sizes. Nothing has been added until you review it.`);
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Client discovery failed");
    } finally { setDiscovering(false); }
  };

  const promoteCandidate = async (candidate: GooglePlaceCandidate) => {
    if (!candidate.website_url) { setActionError("This result has no company website to verify or audit."); return; }
    setPromotingId(candidate.place_id); setActionError(""); setNotice("");
    try {
      const campaign = campaignById.get(discovery?.campaign_id || "");
      const account = await createSalesAccount(api, {
        name: candidate.name || new URL(candidate.website_url).hostname,
        website_url: candidate.website_url,
        country: campaign?.countries[0] || "",
        industry: title(candidate.primary_type || ""),
        source_refs: [{ source: "google_places_place_id", record_id: candidate.place_id, observed_at: new Date().toISOString() }],
        data_confidence: 65,
      });
      if (!account.deduplicated) {
        await createSalesOpportunity(api, {
          account_id: account.account_id, playbook_id: "website_modernization",
          name: `${candidate.name || "Company"} development opportunity`, service_line: "Website and software modernization",
          trigger_summary: "Selected by the user from an international company discovery result for website research.",
          next_action: "Review the website audit and identify a specific, evidenced development opportunity",
        });
      }
      const audit = await runWebsiteAudit(api, account.account_id, discovery?.campaign_id || "");
      setPromotedIds(current => new Set(current).add(candidate.place_id));
      setNotice(account.deduplicated ? `${candidate.name} was already in Client Pipeline; audit v${audit.version} was added.` : `${candidate.name} was added to Client Pipeline and audited.`);
      refresh();
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Could not add company to pipeline");
    } finally { setPromotingId(""); }
  };

  const createCampaign = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    setBusy(true); setActionError(""); setNotice("");
    try {
      await createSalesCampaign(api, {
        name: data.get("name"),
        countries: split(data.get("countries")), regions: split(data.get("regions")), industries: split(data.get("industries")),
        employee_ranges: split(data.get("employee_ranges")), currencies: split(data.get("currencies")),
        minimum_project_value: Number(data.get("minimum_project_value") || 0), language: data.get("language"),
        discovery_provider: data.get("discovery_provider"), search_queries: split(data.get("search_queries")),
        allowed_contact_types: data.getAll("allowed_contact_types"), compliance_policy: data.get("compliance_policy"),
      });
      formElement.reset(); setShowCreate(false); setNotice("Campaign configuration saved."); refresh();
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Could not create campaign");
    } finally { setBusy(false); }
  };

  const changeCampaignStatus = async (campaign: SalesCampaign, status: SalesCampaign["status"]) => {
    setActionError(""); setNotice("");
    try {
      await updateSalesCampaign(api, campaign.campaign_id, { status });
      setNotice(`${campaign.name} is now ${status}.`); refresh();
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Could not update campaign");
    }
  };

  const runAudit = async () => {
    if (!auditAccountId) return;
    setAuditingId(auditAccountId); setActionError(""); setNotice("");
    try {
      const audit = await runWebsiteAudit(api, auditAccountId, auditCampaignId);
      setNotice(audit.status === "completed" ? `Website audit v${audit.version} completed.` : audit.error || "Audit could not complete.");
      refresh(); setTab("audits");
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Could not run website audit");
    } finally { setAuditingId(""); }
  };

  return (
    <div className="sales-page campaign-page scroll">
      <section className="campaign-hero">
        <div><div className="eyebrow">Bounded international discovery</div><h1>Find relevant companies, then capture <span className="italic-serif">real evidence.</span></h1><p data-pretext>Search across company sizes using your agency profile. Results stay in a temporary review queue until you verify a company and add it to the Client Pipeline.</p><div className="row gap-2 campaign-hero-actions"><button className="btn btn-accent" onClick={quickDiscover} disabled={discovering}>{discovering ? "Searching companies..." : "Find relevant clients"}<Icon name="search" size={13} /></button><button className="btn" onClick={() => { setTab("campaigns"); setShowCreate(true); }}>Advanced targeting</button></div></div>
        <div className="campaign-hero-stats"><span><b>{campaigns.filter(item => item.status === "active").length}</b> active campaigns</span><span><b>{audits.length}</b> stored audits</span><span><b>{audits.filter(item => item.quality_gate_status === "accepted").length}</b> opportunity signals</span></div>
      </section>

      <div className="campaign-tabs"><button className={tab === "discovery" ? "active" : ""} onClick={() => setTab("discovery")}>Discovery results {discovery && <span>{discovery.results.length}</span>}</button><button className={tab === "campaigns" ? "active" : ""} onClick={() => setTab("campaigns")}>Advanced campaigns</button><button className={tab === "audits" ? "active" : ""} onClick={() => setTab("audits")}>Website audits</button></div>
      {(error || actionError) && <div className="sales-notice error"><Icon name="alert-circle" size={14} />{actionError || error}</div>}
      {notice && <div className="sales-notice"><Icon name="check" size={14} />{notice}</div>}

      {showKeySetup && <form className="sales-panel places-key-setup" onSubmit={configurePlaces}><div><div className="eyebrow">One-time provider setup</div><h3>Connect Google Places API (New)</h3><p>The key is stored only in your local database and never returned to the browser after saving. Enable billing and Places API (New) in the Google Cloud project.</p></div><label>API key<input type="password" required autoComplete="off" value={placesKey} onChange={event => setPlacesKey(event.target.value)} placeholder="Paste Google Places API key" /></label><button className="btn btn-accent" disabled={busy}>Save locally</button><button type="button" className="btn btn-ghost" onClick={() => setShowKeySetup(false)}>Cancel</button></form>}

      {tab === "discovery" && <section className="discovery-results-section">
        <div className="discovery-results-head"><div><div className="eyebrow">Transient review queue</div><h2>Companies found for development outreach</h2><p>These search results are not saved. Open the company website to verify relevance, then use <b>Add &amp; audit</b> to move it into Client Pipeline.</p></div><div className="google-attribution">Powered by <b>Google</b></div></div>
        {discovering ? <div className="sales-panel sales-empty"><div className="spinner" /><h3>Searching international companies</h3><p>Running a bounded set of business-category searches across your preferred markets.</p></div> : !discovery ? <div className="sales-panel sales-empty"><Icon name="search" size={22} /><h3>No search has run yet</h3><p>Click “Find relevant clients” to search the markets already saved in your Agency Profile.</p>{placesConfigured === false && <button className="btn" onClick={() => setShowKeySetup(true)}>Connect Google Places</button>}</div> : <>
          <div className="discovery-storage-notice"><Icon name="alert-circle" size={13} />{discovery.storage_notice}</div>
          {discovery.errors.length > 0 && <div className="sales-notice error">Some searches could not complete: {discovery.errors.join(" · ")}</div>}
          <div className="discovery-result-grid">{discovery.results.map(candidate => <article className="discovery-result-card" key={candidate.place_id}>
            <div className="discovery-result-top"><span className="pill">{title(candidate.primary_type || "business")}</span><span className="mono">{candidate.business_status ? title(candidate.business_status) : "Status unknown"}</span></div>
            <h3>{candidate.name || "Unnamed company"}</h3><p>{candidate.formatted_address || "Address unavailable"}</p>
            <div className="discovery-query"><Icon name="search" size={11} />Found for “{candidate.query}”</div>
            {candidate.attributions.map(item => <small key={`${item.provider}-${item.uri}`}>{item.uri ? <button onClick={() => openExternal(item.uri)}>{item.provider}</button> : item.provider}</small>)}
            <div className="discovery-result-actions">{candidate.google_maps_url && <button className="btn btn-icon" onClick={() => openExternal(candidate.google_maps_url)} title="View on Google Maps"><Icon name="globe" size={13} /></button>}{candidate.website_url && <button className="btn" onClick={() => openExternal(candidate.website_url)}>Verify website <Icon name="external" size={12} /></button>}<button className="btn btn-accent" disabled={!candidate.website_url || promotingId === candidate.place_id || promotedIds.has(candidate.place_id)} onClick={() => promoteCandidate(candidate)}>{promotingId === candidate.place_id ? "Adding & auditing..." : promotedIds.has(candidate.place_id) ? "Added to pipeline" : "Add & audit"}</button></div>
          </article>)}</div>
          {discovery.results.length === 0 && <div className="sales-panel sales-empty"><h3>No companies returned</h3><p>Try again later or use Advanced Campaigns to add more specific business categories and cities.</p></div>}
        </>}
      </section>}

      {tab === "campaigns" && <>
        <section className="sales-panel campaign-create-panel">
          <div className="sales-panel-head"><div><div className="eyebrow">Optional controls</div><h2>Advanced discovery campaigns</h2><p>You do not need these details for broad discovery. Use them only when you want specific countries, cities, industries, or queries.</p></div><button className="btn btn-accent" onClick={() => setShowCreate(value => !value)}><Icon name={showCreate ? "x" : "plus"} size={13} />{showCreate ? "Close" : "New campaign"}</button></div>
          {showCreate && <form className="campaign-form" onSubmit={createCampaign}>
            <label>Campaign name<input required name="name" placeholder="US hospitality website modernization" /></label>
            <label>Countries<input required name="countries" defaultValue="United States" /></label>
            <label>Regions or cities<input name="regions" placeholder="Texas, Florida, California" /></label>
            <label>Industries<input name="industries" placeholder="Leave empty for broad categories" /></label>
            <label>Company sizes<input name="employee_ranges" placeholder="11-50, 51-200" /></label>
            <label>Minimum project value<input name="minimum_project_value" type="number" min="0" defaultValue="15000" /></label>
            <label>Currencies<input name="currencies" defaultValue="USD" /></label><label>Language<input name="language" defaultValue="en" /></label>
            <label>Discovery source<select name="discovery_provider" defaultValue="google_places"><option value="google_places">Google Places</option><option value="manual">Manual intake only</option></select></label>
            <label>Compliance policy<select name="compliance_policy" defaultValue="manual_review"><option value="manual_review">Manual review</option><option value="legitimate_interest">Legitimate-interest review</option><option value="consent_required">Consent required</option></select></label>
            <label className="wide">Search queries <small>comma separated</small><input name="search_queries" placeholder="boutique hotels Austin, accounting firms Miami" /></label>
            <fieldset className="wide"><legend>Allowed business contact types</legend><label><input type="checkbox" name="allowed_contact_types" value="corporate" defaultChecked /> Corporate</label><label><input type="checkbox" name="allowed_contact_types" value="sole_trader" /> Sole trader</label><label><input type="checkbox" name="allowed_contact_types" value="partnership" /> Partnership</label></fieldset>
            <button className="btn btn-accent" disabled={busy}>{busy ? "Saving..." : "Save campaign"}</button>
          </form>}
        </section>
        <div className="campaign-grid">{loading ? <div className="sales-empty"><div className="spinner" /></div> : campaigns.length === 0 ? <div className="sales-panel sales-empty"><Icon name="globe" size={20} /><h3>No campaigns yet</h3><p>Create a narrow international campaign to prepare discovery.</p></div> : campaigns.map(campaign => <article className="campaign-card" key={campaign.campaign_id}>
          <div className="campaign-card-top"><span className={`sales-stage stage-${campaign.status}`}>{title(campaign.status)}</span><span className="mono">{campaign.discovery_provider.replace(/_/g, " ")}</span></div>
          <h3>{campaign.name}</h3><p>{campaign.countries.join(", ")}</p>
          <div className="campaign-tags">{campaign.industries.map(item => <span className="pill" key={item}>{item}</span>)}{campaign.regions.slice(0, 2).map(item => <span className="pill" key={item}>{item}</span>)}</div>
          <dl><div><dt>Minimum value</dt><dd>${campaign.minimum_project_value.toLocaleString()}</dd></div><div><dt>Policy</dt><dd>{title(campaign.compliance_policy)}</dd></div><div><dt>Queries</dt><dd>{campaign.search_queries.length}</dd></div></dl>
          <div className="campaign-card-actions"><select value={campaign.status} onChange={event => changeCampaignStatus(campaign, event.target.value as SalesCampaign["status"])}><option value="draft">Draft</option><option value="active">Active</option><option value="paused">Paused</option><option value="completed">Completed</option></select>{campaign.discovery_provider === "google_places" ? <button className="btn" onClick={() => discover(campaign)}>Search now <Icon name="search" size={12} /></button> : <button className="btn" onClick={() => { setAuditCampaignId(campaign.campaign_id); setTab("audits"); }}>Audit accounts <Icon name="arrow-right" size={12} /></button>}</div>
        </article>)}</div>
      </>}

      {tab === "audits" && <>
        <section className="sales-panel audit-runner"><div><div className="eyebrow">Safe inspection + mobile Lighthouse</div><h2>Run a versioned website audit</h2><p>The local auditor accepts public HTTP(S) websites only and captures bounded HTML evidence. Google PageSpeed then adds mobile Lighthouse performance, accessibility, best-practice, and SEO scores when available; normal use requires no additional key.</p></div><select value={auditAccountId} onChange={event => setAuditAccountId(event.target.value)}><option value="">Select an account</option>{accounts.map(account => <option key={account.account_id} value={account.account_id}>{account.name} · {account.country || account.canonical_domain}</option>)}</select><select value={auditCampaignId} onChange={event => setAuditCampaignId(event.target.value)}><option value="">No campaign</option>{campaigns.map(campaign => <option key={campaign.campaign_id} value={campaign.campaign_id}>{campaign.name}</option>)}</select><button className="btn btn-accent" disabled={!auditAccountId || Boolean(auditingId)} onClick={runAudit}>{auditingId ? "Running HTML + Lighthouse..." : "Run audit"}</button></section>
        <div className="audit-list">{loading ? <div className="sales-empty"><div className="spinner" /></div> : audits.length === 0 ? <div className="sales-panel sales-empty"><Icon name="search" size={20} /><h3>No audits yet</h3><p>Select an existing prospect account and run its first audit.</p></div> : audits.map(audit => {
          const account = accountById.get(audit.account_id); const campaign = campaignById.get(audit.campaign_id || ""); const pageSpeed = audit.evidence.pagespeed;
          return <article className="audit-card" key={audit.audit_id}>
            <header><div><div className="row gap-2"><span className={`audit-gate gate-${audit.quality_gate_status}`}>{title(audit.quality_gate_status)}</span><span className="mono">Audit v{audit.version}</span></div><h3>{account?.name || "Prospect website"}</h3><p>{campaign?.name || "Unassigned audit"} · {checkedAt(audit.checked_at)}</p></div><div className="audit-score"><b>{audit.quality_score}</b><span>site quality</span></div></header>
            {audit.error ? <div className="sales-notice error">{audit.error}</div> : <><div className="audit-metrics"><span>HTTP <b>{audit.http_status}</b></span><span>Response <b>{audit.response_ms}ms</b></span><span>H1 <b>{audit.h1_count}</b></span><span>Forms <b>{audit.form_count}</b></span><span>Images without alt <b>{audit.images_without_alt}</b></span></div>{pageSpeed?.status === "completed" && <div className="pagespeed-scores"><div><small>Mobile Lighthouse</small><b>PageSpeed evidence</b></div>{Object.entries(pageSpeed.scores || {}).map(([category, score]) => <span key={category} className={(score || 0) < 50 ? "poor" : (score || 0) < 85 ? "review" : "good"}><b>{score}</b><small>{title(category)}</small></span>)}</div>}{pageSpeed?.status === "unavailable" && <div className="pagespeed-unavailable"><Icon name="alert-circle" size={12} /> PageSpeed unavailable for this version: {pageSpeed.error}</div>}<div className="audit-signals">{audit.signals.length === 0 ? <p>No observable issues were captured.</p> : audit.signals.map(signal => <div className={`audit-signal severity-${signal.severity}`} key={signal.code}><span>{title(signal.severity)}</span><div><b>{signal.label}</b><p>{signal.evidence}</p></div><button className="btn btn-icon" onClick={() => openExternal(signal.source_url)} title="Open source page"><Icon name="external" size={12} /></button></div>)}</div></>}
            <footer><code title={audit.content_hash}>Evidence hash: {audit.content_hash ? audit.content_hash.slice(0, 14) : "unavailable"}</code>{audit.final_url && <button className="btn btn-ghost" onClick={() => openExternal(audit.final_url)}>Open audited page <Icon name="external" size={12} /></button>}</footer>
          </article>;
        })}</div>
      </>}
    </div>
  );
}
