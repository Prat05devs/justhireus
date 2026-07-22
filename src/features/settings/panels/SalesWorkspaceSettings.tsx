import Icon from "../../../shared/components/Icon";
import type { View } from "../../../types";

const WORKSPACE_AREAS = [
  {
    icon: "user",
    title: "Agency Profile",
    label: "One-time setup",
    description: "Your services, target markets, proof, and preferred deal profile.",
    action: "Open agency profile",
    view: "agency-profile",
  },
  {
    icon: "search",
    title: "Lead Inbox",
    label: "Source access",
    description: "Live-source credentials and structured data imports stay beside discovery controls.",
    action: "Open lead inbox",
    view: "sales-leads",
  },
  {
    icon: "globe",
    title: "Discovery & audits",
    label: "Market research",
    description: "Business discovery keys and website audits are configured only when you use them.",
    action: "Open discovery",
    view: "sales-campaigns",
  },
] as const;

const SOURCE_POLICIES = [
  { label: "Supported", value: "Public procurement, WordPress Jobs, structured imports", tone: "supported" },
  { label: "Review first", value: "Company sites and public posts found through manual research", tone: "review" },
  { label: "Disabled", value: "Automated LinkedIn, Reddit, or private-profile scraping", tone: "disabled" },
] as const;

export function SalesWorkspaceSettings({ onNavigate }: { onNavigate: (view: View) => void }) {
  return (
    <section className="workspace-settings-overview" aria-labelledby="workspace-map-heading">
      <div className="settings-section-heading">
        <div>
          <h3 id="workspace-map-heading">Configuration lives where the work happens</h3>
          <p data-pretext>Business details are saved once. Discovery credentials appear only in the relevant sales tool.</p>
        </div>
        <span className="settings-local-badge"><Icon name="key" size={13} /> Local workspace</span>
      </div>

      <div className="workspace-settings-grid">
        {WORKSPACE_AREAS.map(area => (
          <article key={area.title}>
            <div className="workspace-settings-icon"><Icon name={area.icon} size={16} /></div>
            <div>
              <span>{area.label}</span>
              <h4>{area.title}</h4>
              <p>{area.description}</p>
              <button type="button" onClick={() => onNavigate(area.view)}>
                {area.action} <Icon name="arrow-right" size={12} />
              </button>
            </div>
          </article>
        ))}
      </div>

      <div className="source-policy-summary" aria-label="Lead source policy">
        {SOURCE_POLICIES.map(policy => (
          <div key={policy.label}>
            <span className={`source-policy-dot ${policy.tone}`} aria-hidden="true" />
            <strong>{policy.label}</strong>
            <p>{policy.value}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
