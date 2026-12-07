export type Supplier = {
  id: string;
  name: string;
  country: string;
  location: string;
  fob: string;
  freight: string;
  rate: string;
  qualified: boolean;
  reason: string;
  quote_id: string;
};
export type Component = {
  id: string;
  name: string;
  sku: string;
  quantity: number;
  unit: string;
  hts: string;
  specs: string[];
  suppliers: Supplier[];
};
export type Evidence = {
  id: string;
  title: string;
  kind: string;
  party: string;
  version: string;
  content: string;
};
export type World = {
  company: string;
  model: string;
  components: Component[];
  evidence: Evidence[];
  approved_supplier: string;
  revision: number;
  live: {
    configured: boolean;
    model: string;
  };
  sources: Record<string, any>;
};
export type PreviewInput = {
  scenario: 'baseline' | 'increase' | 'refund';
  suppliers: Record<string, string>;
  fob: Record<string, string>;
  annual_volume: number;
};
export type Preview = {
  fob: string;
  duty: string;
  freight: string;
  assembly: string;
  landed: string;
  margin: string;
  annual_duty: string;
  projected_savings: string;
  components: {
    id: string;
    supplier_id: string;
    quantity: number;
    fob: string;
    duty: string;
    freight: string;
    landed: string;
    rate: string;
  }[];
  assumptions: boolean;
};
export type Decision = {
  id: string;
  case_id: string;
  kind: string;
  title: string;
  amount: string;
  description: string;
  explanation: string;
  version: number;
  status: string;
  previous_id: string | null;
  evidence: string[];
  evidence_snapshots?: Evidence[];
  checks: {
    label: string;
    passed: boolean;
    detail: string;
  }[];
  before: Record<string, any>;
  after: Record<string, any>;
  objection: string | null;
  unresolved: boolean;
  automatic: boolean;
  rule_id: string | null;
};
export type DeskEvent = {
  id: string | number;
  case_id: string;
  actor: string;
  kind: string;
  message: string;
  created_at: string;
  data: Record<string, any>;
};
export type Rule = {
  id: string;
  version?: number;
  scope: any;
  limit: string;
  revoked: boolean;
  formula?: string;
  [key: string]: any;
};
export type Case = {
  id: string;
  kind: string;
  mode: string;
  status: string;
  title: string;
  created_at: string;
  intent?: string;
  component_id?: string;
  required_kinds?: string[];
  agents?: string[];
};
export type DeskState = {
  cases: Case[];
  decisions: Decision[];
  events: DeskEvent[];
  rules: Rule[];
  journal: {
    id: string;
    case_id: string;
    action: string;
    description: string;
    lines: {
      account: string;
      amount: string;
    }[];
  }[];
  sources: Record<string, any>;
  revision: number;
};
export type RulePreview = {
  eligible: boolean;
  scope: any;
  limit: string;
  tests: {
    name: string;
    passed: boolean;
  }[];
  fingerprint: string;
};
export async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch('/api' + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || data));
  return data;
}
export const money = (value: string | number | undefined) => value === undefined ? '—' : new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  maximumFractionDigits: 2,
  minimumFractionDigits: Number(value) % 1 ? 2 : 0
}).format(Number(value));
export const percent = (value: string | number) => `${Number(value) * 100}%`;
export const date = (value: string) => new Date(value).toLocaleString('en-US', {
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit'
});
export const emptyState: DeskState = {
  cases: [],
  decisions: [],
  events: [],
  rules: [],
  journal: [],
  sources: {},
  revision: 0
};
