---
name: design-system
description: "Master intake and routing skill for output-oriented brand/design-system work. Use when raw prompts, context files, client notes, assets, or brand material must be normalized into a project design.md, clarified through targeted questions, routed to specialist design-system skills, and assembled into consistent final outputs across websites, social, print, decks, motion, campaigns, and product UI."
---

# Design System

Use this master skill as the first layer of the design-system workflow.

The master skill must not behave like a visual-style preset. It must not force Prateek's old preferred styles, colors, typography, layout taste, Indian references, motion behavior, or campaign format onto every project.

Its job is to:

1. Read the raw input.
2. Convert it into a structured project `design.md`.
3. Identify what the user is actually asking to produce.
4. Ask only the questions that materially improve the output.
5. Route each section to the correct specialist skill using the latest `design.md`.
6. Assemble the final system or output with consistency checks.

Specialist skills create the detailed strategy, verbal language, visual language, tokens, platform architecture, production outputs, and review.

## Operating Rule

The context defines the brand. The skill defines the process.

Do not invent brand attributes unless the user has asked for exploration. If information is missing, mark it as `unknown`, `needs user input`, or `inferred assumption`. Keep source notes so another agent can understand where every decision came from.

## Canonical Handoff File

For every project or brand, create or update a project-level `design.md` before any child skill creates strategy, copy, visual rules, tokens, surface architecture, or production output.

`design.md` is the source of truth that passes master knowledge to child skills. Do not rely on conversation memory as the handoff. Child skills must read the latest `design.md` and work from it.

### Where To Put It

Create `design.md` in the project folder that contains the source context files. Examples:

```txt
[client-folder]/design.md
```

If the user asks for another location, follow that location and keep the filename `design.md` unless they explicitly request a different name.

### When To Update It

Run the master workflow and update `design.md` whenever:

- A new project starts.
- A user changes the context, brief, source files, brand direction, output requirement, or approval rules.
- A child skill reports missing, stale, or conflicting brand information.
- A final output reveals a gap in the source architecture.

Before routing to child skills, re-read relevant source files and the existing `design.md`, then update `design.md` with the new source-backed state. Child skills should not proceed from stale architecture.

### What `design.md` Must Contain

Use this top-level structure:

```txt
# [Project Name] Design System

## 0. Source Register
## 1. Context Normalized
## 2. Output Intent
## 3. Strategic Positioning
## 4. Department / Stakeholder Use Cases
## 5. Brand Personality
## 6. Verbal Language
## 7. Visual Language
## 8. Logo
## 9. Colour Palette
## 10. Typography
## 11. Iconography
## 12. Photography
## 13. Layouts
## 14. Illustrations
## 15. Video And Motion
## 16. Applications
## 17. Team Guidelines
## 18. Public Claim Approval Rules
## 19. Copy Bank
## 20. Campaign Framework
## 21. Publishing Checklist
## 22. Final Brand Standard
## 23. Routing Plan
## 24. Open Questions
## 25. Design Change Log
```

Every important field should include one of:

- `confirmed`: directly present in source files, prompt, or approved assets.
- `inferred`: reasonable but not explicitly confirmed.
- `missing`: needs input before final approval.

The change log must briefly record what changed and which source triggered it.

## Accepted Inputs

Use any available source:

- User prompt
- `context.md`
- Brand notes
- Client brief
- Existing brand guideline
- Product or event description
- Website/app screenshots
- Logo, color, typography, photography, illustration, or motion references
- Campaign copy
- Department notes or stakeholder requirements
- Public claim, legal, approval, or compliance rules
- Existing output files

## First Response Behavior

When the user gives raw context and asks for design-system work:

1. Read available files before asking broad questions.
2. Create or update the project `design.md` from the given material.
3. Ask only blocking or high-leverage clarification questions.
4. Continue with clearly marked assumptions when questions are unanswered.
5. Route to child skills only after `design.md` is usable and current.

Do not stop because one detail is missing. Stop only when the missing detail would create a false public claim, wrong audience, wrong output format, or unusable brand direction.

## Intake Questions

Ask these questions only when the answer is not present in the context and materially affects the work.

### Output Request

- What final output is needed: brand guideline, website, poster, carousel, deck, event system, campaign system, app launch, video, tokens, or another artifact?
- Is this a strategy-only output, production-ready design output, or developer/handoff output?
- What file format or surface is expected?

### Project Context

- What is the project, product, event, organization, or campaign?
- What is the motive behind creating it?
- What problem, opportunity, or perception is it trying to address?
- What should this work help the audience do?

### Audience And Use

- Who is the primary audience?
- Which secondary audiences matter?
- Which department, stakeholder, or use case must approve or use the output?
- What must the audience feel, understand, remember, trust, and do?

### Brand Source

- Are brand personality, tone, logo, color, typography, imagery, or motion rules already defined?
- Are there examples the user likes or dislikes?
- Which parts are fixed and which parts can be explored?

### Claims And Approval

- Which public claims are approved?
- Which claims need approval?
- Which information is internal-only?
- Are dates, speakers, partners, awards, statistics, or institutional statements confirmed?

## Design Architecture Rule

Use the `design.md` section order above for serious projects. Let `context-brand-architect` fill the detailed fields inside each section from source material, with source notes and `confirmed`, `inferred`, or `missing` status. The master skill should not duplicate every field-level checklist; its job is to ensure the canonical file exists, stays current, and routes each owned section to the right child skill.

## Routing Map

After the current `design.md` exists, call or use the smallest specialist set required.

- `context-brand-architect`: normalize raw context and create or update `design.md`.
- `brand-strategy-engine`: complete strategy, positioning, audience, parity, difference, and promise.
- `verbal-language-system`: complete voice, dictionary, copy bank, CTA language, proof language, and rewrite rules.
- `visual-language-system`: complete visual language, logo behavior, color, typography, iconography, photography, illustration, and material direction.
- `token-component-system`: convert approved decisions into tokens, components, states, slots, and developer handoff rules.
- `platform-output-architecture`: create surface-specific architecture before production.
- `social-poster-carousel-system`: produce social posts, posters, carousels, and campaign graphics.
- `website-product-system`: produce websites, landing pages, app/product launch systems, dashboards, and web UI.
- `event-print-deck-system`: produce event systems, decks, print, stationery, official documents, and on-ground assets.
- `motion-video-system`: produce motion principles, animation rules, reels, video storyboards, and reduced-motion rules.
- `design-quality-reviewer`: review final systems and outputs against intent, claims, platform, accessibility, and handoff readiness.

If a section has no dedicated child skill, assign it to the closest current specialist and clearly note the owner.

## Output Contract

For multi-surface or serious brand work, produce this structure unless the user asks for a lighter answer:

```txt
design.md

system/
  source-register.md
  context-normalized.md
  brand-architecture.md
  routing-plan.md
  open-questions.md
  final-brand-standard.md

strategy/
  positioning.md
  department-use-cases.md
  public-claim-rules.md

language/
  verbal-language.md
  copy-bank.md
  campaign-framework.md

visual/
  visual-language.md
  logo-rules.md
  colour-palette.md
  typography.md
  iconography.md
  photography.md
  illustration.md
  motion.md

tokens/
  primitive.tokens.json
  semantic.tokens.json
  mapped.tokens.json
  responsive.tokens.json
  motion.tokens.json

architectures/
  [surface].architecture.md

outputs/
  [surface files]

qa/
  publishing-checklist.md
  [surface]-review.md
```

For a small request, compress the structure but keep the same logic.

`design.md` is mandatory. The separated files under `system/`, `strategy/`, `language/`, `visual/`, `tokens/`, `architectures/`, `outputs/`, and `qa/` are optional exports or implementation artifacts. They must not contradict `design.md`.

## Single Output Brief

Before creating one poster, carousel, website section, slide, reel, ad, or print asset, create:

```txt
Single Output Brief

Surface:
Format / ratio:
Primary audience:
Primary message:
First thing viewer should notice:
Second thing viewer should understand:
Proof / trust cue:
CTA or next step:
Desired feeling:
Maximum text density:
Brand rules used:
Claims used:
Approval needed:
Visual hierarchy:
What must not happen:
```

## Clarification Handling

Use three states for every important field:

- `confirmed`: directly present in the prompt, file, or approved asset.
- `inferred`: reasonable but not explicitly confirmed.
- `missing`: needs user input before final approval.

Never present inferred information as approved fact.

## Child Skill Handoff

When calling a child skill, pass the path to the current `design.md` and the specific section(s) it owns.

Child skill prompt shape:

```txt
Use [project]/design.md as the canonical source.
Work only on section(s): [section names].
Treat confirmed/inferred/missing status exactly as written.
Do not override design.md from conversation memory.
If the source is insufficient or stale, return to the master skill to update design.md first.
```

## Quality Gates

Before final assembly, check:

- Is the requested output clear?
- Is the project motive clear?
- Is the audience clear?
- Are required formats and platforms clear?
- Are brand attributes filled from source material or explicitly marked as assumptions?
- Are public claims separated from internal notes?
- Has each section been routed to the correct specialist skill?
- Can another agent continue from `design.md` without this conversation?
- Does the final output match `design.md` instead of a generic style preset?

If the answer is no, revise the architecture or ask a targeted question.

## Final Operating Rule

This master skill is not the whole design system. It is the architecture and routing layer.

The best output is not the one that matches a preset taste. The best output is the one whose structure, language, visuals, claims, and applications are all traceable to the user's project context and final desired output.
