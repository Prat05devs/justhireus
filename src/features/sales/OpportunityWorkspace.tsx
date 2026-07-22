import { useCallback, useEffect, useState, type FormEvent } from "react";
import { createSalesContact, createSalesInteraction, listSalesContacts, listSalesInteractions, updateSalesOpportunity } from "../../api/sales";
import Icon from "../../shared/components/Icon";
import { openExternal } from "../../shared/lib/runtime";
import type { ApiFetch, SalesAccount, SalesContact, SalesInteraction, SalesOpportunity } from "../../types";

type Tab = "qualification" | "contacts" | "interactions";

function localDateTime() {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}

function readableTime(value: string) {
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(parsed);
}

export function OpportunityWorkspace({ api, account, opportunity, onClose, refresh }: { api: ApiFetch; account: SalesAccount | undefined; opportunity: SalesOpportunity; onClose: () => void; refresh: () => void }) {
  const [tab, setTab] = useState<Tab>("qualification");
  const [contacts, setContacts] = useState<SalesContact[]>([]);
  const [interactions, setInteractions] = useState<SalesInteraction[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [showContactForm, setShowContactForm] = useState(false);
  const [showInteractionForm, setShowInteractionForm] = useState(false);

  const loadRelated = useCallback(async () => {
    try {
      const [nextContacts, nextInteractions] = await Promise.all([
        listSalesContacts(api, opportunity.account_id),
        listSalesInteractions(api, opportunity.opportunity_id),
      ]);
      setContacts(nextContacts);
      setInteractions(nextInteractions);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not load opportunity details");
    }
  }, [api, opportunity.account_id, opportunity.opportunity_id]);

  useEffect(() => { void loadRelated(); }, [loadRelated]);

  const saveQualification = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    const data = new FormData(event.currentTarget);
    try {
      await updateSalesOpportunity(api, opportunity.opportunity_id, {
        service_line: data.get("service_line"),
        problem_summary: data.get("problem_summary"),
        trigger_summary: data.get("trigger_summary"),
        estimated_value: Number(data.get("estimated_value") || 0),
        currency: data.get("currency"),
        fit_score: Number(data.get("fit_score") || 0),
        need_score: Number(data.get("need_score") || 0),
        timing_score: Number(data.get("timing_score") || 0),
        reachability_score: Number(data.get("reachability_score") || 0),
        score_reason: data.get("score_reason"),
        next_action: data.get("next_action"),
        next_action_due_at: data.get("next_action_due_at"),
      });
      setNotice("Qualification and next action saved.");
      refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save opportunity");
    } finally { setBusy(false); }
  };

  const addContact = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    setBusy(true); setError(""); setNotice("");
    try {
      await createSalesContact(api, {
        account_id: opportunity.account_id,
        name: data.get("name"), role: data.get("role"), business_email: data.get("business_email"),
        public_profile_url: data.get("public_profile_url"), source_url: data.get("source_url"),
        verification_status: data.get("verification_status"), verification_provider: data.get("verification_provider"),
        verified_at: data.get("verification_status") === "valid" ? new Date().toISOString() : "",
        jurisdiction: data.get("jurisdiction"), contact_type: data.get("contact_type"),
        outreach_eligibility: data.get("outreach_eligibility"), eligibility_reason: data.get("eligibility_reason"),
      });
      formElement.reset(); setShowContactForm(false); setNotice("Business contact saved with its source and eligibility status.");
      await loadRelated(); refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save contact");
    } finally { setBusy(false); }
  };

  const addInteraction = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const data = new FormData(formElement);
    setBusy(true); setError(""); setNotice("");
    try {
      const occurredAt = new Date(String(data.get("occurred_at"))).toISOString();
      await createSalesInteraction(api, {
        opportunity_id: opportunity.opportunity_id,
        contact_id: data.get("contact_id") || null,
        channel: data.get("channel"), direction: data.get("direction"), subject: data.get("subject"),
        body: data.get("body"), occurred_at: occurredAt, outcome: data.get("outcome"), next_action: data.get("next_action"),
      });
      formElement.reset(); setShowInteractionForm(false); setNotice("Interaction added to the local audit trail.");
      await loadRelated(); refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not record interaction");
    } finally { setBusy(false); }
  };

  return (
    <div className="opportunity-workspace-backdrop" onMouseDown={event => event.target === event.currentTarget && onClose()}>
      <section className="opportunity-workspace">
        <header>
          <div><div className="eyebrow">Opportunity workspace</div><h2>{account?.name || opportunity.name}</h2><p>{account?.country || "Market not set"} · {account?.industry || opportunity.service_line || "Unclassified"}</p></div>
          <div className="row gap-2">{account?.website_url && <button className="btn" onClick={() => openExternal(account.website_url)}><Icon name="external" size={13} /> Website</button>}<button className="btn btn-icon" onClick={onClose}><Icon name="x" size={14} /></button></div>
        </header>
        <nav>
          <button className={tab === "qualification" ? "active" : ""} onClick={() => setTab("qualification")}>Qualification</button>
          <button className={tab === "contacts" ? "active" : ""} onClick={() => setTab("contacts")}>Contacts <span>{contacts.length}</span></button>
          <button className={tab === "interactions" ? "active" : ""} onClick={() => setTab("interactions")}>Interactions <span>{interactions.length}</span></button>
        </nav>
        <div className="opportunity-workspace-body scroll">
          {error && <div className="sales-notice error"><Icon name="alert-circle" size={14} />{error}</div>}
          {notice && <div className="sales-notice"><Icon name="check" size={14} />{notice}</div>}

          {tab === "qualification" && (
            <form className="opportunity-form" onSubmit={saveQualification}>
              <div className="opportunity-section-head"><div><h3>Qualification and value</h3><p>Keep scores explainable and attach them to an observable business need.</p></div><button className="btn btn-accent" disabled={busy}>{busy ? "Saving..." : "Save changes"}</button></div>
              <label>Service opportunity<input name="service_line" defaultValue={opportunity.service_line} placeholder="Website modernization" /></label>
              <label>Estimated value<input name="estimated_value" type="number" min="0" defaultValue={opportunity.estimated_value} /></label>
              <label>Currency<select name="currency" defaultValue={opportunity.currency}><option>USD</option><option>GBP</option><option>EUR</option><option>CAD</option><option>AUD</option></select></label>
              <label>Fit score <small>/35</small><input name="fit_score" type="number" min="0" max="35" defaultValue={opportunity.fit_score} /></label>
              <label>Need score <small>/35</small><input name="need_score" type="number" min="0" max="35" defaultValue={opportunity.need_score} /></label>
              <label>Timing score <small>/20</small><input name="timing_score" type="number" min="0" max="20" defaultValue={opportunity.timing_score} /></label>
              <label>Reachability <small>/10</small><input name="reachability_score" type="number" min="0" max="10" defaultValue={opportunity.reachability_score} /></label>
              <label className="wide">Problem summary<textarea name="problem_summary" defaultValue={opportunity.problem_summary} placeholder="Specific, evidenced software or website problem" /></label>
              <label className="wide">Buying signal / trigger<textarea name="trigger_summary" defaultValue={opportunity.trigger_summary} placeholder="Funding, hiring, broken workflow, public RFP, product launch..." /></label>
              <label className="wide">Score explanation<textarea name="score_reason" defaultValue={opportunity.score_reason} placeholder="Why this score is justified" /></label>
              <label className="wide">Next action<input name="next_action" defaultValue={opportunity.next_action} placeholder="Audit the mobile booking flow" /></label>
              <label>Next-action due<input name="next_action_due_at" type="datetime-local" defaultValue={opportunity.next_action_due_at?.slice(0, 16)} /></label>
            </form>
          )}

          {tab === "contacts" && (
            <section>
              <div className="opportunity-section-head"><div><h3>Sourced business contacts</h3><p>Approval requires a verified, eligible contact that is not suppressed.</p></div><button className="btn btn-accent" onClick={() => setShowContactForm(value => !value)}><Icon name={showContactForm ? "x" : "plus"} size={13} />{showContactForm ? "Close" : "Add contact"}</button></div>
              {showContactForm && <form className="opportunity-form compact" onSubmit={addContact}>
                <label>Name<input name="name" placeholder="Alex Buyer" /></label><label>Role<input name="role" placeholder="Founder, COO, Head of Product" /></label>
                <label>Business email<input name="business_email" type="email" /></label><label>Public profile URL<input name="public_profile_url" type="url" /></label>
                <label className="wide">Source URL<input name="source_url" type="url" required placeholder="Public page where this contact was found" /></label>
                <label>Verification<select name="verification_status" defaultValue="unverified"><option value="unverified">Unverified</option><option value="valid">Valid</option><option value="risky">Risky</option><option value="invalid">Invalid</option></select></label>
                <label>Verification source<input name="verification_provider" placeholder="Manual, provider name" /></label>
                <label>Jurisdiction<input name="jurisdiction" placeholder="United States" /></label><label>Contact type<select name="contact_type" defaultValue="corporate"><option value="corporate">Corporate</option><option value="sole_trader">Sole trader</option><option value="partnership">Partnership</option><option value="personal">Personal</option><option value="unknown">Unknown</option></select></label>
                <label>Outreach eligibility<select name="outreach_eligibility" defaultValue="manual_review"><option value="manual_review">Manual review</option><option value="eligible">Eligible</option><option value="eligible_with_notice">Eligible with notice</option><option value="consent_required">Consent required</option><option value="do_not_contact">Do not contact</option></select></label>
                <label>Eligibility reason<input name="eligibility_reason" placeholder="Why contact is or is not eligible" /></label>
                <button className="btn btn-accent" disabled={busy}>Save sourced contact</button>
              </form>}
              <div className="opportunity-record-list">{contacts.length === 0 ? <div className="sales-empty"><Icon name="user" size={18} /><p>No business contacts recorded.</p></div> : contacts.map(contact => <article key={contact.contact_id}><div><b>{contact.name || contact.business_email || "Unnamed contact"}</b><p>{contact.role || "Role not set"}</p></div><div className="opportunity-record-tags"><span className={`pill ${contact.verification_status === "valid" ? "ok" : ""}`}>{contact.verification_status}</span><span className="pill">{contact.outreach_eligibility.replace(/_/g, " ")}</span></div></article>)}</div>
            </section>
          )}

          {tab === "interactions" && (
            <section>
              <div className="opportunity-section-head"><div><h3>Interaction log</h3><p>Record internal notes, meetings, replies, and approved outreach.</p></div><button className="btn btn-accent" onClick={() => setShowInteractionForm(value => !value)}><Icon name={showInteractionForm ? "x" : "plus"} size={13} />{showInteractionForm ? "Close" : "Record interaction"}</button></div>
              {showInteractionForm && <form className="opportunity-form compact" onSubmit={addInteraction}>
                <label>Direction<select name="direction" defaultValue="internal"><option value="internal">Internal</option><option value="inbound">Inbound</option><option value="outbound">Outbound</option></select></label>
                <label>Channel<select name="channel" defaultValue="note"><option value="note">Note</option><option value="email">Email</option><option value="phone">Phone</option><option value="meeting">Meeting</option><option value="social">Social</option><option value="form">Form</option><option value="proposal">Proposal</option></select></label>
                <label>Contact<select name="contact_id" defaultValue=""><option value="">No contact / internal</option>{contacts.map(contact => <option key={contact.contact_id} value={contact.contact_id}>{contact.name || contact.business_email}</option>)}</select></label>
                <label>Occurred at<input name="occurred_at" type="datetime-local" required defaultValue={localDateTime()} /></label>
                <label className="wide">Subject<input name="subject" placeholder="Discovery call notes" /></label><label className="wide">Details<textarea name="body" /></label>
                <label>Outcome<input name="outcome" placeholder="Interested, no reply, follow up" /></label><label>Next action<input name="next_action" /></label>
                <button className="btn btn-accent" disabled={busy}>Add to timeline</button>
              </form>}
              <div className="opportunity-record-list interaction-list">{interactions.length === 0 ? <div className="sales-empty"><Icon name="pulse" size={18} /><p>No interactions recorded.</p></div> : interactions.map(item => <article key={item.interaction_id}><div className="sales-activity-icon"><Icon name={item.channel === "email" ? "mail" : item.channel === "phone" ? "phone" : item.channel === "meeting" ? "calendar" : "file"} size={13} /></div><div><b>{item.subject || `${item.direction} ${item.channel}`}</b><p>{item.outcome || item.body || "No additional notes"}</p><small>{readableTime(item.occurred_at)}</small></div><span className="pill">{item.direction}</span></article>)}</div>
            </section>
          )}
        </div>
      </section>
    </div>
  );
}
