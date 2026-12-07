# Tariffic status — October 25, 2026

**Built on `codex/tariffic-ev-rebuild`.** Open http://127.0.0.1:8010. The original `main` checkout remains unchanged.

## Working

- Fresh vehicle-first Workspace, Decisions, History, and Rules & sources. Photorealistic exploded/closed car, four selectable components, registered moving layers, cost inspector, supplier simulation, FOB/volume inputs and reset.
- Tariff increase, qualified alternative sourcing and historical refund workflows. Exact Decimal amounts are shared between previews, proposals and execution.
- Human objection, supported defense, explicit acceptance of an explanation, evidence-based replacement, version checks and linked history.
- Reviewed journal posting, separate closure, and correcting entries after posting or closure. No direct edits to posted records.
- Explicit persistent Dealer A authorization, actual matcher regressions, revocation, first-vs-repeat isolation and independently verified600 repeat execution.
- Append-only audit and immutable original evidence. Earlier encounters remain readable after replay. SQLite is authoritative; balanced Beancount export is recoverable.
- Anthropic-only live workers with bounded tools. Recorded runs use the same calculations and financial controls without network calls.

## Verification

**77 offline tests passed. Frontend TypeScript and production build passed.** The tests cover wrong amounts/parties/dates/versions/limits, stale approvals, supplier invalidation, retained objections, correction chains, duplicate/concurrent actions, crash recovery, source immutability, first/repeat behavior, rule tampering/revocation and import failure/budget handling.

Desktop checks: 1280×800 and1440×900, no horizontal overflow, core metrics/car/main action visible. The1440 layout was checked inside an exact-size browser frame because the browser’s viewport override did not resize existing tabs consistently. Mobile was removed from acceptance by the user.

Browser walkthrough verified the supported defense at20000, amendment20500, sourcing985 savings, stale dependent proposals and new dealer prices19615/20000, explicit rule activation, preserved evidence dialog, and user-triggered600 automatic execution. The user also approved the2000 accounting adjustment. Automatic browser review required hand-off for remaining financial clicks; the rest of those combinations are covered by isolated tests rather than claimed as manually completed.

Live verification: configured Anthropic Sourcing reached review in 6.49 seconds using inspect_records → calculate → handoff and produced985.00 savings. Four responses total were used across two bounded attempts; no retries or other paid model checks. The first attempt exposed a nonbinding handoff limit, which was corrected and regression-tested. No CREAO calls.

## Expected figures

| Result | Amount |
| --- | ---: |
| Baseline vehicle cost |16550 |
| Increased vehicle cost |17350 |
| Planned ten-car increase |8000 |
| Qualified Battery B landed |8915 |
| Savings per vehicle |985 |
| Vehicle cost with Battery B |16365 |
| Refund principal / interest |8000 /200 |
| Base COGS / inventory benefit |4800 /3200 |
| Dealer A reviewed credit / independent repeat |1600 /600 |
| Supported sold-quantity correction, COGS / inventory |5600 /2400 |

## Remaining limits

Apify is unconfigured: no token, no live import, and the full $1 verification budget remains. The import code is tested with mock responses; Actor/schema behavior still needs one configured live check. No claim of connector authentication is made.

Documents use a controlled catalog; arbitrary upload interpretation and independent signature authentication are absent. Rates, suppliers, contracts, quotes and transactions are fictional. This is a local desktop demo with no production authentication, deployment, real payments or supplier orders. Artwork uses reconstructed hidden geometry and a fixed camera.

See [playbook](docs/PLAYBOOK.md), [handover](HANDOVER.md), [file report](FILE_REPORT.md), [reuse review](docs/REUSE.md), and [live verification](docs/LIVE_VERIFICATION.json).


## October 25 follow-up — current status

The follow-up supersedes the earlier Apify configuration note. Supplier cards now show country flags, quote details, unit prices, qualification, landed costs, savings and explicit Simulate switch actions. Record & audit and Mark for review launch the selected case. The on-screen Tariffic companion follows committed agent events, names each agent, shows the real pipeline, and links to CFO review or revision. Live runtime remains Claude; no CREAO runtime claim is made.

The car has ten accessible interaction regions, including the hood and both wheels. Floating parts lift and brighten on hover or keyboard focus; hit regions share their artwork transforms. Closed, Reference and the 0–1.55 range remain supported.

The personal Apify Actor is configured privately and pinned to reviewed build 0.0.1. It extracts headings only, so its purpose is a policy bulletin watch. Robots and no-redirect preflight checks precede launch; returned headings must match the checked official page. Saved observations identify first/unchanged/changed content and cannot activate financial policies. One live run succeeded for the approved CBP bulletin, costing $0.00009317332890960906; $0.99990682667109039094 remains of the $1 verification cap. No new Claude calls were made in this follow-up. See docs/APIFY_VERIFICATION.json for credential-free provenance.

Verification: 77 offline backend tests, frontend pipeline/car checks, and production build pass. Browser checks covered supplier simulation, Recorded sourcing audit, CFO revision navigation, hood/both-wheel selection, keyboard emphasis and the widest explosion setting. Accounting approvals were not repeated. Desktop remains the target; no mobile work or deployment was added. The Actor does not return full policy text or its final URL; headings are discovery observations matched against a direct preflight, not authoritative tariff evidence.


## Live walkthrough and clean-start update

Live mode is available again; the Workspace selector offers Live Claude and Recorded. Start fresh in the global header clears current cases and preview settings, restores China, retires prior automatic authorizations and starts a fresh ledger epoch. Earlier audit records, source snapshots, credentials and Apify spending history are retained. The reset refuses to interrupt a queued/running agent. Repeat with learned rules retains current permissions and remains a separate action.

Four exact walkthroughs, explanations and expected figures are in docs/DEMO_FLOWS.md, with independent Recorded and mocked Live regression cases in tests/test_demo_flows.py. All 90 backend checks and frontend build/state checks pass. One bounded real Live Sourcing check used two responses and reached review with985.00 savings; see docs/DEMO_LIVE_VERIFICATION.json. No Apify launch was made. Browser checks cover review, objections, amendment20500, supplier simulation/decline and rule preview; financial approval/automatic execution were checked in isolated ledgers rather than repeated in the shared browser.

A final-response calculation can now receive a factual bounded handoff once every required calculation is verified; no extra model call is made. Missing calculations still block. Navigation minimizes the floating agent panel so it cannot cover the decision queue, and its review links follow the selected pending proposal.
