# Four repeatable Tariffic demo flows

Use **Start fresh** before each flow. It archives earlier runs, revokes earlier automatic permissions, resets previews, and restores China / Battery A. It retains credentials, saved public sources, and the Apify spending history. The opening historical ledger entry remains part of the fictional world.

Choose **Live · Claude** for a live agent investigation. Recorded mode exercises the same tools and financial checks without a model call. Words and timing can vary in Live; the checked amounts below come from code. Leave FOB and annual volume at their saved values for these flows.

## 1. Push back; the contract still controls

1. Start fresh. Leave **Tariff increase** selected. Click **Record & audit**.
2. Wait for the agent panel to say **Needs your review**. Open **Dealer B: respect the fixed-price contract** in Decisions.
3. Its wholesale price is **$20,000**. Choose **Request revision**, enter **Charge Dealer B the extra $800 too.**, and leave Supporting document at **No new evidence**.
4. The linked replacement remains **$20,000**. It explains that fixed pricing requires a matching amendment. The objection is retained and approval is blocked.
5. Click **Accept explanation**. Review the new version, then **Approve once**. Accepting the explanation by itself executes nothing.

**Agent work:** Record & audit checks the shipment, notice and forecast; Contract review checks the dealer terms. The forecast is $173,500 for ten vehicles. Dealer A permits $20,800 under its actual-duty clause; Dealer B remains $20,000.

**Your judgment:** Withdraw the unsupported instruction or provide new evidence. The model cannot override the contract or approve itself.

**Explain it:** “The agent can push back on me. I can inspect its evidence, challenge the proposal, and decide whether to accept the supported answer.”

**Audit proof:** Open Case activity: original proposal, objection, linked replacement, explicit objection withdrawal, final version and CFO approval. Approval creates a local pricing record; no dealer invoice is sent.

## 2. Provide evidence; the answer changes

1. Start fresh. Leave **Tariff increase** selected and click **Record & audit**.
2. Open Dealer B’s **$20,000** proposal. Request revision with **Apply the signed tariff amendment.**
3. Select **Dealer B signed tariff amendment**, then submit.
4. The replacement is **$20,500**. It checks Dealer B, contract DEALER-B-V1, batch-10, dates, version and coverage.
5. Review and **Approve once**.

**Calculation:** $20,000 + min($800 remaining duty increase, $500 amendment cap) = **$20,500**. The amendment permits $500, not the full $800.

**Agent work:** The initial live investigation chooses scoped read/calculate tools. The submitted revision uses deterministic document validation and recalculation; it does not launch another Claude conversation. The displayed CFO action records that distinction.

**Explain it:** “Evidence can change the agent’s recommendation. Pressure alone cannot. The financial gateway checks the exact document and proposal version again when I approve.”

**Audit proof:** The original and replacement remain linked, with the submitted objection, amendment snapshot, verification checks, calculation and approval. An approval for the old version is rejected.

## 3. Switch China to South Korea

1. Start fresh. Select Battery pack, leaving **Tariff increase** selected.
2. Scroll the component inspector to **Compare suppliers**. China / Supplier A is on record at **$9,900 landed**.
3. Click **Simulate switch** for South Korea / Supplier B. It becomes **$8,915 landed**. Vehicle cost becomes **$16,365**; savings are **$985 per vehicle**, **$9,850 for ten**, or **$985,000 at 1,000 vehicles/year**.
4. Click **Record & audit**. Sourcing checks the selected qualified quote and V1 compatibility. The cheaper Vietnam battery is excluded because it is incompatible.
5. Review the **$985** savings proposal and **Approve once**. This creates a local request for ten packs; no order, payment or payable leaves the demo.

To demonstrate declining instead, choose **Close case without action** at step 5. The proposal closes, China remains the approved supplier, and no purchase request executes. Start fresh before showing the approval variant.

**Calculation:** China: $8,000 + $1,600 duty + $300 freight = $9,900. Korea: $8,300 + $415 duty + $200 freight = $8,915. Difference = **$985**.

**Explain it:** “A cheaper sticker price is not enough. Sourcing compares landed cost and compatibility, then waits for my approval. Simulation alone changes no approved records.”

**Audit proof:** Pinned scenario, selected quote, tool calls, qualification checks, original supplier, proposed supplier, CFO approval and resulting purchase request. If prior dealer proposals exist, a supplier approval marks them stale and creates linked recalculations. Duty-based dealer adjustments are distinct from the $985 landed-cost saving.

## 4. Approve a refund once, then authorize a narrow repeat

1. Start fresh. Select **Refund review**, then **Record & audit**.
2. Open **Dealer A**’s **$1,600** credit. Its contract covers two sold vehicles, each with $800 eligible principal.
3. Click **Allow similar cases**. Review the exact customer, contract version, evidence requirements, formula, $2,000 per-case cap and six regression results. Click **Approve & activate rule**.
4. In Rules & sources, click **Repeat with learned rules**. Do **not** use Start fresh here: that intentionally revokes the rule.
5. Click **Check the new $600 invoice**. It uses Recorded verification to avoid another paid call. The independently checked new invoice executes automatically under the standing rule.
6. Open History / Ledger. The $600 entry is labeled **Executed under your rule**, with its rule ID. It is not labeled as an individual CFO approval.

**Agent work:** Record & audit reconciles $8,000 principal and $200 interest against the booked $10,000 receivable. Contract review checks dealer eligibility. The separate accounting proposals are a $2,000 nonrefundable correction, $3,200 inventory reclassification, and $8,200 cash receipt. They stay pending unless you approve them; this flow only approves Dealer A.

**Your judgment:** You explicitly approve both the reviewed credit and the future permission. Observing a successful case does not grant permission.

“Pass” beside a negative regression means that the guard successfully stopped the invalid example.

**Explain it:** “The system learns a reviewed procedure and asks me to authorize its scope. Every later invoice is checked independently. Wrong customers, changed controlling documents, unresolved objections, a revoked rule or an amount over $2,000 stop automatic execution.”

**Audit proof:** Reviewed credit, matcher results, explicit authorization, exact rule scope, independent invoice evidence, gateway checks and automatic execution. The same business event cannot post twice.

## What the audit trail is

History connects saved inputs, source versions, public findings, actual tool actions, deterministic calculations, immutable proposal versions, objections, linked revisions, human approvals or standing-rule authorization, and resulting local business records. It is an append-only record in SQLite; Beancount is a validated export of committed journal entries. It does not expose private model reasoning.

The model can inspect, calculate through tools, record a finding, and hand off. It has no approval, posting or rule-activation tool. The gateway recomputes amounts, checks evidence and dependencies, rejects stale or duplicate actions, and commits the action and audit record together.

## Verified on October 25, 2026

- All four flows passed through the real backend in Recorded mode and through a mocked Live tool loop. Their expected numbers are independently asserted in `tests/test_demo_flows.py`; production agents cannot read those answers.
- The full offline suite passed 90 tests, including authorization reset/restart, stale versions, repeat-event duplicate protection, and the bounded final-response handoff case.
- One real Live Sourcing run passed: two Claude responses, 6.99 seconds, exactly $985 savings, review required and no posting. Details are in `DEMO_LIVE_VERIFICATION.json`. Other roles were verified offline rather than charged for another live run.
- The browser verified unsupported pressure, acceptance without posting, the $20,500 amendment, the $985 sourcing proposal, decline without action, the $1,600 credit and six rule-preview regressions. Browser financial approvals were not repeated; approval and automatic posting were verified in isolated test ledgers.
- Start fresh was tested in the browser after used scenarios. It restores China and an empty decision queue, clears preview preferences, and leaves Live configured. Earlier audits remain available with Include earlier encounters.

Consistency fixes: a model that completes every required calculation on its final allowed response now gets a factual gateway handoff without a third request; missing calculations still block. Navigating to a decision minimizes the floating panel, and its review link follows the selected proposal.
