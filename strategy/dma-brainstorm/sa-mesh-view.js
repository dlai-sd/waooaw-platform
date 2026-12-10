/* Drill-down and slice/dice views for the mesh picture (sa-mesh.html).
   Everything is derived from MESH, SA.GROUPS, SA.PACKS, SA.BUILD_ORDER and the journey, so the picture and the tables cannot disagree.
   Filters combine with AND. Click a box, an arrow label, a group chip or a table row to drill down. */
(function(){
const M=MESH;
const GIDS=SA.GROUPS.map(g=>g.id);
const gById=Object.fromEntries(SA.GROUPS.map(g=>[g.id,g]));
const pById=Object.fromEntries(SA.PACKS.map(p=>[p.g,p]));
const BOXNAME=Object.fromEntries(M.BOXES.map(b=>[b.id,b.t.replace(/ \(.*$/,'')]));
// Where each group runs (box ids of the picture). G and C also touch providers and sources through the gateway or the connection.
const GBOX={A:['pr','dma'],B:['bp'],C:['pr','gw'],D:['air'],E:['air'],F:['bp'],G:['bp','ext'],H:['bp'],I:['bp'],J:['bp'],K:['pr','bp'],L:['bp'],M:['wbe'],N:['bp'],O:['pr','bp']};
const STATUS={A:'part',B:'mostly',C:'part',D:'mostly',E:'new',F:'mostly',G:'part',H:'mostly',I:'part',J:'part',K:'part',L:'part',M:'mostly',N:'mostly',O:'new'};
const STLAB={mostly:'Mostly built',part:'Partly built',new:'New'};
const ADRS={A:['adr062','adr064'],B:['adr068'],C:['adr063'],D:['adr065','adr064'],E:['adr061','adr063'],F:[],G:['adr063'],H:['adr063'],I:['adr067'],J:['adr068'],K:[],L:['adr068'],M:['adr066'],N:[],O:[]};
const WCMAP={A:['WC-212'],D:['WC-212'],M:['WC-212','WC-218'],C:['WC-212'],O:['WC-212','WC-213'],B:['WC-213'],L:['WC-213'],H:['WC-213','WC-217'],N:['WC-213'],F:['WC-213','WC-215'],I:['WC-216'],K:['WC-216'],G:['WC-215','WC-217','WC-218'],E:['WC-218'],J:['WC-219']};
const WCNAME={'WC-212':'WC-212 skill engine','WC-213':'WC-213 owner memory and loop','WC-215':'WC-215 trusted approval','WC-216':'WC-216 rules and scheduler','WC-217':'WC-217 publishing hands','WC-218':'WC-218 pictures and ads','WC-219':'WC-219 inbox and channels'};
const SLICE_NAME={S0:'S0 Spine',S1:'S1 Know and set up',S2:'S2 Stay visible',S3:'S3 Be found and trusted',S4:'S4 Get enquiries',S5:'S5 Learn and grow',S6:'S6 Media, print and add-ons'};
const SLICES={};GIDS.forEach(g=>SLICES[g]=[]);
SA.BUILD_ORDER.forEach(r=>{(r[2].match(/\b[A-O]\b/g)||[]).forEach(g=>(r[4].match(/S\d/g)||[]).forEach(s=>{if(SLICES[g]&&!SLICES[g].includes(s))SLICES[g].push(s)}))});
if(!SLICES.L.length)SLICES.L=['S5'];
const STEPS={};M.JOURNEY.forEach(j=>(j[2].match(/\b[A-O]\b/g)||[]).forEach(g=>{(STEPS[g]=STEPS[g]||[]).push(j[0])}));

// Arrows: from, to, label, points, label position (l = left of the line), groups the arrow carries.
M.ARROWS=[
 ['ch','bp','',[180,74,180,130],'',[]],
 ['ch','pr','',[560,74,560,130],'',[]],
 ['pr','dma','A: invoke  ⇄  tool requests and results',[565,260,565,340],'l',['A']],
 ['pr','bp','B F G H I J K N',[400,195,330,195],'',['B','F','G','H','I','J','K','N']],
 ['pr','air','D E',[730,195,800,195],'',['D','E']],
 ['air','wbe','M',[980,195,1020,195],'',['M']],
 ['pr','gw','C',[725,260,790,520],'',['C']],
 ['gw','ext','',[600,576,600,630],'',['C','E','G']]
];
const wbe=M.BOXES.find(b=>b.id==='wbe');wbe.x=1020;wbe.w=150;

const F={g:'',rt:'',sl:'',st:'',step:'',wc:''};
const active=()=>Object.values(F).some(Boolean);
function onSet(){
 return new Set(GIDS.filter(g=>
  (!F.g||g===F.g)&&(!F.rt||GBOX[g].includes(F.rt))&&(!F.sl||SLICES[g].includes(F.sl))&&(!F.wc||WCMAP[g].includes(F.wc))&&(!F.st||STATUS[g]===F.st)&&(!F.step||(STEPS[g]||[]).includes(F.step))));
}
const chip=g=>'<button class="chip" data-g="'+g+'">'+g+' · '+gById[g].n+'</button>';
const li=a=>'<ul class="t">'+a.map(x=>'<li>'+x+'</li>').join('')+'</ul>';

function draw(){
 const on=onSet(),act=active();
 let h='<defs><marker id="ar" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#94a3b8"/></marker></defs>';
 M.BOXES.forEach(b=>{
  const lit=!act||F.rt===b.id||[...on].some(g=>GBOX[g].includes(b.id));
  h+='<g data-box="'+b.id+'" class="sel" opacity="'+(lit?1:.22)+'">';
  h+='<rect x="'+b.x+'" y="'+b.y+'" width="'+b.w+'" height="'+b.h+'" rx="12" fill="'+b.c+'" fill-opacity=".22" stroke="'+b.c+'" stroke-width="'+(act&&lit?3.5:2)+'"/>';
  h+='<text x="'+(b.x+14)+'" y="'+(b.y+24)+'" fill="#fff" font-size="15" font-weight="700">'+b.t+'</text>';
  const words=b.s.split(' · ');let line='',y=b.y+46;const max=b.w>600?150:Math.floor(b.w/7.2);
  words.forEach(w=>{if((line+w).length>max){h+='<text x="'+(b.x+14)+'" y="'+y+'" fill="#cbd5e1" font-size="12.5">'+line+'</text>';y+=17;line=''}line+=(line?' · ':'')+w});
  h+='<text x="'+(b.x+14)+'" y="'+y+'" fill="#cbd5e1" font-size="12.5">'+line+'</text></g>';
 });
 M.ARROWS.forEach((a,i)=>{
  const p=a[3],hit=!act||(a[5].length&&a[5].some(g=>on.has(g)));
  h+='<g data-arrow="'+i+'" class="sel" opacity="'+(hit?1:(a[5].length?.18:.35))+'">';
  h+='<line class="ln" x1="'+p[0]+'" y1="'+p[1]+'" x2="'+p[2]+'" y2="'+p[3]+'" marker-end="url(#ar)" '+(hit&&act&&a[5].length?'stroke="#facc15" stroke-width="3.5"':'')+'/>';
  h+='<line x1="'+p[0]+'" y1="'+p[1]+'" x2="'+p[2]+'" y2="'+p[3]+'" stroke="transparent" stroke-width="16"/>';
  if(a[2]){
   const left=a[4]==='l',x=left?p[0]-10:(p[0]+p[2])/2+8,yy=(p[1]+p[3])/2+(p[1]===p[3]?-8:4);
   h+='<text x="'+x+'" y="'+yy+'" '+(left?'text-anchor="end" ':'')+'fill="#facc15" font-size="13" font-weight="700">'+a[2]+'</text>';
  }
  h+='</g>';
 });
 h+='<text x="30" y="700" fill="#64748b" font-size="12">DMA has no arrow out: it answers PR with WAITING_TOOLS and PR does the work. Click a box, an arrow or a group.</text>';
 $('svg').innerHTML=h;
 $('count').textContent=act?on.size+' of '+GIDS.length+' groups match: '+[...on].join(' ')+(on.size?'':' (none)'):'';
 document.querySelectorAll('#grp tr').forEach(r=>r.style.display=(!act||on.has(r.dataset.g))?'':'none');
 $('chips').innerHTML=GIDS.map(g=>'<button class="chip'+(on.has(g)&&act?' on':'')+'" data-g="'+g+'">'+g+'</button>').join('');
}

function groupDetail(g){
 const d=M.GROUPS[g],G=gById[g],p=pById[g];
 return '<h3 style="color:#fff;margin:0 0 6px">Group '+g+' · '+G.n+'</h3>'+
 '<p class="lead" style="margin:0 0 8px"><span class="tag '+(STATUS[g]==='new'?'nw':'ex')+'">'+STLAB[STATUS[g]]+'</span> Runs in: '+GBOX[g].map(b=>BOXNAME[b]).join(', ')+' · Work contracts: '+WCMAP[g].map(w=>WCNAME[w]).join(', ')+' · Slices: '+(SLICES[g].map(s=>SLICE_NAME[s]).join(', ')||'not yet placed')+' · Journey steps: '+((STEPS[g]||[]).join(', ')||'none')+'</p>'+
 '<table><tbody>'+
 '<tr><td><b>Interface</b></td><td><code>'+d.iface+'</code></td></tr>'+
 '<tr><td><b>API</b></td><td>'+li(d.api.map(x=>x.replace(/^NEW /,'<span class="tag nw">new</span> ')))+'<span style="color:#94a3b8">Spec: '+d.spec+'</span></td></tr>'+
 '<tr><td><b>Exists</b></td><td>'+li(d.ex)+'</td></tr>'+
 '<tr><td><b>New</b></td><td>'+li(d.nw)+'</td></tr>'+
 '<tr><td><b>Build pack</b></td><td>'+docLink(p.doc)+' · '+p.reqs+' requirements, each with a test'+(g==='L'?' (counted with pack B)':'')+'<br>First task: '+p.first+'</td></tr>'+
 '<tr><td><b>Records it depends on</b></td><td>'+((ADRS[g].map(docLink).join(' · '))||'none')+(p.needs.length?'<br>Needs: '+p.needs.join(', '):'')+'</td></tr>'+
 '</tbody></table>';
}
function show(html){$('detail').innerHTML=html;$('detail').scrollIntoView({block:'nearest'})}
function boxDetail(id){
 const gs=GIDS.filter(g=>GBOX[g].includes(id));
 const b=M.BOXES.find(x=>x.id===id);
 show('<h3 style="color:#fff;margin:0 0 6px">'+b.t+'</h3><p class="lead" style="margin:0 0 8px">'+b.s+'</p>'+(gs.length?'<p>Groups here: '+gs.map(chip).join(' ')+'</p>':'<p>No API group runs here; it is a boundary of the picture.</p>')+
  '<p style="color:#94a3b8;font-size:13px">Use “Runtime” above to dim everything else.</p>');
}
function arrowDetail(i){
 const a=M.ARROWS[i],gs=a[5];
 show('<h3 style="color:#fff;margin:0 0 6px">'+BOXNAME[a[0]]+' → '+BOXNAME[a[1]]+'</h3>'+(gs.length?'<p>Carries: '+gs.map(chip).join(' ')+'</p>':'<p>Owner and customer traffic into the platform. Nothing reaches DMA from here.</p>'));
}

// Slice and dice: the same groups bucketed by one dimension.
function bucketed(by){
 const rows={};const add=(k,g)=>{(rows[k]=rows[k]||[]).push(g)};
 GIDS.forEach(g=>{
  if(by==='rt')GBOX[g].forEach(b=>add(BOXNAME[b],g));
  else if(by==='sl')(SLICES[g].length?SLICES[g]:['none']).forEach(s=>add(SLICE_NAME[s]||'No slice yet',g));
  else if(by==='wc')WCMAP[g].forEach(w=>add(WCNAME[w],g));
  else if(by==='st')add(STLAB[STATUS[g]],g);
  else if(by==='adr')(ADRS[g].length?ADRS[g]:['none']).forEach(a=>add(a==='none'?'No ADR needed':SA.DOCS[a].t,g));
  else if(by==='step')(STEPS[g]||['none']).forEach(s=>add(s==='none'?'Not in the worked journey':'Step '+s+': '+M.JOURNEY[+s-1][3],g));
 });
 const keys=Object.keys(rows).sort((a,b)=>a.localeCompare(b,undefined,{numeric:true}));
 return '<table><thead><tr><th>'+({rt:'Runtime',wc:'Work contract',sl:'Slice',st:'How much is built',adr:'Record to accept',step:'Journey step'}[by])+'</th><th>Groups</th><th>Requirements</th></tr></thead><tbody>'+
  keys.map(k=>'<tr><td>'+k+'</td><td>'+rows[k].map(chip).join(' ')+'</td><td>'+rows[k].reduce((s,g)=>s+(pById[g].reqs),0)+'</td></tr>').join('')+'</tbody></table>';
}

// Controls.
function sel(id,label,opts){
 $(id).innerHTML='<option value="">'+label+'</option>'+opts.map(o=>'<option value="'+o[0]+'">'+o[1]+'</option>').join('');
}
sel('f-rt','Any runtime',M.BOXES.filter(b=>!['ch'].includes(b.id)).map(b=>[b.id,BOXNAME[b.id]]));
sel('f-wc','Any work contract',Object.entries(WCNAME));
sel('f-sl','Any slice',Object.entries(SLICE_NAME));
sel('f-st','Any build state',Object.entries(STLAB));
sel('f-step','Any journey step',M.JOURNEY.map(j=>[j[0],'Step '+j[0]+': '+j[3].slice(0,48)]));
const map={pick:'g','f-rt':'rt','f-sl':'sl','f-wc':'wc','f-st':'st','f-step':'step'};
Object.keys(map).forEach(id=>{$(id).onchange=()=>{F[map[id]]=$(id).value;draw();if(F.g)show(groupDetail(F.g))}});
$('reset').onclick=()=>{Object.keys(F).forEach(k=>F[k]='');Object.keys(map).forEach(id=>$(id).value='');draw();$('detail').innerHTML='<p style="color:#94a3b8">Click a box, an arrow, a group letter or a row to see its interface, API, classes, build pack and records.</p>'};
$('by').onchange=()=>{$('bucket').innerHTML=bucketed($('by').value)};
$('by').value='wc';$('bucket').innerHTML=bucketed('wc');

document.addEventListener('click',e=>{
 const c=e.target.closest('.chip');
 if(c&&c.dataset.g){const g=c.dataset.g;F.g=g;$('pick').value=g;draw();show(groupDetail(g));return}
 const t=e.target.closest('#svg [data-arrow]');if(t){arrowDetail(+t.dataset.arrow);return}
 const b=e.target.closest('#svg [data-box]');if(b){boxDetail(b.dataset.box);return}
 const r=e.target.closest('#grp tr');if(r&&r.dataset.g){show(groupDetail(r.dataset.g))}
});
$('reset').click();
})();
