# JustHireUs

JustHireUs is a local-first B2B sales intelligence and agency CRM workspace for finding, reviewing, qualifying, and managing software-project opportunities.

The active product is designed for software and design agencies that deliver websites, applications, custom software, automation, chatbots, and product-engineering work.

## Current workflow

```text
Agency Profile
  -> supported source discovery or structured import
  -> Lead Inbox review
  -> account and opportunity qualification
  -> website and product evidence
  -> human-approved outreach preparation
  -> pipeline and activity tracking
```

`plan.md` is the product source of truth. `design.md` defines the active interface direction.

## Run as a local website

Requirements:

- Node.js compatible with Vite 8
- Python 3.13 virtual environment in `backend/.venv`

Install frontend dependencies:

```bash
npm install
```

Start the frontend and local FastAPI backend together:

```bash
npm run web:dev
```

Open <http://127.0.0.1:1420> and press `Ctrl+C` to stop both processes.

## Verification

```bash
npm run typecheck
npm test
npm run build
backend/.venv/bin/python -m pytest backend/tests
```

## Repository identity

This checkout intentionally has no Git remote, deployment integration, release updater endpoint, sponsor account, or external support link. Any future repository, release, or deployment integration must use infrastructure controlled by the current project maintainers.

## Local data and secrets

Local databases, environment files, API keys, generated documents, build outputs, and app-data directories are ignored by Git. Never commit prospect data or credentials.

## License and attribution

The project is distributed under AGPL-3.0-only. See `LICENSE` and `NOTICE`. Original copyright notices retained in inherited source files are legal attribution only and do not indicate an operational connection or endorsement.
