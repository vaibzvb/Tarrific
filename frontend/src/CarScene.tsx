import {useState,type CSSProperties,type KeyboardEvent} from 'react';
import {Expand,Minimize2,MousePointer2} from 'lucide-react';
import {ATLAS_PARTS,labels,scenePose,type Part} from './sceneParts';
export {labels,type Part} from './sceneParts';
const bodyMask=`url("data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1674 940"><rect width="1674" height="940" fill="white"/><path d="M532 375L652 401L813 442L797 608L532 576Z" fill="black"/><path d="M205 276L489 255L541 302L218 349Z" fill="black"/></svg>')}")`;
const BODY_REGIONS=[
 {id:'quarter',label:'Rear body panel',path:'M270 367L520 315L635 368L530 403L546 511L447 508L412 423L355 408L310 461Z'},
 {id:'frame',label:'Chassis frame',path:'M620 304L772 277L940 300L1133 385L1075 404L921 340L859 367L871 574L815 561L810 439L660 401Z'},
 {id:'hood',label:'Hood',path:'M1145 443L1291 408L1481 503L1381 552L1300 502Z'},
 {id:'fender',label:'Front body panel',path:'M883 422L996 428L1072 466L1118 471L1180 620L1356 627L1380 554L1296 507L1144 444L1080 422L945 412Z'}
];
export default function CarScene({selected,onSelect,explosion:e,setExplosion}:{selected:Part;onSelect:(id:Part)=>void;explosion:number;setExplosion:(value:number)=>void}){
 const[pointer,setPointer]=useState<{id:string;part:Part;label:string}|null>(null);
 const[focused,setFocused]=useState<typeof pointer>(null);
 const hover=pointer??focused;
 const active=(part:Part)=>hover?.part===part;
 const feedback=(part:Part)=>' '+(selected===part?'selected ':'')+(active(part)?'emphasized ':'')+(hover&&!active(part)?'muted-part':'');
 const interaction=(id:string,part:Part,label:string)=>({
  role:'button',tabIndex:0,'aria-label':label+' · inspect '+labels[part],'aria-pressed':selected===part,
  onClick:()=>onSelect(part),onPointerEnter:()=>setPointer({id,part,label}),onPointerLeave:()=>setPointer(null),
  onFocus:()=>setFocused({id,part,label}),onBlur:()=>setFocused(null),
  onKeyDown:(event:KeyboardEvent)=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();onSelect(part)}}
 });
 const atlasPose=(part:typeof ATLAS_PARTS[number])=>scenePose(part,e,active(part.part));
 return <section className={'vehicle-view '+(hover?'stage-hover-active':'')} aria-label="Interactive exploded Voltline V1">
  <div className="stage-kicker"><span>VOLTLINE / V1</span><span>Hover a part. Explore its cost.</span></div>
  <div className="scene-wrap">
   <div className="scene" role="group" aria-label="Interactive vehicle parts">
    <img className="closed-underlay" src="/car/closed.png" alt="" width="1674" height="940"/>
    <img className={'body-plate'+feedback('steel')} src="/car/chassis.png" alt="" width="1673" height="940" fetchPriority="high" style={{maskImage:bodyMask}}/>
    <div className={'detail-layer door-detail'+feedback('steel')} style={{transform:`translate(${(1-e)*2}%,${(1-e)*1.5-(hover?.id==='door'?.65:0)}%)`}}><img src="/car/chassis.png" alt="" width="1673" height="940"/></div>
    <div className={'detail-layer wing-detail'+feedback('steel')} style={{transform:`translate(0,${(1-e)*3.5-(hover?.id==='wing'?.65:0)}%)`}}><img src="/car/chassis.png" alt="" width="1673" height="940"/></div>
    {ATLAS_PARTS.map(part=>{const pose=atlasPose(part);return <div key={part.id} className={'atlas-layer '+part.id+feedback(part.part)} style={{transform:`translate(${pose.x/16.74}%,${pose.y/9.4}%) scale(${pose.scale})`} as CSSProperties}><img src="/car/parts.png" alt="" width="1674" height="940"/></div>})}
    <img className="closed-plate" src="/car/closed.png" alt="" width="1674" height="940" style={{opacity:Math.max(0,1-e*4)}}/>
    <svg className="hotspots" viewBox="0 0 1674 940" role="group" aria-label="Select vehicle parts">
     {BODY_REGIONS.map(region=><g key={region.id} className={'part-region'+feedback('steel')} {...interaction(region.id,'steel',region.label)}><title>{region.label}</title><path d={region.path}/></g>)}
     <g className={'part-region'+feedback('steel')} style={{transform:`translate(${(1-e)*33.48}px,${(1-e)*14.1-(hover?.id==='door'?6.11:0)}px)`}} {...interaction('door','steel','Door panel')}><path d="M532 405L558 389L810 442L784 607L573 565Z"/></g>
     <g className={'part-region'+feedback('steel')} style={{transform:`translateY(${(1-e)*32.9-(hover?.id==='wing'?6.11:0)}px)`}} {...interaction('wing','steel','Rear wing')}><path d="M220 277L407 255L490 260L541 301L458 300L280 326L209 349L208 309Z"/></g>
     {ATLAS_PARTS.map(part=>{const pose=atlasPose(part);return <g key={part.id} className={'part-region'+feedback(part.part)} style={{transform:`translate(${pose.x}px,${pose.y}px) scale(${pose.scale})`}} {...interaction(part.id,part.part,part.label)}><title>{part.label}</title><path d={part.path}/></g>})}
    </svg>
   </div>
   <div className="scene-caption"><MousePointer2 size={11}/>{hover?hover.label+' · '+labels[hover.part]:'Hover to highlight · click to inspect · drag to explode'}</div>
   {hover&&<div className="part-hover-card" aria-hidden="true"><span>IMPORTED COMPONENT</span><strong>{hover.label}</strong><small>{labels[hover.part]}<span>Click to inspect →</span></small></div>}
  </div>
  <div className="explode-control"><button className="stage-button" onClick={()=>setExplosion(0)} aria-pressed={e===0}><Minimize2 size={14}/>Closed</button><label htmlFor="explode">Explode</label><input id="explode" aria-label="Explosion amount" type="range" min="0" max="1.55" step=".05" value={e} onChange={event=>setExplosion(Number(event.target.value))}/><button className="stage-button" onClick={()=>setExplosion(1)} aria-pressed={e===1}><Expand size={14}/>Reference</button></div>
 </section>;
}
