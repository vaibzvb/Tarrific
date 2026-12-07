export type Part='steel'|'battery'|'tires'|'glass';
export const labels:Record<Part,string>={steel:'Steel chassis',battery:'Battery pack',tires:'Tires',glass:'Glass canopy'};
export const ATLAS_PARTS=[
 {id:'canopy',part:'glass' as Part,label:'Glass canopy',x:9.7,y:4.1,scale:.8,dx:0,dy:18,path:'M455 130Q690 30 945 115L1340 240L1364 264Q1280 310 1050 275L620 242Q450 208 455 130Z'},
 {id:'battery',part:'battery' as Part,label:'Battery tray',x:7.3,y:9,scale:.76,dx:0,dy:-13,path:'M520 760L535 714L660 675L1118 729L1153 777L1155 811L1038 846L520 777Z'},
 {id:'rear-wheel',part:'tires' as Part,label:'Rear wheel',x:6.27,y:10,scale:.74,dx:8,dy:-7,path:'M112 660C112 510 350 503 350 669C350 836 112 824 112 660Z'},
 {id:'front-wheel',part:'tires' as Part,label:'Front wheel',x:-6,y:6.8,scale:.81,dx:-5,dy:-8,path:'M1270 752C1270 558 1562 558 1562 754C1562 947 1270 946 1270 752Z'}
];
export function scenePose(part:typeof ATLAS_PARTS[number],explosion:number,emphasized=false){
 const e=Math.max(0,Math.min(1.55,explosion));
 return {x:(part.x+(1-e)*part.dx)*16.74,y:(part.y+(1-e)*part.dy)*9.4-(emphasized?10*Math.min(1,e*4):0),scale:part.scale};
}
