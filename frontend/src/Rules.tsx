import { useState } from 'react';
import { ArrowRight, ArrowUpRight, FileText, Loader2, RotateCcw, Scale, ShieldCheck, ExternalLink } from 'lucide-react';
import { api, money, date, type Case } from './api';
import {AGENT_ROLES,agentLabel} from './agentState';
import { useDesk } from "./context";
import { Badge } from "./ui";
import { RecordValues } from "./ui";
export default function RulesPage() {
  const {
    world,
    state,
    refresh,
    notify,beginAction,finishAction,watchCase,openEvidence
  } = useDesk();
  const [busy, setBusy] = useState(false);
  const source = state.sources;
  const replay = async (learned: boolean) => {
    setBusy(true);
    const action=beginAction('Prepare the next encounter','Creating a fresh demo ledger. Saved rules and history remain available.','review');
    try {
      await api('/replay', {
        learned
      });
      await refresh();
      finishAction(action,learned?'Fresh ledger ready with your authorized rules.':'First encounter ready. All proposals require review.');
      notify(learned ? 'Fresh ledger ready with your selected authorizations.' : 'First encounter ready. Existing rules will not execute in this run.');
    } catch (e) {
      finishAction(action,(e as Error).message,'blocked');
      notify((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const refreshSource = async () => {
    setBusy(true);
    const action=beginAction('Refresh public references','Checking the bounded source import. The last good snapshot stays available.','source');
    try {
      await api('/sources/refresh', {});
      await refresh();
      finishAction(action,'Reference import checked. The saved snapshot is available in Sources and the evidence inbox.');
      notify('Reference import checked. Open History for the outcome.');
    } catch (e) {
      finishAction(action,(e as Error).message,'blocked');
      notify((e as Error).message);
      await refresh();
    } finally {
      setBusy(false);
    }
  };
  return <div className="page rules-page"><div className="page-heading"><div><span className="eyebrow">YOUR AUTHORITY, MADE EXPLICIT</span><h1>Rules & sources</h1><p>You choose what the team may handle without asking again.</p></div></div><div className="settings-grid"><section className="settings-section"><ShieldCheck size={24} /><h2>Approved rules</h2>{state.rules.length === 0 ? <p>No automatic permissions yet. Review a supported dealer credit to authorize matching future cases.</p> : state.rules.map(r => <article className="rule-item" key={r.id}><div className="section-heading"><strong>{r.id}</strong><Badge tone={r.revoked ? 'warn' : 'good'}>{r.revoked ? 'Revoked' : 'Active'}</Badge></div><p>Limit {money(r.limit)} per case</p><RecordValues value={r.scope} />{!r.revoked && <button className="secondary" disabled={busy} onClick={async () => {
            setBusy(true);
            const action=beginAction('Revoke authorization','Stopping future execution under this rule.','review');
            try {
              await api('/rules/' + r.id + '/revoke', {});
              await refresh();
              finishAction(action,'Rule revoked. Future cases require your review.');
              notify('Rule revoked. Future cases require review.');
            } catch (e) {
              finishAction(action,(e as Error).message,'blocked');
              notify((e as Error).message);
            } finally {
              setBusy(false);
            }
          }}>Revoke authorization</button>}</article>)}</section><section className="settings-section"><RotateCcw size={24} /><h2>Run the next encounter</h2><p>Start a fresh demo ledger. Prior observations and your rule history remain available in the durable record.</p><div className="button-column"><button className="secondary" disabled={busy} onClick={() => replay(false)}>First encounter · no rules</button><button className="primary" disabled={busy} onClick={() => replay(true)}>Repeat with learned rules<ArrowRight size={16} /></button><button className="text-button" disabled={busy} onClick={async () => {
            setBusy(true);
            const action=beginAction('Check the new invoice','Recording a fresh invoice for independent verification.','workflow');
            try {
              const created=await api<Case>('/cases', {
                kind: 'repeat',
                mode: 'recorded',
                learned: true
              });
              watchCase(created.id,'Check the new $600 invoice');
              await refresh();
              notify('Independent $600 invoice checked. Review Decisions and History.');
            } catch (e) {
              finishAction(action,(e as Error).message,'blocked');
              notify((e as Error).message);
            } finally {
              setBusy(false);
            }
          }}>Check the new $600 invoice<ArrowUpRight size={15} /></button></div></section><section className="settings-section source-settings"><FileText size={24} /><h2>{source.scope==='headings-only'?'Policy bulletin watch':'Public references'}</h2><div className="section-heading"><span>Apify app connection</span><Badge tone={source.configured ? 'good' : 'neutral'}>{source.configured ? 'Token configured' : 'Not configured'}</Badge></div><p className="source-actor">{source.actor}</p><dl className="record-values"><div><dt>Remaining verification budget</dt><dd>${source.remaining_budget ?? '1'} / $1</dd></div><div><dt>Last successful import</dt><dd>{source.last_success ? date(source.last_success) : 'None yet'}</dd></div>{source.reservation && <div><dt>Import status</dt><dd>{source.reservation.status}</dd></div>}</dl><p>{source.scope==='headings-only'?'Your Apify Actor watches bulletin headings for changes. Each result is compared with a direct check of the approved official page. Headings flag a review; they do not establish rates or policy.':'One approved official page per explicit refresh.'} Replays use saved snapshots. Public references cannot authorize financial actions.</p><a className="source-url" href={source.approved_url ?? 'https://content.govdelivery.com/accounts/USDHSCBP/bulletins/412cc7f'} target="_blank" rel="noreferrer">CBP-published bulletin<ExternalLink size={14} /></a><button className="secondary" disabled={busy || !source.configured} onClick={refreshSource}>{busy ? <Loader2 size={15} className="spin" /> : <RotateCcw size={15} />}Refresh references</button>{source.latest_snapshot && <><h3>Saved snapshot</h3><RecordValues value={{title:source.latest_snapshot.title,scope:source.latest_snapshot.scope??'page content',change:source.latest_snapshot.change??'imported',publication:source.latest_snapshot.publication??'Not supplied',retrieved:date(source.latest_snapshot.retrieved_at),run:source.latest_snapshot.run_id,hash:source.latest_snapshot.hash}}/><button className="secondary" onClick={()=>openEvidence(source.latest_snapshot.id)}>Review saved source<ArrowUpRight size={14}/></button>{source.latest_snapshot.scope==='headings-only'&&<p className="helper">Review the original bulletin before changing a financial policy. No rules were activated by this import.</p>}</>}</section><section className="settings-section"><Scale size={24} /><h2>Tariffic agents</h2><div className="runtime-roster">{AGENT_ROLES.map(role=><div key={role}><ShieldCheck size={14}/><span>{agentLabel(role)}</span></div>)}</div><div className="section-heading"><span>Live runtime · Claude / Anthropic</span><Badge tone={world?.live.configured ? 'good' : 'neutral'}>{world?.live.configured ? 'Key configured' : 'Not configured'}</Badge></div><p>{world?.live.model ?? 'No model configured'}</p><p>Recorded investigations make no external calls. Live investigations use scoped tools with a six-response ceiling and no automatic retries.</p><p className="helper">All three agents can propose actions. Only you or an explicitly authorized rule can approve them.</p></section></div></div>;
}
