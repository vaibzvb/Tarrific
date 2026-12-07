import { useCallback, useEffect, useRef, useState } from 'react';
import { NavLink, Link, Route, Routes, useLocation } from 'react-router-dom';
import { Loader2, X, AlertCircle,RotateCcw } from 'lucide-react';
import { api, emptyState, type World, type DeskState, type Evidence } from './api';
import { Context } from "./context";
import Workspace from "./Workspace";
import Decisions from "./Decisions";
import HistoryPage from "./History";
import RulesPage from "./Rules";
import AgentCompanion from './AgentCompanion';
import type {AgentAction,ActivityStatus} from './agentState';
export default function App() {
  const [world, setWorld] = useState<World | null>(null),
    [state, setState] = useState(emptyState),
    [error, setError] = useState(''),
    [toast, setToast] = useState(''),
    [evidence, setEvidence] = useState<Evidence | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const [agentAction,setAgentAction]=useState<AgentAction|null>(null);
  const [agentOpen,setAgentOpen]=useState(false);
  const [resetting,setResetting]=useState(false);
  const actionSequence=useRef(0);
  const beginAction=useCallback((title:string,detail:string,kind:AgentAction['kind']='calculation',caseId?:string)=>{
    const id=++actionSequence.current;
    setAgentAction({id,title,detail,kind,caseId,status:'working'});
    setAgentOpen(true);
    return id;
  },[]);
  const finishAction=useCallback((id:number,detail:string,status:ActivityStatus='done')=>{
    setAgentAction(current=>current?.id===id?{...current,detail,status}:current);
  },[]);
  const watchCase=useCallback((caseId:string,title:string)=>{
    setAgentAction({id:++actionSequence.current,title,detail:'Request recorded. Following the agent checks.',kind:'workflow',caseId,status:'working'});
    setAgentOpen(true);
  },[]);
  const showAgent=useCallback((caseId?:string)=>{
    if(caseId)watchCase(caseId,state.cases.find(c=>c.id===caseId)?.title??'Agent pipeline');
    else if(!agentAction&&state.cases[0])watchCase(state.cases[0].id,state.cases[0].title);
    setAgentOpen(true);
  },[agentAction,state.cases,watchCase]);
  const closeAgent=useCallback(()=>setAgentOpen(false),[]);
  const location = useLocation();
  const refresh = useCallback(async () => {
    const [w, s] = await Promise.all([api<World>('/world'), api<DeskState>('/state')]);
    setWorld(w);
    setState(s);
    setError('');
  }, []);
  const agentRunning=state.cases.some(c=>['queued','running'].includes(c.status));
  useEffect(() => {
    refresh().catch(e => setError(e.message));
    const id = setInterval(() => refresh().catch(e => setError(e.message)), agentRunning?350:2500);
    return () => clearInterval(id);
  }, [refresh,agentRunning]);
  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(''), 5000);
    return () => clearTimeout(id);
  }, [toast]);
  useEffect(() => {
    setAgentOpen(false);
    document.querySelector<HTMLElement>('main')?.focus({
      preventScroll: true
    });
  }, [location.pathname]);
  const openEvidence = async (id: string, snapshot?: Evidence) => {
    const actionId=beginAction('Open source evidence','Loading the document saved with this proposal.','view');
    try {
      const doc = snapshot ?? (await api<Evidence>('/evidence/' + encodeURIComponent(id)));
      setEvidence(doc);
      dialog.current?.showModal();
      finishAction(actionId,'Opened '+doc.title+' · version '+doc.version);
    } catch (e) {
      setToast((e as Error).message);
      finishAction(actionId,(e as Error).message,'blocked');
    }
  };
  const pending = state.decisions.filter(d => d.status === 'pending').length;
  const startFresh=async()=>{
    setResetting(true);
    const action=beginAction('Start a clean demo','Archiving earlier runs and revoking their automatic permissions.','review');
    try{
      await api('/demo/reset',{});
      for(const key of Object.keys(localStorage))if(key.startsWith('tariffic.'))localStorage.removeItem(key);
      window.location.replace('/');
    }catch(e){finishAction(action,(e as Error).message,'blocked');setToast((e as Error).message);setResetting(false)}
  };
  return <Context.Provider value={{
    world,
    state,
    refresh,
    openEvidence,
    notify: setToast,agentAction,agentOpen,beginAction,finishAction,watchCase,showAgent,closeAgent
  }}>
  <a className="skip-link" href="#main">Skip to workspace</a>
  <header className="topbar"><Link to="/" className="wordmark" aria-label="Tariffic home">TARIFFIC<span className="wordmark-dot" /></Link><nav aria-label="Main navigation"><NavLink end to="/">Workspace</NavLink><NavLink to="/decisions">Decisions{pending > 0 && <span className="nav-count">{pending}</span>}</NavLink><NavLink to="/history">History</NavLink></nav><div className="header-right"><button className="clean-start" disabled={!world||resetting||agentRunning} onClick={startFresh} title="Archive runs, revoke prior rules and reset the demo. Credentials, sources and spending history are retained.">{resetting?<Loader2 size={13} className="spin"/>:<RotateCcw size={13}/>}Start fresh</button><NavLink to="/rules" className="secondary-nav">Rules & sources</NavLink><span className="avatar">CF</span><span className="cfo-label">CFO workspace</span></div></header>
  {error && <div role="alert" className="connection-error"><AlertCircle size={16} />{error}. Check the local backend on port 8010.<button onClick={() => refresh().catch(e => setError(e.message))}>Retry</button></div>}
  <main id="main" tabIndex={-1}><Routes><Route path="/" element={world ? <Workspace /> : <div className="loading"><Loader2 className="spin" />Opening your workspace…</div>} /><Route path="/decisions" element={<Decisions />} /><Route path="/decisions/:id" element={<Decisions />} /><Route path="/history" element={<HistoryPage />} /><Route path="/rules" element={<RulesPage />} /><Route path="*" element={<div className="empty"><h1>Page not found</h1><Link to="/">Return to Workspace</Link></div>} /></Routes></main>
  <div className="toast" role="status" aria-live="polite">{toast}</div>
  <AgentCompanion/>
  <dialog ref={dialog} className="document-dialog" onClose={() => setEvidence(null)}><div className="document-heading"><div><span className="eyebrow">Source document · {evidence?.version}</span><h2>{evidence?.title}</h2></div><button className="icon-button" aria-label="Close document" onClick={() => dialog.current?.close()}><X /></button></div><p className="muted">{evidence?.party} · {evidence?.kind} · {evidence?.id}</p><pre className="document-content">{evidence?.content}</pre></dialog>
 </Context.Provider>;
}
