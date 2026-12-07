# Tariffic demo playbook

Open **http://127.0.0.1:8010**. Start in **Recorded** mode. Its financial calculations, evidence checks, approvals and ledger are real application code; the agent tool sequence is recorded and makes no API calls.

## 1. Show the vehicle

Select the battery, glass, chassis and tires. Move Explode, then choose Closed and Reference. The inspector follows your selection. The sliders change a preview, not transaction records.

Baseline vehicle cost is **$16,550**, including parts, freight, duty and assembly. At the displayed $20,000 reference sale price, margin is **$3,450**. Select Tariff increase: cost becomes **$17,350** and margin **$2,650**. The ten-vehicle batch costs an extra **$8,000**.

## 2. Make the agent defend a decision

1. Select **Record & audit**, then use the agent panel to open **Decisions**.
2. Open Dealer B’s $20,000 fixed-price proposal. Choose **Request revision** and write: “Charge Dealer B the extra $800 too.” Supply no document.
3. The linked replacement keeps $20,000, explains the contract, and retains the objection. It cannot execute automatically.
4. Choose **Accept explanation** to withdraw your objection. A new linked version becomes approvable; accepting an explanation itself posts nothing.
5. To demonstrate evidence changing the answer, request another revision and select **Dealer B signed tariff amendment**. The proposal becomes **$20,500**, because the amendment caps the $800 increase at $500.

Leave that pricing proposal pending for the sourcing step.

## 3. Let Sourcing change the plan

In Workspace, select Battery B to simulate its saved quote. Battery B costs **$8,300 FOB + $415 duty + $200 freight = $8,915**, against the incumbent’s **$9,900**. It saves **$985 per vehicle**, or **$985,000 at 1,000 vehicles/year**. Vehicle cost becomes **$16,365**. Battery C is cheaper but incompatible and excluded.

Choose **Record & audit** after simulating Battery B, then review and approve the qualified purchase request. This saves a local request; it does not order batteries or create a payable. Pending forecasts and dealer prices become stale and receive linked recalculations. Dealer A becomes **$19,615** under its actual-duty clause; Dealer B returns to **$20,000**. Their price changes follow duty, not the full landed-cost savings.

Editing FOB creates an assumption. It can support a hypothetical forecast, but cannot authorize a purchase request without a matching saved quote.

## 4. Reconcile the refund

Select **Refund review**, then **Record & audit**. The historical world is separate from the future supplier preview.

| Proposal | Result |
| --- | --- |
| Correct nonrefundable principal | Reduce the booked $10,000 receivable by $2,000. |
| Allocate to inventory | $8,000 principal × four of ten vehicles = $3,200 inventory reduction; net $4,800 COGS benefit. |
| Reconcile cash | $8,200 bank receipt = $8,000 principal + $200 interest. |
| Dealer A credit | Two eligible sold vehicles × $800 = $1,600. |
| Dealer B | Ambiguous clause requires review; no automatic settlement. |

Approve the three accounting proposals. History → Ledger shows the opening booking and balanced correcting/receipt entries. The refund is not recognized twice.

For Dealer B, try the Dealer C waiver: it fails identity and coverage checks and keeps $800 unresolved. Request another revision with **Dealer B exact refund waiver**. Review **$0**, then choose **Confirm $0 & close**. No zero journal is posted.

## 5. Authorize one repeat, explicitly

On Dealer A’s $1,600 credit, choose **Allow similar cases**. Review the customer, contract version, formula, evidence requirements, $2,000 cap and actual matcher regression results. Choose **Approve & activate rule**.

Open Rules & sources → **Repeat with learned rules**, then **Check the new $600 invoice**. The new invoice is checked independently and posts under your standing rule. Decisions and History say **Executed under your rule**, rather than claiming you approved that individual proposal.

First encounter ignores saved rules. Revoking a rule returns later cases to review. A changed contract, wrong party, unsupported amount, unresolved objection or duplicate event stops automatic execution. New invoice content is checked fresh; its hash does not change the underlying contract authorization.

## 6. Correct an entry after posting

Approve and close an inventory allocation, then choose **Request correction**. Attach Corrected consumption reconciliation: seven vehicles sold and three remaining, with the same $8,000 Customs principal. Review **$5,600 COGS / $2,400 inventory**. Approval adds an **$800 correcting reclassification**, retaining the original $3,200 entry.

The separate $1,000, 100-unit allocation example is an offline regression case: 20 consumed gives $200/$800; 30 gives $300/$700. It cannot replace the historical shipment’s $8,000 principal.

## Live mode and references

Live uses the configured Anthropic model, at most six responses per investigation and no automatic provider retries. Findings are nonbinding; posting values still come from code. The live Sourcing path was verified with two responses after an initial two-response check exposed and fixed a handoff limit.

Apify is currently unconfigured. Adding `APIFY_TOKEN` enables the explicit one-page reference refresh, within a $1 total verification budget. No Actor ran during this build. The app’s token and Codex connector sign-in are separate. Public references never authorize a financial action.

## Suggested opening

“Voltline imports four parts to build this vehicle. A battery tariff change adds $8,000 to the next batch. Tariffic checks the costs, contracts and alternatives, then brings the decisions to me as CFO. Watch what happens when I push back.”


## Visible agent demo and policy watch

Choose Recorded under Agent mode to conserve credits. Supplier cards retain flags, locations, qualification and quote details. Use Simulate switch to preview savings, then Record & audit or Mark for review to start an agent case. The companion shows the actual recorded pipeline and where the CFO must intervene. Live mode uses Claude. Preview controls make no model calls.

Hover the canopy, battery, either wheel or body panels; use the keyboard to focus them as well. The hood, door and rear wing inspect the steel component.

Rules & sources now contains the connected personal Apify policy bulletin watch. One real import is already saved. Open Review saved source to show its headings and provenance without spending credits. Refresh references explicitly launches another bounded check within the remaining budget; replays reuse saved observations. Headings can flag policy review but cannot supply financial rates or activate a rule.

## Current four-flow recording guide

Use [DEMO_FLOWS.md](DEMO_FLOWS.md) for the exact Live/Recorded steps and expected outputs. The global Start fresh button restores China, archives prior runs and revokes old permissions. Do not use it between approving a rule and demonstrating the repeat; choose Repeat with learned rules there. Live wording and timing vary; deterministic figures remain checked.
