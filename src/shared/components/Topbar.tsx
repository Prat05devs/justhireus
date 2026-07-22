import Icon from "./Icon";
import type { View } from "../../types";

export function Topbar({ view, onSettings }: { view: View; onSettings: () => void }) {
  const copy: Partial<Record<View, [string, string]>> = {
    "sales-dashboard": ["Overview", "Your next best sales actions"],
    "sales-leads": ["Lead inbox", "Fresh, sourced software demand"],
    "sales-pipeline": ["Client pipeline", "Qualified accounts moving toward revenue"],
    "sales-campaigns": ["Discovery & audits", "Market searches and website evidence"],
    "sales-activity": ["Activity", "Every material change, kept locally"],
    "agency-profile": ["Agency profile", "Services, markets, capacity, and proof"],
  };
  const [title, subtitle] = copy[view] ?? ["Workspace", "B2B sales operations"];
  const isSalesView = view.startsWith("sales-") || view === "agency-profile";
  return (
    <header className="topbar">
      <div className="topbar-context">
        {isSalesView && <div className="topbar-breadcrumb">JustHireUs <span>/</span> Sales</div>}
        <div className="topbar-title-row">
          <h2>{title}</h2>
          <span>{subtitle}</span>
        </div>
      </div>
      {view === "profile" && <button className="btn" onClick={() => window.dispatchEvent(new CustomEvent("profile-export"))}><Icon name="download" size={13} /> Export Graph</button>}
      {isSalesView && <span className="privacy-status"><Icon name="check" size={12} /> Local &amp; private</span>}
      {isSalesView && <button className="btn btn-icon topbar-settings" onClick={onSettings} aria-label="Open settings" title="Settings"><Icon name="settings" size={14} /></button>}
    </header>
  );
}
