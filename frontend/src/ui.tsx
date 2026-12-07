import { type ReactNode } from 'react';
import { BatteryCharging, CheckCircle2, ChevronDown, Layers3, ShieldCheck, Truck, AlertCircle } from 'lucide-react';
import { labels } from './CarScene';
import {agentLabel} from './agentState';
import { money, date, type DeskState, type Decision } from './api';
export const Icon = ({
  id,
  size = 18
}: {
  id: string;
  size?: number;
}) => id === 'battery' ? <BatteryCharging size={size} /> : id === 'tires' ? <Truck size={size} /> : id === 'glass' ? <Layers3 size={size} /> : <ShieldCheck size={size} />;
export const Badge = ({
  children,
  tone = 'neutral'
}: {
  children: ReactNode;
  tone?: string;
}) => <span className={'badge ' + tone}>{children}</span>;
export const Status = ({
  value
}: {
  value: string;
}) => <Badge tone={['approved', 'completed', 'succeeded'].includes(value) ? 'good' : ['blocked', 'stale', 'error', 'failed'].includes(value) ? 'warn' : 'neutral'}>{value.replaceAll('_', ' ')}</Badge>;
const financialFields = new Set(['per_vehicle', 'batch', 'batch_increase', 'annual_cost', 'wholesale_basis', 'wholesale', 'duty_delta', 'principal', 'receivable', 'eligible_receivable', 'nonrefundable', 'cash', 'interest', 'cogs_benefit', 'inventory_reduction', 'credit', 'vehicle_cost', 'battery_landed', 'batch_savings', 'limit']);
const fieldNames: Record<string, string> = {
  per_vehicle: 'Cost / vehicle',
  batch: 'Batch cost',
  batch_increase: 'Batch increase',
  annual_cost: 'Annual cost',
  annual_volume: 'Vehicles / year',
  wholesale_basis: 'Reference sale price',
  wholesale: 'Dealer price',
  duty_delta: 'Duty change / vehicle',
  quote_ids: 'Quote versions',
  hypothetical: 'Uses price assumptions',
  cogs_benefit: 'COGS benefit',
  inventory_reduction: 'Inventory reduction',
  purchase_request: 'Purchase request',
  battery_landed: 'Battery landed cost',
  amendment_applied: 'Amendment applies'
};
export function RecordValues({
  value,
  compact = false
}: {
  value: any;
  compact?: boolean;
}) {
  if (value === null || value === undefined) return <p>—</p>;
  if (typeof value !== 'object') return <p>{String(value)}</p>;
  const entries = Object.entries(value),
    visible = compact ? entries.filter(([key]) => financialFields.has(key) || ['quantity', 'supplier', 'party', 'coverage'].includes(key)) : entries;
  const primary = compact ? visible.slice(0, 4) : entries,
    rest = compact ? entries.filter(([key]) => !primary.some(([k]) => k === key)) : [];
  const render = (list: [string, unknown][]) => <dl className="record-values">{list.map(([key, v]) => <div key={key}><dt>{fieldNames[key] ?? key.replaceAll('_', ' ')}</dt><dd>{typeof v === 'boolean' ? v ? 'Yes' : 'No' : financialFields.has(key) && typeof v !== 'object' ? money(String(v)) : typeof v === 'object' ? JSON.stringify(v) : String(v)}</dd></div>)}</dl>;
  return <div>{render(primary)}{rest.length > 0 && <details className="calculation-detail"><summary>More details<ChevronDown size={12} /></summary>{render(rest)}</details>}</div>;
}
export function CheckSummary({
  checks
}: {
  checks: Decision['checks'];
}) {
  const failures = checks.filter(c => !c.passed),
    labels = [...new Set(checks.map(c => c.label))];
  return <section className="checks-section"><div className={'verification-summary ' + (failures.length ? 'needs-review' : '')}><ShieldCheck size={19} /><div><strong>{failures.length ? 'Review required' : `${labels.length} verification checks passed`}</strong><p>{failures.length ? failures.map(c => c.detail).join(' ') : 'Amounts, parties, coverage and document versions checked.'}</p></div></div><details className="details-section"><summary>View verification details<ChevronDown size={15} /></summary>{labels.map(label => {
        const group = checks.filter(c => c.label === label),
          passed = group.every(c => c.passed);
        return <div className="check-row" key={label}>{passed ? <CheckCircle2 className="check-good" size={16} /> : <AlertCircle className="check-warn" size={16} />}<div><strong>{label}</strong><p>{group.find(c => !c.passed)?.detail ?? group[0].detail}</p></div></div>;
      })}</details></section>;
}
export function Timeline({
  events
}: {
  events: DeskState['events'];
}) {
  return <ol className="timeline">{events.map(e => <li key={e.id}><span className="timeline-dot" /><div><div className="event-heading"><strong>{agentLabel(e.actor)}</strong><time>{date(e.created_at)}</time></div><p>{e.message}</p>{e.data && Object.keys(e.data).length > 0 && <details><summary>View recorded details</summary><pre>{JSON.stringify(e.data, null, 2)}</pre></details>}</div></li>)}</ol>;
}
