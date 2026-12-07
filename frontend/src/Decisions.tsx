import { useEffect,useState } from 'react';
import { Link, useLocation,useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, Check, CheckCircle2, ChevronDown, ChevronRight, FileText, Loader2, ShieldCheck, AlertCircle, ExternalLink } from 'lucide-react';
import { api, money, type Decision, type RulePreview } from './api';
import { useDesk } from "./context";
import { Badge } from "./ui";
import { Status } from "./ui";
import { RecordValues } from "./ui";
import { CheckSummary } from "./ui";
import { Timeline } from "./ui";
export default function Decisions() {
  const {
    state
  } = useDesk();
  const {
    id
  } = useParams();
  const navigate = useNavigate();
  const visible = [...state.decisions].sort((a, b) => (a.status === 'pending' ? 0 : 1) - (b.status === 'pending' ? 0 : 1));
  const chosen = state.decisions.find(d => d.id === id) ?? visible[0];
  return <div className="page decision-page"><div className="page-heading"><div><span className="eyebrow">YOUR FINANCE TEAM</span><h1>Decisions</h1><p>Check the evidence. Push back. Decide what happens.</p></div><Badge>{visible.filter(d => d.status === 'pending').length} need your review</Badge></div>{!chosen ? <div className="empty"><CheckCircle2 size={36} /><h2>You’re up to date.</h2><p>Start an investigation from the vehicle workspace.</p><Link className="primary" to="/">Open Workspace<ArrowRight size={16} /></Link></div> : <div className="decision-layout"><aside className="decision-queue" aria-label="Decision queue">{visible.map(d => <button className={d.id === chosen.id ? 'selected' : ''} key={d.id} onClick={() => navigate('/decisions/' + d.id)}><span><Status value={d.status} /><small>v{d.version}</small></span><strong>{d.title}</strong><span>{money(d.amount)}<ChevronRight size={16} /></span></button>)}</aside><DecisionDetail key={chosen.id} decision={chosen} /></div>}</div>;
}
function DecisionDetail({
  decision: d
}: {
  decision: Decision;
}) {
  const {
    world,
    state,
    refresh,
    openEvidence,
    notify,beginAction,finishAction
  } = useDesk();
  const navigate = useNavigate();
  const [objection, setObjection] = useState(''),
    [evidence, setEvidence] = useState(''),
    [revisionOpen, setRevisionOpen] = useState(false),
    [rule, setRule] = useState<RulePreview | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('');
  const location=useLocation();
  useEffect(()=>{if(new URLSearchParams(location.search).get('revise')==='1')setRevisionOpen(true)},[location.search]);
  const parent = state.decisions.find(v => v.id === d.previous_id),
    child = state.decisions.find(v => v.previous_id === d.id);
  const currentCase = state.cases.find(c => c.id === d.case_id);
  const respond = async (action: string, allowRule = false) => {
    setBusy(true);
    setError('');
    const activity=beginAction(action==='approve'?'Record CFO approval':action==='revise'?'Review your objection':action==='accept_explanation'?'Accept the supported explanation':'Close the reviewed item','Rechecking the proposal version, evidence and exact calculation.','review',d.case_id);
    try {
      const result = await api<{
        decision: Decision;
      }>('/decisions/' + d.id + '/respond', {
        action,
        version: d.version,
        ...(action === 'revise' ? {
          objection,
          evidence_id: evidence || undefined
        } : {}),
        ...(allowRule ? {
          allow_rule: true,
          rule_fingerprint: rule?.fingerprint
        } : {})
      });
      await refresh();
      setRule(null);
      setRevisionOpen(false);
      if (result.decision.id !== d.id) navigate('/decisions/' + result.decision.id);
      notify(action === 'approve' ? 'Approved. The result is recorded in History.' : action === 'close' ? 'Review closed. No new financial action was executed.' : action === 'accept_explanation' ? 'Explanation accepted. Review the unchanged amount and approve once.' : 'Replacement ready for your review.');
      finishAction(activity,action==='approve'?'Approval saved through the gateway. The result is in the audit record.':action==='revise'?'Linked replacement created. Review its checks and calculation before approving.':'Your decision is recorded. Any remaining proposals still require review.');
    } catch (e) {
      setError((e as Error).message);
      finishAction(activity,(e as Error).message,'blocked');
      await refresh();
    } finally {
      setBusy(false);
    }
  };
  const previewRule = async () => {
    setBusy(true);
    const activity=beginAction('Check the proposed authorization','Running the regression cases against the rule matcher.','review',d.case_id);
    try {
      setRule(await api<RulePreview>('/decisions/' + d.id + '/rule-preview'));
      finishAction(activity,'Rule checks are ready. Activation still requires your explicit approval.');
    } catch (e) {
      setError((e as Error).message);
      finishAction(activity,(e as Error).message,'blocked');
    } finally {
      setBusy(false);
    }
  };
  const history = state.events.filter(e => e.case_id === d.case_id);
  const executed = state.events.some(e => e.kind === 'approved' && e.data?.decision_id === d.id);
  const posted = executed && state.journal.some(j => j.case_id === d.case_id && (j.action === d.kind || j.action.startsWith(d.kind + ':correction:')));
  const revisable = !child && (d.status === 'pending' || d.status === 'approved' || d.status === 'closed' && executed);
  const zeroSettlement = d.kind === 'dealer-b' && Number(d.amount) === 0 && !d.unresolved;
  return <article className="decision-detail"><div className="decision-title-row"><Badge tone={currentCase?.mode === 'live' ? 'blue' : 'neutral'}>{currentCase?.mode === 'live' ? 'Live · Anthropic' : 'Recorded run'}</Badge><span className="muted">Proposal v{d.version} · {d.id}</span></div><h2>{d.title}</h2>{d.description !== d.explanation && <p className="decision-description">{d.description}</p>}<div className="decision-amount"><div><span className="amount-label">{d.kind === 'supplier' ? 'Projected savings / vehicle' : d.kind === 'forecast' ? 'Forecast for ten vehicles' : d.kind.startsWith('price-') ? 'Dealer price / vehicle' : 'Proposed amount'}</span><strong>{money(d.amount)}</strong></div><Status value={d.status} /></div><div className="explanation"><span className="eyebrow">WHY THIS ACTION</span><p>{d.explanation}</p></div>
  {d.automatic && <div className="notice good"><ShieldCheck size={20} /><div><strong>Executed under your rule</strong><p>No individual approval was recorded for this proposal. Rule {d.rule_id} supplied the authorization.</p></div></div>}
  {(parent || child || d.objection) && <section className="revision-summary"><h3>Review history</h3>{parent && <p>Replaces <Link to={'/decisions/' + parent.id}>v{parent.version} · {money(parent.amount)}</Link>.</p>}{(d.objection || parent?.objection) && <blockquote>“{d.objection || parent?.objection}”</blockquote>}{child && <Link to={'/decisions/' + child.id}>Review replacement v{child.version}<ArrowRight size={14} /></Link>}{d.unresolved && <p className="warning-text">An objection remains unresolved. This case cannot execute automatically.</p>}</section>}
  <div className="before-after"><div><span>Before</span><RecordValues value={d.before} compact /></div><ArrowRight size={19} /><div><span>After approval</span><RecordValues value={d.after} compact /></div></div>
  <CheckSummary checks={d.checks} />

  <section className="evidence-section"><h3>Source evidence · saved with this version</h3><div>{d.evidence.map(id => {
          const snapshot = d.evidence_snapshots?.find(e => e.id === id);
          return <button className="evidence-link" key={id} onClick={() => openEvidence(id, snapshot)}><FileText size={16} /><span>{snapshot?.title ?? world?.evidence.find(e => e.id === id)?.title ?? id}</span><ExternalLink size={13} /></button>;
        })}</div></section>
  {revisable && <section className="review-actions"><h3>{posted ? 'Review posted action' : executed ? 'Review approved action' : 'Your decision'}</h3><p className="helper">{posted ? 'A correction creates a new entry. The posted record stays intact.' : executed ? 'A change creates a linked proposal. The approved record stays in History.' : 'Approval applies to this version and its checked evidence.'}</p>{error && <p className="inline-error" role="alert">{error}</p>}
   {revisionOpen && <div className="revision-form"><label htmlFor="objection">What should the team reconsider?</label><textarea id="objection" value={objection} onChange={e => setObjection(e.target.value)} placeholder="Explain your objection or the new information." rows={3} /><label htmlFor="supporting-document">Supporting document</label><select id="supporting-document" value={evidence} onChange={e => setEvidence(e.target.value)}><option value="">No new evidence</option>{world?.evidence.filter(v => ['amendment-b', 'waiver-b', 'wrong-party-waiver', 'corrected-consumption'].includes(v.id)).map(v => <option key={v.id} value={v.id}>{v.title}</option>)}</select><div className="button-row"><button className="primary" disabled={busy || !objection.trim()} onClick={() => respond('revise')}>Request revision<ArrowRight size={15} /></button><button className="secondary" onClick={() => setRevisionOpen(false)}>Cancel</button></div></div>}
   {rule && <div className="rule-preview"><h3>Allow matching future cases</h3><p>Maximum {money(rule.limit)} per case. The reviewed contract, formula and evidence requirements must still match.</p><RecordValues value={rule.scope} />{rule.tests.map((t, i) => <div className="regression-row" key={i}>{t.passed ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}<span>{t.name}</span><strong>{t.passed ? 'Pass' : 'Stop'}</strong></div>)}<div className="button-row"><button className="primary" disabled={busy || !rule.eligible || rule.tests.some(t => !t.passed)} onClick={() => respond('approve', true)}>Approve & activate rule</button><button className="secondary" onClick={() => setRule(null)}>Cancel</button></div></div>}
   {!revisionOpen && !rule && <><div className="button-row">{d.status === 'pending' && <button className="primary" disabled={busy || d.unresolved} onClick={() => respond(zeroSettlement ? 'close' : 'approve')}>{busy ? <Loader2 size={16} className="spin" /> : <Check size={16} />} {zeroSettlement ? 'Confirm $0 & close' : 'Approve once'}</button>}<button className={executed ? 'primary' : 'secondary'} disabled={busy} onClick={() => setRevisionOpen(true)}>{posted ? 'Request correction' : 'Request revision'}</button></div><div className="approval-extras">{d.unresolved && d.objection && d.kind !== 'dealer-b' && <button disabled={busy} onClick={() => respond('accept_explanation')}>Accept explanation · keep {money(d.amount)}</button>}{d.status === 'pending' && ['dealer-a', 'repeat-credit'].includes(d.kind) && <button disabled={busy || d.unresolved} onClick={previewRule}><ShieldCheck size={15} />Allow similar cases</button>}{d.status !== 'closed' && <button className="close-case" disabled={busy} onClick={() => respond('close')}>{executed ? 'Close reviewed item' : 'Close case without action'}</button>}</div></>}
  </section>}
  {d.status !== 'pending' && error && <p role="alert" className="inline-error">{error}</p>}
  <details className="details-section case-timeline"><summary>Case activity · {history.length} events<ChevronDown size={15} /></summary><Timeline events={history} /></details>
 </article>;
}
