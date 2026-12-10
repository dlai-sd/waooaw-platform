/* Shared helpers for the solution architecture pages. */
const $=id=>document.getElementById(id);
const ST={done:['Merged','s-done'],review:['In review','s-review'],ready:['Can start','s-ready'],part:['Partly open','s-part'],block:['Needs a decision','s-block'],plan:['Planned','s-plan']};
const pill=s=>'<span class="pill '+ST[s][1]+'">'+ST[s][0]+'</span>';
const REPO='https://github.com/dlai-sd/waooaw-platform/blob/';
const docHref=k=>{const d=SA.DOCS[k];if(!d)return '#';return d.f.indexOf('strategy/dma-brainstorm/')===0?d.f.split('/').pop():'doc.html?f='+encodeURIComponent(d.f)};
const docLink=k=>SA.DOCS[k]?'<a href="'+docHref(k)+'">'+SA.DOCS[k].t+'</a>':k;
const prLink=n=>/^\d+$/.test(n)?'<a href="https://github.com/dlai-sd/waooaw-platform/pull/'+n+'">#'+n+'</a>':'<span style="color:#94a3b8">'+n+'</span>';
const reqLink=r=>'<a href="'+docHref('req')+'">'+r+'</a>';
// Same rule as api-mesh-blueprint.html: every skill uses A, B, D and L; the rest follow each skill's services.
const SVC2API={conn:['H'],cons:['I'],lang:[],appr:['F'],sched:['K'],media:['E'],obs:['C'],asset:['B'],bench:['B','L'],notify:['N'],credit:['M'],policy:['I'],inbox:['J']};
const ALWAYS=['A','B','D','L','O'];
const G_SKILLS=['4','5','7','7b','11','6','P5','15','16','2','LDS','AVL','P7','PR','P8'];
const skillsFor=a=>INV.filter(r=>ALWAYS.includes(a)||(USES[r[0]]||[]).some(s=>(SVC2API[s]||[]).includes(a))||(a==='G'&&G_SKILLS.includes(r[0]))).map(r=>r[0]);
const groupsForSkills=ids=>[...new Set(ids.flatMap(id=>Object.keys(SVC2API).flatMap(k=>(USES[id]||[]).includes(k)?SVC2API[k]:[])).concat(ALWAYS,G_SKILLS.some(s=>ids.includes(s))?['G']:[]))].sort();
const NAV=[['solution-architecture.html','Solution architecture home'],['sa-mesh.html','Mesh blueprint (picture to classes)'],['sa-contracts.html','Work contracts and skills'],['sa-decisions.html','Decisions and what is open'],['sa-packs.html','Build packs'],['sa-review.html','Reviews and simulations'],['sa-analysis.html','Analysis'],['sa-plan.html','Plan, PRs and pending tasks']];
function nav(cur){
 return '<a class="back" href="index.html">← Hub</a>'+NAV.map(n=>'<a class="back'+(n[0]===cur?' on':'')+'" href="'+n[0]+'">'+n[1]+'</a>').join('')+'<a class="back" href="dma-roadmap.html">EA roadmap</a>';
}
