# Backend reuse review

Tariffic is a fresh application. It does not import `desk`, CREAO, the legacy application, truth directories, answer keys, legacy databases or generated legacy journals.

Reviewed sources:

- `/Users/likhith/Code/Prophet AI/desk/gateway.py`, especially `_money`, `render_entry`, and `bean_check`.
- `/Users/likhith/Code/Prophet AI/desk/evidence.py`, especially `verify`, its party/contract/invoice-date coverage checks, and the separation of model interpretation from deterministic verification.
- The corresponding `desk/gateway.py` and `desk/evidence.py` from snapshot `/Users/likhith/Code/Prophet AI/.cache/creao-review/e8689cd0bd13`.
- Snapshot `desk/tools/compute.py` and `desk/scenario.py` money/consumption allocation helpers, reviewed by targeted symbol searches.

Actual reuse is limited to these small patterns, rewritten in the new modules:

| Reviewed pattern | New code | Changes required for this app |
| --- | --- | --- |
| `Decimal(str(value)).quantize(Decimal('0.01'))` and sum-to-zero validation | `tariffic/domain.py`, `tariffic/store.py` | Reject floats, booleans, nonfinite/negative inputs and unsupported magnitudes; use explicit rounding and decimal strings. Signed values are allowed only internally for journal lines. |
| Explicit account/amount Beancount rendering and validation | `Store.export` | SQLite is authoritative; export validates in process, writes/fsyncs a temporary file and atomically replaces the derivative. A failed export never rolls back or repeats a committed economic action. |
| Evidence must match party, contract, coverage and effective dates | `document_check`, `Workflows.calculate` | Catalog fixture IDs and known structured effects only. Pin immutable original evidence, versions and hashes; unsupported evidence retains the calculated amount and blocks approval. No signature authentication is invented. |
| Deterministic refund allocation by consumed/received quantity | `Workflows.calculate` for `reclass` | New V1 world: 8000 × 4/10 = 3200 inventory; the shipment correction preserves8000 principal and changes sold quantity6→7, giving2400 inventory and5600 COGS benefit. The1000-principal/100-unit example is a separate input-based regression; it cannot replace shipment principal. Posted changes are correcting entries. |

No legacy helper was copied wholesale: legacy configuration, path trust, file-ledger authority, policy execution and application-level coupling do not fit the new SQLite gateway. The new fixtures, API, tool dispatcher, rules, import budget and tests were written for this build. No new dependency was added.

Final integration added immutable evidence snapshots, independently checked invoice content under a contract-only authorization hash, explicit objection withdrawal and corrections after closure. The 72-test final report supersedes implementation-stage counts.
