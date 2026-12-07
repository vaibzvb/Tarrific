# Tariffic files

This branch replaces the legacy application rather than layering a new interface over it. Git history retains the old code; the separate `main` checkout is preserved.

| Files | What they contain |
| --- | --- |
| `tariffic/` | Fresh API, monetary calculations, evidence, workflows, durable store, bounded agents and reference imports. |
| `fixtures/world.json` | Newly written Voltline EV records and source documents. No coffee transactions, legacy answer keys or preapproved rules. |
| `frontend/src/` | New app shell, separate pages/context/shared components, and registered car scene. |
| `frontend/public/car/` | Body plate, transparent component atlas and assembled car. |
| `frontend/public/fonts/` | Local Inter variable font and OFL license. |
| `tests/` |77 isolated financial, provider, source and workflow regression tests. |
| `docs/PLAYBOOK.md` | User-facing walkthrough. |
| `docs/REUSE.md` | Reviewed source patterns and lineage. |
| `docs/IMAGE_ASSETS.md`, `docs/reference/` | Artwork prompt/provenance record and supplied reference. |
| `docs/LIVE_VERIFICATION.json` | Bounded live verification results, including the initial blocked attempt. |
| `HANDOVER.md`, `LOCAL_STATUS_REPORT.md` | Engineering map, verified behavior and limits. |
| `run.sh`, `requirements.txt`, `frontend/package*.json` | Launch/build setup and dependencies. |

Ignored local files include `.env`, `env`, `.local/`, build output, caches and dependency folders/symlinks. The current durable store lives at `.local/tariffic/tariffic.sqlite3`; Beancount is generated alongside it. Secrets and local decisions are not part of the commit.

Follow-up additions: `AgentCompanion.tsx`, `agentState.ts`, `SupplierCards.tsx`, `sceneParts.ts`, `agent.css`, frontend assert checks, `tests/test_agent_visibility.py`, personal-Actor validation in `sources.py`, and `docs/APIFY_VERIFICATION.json`. Private credentials and the imported runtime snapshot remain ignored.


## Live walkthrough and clean-start update

Live mode is available again; the Workspace selector offers Live Claude and Recorded. Start fresh in the global header clears current cases and preview settings, restores China, retires prior automatic authorizations and starts a fresh ledger epoch. Earlier audit records, source snapshots, credentials and Apify spending history are retained. The reset refuses to interrupt a queued/running agent. Repeat with learned rules retains current permissions and remains a separate action.

Four exact walkthroughs, explanations and expected figures are in docs/DEMO_FLOWS.md, with independent Recorded and mocked Live regression cases in tests/test_demo_flows.py. All 90 backend checks and frontend build/state checks pass. One bounded real Live Sourcing check used two responses and reached review with985.00 savings; see docs/DEMO_LIVE_VERIFICATION.json. No Apify launch was made. Browser checks cover review, objections, amendment20500, supplier simulation/decline and rule preview; financial approval/automatic execution were checked in isolated ledgers rather than repeated in the shared browser.

A final-response calculation can now receive a factual bounded handoff once every required calculation is verified; no extra model call is made. Missing calculations still block. Navigation minimizes the floating agent panel so it cannot cover the decision queue, and its review links follow the selected pending proposal.
