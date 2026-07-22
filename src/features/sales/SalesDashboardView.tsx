import Icon from "../../shared/components/Icon";
import type { AgencyProfile, CaseStudy, SalesAccount, SalesOpportunity, View } from "../../types";

const terminal = new Set(["won", "lost", "disqualified", "do_not_contact"]);

function money(value: number, currency = "USD") {
  return new Intl.NumberFormat("en-US", { style: "currency", currency, maximumFractionDigits: 0 }).format(value || 0);
}

function stageLabel(stage: string) {
  return stage.replace(/_/g, " ").replace(/\b\w/g, (letter: string) => letter.toUpperCase());
}

export function SalesDashboardView({
  accounts,
  opportunities,
  profile,
  caseStudies,
  loading,
  error,
  setView,
}: {
  accounts: SalesAccount[];
  opportunities: SalesOpportunity[];
  profile: AgencyProfile | null;
  caseStudies: CaseStudy[];
  loading: boolean;
  error: string | null;
  setView: (view: View) => void;
}) {
  const accountById = new Map(accounts.map(account => [account.account_id, account]));
  const open = opportunities.filter(opportunity => !terminal.has(opportunity.stage));
  const qualified = opportunities.filter(opportunity => opportunity.total_score >= 70 && !terminal.has(opportunity.stage));
  const meetings = opportunities.filter(opportunity => opportunity.stage === "meeting_booked").length;
  const pipelineValue = open.reduce((sum, opportunity) => sum + (opportunity.estimated_value || 0), 0);
  const priority = [...open].sort((a, b) => b.total_score - a.total_score).slice(0, 5);

  return (
    <div className="sales-page scroll">
      <section className="sales-hero">
        <div>
          <div className="eyebrow">International sales workspace</div>
          <h1>Turn public signals into <span className="italic-serif">qualified conversations.</span></h1>
          <p data-pretext>
            Research companies, capture evidence, score the opportunity, and prepare human-reviewed outreach from one local workspace.
          </p>
          <div className="row gap-2 sales-hero-actions">
            <button className="btn btn-accent" onClick={() => setView("sales-leads")}>
              <Icon name="search" size={13} /> Review lead inbox
            </button>
            <button className="btn" onClick={() => setView("agency-profile")}>
              <Icon name="brief" size={13} /> Agency profile
            </button>
          </div>
        </div>
        <div className="sales-hero-summary">
          <div className="eyebrow">Foundation status</div>
          <strong>{profile ? profile.name : "Agency profile needed"}</strong>
          <span>{caseStudies.filter(item => item.approved_for_outreach).length} approved case studies</span>
          <span>{profile?.preferred_markets?.length || 0} configured markets</span>
          {!profile && <button className="btn btn-ghost" onClick={() => setView("agency-profile")}>Complete setup <Icon name="arrow-right" size={12} /></button>}
        </div>
      </section>

      {error && <div className="sales-notice error"><Icon name="alert-circle" size={14} /> {error}</div>}

      <section className="sales-stat-grid">
        <SalesStat label="Accounts" value={loading ? "—" : accounts.length} hint="companies researched" tone="blue" icon="brief" />
        <SalesStat label="Qualified" value={loading ? "—" : qualified.length} hint="score 70 or higher" tone="green" icon="check" />
        <SalesStat label="Pipeline value" value={loading ? "—" : money(pipelineValue)} hint="open estimated value" tone="purple" icon="trending" />
        <SalesStat label="Meetings" value={loading ? "—" : meetings} hint="currently booked" tone="orange" icon="calendar" />
      </section>

      <section className="sales-panel">
        <div className="sales-panel-head">
          <div>
            <div className="eyebrow">Priority queue</div>
            <h2>Best opportunities to move forward</h2>
          </div>
          <button className="btn btn-ghost" onClick={() => setView("sales-pipeline")}>Open pipeline <Icon name="arrow-right" size={12} /></button>
        </div>
        {priority.length === 0 ? (
          <div className="sales-empty">
            <Icon name="search" size={20} />
            <h3>No opportunities yet</h3>
            <p>Scan a supported source or import prospect data, then promote a verified signal into the pipeline.</p>
            <button className="btn" onClick={() => setView("sales-leads")}>Find project demand</button>
          </div>
        ) : (
          <div className="sales-priority-list">
            {priority.map(opportunity => {
              const account = accountById.get(opportunity.account_id);
              return (
                <button key={opportunity.opportunity_id} className="sales-priority-row" onClick={() => setView("sales-pipeline")}>
                  <span className="sales-score">{opportunity.total_score}</span>
                  <span className="sales-priority-main">
                    <b>{account?.name || opportunity.name}</b>
                    <small>{account?.country || "Market unknown"} · {opportunity.service_line || opportunity.playbook_id.replace(/_/g, " ")}</small>
                  </span>
                  <span className={`sales-stage stage-${opportunity.stage}`}>{stageLabel(opportunity.stage)}</span>
                  <span className="sales-money">{money(opportunity.estimated_value, opportunity.currency)}</span>
                  <Icon name="arrow-right" size={13} />
                </button>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}

function SalesStat({ label, value, hint, tone, icon }: { label: string; value: string | number; hint: string; tone: string; icon: string }) {
  return (
    <div className={`sales-stat tone-${tone}`}>
      <div className="sales-stat-icon"><Icon name={icon} size={15} /></div>
      <div className="sales-stat-value">{value}</div>
      <b>{label}</b>
      <span>{hint}</span>
    </div>
  );
}
