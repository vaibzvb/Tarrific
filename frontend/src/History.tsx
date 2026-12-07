import { useEffect, useState } from 'react';
import { ChevronDown, FileText, History } from 'lucide-react';
import { api, money, type DeskState, type Decision } from './api';
import { useDesk } from "./context";
import { Badge } from "./ui";
import { Status } from "./ui";
import { Timeline } from "./ui";
export default function HistoryPage() {
  const {
    state,
    notify,
    openEvidence
  } = useDesk();
  const [tab, setTab] = useState('activity'),
    [all, setAll] = useState(false);
  const [archive, setArchive] = useState<{
    events: DeskState['events'];
    decisions: Decision[];
  } | null>(null);
  const [books, setBooks] = useState<{
    text: string;
    valid: boolean;
    export_error: string | null;
  } | null>(null);
  useEffect(() => {
    if (tab === 'ledger') api<typeof books>('/books').then(setBooks).catch(e => notify(e.message));
    if (all) api<typeof archive>('/history').then(setArchive).catch(e => notify(e.message));
  }, [tab, state.revision, all]);
  const events = all ? archive?.events ?? [] : state.events;
  return <div className="page history-page"><div className="page-heading"><div><span className="eyebrow">EVERY STEP, RECORDED</span><h1>History</h1><p>Evidence, decisions and accounting entries stay connected.</p></div><Badge>{events.length} events</Badge></div>
  <div className="history-controls"><div className="segmented light"><button aria-pressed={tab === 'activity'} onClick={() => setTab('activity')}>Activity</button><button aria-pressed={tab === 'ledger'} onClick={() => setTab('ledger')}>Ledger · {state.journal.length}</button></div>{tab === 'activity' && <label className="history-toggle"><input type="checkbox" checked={all} onChange={e => setAll(e.target.checked)} />Include earlier encounters</label>}</div>
  {tab === 'activity' ? events.length ? <div className="history-content">{all && <details className="details-section"><summary>Saved proposals · {archive?.decisions.length ?? 0}<ChevronDown size={15} /></summary>{archive?.decisions.map(d => <article className="archived-proposal" key={d.id}><div className="section-heading"><h3>{d.title}</h3><Status value={d.status} /></div><p>{money(d.amount)} · v{d.version} · {d.id}</p><p>{d.explanation}</p>{d.evidence_snapshots?.map(doc => <button className="evidence-link" key={doc.id} onClick={() => openEvidence(doc.id, doc)}><FileText size={14} />{doc.title} · v{doc.version}</button>)}</article>)}</details>}<Timeline events={[...events].reverse()} /></div> : <div className="empty"><History size={34} /><h2>No activity yet.</h2><p>Your first investigation will appear here.</p></div> : <div className="history-content"><div className="section-heading"><h2>Committed journal</h2><Badge tone={books?.valid ? 'good' : 'warn'}>{books?.valid ? 'Balanced · Beancount checked' : 'Export pending'}</Badge></div>{state.journal.map(j => <article key={j.id} className="journal-entry"><h3>{j.description}</h3><p>{j.id} · {j.action}</p><table><thead><tr><th>Account</th><th>USD</th></tr></thead><tbody>{j.lines.map((l, i) => <tr key={i}><td>{l.account}</td><td>{money(l.amount)}</td></tr>)}</tbody></table></article>)}{books?.export_error && <p className="inline-error">{books.export_error}</p>}<details className="details-section"><summary>View Beancount output<ChevronDown size={15} /></summary><pre className="book-output">{books?.text}</pre></details></div>}
 </div>;
}
