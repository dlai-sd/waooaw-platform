const WORDS = ['Not there', 'Occasional', 'Patchy', 'Steady', 'Tuned', 'On autopilot'];
const ICON = {
  fp: '<svg viewBox="0 0 48 48"><path d="M6 19l3.5-10h29L42 19c0 3-2.4 5-5.3 5s-5.3-2-5.3-5c0 3-2.4 5-5.4 5s-5.4-2-5.4-5c0 3-2.4 5-5.3 5S6 22 6 19z"/><path d="M9 26v14h30V26M20 40V31h8v9"/></svg>',
  rp: '<svg viewBox="0 0 48 48"><path d="M24 5l15 5v12c0 10-6 17-15 21C15 39 9 32 9 22V10z"/><path d="M24 15l2.6 5.5 6 .8-4.4 4.2 1.1 6-5.3-2.9-5.3 2.9 1.1-6-4.4-4.2 6-.8z"/></svg>',
  lg: '<svg viewBox="0 0 64 64"><path d="M14 10h12l5 14-7 4a30 30 0 0 0 12 12l4-7 14 5v12a6 6 0 0 1-6 6C27 56 8 37 8 16a6 6 0 0 1 6-6z"/><path d="M40 8a16 16 0 0 1 16 16M40 16a8 8 0 0 1 8 8"/></svg>',
  aq: '<svg viewBox="0 0 48 48"><path d="M6 9h36L28 26v13l-8 4V26z"/><path d="M34 40l4-5 3 3 5-6"/></svg>'
};
const LOCK = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>';
const locked = (n, why, est) => ({ n, r: 0, m: 'in', locked: true, why, est });
const DIMS = [
  { id: 'fp', name: 'Digital Footprint', tool: 'Online Presence Management', tint: '#1a66c2', A: [2, 3], B: 2, sig: [
    { n: 'Profile consistency', r: 3, m: 'out', ev: 'Phone and hours match on Google and our site', src: 'Google, our site · today', up: 'Add our services and photos to the Google page' },
    { n: 'Posting rhythm', r: 1, m: 'out', ev: '3 posts in 90 days, and none for 14 days', src: 'Instagram, Facebook · today', up: 'Two posts a week would lift this to Steady' },
    { n: 'Website and local search', r: 2, m: 'out', ev: 'Page 2 for "dentist Viman Nagar", and slow on phones', src: 'Search check · today', up: 'A faster page and a clear services list' },
    { n: 'Ready for AI search', r: 2, m: 'out', ev: 'No short answers an assistant could quote', src: 'Our site · today', up: 'A few plain questions and answers' }] },
  { id: 'rp', name: 'Online Reputation', tool: 'Brand Authority', tint: '#0f766e', A: [2, 4], B: 3, sig: [
    { n: 'Rating and reviews', r: 4, m: 'out', ev: '4.6★ from 62 Google reviews, many say "painless"', src: 'Google page · today', up: 'Keep inviting happy patients to review' },
    { n: 'Replies to reviews', r: 2, m: 'out', ev: '9 of the last 20 reviews have no reply', src: 'Google page · today', up: 'A short, kind reply on each' },
    locked('Replies on Instagram and Facebook', 'Needs a read-only connection', '1–3 from nearby clinics'),
    { n: 'How patients describe us', r: 4, m: 'out', ev: '"Painless", "friendly", "clear about cost"', src: 'Reviews · today', up: 'Use these words in our posts' }] },
  { id: 'lg', name: 'Lead Generation', tool: 'Inbound Call Generation', tint: '#b45f00', A: [1, 3], B: 2, sig: [
    { n: 'Ways to reach us', r: 2, m: 'out', ev: 'Phone and WhatsApp work; no booking link or form', src: 'Our site, Google · today', up: 'Add a booking link and an enquiry form' },
    locked('Enquiries a month', 'Needs a read-only connection', '1–3 from nearby clinics'),
    locked('How fast we reply', 'Needs a read-only connection', '1–3 from nearby clinics'),
    locked('Ads and boosts', 'Needs a read-only connection', '0–2: none seen')] },
  { id: 'aq', name: 'Customer Acquisition', tool: 'Conversion Rate Optimization', tint: '#5b3fb0', A: [0, 3], B: 1, sig: [
    { n: 'Booking path', r: 1, m: 'out', ev: 'No way to book from our page', src: 'Our site · today', up: 'One clear booking step' },
    locked('Enquiry to booking', 'Needs a connection and our monthly count', '0–3, depends on our count'),
    { n: 'Results tracked', r: 0, m: 'out', ev: 'No tracking found on our site', src: 'Our site · today', up: 'Simple tracking so we can learn' }] }
];
const PKG = [{ n: 'Starter', p: '₹2,999', cap: 30 }, { n: 'Runner', p: '₹6,999', cap: 60 }, { n: 'Winner', p: '₹10,999', cap: 100 }];
const WHY = {
  Starter: ['Fixes the basics: 4 accounts and our Google page', '4 posts a month restart our rhythm', 'Leaves: only 1 boost a month and no follow-up'],
  Runner: ['8 posts a month end our quiet weeks', '4 ad boosts a month where nearby clinics are active', 'Fixes our social accounts, so waiting replies get handled', 'Leaves: the booking path on our site is ours to fix together'],
  Winner: ['20 posts and 8 boosts a month for the bigger goal', '2 campaigns a month', 'Costs more, so only worth it at this goal']
};
/* What helps in our note: pointers, not a form. Whatever is missing, the agent looks for on public pages first. */
const POINTERS = [
  { k: 'name', t: 'Name of our business', ins: 'Our business: ' },
  { k: 'where', t: 'Where we are', ins: 'Location: ' },
  { k: 'who', t: 'Who our patients are (age, area, language)', ins: 'Our patients: ' },
  { k: 'social', t: 'Where we are online: Instagram, Facebook, YouTube, LinkedIn', ins: 'Online: Instagram ' },
  { k: 'google', t: 'Our Google page', ins: 'Google page: ' },
  { k: 'site', t: 'Our website', ins: 'Website: ' },
  { k: 'wa', t: 'Our WhatsApp number', ins: 'WhatsApp: ' },
  { k: 'rival', t: 'A clinic we admire or compete with', ins: 'A clinic we admire: ' }
];
const EXAMPLE = 'Smile Care Dental, Baner, Pune. A family dental clinic, 6 years old, two dentists. Our patients are mostly families and working adults within 5 km, who speak Marathi and English. We are on Instagram (@smilecare.baner) and Facebook, and have a small YouTube channel. Our Google page has about 80 reviews. Website: smilecare.in. Bookings come on WhatsApp 98XXXXXXXX. The clinic we admire most is City Dental Studio in Kothrud.';

function parse(text) {
  const t = text || '', r = {};
  const seg = t.split(/[,.\n]/).map((s) => s.trim()).filter(Boolean);
  if (seg[0] && seg[0].length >= 3 && seg[0].length <= 60 && !/^(our|we|the|a)\b/i.test(seg[0])) r.name = seg[0];
  else { const m = t.match(/(?:our business|business|clinic)\s*(?:is|:)?\s*([A-Z][\w &'.-]{2,40})/); if (m) r.name = m[1].trim(); }
  const place = (x) => x && x.length <= 28 && /^[A-Z]/.test(x) && !/^(Our|We|The|A|Website|Bookings|Instagram|Facebook)\b/.test(x);
  const clean = (x) => (x || '').replace(/^[A-Za-z ]{2,18}:\s*/, '');
  if (r.name && place(clean(seg[1]))) r.where = place(clean(seg[2])) ? `${clean(seg[1])}, ${clean(seg[2])}` : clean(seg[1]);
  else { const loc = t.match(/(?:location|located in|based in)\s*:?\s+([A-Z][\w ]+(?:,\s*[A-Z][\w ]+)?)/); if (loc) r.where = loc[1].trim(); }
  const wh = []; if (/famil/i.test(t)) wh.push('families'); if (/working adults/i.test(t)) wh.push('working adults'); if (/students/i.test(t)) wh.push('students'); if (/seniors/i.test(t)) wh.push('seniors');
  const km = t.match(/within (\d+) ?km/i); if (km) wh.push(`within ${km[1]} km`);
  const lg = []; if (/marathi/i.test(t)) lg.push('Marathi'); if (/hindi/i.test(t)) lg.push('Hindi'); if (/english/i.test(t)) lg.push('English');
  if (lg.length) wh.push(lg.join('/'));
  if (wh.length) r.who = wh.join(', ');
  const soc = []; if (/insta/i.test(t)) soc.push('Instagram'); if (/facebook|\bfb\b/i.test(t)) soc.push('Facebook'); if (/youtube/i.test(t)) soc.push('YouTube'); if (/linkedin/i.test(t)) soc.push('LinkedIn');
  if (soc.length) r.social = soc.join(', ');
  const h = t.match(/@[\w.]+/); if (h) r.handle = h[0];
  if (/google/i.test(t)) r.google = 'mentioned';
  const site = t.match(/(https?:\/\/\S+|www\.\S+|\b[\w-]+\.(?:in|com|co\.in|org|net)\b)/i); if (site) r.site = site[0].replace(/[.,]$/, '');
  const wa = t.match(/whatsapp[^.]{0,30}/i) || t.match(/\b[6-9]\d{9}\b/); if (wa) r.wa = (wa[0].match(/[\dXx]{6,}/) || [wa[0]])[0].slice(0, 16);
  if (/admire|compet|rival|clinic we (like|follow)/i.test(t)) { const c = t.match(/(?:admire[^.]*?is|compet\w*:?|rival:?)\s*([A-Z][\w ]+)/); r.rival = c ? c[1].trim() : 'mentioned'; }
  r.domain = /dental|dentist|clinic|salon|restaurant|coaching|\bCA\b/i.test(t) ? 'dental clinic' : '';
  return r;
}

/* ===== Journey: three tabs. Induction -> Goal setting -> Operation (in the trial, Operation is our profile). ===== */
const BR = { fp: [2, 2], rp: [3, 3], lg: [2, 3], aq: [1, 2] };
const CIC = {
  biz: '<svg viewBox="0 0 24 24"><path d="M4 20V6l8-3 8 3v14M9 20v-5h6v5M8 9h2M14 9h2M8 12h2M14 12h2"/></svg>',
  cus: '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.2"/><path d="M3 20c.5-3.5 3-5.3 6-5.3s5.5 1.8 6 5.3M16 5a3.2 3.2 0 0 1 0 6M18 14.8c1.8.7 2.8 2.3 3 5.2"/></svg>',
  cmp: '<svg viewBox="0 0 24 24"><path d="M5 21V4M5 5h12l-2 4 2 4H5"/></svg>',
  web: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg>',
  brd: '<svg viewBox="0 0 24 24"><path d="M3 12l9-9h8v8l-9 9zM15 8h.01"/></svg>',
  fin: '<svg viewBox="0 0 24 24"><path d="M7 5h10M7 9h10M10 5c4 0 6 2 6 4s-2 4-6 4H7l8 7"/></svg>',
  src: '<svg viewBox="0 0 24 24"><path d="M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0zM12 18v3"/></svg>'
};
const FST = {
  confirmed: ['Confirmed', 'ok'], seen: ['I saw this · tell me if wrong', 'seen'], told: ['We told me · I am checking', 'told'], check: ['Please check', 'chk'],
  asking: ['Waiting on us', 'ask'], missing: ['Not shared · optional', 'opt'], wait: ['Not looked at yet', 'wt']
};
/* Categories are declared as data, per agent and domain pack: a salon, a restaurant or a CA firm brings its own list and labels. */
function makeCats(note, read) {
  const n = note || {}, v = (x, f) => (x ? x : f);
  const st = (told, after) => (read ? after : told ? 'told' : 'wait');
  return pzApply([
    { id: 'biz', name: 'Our business', ic: 'biz', facts: [
      { id: 'name', l: 'Name', v: v(n.name, ''), st: st(n.name, n.name ? 'confirmed' : 'asking'), src: read && n.name ? 'Matches our Google page' : 'Our note', basic: 'name' },
      { id: 'kind', l: 'Kind of business', v: n.domain ? 'Dental clinic' : '', st: st(n.domain, n.domain ? 'confirmed' : 'asking'), src: read ? 'Our note and Google category' : 'Our note', basic: 'kind' },
      { id: 'where', l: 'Where we are', v: v(n.where, ''), st: st(n.where, n.where ? 'confirmed' : 'asking'), src: read && n.where ? 'Matches the Google map pin' : 'Our note', basic: 'where' },
      { id: 'serv', l: 'What we offer', v: read ? 'General dentistry, braces, implants' : '', st: read ? 'seen' : 'wait', src: 'Our website · today' }] },
    { id: 'cus', name: 'Our customers', ic: 'cus', facts: [
      { id: 'who', l: 'Who they are', v: v(n.who, ''), st: st(n.who, n.who ? 'asking' : 'asking'), src: 'Our note · only we can confirm this', basic: 'who' },
      { id: 'why', l: 'Why they come', v: read ? 'Check-ups, braces and family visits' : '', st: read ? 'seen' : 'wait', src: 'What patients say in reviews' },
      { id: 'lang', l: 'Language they use', v: read ? (/marathi/i.test(n.who || '') ? 'Marathi and English' : 'English') : '', st: read ? 'seen' : 'wait', src: 'Reviews and our posts' }] },
    { id: 'cmp', name: 'Competitors', ic: 'cmp', facts: [
      { id: 'rival', l: 'A clinic we admire', v: v(n.rival && n.rival !== 'mentioned' ? n.rival : '', ''), st: st(n.rival, n.rival ? 'seen' : 'missing'), src: 'Our note' },
      { id: 'near', l: 'Others patients also look at', v: read ? '3 nearby clinics found' : '', st: read ? 'seen' : 'wait', src: 'Google search · today' }] },
    { id: 'web', name: 'Where we are online', ic: 'web', facts: [
      { id: 'ig', l: 'Instagram', v: v(n.handle, ''), st: read ? (n.handle ? 'asking' : 'missing') : (n.handle ? 'told' : 'wait'), src: read && n.handle ? 'Found it · only we can confirm it is ours' : 'Our note', basic: 'ig' },
      { id: 'fb', l: 'Facebook', v: read ? 'Page found, last post 14 days ago' : '', st: read ? 'seen' : (/facebook/i.test(n.social || '') ? 'told' : 'wait'), src: 'Facebook · today' },
      { id: 'yt', l: 'YouTube', v: /youtube/i.test(n.social || '') ? 'Mentioned, channel not found yet' : '', st: read ? (/youtube/i.test(n.social || '') ? 'asking' : 'missing') : 'wait', src: 'Our note' },
      { id: 'google', l: 'Google page', v: read ? '4.6★ from 62 reviews' : (n.google ? 'mentioned' : ''), st: read ? (/about (\d+) reviews/i.test(n.__raw || '') && !/62/.test(n.__raw || '') ? 'check' : 'seen') : 'wait', src: 'Google page · today' },
      { id: 'site', l: 'Website', v: v(n.site, ''), st: read ? (n.site ? 'confirmed' : 'missing') : (n.site ? 'told' : 'wait'), src: read && n.site ? 'Opens, but slow on phones' : 'Our note' },
      { id: 'wa', l: 'WhatsApp number', v: v(n.wa, ''), st: read ? (n.wa ? 'confirmed' : 'missing') : (n.wa ? 'told' : 'wait'), src: read && n.wa ? 'Works, and matches our Google page' : 'Our note' }] },
    { id: 'brd', name: 'Our brand and claims', ic: 'brd', facts: [
      { id: 'voice', l: 'How we sound', v: read ? 'Warm, family-friendly, plain' : '', st: read ? 'seen' : 'wait', src: 'Our posts and website' },
      { id: 'praise', l: 'What patients praise', v: read ? '"Painless", "friendly", "clear about cost"' : '', st: read ? 'seen' : 'wait', src: 'Google reviews · today' },
      { id: 'claims', l: 'What we never claim', v: read ? 'Cures and guarantees' : '', st: read ? 'seen' : 'wait', src: 'Dental domain pack' }] },
    { id: 'fin', name: 'Money and visits', ic: 'fin', opt: true, facts: [
      { id: 'fee', l: 'A first visit costs', v: '', st: read ? 'missing' : 'wait', src: 'Only we know this' },
      { id: 'rep', l: 'How often patients return', v: '', st: read ? 'missing' : 'wait', src: 'Only we know this' }] },
    { id: 'src', name: 'Sources and measuring', ic: 'src', opt: true, facts: [
      { id: 'conn', l: 'Read-only connections', v: '', st: read ? 'missing' : 'wait', src: 'Optional · never required' },
      { id: 'trk', l: 'Where results are tracked', v: read ? 'Nothing found on our website' : '', st: read ? 'seen' : 'wait', src: 'Our website · today' }] }
  ]);
}
const DOMAIN = [
  ['Families often look for check-ups before school exams in February, and for braces in the summer.', 'Dental domain pack · reviewed Dec 2026'],
  ['In dental advertising "painless" must come from patients\' own words, and cures or guarantees are never claimed.', 'Dental domain pack · advertising rules'],
  ['First visits are mostly decided by reviews and by how easily a patient can book.', 'Dental domain pack · patient behaviour']
];

/* ---- State ---- */
let tab = 'I', noteSent = false, read = false, note = {}, cats = makeCats({}, false);
let approved = false, goalsOk = false, profile = 'wait'; // profile: wait | R | B
let skipped = new Set(), goals = [], goalAsked = false, feeAsked = false, sel = 'fp', goal = 100, pointing = null, askKey = null;
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const allFacts = () => cats.flatMap((c) => c.facts);
const F = (id) => allFacts().find((f) => f.id === id);
const basicsDone = () => ['name', 'kind', 'where', 'who', 'ig'].filter((k) => F(k).st === 'confirmed').length;
const openChecks = () => allFacts().filter((f) => f.st === 'check').length;
const goalBasics = () => (goalsOk ? 2 : 0);
const profileReady = () => approved && goalsOk;
const scored = () => profile === 'B';
const rng = (d) => (scored() ? BR[d.id] : [0, 0]);
const rtext = (d) => { const [a, b] = rng(d); return a === b ? `${a}` : `${a}–${b}`; };
const leakId = () => (scored() ? 'aq' : '');

/* ---- Tabs ---- */
function renderTabs() {
  const b = basicsDone();
  const tabs = [
    { id: 'I', n: 'Get to know our business', hint: approved ? 'Approved' : `${b} of 5 basics`, ok: approved },
    { id: 'G', n: 'Set our goals', hint: goalsOk ? 'Confirmed' : goals.length ? `${goals.length} proposed` : 'Not started', ok: goalsOk },
    { id: 'O', n: 'Run and improve', hint: profileReady() ? (scored() ? 'Our profile' : 'Ready to run') : 'Opens when we are ready', ok: scored(), lock: !profileReady() }
  ];
  $('tabs').innerHTML = tabs.map((t, i) => `<button type="button" role="tab" aria-selected="${tab === t.id}" class="tb${tab === t.id ? ' on' : ''}${t.lock ? ' lock' : ''}${t.ok ? ' done' : ''}" data-tab="${t.id}">
    <span class="tn">${t.ok ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12l4 4 10-10"/></svg>' : t.lock ? '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>' : i + 1}</span>
    <span class="tt"><b>${t.n}</b><small>${t.hint}</small></span></button>`).join('');
  $('tabs').querySelectorAll('.tb').forEach((x) => x.addEventListener('click', () => gotoTab(x.dataset.tab, true)));
}
function gotoTab(t, fromUser) {
  tab = t; renderAll();
  if (!fromUser) return;
  if (t === 'I') { setCtx('our induction'); addAgent(approved ? 'This is our induction, approved. We can still add or change anything, and I will say what it affects.' : `Back to getting to know our business. We are at <b>${basicsDone()} of 5 basics</b>.`); }
  else if (t === 'G') { setCtx('our goals'); if (!goals.length) { goalAsk(); } else addAgent(goalsOk ? 'These are our confirmed goals. Tell me if one changes.' : 'These are our proposed goals. Tell me what to change, or say when they look right.'); }
  else { setCtx(profileReady() ? 'our profile' : 'what our profile needs'); if (!profileReady()) addAgent(`Our profile opens when it has what it needs. Still missing: ${!approved ? 'our induction approval' : ''}${!approved && !goalsOk ? ' and ' : ''}${!goalsOk ? 'our confirmed goals' : ''}. I can keep working on those together.`); else if (profile === 'wait') addAgent('We have what we need. Shall I run our business profile now?', [['Yes, run it', 'runp'], ['Not yet', 'later', 1]]); }
}

/* ---- Views ---- */
function renderAll() {
  if (!(tab === 'I' && indMode === 'puzzle')) { pzPrev = null; pzPrevCats = null; pzPrevDone = null; }
  renderTabs(); if (tab === 'O' && $('state').value !== 'P' && scored()) $('state').value = 'P';
  $('legend').hidden = !(tab === 'O' && scored()); $('legend').style.display = $('legend').hidden ? 'none' : '';
  if (tab === 'I') { $('bd-title').textContent = 'Get to know our business'; $('bd-sub').textContent = approved ? 'Approved · 5 of 5 basics · we can still add or change anything' : !noteSent ? 'Our first hello. Nothing has been read yet, and nothing will be posted or spent.' : !read ? 'Reading our public pages now' : `Learning · ${basicsDone()} of 5 basics confirmed · I check everything we tell each other before it counts`; $('view').innerHTML = viewInduction(); }
  else if (tab === 'G') { $('bd-title').textContent = 'Set our goals'; $('bd-sub').textContent = goalsOk ? 'Confirmed · our goals, in our own words' : goals.length ? 'Proposed · nothing is locked until we confirm' : 'In our own words, for example "100 enquiries a month"'; $('view').innerHTML = viewGoals(); wireGoals(); }
  else { $('bd-title').textContent = 'Our business profile'; $('bd-sub').textContent = profile === 'B' ? 'All 7 basics confirmed · our level is settled, and the ranges have narrowed' : profile === 'R' ? 'Reading our public pages now' : profileReady() ? 'Ready to run' : 'Opens when we are ready'; $('view').innerHTML = viewProfile(); if (profile === 'B') { renderDimsDrill(); } }
  bindPoints(); bindPuzzle(); requestAnimationFrame(drawLinks);
}

/* -- Induction -- */
function catStatus(c) {
  const fs = c.facts;
  if (fs.every((f) => f.st === 'wait')) return ['Waiting', 'wt'];
  if (fs.some((f) => f.st === 'check')) return ['Please check', 'chk'];
  if (fs.some((f) => f.st === 'asking')) return ['Waiting on us', 'ask'];
  const need = fs.filter((f) => f.st !== 'missing');
  if (need.length && need.every((f) => f.st === 'confirmed')) return ['Confirmed', 'ok'];
  return fs.some((f) => f.st === 'told') ? ['Checking', 'told'] : ['Seen · say if wrong', 'seen'];
}
function pickRows(p) {
  return POINTERS.map((x) => { const v = p[x.k]; const s = v ? 'got' : noteSent ? 'miss' : 'wait'; return `<li class="${s}"><i></i><span class="pl">${esc(x.t)}</span><span class="pv">${v ? esc(v) : noteSent ? 'Not in our note, so I will look for it on public pages' : 'Waiting for our note'}</span></li>`; }).join('');
}
let ctab = 'biz';
const catOf = (fid) => cats.find((c) => c.facts.some((f) => f.id === fid));
function focusFact(id) { const c = catOf(id); if (c) { ctab = c.id; pzSel = id; renderAll(); } }
function viewInductionList() {
  const b = basicsDone(); let h = '';
  if (noteSent && !read) h += `<div class="readstrip" role="status"><b>Reading public pages</b>${['Google page', 'Instagram and Facebook', 'Website', 'Nearby clinics', 'Reviews'].map((t, i) => `<span class="rc wait" id="rd${i}"><i></i>${t}</span>`).join('')}</div>`;
  h += `<section class="basics" aria-label="Our five basics">${[['name', 'Our name'], ['kind', 'Kind of business'], ['where', 'Where we are'], ['who', 'Our customers'], ['ig', 'Where we are online']].map(([k, t]) => `<span class="bs${F(k).st === 'confirmed' ? ' on' : ''}"><i></i>${t}</span>`).join('')}<em>${b} of 5 · ${b === 5 && !openChecks() ? 'ready for our approval' : 'what I must confirm with us'}</em></section>`;
  if (read && b === 5 && !openChecks() && !approved) h += `<div class="banner">Ready for our approval. I will ask in the conversation, so we agree together.</div>`;
  if (approved) h += `<div class="banner ok">Induction approved. We can still add or change anything. Next: our goals.</div>`;
  const tabsH = cats.map((c) => { const [w, k] = catStatus(c), n = c.facts.filter((f) => f.st === 'confirmed').length, told = c.facts.filter((f) => f.st === 'told').length;
    return `<button type="button" class="ct ${k}${ctab === c.id ? ' on' : ''}" role="tab" aria-selected="${ctab === c.id}" data-ct="${c.id}"><span class="ci">${CIC[c.ic]}</span><span class="ctt"><b>${esc(c.name)}</b><small>${!noteSent && told ? told + ' picked up' : w}${c.opt ? ' · optional' : ''}</small></span><span class="cn">${n}/${c.facts.length}</span></button>`; }).join('')
    + (read ? `<button type="button" class="ct dkt${ctab === 'dom' ? ' on' : ''}" role="tab" aria-selected="${ctab === 'dom'}" data-ct="dom"><span class="ci">${CIC.brd.replace('M3 12l9-9h8v8l-9 9zM15 8h.01', 'M12 3a6 6 0 0 0-3 11.2V17h6v-2.8A6 6 0 0 0 12 3zM9 20h6')}</span><span class="ctt"><b>What I have learned</b><small>about dental clinics</small></span></button>` : '');
  h += `<nav class="cts" role="tablist" aria-label="Our business, by topic">${tabsH}</nav>`;
  if (ctab === 'dom' && read) h += `<section class="panel dom"><p class="hint">Domain knowledge, not claims. It shapes what I ask and what I never say, and each line shows its source.</p><ul>${DOMAIN.map((d) => `<li><button type="button" class="pt dk" data-point="dk-${d[0].length}" data-label="${esc(d[0])}"><span>${esc(d[0])}</span><small>${esc(d[1])}</small></button></li>`).join('')}</ul></section>`;
  else { const c = cats.find((x) => x.id === ctab) || cats[0];
    h += `<section class="panel" aria-label="${esc(c.name)}"><ul class="factgrid">${c.facts.map((f) => { const [lab, kk] = FST[f.st]; return `<li><button type="button" class="pt fact ${kk}" data-point="f-${f.id}" data-label="${esc(c.name)}: ${esc(f.l)}${f.v ? ' is ' + esc(f.v) : ''}"><span class="fl">${esc(f.l)}</span><span class="fv">${f.v ? esc(f.v) : '<em>' + (f.st === 'wait' ? (noteSent ? '·' : 'waiting for our note') : f.st === 'missing' ? 'not shared' : 'not found yet') + '</em>'}</span><span class="fs ${kk}"><i></i>${lab}</span><span class="fr">${esc(f.src)}</span></button></li>`; }).join('')}</ul></section>`; }
  return h;
}
/* ---- Induction as a puzzle: one piece per fact, one country per category, and roads between facts that depend on each other ---- */
let indMode = 'puzzle', pzFocus = null, pzSel = null, pzDom = false;
// What we learn inside the puzzle lives here, so it survives the facts being rebuilt from our note.
var pzGiven = {};
let pzThink = false, pzLinkFrom = null, pzLinkTo = [], pzFound = new Set(), pzLanding = null, pzAnswers = 0;
function pzApply(list) { if (pzGiven) list.forEach((c) => c.facts.forEach((f) => { const g = pzGiven[f.id]; if (g) { f.v = g.v; f.st = g.st; f.src = g.src; } })); return list; }
const PZ = { W: 150, H: 122, PAD: 30, COLS: 6 };
// One slot per fact: [column, row, width, height] in grid units. The facts that carry the most get bigger pieces; a fact without a slot is packed into free units.
const PZ_SLOTS = { name: [0, 0, 2, 1], kind: [2, 0], why: [3, 0], rival: [4, 0], near: [5, 0, 1, 2], where: [0, 1], serv: [1, 1], who: [2, 1, 2, 2], lang: [4, 1], ig: [0, 2], fb: [1, 2], fee: [4, 2], rep: [5, 2], yt: [0, 3], site: [1, 3], wa: [2, 3, 1, 2], voice: [3, 3], praise: [4, 3, 1, 2], conn: [5, 3], google: [0, 4, 2, 1], claims: [3, 4], trk: [5, 4] };
const PZ_HUE = { biz: '#6aa9ff', cus: '#a98bff', cmp: '#ff8fb0', web: '#4fd1c5', brd: '#e6c35c', fin: '#9bd36a', src: '#9fb3c8' };
const PZ_SPARE = ['#6aa9ff', '#a98bff', '#ff8fb0', '#4fd1c5', '#e6c35c', '#9bd36a', '#9fb3c8'];
const PZ_LINKS = [
  ['name', 'google', 'The name must match our Google page'], ['where', 'near', 'Where we are decides which clinics we compete with'],
  ['who', 'lang', 'Who our patients are shapes the language we use'], ['who', 'why', 'Who our patients are shapes why they come'],
  ['serv', 'why', 'What we offer is part of why they come'], ['praise', 'google', 'What patients praise lives in our Google reviews'],
  ['rival', 'near', 'A clinic we admire is usually one patients also look at'], ['ig', 'voice', 'Our posts show how we sound'],
  ['claims', 'voice', 'What we never claim limits how we sound'], ['site', 'trk', 'Our website decides what can be tracked'],
  ['fee', 'rep', 'A first visit and returning patients together show what a patient is worth to us'], ['wa', 'conn', 'Our WhatsApp number and connections decide what I can read']
];
const PZ_SHORT = { ok: 'In place', seen: 'Seen · say if wrong', told: 'Checking', chk: 'Please check', ask: 'Waiting on us', opt: 'Optional', wt: '' };
const pzHash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967296; };
// An edge is built once in a fixed direction, so the two pieces that share it always agree on the knob.
function pzEdge(x0, y0, x1, y1, key, flat) {
  if (flat) return { start: [x0, y0], segs: [['L', x1, y1]] };
  const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
  const sg = pzHash(key + 's') < 0.5 ? -1 : 1, o = 0.36 + pzHash(key + 'o') * 0.28, wk = 0.9 + pzHash(key + 'w') * 0.25, hs = 0.9 + pzHash(key + 'h') * 0.2;
  const P = (t, h) => [x0 + ux * L * t - uy * h * sg, y0 + uy * L * t + ux * h * sg], N = (px) => px / L;
  const a = o - N(7), b = o + N(7), wl = o - N(14 * wk), wr = o + N(14 * wk), h1 = 7, h2 = 13 * hs, h3 = 20 * hs;
  return { start: [x0, y0], segs: [['L', ...P(a, 0)], ['C', ...P(a, h1), ...P(wl, h1 + 1), ...P(wl, h2)], ['C', ...P(wl, h3), ...P(wr, h3), ...P(wr, h2)], ['C', ...P(wr, h1 + 1), ...P(b, h1), ...P(b, 0)], ['L', x1, y1]] };
}
function pzRev(e) {
  const pts = [e.start]; e.segs.forEach((s) => pts.push([s[s.length - 2], s[s.length - 1]]));
  const segs = []; for (let i = e.segs.length - 1; i >= 0; i--) { const s = e.segs[i], p = pts[i]; segs.push(s[0] === 'L' ? ['L', p[0], p[1]] : ['C', s[3], s[4], s[1], s[2], p[0], p[1]]); }
  return { start: pts[pts.length - 1], segs };
}
const pzD = (e) => e.segs.map((s) => s.map((v) => (typeof v === 'number' ? v.toFixed(1) : v)).join(' ')).join(' ');
function pzCells() {
  const occ = new Set(), out = [], loose = [], key = (c, r) => c + ',' + r;
  cats.forEach((cat, ci) => cat.facts.forEach((f) => {
    const s = PZ_SLOTS[f.id]; if (!s) { loose.push({ cat, f, ci }); return; }
    const x = { c: s[0], r: s[1], w: s[2] || 1, h: s[3] || 1, cat, f, ci };
    for (let i = 0; i < x.w; i++) for (let j = 0; j < x.h; j++) occ.add(key(x.c + i, x.r + j));
    out.push(x);
  }));
  let r = 0, c = 0; loose.forEach((x) => { while (occ.has(key(c, r))) { c++; if (c >= PZ.COLS) { c = 0; r++; } } occ.add(key(c, r)); out.push({ c, r, w: 1, h: 1, ...x }); });
  return out;
}
const pzHue = (cat, ci) => PZ_HUE[cat.id] || PZ_SPARE[ci % PZ_SPARE.length];
const pzKind = (f) => { const k = FST[f.st][1]; return approved && (k === 'seen' || k === 'told') ? 'ok' : k; };
let pzPrev = null, pzPrevCats = null, pzPrevDone = null, pzCel = { cats: new Set(), done: false };
const pzFilter = (id, dx, dy, sd, op, ss) => `<filter id="${id}" x="-20%" y="-20%" width="140%" height="150%" color-interpolation-filters="sRGB"><feComponentTransfer in="SourceAlpha" result="s"><feFuncA type="linear" slope="40"/></feComponentTransfer><feGaussianBlur in="s" stdDeviation="2.2" result="b"/><feSpecularLighting in="b" surfaceScale="${ss}" specularConstant=".9" specularExponent="16" lighting-color="#fff" result="sp"><feDistantLight azimuth="235" elevation="45"/></feSpecularLighting><feComposite in="sp" in2="s" operator="in" result="hi"/><feGaussianBlur in="s" stdDeviation="${sd}" result="sb"/><feOffset in="sb" dx="${dx}" dy="${dy}" result="so"/><feFlood flood-color="#020a14" flood-opacity="${op}"/><feComposite in2="so" operator="in" result="sh"/><feComposite in="sh" in2="s" operator="out" result="shout"/><feMerge><feMergeNode in="shout"/><feMergeNode in="SourceGraphic"/><feMergeNode in="hi"/></feMerge></filter>`;
function pzSvg() {
  const cells = pzCells(), at = {}; cells.forEach((x) => { for (let i = 0; i < x.w; i++) for (let j = 0; j < x.h; j++) at[(x.c + i) + ',' + (x.r + j)] = x; });
  const cols = PZ.COLS, rows = Math.max(...cells.map((x) => x.r + x.h)), { W, H, PAD } = PZ, X = (c) => PAD + c * W, Y = (r) => PAD + r * H, U = (c, r) => at[c + ',' + r];
  const vw = PAD * 2 + cols * W, vh = PAD * 2 + rows * H;
  const rel = pzFound;
  const ctr = {}; cells.forEach((x) => { ctr[x.f.id] = [X(x.c) + (x.w * W) / 2, Y(x.r) + (x.h * H) / 2]; });
  // A knob appears only where two different pieces meet, and both pieces read the same edge, so they always fit.
  const eh = (c, r, a, b) => pzEdge(X(c), Y(r), X(c + 1), Y(r), `h${c},${r}`, !(a && b && a !== b));
  const ev = (c, r, a, b) => pzEdge(X(c), Y(r), X(c), Y(r + 1), `v${c},${r}`, !(a && b && a !== b));
  const pathOf = (x) => {
    const p = [];
    for (let i = 0; i < x.w; i++) p.push(eh(x.c + i, x.r, U(x.c + i, x.r - 1), x));
    for (let j = 0; j < x.h; j++) p.push(ev(x.c + x.w, x.r + j, x, U(x.c + x.w, x.r + j)));
    for (let i = x.w - 1; i >= 0; i--) p.push(pzRev(eh(x.c + i, x.r + x.h, x, U(x.c + i, x.r + x.h))));
    for (let j = x.h - 1; j >= 0; j--) p.push(pzRev(ev(x.c, x.r + j, U(x.c - 1, x.r + j), x)));
    return `M${X(x.c)} ${Y(x.r)} ${p.map(pzD).join(' ')} Z`;
  };
  // What changed since the last drawing: information given flies in, and a piece that is confirmed snaps tight.
  const now = {}, fresh = {}; cells.forEach((x) => { now[x.f.id] = { k: pzKind(x.f), v: x.f.v || '' }; });
  if (pzPrev) { let n = 0; cells.forEach((x) => { const p = pzPrev[x.f.id], q = now[x.f.id]; if (!p) return; const landed = pzLanding === x.f.id, given = !landed && q.v && p.v !== q.v, snap = landed || (p.k !== 'ok' && q.k === 'ok'); if (given || snap) fresh[x.f.id] = { given, snap, landed, i: landed ? 0 : n++ }; }); }
  pzPrev = now; pzLanding = null;
  const burst = (id, hue, dl, n) => { const [cx, cy] = ctr[id]; let s = `<g class="pzburst" transform="translate(${cx.toFixed(0)} ${cy.toFixed(0)})" style="--dl:${dl.toFixed(2)}s"><circle class="pzring" r="8"/>`;
    for (let k = 0; k < n; k++) { const a = (k / n) * 6.283 + pzHash(id + k), d = 50 + pzHash(id + 'd' + k) * 50; s += `<circle class="pzsp" r="${2.5 + (k % 3)}" fill="${['#fff', hue, '#ffd27a'][k % 3]}" style="--dx:${(Math.cos(a) * d).toFixed(0)}px;--dy:${(Math.sin(a) * d).toFixed(0)}px"/>`; }
    return s + '</g>'; };
  let base = '', raised = '', sparks = '';
  cells.forEach((x) => {
    const { f, cat } = x, kk = pzKind(f), hue = pzHue(cat, x.ci), ox = X(x.c), oy = Y(x.r), fr = fresh[f.id], area = x.w * x.h;
    const loose = kk === 'seen' || kk === 'told' || kk === 'chk', ang = loose ? ((pzHash(f.id) - 0.5) * 3).toFixed(2) : 0, sc = loose ? 0.95 : kk === 'ask' ? 0.97 : 1, dl = fr ? fr.i * 0.16 : 0;
    const val = f.v ? esc(f.v) : `<em>${kk === 'opt' ? 'not shared yet' : kk === 'ask' ? 'only we can tell me' : kk === 'wt' ? (noteSent ? '·' : '') : 'not found yet'}</em>`;
    const fromRight = kk === 'told', fx = fromRight ? 520 + pzHash(f.id + 'x') * 140 : (pzHash(f.id + 'x') - 0.5) * 320, fy = fromRight ? 60 + (pzHash(f.id + 'y') - 0.5) * 260 : -(vh * 0.7);
    const cls = `pt pc ${kk}${pzFocus && pzFocus !== cat.id ? ' dim' : ''}${rel.has(f.id) ? ' found' : ''}${pzSel === f.id ? ' sel' : ''}${fr && fr.given ? ' fly' : fr && fr.snap ? ' snap' : ''}`;
    const stat = pzSel === f.id ? 'I am listening' : rel.has(f.id) ? 'I found this · is it right?' : PZ_SHORT[kk];
    const g = `<g class="${cls}" tabindex="0" role="button" data-point="f-${f.id}" data-label="${esc(cat.name)}: ${esc(f.l)}${f.v ? ' is ' + esc(f.v) : ''}" aria-label="${esc(f.l)}: ${esc(PZ_SHORT[kk] || 'not looked at yet')}" style="--dl:${dl.toFixed(2)}s;--fx:${fx.toFixed(0)}px;--fy:${fy.toFixed(0)}px;--fr:${((pzHash(f.id + 'r') - 0.5) * 40).toFixed(0)}deg">
      <path class="pcp" d="${pathOf(x)}" style="--h:${hue};transform:rotate(${ang}deg) scale(${sc})"/>
      <foreignObject x="${ox + 22}" y="${oy + 22}" width="${x.w * W - 44}" height="${x.h * H - 44}"><div class="pf a${area}"><span class="pfl">${esc(f.l)}${f.basic ? '<i class="bstar" title="Needed for our approval">★</i>' : ''}</span><span class="pfv">${val}</span><span class="pfs ${kk}"><i></i>${stat}</span></div></foreignObject></g>`;
    if (pzSel === f.id || fr) raised += g; else base += g;
    if (fr) sparks += burst(f.id, hue, dl + (fr.given ? 0.85 : 0.05), fr.landed ? 20 : fr.snap ? 12 : 7);
    if (pzSel === f.id) sparks += `<g class="pzeye" transform="translate(${(ox + x.w * W - 26).toFixed(0)} ${(oy + 6).toFixed(0)})" aria-hidden="true"><circle class="pzear" r="15"/><circle class="pzear e2" r="15"/><circle class="pzeyebg" r="15"/><path class="pzeyelid" d="M-9 0Q0-8 9 0Q0 8-9 0Z"/><circle class="pzpupil" r="3.2"/></g>`;
    if (pzCel.cats.has(cat.id)) sparks += burst(f.id, hue, 0.25 + pzHash(f.id) * 0.5, 9);
    if (pzCel.done) sparks += burst(f.id, hue, 0.1 + pzHash(f.id) * 0.9, 12);
  });
  let lines = '';
  const line = (e, a, b) => { const same = a && b && a.cat === b.cat, joined = same && pzKind(a.f) === 'ok' && pzKind(b.f) === 'ok'; lines += `<path class="${same ? 'seam' + (joined ? ' joined' : '') : 'bord'}" d="M${e.start[0].toFixed(1)} ${e.start[1].toFixed(1)} ${pzD(e)}"/>`; };
  for (let r = 0; r <= rows; r++) for (let c = 0; c < cols; c++) { const a = U(c, r - 1), b = U(c, r); if ((a || b) && a !== b) line(eh(c, r, a, b), a, b); }
  for (let c = 0; c <= cols; c++) for (let r = 0; r < rows; r++) { const a = U(c - 1, r), b = U(c, r); if ((a || b) && a !== b) line(ev(c, r, a, b), a, b); }
  let roads = '';
  if (pzLinkFrom && ctr[pzLinkFrom]) pzLinkTo.forEach((o) => { if (!ctr[o]) return; const [x0, y0] = ctr[pzLinkFrom], [x1, y1] = ctr[o], mx = (x0 + x1) / 2, my = (y0 + y1) / 2, dx = x1 - x0, dy = y1 - y0, k = 0.18;
    roads += `<path class="pzroad" d="M${x0} ${y0} Q${mx - dy * k} ${my + dx * k} ${x1} ${y1}"/><circle class="pzdot" cx="${x1}" cy="${y1}" r="5"/>`; });
  const wm = approved ? ['Our business,', 'understood.'] : ['Understanding our business,', 'piece by piece.'];
  const mark = (c) => `<g class="pzmark ${c}${approved ? ' done' : ''}" aria-hidden="true"><text x="${vw / 2}" y="${vh / 2 - 8}">${wm[0]}</text><text x="${vw / 2}" y="${vh / 2 + 56}">${wm[1]}</text></g>`;
  const defs = `<defs>${pzFilter('pzb0', 1, 2, 2, 0.4, 3)}${pzFilter('pzb1', 3, 6, 4, 0.5, 4)}${pzFilter('pzb2', 7, 14, 8, 0.55, 6)}</defs>`;
  return `<svg class="pzsvg" viewBox="0 0 ${vw} ${vh}" role="group" aria-label="Our business puzzle, one piece for each thing I need to know">${defs}${mark('back')}${base}${lines}${mark('front')}${roads}${raised}${sparks}</svg>`;
}
function viewPuzzle(tg) {
  const all = allFacts(), cnt = (...ks) => all.filter((f) => ks.includes(pzKind(f))).length, b = basicsDone();
  const conf = cnt('ok'), look = cnt('seen', 'told'), ask = cnt('ask', 'chk'), opt = cnt('opt'), wt = cnt('wt'), tot = all.length;
  let h = '';
  if (noteSent && !read) h += `<div class="readstrip" role="status"><b>Reading public pages</b>${['Google page', 'Instagram and Facebook', 'Website', 'Nearby clinics', 'Reviews'].map((t, i) => `<span class="rc wait" id="rd${i}"><i></i>${t}</span>`).join('')}</div>`;
  if (read && b === 5 && !openChecks() && !approved) h += `<div class="banner">Ready for our approval. I will ask in the conversation, so we agree together.</div>`;
  if (approved) h += `<div class="banner ok">Induction approved. We can still add or change anything. Next: our goals.</div>`;
  const seg = (k, n) => (n ? `<i class="${k}" style="flex:${n}"></i>` : '');
  h += `<section class="pzhead" aria-label="Where our puzzle stands"><div class="pzprog"><b>${conf} of ${tot}</b> pieces in place<small>Starred pieces are needed for our approval: ${b} of 5 done</small></div>
    <div class="pzmid"><div class="pzbar" aria-hidden="true">${seg('ok', conf)}${seg('seen', look)}${seg('ask', ask)}${seg('opt', opt)}${seg('wt', wt)}</div>
    <ul class="pzleg"><li><i class="ok"></i>In place ${conf}</li><li><i class="seen"></i>Seen or checking ${look}</li><li><i class="ask"></i>Waiting on us ${ask}</li><li><i class="opt"></i>Optional ${opt}</li><li><i class="wt"></i>Not looked at ${wt}</li></ul></div>${tg}</section>`;
  h += `<nav class="pzkey" aria-label="Countries of our puzzle">${cats.map((c, i) => { const [w, k] = catStatus(c), n = c.facts.filter((f) => pzKind(f) === 'ok').length;
    return `<button type="button" class="${k}${pzFocus === c.id ? ' on' : ''}" data-k="${c.id}" aria-pressed="${pzFocus === c.id}"><i style="background:${pzHue(c, i)}"></i><b>${esc(c.name)}</b><small>${n}/${c.facts.length}${c.opt ? ' · optional' : ''}</small></button>`; }).join('')}${read ? `<button type="button" class="dk${pzDom ? ' on' : ''}" data-k="dom" aria-pressed="${pzDom}"><i class="bulb"></i><b>What I have learned</b></button>` : ''}</nav>`;
  const okCats = new Set(cats.filter((c) => { const need = c.facts.filter((f) => pzKind(f) !== 'opt'); return need.length && need.every((f) => pzKind(f) === 'ok'); }).map((c) => c.id));
  const newCats = pzPrevCats ? [...okCats].filter((id) => !pzPrevCats.has(id)) : [], newDone = pzPrevDone === false && approved;
  pzCel = { cats: new Set(newCats), done: newDone }; pzPrevCats = okCats; pzPrevDone = approved;
  const toast = newDone ? 'Our business, understood' : newCats.length ? `${cats.find((c) => c.id === newCats[0]).name}: complete` : '';
  h += `<div class="pzwrap">${toast ? `<div class="pztoast" role="status">✓ ${esc(toast)}</div>` : ''}${pzThink ? PZ_BRAIN : ''}${pzSvg()}</div>`;
  const sel = pzSel && F(pzSel), from = pzLinkFrom && F(pzLinkFrom);
  h += pzThink ? `<p class="pzcap" role="status">I am thinking about what this tells me…</p>`
    : sel ? `<p class="pzcap" role="status">I am listening about <b>${esc(sel.l)}</b>. Tell me below and press enter, or press × to let it go.</p>`
    : from && pzLinkTo.length ? `<section class="pzcap" aria-live="polite">From <b>${esc(from.l)}</b> I also found these, and I would like us to check them:<ul>${pzLinkTo.map((id) => { const o = F(id), l = PZ_LINKS.find((q) => (q[0] === pzLinkFrom && q[1] === id) || (q[1] === pzLinkFrom && q[0] === id)); return o ? `<li><b>${esc(o.l)}</b> · ${esc(l ? l[2] : 'It is on our public pages')}</li>` : ''; }).join('')}</ul></section>`
    : `<p class="pzcap hint">Point at any piece and tell me about it. When we agree, it fits into place, and the borders show each country.</p>`;
  if (pzDom && read) h += `<section class="panel dom"><p class="hint">Domain knowledge, not claims. It shapes what I ask and what I never say, and each line shows its source.</p><ul>${DOMAIN.map((d) => `<li><button type="button" class="pt dk" data-point="dk-${d[0].length}" data-label="${esc(d[0])}"><span>${esc(d[0])}</span><small>${esc(d[1])}</small></button></li>`).join('')}</ul></section>`;
  return h;
}
const pzIntro = () => `<p class="pzask">To begin, please share a short note about our business, in our own words. Voice is fine too, in Marathi, Hindi or English. Here is an example from a similar clinic, so we can see how much helps:</p><div class="exbox">${esc(EXAMPLE)}</div><p class="pzwhy">It helps to mention our name, location, who our customers are, where we are online (Instagram, Facebook, YouTube, LinkedIn), our Google page, website, WhatsApp number and a clinic we admire. Share what we have and skip the rest. I will look for the rest on public pages.</p><button type="button" class="pzuse">Use the example as a starting point</button>`;
// A small loop that shows how the puzzle works: facts fly in and fit, one by one.
function pzDemo() {
  const W = 124, H = 80, P = 18, S = [['Name', 'Smile Care Dental', '#6aa9ff', 0, 0], ['Where we are', 'Baner, Pune', '#6aa9ff', 1, 0], ['Our patients', 'Families nearby', '#a98bff', 0, 1], ['Instagram', '@smilecare.baner', '#4fd1c5', 1, 1], ['Google page', '4.6★ · 62 reviews', '#4fd1c5', 0, 2], ['Website', 'smilecare.in', '#4fd1c5', 1, 2]];
  const at = {}; S.forEach((p, i) => { at[p[3] + ',' + p[4]] = i; });
  const U = (c, r) => at[c + ',' + r], X = (c) => P + c * W, Y = (r) => P + r * H;
  const eh = (c, r, a, b) => pzEdge(X(c), Y(r), X(c + 1), Y(r), `dh${c},${r}`, a === undefined || b === undefined), ev = (c, r, a, b) => pzEdge(X(c), Y(r), X(c), Y(r + 1), `dv${c},${r}`, a === undefined || b === undefined);
  let s = '';
  S.forEach(([l, v, hue, c, r], i) => {
    const d = `M${X(c)} ${Y(r)} ${pzD(eh(c, r, U(c, r - 1), i))} ${pzD(ev(c + 1, r, i, U(c + 1, r)))} ${pzD(pzRev(eh(c, r + 1, i, U(c, r + 1))))} ${pzD(pzRev(ev(c, r, U(c - 1, r), i)))} Z`;
    const fx = [-220, 220, -240, 240, -220, 220][i], fy = [-130, -150, 0, 10, 150, 160][i], cx = X(c) + W / 2, cy = Y(r) + H / 2;
    s += `<g class="dp" style="--i:${i};--fx:${fx}px;--fy:${fy}px;--fr:${(i % 2 ? 1 : -1) * (14 + i * 3)}deg"><path d="${d}" style="--h:${hue}"/><circle class="dr" cx="${cx}" cy="${cy}" r="10"/><text class="dl" x="${cx}" y="${cy - 4}">${l}</text><text class="dv" x="${cx}" y="${cy + 14}">${v}</text></g>`;
  });
  return `<svg class="pzdemo" viewBox="0 0 ${P * 2 + 2 * W} ${P * 2 + 3 * H}" aria-hidden="true">${s}</svg>`;
}
// The box: the puzzle waits underneath, the lid carries the invitation, and a ribbon is cut when the first note arrives.
// A satin ribbon: slightly wavy edges, a soft sheen and folds, drawn twice so each half can fall away when it is cut.
function pzRibbon(cls) {
  const w = 46, h = 600, edge = (x, ph) => { const p = []; for (let y = 0; y <= h; y += 20) p.push(`${(x + 1.7 * Math.sin(y / 46 + ph)).toFixed(1)} ${y}`); return p; };
  const d = `M${edge(4, 0).join(' L')} L${edge(w - 4, 0.9).reverse().join(' L')} Z`, folds = [70, 220, 380, 540].map((y) => `<ellipse cx="23" cy="${y}" rx="26" ry="16" fill="url(#rbf)"/>`).join('');
  return `<svg class="rb ${cls}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="rbg" x1="0" x2="1"><stop offset="0" stop-color="#9a6a14"/><stop offset=".22" stop-color="#e9bb55"/><stop offset=".42" stop-color="#fff0b8"/><stop offset=".62" stop-color="#e2ad45"/><stop offset="1" stop-color="#8b5e10"/></linearGradient><radialGradient id="rbf"><stop offset="0" stop-color="#5a3a05" stop-opacity=".32"/><stop offset="1" stop-color="#5a3a05" stop-opacity="0"/></radialGradient></defs><path d="${d}" fill="url(#rbg)" stroke="#7a520e" stroke-opacity=".55" stroke-width="1"/>${folds}<path d="M17 0C21 150 13 300 19 600" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="2.4"/><path d="M31 0C28 170 34 330 29 600" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="1.6"/></svg>`;
}
const PZ_BOW = '<svg class="bow" viewBox="0 0 150 112" aria-hidden="true"><defs><linearGradient id="bwg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff0b8"/><stop offset=".5" stop-color="#eab84e"/><stop offset="1" stop-color="#9a6a14"/></linearGradient><linearGradient id="bwd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9a336"/><stop offset="1" stop-color="#8b5e10"/></linearGradient></defs><path d="M66 62L40 108L54 101L61 110L80 66Z" fill="url(#bwd)"/><path d="M84 62L110 108L96 101L89 110L70 66Z" fill="url(#bwd)"/><path d="M75 58C52 12 6 10 8 44C10 78 52 76 75 61Z" fill="url(#bwg)"/><path d="M75 58C56 32 26 30 27 46C29 62 56 64 75 60Z" fill="#8b5e10" opacity=".5"/><path d="M75 58C98 12 144 10 142 44C140 78 98 76 75 61Z" fill="url(#bwg)"/><path d="M75 58C94 32 124 30 123 46C121 62 94 64 75 60Z" fill="#8b5e10" opacity=".5"/><path d="M18 30C30 20 46 22 58 38" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="2.4" stroke-linecap="round"/><path d="M132 30C120 20 104 22 92 38" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="75" cy="60" rx="13" ry="12" fill="url(#bwg)"/><path d="M69 55C72 51 78 51 81 55" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/></svg>';
function pzCover() {
  return `<div class="pzbox" role="button" tabindex="0" aria-label="Our puzzle box. Select it to write a short note about our business">
    <div class="pzbody"></div>
    <div class="pzbase">${pzSvg()}</div>
    <div class="pzlid">
      <div class="pzdemowrap">${pzDemo()}<p class="pzcap2">This is how it works. Everything I learn about our business is a piece, and together the pieces make our picture.</p></div>
      <div class="pzrib" aria-hidden="true">${pzRibbon('a')}${pzRibbon('b')}${PZ_BOW}<svg class="pzsc" viewBox="0 0 40 24"><circle cx="8" cy="6" r="4"/><circle cx="8" cy="18" r="4"/><path d="M11 8l26 12M11 16L37 4"/></svg></div>
      <div class="pztext"><h2>Our business, piece by piece</h2>${pzIntro()}<span class="pzgo">Click the box to begin<i></i></span></div>
    </div></div>`;
}
function viewInduction() {
  const tg = `<div class="pzmode" role="group" aria-label="How we see our business"><button type="button" data-mode="puzzle" class="${indMode === 'puzzle' ? 'on' : ''}" aria-pressed="${indMode === 'puzzle'}">Puzzle</button><button type="button" data-mode="list" class="${indMode === 'list' ? 'on' : ''}" aria-pressed="${indMode === 'list'}">List</button></div>`;
  if (indMode === 'list') return tg + (noteSent ? '' : `<section class="pzintro">${pzIntro()}</section>`) + viewInductionList();
  return noteSent ? viewPuzzle(tg) : tg + pzCover();
}
const PZ_BRAIN = '<div class="pzbrain" role="status" aria-label="I am thinking"><i class="pzscan"></i><div class="pzbr"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/><path d="M15 13a4.5 4.5 0 0 1-3-4 4.5 4.5 0 0 1-3 4"/><path d="M17.599 6.5a3 3 0 0 0 .399-1.375"/><path d="M6.003 5.125A3 3 0 0 0 6.401 6.5"/><path d="M3.477 10.896a4 4 0 0 1 .585-.396"/><path d="M19.938 10.5a4 4 0 0 1 .585.396"/><path d="M6 18a4 4 0 0 1-1.967-.516"/><path d="M19.967 17.484A4 4 0 0 1 18 18"/></svg><b></b><b></b><b></b></div><span class="pzthink">Thinking about what this tells me…</span></div>';
// What else a given fact lets me find: first its linked facts, then anything still empty that the public pages hold.
const PZ_INFER = { rep: ['About twice a year, my guess', 'Review wording · my guess, please correct me'] };
function pzFind(id) {
  const ref = makeCats(note, true).flatMap((c) => c.facts), have = (k) => { const f = F(k); return f && f.v; };
  const pick = (k, why) => { const r = ref.find((f) => f.id === k), inf = PZ_INFER[k], v = r && r.v ? r.v : inf ? inf[0] : ''; return v && !have(k) ? { id: k, why, v, src: r && r.v ? r.src : inf[1] } : null; };
  let out = PZ_LINKS.filter((l) => l[0] === id || l[1] === id).map((l) => pick(l[0] === id ? l[1] : l[0], l[2])).filter(Boolean);
  if (!out.length) out = ref.filter((f) => f.id !== id && f.v && !have(f.id)).slice(0, 2).map((f) => ({ id: f.id, why: 'It is on our public pages', v: f.v, src: f.src }));
  return out;
}
// The answer travels from the conversation as a numbered card, rolls over, and fits into the raised piece.
function pzCard(text, label, no, fromEl, toEl, done) {
  const a = fromEl.getBoundingClientRect(), b = toEl.getBoundingClientRect(), w = 210, h = 70;
  const c = document.createElement('div'); c.className = 'pzcard';
  c.innerHTML = `<b>${no}</b><span><small>${esc(label)}</small>${esc(text.length > 52 ? text.slice(0, 50) + '…' : text)}</span>`;
  c.style.cssText = `width:${w}px;height:${h}px`; document.body.appendChild(c);
  const sx = a.left + 24, sy = a.top - 10, tx = b.left + b.width / 2 - w / 2, ty = b.top + b.height / 2 - h / 2, mx = (sx + tx) / 2, my = Math.min(sy, ty) - 120;
  const T = (x, y, ry, rz, s) => `perspective(700px) translate(${x}px, ${y}px) rotateY(${ry}deg) rotateZ(${rz}deg) scale(${s})`;
  const an = c.animate([{ transform: T(sx, sy, 0, -10, 0.7), opacity: 0 }, { transform: T(sx + (mx - sx) * 0.5, sy + (my - sy) * 0.6, 270, -22, 1.05), opacity: 1, offset: 0.3 }, { transform: T(mx, my, 540, 12, 1.1), opacity: 1, offset: 0.6 }, { transform: T(tx, ty, 720, 0, 1), opacity: 1 }], { duration: 1100, easing: 'cubic-bezier(.35,.6,.25,1)' });
  an.onfinish = () => { c.remove(); done(); };
}
// A free answer is matched to the piece it speaks about, so the customer need not point first.
const PZ_MATCH = [['fee', /₹|\brs\.?\b|rupee|charge|\bfees?\b|\bcost/i], ['ig', /insta|@\w{3,}/i], ['fb', /facebook|\bfb\b/i], ['yt', /youtube|channel/i], ['site', /website|\bsite\b|www\.|\.(in|com)\b/i], ['wa', /whatsapp|\b\d{10}\b/i], ['google', /google|reviews?|rating/i], ['rep', /return|repeat|come back|follow.?up/i], ['rival', /compet|rival|admire/i], ['serv', /offer|service|implant|braces|treatment/i], ['who', /patients|customers|famil|age\b|marathi|hindi|english/i], ['where', /located|address|\bpune\b|\bbaner\b|area\b/i]];
const pzMatch = (text) => { const m = PZ_MATCH.find(([id, re]) => re.test(text) && F(id)); return m ? m[0] : null; };
function pzAnswer(body, id) {
  const f = F(id), n = String(++pzAnswers).padStart(2, '0'), label = pointing || `${catOf(id).name}: ${f.l}`;
  addMe(body, label); $('dr').value = ''; autosize(); pointing = null; $('pnt').hidden = true; $('dr').placeholder = noteSent ? 'Tell me what to look at, or ask me why' : 'Tell me about our business, in our own words…';
  const raise = pzSel !== id; if (raise) { pzSel = id; pzLinkFrom = null; pzLinkTo = []; renderAll(); }
  const land = () => {
    pzGiven[id] = { v: body.length > 90 ? body.slice(0, 88) + '…' : body, st: 'confirmed', src: 'Told by us' };
    cats = makeCats(note, read); pzLanding = id; pzSel = null; pzLinkFrom = null; pzLinkTo = []; pzFound = new Set(); pzThink = true; renderAll(); setCtx(`thinking about ${f.l.toLowerCase()}`);
    setTimeout(() => addAgent(`Thank you. <b>${esc(f.l)}</b> is in place. Let me think about what else this tells me.`), 500);
    setTimeout(() => {
      const found = read ? pzFind(id) : []; found.forEach((x) => { pzGiven[x.id] = { v: x.v, st: 'seen', src: x.src }; });
      cats = makeCats(note, read); pzLinkFrom = id; pzLinkTo = found.map((x) => x.id); pzFound = new Set(pzLinkTo); renderAll();
      setTimeout(() => { pzThink = false; renderAll(); setCtx('checking what I found');
        addAgent(found.length ? `Thinking it through, I also found ${found.length === 1 ? 'one more piece' : found.length + ' more pieces'} on our public pages: ${found.map((x) => `<b>${esc(F(x.id).l.toLowerCase())}</b>`).join(', ')}. They glow on the left. Please look at them and tell me if any is wrong.` : read ? 'This did not add anything new, which is fine. Point at another piece whenever we are ready.' : 'I will start reading our public pages once I have a little more. Two or three more lines, or another piece, will do.'); }, 900 + found.length * 160 + 1100);
    }, 2300);
  };
  const start = () => { const to = document.querySelector('.pc.sel'), from = document.querySelector('.fld');
    if (document.documentElement.classList.contains('no-motion') || !to || !from) land(); else pzCard(body, f.l, n, from, to, land); };
  if (raise) setTimeout(start, 650); else start();
}
function bindPuzzle() {
  const bx = document.querySelector('.pzbox');
  if (bx) { const go = () => { bx.classList.remove('nudge'); void bx.offsetWidth; bx.classList.add('nudge'); const f = document.querySelector('.fld'); f.classList.remove('attn'); void f.offsetWidth; f.classList.add('attn'); $('dr').focus(); };
    bx.onclick = (e) => { if (!e.target.closest('.pzuse')) go(); }; bx.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } }; }
  document.querySelectorAll('.pzuse').forEach((u) => { u.onclick = (e) => { e.stopPropagation(); const dr = $('dr'); dr.value = EXAMPLE; autosize(); dr.focus(); }; });
  document.querySelectorAll('.pzmode button').forEach((x) => { x.onclick = () => { indMode = x.dataset.mode; renderAll(); }; });
  document.querySelectorAll('.pzkey button').forEach((x) => { x.onclick = () => { if (x.dataset.k === 'dom') pzDom = !pzDom; else pzFocus = pzFocus === x.dataset.k ? null : x.dataset.k; renderAll(); }; });
  document.querySelectorAll('.pc').forEach((g) => { g.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onPoint(g); } }; });
}
function startReadTicks() { [0, 1, 2, 3, 4].forEach((i) => setTimeout(() => { const e = $('rd' + i); if (!e) return; const pv = e.querySelector('.pv'); e.className = e.classList.contains('rc') ? 'rc got' : 'got'; if (pv) pv.textContent = 'Done'; }, 700 + i * 800)); }

/* -- Goals -- */
const gword = (g) => { if (g.kind === 'enq') { const r = g.target / g.base; return r <= 1.3 ? 'Fairly sure' : r <= 2 ? 'Possible' : r <= 3 ? 'A stretch' : 'Not realistic yet'; } return g.target <= 15 ? 'Fairly sure' : g.target <= 30 ? 'Possible' : g.target <= 60 ? 'A stretch' : 'Not realistic yet'; };
function parseGoals(t) {
  const out = [], e = t.match(/(\d{2,4})\s*(?:new\s*)?(enquir\w+|leads?|calls?|bookings?|patients?)/i), w = t.match(/(\d{1,3})\s*%[^.,;]*?(traffic|visitors?|visits?)/i), r = t.match(/(\d{1,3})\s*%[^.,;]*?(reviews?|ratings?)/i);
  if (e) out.push({ id: 'g1', kind: 'enq', text: `${e[1]} ${e[2].toLowerCase()} a month`, target: +e[1], unit: e[2].toLowerCase(), by: 'in 3 months', base: 38, now: 'about 38 a month (our guess, not measured yet)', needs: 'A booking link, 2 posts a week, and replies to waiting reviews', st: 'proposed' });
  if (w) out.push({ id: 'g2', kind: 'pct', text: `${w[1]}% more ${/visit/i.test(w[2]) ? 'website visits' : 'website traffic'}`, target: +w[1], unit: '%', by: 'in 3 months', base: 0, now: 'not measured yet (needs a connection to our website)', needs: 'A faster page, a services list, and regular posts that point to it', st: 'proposed' });
  if (r && !w) out.push({ id: 'g3', kind: 'pct', text: `${r[1]}% more reviews`, target: +r[1], unit: '%', by: 'in 3 months', base: 0, now: '62 Google reviews today', needs: 'Inviting happy patients to review, and replying to each', st: 'proposed' });
  if (!out.length && t.trim().length > 8) out.push({ id: 'g1', kind: 'pct', text: t.trim().slice(0, 70), target: 20, unit: '%', by: 'in 3 months', base: 0, now: 'not measured yet', needs: 'I will work out what it needs once we agree the measure', st: 'proposed' });
  return out;
}
function viewGoals() {
  if (!goals.length) return `<section class="card"><h2>Our goals</h2><p class="hint">Tell me in the conversation, in our own words and in numbers if we have them. I turn them into goals here, show how likely each is, and what it needs from us.</p>
    <ul class="ex"><li>"100 enquiries a month"</li><li>"20% more visits to our website"</li><li>"More bookings from families nearby"</li></ul></section>`;
  return `<div class="goals">${goals.map((g) => `<section class="goal-card ${g.st}"><header><span class="ci">${CIC.fin.replace('M7 5h10M7 9h10M10 5c4 0 6 2 6 4s-2 4-6 4H7l8 7', 'M4 18l6-6 4 4 6-8M15 8h5v5')}</span><div><h3>${esc(g.text)}</h3><span class="cs ${g.st === 'confirmed' ? 'ok' : 'ask'}">${g.st === 'confirmed' ? 'Confirmed' : 'Proposed · not locked'}</span></div></header>
    <dl><div><dt>Target</dt><dd>${esc(g.text)}</dd></div><div><dt>By when</dt><dd>${esc(g.by)}</dd></div><div><dt>Where we are now</dt><dd>${esc(g.now)}</dd></div><div><dt>How likely</dt><dd><b class="gw">${gword(g)}</b> · still learning, from what I can see outside</dd></div><div class="wide"><dt>What it needs from us</dt><dd>${esc(g.needs)}</dd></div></dl>
    ${g.kind === 'enq' ? `<div class="whatif"><label for="gs-${g.id}">What if we aimed for <b id="gv-${g.id}">${g.target}</b> a month?</label><input id="gs-${g.id}" type="range" min="20" max="200" value="${g.target}" ${g.st === 'confirmed' ? 'disabled' : ''}></div>` : ''}
    <button type="button" class="pt gpt" data-point="goal-${g.id}" data-label="Goal: ${esc(g.text)}">Point at this goal</button></section>`).join('')}</div>
    <section class="card"><h2>${goalsOk ? 'Our goals are confirmed' : 'Waiting for us to confirm'}</h2><p class="hint">${goalsOk ? 'Two more basics are settled. Next, I can run our business profile.' : 'I will ask in the conversation, so we agree together. Nothing is locked before then.'}</p></section>`;
}
function wireGoals() {
  goals.filter((g) => g.kind === 'enq').forEach((g) => { const s = $('gs-' + g.id); if (!s) return; s.addEventListener('input', (e) => { $('gv-' + g.id).textContent = e.target.value; }); s.addEventListener('change', (e) => { g.target = +e.target.value; g.text = `${g.target} ${g.unit} a month`; renderAll(); addMe(`I moved our target to ${g.target}.`); setTimeout(() => addAgent(`At ${g.target} a month that is <b>${gword(g).toLowerCase()}</b> from where I can see us now. ${g.target / g.base > 2 ? 'I would suggest we reach it in two steps.' : 'That looks reachable with the right package.'}`), 500); }); });
}

/* -- Profile (Operation in the trial) -- */
function arc(cx, cy, r, a0, a1) { const p = (a) => [cx + r * Math.cos(a), cy + r * Math.sin(a)]; const [x0, y0] = p(a0), [x1, y1] = p(a1); return `M${x0.toFixed(1)} ${y0.toFixed(1)} A${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`; }
function viewProfile() {
  if (!profileReady()) {
    const req = [['Our 5 basics confirmed and approved', approved], ['Our goals confirmed', goalsOk]];
    return `<section class="card lockp"><span class="lk-ic"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg></span><h2>Our profile opens when it has what it needs</h2><p class="hint">I would rather score us once, fairly, than guess now.</p>
      <ul class="req">${req.map(([t, ok]) => `<li class="${ok ? 'ok' : ''}"><i>${ok ? '✓' : ''}</i>${t}</li>`).join('')}</ul>
      <p class="hint">${!approved ? `We are at ${basicsDone()} of 5 basics. ` : ''}We can switch between the tabs any time, and I keep working on what is missing.</p></section>`;
  }
  if (profile === 'wait') return `<section class="card lockp"><span class="lk-ic ok"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12l4 4 10-10"/></svg></span><h2>We have what we need</h2><p class="hint">All 7 basics are confirmed. I can run our business profile and show the results here: four ratings, where we leak, and the package I would suggest. I will ask in the conversation first.</p></section>`;
  if (profile === 'R') return `<section class="card"><h2>Running our profile</h2><p class="hint">Reading our public pages against nearby clinics. Only what anyone can see.</p><ul class="pick rd">${['Our Google page and reviews', 'Our posts and how often we post', 'Our website and booking path', 'Nearby clinics', 'Where we leak, and what would help'].map((t, i) => `<li class="wait" id="rd${i}"><i></i><span class="pl">${t}</span><span class="pv">Reading…</span></li>`).join('')}</ul></section>`;
  const lo = Math.round(DIMS.reduce((a, d) => a + rng(d)[0], 0) / 4), hi = Math.round(DIMS.reduce((a, d) => a + rng(d)[1], 0) / 4);
  let ring = ''; for (let i = 0; i < 7; i++) { const a0 = -Math.PI / 2 + (i * 2 * Math.PI) / 7 + 0.07, a1 = -Math.PI / 2 + ((i + 1) * 2 * Math.PI) / 7 - 0.07; ring += `<path d="${arc(120, 120, 108, a0, a1)}" class="seg on"/>`; }
  const dims = DIMS.map((d) => { const outN = d.sig.filter((s) => !s.locked).length, inN = d.sig.length - outN, [a, b] = rng(d), word = a === b ? WORDS[a] : `${WORDS[a]} to ${WORDS[b]}`, leak = leakId() === d.id;
    return `<button type="button" class="pt dim ${d.id}${sel === d.id ? ' sel' : ''}${leak ? ' leak' : ''}" data-id="${d.id}" data-point="dim-${d.id}" data-label="${esc(d.name)}: ${esc(word)}" style="--tint:${d.tint}" aria-pressed="${sel === d.id}"><span class="bdg">${ICON[d.id]}</span><span class="dt"><b class="dn">${esc(d.name)}</b><small>${esc(d.tool)}</small><span class="rt"><strong>${rtext(d)}</strong><em>${esc(word)}</em></span><span class="sc">${outN} seen from outside${inN ? ` · ${inN} need a connection` : ''}</span>${leak ? '<span class="lk">Where we leak</span>' : ''}</span></button>`; }).join('');
  const g = goals.find((x) => x.kind === 'enq'), target = g ? g.target : goal;
  const fits = PKG.map((p) => target / p.cap), pk = fits.findIndex((f) => f <= 1), pi = pk < 0 ? 2 : pk, wd = (f) => (f <= 0.7 ? 'Fairly sure' : f <= 1 ? 'Possible' : f <= 1.3 ? 'A stretch' : 'Not realistic yet');
  return `<div class="bd-hero" id="hero"><svg class="hlinks" id="hlinks" aria-hidden="true"></svg><div class="sphere-box" id="sphbox"><svg class="ring" viewBox="0 0 240 240" aria-hidden="true">${ring}</svg><div class="sph"><small>Our level</small><strong>${lo === hi ? lo : lo + '–' + hi}</strong><span>of 5 · ${WORDS[lo]} · fairly sure</span></div></div>${dims}</div>
    <section class="bd-drill" id="drill" aria-live="polite"></section>
    <section class="bd-lower"><section class="card rec" aria-labelledby="rc-h"><h2 id="rc-h">Our recommendation: <span class="pick">${PKG[pi].n}</span></h2><p class="hint">Our biggest leak is turning enquiries into bookings. This is the smallest package that closes most of our gaps for our goal${g ? ` of ${g.text}` : ''}.</p>
      <div class="goal"><label for="goal">Our goal this month: <b id="goal-v">${target}</b> enquiries</label><input id="goal" type="range" min="20" max="200" value="${target}"></div>
      <ul class="pk">${PKG.map((p, i) => `<li class="bpk${i === pi ? ' me' : ''}"><button type="button" class="pt" data-point="pk-${p.n}" data-label="${p.n} package, ${wd(fits[i])} for our goal"><span class="pn">${p.n}${i === pi ? ' <em>Our pick</em>' : ''}</span><span class="pp">${p.p} <small>/month</small></span><span class="pw">${wd(fits[i])} for our goal</span></button></li>`).join('')}</ul>
      <div class="why"><h3>Why ${PKG[pi].n}</h3><ul>${WHY[PKG[pi].n].map((w) => `<li>${esc(w)}</li>`).join('')}</ul></div><p class="hint">Ranges are estimates and still being calibrated. The goal is ours, and WAOOAW promises no number. Dragging the goal shows what changes, and nothing is booked.</p></section></section>`;
}
function renderDimsDrill() {
  const d = DIMS.find((x) => x.id === sel), [a, b] = rng(d), word = a === b ? WORDS[a] : `${WORDS[a]} to ${WORDS[b]}`; const el = $('drill'); if (!el) return;
  el.style.setProperty('--tint', d.tint);
  const meter = (s) => { if (s.locked) return '<span class="mt est"><i></i><i></i><i></i><i></i><i></i></span>'; let h = ''; for (let i = 1; i <= 5; i++) h += `<i class="${i <= s.r ? 'on' : ''}"></i>`; return `<span class="mt" aria-label="${s.r} of 5">${h}</span>`; };
  el.innerHTML = `<header class="dh"><span class="bdg">${ICON[d.id]}</span><div><h2>${esc(d.name)} <small>· ${esc(d.tool)}</small></h2><p>${rtext(d)} of 5 · ${esc(word)} · fairly sure</p></div></header><ul class="sigs">${d.sig.map((s, i) => `<li><button type="button" class="pt sig" data-point="s-${d.id}-${i}" data-label="${esc(d.name)}: ${esc(s.n)}"><span class="sn">${esc(s.n)}</span>${meter(s)}<span class="se">${s.locked ? `<b class="lockline">${LOCK}${esc(s.why)}</b><em>Until then: ${esc(s.est)}</em>` : `${esc(s.ev)}<em>${esc(s.src)} · to raise it: ${esc(s.up)}</em>`}</span><span class="md ${s.m}">${s.m === 'out' ? 'Outside' : 'Inside'}</span></button></li>`).join('')}</ul><p class="foot">Anything wrong? Point at it and tell me, with proof if we have it. Nothing changes until we both agree.</p>`;
}
function drawLinks() {
  const svg = $('hlinks'), hero = $('hero'), box = $('sphbox'); if (!svg || !hero || !box || getComputedStyle(svg).display === 'none') return;
  const h = hero.getBoundingClientRect(), b = box.getBoundingClientRect(), c = { x: b.left + b.width / 2 - h.left, y: b.top + b.height / 2 - h.top }, R = (b.width * 108) / 240;
  svg.setAttribute('viewBox', `0 0 ${h.width} ${h.height}`); let out = '';
  DIMS.forEach((d, i) => { const el = document.querySelector(`.dim.${d.id} .bdg`); if (!el) return; const r = el.getBoundingClientRect(), left = i < 2, a = { x: (left ? r.right : r.left) - h.left, y: r.top + r.height / 2 - h.top }, dist = Math.hypot(a.x - c.x, a.y - c.y) || 1, u = { x: (a.x - c.x) / dist, y: (a.y - c.y) / dist }, p = { x: c.x + R * u.x, y: c.y + R * u.y }, k = Math.abs(p.x - a.x) * 0.55, [lo, hi] = rng(d), w = (1 + ((lo + hi) / 2) * 0.9).toFixed(1), dash = hi - lo >= 1 ? ' stroke-dasharray="6 5"' : '';
    out += `<path class="hl${leakId() === d.id ? ' leak' : ''}" stroke-width="${w}"${dash} d="M${a.x} ${a.y} C${a.x + (left ? k : -k)} ${a.y} ${p.x + u.x * R * 0.9} ${p.y + u.y * R * 0.9} ${p.x} ${p.y}"/><circle class="hn" cx="${a.x}" cy="${a.y}" r="3.5"/><circle class="hn" cx="${p.x}" cy="${p.y}" r="4.5"/>`; });
  svg.innerHTML = out;
}

/* ---- Conversation dock ---- */
const tl = $('tl');
function addAgent(html, chips) {
  const d = document.createElement('div'); d.className = 'm agent';
  d.innerHTML = `<p>${html}</p>` + (chips ? `<div class="cr">${chips.map((c) => `<button type="button" class="cb${c[2] ? ' ghost' : ''}" data-act="${c[1]}">${esc(c[0])}</button>`).join('')}</div>` : '');
  tl.appendChild(d); tl.scrollTop = tl.scrollHeight;
  d.querySelectorAll('.cb').forEach((b) => b.addEventListener('click', () => { b.parentElement.classList.add('done'); act(b.dataset.act, b.textContent); }));
}
function addMe(text, label) { const d = document.createElement('div'); d.className = 'm me'; d.innerHTML = (label ? `<span class="src">Pointing at: ${esc(label)}</span>` : '') + `<p>${esc(text)}</p>`; tl.appendChild(d); tl.scrollTop = tl.scrollHeight; }
const setCtx = (t) => { $('ctx').textContent = `Now: ${t}`; };
function autosize() { const d = $('dr'); d.style.height = 'auto'; d.style.height = Math.min(d.scrollHeight, 150) + 'px'; }
function onType() { autosize(); }

/* ---- The agent's questions, in order of what matters ---- */
function askNext() {
  const f = allFacts();
  if (F('google').st === 'check' && !skipped.has('rev')) { askKey = 'rev'; focusFact('google'); setCtx('checking our Google reviews'); return addAgent('One thing to check. Our note says about 80 Google reviews, but the Google page shows <b>62</b>.<br><span class="why">Why I ask: I use these numbers in our plan, so I want them right. Which should I use?</span>', [['Use Google\'s 62', 'rev-g'], ['Keep 80, there are more elsewhere', 'rev-n'], ['Later', 'later', 1]]); }
  if (F('ig').st === 'asking' && !skipped.has('ig')) { askKey = 'ig'; focusFact('ig'); setCtx('our Instagram account'); return addAgent(`${esc(note.handle || '@mehtadental')} looks like our Instagram. Is it ours?<br><span class="why">Why I ask: I only work with accounts we confirm, and it moves our level most.</span>`, [['Yes, it\'s ours', 'ig-y'], ['Not ours', 'ig-n'], ['Later', 'later', 1]]); }
  if (F('who').st === 'asking' && !skipped.has('who')) { askKey = 'who'; focusFact('who'); setCtx('our customers'); return addAgent(`${F('who').v ? `From our note, our customers are <b>${esc(F('who').v)}</b>. Is that right?` : 'Who are our customers mostly?'}<br><span class="why">Why I ask: only we can confirm this, and it decides which nearby clinics I compare us with.</span>`, [['Yes, that is right', 'who-y'], ['Families nearby', 'who-y'], ['Working adults', 'who-y'], ['Not sure', 'later', 1]]); }
  if (!feeAsked) { feeAsked = true; askKey = 'fee'; focusFact('fee'); setCtx('our first-visit fee'); return addAgent('Optional: what do we usually charge for a first visit?<br><span class="why">Why I ask: it narrows how I can estimate our results. We can skip it and add it later.</span>', [['₹500 or less', 'fee'], ['₹500 to ₹1,000', 'fee'], ['More than ₹1,000', 'fee'], ['Skip', 'later', 1]]); }
  if (basicsDone() < 5) { setCtx('what is still open'); return addAgent(`Still open before we can approve: ${[['name', 'our name'], ['kind', 'our kind of business'], ['where', 'our location'], ['who', 'our customers'], ['ig', 'our Instagram']].filter(([k]) => F(k).st !== 'confirmed').map((x) => x[1]).join(', ')}. Tell me whenever we are ready, or point at it.`, [['Ask me now', 'again']]); }
  askApproval();
}
function askApproval() { askKey = 'appr'; setCtx('approving our induction'); addAgent('That is all <b>5 basics</b>, and what we told each other has been checked against public pages. Shall we <b>approve our induction</b> and move on to our goals? We can still add or change anything later.', [['Yes, approve', 'appr-y'], ['Not yet, I want to add more', 'appr-n']]); }
function goalAsk() { goalAsked = true; setCtx('our goals'); addAgent('Now our goals. In our own words, what would a great three months look like for us? Numbers help if we have them, for example <b>100 enquiries a month</b> or <b>20% more visits to our website</b>.<br><span class="why">Why I ask: it tells me what to aim for, and I will show how likely each goal is.</span>', [['More new patients', 'goal-t'], ['More bookings', 'goal-t'], ['A stronger name online', 'goal-t']]); }
function pulseDim(id) { const el = document.querySelector(`.dim.${id}`); if (!el) return; el.classList.remove('pulse1'); void el.offsetWidth; el.classList.add('pulse1'); }
function setFact(id, st, v, src) { const f = F(id); if (!f) return; f.st = st; if (v !== undefined) f.v = v; if (src) f.src = src; }

function act(a, text) {
  if (a === 'useex') { const dr = $('dr'); dr.value = EXAMPLE; dr.focus(); onType(); return; }
  addMe(text);
  const say = (h, c) => setTimeout(() => addAgent(h, c), 550), next = () => setTimeout(askNext, 1100);
  if (a === 'rev-g' || a === 'rev-n') { setFact('google', a === 'rev-g' ? 'confirmed' : 'seen', a === 'rev-g' ? '4.6★ from 62 reviews' : '4.6★ · we say more than 62'); renderAll(); say(a === 'rev-g' ? 'Thank you, I will use 62.' : 'Noted. I will say "about 80" only where we can show where they are.'); next(); }
  else if (a === 'ig-y' || a === 'ig-n') { setFact('ig', 'confirmed', a === 'ig-y' ? note.handle || '@mehtadental' : 'We have none that is ours'); renderAll(); pulseDim('fp'); say(`Thank you. That is <b>${basicsDone()} of 5 basics</b>. ${a === 'ig-y' ? 'I am reading its posts now.' : 'I have left it out.'}`); next(); }
  else if (a === 'who-y') { setFact('who', 'confirmed', F('who').v || 'Families nearby', 'Confirmed by us'); renderAll(); say(`Thank you. That is <b>${basicsDone()} of 5 basics</b>.`); next(); }
  else if (a === 'fee') { setFact('fee', 'confirmed', text, 'Told by us'); renderAll(); say('Got it, thank you. That sharpens what I can estimate.'); next(); }
  else if (a === 'appr-y') { approved = true; renderAll(); say('Thank you, Dr Mehta. Our induction is approved, and I will keep learning as we go. Now for our goals.'); setTimeout(() => { gotoTab('G'); goalAsk(); }, 1700); }
  else if (a === 'appr-n') say('Of course. Tell me anything to add, or point at any card and I will go deeper. Tell me when we are ready.', [['We are ready now', 'appr-y']]);
  else if (a === 'goal-t') { say('Could you give me a number or a place to measure it? For example "100 enquiries a month". If we have none yet, say so and I will suggest one.'); }
  else if (a === 'goal-y') { goals.forEach((g) => (g.st = 'confirmed')); goalsOk = true; renderAll(); say('Thank you, our goals are confirmed. That makes <b>all 7 basics</b>. Would you like me to <b>run our business profile</b> now and show the results?', [['Yes, run it', 'runp'], ['Not yet', 'later', 1]]); setCtx('our profile'); }
  else if (a === 'goal-n') say('No problem. Tell me what to change: a number, the timing, or a goal to add or drop.');
  else if (a === 'runp') { profile = 'R'; tab = 'O'; renderAll(); startReadTicks(); setCtx('running our profile'); say('Running it now. It takes a few seconds.'); setTimeout(() => { profile = 'B'; renderAll(); pulseDimsAll(); const g = goals.find((x) => x.kind === 'enq'); addAgent(`Here is our profile: our level is <b>patchy, 2 of 5</b>, and I am fairly sure. Our biggest leak is turning enquiries into bookings. For ${g ? esc(g.text) : 'our goal'} I suggest <b>${(goals.find((x) => x.kind === 'enq') ? (goals.find((x) => x.kind === 'enq').target / 60 > 1 ? 'Winner' : 'Runner') : 'Runner')}</b>, and the reasons are on the left. Point at any rating and I will show what is behind it.`); setCtx('our profile'); }, 5600); }
  else if (a === 'connect') say('Noted. Connecting is read-only, and I will show exactly what I can see before anything starts. In this prototype nothing connects.');
  else if (a === 'again') { skipped.clear(); askNext(); }
  else { if (askKey) skipped.add(askKey); say('No problem. I will not push it, and I will ask again only if it matters.'); if (['rev', 'ig', 'who', 'fee'].includes(askKey)) next(); }
}
function pulseDimsAll() { DIMS.forEach((d) => pulseDim(d.id)); }

/* ---- Sending ---- */
function startReading(text, cut) {
  const box = document.querySelector('.pzbox');
  if (!cut && box && box.classList.contains('cut')) return;
  if (!cut && box && !document.documentElement.classList.contains('no-motion')) { addMe(text); $('dr').value = ''; autosize(); box.classList.add('cut'); setTimeout(() => startReading(text, true), 2500); return; }
  if (!cut) addMe(text); noteSent = true; note = parse(text); note.__raw = text; $('dr').value = ''; autosize(); cats = makeCats(note, false);
  const SHORT = { name: 'our name', where: 'our location', who: 'our customers', social: 'our social accounts', google: 'our Google page', site: 'our website', wa: 'our WhatsApp number', rival: 'a clinic we admire' };
  const got = POINTERS.filter((x) => note[x.k]).map((x) => SHORT[x.k]), miss = POINTERS.filter((x) => !note[x.k]).map((x) => SHORT[x.k]);
  renderAll(); $('dr').placeholder = 'Tell me what to look at, or ask me why'; $('dr').rows = 1; setCtx('reading our public pages'); startReadTicks();
  setTimeout(() => addAgent('Thank you, Dr Mehta, this is a great start. I am reading our public pages now. It takes a few seconds.'), 500);
  setTimeout(() => { read = true; cats = makeCats(note, true); renderAll();
    addAgent(`From our note I picked up ${got.length ? got.join(', ') : 'very little, which is fine'}. ${miss.length ? `Not in our note: ${miss.join(', ')}. I looked for those on public pages. ` : ''}I checked what we told you against what is public, and drafted our induction on the left: <b>${basicsDone()} of 5 basics</b> are confirmed so far.`);
    setTimeout(askNext, 900); }, 5600);
}
function send(text) {
  const body = text || (pointing ? 'Why is this here?' : ''); if (!body) return;
  if (text && tab === 'I' && !noteSent && indMode === 'puzzle' && pointing && pzSel && !pzThink) return pzAnswer(body, pzSel);
  if (tab === 'I' && !noteSent) { if (body.length < 25) { addMe(body); setTimeout(() => addAgent('Thank you! A little more would help me start, even two or three lines. The example above shows what is useful, and I can fill in the rest from public pages.'), 500); $('dr').value = ''; autosize(); return; } return startReading(body); }
  if (tab === 'G' && !goalsOk) { const gs = parseGoals(body); if (gs.length) { addMe(body); goals = gs; $('dr').value = ''; autosize(); renderAll(); setTimeout(() => addAgent(`Thank you. I turned that into <b>${gs.length === 1 ? 'a goal' : gs.length + ' goals'}</b> on the left, with how likely each looks from what I can see outside, and what each needs from us. Nothing is locked yet. ${gs.some((g) => g.kind === 'enq' && g.target / g.base > 2) ? 'The enquiries target is a stretch from where we are, so I would suggest reaching it in two steps. ' : ''}Shall we <b>confirm these goals</b>?`, [['Yes, confirm', 'goal-y'], ['Let me change something', 'goal-n']]), 600); setCtx('confirming our goals'); return; } }
  if (text && tab === 'I' && noteSent && read && indMode === 'puzzle' && !pzThink) { const id = pointing && pzSel ? pzSel : pzMatch(body); if (id) return pzAnswer(body, id); }
  addMe(body, pointing); const had = pointing; setPointing(null); $('dr').value = ''; autosize();
  setTimeout(() => addAgent(had ? 'I saw this on a public page today, and I can show you exactly where. If it looks wrong to you, tell me and I will correct it.' : (tab === 'I' && indMode === 'puzzle' ? 'Thank you. I am not sure which piece this belongs to. Point at it and send again, and I will fit it in.' : 'Thank you. I will take that into account and show what changes on the left.')), 600);
}

/* ---- Pointing ---- */
const DIMCTX = { fp: ['Digital Footprint: our profile is consistent, but our pages have been quiet for 14 days. Shall I prepare a first week as previews?', [['Yes, previews', 'later'], ['Later', 'later', 1]]], rp: ['Online Reputation: we are strong at 4.6★, but 9 reviews wait for a reply. With a read-only connection I can also see replies on Instagram and Facebook.', [['Connect read-only', 'connect'], ['Not now', 'later', 1]]], lg: ['Lead Generation: phone and WhatsApp work, but there is no booking link. Counts of enquiries and our reply speed need a read-only connection.', [['Connect read-only', 'connect'], ['Not now', 'later', 1]]], aq: ['Customer Acquisition: this is probably where we leak. There is no way to book from our page.', null] };
function setPointing(b) {
  document.querySelectorAll('.pt[aria-pressed="true"]').forEach((x) => { if (!x.classList.contains('dim')) x.setAttribute('aria-pressed', 'false'); });
  if (!b) { pointing = null; $('pnt').hidden = true; $('dr').placeholder = noteSent ? 'Tell me what to look at, or ask me why' : 'Tell me about our business, in our own words…'; if (pzSel && tab === 'I' && indMode === 'puzzle' && !pzThink) { pzSel = null; renderAll(); } return; }
  if (!b.classList.contains('dim')) b.setAttribute('aria-pressed', 'true');
  pointing = b.dataset.label; $('pnt-t').textContent = pointing; $('pnt').hidden = false; if (b.classList.contains('pc')) $('dr').placeholder = 'Tell me what to add or change…'; $('dr').focus();
}
function onPoint(b) {
  if (b.classList.contains('dim')) { sel = b.dataset.id; renderAll(); setCtx(DIMS.find((d) => d.id === sel).name); const [t, c] = DIMCTX[sel]; addMe('Show me this one.', b.dataset.label); setTimeout(() => addAgent(t, c), 500); return; }
  const id = b.dataset.point;
  if (id.startsWith('f-')) { const f = F(id.slice(2));
    if (tab === 'I' && indMode === 'puzzle') { pzSel = f.id; pzLinkFrom = null; pzLinkTo = []; pzFound.delete(f.id); renderAll(); setPointing(b); setCtx(f.l.toLowerCase()); return; }
    setCtx(f.l.toLowerCase()); addMe(`Let us look at this one.`, b.dataset.label);
    const ask = f.st === 'asking' || f.st === 'check'; setTimeout(() => { if (ask) askNext(); else if (f.st === 'missing') addAgent(`We have not shared <b>${esc(f.l.toLowerCase())}</b> yet. It is optional. Tell me here, in our own words, and I will fill it in and show what it affects.`); else addAgent(`${esc(f.l)}: ${esc(f.v || 'not found yet')}. <span class="why">${esc(f.src)}. If it is wrong, tell me and I will correct it.</span>`); }, 500); return; }
  setPointing(b);
}
function bindPoints() { document.querySelectorAll('.ct').forEach((b) => { b.onclick = () => { ctab = b.dataset.ct; renderAll(); }; }); document.querySelectorAll('.pt').forEach((b) => { b.onclick = () => onPoint(b); }); const g = $('goal'); if (g) { g.oninput = (e) => { $('goal-v').textContent = e.target.value; }; g.onchange = (e) => { const t = +e.target.value, ge = goals.find((x) => x.kind === 'enq'); if (ge) { ge.target = t; ge.text = `${t} ${ge.unit} a month`; } goal = t; renderAll(); addMe(`I moved our goal to ${t}.`); setTimeout(() => { const f = PKG.map((p) => t / p.cap), k = f.findIndex((x) => x <= 1); addAgent(k < 0 ? `At ${t}, even Winner would be a stretch. I would suggest a goal we can reach in two steps.` : `At ${t}, <b>${PKG[k].n}</b> is the smallest package that fits.`); }, 500); }; } }
$('cmp').addEventListener('submit', (e) => { e.preventDefault(); send($('dr').value.trim()); });
$('dr').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.altKey && !e.shiftKey) { e.preventDefault(); send($('dr').value.trim()); } });
$('dr').addEventListener('input', onType);
$('pnt-x').addEventListener('click', () => setPointing(null));

/* ---- Scenarios ---- */
function resolveAll() { ['name', 'kind', 'where', 'who', 'ig'].forEach((k) => (F(k).st = 'confirmed')); setFact('google', 'confirmed', '4.6★ from 62 reviews'); feeAsked = true; }
function setScenario(s) {
  $('state').value = s; $('dr').value = ''; autosize(); tl.innerHTML = ''; setPointing(null);
  const ex = parse(EXAMPLE); ex.__raw = EXAMPLE;
  ctab = 'biz'; pzSel = null; pzFocus = null; pzDom = false; pzPrev = null; pzPrevCats = null; pzPrevDone = null; pzGiven = {}; pzThink = false; pzLinkFrom = null; pzLinkTo = []; pzFound = new Set(); pzLanding = null; pzAnswers = 0; noteSent = s !== 'S'; read = s !== 'S'; note = s === 'S' ? {} : ex; cats = makeCats(note, read); approved = false; goalsOk = false; profile = 'wait'; goals = []; goalAsked = false; feeAsked = false; skipped = new Set(); sel = 'fp'; goal = 100;
  if (s === 'IR' || s === 'G' || s === 'G2' || s === 'P') { resolveAll(); }
  if (s === 'G' || s === 'G2' || s === 'P') approved = true;
  if (s === 'G2' || s === 'P') { goals = parseGoals('100 enquiries a month and 20% more visits to our website'); }
  if (s === 'P') { goals.forEach((g) => (g.st = 'confirmed')); goalsOk = true; profile = 'B'; }
  tab = s === 'S' || s === 'I' || s === 'IR' ? 'I' : s === 'G' || s === 'G2' ? 'G' : 'O';
  $('dr').rows = s === 'S' ? 3 : 1; $('dr').placeholder = s === 'S' ? 'Tell me about our business, in our own words…' : 'Tell me what to look at, or ask me why';
  renderAll();
  if (s === 'S') { addAgent('Hello Dr Mehta! I am so excited to start this with you, and thank you for giving me the chance. I am confident that in our next 14 days I can show where we stand online and what would help us most. I will always say honestly where I am still learning, and I will never post, spend or act on our accounts during the trial.');
    addAgent('To begin, click the box on the left, or just write to me below in a few lines. Voice is fine too, in Marathi, Hindi or English.'); setCtx('our first hello'); }
  else if (s === 'I') { addAgent(`Thank you, Dr Mehta. I read our public pages, checked what we told you against them, and drafted our induction on the left: <b>${basicsDone()} of 5 basics</b> are confirmed so far.`); askNext(); }
  else if (s === 'IR') { addAgent('All 5 basics are confirmed, and what we told each other has been checked.'); askApproval(); }
  else if (s === 'G') { addAgent('Our induction is approved. Thank you!'); goalAsk(); }
  else if (s === 'G2') { addAgent('Thank you. I turned that into <b>2 goals</b> on the left, with how likely each looks and what each needs from us. Nothing is locked yet. The enquiries target is a stretch from where we are, so I would suggest reaching it in two steps. Shall we <b>confirm these goals</b>?', [['Yes, confirm', 'goal-y'], ['Let me change something', 'goal-n']]); setCtx('confirming our goals'); }
  else { addAgent('Here is our profile: our level is <b>patchy, 2 of 5</b>, and I am fairly sure. Our biggest leak is turning enquiries into bookings. For our goal of 100 enquiries a month I suggest <b>Winner</b>, and the reasons are on the left. Point at any rating and I will show what is behind it.'); setCtx('our profile'); }
  if (s === 'I') startReadTicks();
}
/* ---- Dock: splitter, close, launcher (as in the portal) ---- */
const bd = $('bd');
const setDock = (w) => { w = Math.max(300, Math.min(560, w)); bd.style.setProperty('--dock', w + 'px'); $('splitter').setAttribute('aria-valuenow', w); return w; };
let dockW = 380; setDock(dockW);
$('splitter').addEventListener('pointerdown', (e) => {
  e.preventDefault();
  const move = (ev) => { dockW = setDock(bd.getBoundingClientRect().right - ev.clientX); drawLinks(); };
  const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); };
  window.addEventListener('pointermove', move); window.addEventListener('pointerup', up);
});
$('splitter').addEventListener('keydown', (e) => {
  const k = { ArrowLeft: 16, ArrowRight: -16 }[e.key];
  if (k) dockW = setDock(dockW + k); else if (e.key === 'Home') dockW = setDock(300); else if (e.key === 'End') dockW = setDock(560); else return;
  e.preventDefault(); drawLinks();
});
$('splitter').addEventListener('dblclick', () => { dockW = setDock(380); drawLinks(); });
const toggleDock = (open) => { bd.classList.toggle('closed', !open); $('dock').hidden = !open; $('splitter').hidden = !open; $('launcher').hidden = open; setTimeout(drawLinks, 50); };
$('dock-close').addEventListener('click', () => toggleDock(false));
$('launcher').addEventListener('click', () => toggleDock(true));

/* ---- Prototype controls ---- */
$('state').addEventListener('change', (e) => setScenario(e.target.value));
$('reset').addEventListener('click', () => setScenario('S'));
$('theme').addEventListener('change', (e) => { document.documentElement.dataset.theme = e.target.value; });
$('motion').addEventListener('change', (e) => document.documentElement.classList.toggle('no-motion', !e.target.checked));
window.addEventListener('resize', drawLinks);
new ResizeObserver(drawLinks).observe($('view'));
setScenario('S');
