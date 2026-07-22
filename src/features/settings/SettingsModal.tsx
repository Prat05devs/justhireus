import { useEffect, useRef, useState } from "react";
import Icon from "../../shared/components/Icon";
import type { ApiFetch, View } from "../../types";
import { GlobalSettings } from "./panels/GlobalSettings";
import { SalesWorkspaceSettings } from "./panels/SalesWorkspaceSettings";
import { EMPTY, type Cfg } from "./panels/shared";

interface Props {
  api: ApiFetch;
  onClose: () => void;
  onNavigate: (view: View) => void;
}

type SaveStatus = "idle" | "saving" | "saved" | "error";
type SettingsTab = "workspace" | "ai";

export default function SettingsModal({ api, onClose, onNavigate }: Props) {
  const [cfg, setCfg] = useState<Cfg>(EMPTY);
  const [activeTab, setActiveTab] = useState<SettingsTab>("workspace");
  const [loading, setLoading] = useState(true);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [saveError, setSaveError] = useState("");
  const feedbackTimer = useRef<number | null>(null);

  useEffect(() => {
    let active = true;

    api("/api/v1/settings")
      .then(async response => {
        if (!response.ok) throw new Error(`Settings could not be loaded (${response.status})`);
        return response.json();
      })
      .then(data => {
        if (active) setCfg(current => ({ ...current, ...data }));
      })
      .catch(error => {
        if (!active) return;
        setSaveStatus("error");
        setSaveError(error instanceof Error ? error.message : "Settings could not be loaded");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);

    return () => {
      active = false;
      window.removeEventListener("keydown", handleKeyDown);
      if (feedbackTimer.current !== null) window.clearTimeout(feedbackTimer.current);
    };
  }, [api, onClose]);

  const set = (key: keyof Cfg) =>
    (event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      setCfg(current => ({ ...current, [key]: event.target.value }));

  const onChange = (key: keyof Cfg, value: string) =>
    setCfg(current => ({ ...current, [key]: value }));

  const save = async () => {
    setSaveStatus("saving");
    setSaveError("");

    try {
      const response = await api("/api/v1/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cfg),
      });
      if (!response.ok) throw new Error(`Settings could not be saved (${response.status})`);

      setSaveStatus("saved");
      if (feedbackTimer.current !== null) window.clearTimeout(feedbackTimer.current);
      feedbackTimer.current = window.setTimeout(() => setSaveStatus("idle"), 2200);
    } catch (error) {
      setSaveStatus("error");
      setSaveError(error instanceof Error ? error.message : "Settings could not be saved");
    }
  };

  const provider = cfg.llm_provider || "ollama";

  return (
    <>
      <button
        type="button"
        className="drawer-backdrop settings-backdrop"
        onClick={onClose}
        aria-label="Close workspace settings"
      />
      <section
        className="settings-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="workspace-settings-title"
        aria-describedby="workspace-settings-description"
      >
        <header className="settings-dialog-header">
          <div>
            <div className="eyebrow">Local configuration</div>
            <h2 id="workspace-settings-title">Workspace settings</h2>
            <p id="workspace-settings-description" data-pretext>
              Configure the AI provider used for research support and outreach drafting.
            </p>
          </div>
          <button type="button" className="btn btn-icon" onClick={onClose} aria-label="Close settings" autoFocus>
            <Icon name="x" size={16} />
          </button>
        </header>

        <nav className="settings-tabs" aria-label="Settings sections">
          <button
            type="button"
            className={activeTab === "workspace" ? "active" : ""}
            onClick={() => setActiveTab("workspace")}
            aria-current={activeTab === "workspace" ? "page" : undefined}
          >
            <Icon name="settings" size={14} /> Workspace
          </button>
          <button
            type="button"
            className={activeTab === "ai" ? "active" : ""}
            onClick={() => setActiveTab("ai")}
            aria-current={activeTab === "ai" ? "page" : undefined}
          >
            <Icon name="spark" size={14} /> AI provider
          </button>
        </nav>

        <div className="settings-dialog-body scroll" aria-busy={loading}>
          {activeTab === "workspace" && <SalesWorkspaceSettings onNavigate={onNavigate} />}
          {activeTab === "ai" && (
            loading ? (
              <div className="settings-loading" role="status">
                <span className="spinner" />
                Loading local AI settings…
              </div>
            ) : (
              <GlobalSettings cfg={cfg} set={set} onChange={onChange} prov={provider} api={api} />
            )
          )}
        </div>

        <footer className="settings-dialog-footer">
          <div className="settings-save-feedback" role="status" aria-live="polite">
            {saveStatus === "saved" && <><Icon name="check" size={14} /> Saved locally</>}
            {saveStatus === "error" && <><Icon name="alert-circle" size={14} /> {saveError}</>}
          </div>
          <div className="settings-dialog-actions">
            <button type="button" className="btn" onClick={onClose}>Cancel</button>
            {activeTab === "ai" && (
              <button
                type="button"
                className="btn btn-accent"
                onClick={save}
                disabled={loading || saveStatus === "saving"}
              >
                {saveStatus === "saving" ? "Saving…" : saveStatus === "saved" ? "Saved" : "Save AI settings"}
              </button>
            )}
          </div>
        </footer>
      </section>
    </>
  );
}
