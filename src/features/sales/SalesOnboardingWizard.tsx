import { useState, type FormEvent } from "react";
import { motion } from "framer-motion";
import { saveAgencyProfile } from "../../api/sales";
import Icon from "../../shared/components/Icon";
import type { AgencyProfile, ApiFetch } from "../../types";

const split = (value: string) => value.split(",").map(item => item.trim()).filter(Boolean);

export function SalesOnboardingWizard({ api, onFinish, onDismiss }: { api: ApiFetch; onFinish: () => void; onDismiss: () => void }) {
  const [step, setStep] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [website, setWebsite] = useState("");
  const [summary, setSummary] = useState("");
  const [services, setServices] = useState("Web applications, mobile apps, product engineering");
  const [technologies, setTechnologies] = useState("React, Python, Node.js, AI");
  const [markets, setMarkets] = useState("United States, United Kingdom, Canada, Western Europe");
  const [industries, setIndustries] = useState("B2B SaaS, professional services, ecommerce");
  const [minimumValue, setMinimumValue] = useState(10000);
  const [preferredValue, setPreferredValue] = useState(25000);
  const [differentiators, setDifferentiators] = useState("");

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    const profile: AgencyProfile = {
      agency_id: "default",
      name: name.trim(),
      summary: summary.trim(),
      website: website.trim(),
      locations: ["India"],
      time_zones: ["Asia/Kolkata"],
      services: split(services),
      technologies: split(technologies),
      industries: split(industries),
      preferred_markets: split(markets),
      minimum_project_value: minimumValue,
      preferred_project_value: preferredValue,
      currencies: ["USD", "GBP", "EUR", "CAD"],
      delivery_capacity: "",
      engagement_models: ["Fixed scope", "Dedicated delivery pod"],
      differentiators: split(differentiators),
      exclusions: [],
    };
    try {
      await saveAgencyProfile(api, profile);
      onFinish();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save agency setup");
    } finally {
      setSaving(false);
    }
  };

  return (
    <motion.div className="sales-onboarding-backdrop" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
      <motion.section className="sales-onboarding" initial={{ y: 16, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 10, opacity: 0 }}>
        <aside className="sales-onboarding-aside">
          <Icon name="logo" size={38} />
          <div><div className="eyebrow">JustHireUs setup</div><h2 data-pretext>Build a focused international sales system.</h2></div>
          <p>Your agency facts become the grounding layer for qualification, audits, outreach, and proposals.</p>
          <div className="sales-onboarding-steps">
            {["Sales approach", "Agency offer", "Ideal clients"].map((label, index) => (
              <button key={label} className={index === step ? "active" : index < step ? "done" : ""} onClick={() => index < step && setStep(index)}>
                <span>{index < step ? <Icon name="check" size={12} /> : index + 1}</span>{label}
              </button>
            ))}
          </div>
          <button className="btn btn-ghost" onClick={onDismiss}>Set up later</button>
        </aside>

        <div className="sales-onboarding-main">
          {error && <div className="sales-notice error"><Icon name="alert-circle" size={14} />{error}</div>}
          {step === 0 && (
            <div className="sales-onboarding-step">
              <div className="eyebrow">How JustHireUs works</div>
              <h1 data-pretext>Evidence first. Human controlled.</h1>
              <p className="lead" data-pretext>JustHireUs finds recent software demand, keeps the original evidence visible, and helps you qualify each opportunity before outreach.</p>
              <div className="sales-principle-grid">
                <article><Icon name="globe" size={18} /><b>International-first</b><p>Prioritize markets with credible project budgets while retaining strong Indian prospects.</p></article>
                <article><Icon name="search" size={18} /><b>Verifiable signals</b><p>Every claim should trace back to a public source, captured audit, or manual fact.</p></article>
                <article><Icon name="check" size={18} /><b>You approve contact</b><p>The system prepares research and drafts; you remain responsible for communication.</p></article>
              </div>
              <button className="btn btn-accent sales-onboarding-next" onClick={() => setStep(1)}>Define your offer <Icon name="arrow-right" size={13} /></button>
            </div>
          )}

          {step === 1 && (
            <form className="sales-onboarding-step" onSubmit={event => { event.preventDefault(); setStep(2); }}>
              <div className="eyebrow">Agency foundation</div><h1>What do you sell?</h1><p className="lead">Use clear service language that a buyer would understand.</p>
              <div className="sales-onboarding-form">
                <label>Agency name<input required value={name} onChange={event => setName(event.target.value)} placeholder="Your agency" /></label>
                <label>Website<input type="url" value={website} onChange={event => setWebsite(event.target.value)} placeholder="https://agency.com" /></label>
                <label className="wide">One-sentence positioning<textarea required value={summary} onChange={event => setSummary(event.target.value)} placeholder="We design and build reliable web, mobile, and software products for growing businesses." /></label>
                <label className="wide">Services <small>comma separated</small><input required value={services} onChange={event => setServices(event.target.value)} /></label>
                <label className="wide">Technologies <small>comma separated</small><input value={technologies} onChange={event => setTechnologies(event.target.value)} /></label>
              </div>
              <button className="btn btn-accent sales-onboarding-next">Choose ideal clients <Icon name="arrow-right" size={13} /></button>
            </form>
          )}

          {step === 2 && (
            <form className="sales-onboarding-step" onSubmit={save}>
              <div className="eyebrow">Ideal customer profile</div><h1>Where should we focus?</h1><p className="lead">These values guide discovery and prevent low-value leads from filling the pipeline.</p>
              <div className="sales-onboarding-form">
                <label className="wide">Preferred markets<input required value={markets} onChange={event => setMarkets(event.target.value)} /></label>
                <label className="wide">Industries<input value={industries} onChange={event => setIndustries(event.target.value)} /></label>
                <label>Minimum project value (USD)<input type="number" min="0" value={minimumValue} onChange={event => setMinimumValue(Number(event.target.value))} /></label>
                <label>Preferred project value (USD)<input type="number" min="0" value={preferredValue} onChange={event => setPreferredValue(Number(event.target.value))} /></label>
                <label className="wide">Why clients choose you <small>comma separated</small><input value={differentiators} onChange={event => setDifferentiators(event.target.value)} placeholder="Senior-led delivery, flexible team, rapid execution" /></label>
              </div>
              <button className="btn btn-accent sales-onboarding-next" disabled={saving}>{saving ? "Saving setup..." : "Create sales workspace"}<Icon name="check" size={13} /></button>
            </form>
          )}
        </div>
      </motion.section>
    </motion.div>
  );
}
