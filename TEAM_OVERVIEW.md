# Tariffic — teammate overview

Final implemented platform summary · October 25, 2026

Implementation baseline: `336c97c`, on branch `codex/tariffic-ev-rebuild`.

## 1. What we built

**Tariffic helps a small manufacturer understand tariff changes, protect margins, evaluate sourcing alternatives, and handle refunds without a full finance team.**

The user acts as the CFO. Three agents investigate a situation and bring back supported proposals. The CFO can challenge the answer, provide evidence, approve it, decline it, or explicitly authorize a narrowly defined future action.

Our fictional customer is **Voltline Motors**, which imports steel, battery packs, tires and glass to build the **V1** vehicle and sell it to business customers/dealers. This is our example manufacturer, not a Tesla integration. All rates, quotes, contracts and transactions in the financial demo are synthetic.

The product’s visible loop is:

**Explore the vehicle → simulate an impact → ask the agents to investigate → inspect the proposal and evidence → challenge or approve → see the resulting record in History.**

The repeat case adds one more step: **explicitly authorize a rule → independently verify a new invoice → execute under that rule and record the authorization used.**

## 2. Current running state

At the time of this summary, the local app was reachable at **http://127.0.0.1:8010**. China / Battery A was the approved starting supplier. Live mode was configured with Claude, and there were zero current cases, pending decisions or visible automatic permissions. The saved Apify source and remaining spending budget were retained.

The interface has three main tabs—**Workspace, Decisions and History**—plus **Rules & sources** in secondary navigation. **Start fresh** is available in the global header.

## 3. Workspace

This is the vehicle explorer and the starting point for investigations.

### Vehicle and financial view

- A pearl-white V1 on a navy studio background, with an exploded canopy, battery and wheels.
- Select steel/chassis, battery, tires or glass using the vehicle or the component selectors.
- Ten accessible interaction regions include the hood, body panels, door, rear wing, canopy, battery and both visible wheels. Several visual regions belong to the same financial component: hood, door and wing all select steel.
- Floating components lift and brighten on hover or keyboard focus; other components dim. Hit regions move with the artwork.
- The explosion slider spans **0–1.55**, with **Closed** and **Reference** presets.
- Three summary figures show landed cost per vehicle, import duty per vehicle and margin at the **$20,000 reference selling price**.

The artwork is a fixed-camera layered scene, not a rotatable CAD model. Desktop browsers are the delivery target.

### Component inspector

The right panel scrolls independently and shows:

- Component SKU, quantity and units per vehicle.
- Supplier name, country flag, location and saved-quote details.
- FOB price, duty rate, duty amount, freight and landed cost.
- Specifications and a copyable demo HTS classification.
- Editable FOB assumptions and annual vehicle volume.
- Supplier comparison cards, qualification, projected savings and an explicit **Simulate switch** action.
- An explanation when an incompatible supplier is excluded.

Changing a supplier, price, volume, selection or explosion setting does not call Claude. Monetary previews use the shared calculation service. Manual prices remain assumptions and cannot authorize a battery purchase without a matching supported quote.

### Scenarios and actions

| Control | Behavior |
| --- | --- |
| **Baseline** | Shows the original prospective component rates and cost. |
| **Tariff increase** | Applies the fictional battery rate increase from 10% to 20%. |
| **Refund review** | Selects the historical refund workflow. Preview edits do not change historical records. |
| **Record & audit** | Records the current scenario and starts the relevant agent workflow. |
| **Mark for review** | Starts the same relevant workflow with a separately recorded review intent. It is not an approval or a cheaper processing path. |
| **Agent mode** | Selects Live Claude or Recorded tools. Live is available again. |
| **Small reset icon** | Resets preview controls; it does not undo an approved supplier switch or erase cases. |

Routing is currently defined: refund scenario starts refund reconciliation; a changed battery supplier starts sourcing; otherwise the action starts tariff/forecast/contract review. Supplier comparisons exist for all four components; the complete procurement approval flow is built around the battery example.

## 4. Decisions

This is the human-in-the-loop workspace. A queue lists proposals and their status, amount and version. Opening one shows:

- What will happen and the amount.
- Why it is recommended.
- Before and after values.
- Verification checks and calculation details.
- Source documents saved with that proposal version.
- The objection, original proposal and linked replacement when a revision exists.
- Case activity, including actual tools, public findings and review events.

### CFO controls

| Action | What it does |
| --- | --- |
| **Approve once** | Approves the displayed version after gateway checks. Depending on the proposal, it saves a forecast, pricing record, purchase request or journal entry. |
| **Request revision** | Records an objection and an optional document from the controlled evidence catalog. The original is preserved and a linked replacement is calculated. |
| **Accept explanation** | Explicitly withdraws a supported human objection and creates a new approvable version. It does not approve or post by itself. |
| **Close case without action** | Declines the pending proposal without executing it. |
| **Allow similar cases** | Opens the proposed future permission, scope, monetary cap and real matcher regression results. |
| **Approve & activate rule** | Approves the reviewed credit and explicitly grants the displayed future permission. |
| **Confirm $0 & close** | Closes a supported zero settlement without creating a zero journal entry. |
| **Request correction** | Creates a linked correcting proposal for an already posted action. It does not edit the original journal. |

An unsupported objection keeps the supported amount and blocks approval until resolved. Valid applicable evidence can change the calculation. Approval uses a specific version; stale versions or changed dependencies are rejected. Approving a supplier change invalidates dependent forecast and dealer proposals and produces linked recalculations.

Revision handling uses deterministic evidence validation and recalculation. It does not start a new Claude conversation for every objection. The activity panel identifies these as CFO actions.

## 5. History

History has two views:

**Activity** shows the case and decision timeline. **Include earlier encounters** exposes archived runs and saved proposals after replay or Start fresh.

**Ledger** shows committed accounting entries, their accounts and amounts, balance/export status and the generated Beancount output. A clean world still contains the fictional opening historical receivable booking; it is not an empty accounting universe.

The audit trail connects inputs, source versions, tool actions, calculations, proposal versions, objections, revisions, approvals or rule authorizations, and resulting records. Human approval is distinguished from **Executed under your rule**, which carries the authorization ID.

SQLite is the authoritative store. Audit events, proposals, committed actions and journal records are retained rather than silently rewritten. Action, accounting records and their audit event commit together. Duplicate business-event/action identities prevent repeated posting. A failed Beancount export can be recovered without posting the action again.

This is a local application audit trail. It is not a claim of regulatory certification or independent document-signature authentication.

## 6. Rules & sources

### Approved rules

Shows current explicit automatic permissions, their scope, cap and status, with **Revoke authorization**. The implemented repeat authorization is for independently checked Dealer A refund invoices, capped at **$2,000 per case**.

The rule pins the controlling contract’s identity, version and hash, formula, customer, dates, evidence requirements and permitted action. Each new invoice is checked independently; a different invoice hash does not invalidate the underlying contract permission.

Wrong parties, an excessive amount, changed controlling evidence, unresolved objections, revoked permission or a duplicate action stop automatic execution.

“Learning” currently means durable observations and explicit, reviewed authorization rules. A successful case alone does not grant permission, and the model is not being retrained.

### Encounter controls and reset behavior

| Control | Cases/ledger | Existing permissions | Browser preview |
| --- | --- | --- | --- |
| **Start fresh** in the header | Starts a fresh world; archives previous records and restores China. | Revokes prior permissions and clears the current rule list. | Clears saved Tariffic preferences and returns to defaults. |
| **First encounter · no rules** | Starts a new demo ledger/world. | Retains permission history but does not execute under those rules in this encounter. | Preferences can remain. |
| **Repeat with learned rules** | Starts a new demo ledger/world. | Reuses current authorized rules after independent verification. | Preferences can remain. |
| **Check the new $600 invoice** | Creates the independent repeat case. | Executes only if the current world and matching rule authorize it. | No supplier switch is required. |

**Do not use Start fresh between authorizing a rule and demonstrating its repeat. Use Repeat with learned rules.**

Start fresh preserves credentials, source snapshots, Apify spending history and earlier audit records. It refuses to interrupt a queued/running agent. The $600 repeat button intentionally uses Recorded verification to avoid another paid request.

### Apify policy bulletin watch

The user’s custom Apify Actor is connected. Its reviewed build extracts **page headings only**, so we use it to watch an approved official CBP bulletin for changes.

- **Refresh references** explicitly starts the bounded import; opening a tab or replaying a demo does not scrape.
- Robots rules and a no-redirect preflight are checked. Returned headings must match the directly checked official page.
- Immutable observations retain the URL, retrieval time, hash, Actor/build, run and dataset IDs, and first/unchanged/changed status.
- Publication date and retrieval time are separate. If publication metadata is absent, the app says it was not supplied.
- The existing saved source can be reviewed without fetching again.
- One approved URL, a 60-second Actor timeout and a **$1 total verification budget** bound the demo integration. Launch outcomes and reservations are retained; uncertain launches are not automatically retried.

One real import succeeded, costing approximately **$0.000093**, with approximately **$0.999907** remaining. Public headings flag a policy review; they do not establish tariff rates, replace transaction evidence, activate a rule or refresh supplier quotes. The Actor does not return full policy text or its final URL, so the observation is explicitly treated as discovery evidence matched against a preflight.

### Agent connections

Shows the configured Claude/Anthropic runtime and the three agent roles. **Claude is the implemented Live runtime. CREAO is not active in this build.** Credentials remain in the ignored local `.env` and are not displayed.

## 7. The three agents and visible pipeline

| Agent in the UI | Responsibility | Typical output |
| --- | --- | --- |
| **Record & audit agent** | Tariff-cost calculations, forecast effects, refund principal/interest reconciliation and accounting allocations. | Forecast and journal proposals with checked amounts and records. |
| **Sourcing agent** | Qualified battery quote, V1 compatibility, FOB, freight and duties. | Supported supplier recommendation and local purchase-request proposal. |
| **Contract review agent** | Dealer terms, amendments, waivers, parties, dates and coverage. | Dealer-price/credit proposal or an unresolved question for the CFO. |

The workflow coordinator selects the relevant roles. Within a bounded Live tool loop, Claude can choose to inspect records/evidence, invoke permitted calculations, record a nonbinding finding and hand off. Required calculations must complete before proposals are created. It has no posting, approval or rule-activation tool.

The on-screen companion appears during meaningful actions and reports actual persisted events. Its pipeline is **Record request → Read evidence → Check numbers → Prepare proposal → CFO decision**. Each agent can be queued, working, done, not needed or stopped. Review/revision links lead to the relevant proposal. Navigation minimizes the panel so it does not cover the decision queue.

Live is bounded to two model responses per worker, six per investigation, with no automatic provider retries. If every required calculation finishes on the final response, the system can record a factual handoff without another call. Missing calculations or provider failures stop the run rather than inventing success.

Recorded mode uses the same tool dispatcher, financial calculations and controls with a saved orchestration sequence. Preview/view actions are labeled separately and use no model credits. The activity view shows public findings and actions, not private model reasoning or invented progress.

## 8. Financial examples and expected figures

The world contains ten historical vehicles—six sold and four in inventory—and ten planned vehicles. The reference selling price is $20,000 per vehicle.

| Result | Expected amount |
| --- | ---: |
| Baseline vehicle cost / margin | $16,550 / $3,450 |
| Cost / margin after battery tariff increase | $17,350 / $2,650 |
| Added cost for ten planned vehicles | $8,000 |
| China battery: $8,000 FOB + $1,600 duty + $300 freight | $9,900 |
| Korea battery: $8,300 FOB + $415 duty + $200 freight | $8,915 |
| Sourcing savings per vehicle / ten-vehicle batch | $985 / $9,850 |
| Vehicle cost / margin with Korea | $16,365 / $3,635 |
| Projected sourcing savings at 1,000 vehicles/year | $985,000 |
| Dealer A tariff-adjusted price under China | $20,800 |
| Dealer B fixed price / with matching capped amendment | $20,000 / $20,500 |
| Refund principal / separate interest | $8,000 / $200 |
| Correct the overstated booked $10,000 receivable | $2,000 correction |
| Historical refund allocation: COGS benefit / inventory reduction | $4,800 / $3,200 |
| Dealer A reviewed credit / later independent invoice | $1,600 / $600 |

The tariff refund is not recognized twice: the correction removes the nonrefundable amount, inventory receives its share, and the cash receipt clears the eligible receivable with interest separate. Dealer credits are separate accounting actions.

Dealer A permits actual-duty adjustments; Dealer B has fixed pricing until an applicable amendment supports a change. After a Korea supplier approval, pending dealer proposals recalculate: Dealer A becomes **$19,615** and Dealer B **$20,000**. That follows the duty clause; it is not the $985 total landed-cost saving applied to a dealer invoice.

Additional supported evidence paths include a wrong-party waiver that fails, an exact Dealer B waiver allowing reviewed $0 closure, and a consumption correction from six to seven sold vehicles. The latter preserves the $8,000 principal, changes the allocation to **$5,600 COGS / $2,400 inventory**, and creates an **$800 correcting reclassification** if the original allocation was posted.

## 9. The four recommended demo stories

1. **Unsupported pressure:** Ask to add $800 to Dealer B without evidence. The proposal remains $20,000, preserves the objection and blocks approval until the human resolves it.
2. **New evidence changes the answer:** Supply Dealer B’s matching amendment. The replacement becomes $20,500 because the amendment caps the adjustment at $500.
3. **China to Korea:** Simulate the qualified battery, investigate $985 savings, then approve a local request or decline without execution. The cheaper incompatible battery is excluded.
4. **Explicit authorization, then reduced approvals:** Review Dealer A’s $1,600 credit and authorize the $2,000-capped rule. The later independently verified $600 invoice executes under that rule.

Use [the exact click-by-click guide](docs/DEMO_FLOWS.md) for wording, buttons, expected figures and the explanation for each step. Start fresh before each story, except between authorization and its repeat.

## 10. What is implemented, and the limits

Implemented: the desktop vehicle explorer, component/supplier previews, all three scoped agent roles, Live/Recorded modes, visible pipeline, human review/revision/decline, versioned proposals, evidence checks, corrected postings, durable narrow authorization, revocation, audit history, accounting export, clean reset and the bounded Apify headings watch.

Current limits:

- Financial data and documents come from newly written EV fixtures and saved local records. There are no live ERP, Customs account, bank or supplier-catalog connections.
- Evidence selection is a controlled catalog. Arbitrary document-upload understanding and independent signature authentication are not implemented.
- Supplier qualification and tariff rates are synthetic saved facts. The app does not perform open-ended supplier discovery or production tariff classification.
- Approved actions stay local. No dealer invoice, supplier order, payment or bank transaction is transmitted.
- Automatic handling is the specifically implemented Dealer A repeat rule, not a general learning or policy engine for every possible action.
- The app has no production user authentication or tenant isolation, and no production deployment is included. Keep it bound to loopback.
- Live wording and response time can vary. The monetary results come from deterministic code and current evidence checks.

## 11. Verification status

Latest implementation verification:

- **90 offline backend tests passed.**
- Frontend TypeScript/production build and pipeline/car checks passed.
- All four stories passed through the real backend in Recorded mode and a mocked Live tool loop, including human approvals and automatic posting in isolated test ledgers.
- One fresh real Live Sourcing check succeeded in **6.99 seconds**, using **two Claude responses**, with a pending **$985** savings proposal and no posting.
- Browser checks covered pushback, accepting an explanation, the $20,500 amendment, supplier simulation, decline without action, the $1,600 credit, six rule-preview regressions, clean reset and the restored Live selector.
- Fresh browser financial approvals were not repeated. Their execution paths were checked in isolated ledgers; other agent roles did not receive another paid Live check in the final pass.
- One real Apify import succeeded. The final workflow verification did not launch another Actor.

The exact result assertions live in tests, not in production agent prompts or an answer file accessible to agents. Saved reports are [DEMO_LIVE_VERIFICATION.json](docs/DEMO_LIVE_VERIFICATION.json) and [APIFY_VERIFICATION.json](docs/APIFY_VERIFICATION.json).

## 12. Engineering and launch handoff

The fresh build uses React/TypeScript with Vite, FastAPI/Python, Decimal calculations, SQLite transactions, Beancount validation/export, Anthropic scoped tools and the installed HTTP client for Apify. The older Prophet application is not imported into this runtime.

Run `./run.sh` from the checkout and open **http://127.0.0.1:8010**. Configure credentials privately in `.env` using `.env.example`; Recorded mode needs no provider credentials. Python 3.11+ and Node 18+ are the documented prerequisites. This managed worktree currently reuses installed dependencies through ignored symlinks; another clone installs its own dependencies.

A fresh Git clone does not include API keys, current approvals, runtime history or the local imported-source cache. The committed verification reports describe tested results; they do not recreate those private runtime records. Recorded mode is available without transferring credentials.

| Location | Responsibility |
| --- | --- |
| `frontend/src/` | Workspace, Decisions, History, Rules, companion, car and supplier UI. |
| `tariffic/app.py` | API requests, Live/Recorded cases, reset and frontend serving. |
| `tariffic/domain.py` | Decimal previews, supplier comparisons, allocation and evidence checks. |
| `tariffic/agents.py` | Scoped Recorded/Live tool execution and response limits. |
| `tariffic/workflows.py` | Proposal calculations, revisions, authorization and execution gateway. |
| `tariffic/store.py` | Durable SQLite records, clean/encounter resets and Beancount export. |
| `tariffic/sources.py` | Apify profile, validation, budget reservations and source snapshots. |
| `fixtures/world.json` | Synthetic Voltline transactions, quotes and document catalog. |
| `tests/`, `frontend/tests/` | Backend regression cases and frontend state/geometry checks. |
| `.local/tariffic/` | Ignored runtime database and generated books; not a tracked fixture. |

Useful commands: `.venv/bin/python -m pytest -q`; inside `frontend`, `npm run build` and `npm test`.

For deeper implementation details, read [HANDOVER.md](HANDOVER.md), [FILE_REPORT.md](FILE_REPORT.md), and [the reuse manifest](docs/REUSE.md). For the demo itself, use [DEMO_FLOWS.md](docs/DEMO_FLOWS.md).

## 13. A short explanation everyone on the team can use

“Tariffic is an AI finance workspace for a manufacturer that imports parts and sells finished products. We start with the vehicle so the CFO can see which part is hurting the margin. Three agents check tariff costs, qualified sourcing options and dealer contracts. They bring back evidence-backed proposals that the CFO can challenge, approve or decline. Every calculation, revision and authorization is recorded. Once the CFO explicitly authorizes a narrow rule, a later matching invoice can execute with fewer approvals while still being checked independently.”
