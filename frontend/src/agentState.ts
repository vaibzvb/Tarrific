import type {DeskState} from './api';

export type ActivityStatus='queued'|'working'|'needs_review'|'done'|'blocked';
export type AgentAction={id:number;title:string;detail:string;kind:'calculation'|'view'|'workflow'|'review'|'source';status:ActivityStatus;caseId?:string};
export const AGENT_ROLES=['Tariffs & Accounting','Sourcing','Contract Review'];
const NAMES:Record<string,string>={'Tariffs & Accounting':'Record & audit agent',Sourcing:'Sourcing agent','Contract Review':'Contract review agent'};
export const agentLabel=(role:string)=>NAMES[role]??role;
const KINDS:Record<string,string[]>={tariff:['forecast','price-a','price-b'],sourcing:['supplier'],refund:['nonrefundable','reclass','receipt','dealer-a','dealer-b'],repeat:['repeat-credit']};
const ROLE_KINDS:Record<string,string[]>={'Tariffs & Accounting':['forecast','nonrefundable','reclass','receipt'],Sourcing:['supplier'],'Contract Review':['price-a','price-b','dealer-a','dealer-b','repeat-credit']};
export type StepStatus='pending'|'working'|'waiting'|'done'|'failed';

export function deriveAgentView(state:DeskState,caseId:string){
 const current=state.cases.find(c=>c.id===caseId);
 const events=state.events.filter(e=>e.case_id===caseId);
 const decisions=state.decisions.filter(d=>d.case_id===caseId);
 const pending=decisions.filter(d=>d.status==='pending');
 const expected=current?.required_kinds??KINDS[current?.kind??'']??[];
 const requiredRoles=current?.agents??AGENT_ROLES.filter(r=>ROLE_KINDS[r].some(k=>expected.includes(k)));
 const computed=new Set(events.filter(e=>e.kind==='tool'&&e.data.tool==='calculate').map(e=>e.data.arguments?.kind));
 const finished=!!current&&!['queued','running','blocked'].includes(current.status)&&decisions.length>0&&pending.length===0;
 const status:ActivityStatus=!current?'queued':current.status==='blocked'?'blocked':finished?'done':pending.length?'needs_review':current.status==='running'?'working':'queued';
 const read=events.some(e=>e.kind==='tool'&&['inspect_records','inspect_evidence','calculate'].includes(e.data.tool));
 const calculated=expected.length>0&&expected.every(k=>computed.has(k));
 const proposed=decisions.length>0;
 const stages:[string,string,boolean][]=[['record','Record request',!!current],['read','Read evidence',read],['calculate','Check numbers',calculated],['proposal','Prepare proposal',proposed],['review','CFO decision',finished]];
 let reachedActive=false;
 const steps=stages.map(([key,label,done])=>{
  let value:StepStatus=done?'done':'pending';
  if(!done&&!reachedActive){reachedActive=true;value=status==='blocked'?'failed':key==='review'&&pending.length?'waiting':status==='working'?'working':'pending';}
  return {key,label,status:value};
 });
 const latestStarted=[...events].reverse().find(e=>e.kind==='worker_started');
 const agents=AGENT_ROLES.map(role=>{
  const owned=events.filter(e=>e.actor===role);
  const complete=owned.some(e=>e.kind==='worker_completed')||!!current&&!['queued','running','blocked'].includes(current.status)&&owned.some(e=>e.kind==='tool'&&e.data.tool==='handoff');
  return {role,name:agentLabel(role),status:!requiredRoles.includes(role)?'not_needed':complete?'done':status==='blocked'&&latestStarted?.actor===role?'failed':owned.some(e=>e.kind==='worker_started'||e.kind==='model_started')?'working':'queued'};
 });
 return {current,events,decisions,pending,status,steps,agents,completedSteps:steps.filter(s=>s.status==='done').length};
}
