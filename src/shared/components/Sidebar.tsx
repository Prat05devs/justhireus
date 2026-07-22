import Icon from "./Icon";
import type { View } from "../../types";

const SALES_NAV = [
  { id: "sales-dashboard", label: "Overview", icon: "home", tone: "blue" },
  { id: "sales-leads", label: "Lead Inbox", icon: "search", tone: "orange" },
  { id: "sales-pipeline", label: "Pipeline", icon: "layers", tone: "purple" },
  { id: "sales-campaigns", label: "Discovery", icon: "globe", tone: "teal" },
  { id: "sales-activity", label: "Activity", icon: "pulse", tone: "orange" },
  { id: "agency-profile", label: "Agency Profile", icon: "brief", tone: "green" },
];

function NavButton({ item, view, setView, collapsed }: { item: typeof SALES_NAV[number]; view: View; setView: (view: View) => void; collapsed: boolean }) {
  const active = view === item.id || (item.id === "pipeline" && view.startsWith("pipeline-"));
  return (
    <button className={`nav-item ${active ? "active" : ""}`} onClick={() => setView(item.id as View)} title={collapsed ? item.label : undefined} aria-label={item.label}>
      <div className="nav-icon" style={{ background: active ? `var(--${item.tone})` : "var(--paper-3)", color: active ? `var(--${item.tone}-ink)` : "var(--ink-2)" }}>
        <Icon name={item.icon} size={14} stroke={1.8} />
      </div>
      <span className="nav-label">{item.label}</span>
    </button>
  );
}

export function Sidebar({
  view,
  setView,
  salesCounts,
  collapsed,
  onToggleCollapsed,
  onSettings,
}: {
  view: View;
  setView: (view: View) => void;
  salesCounts: { accounts: number; qualified: number; meetings: number };
  collapsed: boolean;
  onToggleCollapsed: () => void;
  onSettings: () => void;
}) {
  return (
    <aside className={`sidebar ${collapsed ? "collapsed" : ""}`}>
      <div className="sidebar-brand">
        <div className="row gap-3 sidebar-brand-main">
          <Icon name="logo" size={32} />
          <div className="col sidebar-label" style={{ lineHeight: 1.1 }}>
            <div style={{ fontSize: 15, fontWeight: 650, letterSpacing: "-0.02em" }}>JustHireUs</div>
            <div className="mono" style={{ fontSize: 9.5, color: "var(--ink-3)", letterSpacing: "0.14em", textTransform: "uppercase" }}>B2B sales pipeline</div>
          </div>
        </div>
        <button className="btn btn-icon sidebar-collapse-btn" onClick={onToggleCollapsed} aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}>
          <Icon name="arrow-right" size={14} style={{ transform: collapsed ? "none" : "rotate(180deg)" }} />
        </button>
      </div>

      <div className="eyebrow sidebar-section-label">Workspace</div>
      <nav className="sidebar-nav" aria-label="Sales workspace">
        {SALES_NAV.map(item => <NavButton key={item.id} item={item} view={view} setView={setView} collapsed={collapsed} />)}
      </nav>

      <div className="eyebrow sidebar-section-label snapshot-label">Pipeline snapshot</div>
      <div className="sidebar-snapshot">
        {[
          ["Accounts", "blue", salesCounts.accounts],
          ["Qualified", "green", salesCounts.qualified],
          ["Meetings", "orange", salesCounts.meetings],
        ].map(([label, tone, value]) => (
          <div key={String(label)} className="sidebar-snapshot-item" title={`${label}: ${value || 0}`}>
            <div className="mono tabular" style={{ fontSize: 15, fontWeight: 800, color: `var(--${tone}-ink)`, lineHeight: 1 }}>{value || 0}</div>
            <div className="sidebar-snapshot-label">{label}</div>
          </div>
        ))}
      </div>

      <div className="grow" />
      <div className="sidebar-utility">
        <button className="profile-add-context sidebar-setup" onClick={() => setView("sales-leads")} title={collapsed ? "Find leads" : undefined}><Icon name="search" size={14} /><span className="sidebar-label">Find fresh leads</span></button>
        <button className="btn sidebar-settings-btn" onClick={onSettings} aria-label="Settings" title="Settings"><Icon name="settings" size={15} /><span className="sidebar-label">Settings</span></button>
      </div>
    </aside>
  );
}
