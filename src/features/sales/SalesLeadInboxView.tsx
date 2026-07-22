import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import {
  importIntentFile,
  importIntentPaste,
  getSAMGovStatus,
  listIntentImportBatches,
  listSourceIntents,
  promoteSourceIntent,
  saveSAMGovKey,
  scanSAMGovOpportunities,
  scanTEDOpportunities,
  scanWordPressJobs,
  updateSourceIntent,
} from "../../api/sales";
import Icon from "../../shared/components/Icon";
import { openExternal } from "../../shared/lib/runtime";
import type { ApiFetch, ImportBatch, SourceIntent, SourceIntentOffer } from "../../types";
import { OfficialSourcePanel } from "./components/OfficialSourcePanel";
import {
  budgetLabel,
  FRESHNESS_LABELS,
  formatDate,
  OFFER_LABELS,
  titleCase,
} from "./leadIntentPresentation";

type FreshnessFilter = "fresh" | "unverified" | "all";

export function SalesLeadInboxView({ api, refreshPipeline }: { api: ApiFetch; refreshPipeline: () => void }) {
  const [intents, setIntents] = useState<SourceIntent[]>([]);
  const [batches, setBatches] = useState<ImportBatch[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [sourceName, setSourceName] = useState("my_data");
  const [pasteText, setPasteText] = useState("");
  const [mode, setMode] = useState<"file" | "paste">("file");
  const [statusFilter, setStatusFilter] = useState("active");
  const [offerFilter, setOfferFilter] = useState<SourceIntentOffer | "all">("all");
  const [freshnessFilter, setFreshnessFilter] = useState<FreshnessFilter>("fresh");
  const [query, setQuery] = useState("");
  const [samConfigured, setSAMConfigured] = useState<boolean | null>(null);
  const [samKey, setSAMKey] = useState("");
  const [showSAMSetup, setShowSAMSetup] = useState(false);
  const [scanningSAM, setScanningSAM] = useState(false);
  const [scanningTED, setScanningTED] = useState(false);
  const [scanningWordPress, setScanningWordPress] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [nextIntents, nextBatches] = await Promise.all([listSourceIntents(api), listIntentImportBatches(api)]);
      setIntents(nextIntents);
      setBatches(nextBatches);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not load the lead inbox");
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    void load();
    getSAMGovStatus(api).then(status => setSAMConfigured(status.configured)).catch(() => setSAMConfigured(false));
  }, [api, load]);

  const filtered = useMemo(() => intents.filter(intent => {
    if (statusFilter === "active" && ["promoted", "rejected"].includes(intent.review_status)) return false;
    if (statusFilter !== "all" && statusFilter !== "active" && intent.review_status !== statusFilter) return false;
    if (offerFilter !== "all" && intent.primary_offer !== offerFilter) return false;
    if (freshnessFilter === "fresh" && !intent.is_actionable) return false;
    if (freshnessFilter === "unverified" && intent.freshness_status !== "date_unverified") return false;
    const haystack = [intent.company_name, intent.poster_company, intent.poster_name, intent.raw_text, intent.source_name].join(" ").toLowerCase();
    return !query.trim() || haystack.includes(query.trim().toLowerCase());
  }), [intents, statusFilter, offerFilter, freshnessFilter, query]);

  const importFile = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const file = fileInput.current?.files?.[0];
    if (!file) { setError("Choose a CSV, JSON, JSONL, or TXT file first."); return; }
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await importIntentFile(api, sourceName.trim() || "my_data", file);
      setNotice(`${result.batch.accepted_count} leads imported · ${result.batch.duplicate_count} duplicates · ${result.batch.rejected_count} rejected.`);
      if (fileInput.current) fileInput.current.value = "";
      await load();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "File import failed");
    } finally { setBusy(false); }
  };

  const importPaste = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await importIntentPaste(api, sourceName.trim() || "manual_notes", pasteText);
      setNotice(`${result.batch.accepted_count} leads imported · ${result.batch.duplicate_count} duplicates · ${result.batch.rejected_count} rejected.`);
      setPasteText("");
      await load();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Pasted-data import failed");
    } finally { setBusy(false); }
  };

  const saveSAM = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const status = await saveSAMGovKey(api, samKey);
      setSAMConfigured(status.configured); setSAMKey(""); setShowSAMSetup(false);
      setNotice("SAM.gov API key saved locally. You only need to configure it once.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save SAM.gov key");
    } finally { setBusy(false); }
  };

  const scanSAM = async () => {
    if (!samConfigured) { setShowSAMSetup(true); return; }
    setScanningSAM(true); setError(""); setNotice("");
    try {
      const result = await scanSAMGovOpportunities(api, 30, 80);
      setNotice(`SAM.gov scan complete: ${result.batch.accepted_count} new tech opportunities · ${result.batch.duplicate_count} already seen.`);
      await load();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "SAM.gov scan failed");
    } finally { setScanningSAM(false); }
  };

  const scanTED = async () => {
    setScanningTED(true); setError(""); setNotice("");
    try {
      const result = await scanTEDOpportunities(api, 30, 80);
      setNotice(`EU TED scan complete: ${result.batch.accepted_count} new European tech opportunities · ${result.batch.duplicate_count} already seen.`);
      await load();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "EU TED scan failed");
    } finally { setScanningTED(false); }
  };

  const scanWordPress = async () => {
    setScanningWordPress(true); setError(""); setNotice("");
    try {
      const result = await scanWordPressJobs(api, 30);
      setNotice(`WordPress Jobs scan complete: ${result.batch.accepted_count} new project leads · ${result.batch.duplicate_count} already seen · ${result.batch.rejected_count} stale or closed.`);
      await load();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "WordPress Jobs scan failed");
    } finally { setScanningWordPress(false); }
  };

  return (
    <div className="sales-page lead-inbox-page scroll">
      <section className="lead-inbox-hero">
        <div>
          <div className="eyebrow">Evidence-first tech product leads</div>
          <h1>One inbox for project demand, <span className="italic-serif">whatever the scale.</span></h1>
          <p data-pretext>Websites, apps, custom software, chatbots, AI workflows, integrations, modernization, and delivery partnerships. Every lead keeps the post, page, or dataset it came from.</p>
        </div>
        <div className="lead-inbox-metrics">
          <span><b>{intents.filter(item => item.review_status === "new").length}</b> new</span>
          <span><b>{intents.filter(item => ["explicit_request", "procurement"].includes(item.source_kind)).length}</b> explicit</span>
          <span><b>{intents.filter(item => item.review_status === "promoted").length}</b> in pipeline</span>
        </div>
      </section>

      <section className="lead-source-section" aria-labelledby="supported-sources-heading">
        <div className="lead-source-section-head">
          <div>
            <div className="eyebrow">Supported live sources</div>
            <h2 id="supported-sources-heading">Find recent, explicit project demand</h2>
          </div>
          <p>Each scan is bounded, reviewable, and tied to the original public source.</p>
        </div>
        <div className="source-launcher-grid">
          <OfficialSourcePanel
        eyebrow="Official explicit-demand source"
        title="US software opportunities from SAM.gov"
        description="Search the official Opportunities API for recent software, website, application, automation, AI, and digital-transformation notices. Contracting contact details remain tied to the procurement notice."
        statusLabel={samConfigured ? "Connected" : "One-time key needed"}
        ready={Boolean(samConfigured)}
        browseLabel="API key help"
        browseUrl="https://sam.gov/content/help"
        scanLabel="Find public tech opportunities"
        scanningLabel="Scanning official notices..."
        scanning={scanningSAM}
        onScan={scanSAM}
      >
        {showSAMSetup && (
          <form className="sam-key-form" onSubmit={saveSAM}>
            <label>
              SAM.gov public API key
              <input
                type="password"
                value={samKey}
                onChange={event => setSAMKey(event.target.value)}
                placeholder="Paste the key from your SAM.gov Account Details"
                required
                autoComplete="off"
              />
            </label>
            <button className="btn btn-accent" disabled={busy}>Save locally</button>
            <button type="button" className="btn btn-ghost" onClick={() => setShowSAMSetup(false)}>Cancel</button>
            <p>The browser never receives the saved key again. It is sent only from your local backend to api.sam.gov.</p>
          </form>
        )}
          </OfficialSourcePanel>

          <OfficialSourcePanel
        eyebrow="Free public project feed"
        title="Website projects from WordPress Jobs"
        description="Read the official RSS feed, retain only project and contract listings, and enrich each result from its public listing with company, location, budget, and the listed application route. Full-time employment posts are excluded."
        statusLabel="No key · ready"
        ready
        browseLabel="Browse source"
        browseUrl="https://jobs.wordpress.net/"
        scanLabel="Find website projects"
        scanningLabel="Checking current projects..."
        scanning={scanningWordPress}
        onScan={scanWordPress}
          />

          <OfficialSourcePanel
        eyebrow="Official international demand source"
        title="European software tenders from EU TED"
        description="Search recent active public-procurement notices for software programming, website design, and internet application development. No API key is required, and each result links back to the official multilingual notice."
        statusLabel="Public API · ready"
        ready
        browseLabel="Browse TED"
        browseUrl="https://ted.europa.eu/en/search/result?FT=software"
        scanLabel="Find European tech tenders"
        scanningLabel="Scanning European notices..."
        scanning={scanningTED}
        onScan={scanTED}
          />
        </div>
      </section>

      <section className="source-policy-strip">
        <span className="ok">
          <Icon name="check" size={11} /> Enabled: your data, WordPress Jobs, SAM.gov, and EU TED
        </span>
        <span><Icon name="clock" size={11} /> Freshness gate: maximum 60 days</span>
        <span><Icon name="alert-circle" size={11} /> Manual research: Hacker News, GitHub</span>
        <span className="blocked">
          <Icon name="x" size={11} /> No scraping: LinkedIn; Reddit without commercial approval
        </span>
      </section>

      <section className="sales-panel lead-import-panel">
        <div className="sales-panel-head">
          <div><div className="eyebrow">Bring your own data</div><h2>Import and structure leads</h2><p>Column names are matched automatically. Raw source data stays attached so normalization never hides the original evidence.</p></div>
          <div className="lead-import-tabs"><button className={mode === "file" ? "active" : ""} onClick={() => setMode("file")}>Upload file</button><button className={mode === "paste" ? "active" : ""} onClick={() => setMode("paste")}>Paste data</button></div>
        </div>
        {mode === "file" ? <form className="lead-import-form" onSubmit={importFile}>
          <label>Where did this data come from?<input value={sourceName} onChange={event => setSourceName(event.target.value)} placeholder="partner_export, public_rfp_page, my_research" required /></label>
          <label className="lead-file-picker"><input ref={fileInput} type="file" accept=".csv,.json,.jsonl,.ndjson,.txt,text/csv,application/json,text/plain" required /><span><Icon name="upload" size={14} /> CSV, JSON, JSONL, or TXT · max 5 MB</span></label>
          <button className="btn btn-accent" disabled={busy}>{busy ? "Structuring data..." : "Import to Lead Inbox"}</button>
        </form> : <form className="lead-paste-form" onSubmit={importPaste}>
          <label>Source label<input value={sourceName} onChange={event => setSourceName(event.target.value)} placeholder="manual_notes" required /></label>
          <label className="wide">Lead data, post text, JSON, or several records separated by blank lines<textarea value={pasteText} onChange={event => setPasteText(event.target.value)} placeholder={'Company: Example Co\nSource: https://example.com/request\nLooking for a team to build a mobile app. Budget: USD 25k–40k'} required /></label>
          <button className="btn btn-accent" disabled={busy}>{busy ? "Structuring data..." : "Structure pasted leads"}</button>
        </form>}
      </section>

      {(error || notice) && (
        <div className={`sales-notice ${error ? "error" : ""}`}>
          <Icon name={error ? "alert-circle" : "check"} size={14} />
          {error || notice}
        </div>
      )}

      <section className="lead-inbox-toolbar">
        <label className="sales-search">
          <Icon name="search" size={13} />
          <input
            value={query}
            onChange={event => setQuery(event.target.value)}
            placeholder="Search company, person, need, or source"
          />
        </label>
        <select value={statusFilter} onChange={event => setStatusFilter(event.target.value)}>
          <option value="active">Needs action</option>
          <option value="all">All statuses</option>
          <option value="new">New</option>
          <option value="reviewed">Reviewed</option>
          <option value="promoted">In pipeline</option>
          <option value="rejected">Rejected</option>
        </select>
        <select
          value={offerFilter}
          onChange={event => setOfferFilter(event.target.value as SourceIntentOffer | "all")}
        >
          <option value="all">All product work</option>
          {Object.entries(OFFER_LABELS).map(([value, label]) => (
            <option value={value} key={value}>{label}</option>
          ))}
        </select>
        <select
          value={freshnessFilter}
          onChange={event => setFreshnessFilter(event.target.value as FreshnessFilter)}
        >
          <option value="fresh">Fresh · last 60 days</option>
          <option value="unverified">Date needs verification</option>
          <option value="all">All freshness states</option>
        </select>
        <button className="btn btn-ghost" onClick={() => load()} disabled={loading}>Refresh</button>
      </section>

      {loading ? (
        <div className="sales-panel sales-empty">
          <div className="spinner" />
          <h3>Loading sourced leads</h3>
        </div>
      ) : filtered.length === 0 ? (
        <div className="sales-panel sales-empty">
          <Icon name="search" size={22} />
          <h3>No leads match this view</h3>
          <p>Scan WordPress Jobs, SAM.gov, or EU TED above. Imported records without a source date are available under “Date needs verification.”</p>
        </div>
      ) : (
        <div className="lead-inbox-grid">
          {filtered.map(intent => (
            <LeadIntentCard
              key={intent.intent_id}
              api={api}
              intent={intent}
              onChanged={load}
              refreshPipeline={refreshPipeline}
            />
          ))}
        </div>
      )}

      {batches.length > 0 && (
        <section className="sales-panel import-history">
          <div className="sales-panel-head">
            <div><div className="eyebrow">Provenance</div><h2>Recent import batches</h2></div>
          </div>
          <div className="import-history-list">
            {batches.slice(0, 8).map(batch => (
              <div key={batch.import_batch_id}>
                <span>
                  <b>{batch.source_name}</b>
                  <small>{batch.original_filename || batch.input_format} · {formatDate(batch.created_at)}</small>
                </span>
                <span className="mono">
                  {batch.accepted_count} added / {batch.duplicate_count} duplicate / {batch.rejected_count} rejected
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

interface LeadIntentCardProps {
  api: ApiFetch;
  intent: SourceIntent;
  onChanged: () => Promise<void>;
  refreshPipeline: () => void;
}

function LeadIntentCard({ api, intent, onChanged, refreshPipeline }: LeadIntentCardProps) {
  const [companyName, setCompanyName] = useState(intent.company_name || intent.poster_company || "");
  const [companyDomain, setCompanyDomain] = useState(intent.company_domain || "");
  const [websiteUrl, setWebsiteUrl] = useState(intent.website_url || "");
  const [postedAt, setPostedAt] = useState(intent.posted_at || "");
  const [deadlineText, setDeadlineText] = useState(intent.deadline_text || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const sourceAvailable = Boolean(intent.source_url);
  const editable = !["promoted", "rejected"].includes(intent.review_status);
  const editableFields = {
    company_name: companyName,
    company_domain: companyDomain,
    website_url: websiteUrl,
    posted_at: postedAt,
    deadline_text: deadlineText,
  };
  const canPromote = Boolean(
    postedAt.trim()
    && companyName.trim()
    && (companyDomain.trim() || websiteUrl.trim()),
  );
  const displayName = intent.company_name
    || intent.poster_company
    || intent.poster_name
    || "Unidentified prospect";

  const review = async (reviewStatus: "reviewed" | "rejected") => {
    setBusy(true);
    setError("");
    try {
      await updateSourceIntent(api, intent.intent_id, {
        ...editableFields,
        review_status: reviewStatus,
        review_note: reviewStatus === "rejected" ? "Rejected during Lead Inbox review" : "Evidence reviewed in Lead Inbox",
      });
      await onChanged();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not update lead");
    } finally {
      setBusy(false);
    }
  };

  const promote = async () => {
    setBusy(true);
    setError("");
    try {
      await promoteSourceIntent(api, intent.intent_id, editableFields);
      refreshPipeline();
      await onChanged();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not add lead to Client Pipeline");
    } finally {
      setBusy(false);
    }
  };

  return (
    <article className={`lead-intent-card status-${intent.review_status}`}>
      <div className="lead-intent-top">
        <div className="row gap-2">
          <span className={`intent-offer offer-${intent.primary_offer}`}>
            {OFFER_LABELS[intent.primary_offer]}
          </span>
          <span className="pill">{titleCase(intent.source_kind)}</span>
          <span
            className={`freshness-badge freshness-${intent.freshness_status}`}
            title={intent.freshness_reason}
          >
            {FRESHNESS_LABELS[intent.freshness_status]}
          </span>
        </div>
        <span className="intent-confidence">{intent.confidence}% evidence</span>
      </div>

      <div className="lead-intent-heading">
        <div>
          <h3>{displayName}</h3>
          <p>{intent.location || "Location unknown"} · {intent.source_name}</p>
        </div>
        <span className={`sales-stage stage-${intent.review_status}`}>
          {intent.review_status === "promoted" ? "In pipeline" : titleCase(intent.review_status)}
        </span>
      </div>

      <blockquote data-pretext>
        {intent.evidence_excerpt
          || "No evidence text supplied. Open the source and complete the missing details before promotion."}
      </blockquote>

      <div className="lead-intent-facts">
        <span><Icon name="brief" size={12} /><b>{budgetLabel(intent)}</b></span>
        {intent.deadline_text && (
          <span><Icon name="calendar" size={12} />{intent.deadline_text}</span>
        )}
        {intent.poster_name && (
          <span>
            <Icon name="user" size={12} />
            {intent.poster_name}{intent.poster_role ? ` · ${intent.poster_role}` : ""}
          </span>
        )}
        {intent.public_contact_email && (
          <span><Icon name="mail" size={12} />{intent.public_contact_email} <em>unverified</em></span>
        )}
        {intent.public_contact_phone && (
          <span><Icon name="phone" size={12} />{intent.public_contact_phone}</span>
        )}
      </div>

      <div className="lead-intent-source">
        <div>
          <small>Source evidence</small>
          <b>{sourceAvailable ? intent.source_url : "No reference URL supplied"}</b>
          <span>
            Observed {formatDate(intent.observed_at)}
            {intent.posted_at ? ` · posted ${formatDate(intent.posted_at)}` : ""}
          </span>
        </div>
        {sourceAvailable && (
          <button className="btn" onClick={() => openExternal(intent.source_url)}>
            Open reference <Icon name="external" size={11} />
          </button>
        )}
      </div>

      {intent.warnings.length > 0 && (
        <details className="intent-warnings">
          <summary>
            {intent.warnings.length} item{intent.warnings.length === 1 ? "" : "s"} need review
          </summary>
          <ul>{intent.warnings.map(warning => <li key={warning}>{warning}</li>)}</ul>
        </details>
      )}

      {editable && (
        <div className="lead-identity-fields">
          <label>
            Company name
            <input value={companyName} onChange={event => setCompanyName(event.target.value)} placeholder="Required for pipeline" />
          </label>
          <label>
            Company domain
            <input value={companyDomain} onChange={event => setCompanyDomain(event.target.value)} placeholder="example.com" />
          </label>
          <label>
            Official website
            <input value={websiteUrl} onChange={event => setWebsiteUrl(event.target.value)} placeholder="https://example.com" />
          </label>
          <label>
            Original posting date
            <input type="date" value={postedAt.slice(0, 10)} onChange={event => setPostedAt(event.target.value)} required />
          </label>
          <label>
            Deadline <small>if provided</small>
            <input value={deadlineText} onChange={event => setDeadlineText(event.target.value)} placeholder="YYYY-MM-DD" />
          </label>
        </div>
      )}

      {error && (
        <div className="sales-notice error">
          <Icon name="alert-circle" size={12} />{error}
        </div>
      )}

      <div className="lead-intent-actions">
        {intent.review_status === "promoted" ? (
          <span className="pipeline-linked">
            <Icon name="check" size={12} /> Account, signal, opportunity, and contact route linked
          </span>
        ) : intent.review_status === "rejected" ? (
          <button className="btn" onClick={() => review("reviewed")} disabled={busy}>
            Restore for review
          </button>
        ) : (
          <>
            <button className="btn btn-ghost" onClick={() => review("rejected")} disabled={busy}>Reject</button>
            <button className="btn" onClick={() => review("reviewed")} disabled={busy}>Mark reviewed</button>
            <button className="btn btn-accent" onClick={promote} disabled={busy || !canPromote}>
              {busy ? "Working..." : "Add to Client Pipeline"} <Icon name="arrow-right" size={11} />
            </button>
          </>
        )}
      </div>
    </article>
  );
}
