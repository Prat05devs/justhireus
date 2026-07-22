# B2B Sales Pipeline Design Context

> Canonical product and design handoff for the B2B sales-intelligence and agency CRM product. The current working name is **JustHireUs**.
>
> Status labels: **confirmed** comes directly from current authoritative project material; **inferred** is a reasoned design implication; **missing** requires a future decision or supplied asset.

## 0. Source Register

This document contains only target-product context. `plan.md` is authoritative for product direction. Supporting material is included only when it directly governs the B2B sales pipeline.

| Source | Classification | Context retained |
|---|---|---|
| `plan.md` | **confirmed — authoritative** | Product goal, target markets, workflows, source policy, data model, scoring, compliance, phases, progress, non-goals and decision log |
| `README.md` | **confirmed — operational** | Web mode, running commands, active B2B capabilities and application architecture |
| `docs/TECH_LEAD_IMPORT.md` | **confirmed — operational** | Import formats, field recognition, offer taxonomy, provenance, freshness and safety behavior |
| `docs/source-adapters.md` | **confirmed — operational** | Source-adapter contract, error boundary, storage boundary and supported-source references |
| `docs/PRODUCTION_RELEASE_ROADMAP.md` | **confirmed — release** | Immutable releases, small core installer, signing, update channels, migrations and release gates |
| `docs/MAINTAINER_RELEASE_CHECKLIST.md` | **confirmed — release** | Verification, privacy, signing and release checks |
| `docs/REPO_PROTECTION.md` | **confirmed — governance** | Protected branches, review and CI expectations |
| `SECURITY.md` | **confirmed — governance** | Sensitive local data and responsible disclosure expectations |
| `CONTRIBUTING.md` | **confirmed — engineering** | Focused changes, compatibility, deterministic tests, privacy, honest UI and restrained dependencies |
| `.github/PULL_REQUEST_TEMPLATE.md` | **confirmed — review** | Test, privacy, licensing and reviewer checks |
| `CLA.md`, `COMMERCIAL_LICENSE.md` | **confirmed — legal** | AGPL community distribution, contributor terms and separate commercial licensing |
| `website/README.md` | **confirmed — marketing surface** | Public website, downloads, counters and feedback infrastructure |
| `.agent/skills/SKILL.md` | **confirmed — design process** | Defines this handoff structure, status labels and specialist routing |

## 1. Context Normalized

- **confirmed:** The product is an international B2B sales-intelligence, opportunity-management and agency CRM platform with the working name **JustHireUs**.
- **confirmed:** The agency sells websites, mobile apps, web apps, custom software, chatbots/AI, automation/integrations, modernization and delivery partnerships at credible scales and budgets.
- **confirmed:** The app discovers or imports recent public buying-intent signals, preserves source evidence, normalizes them into accounts and opportunities, helps the user qualify them, and prepares grounded outreach drafts for human approval.
- **confirmed:** International markets are prioritized for commercial reasons; India remains supported when signals suggest a high-value fit.
- **confirmed:** The agency profile is a one-time setup, subsequently edited only when business facts or preferences change.
- **confirmed:** The product must remain local-first, explainable, source-aware, jurisdiction-aware and human-controlled.
- **confirmed:** The same frontend must work as a browser-accessible local website and in the Tauri desktop shell.
- **confirmed:** `plan.md` is the implementation source of truth for every product workflow and implementation phase.

## 2. Output Intent

- **confirmed:** This file is the canonical context handoff for future product interface, visual system and implementation work.
- **confirmed:** Immediate output is context alignment, not a new interface implementation.
- **confirmed:** The HTML design skill is active for the production React interface.
- **inferred:** Future design work should cover the authenticated product workbench first, not the separate public marketing/download website.
- **inferred:** The Lead Inbox is the most important first design surface because it is where sourced opportunities appear and become actionable.

## 3. Strategic Positioning

### Product promise

**confirmed:** Turn recent, public and imported business-intent signals into traceable sales opportunities and review-ready outreach—without surrendering control to autonomous scraping or sending.

### Positioning pillars

1. **confirmed — Evidence before persuasion:** Every recommendation traces back to a public or user-supplied source.
2. **confirmed — Accounts before contacts:** Establish the company and commercial need before identifying or approaching a person.
3. **confirmed — Broad discovery, focused qualification:** Search across service scales, then prioritize by fit, need, timing and reachability.
4. **confirmed — Human-controlled execution:** The product drafts and organizes; the user reviews, approves and contacts.
5. **confirmed — Local-first intelligence:** Sensitive profiles, notes, drafts and pipeline data remain under the user's control.
6. **confirmed — International commercial focus:** US and Canada first, then the UK/Ireland, western and northern Europe, Australia/New Zealand, with later expansion to Singapore and Gulf markets.

### Differentiation

- **confirmed:** Not a bulk contact database.
- **confirmed:** Not an autonomous cold-email sender.
- **confirmed:** Not a LinkedIn scraper.
- **confirmed:** Not a generic CRM that begins with manually entered contacts.
- **inferred:** It should feel like an evidence-led opportunity desk for a technically capable agency operator.

## 4. Department and Stakeholder Use Cases

### Primary operator

- **confirmed:** Configure the agency once.
- **confirmed:** Launch supported discovery sources or import external datasets.
- **confirmed:** Review fresh signals and their original sources in Lead Inbox.
- **confirmed:** Confirm company identity/domain, reject weak or unsafe data, and promote qualified signals.
- **confirmed:** Audit websites, score opportunities, review case-study matches and generate outreach packages.
- **confirmed:** Track conversations, meetings, proposals, negotiations and outcomes.

### Agency collaborators

- **inferred:** Researcher verifies source evidence, company facts, dates and contacts.
- **inferred:** Sales lead approves positioning, messages and next actions.
- **inferred:** Technical lead validates feasibility, relevant proof and proposed scope.
- **inferred:** Founder or account owner owns the relationship and commercial outcome.

### Maintainers and senior engineering reviewers

- **confirmed:** Need clear domain boundaries, typed contracts, deterministic behavior, explainable decisions, migrations and tests.
- **confirmed:** Need source adapters separated from persistence, stage transitions and scoring.
- **confirmed:** Need backward-compatible local storage and safe releases.

### Prospect

- **confirmed:** Is not a direct user of this application.
- **inferred:** Experiences the product indirectly through accurate, respectful and relevant agency outreach.

## 5. Brand Personality

- **inferred:** Evidence-led, not speculative.
- **inferred:** Capable, not boastful.
- **inferred:** Internationally credible, not regionally narrow.
- **inferred:** Operational and decisive, not frantic.
- **inferred:** Respectful and discreet, not invasive.
- **inferred:** Technically serious, not visually “hacker-like.”
- **inferred:** Calmly ambitious, not filled with exaggerated growth language.

Desired user feelings:

- **inferred:** “I know why this lead is here.”
- **inferred:** “I know what to verify next.”
- **inferred:** “I can act quickly without losing control.”
- **inferred:** “This system will not make claims or contact people behind my back.”

## 6. Verbal Language

### Canonical product terms

- **confirmed:** Agency Profile, Lead Inbox, Account, Signal, Contact, Opportunity, Website Audit, Interaction, Campaign, Source Intent, Import Batch, Case Study, Outreach Package, Suppression.
- **confirmed:** Pipeline stages: discovered, enriched, audited, qualified, drafted, approved, contacted, replied, meeting booked, proposal sent, negotiation, won, lost, nurture, disqualified, do not contact.
- **confirmed:** Offers: Website, Mobile App, Web App, Custom Software, Chatbot/AI, Automation/Integration, Modernization, Delivery Partnership and Unknown.

### Voice rules

- **inferred:** Use concise, direct sentences with specific evidence and next actions.
- **confirmed:** Label estimates, assumptions and hypotheses.
- **confirmed:** Say “budget unknown” unless a source explicitly states a budget.
- **confirmed:** Distinguish discovered facts, inferred needs and user-confirmed facts.
- **inferred:** Prefer “review,” “verify,” “promote,” “source,” “fresh,” “evidence,” and “next action.”
- **confirmed:** Use the canonical B2B sales vocabulary consistently across navigation, actions, records and system messages.
- **confirmed:** Avoid “autopilot,” “ghost,” “stealth,” “mass outreach,” guaranteed results and universal delivery claims.
- **confirmed:** Never imply that the agency has proof, experience or outcomes not represented by approved case studies.

## 7. Visual Language

- **inferred:** A professional international sales workbench with strong information hierarchy, restrained character and visible evidence.
- **inferred:** Source, freshness, confidence and compliance should be visually distinguishable without relying only on color.
- **inferred:** Dense operational screens should remain scannable through spacing, typography, grouping and progressive disclosure.
- **inferred:** Use subtle warmth to avoid a generic enterprise dashboard, but retain the precision expected by a senior software audience.
- **inferred:** Avoid neon “growth hacking,” dark terminal aesthetics, decorative glassmorphism, generic gradient-heavy SaaS styling, noisy emoji decoration and oversized marketing-style hero sections inside the app.
- **inferred:** The implemented forest-and-warm-neutral styling and current font choices form the provisional product system, not yet the legally cleared public brand.
- **missing:** Final art direction, theme behavior and accessibility-tested token palette.

## 8. Logo

- **missing:** Final domain ownership and trademark clearance for the product name and mark. The `.com` is registered; project ownership has not been confirmed.
- **confirmed:** JustHireUs is the current working name.
- **inferred:** The name expresses the desired commercial outcome: businesses choose the agency to design and build their digital product.
- **inferred:** A future mark should communicate finding and qualifying opportunity without surveillance or crosshair symbolism.
- **confirmed:** The interface now includes a provisional code-native compact mark and favicon built around the JustHireUs initials.
- **missing:** Final wordmark, monochrome variant and usage clear-space rules.

## 9. Colour Palette

- **missing:** Approved brand palette and semantic token values.
- **inferred:** The system needs accessible tokens for surface, elevated surface, text, muted text, border, focus, success, warning, destructive, information and selected state.
- **inferred:** Source types and pipeline stages should not each receive arbitrary colors; use a small semantic system with text/icon reinforcement.
- **confirmed:** Compliance or suppression warnings must remain unambiguous and should never be communicated by color alone.

## 10. Typography

- **missing:** Approved brand and product typefaces.
- **inferred:** Product UI needs a highly legible sans-serif for dense records, controls and tables.
- **inferred:** A restrained display face may add character to a small number of headings, provided it does not reduce operational clarity.
- **inferred:** Numeric data, dates, scores and source metadata need stable alignment; tabular numerals are preferred.
- **missing:** Type scale, weights, line heights, fallback stacks and loading strategy.

## 11. Iconography

- **inferred:** Use one consistent outline icon family with a limited set of semantic sizes and stroke weights.
- **inferred:** Icons support labels; they should not replace unfamiliar sales, source or compliance terms.
- **confirmed:** Accessibility names are required for icon-only controls.
- **inferred:** Avoid decorative icons that make the workbench feel playful or gamified.
- **missing:** Approved icon library and custom source/logo treatment.

## 12. Photography

- **inferred:** Photography is unnecessary in the core product workbench.
- **inferred:** The separate marketing site may later use authentic agency/team/work imagery rather than generic stock-office scenes.
- **missing:** Approved photography direction and owned assets.

## 13. Layouts

### Core shell

- **confirmed:** Persistent product navigation, top-level context/actions and a primary working canvas.
- **confirmed:** Must function in both local browser mode and Tauri desktop mode.
- **inferred:** Desktop-first because research and qualification are information-dense, while remaining usable at tablet and narrow laptop widths.

### Lead Inbox

- **confirmed:** Show new searched/imported leads here first.
- **confirmed:** Provide supported source launchers, import entry points, freshness and service filters, source evidence, original links, company identity and promotion/rejection actions.
- **confirmed:** Records lacking a trustworthy date, domain or source need explicit verification states rather than silent promotion.
- **inferred:** Use a master-detail pattern or review drawer so evidence stays visible while the operator qualifies a lead.

### Pipeline

- **confirmed:** Organize accepted opportunities across explicit stage transitions.
- **inferred:** Support list and stage-oriented views only when each preserves source, last action, next action and owner context.

### Campaigns and Audits

- **confirmed:** Campaigns coordinate bounded discovery activity; audits retain immutable evidence and versions.
- **inferred:** Campaign progress should emphasize scope, source, results, failures and review queue—not vanity counts.

### Agency Profile

- **confirmed:** Treat as one-time setup with an obvious edit path, not a recurring onboarding task.
- **inferred:** Separate durable agency facts, service offers, market preferences and approved proof/case studies.

### Responsive behavior

- **inferred:** Collapse secondary navigation and metadata before hiding source evidence or primary actions.
- **inferred:** Drawers become full-screen panels at narrow widths.
- **inferred:** Dense tables need card/list fallbacks or controlled horizontal scrolling with pinned identity/action columns.

## 14. Illustrations

- **inferred:** Do not use illustration as routine decoration in the workbench.
- **inferred:** Empty states may use small, purposeful diagrams or abstract source-to-opportunity motifs.
- **missing:** Illustration style and asset ownership rules.

## 15. Video and Motion

- **inferred:** Motion should clarify state changes: source scan started/completed, record promoted, stage changed, drawer opened and background work progressing.
- **inferred:** Prefer short, interruptible transitions and stable layout over dramatic entrances.
- **confirmed:** Respect reduced-motion preferences.
- **inferred:** Long-running discovery and generation need persistent progress/status messages, cancellation where supported and meaningful completion summaries.
- **missing:** Motion duration and easing tokens.

## 16. Applications

Priority product surfaces:

1. **confirmed:** Agency Profile and one-time setup.
2. **confirmed:** Lead Inbox for discovery results and imported data.
3. **confirmed:** Opportunity review/detail with source evidence.
4. **confirmed:** Sales pipeline and stage history.
5. **confirmed:** Campaigns and Website Audits.
6. **confirmed:** Case studies and future relevance matching.
7. **confirmed:** Contacts, compliance and suppression review.
8. **confirmed:** Outreach package drafting and approval.
9. **confirmed:** Activity, follow-ups and outcome tracking.
10. **confirmed:** Settings, source configuration and health/status.

Separate application:

- **confirmed:** The public Vercel website is a marketing/download surface with different goals and should not dictate the product workbench layout.

## 17. Team Guidelines

- **confirmed:** Read `plan.md` and the relevant contracts before implementation.
- **confirmed:** State the phase and exit criteria; do not mix unrelated roadmap phases.
- **confirmed:** Preserve user changes and existing local data unless an explicit migration says otherwise.
- **confirmed:** Define typed contracts and migrations before feature wiring.
- **confirmed:** Source adapters own external access and parsing, not persistence, stage transitions, scoring or UI policy.
- **confirmed:** Keep deterministic logic testable without external network calls.
- **confirmed:** Do not introduce heavy UI dependencies without a clear maintainability benefit.
- **confirmed:** Update `plan.md` and its Decision Log when a material product decision changes.
- **inferred:** Components should be named by domain purpose rather than visual appearance.
- **inferred:** Centralize tokens, reusable primitives, state semantics and user-facing errors.

## 18. Public Claim Approval Rules

- **confirmed:** Every factual lead claim needs a traceable source or explicit user-provided origin.
- **confirmed:** Budgets, deadlines, locations and contact details must not be invented.
- **confirmed:** Contact data must carry verification/provenance state before use.
- **confirmed:** Generated outreach may cite only approved case studies and accurate agency facts.
- **confirmed:** Do not claim guaranteed delivery, guaranteed outcomes, universal expertise or permission to contact.
- **confirmed:** Product claims such as “local-first” must match actual storage and integration behavior.
- **confirmed:** Do not present disabled, restricted or planned sources as live capabilities.
- **confirmed:** LinkedIn is manual-link/export territory; no LinkedIn scraping claim is permitted.
- **confirmed:** Reddit remains disabled unless commercial/API approval and a new decision are recorded.
- **confirmed:** Every automated or AI-generated recommendation must remain reviewable and editable.

## 19. Copy Bank

### Product description

**inferred:** “Find recent business intent, verify the evidence, and turn the right signals into sales-ready opportunities.”

### Lead Inbox

- **inferred:** Heading: “Lead Inbox”
- **inferred:** Support: “Review fresh signals from supported sources and your imported data.”
- **inferred:** Empty state: “No review-ready signals yet. Run a supported source or import a dataset to begin.”
- **inferred:** Missing date: “Date not verified — confirm freshness before promotion.”
- **inferred:** Unknown budget: “Budget not stated by the source.”
- **inferred:** Promote action: “Promote to opportunity”
- **inferred:** Source action: “Open original source”

### Agency Profile

- **inferred:** Heading: “Agency Profile”
- **inferred:** Support: “Set your capabilities and proof once. Update them whenever your business changes.”

### Evidence and drafting

- **inferred:** “Observed on the source” for direct evidence.
- **inferred:** “Potential need” for a reasoned hypothesis.
- **inferred:** “Verify before outreach” for missing or low-confidence facts.
- **inferred:** “Draft only — review before sending” for generated communication.

### System status

- **inferred:** “Source scan completed: 18 found, 7 ready for review, 11 need verification.”
- **inferred:** “This source is unavailable. No records were imported.”
- **inferred:** “Backend connected” and “Backend unavailable — keep this page open while it reconnects.”

## 20. Campaign Framework

- **confirmed:** A campaign is a bounded discovery or audit effort, not permission for mass messaging.
- **confirmed:** Every campaign should define market, playbook, offer focus, source set, freshness window and review owner.
- **inferred:** Campaign summary should show records discovered, rejected, needing verification, promoted and source failures.
- **confirmed:** Playbook A, Website and Conversion work, is the first commercial focus.
- **confirmed:** Additional playbooks cover Product/Software, public RFP/Procurement and Agency Partnerships.
- **confirmed:** Campaign results still pass the same quality, suppression, scoring and human-approval gates.

## 21. Publishing Checklist

Before shipping product UI, copy, source behavior or public documentation:

- [ ] The work follows the current phase and `plan.md` decision log.
- [ ] Active UI uses the canonical B2B sales terminology defined in this document.
- [ ] Agency setup is presented as one-time configuration with later editing.
- [ ] Source attribution and original links remain visible.
- [ ] Freshness follows the maximum 60-day policy and distinguishes hot/fresh/recent.
- [ ] Missing dates, budgets, domains and contacts are explicit.
- [ ] Disabled/restricted sources are not presented as active.
- [ ] No LinkedIn scraping, CAPTCHA bypass, purchased lists or autonomous mass outreach is implied.
- [ ] Generated claims use only approved agency facts and case studies.
- [ ] Human review and suppression/opt-out behavior are clear.
- [ ] Keyboard, focus, contrast, labels and reduced motion have been checked.
- [ ] Browser and Tauri layouts have been verified at representative widths.
- [ ] Frontend typecheck/tests/build and relevant backend tests pass.
- [ ] Storage migrations preserve existing local data.
- [ ] No secrets, tokens, private databases or prospect data enter the repository.
- [ ] Licensing and source terms permit the released behavior.

## 22. Final Brand Standard

The current standard is a behavior-led product identity:

- **confirmed:** Evidence is visible.
- **confirmed:** Sources and dates are never obscured.
- **confirmed:** Automation is bounded and supervised.
- **confirmed:** Claims are grounded.
- **confirmed:** Compliance states are first-class.
- **confirmed:** The product works locally in browser and desktop modes.
- **inferred:** The interface communicates calm control, technical credibility and commercial momentum.
- **inferred:** Visual character supports the work; it does not compete with the evidence.

This is sufficient to guide information architecture and interaction decisions. The implemented system is a complete provisional product interface, while final public brand clearance and identity documentation remain **missing**.

## 23. Routing Plan

Future design work should proceed in this order unless the task scope says otherwise:

1. **confirmed:** Reconcile the active screen inventory and user flows against this file and `plan.md`.
2. **inferred:** Establish the visual-language system after the final or provisional brand direction is chosen.
3. **inferred:** Define accessible tokens and reusable component states.
4. **inferred:** Apply the system to the product shell and Lead Inbox first, then pipeline, campaigns/audits, profile and later-phase screens.
5. **inferred:** Run a design-quality and responsive/accessibility review before calling the interface complete.
6. **confirmed:** Use the HTML design skill to implement and verify the active React interface against this context.

## 24. Open Questions

- **missing:** Does the project owner control `justhireus.com`, which registry data shows was registered on 2026-05-14?
- **missing:** Is JustHireUs approved as the final public product name after a formal trademark search?
- **missing:** What is the agency's approved public name, description, location and contact identity?
- **missing:** Which completed projects can become approved case studies, and which outcomes may be claimed?
- **missing:** Is a light-only product acceptable initially, or must the design system support dark mode?
- **missing:** Which visual direction, palette and typography should become the brand standard?
- **missing:** Should the first full interface pass prioritize Lead Inbox alone or the entire active sales shell?
- **missing:** Which countries need localization, date/currency formatting or jurisdiction notices in the first release?
- **missing:** What ownership/assignment model is needed when multiple agency collaborators use the same local workspace?

These questions do not block continued product engineering under `plan.md`; they block only decisions that would prematurely hard-code the final identity or team workflow.

## 25. Design Change Log

### 2026-07-22 — Initial canonical handoff

- **confirmed:** Established `plan.md` as the product authority.
- **confirmed:** Limited the design handoff to the target B2B sales pipeline and its governing product documentation.
- **confirmed:** Captured the sales workflow, market priorities, source permissions, freshness policy, stage model, claim rules, engineering constraints and release expectations.
- **inferred:** Defined initial product personality, experience principles, layout direction and copy guidance without treating current implementation styling as final brand approval.
- **missing:** Recorded the brand identity and operational decisions still needed.
- **confirmed:** No child design or HTML implementation skill was invoked during this context pass.

### 2026-07-22 — Context normalization

- **confirmed:** The document is a standalone specification for the B2B sales-intelligence and agency CRM product.
- **confirmed:** JustHireUs is the current working name.

### 2026-07-22 — HTML interface implementation resumed

- **confirmed:** Applied the design context to the production React interface rather than a disconnected static mockup.
- **confirmed:** Established the forest-and-warm-neutral visual system, sales-only wayfinding, source-first Lead Inbox hierarchy, responsive shell and Pretext-backed text measurement.
- **confirmed:** Replaced the reachable legacy hiring settings with a B2B workspace configuration surface for local AI settings, source-policy visibility and one-time agency setup guidance.
- **confirmed:** Added the provisional JustHireUs compact mark and favicon; final domain and trademark clearance remain pending.
