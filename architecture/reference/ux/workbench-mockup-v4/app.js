// Mock-up only: sample data, no network. Dates and sources are illustrative.
(() => {
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const $ = (id) => document.getElementById(id);
  const btn = (label, cls, onClick) => { const b = el('button', cls, label); b.type = 'button'; b.addEventListener('click', onClick); return b; };
  const clone = (o) => JSON.parse(JSON.stringify(o));

  // ---------- Reference data ----------
  const layers = [
    { id: 'FEST', label: 'Festivals', cls: 'c-fest', on: true },
    { id: 'LOCAL', label: 'Local', cls: 'c-local', on: true },
    { id: 'SEAS', label: 'Seasons', cls: 'c-seas', on: true },
    { id: 'SPORT', label: 'Sport', cls: 'c-sport', on: true },
    { id: 'ART', label: 'Art', cls: 'c-art', on: true },
    { id: 'REL', label: 'Religion', cls: 'c-rel', on: false, sensitive: true },
    { id: 'POL', label: 'Politics', cls: 'c-pol', on: false, sensitive: true }
  ];
  const layerById = (id) => layers.find((l) => l.id === id);
  const layerByLabel = (l) => layers.find((x) => x.label.toLowerCase() === String(l).trim().toLowerCase());

  const EVENTS = [
    { d: 1, to: 1, name: 'World AIDS Day', layer: 'LOCAL', trust: 'ok' },
    { d: 1, to: 31, name: 'Winter season', layer: 'SEAS', trust: 'calc' },
    { d: 11, to: 13, name: 'Pune music festival', layer: 'ART', trust: 'chk' },
    { d: 14, to: 14, name: 'Free check-up camp', layer: 'LOCAL', trust: 'mine' },
    { d: 15, to: 17, name: 'Domestic cricket matches', layer: 'SPORT', trust: 'chk' },
    { d: 20, to: 20, name: 'Clinic anniversary', layer: 'LOCAL', trust: 'mine' },
    { d: 21, to: 21, name: 'Winter solstice', layer: 'SEAS', trust: 'calc' },
    { d: 24, to: 24, name: 'Christmas Eve', layer: 'FEST', trust: 'ok' },
    { d: 25, to: 25, name: 'Christmas', layer: 'FEST', trust: 'ok' },
    { d: 31, to: 31, name: "New Year's Eve", layer: 'FEST', trust: 'ok' },
    { d: 21, to: 21, name: 'Gita Jayanti', layer: 'REL', trust: 'chk' }
  ];
  const srcWord = { ok: '2 sources', chk: '1 source', calc: 'computed', mine: 'mine' };
  const fmtEvent = (e) => `${e.d === e.to ? e.d : `${e.d}-${e.to}`} Dec | ${layerById(e.layer).label} | ${e.name} | ${srcWord[e.trust]}`;
  const eventsText = (list) => `# One event per line: date | layer | name | source\n${list.map(fmtEvent).join('\n')}`;
  const disp = (e) => (e.trust === 'mine' ? `★ ${e.name}` : e.name);
  const mark = (t) => (t === 'ok' ? '✓ ' : t === 'chk' ? '? ' : t === 'calc' ? '◐ ' : '');

  function parseEvents(text) {
    const out = [], errors = [], warns = [];
    text.split('\n').forEach((raw, i) => {
      const line = raw.trim();
      if (!line || line.startsWith('#')) return;
      const m = line.match(/^(\d{1,2})(?:\s*-\s*(\d{1,2}))?\s+Dec\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*$/i);
      if (!m) { errors.push(`Line ${i + 1} is not in the form “date | layer | name | source”.`); return; }
      const d = +m[1], to = m[2] ? +m[2] : d;
      const layer = layerByLabel(m[3]);
      const s = m[5].toLowerCase();
      const sm = s.match(/^(\d+)\s+sources?$/);
      const trust = sm ? (+sm[1] >= 2 ? 'ok' : 'chk') : s === 'computed' ? 'calc' : s === 'mine' ? 'mine' : null;
      if (d < 1 || to > 31 || to < d) errors.push(`Line ${i + 1}: the dates must be inside December.`);
      else if (!layer) errors.push(`Line ${i + 1}: “${m[3]}” is not one of the layers.`);
      else if (!trust) errors.push(`Line ${i + 1}: write the source as “2 sources”, “1 source”, “computed” or “mine”.`);
      else {
        out.push({ d, to, name: m[4].replace(/^★\s*/, ''), layer: layer.id, trust });
        if (trust === 'chk') warns.push(`${m[4]} has one source only. Please check the date.`);
        if (layer.sensitive) warns.push(`${m[4]} is on a sensitive layer. Posts on it always need your approval.`);
      }
    });
    return { events: out, errors, warns };
  }

  // ---------- State ----------
  const state = { mock: 'ready', stage: 2, menu: null, layOpen: false, selected: null, check: null, folded: false, expanded: {}, items: [], events: [], threads: { 1: [], 2: [], 3: [] }, lang: 0, today: 3, sugg: {} };
  const item = (id) => state.items.find((i) => i.id === id);
  const group = (g) => state.items.filter((i) => i.group === g);
  const frozen = (i) => i.status === 'frozen';
  const monthLabel = 'December 2026';

  const T = (title, body) => `Title: ${title}\n${body}`;
  function seed(mode) {
    const ready = mode === 'ready';
    state.mock = mode;
    state.stage = ready ? 2 : 1;
    state.events = clone(EVENTS);
    state.threads = { 1: [], 2: [], 3: [] };
    state.selected = null; state.check = null; state.menu = null;
    state.sugg = { 'week-2': { add: 'Thank everyone who came to the free camp on the 14th.', applied: false, gone: false } };
    layers.forEach((l) => { l.on = !l.sensitive; });
    const I = [];
    const add = (id, g, title, text, st, extra) => I.push({ id, group: g, title, text, status: st, ver: 1, ...extra });
    const P = (id, title, text, st) => add(id, 'profile', title, text, st);
    P('business', 'Business', 'Mehta Dental Care, a family dental clinic in Kothrud, Pune. Services: check-ups, cleaning, braces and whitening. Open 9 to 8, Monday to Saturday.', 'frozen');
    P('platforms', 'Platforms', 'Instagram and Facebook are connected. WhatsApp Business is not connected yet.', 'frozen');
    P('sources', 'Sources', 'Events come from government holiday lists, official league calendars, the weather department and local news. Never from gossip or unofficial sites.', ready ? 'frozen' : 'draft');
    P('audience', 'Audience', ready ? 'Families and young professionals within 6 km of the clinic. Parents of children aged 4 to 14. Main languages: Marathi and English.' : '', ready ? 'frozen' : 'draft');
    P('brand', 'Brand', 'Warm and friendly, never salesy. Colours: teal and white. No scare messages and no before-and-after photos.', ready ? 'frozen' : 'draft');
    P('maturity', 'Maturity report', 'Today: one post a month, no plan, no tracking. Opportunity: a steady three posts a week and a count of every enquiry.', ready ? 'frozen' : 'draft');
    add('events', 'events', 'Events', eventsText(EVENTS), 'frozen', { file: 'events.md' });
    add('month', 'themeM', 'December theme', T('Smile into the new year', "Winter is here and festive gatherings are coming. Parents and young professionals in Pune are planning celebrations, and many put dental care off until after. Show that a quick check-up before Christmas means a confident smile all season. Close with a New Year's resolution: one visit, every six months."), 'frozen', { file: 'theme-december.md' });
    const W = [
      ['Check-ups before the festive rush', 'Remind families that a quick check-up now saves a painful surprise later. Keep it calm and helpful.', 'frozen'],
      ['Free check-up camp week', 'Announce the free camp on the 14th, show how to book, and put a friendly face on the clinic.', 'frozen'],
      ['Winter-proof your teeth', 'Share simple winter care for sensitive teeth. Tips only, no offers.', 'draft'],
      ['Christmas smiles', 'Festive greetings and a last chance to book before the holidays.', 'draft'],
      ["A New Year's promise", 'One visit, every six months. Invite patients to book their first check-up of the year.', 'draft']
    ];
    W.forEach((w, i) => add(`week-${i}`, 'themeW', w[0], T(w[0], w[1]), w[2], { file: `theme-week-${i + 1}.md`, week: i }));
    const posts = [
      [2, 'Sensitive teeth in winter', 'Post', 'Cold air makes sensitive teeth ache. Sip warm water, use a soft brush, and book a quick check-up if it lasts.', 'frozen'],
      [4, '30-second brushing tip', 'Reel', 'Two minutes, twice a day, soft circles. Show the right way in 30 seconds.', 'frozen'],
      [7, 'Announce the free check-up camp', 'Post', 'Our free check-up camp is on 14 December. Bring the family. Limited slots, book on WhatsApp.', 'draft'],
      [9, 'Camp booking reminder', 'Post', 'Five days to our free check-up camp. A few slots are still open. Book yours today.', 'draft']
    ];
    posts.forEach((p, i) => add(`post-${i}`, 'post', p[1], `${p[2]} · Instagram and Facebook · ${p[0]} Dec, 10:00\n${p[3]}`, p[4], { file: `post-${p[0]}-dec.md`, day: p[0], kind: p[2] }));
    add('goals', 'goals', 'Goals', 'Month outcome: 40 new patients booked in December.\nMonth activity: three posts a week, every week.\nWeek 1: Reach 500 local parents.\nWeek 2: 20 camp bookings.\nWeek 3: Thank camp visitors and get 5 new bookings.\nWeek 4: 10 bookings before the holidays.\nWeek 5: Collect 5 patient reviews.', 'frozen', { file: 'goals.md' });
    add('res-0', 'result', 'Post of 2 Dec', 'Post of 2 Dec · evaluated\nReach 420 people, 6 saves, 2 enquiries.\nWhat I learned: winter tips work well, so I will do more of them.\nNext: a short reel on sensitive teeth.', 'report', { file: 'result-post-2-dec.md', readonly: true, done: true });
    [1, 2, 3].forEach((n) => add(`res-${n}`, 'result', `Post of ${posts[n][0]} Dec`, `Post of ${posts[n][0]} Dec · not published yet\nI evaluate a post two days after it goes out.`, 'report', { file: `result-post-${posts[n][0]}-dec.md`, readonly: true }));
    state.items = I;
  }

  // ---------- Derived ----------
  const goalLine = (key) => { const m = item('goals').text.match(new RegExp(`^${key}:\\s*(.+)$`, 'mi')); return m ? m[1].trim() : ''; };
  const weekGoal = (i) => { const m = item('goals').text.match(new RegExp(`^Week ${i + 1}:\\s*(.+)$`, 'mi')); return m ? m[1].trim() : '–'; };
  const titleOf = (it) => { const m = it.text.match(/^Title:\s*(.+)$/m); return m ? m[1].trim() : it.title; };
  const bodyOf = (it) => it.text.replace(/^Title:.*\n?/, '');
  const weekOfDay = (d) => Math.floor(d / 7);
  const visibleEvents = () => state.events.filter((e) => layerById(e.layer).on);
  const eventsOn = (d) => visibleEvents().filter((e) => d >= e.d && d <= e.to);
  const countF = (g) => [group(g).filter(frozen).length, group(g).length];
  const cnt = ([a, b]) => `${a} of ${b}`;
  const evaluated = () => cnt([group('result').filter((r) => r.done).length, group('result').length]);

  function weekStatus(i) {
    const th = item(`week-${i}`);
    const posts = group('post').filter((p) => weekOfDay(p.day) === i);
    if (!frozen(th)) return ['Theme to approve', 'sug'];
    if (!posts.length) return ['Posts to plan', 'soft'];
    if (posts.some((p) => !frozen(p))) return ['Posts to approve', 'sug'];
    if (group('result').some((r) => r.done && posts.some((p) => `Post of ${p.day} Dec` === r.title))) return ['Performance in', 'ok'];
    return ['Approved', 'ok'];
  }

  // ---------- Checks ----------
  const sentences = (t) => (t.match(/[^.!?]+[.!?]+/g) || []).length;
  function runCheck(it) {
    const r = { id: it.id, errors: [], warns: [], oks: [] };
    if (it.group === 'profile') {
      if (it.text.trim().length < 20) r.errors.push('Please tell me a little more. A sentence or two is enough.');
      else r.oks.push('Clear enough for me to use.');
    } else if (it.group === 'events') {
      const p = parseEvents(it.text);
      r.errors.push(...p.errors); r.warns.push(...p.warns);
      if (!p.errors.length) { r.oks.push(`${p.events.length} events read correctly.`); r.parsed = p.events; }
    } else if (it.group === 'themeM' || it.group === 'themeW') {
      if (!/^Title:\s*\S/m.test(it.text)) r.errors.push('Start with a line “Title: …”.');
      const n = sentences(bodyOf(it));
      if (n < 2) r.errors.push('Say a little more: two to five sentences.');
      else if (n > 5) r.warns.push('Long for a theme. Four or five sentences is easier to use.');
      else r.oks.push('Length is right.');
    } else if (it.group === 'post') {
      const body = it.text.split('\n').slice(1).join(' ');
      if (body.length > 280) r.errors.push(`Too long for Instagram and Facebook captions: ${body.length} of 280 characters.`);
      else r.oks.push(`${body.length} of 280 characters.`);
      if (/guarantee|100%|cure|painless/i.test(body)) r.errors.push('Do not promise results in health posts. Remove “guaranteed”, “100%”, “cure” and “painless”.');
      else r.oks.push('No risky promises.');
    } else if (it.group === 'goals') {
      if (!/\d/.test(goalLine('Month outcome'))) r.errors.push('The month outcome needs a number, for example “40 new patients”.');
      else r.oks.push('Month outcome has a number I can measure.');
      for (let i = 0; i < 5; i++) if (weekGoal(i) === '–') r.errors.push(`Week ${i + 1} has no goal line.`);
    }
    return r;
  }
  function applyParsed(it, r) {
    if (it.group === 'events' && r.parsed) state.events = r.parsed;
  }

  function freeze(it, silent) {
    const r = runCheck(it);
    state.check = r;
    if (r.errors.length) return false;
    applyParsed(it, r);
    it.status = 'frozen';
    if (!silent) say(`Approved and locked: ${it.title} (version ${it.ver}). I will use this version from now on.`);
    return true;
  }

  // ---------- Thread ----------
  function say(text, who) { state.threads[state.stage].push({ who: who || 'pro', text }); }
  const stageOrder = ['events', 'themeM', 'themeW', 'post', 'goals'];
  const nextDraft = () => {
    if (state.stage === 1) return group('profile').find((i) => !frozen(i));
    for (const g of stageOrder) { const f = group(g).find((i) => !frozen(i)); if (f) return f; }
    return null;
  };
  const why = { events: 'Dates must be right before I build on them.', themeM: 'The month theme steers everything else.', themeW: 'Each week needs one clear focus.', post: 'Posts go live only after your approval.', goals: 'Goals let me report real results.', profile: 'I only work from an approved profile.' };

  function brief() {
    const nx = nextDraft();
    const [a, b] = countF('themeW'), [pa, pb] = countF('post');
    const b1 = state.mock === 'ready'
      ? ['I need to know your clinic well enough to aim at results.', 'Six items, all approved (version 1). I only use approved versions.', 'Change anything any time. I keep working from version 1 until you approve the new one.']
      : ['I cannot aim at a result until I know your clinic.', `${countF('profile')[0]} of 6 items approved. Business and Platforms are done.`, `${nx ? nx.title : 'All items'} ${nx ? 'is next.' : 'approved.'} Until all six are approved I post nothing, and I remind you here every day.`];
    const g2 = goalLine('Month outcome') || 'Set a month goal.';
    const b2 = [g2, `Events ${frozen(item('events')) ? '✓' : 'to approve'} · weekly themes ${a} of ${b} · posts ${pa} of ${pb}`, nx ? `Next: ${nx.title}. ${why[nx.group]}` : 'Everything is approved. I will run the plan and report results.'];
    const b3 = ['0 of 40 patients booked so far. The first post went out on 2 Dec.', `Posts approved ${pa} of ${pb} · results in ${evaluated()}`, 'The 2 Dec post reached 420 people and brought 2 enquiries. Winter tips work, so I suggest more of them.'];
    const l = state.stage === 1 ? b1 : state.stage === 2 ? b2 : b3;
    const box = el('div', 'brief');
    [['Goal', l[0]], ['Plan', l[1]], ['Now', l[2]]].forEach(([k, v], i) => { const r = el('p', `bl${i === 2 ? ' now' : ''}`); r.append(el('b', '', k), document.createTextNode(v)); box.append(r); });
    const row = el('div', 'actions');
    if (state.stage === 3) row.append(btn('Open the result →', 'link next', () => openItem('res-0')));
    else if (state.stage === 1 && state.mock === 'ready') row.append(btn('Review the profile →', 'link next', () => openItem('business')));
    else if (nx && state.selected === nx.id && !frozen(nx)) row.append(btn('Check and approve this item →', 'link next', () => { if (!freeze(nx)) { openItem(nx.id, true); return; } state.check = null; render(); }));
    else if (nx) row.append(btn(`Open: ${nx.title} →`, 'link next', () => openItem(nx.id)));
    box.append(row);
    if (nx && state.stage !== 3 && state.stage !== 1) box.append(btn('Check and approve all my suggestions', 'link', approveAll));
    if (nx && state.stage === 1 && state.mock !== 'ready') box.append(btn('Check and approve what is ready', 'link', approveAll));
    return box;
  }

  function approveAll() {
    const g = state.stage === 1 ? ['profile'] : stageOrder;
    let n = 0, blocked = [];
    g.forEach((gr) => group(gr).forEach((it) => { if (!frozen(it)) { if (freeze(it, true)) n += 1; else blocked.push(it.title); } }));
    say(n ? `Approved and locked ${n} item${n > 1 ? 's' : ''}.${blocked.length ? ` I stopped on ${blocked.join(', ')}: please fix and approve.` : ''}` : `Nothing could be approved. Please fix ${blocked.join(', ')}.`);
    if (blocked.length) {
      const first = state.items.find((i) => !frozen(i) && blocked.includes(i.title));
      state.check = runCheck(first);
      openItem(first.id, true);
    } else { state.check = null; render(); }
  }

  // ---------- Pull-downs ----------
  const pulls = {
    profile: { label: 'Your business', sum: () => `${cnt(countF('profile'))} approved`, groups: ['profile'] },
    events: { label: 'Events', sum: () => (frozen(item('events')) ? '✓ approved' : 'draft'), groups: ['events'], tools: 'events' },
    themes: { label: 'Themes', sum: () => `${cnt(countF('themeW'))} approved`, groups: ['themeM', 'themeW'], tools: 'themes' },
    posts: { label: 'Posts', sum: () => `${cnt(countF('post'))} approved`, groups: ['post'], tools: 'posts' },
    goals: { label: 'Goals', sum: () => (frozen(item('goals')) ? '✓ approved' : 'draft'), groups: ['goals'] },
    perf: { label: 'Performance', sum: () => `${evaluated()} evaluated`, groups: ['result'] },
    status: { label: 'Status', sum: () => '', groups: [], status: true }
  };
  const stagePulls = { 1: ['profile'], 2: ['events', 'themes', 'posts', 'goals', 'status'], 3: ['posts', 'perf', 'status'] };

  function chipFor(it) {
    if (it.status === 'report') return it.done ? el('span', 'st ok', 'Evaluated') : el('span', 'st soft', 'Waiting');
    return frozen(it) ? el('span', 'st ok', `✓ v${it.ver}`) : el('span', 'st sug', 'Draft');
  }

  function toolsFor(kind, body) {
    const row = el('div', 'tools');
    if (kind === 'events') {
      row.append(btn('+ Add my event', 'tool', () => { state.addOpen = !state.addOpen; render(); }));
      const lay = el('details', 'lay');
      lay.open = state.layOpen;
      lay.addEventListener('toggle', () => { state.layOpen = lay.open; });
      lay.append(el('summary', '', `What to include (${layers.filter((l) => l.on).length} of 7)`));
      const list = el('div', 'laylist');
      layers.forEach((l) => {
        const lab = el('label');
        const inp = el('input'); inp.type = 'checkbox'; inp.checked = l.on;
        inp.addEventListener('change', () => { l.on = inp.checked; render(); });
        lab.append(inp, el('span', `chip ${l.cls}`, l.label));
        if (l.sensitive) lab.append(el('small', '', 'needs approval'));
        list.append(lab);
      });
      lay.append(list);
      body.append(row, lay);
      if (state.addOpen) {
        const f = el('form', 'addform');
        const n = el('input'); n.placeholder = 'Event name'; n.required = true; n.setAttribute('aria-label', 'Event name');
        const d = el('input'); d.type = 'number'; d.min = 1; d.max = 31; d.placeholder = 'Day'; d.required = true; d.setAttribute('aria-label', 'Day of December');
        const go = el('button', 'btn ghost sm', 'Add'); go.type = 'submit';
        f.append(n, d, go);
        f.addEventListener('submit', (e) => { e.preventDefault(); addEvent(n.value.trim(), +d.value); state.addOpen = false; });
        body.append(f);
      }
      return;
    }
    if (kind === 'themes') row.append(btn('Suggest another month theme', 'tool', () => {
      const m = item('month');
      const alt = [T('Warm hands, healthy smiles', 'Cold weather brings sensitive teeth and skipped appointments. Lead with the free check-up camp as proof you are the friendly local clinic. Finish the month by thanking patients on your anniversary.'), T('Five years, one thank you', 'Your clinic anniversary is the heart of the month. Tell the story of five years of Pune smiles and turn the festive season into a reason to visit. Keep it warm and personal.')];
      m.text = alt[(alt.indexOf(m.text) + 1) % alt.length] || alt[0];
      m.title = 'December theme'; m.status = 'draft'; m.ver += 1;
      say('Here is another month theme. It is a draft until you approve it.');
      openItem('month');
    }));
    if (kind === 'posts') row.append(btn('Check and approve all posts', 'tool', () => { const before = group('post').filter((p) => !frozen(p)).length; group('post').forEach((p) => freeze(p, true)); say(`Approved ${before - group('post').filter((p) => !frozen(p)).length} of ${before} posts.`); state.check = null; render(); }));
    body.append(row);
  }

  function statusBody(body) {
    [['Events', frozen(item('events')) ? 'approved' : 'draft'], ['Themes', `${cnt(countF('themeW'))} approved`], ['Posts', `${cnt(countF('post'))} approved`], ['Performance', `${evaluated()} evaluated`], ['Profile', `${cnt(countF('profile'))} approved`]].forEach(([k, v]) => { const r = el('p', 'srow'); r.append(el('span', '', k), el('b', '', v)); body.append(r); });
  }

  const shortSum = { profile: () => cnt(countF('profile')), events: () => (frozen(item('events')) ? '✓' : 'draft'), themes: () => `${countF('themeW')[0]}/${countF('themeW')[1]}`, posts: () => `${countF('post')[0]}/${countF('post')[1]}`, goals: () => (frozen(item('goals')) ? '✓' : 'draft'), perf: () => `${group('result').filter((r) => r.done).length}/${group('result').length}`, status: () => '' };

  function sectionBody(key) {
    const p = pulls[key];
    const body = el('div', 'pbody');
    if (p.status) statusBody(body);
    p.groups.forEach((g) => group(g).forEach((it) => {
      const row = el('button', `pitem${state.selected === it.id ? ' on' : ''}`);
      row.type = 'button';
      row.append(el('span', 'pn', g === 'themeW' ? `Week ${it.week + 1} · ${titleOf(it)}` : g === 'themeM' ? `Month · ${titleOf(it)}` : g === 'events' ? 'events.md' : it.title), chipFor(it));
      row.addEventListener('click', () => openItem(it.id));
      body.append(row);
    }));
    if (p.tools) toolsFor(p.tools, body);
    return body;
  }

  // The row above the text box: a menu icon and one label per section. A label opens its section upward.
  function renderPulls() {
    const row = $('menurow');
    const pop = $('popup');
    row.replaceChildren();
    pop.replaceChildren();
    const keys = stagePulls[state.stage];
    if (state.menu && state.menu !== 'all' && !keys.includes(state.menu)) state.menu = null;
    const menu = el('button', `mbtn mic-menu${state.menu === 'all' ? ' on' : ''}`, '☰');
    menu.type = 'button'; menu.setAttribute('aria-label', 'All sections'); menu.setAttribute('aria-expanded', String(state.menu === 'all'));
    menu.addEventListener('click', () => { state.menu = state.menu === 'all' ? null : 'all'; renderPulls(); });
    row.append(menu);
    keys.forEach((key) => {
      const b = el('button', `mbtn mlab${state.menu === key ? ' on' : ''}`);
      b.type = 'button'; b.setAttribute('aria-expanded', String(state.menu === key));
      b.append(el('span', '', pulls[key].label));
      const s = shortSum[key]();
      if (s) b.append(el('small', '', s));
      b.addEventListener('click', () => { state.menu = state.menu === key ? null : key; renderPulls(); });
      row.append(b);
    });
    pop.hidden = !state.menu;
    if (!state.menu) return;
    (state.menu === 'all' ? keys : [state.menu]).forEach((key) => {
      if (state.menu === 'all') pop.append(el('p', 'ptitle', `${pulls[key].label}${shortSum[key]() ? ` · ${shortSum[key]()}` : ''}`));
      pop.append(sectionBody(key));
    });
  }

  // ---------- Editor ----------
  function openItem(id, keepCheck) {
    const it = item(id);
    state.selected = id;
    if (!keepCheck) state.check = null;
    const want = it.group === 'profile' ? 1 : it.group === 'result' ? 3 : 2;
    if (state.stage === 1 && want === 2) { /* stay in profile only when profile item */ }
    if (state.stage !== want && !(want === 2 && state.stage === 3 && (it.group === 'post'))) state.stage = want;
    const key = { profile: 'profile', events: 'events', themeM: 'themes', themeW: 'themes', post: 'posts', goals: 'goals', result: 'perf' }[it.group];
    state.menu = null;
    if (it.group === 'post' || it.group === 'themeW') { const w = it.group === 'post' ? weekOfDay(it.day) : it.week; state.expanded = { [w]: true }; }
    render();
    revealRow();
    if (window.matchMedia('(max-width: 900px)').matches) $('editor').scrollIntoView({ block: 'start' });
  }

  function revealRow() {
    const row = $('plan').querySelector('.link.on, .wtog[aria-expanded="true"]');
    if (row) row.scrollIntoView({ block: 'nearest' });
  }

  // The agent's recommended next item is open when the page loads, so the editor is never empty.
  function openRecommended() {
    const nx = nextDraft();
    state.selected = nx ? nx.id : null;
    state.expanded = {};
  }

  function renderEditor() {
    const box = $('editor');
    box.replaceChildren();
    const it = state.selected && item(state.selected);
    $('main').classList.toggle('noitem', !it);
    if (!it) {
      box.classList.add('empty');
      box.append(el('p', 'hint', 'Pick an item from the table or from the menu above the text box. It opens here as plain text.'));
      return;
    }
    box.classList.remove('empty');
    const head = el('header', 'ehead');
    head.append(el('strong', 'fname', it.file || `${it.title.toLowerCase().replace(/\s+/g, '-')}.md`));
    head.append(it.status === 'report' ? el('span', 'st soft', it.done ? 'Evaluated · read only' : 'Waiting') : frozen(it) ? el('span', 'st ok', `🔒 Locked · version ${it.ver}`) : el('span', 'st sug', `Draft · version ${it.ver}`));
    const act = el('div', 'eact');
    if (!it.readonly) {
      if (frozen(it)) act.append(btn('Edit as new version', 'btn ghost sm', () => { it.status = 'draft'; it.ver += 1; say(`Started version ${it.ver} of ${it.title}. I keep using version ${it.ver - 1} until you approve it.`); state.check = null; render(); }));
      else {
        act.append(btn('Check', 'btn ghost sm', () => { state.check = runCheck(it); renderEditorCheck(); }));
        act.append(btn('Approve & lock', 'btn ghost sm strong', () => { freeze(it); render(); }));
      }
    }
    head.append(act);
    box.append(head);
    if (it.group === 'events') box.append(el('p', 'hint', 'Edit the lines, then press Check. The calendar updates when the lines pass. ? means one source only, ★ means yours.'));
    const ta = el('textarea', 'etext');
    ta.value = it.text;
    ta.readOnly = !!it.readonly || frozen(it);
    ta.rows = Math.min(14, Math.max(5, it.text.split('\n').length + 1));
    ta.setAttribute('aria-label', `Edit ${it.file || it.title}`);
    ta.addEventListener('input', () => { it.text = ta.value; state.check = null; renderEditorCheck(); });
    box.append(ta);
    const s = state.sugg[it.id];
    if (s && !s.gone && !frozen(it)) {
      const card = el('div', 'sugg');
      card.append(el('b', '', 'Agent suggestion'), el('p', '', `Add: “${s.add}”`));
      const r = el('div', 'actions');
      r.append(btn('Accept', 'btn ghost sm', () => { it.text = `${it.text.trim()} ${s.add}`; s.gone = true; render(); }), btn('Reject', 'btn ghost sm', () => { s.gone = true; render(); }));
      card.append(r);
      box.append(card);
    }
    const res = el('div', 'checkres');
    res.id = 'checkres';
    box.append(res);
    renderEditorCheck();
  }

  function renderEditorCheck() {
    const res = $('checkres');
    if (!res) return;
    res.replaceChildren();
    const c = state.check;
    if (!c || c.id !== state.selected) return;
    c.errors.forEach((m) => res.append(el('p', 'ck bad', `✕ ${m}`)));
    c.warns.forEach((m) => res.append(el('p', 'ck warn', `! ${m}`)));
    c.oks.forEach((m) => res.append(el('p', 'ck ok', `✓ ${m}`)));
    if (!c.errors.length) res.append(el('p', 'ck next', frozen(item(c.id)) ? 'Locked. I use this version.' : 'Passed. Press “Approve & lock” to freeze this version.'));
  }

  // ---------- Left: status and plan ----------
  function renderStatus() {
    const box = $('status');
    box.replaceChildren();
    const rows = state.mock === 'ready' || state.stage !== 1
      ? [['Events', frozen(item('events')) ? 'approved' : 'draft', 'events'], ['Themes', `${cnt(countF('themeW'))} approved`, 'themes'], ['Posts', `${cnt(countF('post'))} approved`, 'posts'], ['Performance', `${evaluated()} evaluated`, 'perf']]
      : [];
    if (state.mock !== 'ready') {
      const grid = el('div', 'prof2');
      group('profile').forEach((i) => { const b = el('button', `srow pbtn${state.selected === i.id ? ' on' : ''}`); b.type = 'button'; b.append(el('span', '', i.title), chipFor(i)); b.addEventListener('click', () => openItem(i.id)); grid.append(b); });
      box.append(el('h2', 'h', 'Your business profile'), grid);
      return;
    }
    const ul = el('div', 'scores');
    rows.forEach(([k, v, key]) => {
      const b = el('button', 'score');
      b.type = 'button';
      b.append(el('span', 'k', k), el('b', '', v));
      b.addEventListener('click', () => { state.stage = key === 'perf' ? 3 : 2; state.menu = key; render(); });
      ul.append(b);
    });
    box.append(ul);
  }

  function renderPlan() {
    const box = $('plan');
    box.replaceChildren();
    if (state.mock !== 'ready') {
      const c = el('div', 'locked');
      c.append(el('p', '', 'Your plan appears when all six items are approved. Until then I post nothing, and I remind you here every day.'));
      box.append(c);
      return;
    }
    const t = el('div', 'ptable');
    const head = el('div', 'prow phead');
    ['Month', 'Events', 'Theme', 'Goal', 'Status'].forEach((h) => head.append(el('div', 'pc', h)));
    t.append(head);
    const names = (from, to) => { const l = visibleEvents().filter((e) => e.to - e.d < 10 && e.d >= from && e.d <= to); return l.length ? l.slice(0, 2).map(disp).join(', ') + (l.length > 2 ? ` +${l.length - 2}` : '') : '–'; };
    const m = el('div', 'prow month');
    m.append(el('div', 'pc', 'Dec-26'), btnCell(names(1, 31) === '–' ? '–' : names(1, 31), 'events'), btnCell(titleOf(item('month')), 'month'), btnCell(goalLine('Month outcome').replace(/ booked.*/, '') || '–', 'goals'), el('div', 'pc', group('post').every(frozen) && group('themeW').every(frozen) ? 'Ready to run' : 'Planning'));
    t.append(m);
    for (let w = 0; w < 5; w++) {
      const from = Math.max(1, w * 7), to = Math.min(31, w * 7 + 6);
      const [st, cls] = weekStatus(w);
      const row = el('div', 'prow week');
      const tog = btn(`${state.expanded[w] ? '▾' : '▸'} Week ${w + 1}`, 'pc wtog', () => { const open = !state.expanded[w]; state.expanded = open ? { [w]: true } : {}; render(); if (open) revealRow(); });
      tog.setAttribute('aria-expanded', String(!!state.expanded[w]));
      const stc = el('div', 'pc'); stc.append(el('span', `st ${cls}`, st));
      row.append(tog, btnCell(names(from, to), 'events'), btnCell(titleOf(item(`week-${w}`)), `week-${w}`), btnCell(weekGoal(w), 'goals'), stc);
      t.append(row);
      if (state.expanded[w]) t.append(dayStrip(w));
    }
    box.append(t);
  }
  function btnCell(text, id) { const b = el('button', `pc link${state.selected === id ? ' on' : ''}`, text); b.type = 'button'; b.title = text; b.addEventListener('click', () => openItem(id)); return b; }

  function dayStrip(w) {
    const strip = el('div', 'strip');
    const names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    for (let k = 0; k < 7; k++) {
      const d = w * 7 + k; // 0 = 30 Nov
      const dayNum = d === 0 ? 30 : d <= 31 ? d : d - 31;
      const out = d === 0 || d > 31;
      const cell = el('div', `sday${out ? ' out' : ''}${d === state.today ? ' today' : ''}`);
      cell.append(el('div', 'sdn', `${names[k]} ${dayNum}`));
      if (!out) {
        eventsOn(d).forEach((e) => {
          const long = e.to > e.d;
          const first = d === e.d || k === 0;
          const chip = el('button', `ev ${layerById(e.layer).cls}${e.trust === 'chk' ? ' chk' : ''}${long && !first ? ' cont' : ''}`, long && !first ? '' : `${mark(e.trust)}${disp(e)}`);
          chip.type = 'button'; chip.title = `${disp(e)} · ${srcWord[e.trust]}`; chip.setAttribute('aria-label', `${disp(e)}, open events`);
          chip.addEventListener('click', () => openItem('events'));
          cell.append(chip);
        });
        group('post').filter((p) => p.day === d).forEach((p) => {
          const b = el('button', `post ${frozen(p) ? 'ok' : 'draft'}`);
          b.type = 'button'; b.append(el('i'), document.createTextNode(`${p.kind}: ${p.title}`));
          b.addEventListener('click', () => openItem(p.id));
          cell.append(b);
        });
      }
      strip.append(cell);
    }
    return strip;
  }

  // ---------- Right: rail, header, thread ----------
  function renderRail() {
    const nav = $('rail');
    nav.replaceChildren();
    const fold = btn(state.folded ? '▶' : '◀', 'rbtn fold', () => { state.folded = !state.folded; render(); });
    fold.setAttribute('aria-label', state.folded ? 'Open the panel' : 'Fold the panel away');
    fold.setAttribute('aria-expanded', String(!state.folded));
    nav.append(fold);
    [[1, 'Know', 'Get to know my business'], [2, 'Goals', 'Set my goals'], [3, 'Run', 'Run and improve']].forEach(([n, short, full]) => {
      const locked = state.mock !== 'ready' && n > 1;
      const b = el('button', `rbtn stg${state.stage === n ? ' on' : ''}${state.mock === 'ready' || n === 1 ? '' : ' lock'}`);
      b.type = 'button';
      b.append(el('span', 'num', String(n)), el('span', 'lab', short));
      b.setAttribute('aria-label', locked ? `${full} (opens when your profile is approved)` : full);
      b.title = locked ? 'Opens when your profile is approved' : full;
      b.setAttribute('aria-current', String(state.stage === n));
      if (locked) b.setAttribute('aria-disabled', 'true');
      b.addEventListener('click', () => {
        if (locked) { state.stage = 1; say('Stages 2 and 3 open when your profile is approved.'); render(); return; }
        state.stage = n; state.folded = false; state.menu = null; render();
      });
      nav.append(b);
    });
  }

  function renderThread() {
    const box = $('thread');
    box.replaceChildren();
    box.append(brief());
    state.threads[state.stage].forEach((m) => box.append(el('p', `b ${m.who}`, m.text)));
    box.scrollTop = box.scrollHeight;
  }

  function render() {
    $('app').classList.toggle('folded', state.folded);
    $('stage-title').textContent = { 1: 'Get to know my business', 2: 'Set my goals', 3: 'Run and improve' }[state.stage];
    renderRail(); renderStatus(); renderPlan(); renderEditor(); renderThread(); renderPulls();
  }

  // ---------- Events from chat and tools ----------
  function addEvent(name, day, fromChat) {
    if (!name || !(day >= 1 && day <= 31)) return;
    if (state.mock !== 'ready') { say('I can add events once your business profile is approved.'); render(); return; }
    state.events.push({ d: day, to: day, name, layer: 'LOCAL', trust: 'mine' });
    const ev = item('events');
    ev.text = eventsText(state.events);
    if (frozen(ev)) { ev.status = 'draft'; ev.ver += 1; }
    state.stage = 2;
    say(`Added “${name}” on ${day} Dec as ★ Mine. I will use it in your themes once you approve events.md.`);
    openItem('events');
    void fromChat;
  }

  // ---------- Compose, voice ----------
  const langs = [['EN', 'English', 'Add a school dental talk on the 18th'], ['हि', 'हिन्दी', '18 तारीख को स्कूल में दाँतों की बातचीत जोड़ें'], ['मरा', 'मराठी', '१८ तारखेला शाळेत दातांविषयी चर्चा जोडा']];
  const devToAscii = (s) => s.replace(/[०-९]/g, (c) => String('०१२३४५६७८९'.indexOf(c)));
  function handleMessage(text) {
    state.threads[state.stage].push({ who: 'you', text });
    const t = devToAscii(text);
    const m = t.match(/add\s+(?:an?\s+)?(.+?)\s+on\s+(?:the\s+)?(\d{1,2})/i) || t.match(/(\d{1,2})/);
    const addIntent = /add|जोड/i.test(t) && m;
    if (addIntent) {
      const day = +(m[2] || m[1]);
      const name = /स्कूल|शाळ/.test(text) ? 'School dental talk' : m[2] ? m[1].replace(/^./, (c) => c.toUpperCase()) : 'New event';
      addEvent(name, day, true);
    } else { say('Noted. I will work on that and show you the change here.'); render(); }
  }
  $('compose').addEventListener('submit', (e) => { e.preventDefault(); const v = $('msg').value.trim(); if (!v) return; $('msg').value = ''; $('msg').rows = 1; handleMessage(v); });
  $('msg').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.altKey) {
      e.preventDefault();
      const t = e.target; const s = t.selectionStart;
      t.value = `${t.value.slice(0, s)}\n${t.value.slice(t.selectionEnd)}`; t.selectionStart = t.selectionEnd = s + 1;
      t.rows = Math.min(5, t.value.split('\n').length);
    } else if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('compose').requestSubmit(); }
  });
  $('msg').addEventListener('input', (e) => { e.target.rows = Math.min(5, e.target.value.split('\n').length); });
  $('lang').addEventListener('click', () => { state.lang = (state.lang + 1) % 3; $('lang').textContent = langs[state.lang][0]; $('lang').title = `Voice language: ${langs[state.lang][1]}`; });
  $('mic').addEventListener('click', () => {
    const b = $('mic');
    b.setAttribute('aria-pressed', 'true'); b.classList.add('rec');
    $('msg').placeholder = `Listening in ${langs[state.lang][1]}…`;
    setTimeout(() => { b.setAttribute('aria-pressed', 'false'); b.classList.remove('rec'); $('msg').placeholder = 'Ask or tell me…'; $('msg').value = langs[state.lang][2]; $('msg').focus(); }, 1100);
  });

  // Splitter between the table and the editor
  (() => {
    const main = $('main'), plan = $('plan'), split = $('split');
    const set = (px) => main.style.setProperty('--plan-max', `${Math.max(120, Math.min(main.clientHeight - 200, px))}px`);
    split.addEventListener('pointerdown', (e) => {
      split.setPointerCapture(e.pointerId);
      const top = plan.getBoundingClientRect().top;
      const move = (ev) => set(ev.clientY - top);
      const up = () => { split.removeEventListener('pointermove', move); split.removeEventListener('pointerup', up); };
      split.addEventListener('pointermove', move); split.addEventListener('pointerup', up);
    });
    split.addEventListener('dblclick', () => main.style.removeProperty('--plan-max'));
    split.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
      e.preventDefault();
      set(plan.getBoundingClientRect().height + (e.key === 'ArrowDown' ? 30 : -30));
    });
  })();

  // Width of the conversation panel, saved for the next visit
  (() => {
    const app = $('app'), side = $('side'), v = $('vsplit');
    const KEY = 'waooaw-mock-panel-width';
    const RAIL = 64;
    const clamp = (px) => Math.round(Math.max(320, Math.min(window.innerWidth * 0.45, px)));
    const set = (px, save) => { const w = clamp(px); app.style.setProperty('--pane-w', `${w}px`); if (save) { try { localStorage.setItem(KEY, String(w)); } catch (e) { /* storage may be blocked */ } } };
    const saved = (() => { try { return +localStorage.getItem(KEY); } catch (e) { return 0; } })();
    if (saved) set(saved);
    const width = () => side.getBoundingClientRect().width - RAIL;
    v.addEventListener('pointerdown', (e) => {
      v.setPointerCapture(e.pointerId);
      const right = side.getBoundingClientRect().right;
      const move = (ev) => set(right - ev.clientX - RAIL);
      const up = () => { v.removeEventListener('pointermove', move); v.removeEventListener('pointerup', up); set(width(), true); };
      v.addEventListener('pointermove', move); v.addEventListener('pointerup', up);
    });
    v.addEventListener('dblclick', () => { app.style.removeProperty('--pane-w'); try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ } });
    v.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      e.preventDefault();
      set(width() + (e.key === 'ArrowLeft' ? 30 : -30), true);
    });
  })();

  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && state.menu) { state.menu = null; renderPulls(); } });
  document.addEventListener('click', (e) => { if (state.menu && !e.target.closest('#compose') && e.target.isConnected) { state.menu = null; renderPulls(); } });
  document.querySelectorAll('[data-state]').forEach((b) => b.addEventListener('click', () => {
    document.querySelectorAll('[data-state]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    seed(b.dataset.state); openRecommended(); render(); revealRow();
  }));
  document.querySelector('.stop').addEventListener('click', (e) => { e.currentTarget.setAttribute('aria-checked', String(e.currentTarget.getAttribute('aria-checked') !== 'true')); });

  seed('ready'); openRecommended();
  render();
  revealRow();
})();
