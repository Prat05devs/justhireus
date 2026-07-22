# Contributing to JustHireUs

Keep changes aligned with `plan.md`, preserve source evidence, and never add automated outreach without an explicit approval gate.

Before submitting changes, run:

```bash
npm run typecheck
npm test
npm run build
backend/.venv/bin/python -m pytest backend/tests
```

Do not commit API keys, cookies, local databases, prospect data, generated documents, release signing material, or deployment credentials.

Contributions are distributed under AGPL-3.0-only. See `LICENSE` and `NOTICE`.
