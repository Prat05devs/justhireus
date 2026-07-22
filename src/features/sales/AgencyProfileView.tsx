import { useEffect, useState, type FormEvent } from "react";
import { createCaseStudy, saveAgencyProfile } from "../../api/sales";
import Icon from "../../shared/components/Icon";
import type { AgencyProfile, ApiFetch, CaseStudy } from "../../types";

const emptyProfile: AgencyProfile = {
  agency_id: "default", name: "", summary: "", website: "", locations: [], time_zones: [],
  services: [], technologies: [], industries: [], preferred_markets: ["United States", "United Kingdom"],
  minimum_project_value: 0, preferred_project_value: 0, currencies: ["USD", "GBP", "EUR"],
  delivery_capacity: "", engagement_models: [], differentiators: [], exclusions: [],
};

const list = (value: string) => value.split(",").map(item => item.trim()).filter(Boolean);
const joined = (value: string[] | undefined) => (value || []).join(", ");

export function AgencyProfileView({ api, profile, caseStudies, refresh }: { api: ApiFetch; profile: AgencyProfile | null; caseStudies: CaseStudy[]; refresh: () => void }) {
  const [form, setForm] = useState<AgencyProfile>(profile || emptyProfile);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [showCaseForm, setShowCaseForm] = useState(false);

  useEffect(() => setForm(profile || emptyProfile), [profile]);
  const set = <K extends keyof AgencyProfile>(key: K, value: AgencyProfile[K]) => setForm(current => ({ ...current, [key]: value }));

  const submitProfile = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true); setMessage("");
    try {
      await saveAgencyProfile(api, form);
      setMessage("Agency profile saved locally.");
      refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not save profile");
    } finally { setSaving(false); }
  };

  const submitCaseStudy = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true); setMessage("");
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    try {
      await createCaseStudy(api, {
        agency_id: "default", title: data.get("title"), client_name: data.get("client_name"),
        industry: data.get("industry"), problem: data.get("problem"), solution: data.get("solution"),
        services: list(String(data.get("services") || "")),
        technologies: list(String(data.get("technologies") || "")),
        measured_outcomes: list(String(data.get("outcomes") || "")),
        reference_url: data.get("reference_url"), approved_for_outreach: data.get("approved") === "on",
      });
      formElement.reset(); setShowCaseForm(false); setMessage("Case study added."); refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not add case study");
    } finally { setSaving(false); }
  };

  return (
    <div className="sales-page scroll">
      <div className="agency-layout">
        <form className="sales-panel agency-profile-form" onSubmit={submitProfile}>
          <div className="sales-panel-head"><div><div className="eyebrow">One-time agency setup</div><h2>Your offer and delivery profile</h2><p>These facts ground qualification, case-study matching, and generated outreach. Edit them only when your business changes.</p></div><button className="btn btn-accent" disabled={saving}><Icon name="check" size={13} /> {saving ? "Saving..." : "Save profile"}</button></div>
          {message && <div className="sales-notice">{message}</div>}
          <div className="agency-form-grid">
            <label>Agency name<input value={form.name} required onChange={event => set("name", event.target.value)} /></label>
            <label>Website<input type="url" value={form.website} onChange={event => set("website", event.target.value)} /></label>
            <label className="wide">Summary<textarea value={form.summary} onChange={event => set("summary", event.target.value)} placeholder="What you build, for whom, and why clients trust you" /></label>
            <label className="wide">Services <small>comma separated</small><input value={joined(form.services)} onChange={event => set("services", list(event.target.value))} placeholder="Web applications, mobile apps, product engineering" /></label>
            <label>Industries<input value={joined(form.industries)} onChange={event => set("industries", list(event.target.value))} placeholder="B2B SaaS, hospitality" /></label>
            <label>Technologies<input value={joined(form.technologies)} onChange={event => set("technologies", list(event.target.value))} placeholder="React, Python, AI" /></label>
            <label>Preferred markets<input value={joined(form.preferred_markets)} onChange={event => set("preferred_markets", list(event.target.value))} /></label>
            <label>Operating locations<input value={joined(form.locations)} onChange={event => set("locations", list(event.target.value))} /></label>
            <label>Minimum project value<input type="number" min="0" value={form.minimum_project_value} onChange={event => set("minimum_project_value", Number(event.target.value))} /></label>
            <label>Preferred project value<input type="number" min="0" value={form.preferred_project_value} onChange={event => set("preferred_project_value", Number(event.target.value))} /></label>
            <label>Currencies<input value={joined(form.currencies)} onChange={event => set("currencies", list(event.target.value.toUpperCase()))} /></label>
            <label>Engagement models<input value={joined(form.engagement_models)} onChange={event => set("engagement_models", list(event.target.value))} placeholder="Fixed scope, dedicated pod" /></label>
            <label className="wide">Delivery capacity<textarea value={form.delivery_capacity} onChange={event => set("delivery_capacity", event.target.value)} /></label>
            <label className="wide">Differentiators<input value={joined(form.differentiators)} onChange={event => set("differentiators", list(event.target.value))} /></label>
            <label className="wide">Excluded industries or work<input value={joined(form.exclusions)} onChange={event => set("exclusions", list(event.target.value))} /></label>
          </div>
        </form>

        <section className="sales-panel agency-cases">
          <div className="sales-panel-head"><div><div className="eyebrow">Proof library</div><h2>Case studies</h2><p>Only approved evidence may be used in outreach.</p></div><button className="btn" onClick={() => setShowCaseForm(value => !value)}><Icon name={showCaseForm ? "x" : "plus"} size={13} /> {showCaseForm ? "Close" : "Add"}</button></div>
          {showCaseForm && (
            <form className="case-study-form" onSubmit={submitCaseStudy}>
              <label>Title<input name="title" required /></label><label>Client or anonymized label<input name="client_name" /></label>
              <label>Industry<input name="industry" /></label><label>Services<input name="services" placeholder="comma separated" /></label>
              <label className="wide">Problem<textarea name="problem" /></label><label className="wide">Solution<textarea name="solution" /></label>
              <label className="wide">Measured outcomes<input name="outcomes" placeholder="comma separated, factual only" /></label>
              <label>Technologies<input name="technologies" /></label><label>Reference URL<input name="reference_url" type="url" /></label>
              <label className="case-approval"><input name="approved" type="checkbox" /> Approved for outreach</label>
              <button className="btn btn-accent" disabled={saving}>Save case study</button>
            </form>
          )}
          <div className="case-study-list">
            {caseStudies.length === 0 ? <div className="sales-empty"><Icon name="file" size={18} /><p>No case studies yet.</p></div> : caseStudies.map(item => (
              <article key={item.case_study_id}><div className="row gap-2"><span className={`dot ${item.approved_for_outreach ? "ok" : ""}`} /><b>{item.title}</b></div><p>{item.industry || item.client_name || "General delivery proof"}</p><small>{item.approved_for_outreach ? "Approved for outreach" : "Internal only"}</small></article>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
