/* Shared cost model for the estimator and the pricing mock-up. Proposal numbers for Founder validation.
   Needs skills-data.js (INV) loaded first. */
(function(){
const P0={s:999,r:1999,w:3499,gst:18,floor:55,buf:50,sig:35,runs:1000,basis:'P50',
 u_r:0.4,u_m:0.06,u_f:1.26,u_i:2.3,u_c:13,u_a:85,u_v:2,u_wm:0.8631,u_wu:0.115,infra:180,bs:300,br:500,bw:500};
const LAB={s:'Starter price (₹, incl. GST)',r:'Runner price (₹)',w:'Winner price (₹)',gst:'GST (%)',floor:'Margin floor (%)',buf:'Buffer (%)',sig:'Spread of activity (%)',runs:'Simulation runs',basis:'Basis for the budget',
 u_r:'₹ per observation read (placeholder)',u_m:'₹ per mid model call',u_f:'₹ per frontier call',u_i:'₹ per image',u_c:'₹ per 5-second clip',u_a:'₹ per avatar minute',u_v:'₹ per 1,000 voice characters',u_wm:'₹ per WhatsApp marketing message',u_wu:'₹ per WhatsApp utility message',infra:'₹ infrastructure share',bs:'Included boost, Starter (₹)',br:'Included boost, Runner (₹)',bw:'Included boost, Winner (₹)'};
const V={'0':{r:30,m:40,f:4},'1':{r:60,m:30,f:6},'1b':{r:20,m:15},'13':{r:40,m:20,f:4},'21':{r:4,m:8,f:3},'2':{r:10,m:60,f:6},'TH':{r:15,m:30,f:6},'SP':{m:20,f:2},'SB':{m:15,i:6},'BR':{m:15,i:4},'PR':{m:10,i:4},
'4':{m:50,i:10},'5':{m:30,i:4},'8':{m:20,i:10,c:4},'6':{r:20,m:40,f:2},'P4':{r:15,m:10},'10':{r:30,m:30,f:3},'10b':{r:40,m:20},'P7':{r:10,m:30,i:4},'7':{m:30,wu:40,wm:20},'7b':{m:150,wu:30},
'11':{r:15,m:30,f:4},'11b':{m:10},'11c':{m:20,i:4},'15':{m:25},'16':{m:20,wu:30,wm:10},'B':{m:10,wu:20},'P5':{r:10,m:50},'20':{r:10,m:10},'P6':{m:10},'P8':{m:10},'P1':{r:10,m:20,f:2},'12':{r:20,m:20,f:3},
'18':{m:10},'19':{m:10},'P9':{r:20,m:40,i:4},'P10':{r:20,m:30,i:4},'OFR':{r:20,m:20,f:4},'LDS':{r:10,m:30},'CMP':{r:15,m:30,f:6},'AVL':{m:10}};
const X={'8':{W:{c:8,a:2,v:10}}};
const DEPTH={F:1,L:0.4,B:0.3,A:0,N:0};
const KEYS=['r','m','f','i','c','a','v','wm','wu'];
const UNIT={r:'u_r',m:'u_m',f:'u_f',i:'u_i',c:'u_c',a:'u_a',v:'u_v',wm:'u_wm',wu:'u_wu'};
const NAME={r:'observation reads',m:'mid model calls',f:'frontier calls',i:'images',c:'clips',a:'avatar minutes',v:'voice 1,000 characters',wm:'WhatsApp marketing messages',wu:'WhatsApp utility messages'};
const PLAN=[['S','Starter',6,'s','bs'],['R','Runner',7,'r','br'],['W','Winner',8,'w','bw']];
function rng(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function norm(r){let u=0,v=0;while(!u)u=r();v=r();return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v)}
function vec(id,pl){const row=INV.find(x=>x[0]===id);const d=DEPTH[row[pl[2]]];if(!d)return null;const base=Object.assign({},V[id]||{},(X[id]||{})[pl[0]]||{});const o={};for(const k of KEYS)if(base[k])o[k]=base[k]*d;return o}
function simulate(P){
 const out={};const rand=rng(20261209);
 for(const pl of PLAN){
  const ids=INV.map(r=>r[0]).filter(id=>vec(id,pl));
  const runs=[];const perSkill={};const perType={};
  ids.forEach(id=>perSkill[id]=[]);KEYS.forEach(k=>perType[k]=[]);
  for(let n=0;n<P.runs;n++){let tot=0;const tt={};KEYS.forEach(k=>tt[k]=0);
   ids.forEach(id=>{const v=vec(id,pl);let c=0;for(const k of KEYS){if(!v[k])continue;const f=Math.exp(norm(rand)*P.sig/100-0.5*Math.pow(P.sig/100,2));const q=v[k]*f;tt[k]+=q;c+=q*P[UNIT[k]]}perSkill[id].push(c);tot+=c});
   KEYS.forEach(k=>perType[k].push(tt[k]));runs.push(tot)}
  const q=(a,p)=>{const s=[...a].sort((x,y)=>x-y);return s[Math.min(s.length-1,Math.floor(p*s.length))]};
  out[pl[0]]={ids,perSkill:Object.fromEntries(ids.map(id=>[id,q(perSkill[id],0.5)])),total:{p50:q(runs,0.5),p90:q(runs,0.9)},qty:Object.fromEntries(KEYS.map(k=>[k,{p50:q(perType[k],0.5),p90:q(perType[k],0.9)}]))};
 }
 return out;
}
function costOf(P,pl,R,o){const r=R[pl[0]];const basis=P.basis==='P90'?r.total.p90:r.total.p50;return basis*(1+o.buf/100)+o.infra+o[pl[4]]}
function fitPrice(P,c,floor){return c/(1-floor/100)*(1+P.gst/100)}
window.COST={P0,LAB,V,X,DEPTH,KEYS,UNIT,NAME,PLAN,vec,simulate,costOf,fitPrice};
})();
