import {useEffect,useRef,useState} from 'react';
import {Link} from 'react-router-dom';
import {ArrowDownRight,ArrowRight,Check,ChevronDown,Copy,Loader2,RotateCcw,Flag,ScanLine} from 'lucide-react';
import CarScene,{labels,type Part} from './CarScene';
import {api,money,percent,type Case,type Preview,type PreviewInput} from './api';
import {useDesk} from './context';
import {Icon,Badge} from './ui';
import SupplierCards,{CountryFlag,type SupplierComparison} from './SupplierCards';

const defaultInput:PreviewInput={scenario:'increase',suppliers:{},fob:{},annual_volume:1000};
function useSaved<T>(key:string,initial:T){
 const[value,setValue]=useState<T>(()=>{try{return JSON.parse(localStorage.getItem('tariffic.'+key)||'null')??initial}catch{return initial}});
 useEffect(()=>localStorage.setItem('tariffic.'+key,JSON.stringify(value)),[key,value]);
 return[value,setValue] as const;
}

export default function Workspace(){
 const{world,state,refresh,notify,beginAction,finishAction,watchCase,showAgent}=useDesk();
 const[selected,setSelected]=useSaved<Part>('part','battery');
 const[explosion,setExplosion]=useSaved('explosion',1);
 const[input,setInput]=useSaved<PreviewInput>('preview',defaultInput);
 const[mode,setMode]=useSaved<'recorded'|'live'>('agent-mode',world?.live.configured?'live':'recorded');
 const[preview,setPreview]=useState<Preview|null>(null);
 const[comparison,setComparison]=useState<SupplierComparison|null>(null);
 const[busy,setBusy]=useState(false),[copied,setCopied]=useState(false),[previewError,setPreviewError]=useState(''),[previewLoading,setPreviewLoading]=useState(true);
 const generation=useRef(0),previewAction=useRef<number|null>(null);
 const catalogVersion=JSON.stringify(world?.components);

 useEffect(()=>{
  const number=++generation.current,actionId=previewAction.current;
  setPreviewLoading(true);
  const timer=setTimeout(()=>Promise.all([api<Preview>('/preview',input),api<SupplierComparison>('/components/'+selected+'/suppliers',input)]).then(([calculated,compared])=>{
   if(generation.current!==number)return;
   setPreview(calculated);setComparison(compared);setPreviewError('');setPreviewLoading(false);
   if(actionId!==null){finishAction(actionId,`${labels[selected]} scenario updated. Vehicle cost ${money(calculated.landed)}; duty ${money(calculated.duty)}; margin ${money(calculated.margin)} at the $20,000 reference sale price.`);previewAction.current=null;}
  }).catch(error=>{
   if(generation.current!==number)return;
   setPreview(null);setComparison(null);setPreviewError(error.message);setPreviewLoading(false);
   if(actionId!==null){finishAction(actionId,error.message,'blocked');previewAction.current=null;}
  }),140);
  return()=>clearTimeout(timer);
 },[input,selected,world?.approved_supplier,catalogVersion,finishAction]);

 if(!world)return null;
 const component=world.components.find(c=>c.id===selected)??world.components[0];
 const approvedId=component.id==='battery'?world.approved_supplier:component.id+'-a';
 const supplier=component.suppliers.find(s=>s.id===(input.suppliers[component.id]??approvedId))??component.suppliers[0];
 const row=preview?.components.find(c=>c.id===component.id);
 const running=state.cases.some(c=>['running','queued'].includes(c.status));
 const pending=state.decisions.filter(d=>d.status==='pending').length;
 const latestCase=state.cases[0];
 const latest=[...state.events].reverse().find(e=>e.message);
 const price=Number(input.fob[supplier.id]??supplier.fob);
 const max=component.id==='battery'?15000:component.id==='steel'?5000:component.id==='glass'?2000:500;
 const actionKind=input.scenario==='refund'?'refund':selected==='battery'&&supplier.id!==world.approved_supplier?'sourcing':'tariff';
 const owner=actionKind==='sourcing'?'Sourcing agent':'Record & audit agent + Contract review agent';

 const updateInput=(next:PreviewInput,title:string)=>{
  previewAction.current=beginAction(title,'Recalculating the selected scenario from saved quotes and tariff records.','calculation');
  setPreviewLoading(true);setInput(next);
 };
 const selectPart=(id:Part)=>{
  previewAction.current=beginAction('Inspect '+labels[id],'Loading the component, origin and supplier comparisons.','calculation');
  setPreviewLoading(true);setSelected(id);
  if(id===selected){finishAction(previewAction.current,labels[id]+' is already selected. Costs shown are from the current scenario.');previewAction.current=null;setPreviewLoading(false);}
 };
 const chooseSupplier=(id:string)=>{
  updateInput({...input,suppliers:{...input.suppliers,[component.id]:id},fob:Object.fromEntries(Object.entries(input.fob).filter(([key])=>key===id||!component.suppliers.some(s=>s.id===key)))},'Simulate supplier switch');
 };
 const reset=()=>{
  previewAction.current=beginAction('Reset the preview','Restoring the original preview controls. Approved records are retained.','calculation');
  setInput({...defaultInput});setSelected('battery');setExplosion(1);setPreviewLoading(true);
 };
 const launch=async(intent:'record_audit'|'mark_review')=>{
  setBusy(true);
  const actionId=beginAction(intent==='record_audit'?'Record & audit':'Mark for review','Recording the scenario before starting the agents.','workflow');
  try{
   const created=await api<Case>('/cases',{kind:actionKind,mode,snapshot:input,intent,component_id:selected});
   watchCase(created.id,intent==='record_audit'?'Audit '+labels[selected]:'Review '+labels[selected]);
   await refresh();
  }catch(error){finishAction(actionId,(error as Error).message,'blocked');notify((error as Error).message)}finally{setBusy(false)}
 };

 return <div className="workspace">
  <section className="workspace-main">
   <div className="workspace-heading"><div><span className="eyebrow">VOLTLINE MOTORS</span><h1>Your margin, part by part.</h1></div><Badge tone="blue">10 vehicles planned</Badge></div>
   <div className="metrics" aria-live="polite"><Metric label="Landed cost / vehicle" value={money(preview?.landed)} note="Parts, duties, freight + assembly"/><Metric label="Import duty / vehicle" value={money(preview?.duty)} note={input.scenario==='increase'&&preview?.components.find(c=>c.id==='battery')?.supplier_id==='battery-a'?'Battery rate 10% → 20%':'Rates for the selected origins'}/><Metric label="Margin / vehicle" value={money(preview?.margin)} note="At $20,000 reference sale price" accent/></div>
   <div className="vehicle-toolbar"><div className="segmented" aria-label="Tariff scenario">{([['baseline','Baseline'],['increase','Tariff increase'],['refund','Refund review']] as const).map(([value,label])=><button key={value} aria-pressed={input.scenario===value} onClick={()=>updateInput({...input,scenario:value},'Preview '+label.toLowerCase())}>{label}</button>)}</div><span className="preview-label">Preview · no records changed</span></div>
   <CarScene selected={selected} onSelect={selectPart} explosion={explosion} setExplosion={setExplosion}/>
   <div className="component-rail" aria-label="Vehicle components">{world.components.map(c=>{const p=preview?.components.find(p=>p.id===c.id);return <button key={c.id} className={selected===c.id?'active':''} onClick={()=>selectPart(c.id as Part)} aria-pressed={selected===c.id}><Icon id={c.id}/><span><strong>{labels[c.id as Part]}</strong><small>{money(p?.landed)} landed / vehicle</small></span>{c.id==='battery'&&input.scenario==='increase'&&p?.supplier_id==='battery-a'&&<span className="tiny-change">+10 pts</span>}</button>})}</div>
   <button className="activity-strip" onClick={()=>showAgent(latestCase?.id)}><span className={'activity-indicator '+(running?'working':'')}/><div><strong>{running?'Agents are working · open pipeline':latestCase?'View the agent pipeline':'Your finance team is ready'}</strong><span>{latest?.message??'Simulate a supplier, then record the scenario for an agent audit.'}</span></div><ArrowRight size={18}/></button>
  </section>
  <aside className="inspector" aria-label="Selected component inspector"><div className="inspector-scroll">
   <div className="inspector-heading"><span className="part-index">0{world.components.indexOf(component)+1} / COMPONENT</span><button className="icon-button" aria-label="Reset all preview controls" onClick={reset}><RotateCcw size={16}/></button></div>
   <h2>{labels[component.id as Part]}</h2><p className="component-subtitle">{component.sku} · {component.quantity} {component.unit}{component.quantity>1?'s':''} per vehicle</p>
   <div className="supplier-origin"><CountryFlag country={supplier.country}/><div><strong>{supplier.country}</strong><span>{supplier.name}</span></div><Badge tone="neutral">Saved quote</Badge></div>
   <dl className="cost-lines"><div><dt>Parts · FOB</dt><dd>{money(row?.fob)}</dd></div><div><dt>Import duty <span>{row?percent(row.rate):'—'}</span></dt><dd>{money(row?.duty)}</dd></div><div><dt>Freight</dt><dd>{money(row?.freight)}</dd></div><div className="cost-total"><dt>Landed / vehicle</dt><dd>{money(row?.landed)}</dd></div></dl>
   <details className="details-section"><summary>Specifications & duty breakdown<ChevronDown size={15}/></summary><ul>{component.specs.map(s=><li key={s}>{s}</li>)}</ul><button className="copy-line" onClick={async()=>{const id=beginAction('Copy classification','Copying the saved demo classification.','view');try{await navigator.clipboard.writeText(component.hts);setCopied(true);setTimeout(()=>setCopied(false),1500);finishAction(id,'Copied '+component.hts)}catch{finishAction(id,'Clipboard unavailable. Classification: '+component.hts,'blocked')}}}>Demo HTS <strong>{component.hts}</strong>{copied?<Check size={14}/>:<Copy size={14}/>}</button><p className="helper">Applicable demo rate: {row?percent(row.rate):'—'}. Program applicability comes from the saved notice; unlisted programs add no charge.</p></details>
   <div className="input-section"><div className="field-heading"><label htmlFor="fob-price">FOB / {component.unit}</label><span>{input.fob[supplier.id]!==undefined?'Your assumption':'Saved quote'}</span></div><div className="price-input"><span>$</span><input id="fob-price" type="number" min="0" max="1000000" step="1" value={price} onChange={e=>updateInput({...input,fob:{...input.fob,[supplier.id]:e.target.value}},'Preview a price change')}/></div><input aria-label="Adjust unit FOB price" type="range" min="0" max={max} step={component.id==='tires'?5:50} value={Math.min(price,max)} onChange={e=>updateInput({...input,fob:{...input.fob,[supplier.id]:e.target.value}},'Preview a price change')}/><p className="helper">Affects this supplier’s preview. A purchase request needs a supported quote.</p></div>
   <div className="input-section"><div className="field-heading"><label htmlFor="volume">Annual vehicle volume</label><input id="volume" className="compact-number" type="number" min="0" max="1000000" value={input.annual_volume} onChange={e=>updateInput({...input,annual_volume:Number(e.target.value)},'Preview annual volume')}/></div><input aria-label="Annual vehicle volume slider" type="range" min="0" max="100000" step="1000" value={Math.min(input.annual_volume,100000)} onChange={e=>updateInput({...input,annual_volume:Number(e.target.value)},'Preview annual volume')}/><div className="annual-note"><span>Annual duty · all parts</span><strong>{money(preview?.annual_duty)}</strong></div></div>
   <SupplierCards component={component} selected={supplier.id} comparison={comparison} onSwitch={chooseSupplier}/>
   {Number(preview?.projected_savings)>0&&<div className="savings"><ArrowDownRight size={18}/><div><strong>{money(preview?.projected_savings)} / year</strong><span>Projected savings at {input.annual_volume.toLocaleString()} vehicles</span></div></div>}
   {input.scenario==='refund'&&<p className="helper">The explorer shows prospective baseline costs. Historical refund amounts come from the original shipment and Customs records.</p>}
   <p className="simulation-note">Fictional suppliers, rates and transactions. No orders or payments leave this demo.</p>
  </div>
  <div className="agent-actions"><div className="field-heading"><label htmlFor="run-mode">Agent mode</label><select id="run-mode" value={mode} onChange={e=>setMode(e.target.value as 'live'|'recorded')}><option value="live" disabled={!world.live.configured}>Live · Claude</option><option value="recorded">Recorded · no credits</option></select></div>{previewError&&<p role="alert" className="inline-error">{previewError}</p>}<button className="primary full" disabled={busy||running||previewLoading||!!previewError} onClick={()=>launch('record_audit')}>{busy||running?<><Loader2 className="spin" size={16}/>Agents working</>:<><ScanLine size={16}/>Record & audit<ArrowRight size={16}/></>}</button><div className="secondary-actions"><button disabled={busy||running||previewLoading||!!previewError} onClick={()=>launch('mark_review')}><Flag size={13}/>Mark for review</button>{pending>0&&<Link to="/decisions">Review {pending} decision{pending===1?'':'s'}<ArrowRight size={13}/></Link>}</div><p className="helper">{owner}. {mode==='live'?'Up to six model responses. Only recording a case starts a model call.':'Recorded tools and real approval checks. No model calls.'}</p></div>
  </aside>
 </div>;
}
function Metric({label,value,note,accent=false}:{label:string;value:string;note:string;accent?:boolean}){return <div className={'metric '+(accent?'accent':'')}><span>{label}</span><strong>{value}</strong><small>{note}</small></div>}
