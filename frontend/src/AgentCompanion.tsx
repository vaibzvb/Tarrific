import {Link,useLocation} from 'react-router-dom';
import {ArrowRight,Check,ChevronDown,Clock3,FileCheck2,Loader2,MessageSquare,ShieldCheck,X,AlertCircle} from 'lucide-react';
import {useDesk} from './context';
import {deriveAgentView} from './agentState';
import {money} from './api';
import './agent.css';

const STATUS={queued:'Queued',working:'Working',needs_review:'Needs your review',done:'Complete',blocked:'Stopped for review'};
function Mascot({active=false}:{active?:boolean}){
 return <span className={'agent-mascot '+(active?'active':'')} aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M13 16Q24 10 35 16L37 31Q24 39 11 31Z" fill="currentColor"/><path d="M17 23v3m14-3v3" stroke="white" strokeWidth="3.5" strokeLinecap="round"/><path d="M21 31h6" stroke="white" strokeWidth="1.5" strokeLinecap="round"/><path d="M24 10V6" stroke="currentColor" strokeWidth="2"/><circle cx="24" cy="5" r="2.5" fill="#648af5"/></svg><span className="mascot-dot"/></span>;
}
export default function AgentCompanion(){
 const{pathname}=useLocation();
 const{state,agentAction:action,agentOpen,showAgent,closeAgent}=useDesk();
 const caseId=action?.caseId??(!action?state.cases[0]?.id:undefined);
 const view=caseId?deriveAgentView(state,caseId):null;
 const localAction=action&&action.kind!=='workflow';
 const status=localAction&&(action.status==='working'||action.status==='blocked'||!view)?action.status:view?.status??action?.status??'done';
 const working=status==='working'||status==='queued';
 const mode=action?.kind==='view'?'View update':action?.kind==='review'?'CFO action':action?.kind==='source'?'Reference import':action?.kind==='calculation'?'Preview calculation':view?.current?.mode==='live'?'Live agent run':view?.current?.mode==='recorded'?'Recorded agent run':'Agent request';
 const events=view?.events.filter(e=>['model_started','tool','finding','run_error','approved','closed','revision_requested','objection_withdrawn'].includes(e.kind))??[];
 const latest=events.at(-1);
 const sourceJob=action?.kind==='source'&&action.status==='working'?state.sources.reservation:null;
 const detail=localAction?action.detail:status==='needs_review'?`${view?.pending.length} proposal${view?.pending.length===1?'':'s'} ready. Nothing executes without your approval or an authorized rule.`:status==='blocked'?latest?.data.reason??'The run stopped. Open the record for the checks and missing information.':status==='done'?view?.decisions.some(d=>d.automatic)?'Executed under your standing rule. The individual case did not receive a human approval.':'The result is recorded. No pending CFO decisions.':latest?.message??action?.detail??'Choose a supplier to preview costs, or record a scenario for an agent audit.';
 const first=view?.pending.find(d=>pathname==='/decisions/'+d.id)??view?.pending[0];
 return <div className={'agent-companion '+(agentOpen?'is-open':'')}>
  {agentOpen&&<aside className="agent-panel" aria-label="Agent activity" onKeyDown={e=>{if(e.key==='Escape')closeAgent()}}>
   <header className="agent-panel-header"><Mascot active={working}/><div><strong>Tariffic agents</strong><span>{action?.title??view?.current?.title??'Your finance team'}</span></div><button className="agent-close" aria-label="Minimize agent panel" onClick={closeAgent}><X size={17}/></button></header>
   <div className="agent-panel-body">
    <div className="agent-status-heading"><span className={'agent-status '+status}>{working?<Loader2 size={13} className="spin"/>:status==='blocked'?<AlertCircle size={13}/>:status==='needs_review'?<MessageSquare size={13}/>:<Check size={13}/>} {STATUS[status]}</span><span className="agent-mode">{mode}</span></div>
    <p className="agent-current-task" role="status" aria-live="polite" aria-atomic="true">{sourceJob?.run_id?`Apify run ${sourceJob.run_id}: ${sourceJob.status}. Checking the saved result before importing it.`:detail}</p>
    {view?<>
     <div className="pipeline-heading"><h3>Pipeline</h3><span>{view.completedSteps} / {view.steps.length} complete</span></div>
     <ol className="agent-pipeline">{view.steps.map((step,index)=><li key={step.key} className={step.status}><span className="pipeline-node">{step.status==='done'?<Check size={12}/>:step.status==='working'?<Loader2 size={12} className="spin"/>:step.status==='failed'?<X size={12}/>:index+1}</span><strong>{step.label}</strong><span>{step.status==='waiting'?'Your decision':step.status==='done'?'Checked':step.status==='working'?'In progress':step.status==='failed'?'Stopped':'Next'}</span></li>)}</ol>
     <div className="agent-roster">{view.agents.map(agent=><div key={agent.role} className={'agent-seat '+agent.status}><span className="seat-dot"/><strong>{agent.name}</strong><span>{agent.status==='not_needed'?'Not needed':agent.status==='queued'?'Queued':agent.status==='working'?'Working':agent.status==='failed'?'Stopped':'Done'}</span></div>)}</div>
     {events.length>0&&<section className="agent-notes"><h3>What happened</h3>{events.slice(-3).map(event=><p key={event.id}>{event.kind==='approved'?<ShieldCheck size={13}/>:event.kind==='run_error'?<AlertCircle size={13}/>:<FileCheck2 size={13}/>}<span>{event.message}</span></p>)}</section>}
    </>:<div className="preview-agent-result"><FileCheck2 size={24}/><div><strong>{action?.kind==='source'?'Bounded reference import':working?'Updating the scenario':'Ready to record'}</strong><p>{action?.kind==='source'?'One approved official page. No financial rule changes or automatic launch retries.':action?.kind==='view'?'View controls use no model credits.':'Preview calculations use the saved quotes and tariff records. No model credits are used.'}</p></div></div>}
   </div>
   <footer className="agent-panel-footer">{first?<><div className="agent-intervention"><span>{first.unresolved?'Evidence or clarification needed':'Waiting for the CFO'}</span><strong>{first.title}</strong><b>{money(first.amount)}</b></div><div className="agent-review-links"><Link className="primary" onClick={closeAgent} to={'/decisions/'+first.id}>{first.unresolved?'Review evidence':'Review & approve'}<ArrowRight size={14}/></Link><Link className="secondary" onClick={closeAgent} to={'/decisions/'+first.id+'?revise=1'}>Decline / revise</Link></div></>:view?<Link className="agent-history-link" onClick={closeAgent} to="/history">Open the audit history<ArrowRight size={14}/></Link>:<button className="agent-history-link" onClick={closeAgent}>Continue exploring<ChevronDown size={14}/></button>}</footer>
  </aside>}
  <button className="agent-launcher" aria-label={agentOpen?'Minimize Tariffic agents':'Open Tariffic agents'} aria-expanded={agentOpen} onClick={()=>agentOpen?closeAgent():showAgent()}><Mascot active={working}/><span><strong>Tariffic agents</strong><small>{action||view?STATUS[status]:'Ready when you are'}</small></span>{status==='needs_review'?<span className="agent-attention">{view?.pending.length}</span>:working?<Clock3 size={15}/>:<span className="launcher-dot"/>}</button>
 </div>;
}
