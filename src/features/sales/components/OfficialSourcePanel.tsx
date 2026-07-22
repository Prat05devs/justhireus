import type { ReactNode } from "react";
import Icon from "../../../shared/components/Icon";
import { openExternal } from "../../../shared/lib/runtime";

export interface OfficialSourcePanelProps {
  eyebrow: string;
  title: string;
  description: string;
  statusLabel: string;
  ready: boolean;
  browseLabel: string;
  browseUrl: string;
  scanLabel: string;
  scanningLabel: string;
  scanning: boolean;
  onScan: () => void;
  children?: ReactNode;
}

export function OfficialSourcePanel({
  eyebrow,
  title,
  description,
  statusLabel,
  ready,
  browseLabel,
  browseUrl,
  scanLabel,
  scanningLabel,
  scanning,
  onScan,
  children,
}: OfficialSourcePanelProps) {
  return (
    <section className="sales-panel official-source-panel">
      <div className="official-source-copy">
        <div className="official-source-icon"><Icon name="globe" size={18} /></div>
        <div>
          <div className="eyebrow">{eyebrow}</div>
          <h2>{title}</h2>
          <p data-pretext>{description}</p>
        </div>
      </div>
      <div className="official-source-actions">
        <span className={`pill ${ready ? "provider-ready" : ""}`}>
          <span className={`dot ${ready ? "ok" : ""}`} />
          {statusLabel}
        </span>
        <button className="btn" onClick={() => openExternal(browseUrl)}>
          {browseLabel} <Icon name="external" size={11} />
        </button>
        <button className="btn btn-accent" onClick={onScan} disabled={scanning}>
          {scanning ? scanningLabel : scanLabel} <Icon name="search" size={12} />
        </button>
      </div>
      {children}
    </section>
  );
}
