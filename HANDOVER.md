# Tariffic engineering handover

Tariffic is a fresh build on `codex/tariffic-ev-rebuild`, based on fork commit `e8689cd0bd13c3fae4bc3774474e10baf4230a45`. The original checkout’s `main` and local files were preserved. The legacy runtime, seeded permissions, CREAO integration, coffee fixtures and old UI are absent from this branch.

## Start and verify

Run `./run.sh`, then open http://127.0.0.1:8010. Python 3.11+ and Node 18+ are needed. This managed worktree has ignored symlinks to the original checkout’s installed dependencies; a fresh clone installs its own.

Use `.venv/bin/python -m pytest tests -q -p no:cacheprovider` for isolated offline tests. Use `npm run build` inside `frontend`. The final suite has 77 passing tests. Never run a paid provider from tests.

## Code map

| Area | Responsibility |
| --- | --- |
| `tariffic/app.py` | Strict request schemas, human API, read-only archive, frontend serving. |
| `tariffic/domain.py` | Decimal validation, quantity/freight/duty previews, allocation and document checks. |
| `tariffic/workflows.py` | Calculations, immutable proposals, revisions, objection withdrawal, rules and the single approval gateway. |
| `tariffic/store.py` | SQLite transactions, append-only records, world epochs and recoverable Beancount export. |
| `tariffic/agents.py` | Recorded/live scoped tools; Anthropic response budgets and mandatory calculation coverage. |
| `tariffic/sources.py` | Manual bounded Apify imports, reservations, reconciliation and immutable snapshots. |
| `fixtures/world.json` | Fictional Voltline records, supplier quotes, document catalog and structured source amounts. |
| `frontend/src` | Separate app shell, Workspace, Decisions, History, Rules, shared context/components and car scene. |

## Financial authority

Agents cannot approve, post, revoke or authorize rules. Model text is nonbinding. The gateway recomputes and compares exact amount, accounting lines, evidence and dependencies; it refuses stale versions, unresolved evidence and unsupported quotes. SQLite commits action, journal, authorization and audit together. `(epoch, action_key)` and unique decision IDs stop duplicate economic execution.

Beancount is a validated derivative of committed SQLite rows. Export uses a temporary file and atomic replacement; a failed export does not undo or repeat the committed financial event. Revocation and automatic execution use the same serialized transaction boundary.

No real bank, Stripe, dealer or supplier write integration exists. A sourcing approval creates a local purchase request, not an order or payable. A forecast approval saves the reviewed forecast. Keep this process bound to loopback; production authentication/tenancy are not implemented.

## State and evidence

Visual controls, hypothetical previews and approved records are separate. Supplier-specific FOB assumptions can support a labeled hypothetical forecast, but cannot authorize a purchase request. Historical allocations and receipts use historical records; slider values cannot enter them.

Proposals preserve exact evidence snapshots. Historical views display those snapshots, not today’s catalog. An applicable new document creates a linked replacement. Unsupported objections retain the amount and block execution. A human can explicitly accept a supported explanation, creating a fresh approvable version; this cannot resolve an ambiguous underlying contract. Closed posted records can receive linked correcting proposals; the original journal remains immutable.

The ERP correction in this world changes sold quantity6→7 of10 while preserving Customs principal8000. It changes inventory3200→2400 and COGS benefit4800→5600. The1000-principal/100-unit allocation example remains an independent unit regression. It cannot overwrite the8000 shipment principal.

## Rules and replay

No automatic rule is seeded. A human reviews matcher regression results and explicitly activates a Dealer A credit rule, cap2000. Only the controlling contract’s version/hash is pinned. Each fresh invoice is independently checked; its new hash does not invalidate the contract rule. Wrong customers, tampered amounts, changed evidence, unresolved objections, revoked rules and duplicates stop execution.

First-encounter worlds ignore saved authorizations, including at the gateway. Repeat worlds reuse explicitly selected learning. Replays create new ledger epochs; they do not delete prior events, observations, sources or rules. `/api/history` exposes earlier encounters and immutable proposals. A case’s financial entries remain identifiable as human-approved or policy-executed.

## Providers

Live chooses `ANTHROPIC_MODEL`, then `LLM_FAST_MODEL`, then `LLM_MODEL`. No ID is guessed. Max two responses per worker, six shared per investigation, at most eight tools/response; SDK retries disabled. Required calculations must actually run before proposals are generated. Overlong nonbinding handoffs are truncated and logged; malformed financial tool requests block the run.

Live Sourcing was verified against the configured Anthropic endpoint. Four model responses total were used across the initial blocked attempt and successful two-response verification. No further paid verification is needed. See `docs/LIVE_VERIFICATION.json`. Tariffs & Accounting and Contract Review have offline tool-loop coverage; they were not separately exercised with paid requests.

Apify has no runtime token in the current environment and no Actor ran. A configured explicit refresh reserves the remaining $1 budget, launches one approved page with a 60-second Actor timeout and no retries, stores run identity, and reconciles uncertain runs before another launch. Reservations survive replay. Unknown launches without a run ID remain blocked for operator reconciliation. Connector sign-in is separate from the app token. Public snapshots never activate financial rules.

## Visual assets

`CarScene.tsx` composes generated body/parts/closed plates with registered masks and transforms. It is a fixed-camera 2.5D scene, not CAD. Transparent full-canvas layers do not intercept pointer events; SVG hit regions and equivalent component buttons select parts. Geometry hidden in the reference was reconstructed. Artwork prompts and provenance are in `docs/IMAGE_ASSETS.md`.

Desktop is the delivery target per the user’s latest instruction.1280×800 and1440×900 layouts were checked, with no horizontal overflow and the main action visible. The basic narrow-screen layout remains, but mobile is outside final acceptance.

## Verification boundary

Browser checks covered tariff investigation, unsupported CFO pressure, accepting the explanation, signed amendment20500, supplier approval and dependent19615/20000 recalculation, explicit rule activation, preserved invoice viewing, and the600 automatic repeat. The user performed the2000 accounting approval and triggered the learned repeat after automatic browser review required hand-off. Remaining accounting, zero-closure and post-close correction combinations pass isolated tests; they were not all manually clicked in the final shared browser world.


## October 25 follow-up — current status

The follow-up supersedes the earlier Apify configuration note. Supplier cards now show country flags, quote details, unit prices, qualification, landed costs, savings and explicit Simulate switch actions. Record & audit and Mark for review launch the selected case. The on-screen Tariffic companion follows committed agent events, names each agent, shows the real pipeline, and links to CFO review or revision. Live runtime remains Claude; no CREAO runtime claim is made.

The car has ten accessible interaction regions, including the hood and both wheels. Floating parts lift and brighten on hover or keyboard focus; hit regions share their artwork transforms. Closed, Reference and the 0–1.55 range remain supported.

The personal Apify Actor is configured privately and pinned to reviewed build 0.0.1. It extracts headings only, so its purpose is a policy bulletin watch. Robots and no-redirect preflight checks precede launch; returned headings must match the checked official page. Saved observations identify first/unchanged/changed content and cannot activate financial policies. One live run succeeded for the approved CBP bulletin, costing $0.00009317332890960906; $0.99990682667109039094 remains of the $1 verification cap. No new Claude calls were made in this follow-up. See docs/APIFY_VERIFICATION.json for credential-free provenance.

Verification: 77 offline backend tests, frontend pipeline/car checks, and production build pass. Browser checks covered supplier simulation, Recorded sourcing audit, CFO revision navigation, hood/both-wheel selection, keyboard emphasis and the widest explosion setting. Accounting approvals were not repeated. Desktop remains the target; no mobile work or deployment was added. The Actor does not return full policy text or its final URL; headings are discovery observations matched against a direct preflight, not authoritative tariff evidence.


## Live walkthrough and clean-start update

Live mode is available again; the Workspace selector offers Live Claude and Recorded. Start fresh in the global header clears current cases and preview settings, restores China, retires prior automatic authorizations and starts a fresh ledger epoch. Earlier audit records, source snapshots, credentials and Apify spending history are retained. The reset refuses to interrupt a queued/running agent. Repeat with learned rules retains current permissions and remains a separate action.

Four exact walkthroughs, explanations and expected figures are in docs/DEMO_FLOWS.md, with independent Recorded and mocked Live regression cases in tests/test_demo_flows.py. All 90 backend checks and frontend build/state checks pass. One bounded real Live Sourcing check used two responses and reached review with985.00 savings; see docs/DEMO_LIVE_VERIFICATION.json. No Apify launch was made. Browser checks cover review, objections, amendment20500, supplier simulation/decline and rule preview; financial approval/automatic execution were checked in isolated ledgers rather than repeated in the shared browser.

A final-response calculation can now receive a factual bounded handoff once every required calculation is verified; no extra model call is made. Missing calculations still block. Navigation minimizes the floating agent panel so it cannot cover the decision queue, and its review links follow the selected pending proposal.
