# Tariffic backend report

Implementation lives in `tariffic/`, with a fictional Voltline Motors V1 world in `fixtures/world.json`. Run `.venv/bin/python -m tariffic --port 8010`; the default binding is loopback. `TARIFFIC_DATA_DIR` overrides the default `.local/tariffic` folder. Build output at `frontend/dist` is served by the same application when present.

## Verification

Executed `.venv/bin/python -m pytest tests -q -p no:cacheprovider`: **58 passed**. Executed `.venv/bin/python -m compileall -q tariffic`: passed. Every provider test uses an offline mock; the backend implementation and tests made no Anthropic or Apify paid requests.

Verified financial results:

- Baseline16550; incumbent tariff increase17350; ten-car batch increase8000.
- Qualified Battery B8300 FOB +415 duty +200 freight =8915; full vehicle16365. Incompatible Battery C cannot be selected. Three suppliers/component carry qualification, origin, quote version and validity data.
- Annual volume is vehicles/year, with the four-tire BOM factor applied. FOB assumptions can target only a selected supplier. Every monetary API value is a decimal string; wholesale margin basis is explicitly20000.
- Historical ten cars remain six sold/four inventory.10000 booked receivable is corrected by DR tariff COGS2000 / CR receivable2000, DR tariff COGS3200 / CR inventory3200, and DR cash8200 / CR receivable8000 / CR interest200. Final tariff COGS benefit4800 and inventory reduction3200 reconcile. Dealer A’s two sold cars receive1600 credit.
- Dealer A prospective wholesale20800 under incumbent, then19615 after Battery B approval. Dealer B remains20000; exact applicable amendment allows20500 under incumbent and20000 after sourcing removes the increase.
- Dealer B starts unresolved at800. Unsupported objection and wrong-party waiver preserve800 and block approval. Applicable B waiver creates a linked zero proposal; separate human Close records closure without posting a zero journal.
- Corrected consumption computes principal1000, consumed30/received100, COGS300/inventory700. A prior3200 posting is preserved and a correcting -2500/+2500 entry is created. Revision chains cannot branch into duplicate corrections.
- No rule is seeded. Explicit dealer-credit rule preview/fingerprint approval persists immutable scope, version,2000 cap, formula, document versions/hashes and evidence requirements. Independent600 invoice auto-executes only in learned replay with a current unrevoked matching rule. First encounter ignores persisted rules, including attempted per-case overrides.

Verified controls include exact recomputation rejecting wrong amounts; finite/nonnegative inputs; integer counts; party/date/version/coverage/signature-state checks; current evidence invalidating approval; supplier approval invalidating pending forecasts/prices and creating replacements; immutable proposal history; append-only audit, journal and economic actions; duplicate/concurrent approval; crash rollback of action/journal/event/rule together; concurrent revocation/automatic posting serialization; restart/replay durability; rule tamper protection; balanced Beancount output and recovery after atomic export replacement failure.

## API contract

All BUILD_PLAN routes are implemented: world, preview, background case creation, state, decision rule-preview/respond, rule revoke, evidence, books, replay, source refresh and health. Required request fields, response fields and decision statuses match the contract. Extra request fields are rejected. Wrong decision versions and invalid/stale approval return409. Missing IDs return404 and input validation errors422.

Additive response fields include preview `margin_basis`, `annual_volume`, `scenario`; fixture quote validity/version fields; decision `lines`, `context`, `attached`; case snapshot/epoch/learned fields; journal `corrects`; and detailed source provenance/reservation status. These support traceability and do not replace contract fields. Decisions remain immutable proposals: the current status and committed automatic/rule metadata are overlaid from authoritative rows.

The refund preview scenario uses baseline prospective component duty rates. Historical refund economics are shown through the separate refund case and journal. Case snapshots pin the selected scenario, valid supplier quote IDs, annual vehicle volume and FOB assumptions. Future forecast amounts match that pinned preview and disclose hypothetical FOB assumptions. Sourcing investigates the pinned battery quote/scenario; unsupported manual FOB or another-component sourcing assumptions retain the hypothetical result but cannot authorize a purchase request. A matching authoritative quote is required. Dealer prices use actual approved-supplier duty, and historical refund calculations use immutable recorded transactions. Hypothetical sliders never rewrite historical quantities, invoice economics or refund allocations.

## Workers and sources

Recorded runs use the same scoped read/compute/propose/handoff tool dispatcher as Live and emit explicitly labeled Recorded events. Live selects `ANTHROPIC_MODEL`, then existing `LLM_FAST_MODEL`, then `LLM_MODEL`; no model ID is guessed. Each worker gets at most two model responses, with a shared maximum of six per run, at most eight tool calls per response,30-second provider timeout and no automatic retries. No approval/post/rule tools exist. Model narratives cannot supply financial fields. Missing configuration, provider failures, forbidden tools and loop exhaustion produce a blocked case rather than fabricated success.

Source refresh is explicit and restricted to the exact approved CBP bulletin URL. It reserves the remaining1-dollar budget before one launch; one start URL, one page, depth0, robots respect, no launch retry, actor timeout60 and maximum total charge are supplied. A failed/unknown launch keeps its reservation and cannot relaunch. A known uncertain run is reconciled using its stored run ID before another launch. Concurrent reconciliation is rejected. Budget arithmetic preserves subcent precision. Successful immutable snapshots retain content hash, exact URL, publication metadata, retrieval time, actor, build, launch/run/dataset identities. Empty, malformed, CAPTCHA and redirected output preserve the last good source. Snapshots cannot activate policy or supersede transaction records.

## Remaining limits

This is a local fictional financial simulation. Documents are a controlled catalog with known structured effects; arbitrary uploaded document interpretation and cryptographic signature verification are intentionally unsupported. The recorded signed flag describes the fixture, not independent authentication. The fixed simulation date is2026-10-25; suppliers, rates and HTS identifiers are explicitly fictional.

The process has no user authentication or cross-user tenancy and should remain bound to loopback until those are added. SQLite serializes execution and revocation within this local application; it is not a distributed posting service. Beancount is a recoverable derivative of the SQLite journal. No broker, supplier, dealer, bank or real accounting system is contacted. Apify configuration/schema and Anthropic provider behavior were verified through mocks only; no paid scraper or model request was made by this implementation task. An unknown launch without a returned run ID requires operator/provider reconciliation using the stored launch identity and will stay blocked rather than risking duplicate spend.

## Final integration supersedes the implementation-stage notes above

Final suite: 72 tests passed. The ERP fixture now preserves8000 Customs principal and changes sold quantity to7/10, producing5600 COGS benefit and2400 inventory; a posted3200 allocation receives an800 correcting reclassification. The1000/100-unit example is separate. Proposals retain full immutable evidence snapshots. The human may accept a supported explanation and then approve once. Closed posted decisions can receive linked corrections, and a supplier change preserves active objections. The rule matcher runs concrete negative/positive regression trials and pins only the controlling contract, checking each new invoice independently. Prior encounters are available through /api/history. Live Sourcing was verified by root using four total responses across an initial blocked handoff and a successful two-response run; see LIVE_VERIFICATION.json. Apify remained unconfigured.


## October 25 follow-up — current status

The follow-up supersedes the earlier Apify configuration note. Supplier cards now show country flags, quote details, unit prices, qualification, landed costs, savings and explicit Simulate switch actions. Record & audit and Mark for review launch the selected case. The on-screen Tariffic companion follows committed agent events, names each agent, shows the real pipeline, and links to CFO review or revision. Live runtime remains Claude; no CREAO runtime claim is made.

The car has ten accessible interaction regions, including the hood and both wheels. Floating parts lift and brighten on hover or keyboard focus; hit regions share their artwork transforms. Closed, Reference and the 0–1.55 range remain supported.

The personal Apify Actor is configured privately and pinned to reviewed build 0.0.1. It extracts headings only, so its purpose is a policy bulletin watch. Robots and no-redirect preflight checks precede launch; returned headings must match the checked official page. Saved observations identify first/unchanged/changed content and cannot activate financial policies. One live run succeeded for the approved CBP bulletin, costing $0.00009317332890960906; $0.99990682667109039094 remains of the $1 verification cap. No new Claude calls were made in this follow-up. See docs/APIFY_VERIFICATION.json for credential-free provenance.

Verification: 77 offline backend tests, frontend pipeline/car checks, and production build pass. Browser checks covered supplier simulation, Recorded sourcing audit, CFO revision navigation, hood/both-wheel selection, keyboard emphasis and the widest explosion setting. Accounting approvals were not repeated. Desktop remains the target; no mobile work or deployment was added. The Actor does not return full policy text or its final URL; headings are discovery observations matched against a direct preflight, not authoritative tariff evidence.
