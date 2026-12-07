# Tariffic

A finance workspace for a manufacturer importing parts, building vehicles, and selling to dealers. You are the CFO. Tariffs & Accounting, Sourcing, and Contract Review investigate; you approve consequential actions.

The demo customer is **Voltline Motors**, building the **V1** from imported steel, batteries, tires and glass. Rates, suppliers, contracts and transactions are fictional. The vehicle is a fixed-camera layered scene based on the supplied reference.

## Screenshots

**Workspace:** landed cost, import duty and margin per vehicle, with an explorable part-by-part view of the V1.

![Tariffic workspace showing the Battery pack under the tariff increase scenario](docs/screenshots/readme-workspace.webp)

**Agents:** a recorded agent run audits the Battery pack and hands the CFO three proposals. Nothing executes without approval.

![Tariffic agents panel with pipeline steps and a pending CFO decision](docs/screenshots/readme-agents-review.webp)

**Decisions:** every proposal shows its before/after ledger effect, verification checks and saved source evidence.

![Decisions queue showing the nonrefundable portion correction](docs/screenshots/readme-decisions.webp)

## Open the demo

Run `./run.sh`, then open **http://127.0.0.1:8010**. Python 3.11+ and Node 18+ are required. The script installs dependencies only when absent, builds the interface and starts the local app. Recorded mode makes no external requests.

For a fresh checkout, copy `.env.example` to `.env` if you want Live mode or Apify. Put credentials only in that ignored local file. Use a model ID available to your Anthropic account. The app also supports existing `LLM_FAST_MODEL` and `LLM_MODEL` settings. CREAO is not used.

This worktree reuses the original checkout’s installed Python and Node dependencies through ignored local symlinks. A fresh clone installs its own dependencies. The original checkout and `main` remain separate.

## Read next

- [Teammate overview](TEAM_OVERVIEW.md): final platform capabilities, tabs, agents, demo figures and limits.
- [Demo playbook](docs/PLAYBOOK.md): the walkthrough and expected amounts.
- [Status and files](LOCAL_STATUS_REPORT.md): verified behavior and remaining limits.
- [Engineering handover](HANDOVER.md): architecture, controls and commands.
- [Reuse review](docs/REUSE.md): what came from the previous project.

## Verify

`python -m pytest tests -q` runs isolated offline tests. `npm run build` in `frontend` checks TypeScript and builds the UI. No test launches a paid model or Actor.

SQLite under `.local/tariffic` holds the durable record. Replays create fresh ledger worlds without deleting prior observations, evidence or rule history. History can include earlier encounters. Keep the application bound to loopback: this demo has no production sign-in or tenant isolation.

For repeatable demos, use [the four verified flows](docs/DEMO_FLOWS.md). Start fresh resets the current demo; Repeat with learned rules retains your selected permissions.
