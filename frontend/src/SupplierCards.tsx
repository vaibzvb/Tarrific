import {ArrowRight,Check,MapPin,ShieldCheck,AlertCircle} from 'lucide-react';
import {money,percent,type Component,type Supplier} from './api';

export type SupplierQuote=Supplier&{available:boolean;landed:string|null;unit_fob?:string;assumed?:boolean;duty?:string;savings_per_vehicle?:string;annual_savings?:string;vehicle_cost?:string};
export type SupplierComparison={basis:string;reference_supplier_id:string;component_id:string;suppliers:SupplierQuote[]};
const FLAGS:Record<string,string>={Canada:'🇨🇦',China:'🇨🇳',Germany:'🇩🇪',Mexico:'🇲🇽','South Korea':'🇰🇷',Thailand:'🇹🇭','United States':'🇺🇸',Vietnam:'🇻🇳'};
export function CountryFlag({country}:{country:string}){return <span className="country-flag" role="img" aria-label={country}>{FLAGS[country]??'◉'}</span>}

export default function SupplierCards({component,selected,comparison,onSwitch}:{component:Component;selected:string;comparison:SupplierComparison|null;onSwitch:(id:string)=>void}){
 return <section className="supplier-section"><div className="section-heading"><h3>Compare suppliers</h3><span>Saved quotes</span></div><p className="supplier-comparison-basis">Savings versus the supplier on record, in this scenario.</p>
  {component.suppliers.map(s=>{const quote=comparison?.suppliers.find(q=>q.id===s.id);const chosen=s.id===selected;const available=s.qualified&&quote?.available!==false;const savings=Number(quote?.savings_per_vehicle??0);
   return <article key={s.id} className={'supplier-card '+(chosen?'selected ':'')+(!available?'excluded':'')} aria-label={s.name+' · '+s.country}>
    <div className="supplier-card-heading"><CountryFlag country={s.country}/><div><h4>{s.name}</h4><span><MapPin size={10}/>{s.location}</span></div>{chosen&&<Check size={15} className="supplier-selected-icon"/>}</div>
    <div className="supplier-card-tags">{s.id===comparison?.reference_supplier_id&&<span>On record</span>}{chosen&&<span className="preview-tag">In preview</span>}<span>{available?<ShieldCheck size={10}/>:<AlertCircle size={10}/>} {available?'V1 qualified':'Not qualified'}</span></div>
    <dl className="supplier-card-costs"><div><dt>{quote?.assumed?'Assumed FOB':'FOB'} / {component.unit}</dt><dd>{money(quote?.unit_fob??s.fob)}</dd></div><div><dt>Duty rate</dt><dd>{quote?.rate?percent(quote.rate):percent(s.rate)}</dd></div><div><dt>Landed / vehicle</dt><dd>{quote?.landed?money(quote.landed):available?'Checking…':'Excluded'}</dd></div></dl>
    <div className="supplier-quote-ref">{s.quote_id} · saved tariff schedule</div>
    {!available&&<p className="supplier-exclusion">{s.reason}</p>}
    <div className="supplier-card-footer"><div>{quote?.available&&savings>0?<><strong className="supplier-save">Save {money(quote.savings_per_vehicle)} / vehicle</strong><span>{money(quote.annual_savings)} / year</span></>:quote?.available&&savings<0?<><strong>{money(Math.abs(savings))} more / vehicle</strong><span>Versus supplier on record</span></>:<span>{s.id===comparison?.reference_supplier_id?'Current cost benchmark':available?'No landed-cost reduction':'Excluded from simulation'}</span>}</div><button disabled={!available||chosen} aria-pressed={chosen} aria-label={chosen?'Selected supplier '+s.name:'Simulate switch to '+s.name} onClick={()=>onSwitch(s.id)}>{chosen?<><Check size={12}/>Selected</>:<>Simulate switch<ArrowRight size={12}/></>}</button></div>
   </article>;
  })}
 </section>;
}
