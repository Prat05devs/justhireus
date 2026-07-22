import { useMemo, useState } from "react";
import type { ApiFetch } from "../../../types";
import {
  ApiKeyInput,
  GLOBAL_MODEL_FIELD,
  KEY_FIELD,
  MODEL_HINTS,
  PROVIDERS,
  SectionLabel,
  type Cfg,
} from "./shared";

type KeyStatus = "ok" | "invalid_key" | "unreachable" | "not_configured" | "unchecked";
type ValidationResult = Record<string, { status: KeyStatus; latency_ms?: number }>;

interface Props {
  cfg: Cfg;
  set: (key: keyof Cfg) => (event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => void;
  onChange: (key: keyof Cfg, value: string) => void;
  prov: string;
  api: ApiFetch;
}

const STATUS_LABELS: Record<KeyStatus, string> = {
  ok: "Connection verified",
  invalid_key: "The key was rejected",
  unreachable: "Provider could not be reached",
  not_configured: "Add a key before testing",
  unchecked: "Saved, but this provider cannot be probed automatically",
};

export function GlobalSettings({ cfg, set, onChange, prov, api }: Props) {
  const [checking, setChecking] = useState(false);
  const [loadingModels, setLoadingModels] = useState(false);
  const [results, setResults] = useState<ValidationResult | null>(null);
  const [providerModels, setProviderModels] = useState<Record<string, string[]>>({});
  const [error, setError] = useState("");

  const provider = PROVIDERS.find(item => item.id === prov) ?? PROVIDERS[0];
  const modelField = GLOBAL_MODEL_FIELD[prov];
  const modelSuggestions = useMemo(
    () => Array.from(new Set([...(MODEL_HINTS[prov] || []), ...(providerModels[prov] || [])])).slice(0, 80),
    [prov, providerModels],
  );
  const validation = results?.[prov];

  const checkKey = async () => {
    setChecking(true);
    setError("");
    setResults(null);
    try {
      const response = await api(`/api/v1/settings/validate/${encodeURIComponent(prov)}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cfg),
      });
      if (!response.ok) throw new Error(`Connection check failed (${response.status})`);
      setResults(await response.json());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Connection check failed");
    } finally {
      setChecking(false);
    }
  };

  const loadModels = async () => {
    setLoadingModels(true);
    setError("");
    try {
      const response = await api(`/api/v1/settings/models/${prov}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cfg),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(`Model lookup failed (${response.status})`);
      if (data.error === "not_configured") throw new Error(`Add a ${provider.label} API key before loading models`);
      if (data.error === "unreachable") throw new Error(`${provider.label} could not be reached`);
      if (data.error) throw new Error(String(data.error));
      setProviderModels(current => ({ ...current, [prov]: Array.isArray(data.models) ? data.models : [] }));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Model lookup failed");
    } finally {
      setLoadingModels(false);
    }
  };

  return (
    <section className="ai-settings-section" aria-labelledby="ai-settings-heading">
      <SectionLabel label="AI workspace default" sub="research summaries and outreach drafts" />
      <div className="ai-settings-card">
        <div className="ai-settings-intro">
          <div className="ai-provider-mark" aria-hidden="true">{provider.label.slice(0, 1)}</div>
          <div>
            <h3 id="ai-settings-heading">{provider.label}</h3>
            <p>Credentials remain in your local JustHireUs workspace and are never shown after saving.</p>
          </div>
        </div>

        <div className="settings-field">
          <label htmlFor="ai-provider">Provider</label>
          <select id="ai-provider" value={prov} onChange={event => onChange("llm_provider", event.target.value)}>
            {PROVIDERS.map(item => <option key={item.id} value={item.id}>{item.label} — {item.sub}</option>)}
          </select>
        </div>

        {prov !== "ollama" && (
          <div className="settings-field">
            <label htmlFor={`provider-key-${prov}`}>API key</label>
            <ApiKeyInput
              id={`provider-key-${prov}`}
              value={cfg[KEY_FIELD[prov]] as string}
              onChange={value => onChange(KEY_FIELD[prov], value)}
              provider={prov}
            />
            <span>Saved values are masked. Leave the field unchanged to keep the existing key.</span>
          </div>
        )}

        {prov === "ollama" && (
          <div className="settings-field">
            <label htmlFor="ollama-url">Ollama base URL</label>
            <input id="ollama-url" type="url" value={cfg.ollama_url} onChange={set("ollama_url")} className="mono field-input" placeholder="http://localhost:11434/v1" />
          </div>
        )}

        {prov === "custom" && (
          <div className="settings-field">
            <label htmlFor="custom-base-url">OpenAI-compatible base URL</label>
            <input id="custom-base-url" type="url" value={cfg.custom_base_url} onChange={set("custom_base_url")} className="mono field-input" placeholder="https://gateway.example.com/v1" />
          </div>
        )}

        {prov === "azure" && (
          <div className="settings-field">
            <label htmlFor="azure-endpoint">Azure OpenAI endpoint</label>
            <input id="azure-endpoint" type="url" value={cfg.azure_openai_endpoint} onChange={set("azure_openai_endpoint")} className="mono field-input" placeholder="https://resource.openai.azure.com" />
          </div>
        )}

        {modelField && (
          <div className="settings-field">
            <div className="settings-field-label-row">
              <label htmlFor="ai-model">Model</label>
              {prov !== "ollama" && (
                <button type="button" className="btn ghost" onClick={loadModels} disabled={loadingModels}>
                  {loadingModels ? "Loading…" : "Load available models"}
                </button>
              )}
            </div>
            <input
              id="ai-model"
              className="mono field-input"
              type="text"
              list="ai-model-suggestions"
              value={cfg[modelField] as string}
              onChange={event => onChange(modelField, event.target.value)}
              placeholder={modelSuggestions[0] || "model-id"}
            />
            <datalist id="ai-model-suggestions">
              {modelSuggestions.map(model => <option key={model} value={model} />)}
            </datalist>
            <span>Choose a suggestion or enter the exact model ID required by your provider.</span>
          </div>
        )}

        <div className="ai-settings-status">
          {prov === "ollama" ? (
            <p>Ollama is checked when JustHireUs makes its first local AI request.</p>
          ) : (
            <button type="button" className="btn" onClick={checkKey} disabled={checking}>
              {checking ? "Testing connection…" : `Test ${provider.label} connection`}
            </button>
          )}
          {validation && <p className={`provider-validation ${validation.status}`}>{STATUS_LABELS[validation.status]}{validation.latency_ms ? ` · ${validation.latency_ms}ms` : ""}</p>}
          {error && <p className="provider-validation error" role="alert">{error}</p>}
        </div>
      </div>
    </section>
  );
}
