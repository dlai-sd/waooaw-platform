/* WAOOAW agent workbench - wireframe behaviour. Sample data only; nothing is saved or sent anywhere. */
(function () {
  'use strict';

  const SVGNS = 'http://www.w3.org/2000/svg';
  const ICONS = {
    home: '<path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-5h4v5"/>',
    store: '<path d="M4 9l1-5h14l1 5"/><path d="M4 9v11h16V9"/><path d="M9 20v-6h6v6"/>',
    bell: '<path d="M6 16V11a6 6 0 0112 0v5l2 2H4z"/><path d="M10 20a2 2 0 004 0"/>',
    gear: '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1"/>',
    sliders: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
    building: '<path d="M5 4h14v16H5z"/><path d="M9 8h2M13 8h2M9 12h2M13 12h2M10 20v-4h4v4"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    chart: '<path d="M4 20V4"/><path d="M4 20h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    check: '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 9.5"/>',
    x: '<path d="M6 6l12 12M18 6L6 18"/>',
    link: '<path d="M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1"/>',
    lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    tag: '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.3"/>',
    doc: '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h7M9 17h7"/>',
    arrowL: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    arrowR: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
    panelL: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
    chat: '<path d="M4 5h16v11H9l-5 4z"/>',
    play: '<rect x="3" y="6" width="18" height="12" rx="4"/><path d="M10 9.5v5l4.5-2.5z"/>',
    camera: '<rect x="4" y="4" width="16" height="16" rx="5"/><circle cx="12" cy="12" r="3.6"/><circle cx="16.8" cy="7.2" r="0.8"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    calendar: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    film: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14M17 5v14M3 9h4M3 15h4M17 9h4M17 15h4"/>',
    send: '<path d="M21 3L10 14"/><path d="M21 3l-7 18-4-7-7-4z"/>',
    coin: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.6c0-1 1-1.7 2.5-1.7s2.5.7 2.5 1.7-1 1.6-2.5 1.9-2.5.9-2.5 1.9 1 1.8 2.5 1.8 2.5-.8 2.5-1.8M12 6v1.8M12 16.2V18"/>',
    power: '<path d="M12 3v8"/><path d="M6.6 6.8a8 8 0 1010.8 0"/>',
    phone: '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    laptop: '<rect x="4" y="5" width="16" height="11" rx="2"/><path d="M2 19h20"/>',
    edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
  };

  const $ = (selector, root) => (root || document).querySelector(selector);

  function append(el, kids) {
    for (const kid of kids) {
      if (Array.isArray(kid)) append(el, kid);
      else if (kid !== null && kid !== undefined && kid !== false) el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
    }
  }
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === 'class') el.className = value;
      else if (key.startsWith('on')) el.addEventListener(key.slice(2), value);
      else if (value === true) el.setAttribute(key, '');
      else el.setAttribute(key, String(value));
    }
    append(el, kids);
    return el;
  }
  function ico(name, cls) {
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('class', 'icon' + (cls ? ' ' + cls : ''));
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.innerHTML = ICONS[name] || '';
    return svg;
  }
  function chip(kind, icon, text) {
    return h('span', { class: 'chip s-' + kind }, ico(icon), text);
  }
  function ring(pct, label, size) {
    const wrap = h('div', { class: 'wb-ring', style: '--s:' + (size || 84) + 'px', role: 'img', 'aria-label': label });
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('viewBox', '0 0 36 36');
    svg.innerHTML =
      '<circle class="t" cx="18" cy="18" r="15.9155"/><circle class="b" cx="18" cy="18" r="15.9155" pathLength="100" style="stroke-dashoffset:' +
      (100 - Math.max(0, Math.min(100, pct))) +
      '"/>';
    wrap.append(svg, h('b', null, Math.round(pct) + '%'));
    return wrap;
  }

  /* ---------------- Data ---------------- */
  const TABS = [
    { id: 'basics', label: 'Basics' },
    { id: 'market', label: 'Market' },
    { id: 'money', label: 'Money' },
    { id: 'online', label: 'Online' },
    { id: 'accounts', label: 'Connect accounts' },
    { id: 'review', label: 'Review' },
  ];
  const FIELDS = [
    { id: 'identity', tab: 'basics', label: 'Business identity', req: true, type: 'text', value: 'Sample Studio, bridal makeup and styling', help: 'The name customers know you by, and what you do in one line.', ask: 'What name do customers know your business by, and what do you do in one line?' },
    { id: 'location', tab: 'basics', label: 'Primary location', req: true, type: 'text', value: 'Pune, Maharashtra', help: 'Where most of your customers find you.', ask: 'Where is your business based, and where do most customers find you?' },
    { id: 'domain', tab: 'basics', label: 'Domain and specialization', req: true, type: 'area', value: '', draft: 'Beauty services, specialising in bridal and event makeup.', help: 'Your field and what you are known for.', ask: 'What field are you in, and what are you best known for?' },
    { id: 'outcomes', tab: 'basics', label: 'Business outcomes', req: true, type: 'text', value: '500 visits to the website each month', help: 'What success looks like, in numbers where you can.', ask: 'What would success look like for your business in numbers?' },
    { id: 'aspiration', tab: 'basics', label: 'Three-month aspiration', req: true, type: 'area', value: '', draft: 'Build a steady online presence and reach 15 bookings a month.', help: 'Where you want the business to be in three months.', ask: 'Where do you want the business to be in three months?' },
    { id: 'mode', tab: 'basics', label: 'Account mode', req: true, type: 'select', options: ['Online', 'Offline', 'Both'], value: 'Online', help: 'Whether customers reach you online, in person, or both.', ask: 'Do customers reach you online, in person, or both?' },
    { id: 'customers', tab: 'market', label: 'Prospective customers', req: true, type: 'area', value: 'Women aged 20 to 40 in Pune, mostly planning a wedding.', help: 'Who you want to reach, and where they are.', ask: 'Who are your prospective customers, and where are they?' },
    { id: 'competition', tab: 'market', label: 'Competition', req: true, type: 'area', value: '', draft: 'Many independent studios in Pune, most competing on price and photo portfolios.', help: 'Who else serves your customers and how.', ask: 'Who else serves your customers, and how do you compare?' },
    { id: 'offering', tab: 'market', label: 'Offering and pricing', req: true, type: 'area', value: 'Bridal packages from 3,000 and event makeup.', help: 'What you sell and what it costs.', ask: 'What do you offer, and what does it cost?' },
    { id: 'legal', tab: 'money', label: 'Legal form, PAN and compliance', req: true, type: 'area', value: '', draft: 'Sole proprietorship. PAN held. GST not registered.', help: 'How the business is registered.', ask: 'How is your business registered, and do you hold a PAN?' },
    { id: 'financials', tab: 'money', label: 'Financials', req: true, type: 'text', value: '', draft: 'Monthly earnings of 5,000 to 10,000.', help: 'A rough monthly figure is enough.', ask: 'Roughly what does the business earn in a month?' },
    { id: 'adbudget', tab: 'money', label: 'Advertising budget', req: false, type: 'text', value: '', help: 'Optional. I never spend without your approval.', ask: 'Do you have a monthly advertising budget in mind?' },
    { id: 'website', tab: 'online', label: 'Website', req: false, type: 'text', value: '', help: 'Optional. Leave blank if you do not have one.', ask: 'Do you have a website? Paste the address.' },
    { id: 'frequency', tab: 'online', label: 'Posting frequency', req: false, type: 'select', options: ['Not decided', '1 to 2 times a week', '3 to 4 times a week', 'Daily'], value: '', help: 'Optional. How often you want to post.', ask: 'How often would you like to post?' },
  ];
  const SKILLS = [
    { id: 'profiling', label: 'Customer profiling', help: 'Who your customers are and where they spend time.', draft: 'Know my ten most likely customer types.' },
    { id: 'strategy', label: 'Content strategy and calendar', help: 'What to say, and when.', draft: 'A four-week plan every month.' },
    { id: 'publishing', label: 'Social content creation and publishing', help: 'Posts drafted for your approval.', draft: 'Three approved posts a week.' },
    { id: 'visual', label: 'Visual and video content', help: 'Images and short videos for your posts.', draft: 'One short video every week.' },
    { id: 'performance', label: 'Marketing performance and improvement', help: 'Reading results and suggesting changes.', draft: 'A weekly summary and one suggested change.' },
  ];
  const PLATFORMS = [
    { id: 'youtube', name: 'YouTube', brand: '#ff0000', icon: 'play', state: 'connected', since: '6 Dec 2026', checked: 'Today, 14:24', account: 'Sample Studio Channel', sees: ['Channel and video numbers: views, subscribers and watch time', 'Public activity on your channel'], never: ['Post, edit or delete anything. Posting would be a separate permission you approve later'] },
    { id: 'facebook', name: 'Facebook Page', brand: '#1877f2', mark: 'f', state: 'ready', account: 'Sample Studio Page', sees: ['Page posts and how they perform', 'Publishing of posts you approve'], never: ['Post anything you have not approved'] },
    { id: 'instagram', name: 'Instagram', brand: '#e4405f', icon: 'camera', state: 'ready', needs: 'facebook', account: '@samplestudio', sees: ['Posts and their results, read through your Facebook Page'], never: ['Post anything you have not approved'] },
    { id: 'linkedin', name: 'LinkedIn', brand: '#0a66c2', mark: 'in', state: 'soon', note: 'Planned: sharing posts you approve. LinkedIn does not give me post numbers without its own partner approval.' },
    { id: 'whatsapp', name: 'WhatsApp Business', brand: '#25d366', mark: 'W', state: 'soon', note: 'Planned. Details are published when it opens.' },
    { id: 'gbp', name: 'Google Business Profile', brand: '#4285f4', mark: 'G', state: 'soon', note: 'Planned. Details are published when it opens.' },
  ];
  const WHO = [
    { title: 'Who I am', lead: 'One line: I learn your business, plan with you, and do the work, and you just review and approve every step.', flow: [['building', 'I learn your business', 'You tell me, in the chat or in the profile. I ask one question at a time.'], ['target', 'I plan with you', 'I suggest goals and a weekly plan. You decide.'], ['check', 'I do it, you approve', 'I draft the work. Nothing goes out without your yes.']], promise: 'You stay in charge, on your computer or on your phone through WhatsApp. And Emergency Stop pauses me with one click.' },
    { title: 'Induction', lead: 'How we work together, from our first hello to a better result every month.', cycle: true },
    { title: 'Goals', lead: 'I propose a goal, you approve it, and I work to achieve it. I only ever work from goals you have approved.', goalsView: true, go: ['Set my goals', 'goals'] },
    { title: 'Tune my performance', lead: 'My monthly rhythm. At the start of each month of our work together I follow these eight steps, and every month I learn something that makes the next one better. At every step I show you my work, and I move on only after you have reviewed and approved it.', loop: true, go: ['Open Tune my performance', 'tune'] },
    { title: 'What I never do without your approval', lead: 'My promises to you. They never change.', limits: true, go: ['Let us start with your business', 'business'] },
  ];
  const THEMES = ['Festive offer', 'Behind the scenes', 'Bridal season tips', 'Customer story', 'Weekend special'];
  const PAGES = [
    { id: 'who', label: 'Who am I', icon: 'user' },
    { id: 'business', label: 'Our Business', icon: 'building' },
    { id: 'goals', label: 'Set My Goals', icon: 'target' },
    { id: 'tune', label: 'Tune my performance', icon: 'chart' },
  ];
  const INTRO = {
    business: 'This is your business profile. I follow along as you move from one field to the next, and you can answer here in the chat as well.',
    goals: 'Set one goal for each skill. I only work from goals you approve.',
    tune: 'Results appear here after your first posts go out. Use the preview switch to see how I will show them.',
  };

  /* ---------------- State ---------------- */
  const FAMILY_NAME = 'WOW-DMA';
  const NAME_IDEAS = ['WOW-DMA', 'Dima', 'Mitra', 'Spark', 'Maya'];
  const S = {
    page: 'who',
    whoStep: 0,
    bizTab: 'basics',
    goalTab: 'goals',
    fields: new Map(FIELDS.map((f) => [f.id, { value: f.value, saved: f.value !== '', draft: false, error: false }])),
    goals: new Map(SKILLS.map((g) => [g.id, { value: '', saved: false, draft: false, error: false }])),
    plats: new Map(PLATFORMS.map((p) => [p.id, { state: p.state, busy: false, confirm: false, notice: '' }])),
    weeks: [0, 1, 2, 3, 4].map(() => ({ theme: '', approved: false })),
    sample: false,
    suggestions: [{ id: 's1', text: 'Post on weekdays at 7 pm, when your followers are most active.', open: true }, { id: 's2', text: 'Add a short video to each bridal post.', open: true }],
    approvals: [{ id: 'a1', text: 'Post: Festive offer, for Instagram', open: true }],
    seen: new Set(),
    name: FAMILY_NAME,
    named: false,
    stage: null,
    welcomeOpen: true,
    month: { at: 0, done: 0, sel: 0, playing: false, waiting: false, finished: false, revised: {}, timer: null },
    focus: '',
  };

  /* ---------------- Counts ---------------- */
  const fieldDone = (id) => S.fields.get(id).saved;
  const reqFields = FIELDS.filter((f) => f.req);
  const optFields = FIELDS.filter((f) => !f.req);
  function counts() {
    const reqDone = reqFields.filter((f) => fieldDone(f.id)).length;
    const optDone = optFields.filter((f) => fieldDone(f.id)).length;
    return { reqDone, reqTotal: reqFields.length, optDone, optTotal: optFields.length, pct: ((reqDone + optDone) / FIELDS.length) * 100 };
  }
  function tabStatus(tab) {
    if (tab === 'accounts') {
      const live = PLATFORMS.filter((p) => p.state !== 'soon');
      const n = live.filter((p) => S.plats.get(p.id).state === 'connected').length;
      return { done: n, total: live.length, kind: n === live.length ? 'ok' : n ? 'part' : 'none' };
    }
    if (tab === 'review') {
      const c = counts();
      return { done: c.reqDone, total: c.reqTotal, kind: c.reqDone === c.reqTotal ? 'ok' : 'none' };
    }
    const own = FIELDS.filter((f) => f.tab === tab);
    const n = own.filter((f) => fieldDone(f.id)).length;
    return { done: n, total: own.length, kind: n === own.length ? 'ok' : n ? 'part' : 'none' };
  }
  const firstOpenField = () => FIELDS.find((f) => f.req && !fieldDone(f.id)) || FIELDS.find((f) => !fieldDone(f.id));

  /* ---------------- Conversation ---------------- */
  const convo = $('#convo');
  function scrollDown() { convo.scrollTop = convo.scrollHeight; }
  function say(kind, text, actions) {
    const msg = h('div', { class: 'wb-msg ' + kind }, text);
    if (actions && actions.length) {
      msg.append(h('div', { class: 'acts' }, actions.map((a) => h('button', { type: 'button', class: 'btn small', onclick: a.run }, a.label))));
    }
    convo.append(msg);
    scrollDown();
  }
  const EMOJI = { saved: ['⭐'], section: ['🎉', '🌸'], connect: ['👏', '⭐'], goal: ['❤️'], approve: ['👏'], all: ['🎉', '🌸', '❤️'] };
  function burst(list) {
    const layer = $('#burst');
    const pool = list.length === 1 ? list.concat(list, list) : list;
    for (let i = 0; i < 10; i += 1) {
      const dx = Math.round(Math.random() * 160 - 80);
      const span = h('span', { style: '--x:' + Math.round(20 + Math.random() * 60) + '%;--dx:' + dx + 'px;--r:' + Math.round(Math.random() * 60 - 30) + 'deg;--d:' + Math.round(1300 + Math.random() * 700) + 'ms' }, pool[i % pool.length]);
      span.addEventListener('animationend', () => span.remove());
      layer.append(span);
    }
  }
  function cheer(kind, text, actions) {
    const list = EMOJI[kind] || EMOJI.saved;
    const msg = h('div', { class: 'wb-msg cheer' }, h('span', { class: 'em', 'aria-hidden': 'true' }, list[0]), h('div', null, text));
    if (actions && actions.length) {
      msg.lastChild.append(h('div', { class: 'acts' }, actions.map((a) => h('button', { type: 'button', class: 'btn small', onclick: a.run }, a.label))));
    }
    convo.append(msg);
    scrollDown();
    burst(list);
  }
  function intro(page) {
    if (INTRO[page] && !S.seen.has(page)) {
      S.seen.add(page);
      say('alex', INTRO[page]);
    }
  }
  function retryRow() {
    const row = h('div', { class: 'wb-retry' }, h('span', null, 'I could not reply to your last two messages.'), h('button', { type: 'button', class: 'btn small', onclick: () => { row.remove(); say('alex', 'I am back. Please carry on, I am listening.'); } }, 'Retry'));
    convo.append(row);
  }

  /* ---------------- Navigation ---------------- */
  function setPage(id, opts) {
    S.page = id;
    for (const p of PAGES) {
      $('#v-' + p.id).classList.toggle('on', p.id === id);
    }
    for (const a of document.querySelectorAll('#nav a')) {
      if (a.dataset.id === id) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    }
    if (location.hash !== '#' + id) history.replaceState(null, '', '#' + id);
    renderPage();
    intro(id);
    if (!opts || !opts.keepScroll) $('#main').scrollTop = 0;
  }
  function renderPage() {
    if (S.page === 'who') renderWho();
    else if (S.page === 'business') renderBusiness();
    else if (S.page === 'goals') renderGoals();
    else if (S.page === 'tune') renderTune();
  }

  /* ---------------- Shared parts ---------------- */
  function identStrip(title, sub, actions) {
    return h('div', { class: 'wb-ident' }, h('div', { class: 'who' }, h('span', { class: 'badge dma m-marketing' }), h('div', null, h('h1', null, title), h('p', null, sub))), actions ? h('div', { class: 'actions' }, actions) : null);
  }
  function tabList(tabs, current, label, onPick) {
    const list = h('div', { class: 'wb-tabs', role: 'tablist', 'aria-label': label });
    tabs.forEach((t) => {
      const btn = h('button', { type: 'button', class: 'wb-tab', role: 'tab', id: 'tab-' + t.id, 'aria-selected': t.id === current ? 'true' : 'false', tabindex: t.id === current ? '0' : '-1', onclick: () => onPick(t.id) }, t.dot ? h('span', { class: 'dot ' + t.dot, 'aria-hidden': 'true' }) : null, t.label, t.n ? h('span', { class: 'n' }, t.n) : null);
      list.append(btn);
    });
    list.addEventListener('keydown', (e) => {
      const ids = tabs.map((t) => t.id);
      const i = ids.indexOf(current);
      let next = -1;
      if (e.key === 'ArrowRight') next = (i + 1) % ids.length;
      if (e.key === 'ArrowLeft') next = (i - 1 + ids.length) % ids.length;
      if (next >= 0) { e.preventDefault(); onPick(ids[next], true); }
    });
    return list;
  }
  function footer(index, total, labels, go) {
    const prev = index > 0 ? labels[index - 1] : '';
    const next = index < total - 1 ? labels[index + 1] : '';
    const dots = h('span', { class: 'wb-dots', 'aria-hidden': 'true' }, labels.map((_l, i) => h('i', { class: i === index ? 'on' : i < index ? 'past' : '' })));
    return h('div', { class: 'wb-foot' },
      h('button', { type: 'button', class: 'wb-arrow back', disabled: index === 0, 'aria-label': prev ? 'Previous step: ' + prev : 'Previous step', title: prev, onclick: () => go(index - 1) }, ico('arrowL')),
      h('span', { class: 'pos' }, dots, h('span', null, 'Step ' + (index + 1) + ' of ' + total + ' · ' + labels[index])),
      h('button', { type: 'button', class: 'wb-arrow fwd', disabled: index === total - 1, 'aria-label': next ? 'Next step: ' + next : 'Next step', title: next, onclick: () => go(index + 1) }, ico('arrowR')));
  }

  /* One field card, used for the business profile and for goals. */
  function fieldCard(def, st, handlers) {
    const id = 'f-' + def.id;
    let control;
    if (def.type === 'select') {
      control = h('select', { id, 'aria-describedby': id + '-h' }, h('option', { value: '' }, 'Choose one'), def.options.map((o) => h('option', { value: o }, o)));
      control.value = st.value;
    } else if (def.type === 'area') {
      control = h('textarea', { id, 'aria-describedby': id + '-h', placeholder: 'Write your answer' }, st.value);
    } else {
      control = h('input', { id, type: 'text', 'aria-describedby': id + '-h', placeholder: 'Write your answer', value: st.value });
    }
    control.addEventListener('focus', () => handlers.focus(def));
    control.addEventListener('input', () => { st.value = control.value; });
    const save = () => handlers.save(def, control.value);
    control.addEventListener('keydown', (e) => { if (e.key === 'Enter' && def.type !== 'area') { e.preventDefault(); save(); } });
    const state = st.saved ? chip('ok', 'check', 'Saved') : chip('wait', 'clock', def.req === false ? 'Optional' : 'Needs your answer');
    return h('div', { class: 'wb-field', 'data-state': st.saved ? 'done' : 'todo', 'data-id': def.id },
      h('div', { class: 'wb-fh' }, h('label', { for: id }, def.label), def.req === undefined ? null : h('span', { class: 'tag' + (def.req ? ' wb-req' : '') }, def.req ? 'Required' : 'Optional'), h('span', { class: 'wb-state' }, state)),
      h('p', { class: 'help', id: id + '-h' }, def.help),
      h('div', { class: 'wb-fb' }, control, h('button', { type: 'button', class: 'btn primary small', onclick: save }, st.saved ? 'Update' : 'Save')),
      st.draft ? h('span', { class: 'wb-draft' }, 'My draft. Review it, then save.') : null,
      st.error ? h('span', { class: 'wb-inline', role: 'alert' }, 'Please add an answer before saving.') : null,
      !st.saved && def.draft ? h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn small', onclick: () => handlers.ask(def) }, ico('spark'), 'Let me draft this')) : null);
  }

  /* ---------------- Lifecycle circle and first-slide flow ---------------- */
  const STAGES = [
    { id: 'name', label: 'Name me', you: 'Choose the name you want to call me.', me: 'I introduce myself and say where my limits are.', go: () => { S.whoStep = 0; setPage('who'); }, done: () => S.named },
    { id: 'teach', label: 'Teach me', you: 'Answer the profile questions, or tell me in the chat.', me: 'I ask one question at a time, draft what I can, and tell you when I have enough.', go: () => { S.bizTab = 'basics'; setPage('business'); }, done: () => counts().reqDone === counts().reqTotal },
    { id: 'connect', label: 'Connect accounts', you: 'Allow each account on its own page. You can disconnect at any time.', me: 'I see only what each card says, and I never post without your approval.', go: () => { S.bizTab = 'accounts'; setPage('business'); }, done: () => PLATFORMS.some((p) => p.state !== 'soon' && S.plats.get(p.id).state === 'connected') },
    { id: 'goals', label: 'Set my goals', you: 'Approve one goal for each skill.', me: 'I suggest goals from what I learned about your business.', go: () => { S.goalTab = 'goals'; setPage('goals'); }, done: () => [...S.goals.values()].every((g) => g.saved) },
    { id: 'plan', label: 'Plan the month', you: 'Approve a theme for each week.', me: 'I propose a theme for every week of the month.', go: () => { S.goalTab = 'calendar'; setPage('goals'); }, done: () => S.weeks.some((w) => w.approved) },
    { id: 'approve', label: 'Approve my work', you: 'Say yes or not now to each post.', me: 'I draft the posts and publish only after your yes.', go: () => { setPage('tune'); }, done: () => S.approvals.every((a) => !a.open) },
    { id: 'tune', label: 'Tune and improve', you: 'Accept or decline the changes I suggest.', me: 'I read the results, suggest what to change, and we go round again next month.', go: () => { setPage('tune'); }, done: () => false },
  ];
  function currentStage() {
    const i = STAGES.findIndex((s) => !s.done());
    return i < 0 ? STAGES.length - 1 : i;
  }
  function cycleView() {
    const cur = currentStage();
    const sel = S.stage === null || S.stage === undefined ? cur : S.stage;
    const N = STAGES.length;
    const W = 640; const H = 480; const cx = W / 2; const cy = 238; const R = 150; const nr = 28;
    const pos = (i, r) => { const a = (-90 + (360 / N) * i) * (Math.PI / 180); return [cx + r * Math.cos(a), cy + r * Math.sin(a), a]; };
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('class', 'wb-cycle-svg');
    svg.setAttribute('role', 'group');
    svg.setAttribute('aria-label', 'My lifecycle with you: ' + N + ' stages in a circle. I am at stage ' + (cur + 1) + ', ' + STAGES[cur].label + '.');
    let markup = '<defs><marker id="cy-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" class="cy-head"/></marker></defs>';
    const gap = (nr + 8) / R;
    for (let i = 0; i < N; i += 1) {
      const a1 = (-90 + (360 / N) * i) * (Math.PI / 180) + gap;
      const a2 = (-90 + (360 / N) * (i + 1)) * (Math.PI / 180) - gap;
      const x1 = cx + R * Math.cos(a1); const y1 = cy + R * Math.sin(a1);
      const x2 = cx + R * Math.cos(a2); const y2 = cy + R * Math.sin(a2);
      markup += '<path class="cy-arc' + (i < cur ? ' done' : '') + '" d="M' + x1.toFixed(1) + ' ' + y1.toFixed(1) + ' A' + R + ' ' + R + ' 0 0 1 ' + x2.toFixed(1) + ' ' + y2.toFixed(1) + '" marker-end="url(#cy-arrow)"/>';
    }
    svg.innerHTML = markup;
    STAGES.forEach((s, i) => {
      const [x, y] = pos(i, R);
      const status = s.done() ? 'done' : i === cur ? 'current' : 'todo';
      const g = document.createElementNS(SVGNS, 'g');
      g.setAttribute('class', 'cy-node ' + status + (i === sel ? ' sel' : ''));
      g.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')');
      g.setAttribute('role', 'button');
      g.setAttribute('tabindex', '0');
      g.setAttribute('aria-pressed', String(i === sel));
      g.setAttribute('aria-label', 'Stage ' + (i + 1) + ': ' + s.label + '. ' + (status === 'done' ? 'Done.' : status === 'current' ? 'I am here.' : 'Not started.'));
      const pick = () => { S.stage = i; renderWho(); const again = $('.cy-node.sel'); if (again) again.focus(); };
      g.addEventListener('click', pick);
      g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
      g.innerHTML = '<circle class="halo" r="' + (nr + 7) + '"/><circle class="disc" r="' + nr + '"/>' + (status === 'done' ? '<path class="tick" d="M-9 0.5l6 6 12-12"/>' : '<text class="num" y="6" text-anchor="middle">' + (i + 1) + '</text>');
      svg.append(g);
      const [lx, ly] = pos(i, R + nr + 14);
      const text = document.createElementNS(SVGNS, 'text');
      const side = lx > cx + 12 ? 'start' : lx < cx - 12 ? 'end' : 'middle';
      text.setAttribute('class', 'cy-label ' + status);
      text.setAttribute('text-anchor', side);
      text.setAttribute('x', lx.toFixed(1));
      text.setAttribute('y', (ly + (Math.abs(lx - cx) <= 12 ? (ly < cy ? -2 : 14) : 5)).toFixed(1));
      text.textContent = s.label;
      svg.append(text);
    });
    const center = document.createElementNS(SVGNS, 'g');
    center.setAttribute('class', 'cy-center');
    center.innerHTML = '<text x="' + cx + '" y="' + (cy - 14) + '" text-anchor="middle" class="cy-name"></text><text x="' + cx + '" y="' + (cy + 8) + '" text-anchor="middle" class="cy-sub">I am at stage ' + (cur + 1) + ' of ' + N + '</text><text x="' + cx + '" y="' + (cy + 28) + '" text-anchor="middle" class="cy-sub">and we go round again</text>';
    svg.append(center);
    $('.cy-name', center).textContent = S.named ? S.name : 'Me';
    const s = STAGES[sel];
    const state = s.done() ? chip('ok', 'check', 'Done') : sel === cur ? chip('working', 'spark', 'I am here') : sel === N - 1 ? chip('idle', 'clock', 'Every month') : chip('idle', 'clock', 'Not started');
    const detail = h('div', { class: 'tile wb-cycle-detail', 'aria-live': 'polite' },
      h('div', { class: 'wb-li', style: 'border:0;padding:0' }, h('h3', null, 'Stage ' + (sel + 1) + ': ' + s.label), state),
      h('div', { class: 'wb-who-row' }, h('b', null, 'You'), h('span', null, s.you)),
      h('div', { class: 'wb-who-row' }, h('b', null, 'Me'), h('span', null, s.me)),
      h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn primary' + (sel === cur ? ' next' : ''), onclick: s.go }, sel === cur ? 'Take me there' : 'Open this stage', ico('arrowR'))));
    return h('div', { class: 'wb-cycle' }, h('div', { class: 'wb-cycle-fig' }, svg), detail);
  }
  function connector() {
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('viewBox', '0 0 64 28');
    svg.setAttribute('class', 'fl-svg');
    svg.innerHTML = '<defs><linearGradient id="fl-g" gradientUnits="userSpaceOnUse" x1="3" y1="0" x2="47" y2="0"><stop offset="0" stop-color="var(--accent)" stop-opacity="0.25"/><stop offset="1" stop-color="var(--accent)"/></linearGradient></defs><path class="fl-line" d="M3 14h44"/><path class="fl-head" d="M44 5l15 9-15 9z"/>';
    return svg;
  }
  /* ---------------- Slides 3 to 5 of Who am I: Goals, Tune my performance, My promises ---------------- */
  const SKILL_ICON = { profiling: 'user', strategy: 'doc', publishing: 'chat', visual: 'camera', performance: 'chart' };
  function pathRow(items, lastAccent) {
    const row = h('div', { class: 'wb-path' });
    items.forEach((it, i) => {
      row.append(h('div', { class: 'wb-pill' + (lastAccent && i === items.length - 1 ? ' key' : '') }, h('span', { class: 'ic' }, ico(it[0])), h('span', null, h('b', null, it[1]), it[2] ? h('small', null, it[2]) : null)));
      if (i < items.length - 1) row.append(h('span', { class: 'wb-flow-arrow', 'aria-hidden': 'true' }, connector()));
    });
    return row;
  }
  function goalCycle() {
    const W = 380; const H = 290; const cx = 190; const cy = 142; const R = 98; const nr = 30;
    const nodes = [
      { ang: -90, icon: 'target', label: 'I propose a goal', dx: 0, dy: -nr - 12 },
      { ang: 30, icon: 'check', label: 'You|approve it', dx: 0, dy: nr + 24, key: true },
      { ang: 150, icon: 'spark', label: 'I work to|achieve it', dx: 0, dy: nr + 24 },
    ];
    const at = (deg, r) => [cx + r * Math.cos((deg * Math.PI) / 180), cy + r * Math.sin((deg * Math.PI) / 180)];
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('class', 'wb-loop-svg');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'How goals work: I propose a goal, you approve it, I work to achieve it, and then I propose the next one.');
    let m = '<defs><marker id="gc-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" class="cy-head"/></marker></defs>';
    const gap = (nr + 8) / R;
    nodes.forEach((n, i) => {
      const a1 = (n.ang * Math.PI) / 180 + gap; const a2 = (nodes[(i + 1) % 3].ang + (i === 2 ? 360 : 0)) * Math.PI / 180 - gap;
      const x1 = cx + R * Math.cos(a1); const y1 = cy + R * Math.sin(a1); const x2 = cx + R * Math.cos(a2); const y2 = cy + R * Math.sin(a2);
      m += '<path class="lp-return" d="M' + x1.toFixed(1) + ' ' + y1.toFixed(1) + 'A' + R + ' ' + R + ' 0 0 1 ' + x2.toFixed(1) + ' ' + y2.toFixed(1) + '" marker-end="url(#gc-arrow)"/>';
    });
    nodes.forEach((n) => {
      const [x, y] = at(n.ang, R);
      m += '<g class="lp-node' + (n.key ? ' key' : '') + '"><circle class="halo" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (nr + 6) + '"/><circle class="disc" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + nr + '"/><svg class="icon" x="' + (x - 14).toFixed(1) + '" y="' + (y - 14).toFixed(1) + '" width="28" height="28" viewBox="0 0 24 24">' + ICONS[n.icon] + '</svg><text class="cy-label gl-label' + (n.key ? ' current' : '') + '" x="' + x.toFixed(1) + '" y="' + (y + n.dy).toFixed(1) + '" text-anchor="middle">' + n.label.split('|').map((t, k) => '<tspan x="' + x.toFixed(1) + '" dy="' + (k ? 22 : 0) + '">' + t + '</tspan>').join('') + '</text></g>';
    });
    m += '<text class="cy-name" x="' + cx + '" y="' + (cy - 2) + '" text-anchor="middle" style="font-size:22px">My goals</text><text class="cy-sub" x="' + cx + '" y="' + (cy + 18) + '" text-anchor="middle">one round at a time</text>';
    svg.innerHTML = m;
    return h('div', { class: 'tile wb-goalcycle' }, svg);
  }
  function goalsView() {
    const set = [...S.goals.values()].filter((g) => g.saved).length;
    const included = h('div', { class: 'tile wb-incl' },
      h('div', { class: 'wb-li', style: 'border:0;padding:0' }, h('h3', null, 'Included in my plan'), chip(set === SKILLS.length ? 'ok' : 'wait', set === SKILLS.length ? 'check' : 'clock', set + ' of ' + SKILLS.length + ' goals approved')),
      h('ul', { class: 'wb-skills' }, SKILLS.map((g) => {
        const st = S.goals.get(g.id);
        return h('li', { class: st.saved ? 'done' : '' }, h('span', { class: 'ic' }, ico(SKILL_ICON[g.id])), h('div', null, h('b', null, g.label), h('span', null, st.saved ? 'My goal: ' + st.value : 'No goal yet. I am waiting for you.')), st.saved ? chip('ok', 'check', 'Approved') : h('span', { class: 'tag' }, 'Not set'));
      })),
      h('p', { class: 'wb-note' }, 'I do only what is listed here.'));
    return h('div', { class: 'wb-goalboard' }, included, goalCycle());
  }
  const MONTH = [
    ['calendar', 'I study your events', 'The festivals, offers and dates that matter to your business.', 'Me'],
    ['target', 'I set a master theme', 'One big idea for the month, with a posting schedule.', 'Me'],
    ['tag', 'I plan each post', 'A sub-theme for every post in the schedule.', 'Me'],
    ['film', 'I write the story', 'A screenplay and narration for each post, shaped for each social platform.', 'Me'],
    ['camera', 'I create the content', 'Images, videos and captions, ready for you to see.', 'Me'],
    ['check', 'You approve', 'Nothing goes out before your yes.', 'You'],
    ['send', 'I post on schedule', 'Exactly as you approved, on the days you approved.', 'Me'],
    ['chart', 'We review and tune', 'At the end of each week, or whenever you ask. I learn and adjust.', 'Both'],
  ];
  /* ---- Quest map: every checkpoint is a hand-over. I prepare, you review, you approve and stamp it, and only then do I move on.
     Real progress only: a checkpoint is stamped when its output was really approved. ---- */
  const MONTH_SHORT = ['Study events', 'Master theme', 'Plan each post', 'Write the story', 'Create content', 'Release gate', 'Post on schedule', 'Review and tune'];
  const MONTH_OUT = [
    { title: 'The dates that matter', say: 'I found the dates that matter for your business this month.', lines: ['Christmas, 25 December: gifting and party looks', 'Wedding season, now to February: bridal bookings', 'New Year\u2019s Eve: festive makeup offers', 'Makar Sankranti, 14 January: traditional looks'] },
    { title: 'Master theme and schedule', say: 'I chose one big idea for the month and a posting schedule.', lines: ['Theme: \u201CYour big day, beautifully ready\u201D', 'Schedule: three posts a week, at 7 pm', 'Platforms: Instagram, Facebook and YouTube'] },
    { title: 'A sub-theme for every post', say: 'Every post in the schedule now has its own sub-theme.', lines: ['Post 1: Bridal skin prep in three steps', 'Post 2: Behind the scenes at a trial look', 'Post 3: A happy bride\u2019s story', 'and nine more, all listed for you'] },
    { title: 'Screenplay and narration', say: 'I wrote the screenplay and narration for each post, shaped for each platform.', lines: ['Instagram Reel, 20 seconds: close-up of the finished look. Narration: \u201CYour big day starts with great skin.\u201D', 'YouTube Short, 30 seconds: the same story with a step-by-step view', 'Facebook post: a short story with one photo and a booking link'] },
    { title: 'The content, ready to see', say: 'The content is ready for you to see.', lines: ['12 images and 4 short videos', 'Captions and tags for each platform', 'Every item is linked to its post in the schedule'] },
    { title: 'The whole month, for release', say: 'This is the final release gate. Everything you approved is in one place.', lines: ['12 posts, scheduled on the days you approved', 'Nothing goes out until you release it'] },
    { title: 'Posted, as approved', say: 'Everything went out exactly as you approved. Please confirm.', lines: ['12 of 12 posts published on schedule', 'None was changed after your approval'] },
    { title: 'What I learned and what I would change', say: 'I reviewed the results and have changes to suggest.', lines: ['Posting at 7 pm reached the most people', 'Short videos were watched twice as long', 'Suggestion: add a short video to every bridal post'] },
  ];
  const MP = { W: 780, H: 380, xs: [100, 260, 420, 580], y1: 100, y2: 280, gate: 5 };
  const MP_PATH = 'M100 100H580C694 100 694 280 580 280H100';
  const mpPos = (i) => (i < 4 ? [MP.xs[i], MP.y1] : [MP.xs[7 - i], MP.y2]);
  const MP_DIST = (() => {
    const p0 = [580, 100]; const p1 = [694, 100]; const p2 = [694, 280]; const p3 = [580, 280];
    let len = 0; let prev = p0;
    for (let k = 1; k <= 80; k += 1) {
      const t = k / 80; const u = 1 - t;
      const x = u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0];
      const y = u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1];
      len += Math.hypot(x - prev[0], y - prev[1]); prev = [x, y];
    }
    const total = 480 + len + 480;
    return { d: [0, 160, 320, 480, 480 + len, 640 + len, 800 + len, total], total };
  })();
  const mpReduced = () => document.documentElement.dataset.motion === 'off' || window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mpEase = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);

  function mpSetToken(dist) {
    const path = $('#mp-prog'); const tok = $('#mp-token');
    if (!path || !tok) return false;
    const pt = path.getPointAtLength(Math.max(0, Math.min(MP_DIST.total, dist)));
    tok.setAttribute('transform', 'translate(' + pt.x.toFixed(1) + ' ' + pt.y.toFixed(1) + ')');
    path.style.strokeDasharray = dist.toFixed(1) + ' ' + MP_DIST.total.toFixed(1);
    return true;
  }
  function mpAnimate(from, to, done) {
    const start = performance.now(); const dur = mpReduced() ? 0 : 950;
    const frame = (now) => {
      const t = dur ? Math.min(1, (now - start) / dur) : 1;
      if (!mpSetToken(from + (to - from) * mpEase(t))) { S.month.playing = false; return; }
      if (t < 1) requestAnimationFrame(frame); else done();
    };
    requestAnimationFrame(frame);
  }
  function mpPop(i) {
    const svg = $('#month-map'); if (!svg || mpReduced()) return;
    const [x, y] = mpPos(i);
    const star = document.createElementNS(SVGNS, 'text');
    star.setAttribute('class', 'mp-pop'); star.setAttribute('x', String(x + 24)); star.setAttribute('y', String(y - 30)); star.setAttribute('text-anchor', 'middle');
    star.textContent = '\u2605';
    star.addEventListener('animationend', () => star.remove());
    svg.append(star);
  }

  function monthReset() {
    const m = S.month;
    clearTimeout(m.timer);
    Object.assign(m, { at: 0, done: 0, sel: 0, playing: false, waiting: false, finished: false, revised: {} });
    mpSetToken(MP_DIST.d[0]);
    updateMonth();
  }
  // I prepare the output of the current checkpoint, then hand it to you for review. I wait there.
  function monthPrepare() {
    const m = S.month;
    clearTimeout(m.timer);
    m.playing = true; m.waiting = false; m.sel = m.at; updateMonth();
    m.timer = setTimeout(() => {
      if (!$('#month-map')) { m.playing = false; return; }
      m.playing = false; m.waiting = true; m.sel = m.at; updateMonth();
      say('alex', 'Checkpoint ' + (m.at + 1) + ' is ready for your review. ' + MONTH_OUT[m.at].say + ' I will not move on until you approve it.');
    }, mpReduced() ? 250 : 1100);
  }
  function monthPlay() {
    const m = S.month;
    if (m.playing || m.waiting) return;
    if (m.finished) monthReset();
    monthPrepare();
  }
  function monthApprove() {
    const m = S.month;
    if (!m.waiting) return;
    const i = m.at;
    m.waiting = false; m.done = i + 1; m.sel = i;
    mpPop(i); updateMonth();
    const node = $('#month-map .mp-node:nth-of-type(' + (i + 1) + ')');
    document.querySelectorAll('#month-map .mp-node').forEach((g, k) => { if (k === i) { g.classList.add('fresh'); setTimeout(() => g.classList.remove('fresh'), 900); } });
    if (node) node.getBoundingClientRect();
    if (i === MONTH.length - 1) {
      m.finished = true; updateMonth();
      cheer('all', 'A whole month, approved by you at every step! I learned from the results, and I begin next month a little wiser.');
      return;
    }
    cheer(i === MP.gate ? 'approve' : 'saved', i === MP.gate ? 'Released! Thank you. I will post exactly as you approved.' : 'Stamped: ' + MONTH_OUT[i].title + '. Next up: ' + MONTH[i + 1][1] + '.');
    m.playing = true; updateMonth();
    mpAnimate(MP_DIST.d[i], MP_DIST.d[i + 1], () => { m.at = i + 1; monthPrepare(); });
  }
  function monthRevise() {
    const m = S.month;
    if (!m.waiting) return;
    m.revised[m.at] = true;
    say('you', 'Please change this a little.');
    say('alex', 'Of course. I have made the changes. Please look again, and approve it when you are happy.');
    updateMonth();
  }
  function monthPanelKids() {
    const m = S.month; const i = m.sel; const s = MONTH[i]; const out = MONTH_OUT[i]; const cur = i === m.at;
    const state = i < m.done ? 'done' : cur && m.waiting ? 'wait' : cur && m.playing ? 'prep' : cur && m.finished ? 'done' : cur && (m.done || m.at) ? 'prep' : cur ? 'ready' : 'todo';
    const status = { done: chip('ok', 'check', 'Approved by you'), wait: chip('wait', 'clock', 'Waiting for your review'), prep: chip('working', 'spark', 'I am preparing this'), ready: chip('idle', 'clock', 'Ready to begin'), todo: chip('idle', 'clock', 'Coming up') }[state];
    const stars = h('span', { class: 'mp-stars', role: 'img', 'aria-label': m.done + ' of ' + MONTH.length + ' stages approved' }, MONTH.map((_x, k) => h('i', { class: k < m.done ? 'on' : '' }, '\u2605')), h('span', { class: 'mp-starcount' }, m.done + ' of ' + MONTH.length + ' approved'));
    const controls = h('div', { class: 'wb-actions mp-controls' },
      h('button', { type: 'button', class: 'btn primary', disabled: m.playing || m.waiting, onclick: monthPlay }, ico('play'), m.finished ? 'Play the month again' : 'Start a sample month'),
      h('button', { type: 'button', class: 'btn', disabled: !m.done && !m.at && !m.playing && !m.waiting, onclick: monthReset }, 'Start over'),
      stars);
    let body;
    if (state === 'done' || state === 'wait') {
      const lines = out.lines.slice();
      if (m.revised[i]) lines.push('Changed after your note: I tightened the wording and kept your tone.');
      body = h('div', { class: 'mp-paper' }, h('b', null, 'What I prepared for you: ' + out.title), h('ul', { class: 'mp-out' }, lines.map((t) => h('li', null, t))));
    } else if (state === 'prep') {
      body = h('p', { class: 'muted' }, 'I am preparing this now. I will show it to you before I move on.');
    } else {
      body = h('p', { class: 'muted' }, s[2] + ' I will show you my work, and I move on only after you approve it.');
    }
    const acts = state === 'wait'
      ? h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn primary next', onclick: monthApprove }, ico('check'), i === MP.gate ? 'Yes, release the month' : 'Approve and stamp it'), h('button', { type: 'button', class: 'btn', onclick: monthRevise }, ico('edit'), 'Ask me to change it'))
      : m.waiting && !cur ? h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn', onclick: () => { m.sel = m.at; updateMonth(); } }, 'Go to the review waiting for you'))
        : state === 'done' ? h('p', { class: 'wb-note' }, 'You reviewed and approved this. The stamp is yours.') : null;
    const detail = h('div', { class: 'mp-detail' },
      h('div', { class: 'wb-li', style: 'border:0;padding:0' }, h('h3', null, 'Checkpoint ' + (i + 1) + ': ' + s[1]), status),
      body, acts);
    return [controls, detail];
  }
  function updateMonth() {
    const root = $('#month-map'); if (!root) return;
    const m = S.month;
    root.querySelectorAll('.mp-node').forEach((g, i) => {
      g.classList.toggle('done', i < m.done);
      g.classList.toggle('current', i === m.at && !m.finished);
      g.classList.toggle('waiting', i === m.at && m.waiting);
      g.classList.toggle('sel', i === m.sel);
      g.setAttribute('aria-pressed', String(i === m.sel));
      g.setAttribute('aria-label', 'Checkpoint ' + (i + 1) + ': ' + MONTH[i][1] + '. ' + (i < m.done ? 'Approved by you.' : i === m.at && m.waiting ? 'Waiting for your review.' : i === m.at ? 'I am here.' : 'Coming up.'));
    });
    const panel = $('#month-panel'); if (panel) panel.replaceChildren(...monthPanelKids());
  }
  function monthMap() {
    const m = S.month;
    if (!m.revised) m.revised = {};
    if (m.done > m.at && !m.finished) m.at = m.done;
    const resume = m.playing;
    m.playing = false;
    const [tx, ty] = mpPos(m.at);
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('id', 'month-map'); svg.setAttribute('viewBox', '-50 46 ' + (MP.W + 50) + ' ' + (MP.H - 46)); svg.setAttribute('class', 'wb-loop-svg wb-mapsvg');
    svg.setAttribute('role', 'group'); svg.setAttribute('aria-label', 'My monthly rhythm as a road with eight checkpoints. At each one I prepare my work, you review and approve it, and your stamp lets me move on. Press a checkpoint to read about it.');
    let s = '<defs><clipPath id="mp-clip"><circle r="22"/></clipPath><marker id="mp-arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" class="cy-head"/></marker></defs>';
    s += '<path class="mp-road" d="' + MP_PATH + '"/><path class="mp-road-in" d="' + MP_PATH + '"/>';
    s += '<path class="mp-back" d="M60 280C-34 280 -34 100 60 100" marker-end="url(#mp-arrow)"/><text class="cy-sub" x="-6" y="196" text-anchor="end" transform="rotate(-90 -6 196)">next month</text>';
    s += '<path id="mp-prog" class="mp-prog" d="' + MP_PATH + '" style="stroke-dasharray:' + MP_DIST.d[m.at].toFixed(1) + ' ' + MP_DIST.total.toFixed(1) + '"/>';
    [[180, 100, 0], [340, 100, 0], [500, 100, 0], [640, 190, 90], [500, 280, 180], [340, 280, 180], [180, 280, 180]].forEach((c) => { s += '<path class="mp-chev" d="M-6 -7L6 0L-6 7z" transform="translate(' + c[0] + ' ' + c[1] + ') rotate(' + c[2] + ')"/>'; });
    svg.innerHTML = s;
    MONTH.forEach((it, i) => {
      const [x, y] = mpPos(i); const gate = i === MP.gate;
      const g = document.createElementNS(SVGNS, 'g');
      g.setAttribute('class', 'mp-node' + (gate ? ' gate' : '')); g.setAttribute('transform', 'translate(' + x + ' ' + y + ')'); g.setAttribute('role', 'button'); g.setAttribute('tabindex', '0');
      const pick = () => { m.sel = i; updateMonth(); };
      g.addEventListener('click', pick);
      g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
      const R = gate ? 36 : 30; const bx = gate ? 28 : 24;
      g.innerHTML = '<circle class="halo" r="' + (R + 14) + '"/><circle class="seal" r="' + (R + 7) + '"/><circle class="disc" r="' + R + '"/>' +
        '<svg class="icon mp-ic" x="-14" y="-14" width="28" height="28" viewBox="0 0 24 24">' + ICONS[gate ? 'lock' : it[0]] + '</svg>' +
        '<circle class="mp-badge" cx="' + bx + '" cy="' + (-bx) + '" r="11"/><text class="mp-bn" x="' + bx + '" y="' + (-bx + 4.5) + '" text-anchor="middle">' + (i + 1) + '</text>' +
        '<g transform="translate(' + (-bx - 2) + ' ' + (-bx - 8) + ')"><g class="mp-parcel"><circle class="mp-pbg" r="13"/><svg class="icon" x="-8" y="-8" width="16" height="16" viewBox="0 0 24 24">' + ICONS.doc + '</svg></g></g>' +
        '<g transform="translate(' + (bx - 2) + ' ' + (bx - 2) + ')"><g class="mp-stamp"><circle class="mp-sbg" r="13"/><circle class="mp-sring" r="10"/><svg class="icon" x="-7" y="-7" width="14" height="14" viewBox="0 0 24 24">' + ICONS.check + '</svg></g></g>' +
        '<text class="cy-label mp-label" y="' + (R + 28) + '" text-anchor="middle">' + MONTH_SHORT[i] + '</text>' + (gate ? '<text class="cy-sub mp-gate" y="' + (R + 46) + '" text-anchor="middle">only your yes opens it</text>' : '');
      svg.append(g);
    });
    const tok = document.createElementNS(SVGNS, 'g');
    tok.setAttribute('id', 'mp-token'); tok.setAttribute('transform', 'translate(' + tx + ' ' + ty + ')'); tok.setAttribute('pointer-events', 'none');
    tok.innerHTML = '<g class="mp-bob"><circle class="mp-tok-ring" r="26"/><image href="dma-avatar.png" x="-22" y="-22" width="44" height="44" clip-path="url(#mp-clip)" preserveAspectRatio="xMidYMid slice"/></g>';
    svg.append(tok);
    const legend = h('div', { class: 'mp-legend', 'aria-label': 'How every checkpoint works' },
      h('span', { class: 'chip s-working' }, ico('spark'), 'I prepare'), h('span', { class: 'mp-lg-arrow', 'aria-hidden': 'true' }, ico('arrowR')),
      h('span', { class: 'chip s-wait' }, ico('eye'), 'You review'), h('span', { class: 'mp-lg-arrow', 'aria-hidden': 'true' }, ico('arrowR')),
      h('span', { class: 'chip s-ok' }, ico('check'), 'You approve and stamp it'), h('span', { class: 'mp-lg-arrow', 'aria-hidden': 'true' }, ico('arrowR')),
      h('span', { class: 'chip s-idle' }, ico('play'), 'Then I move on'));
    const wrap = h('div', { class: 'tile wb-quest' },
      h('div', { class: 'wb-li', style: 'border:0;padding:0 0 4px' }, h('h3', null, 'My monthly rhythm, as a quest'), h('span', { class: 'tag' }, 'Sample month. Your real map shows your real progress.')),
      legend, svg, h('div', { id: 'month-panel' }));
    setTimeout(() => { updateMonth(); if (resume) monthPrepare(); }, 0);
    return wrap;
  }

  function loopView() {
    const none = (text) => h('span', { class: 'muted' }, text);
    const suggestions = S.sample ? S.suggestions.filter((s) => s.open).length : 0;
    const approvals = S.sample ? S.approvals.filter((s) => s.open).length : 0;
    const tiles = h('div', { class: 'wb-grid wb-g3', style: 'margin-top:14px' },
      h('div', { class: 'tile wb-card' }, h('span', { class: 'ic' }, ico('chart')), h('h3', null, 'How I am doing'), S.sample ? h('div', { class: 'wb-kpi' }, h('b', null, '12 posts'), h('span', null, '4,200 people reached (sample)')) : none('Results appear after your first posts go out.')),
      h('div', { class: 'tile wb-card' }, h('span', { class: 'ic' }, ico('spark')), h('h3', null, 'Changes I suggest'), suggestions ? h('div', { class: 'wb-kpi' }, h('b', null, suggestions + ' ready'), h('span', null, 'for you to accept or decline')) : none('Suggestions appear after results come in.')),
      h('div', { class: 'tile wb-card' }, h('span', { class: 'ic' }, ico('clock')), h('h3', null, 'Waiting for you'), approvals ? h('div', { class: 'wb-kpi' }, h('b', null, approvals + ' to approve'), h('span', null, 'nothing goes out before your yes')) : none('Nothing is waiting for your approval.')));
    return h('div', null, monthMap(), tiles);
  }
  function limitsView() {
    const promises = [['doc', 'I never post without your yes', 'Every post waits in your list until you approve it.'], ['coin', 'I never spend without your yes', 'No advertising money moves until you say so.'], ['link', 'I never change an account without your yes', 'I only see what each connection allows.'], ['chat', 'In a Trial I only ask and advise', 'I do not post or spend anything during your Trial.']];
    const grid = h('div', { class: 'wb-grid wb-g2' }, promises.map((p) => h('div', { class: 'tile wb-card wb-promise-card' }, h('span', { class: 'ic' }, ico(p[0])), h('span', { class: 'wb-lockmark', 'aria-hidden': 'true' }, ico('lock')), h('h3', null, p[1]), h('p', null, p[2]))));
    const switchDemo = h('span', { class: 'wb-miniswitch', 'aria-hidden': 'true' }, h('i'));
    const stop = h('div', { class: 'tile wb-stopcard' },
      h('span', { class: 'ic' }, ico('power')),
      h('div', { class: 'text' }, h('h3', null, 'Emergency Stop, with one click'), h('p', { class: 'muted' }, 'It is the small switch at the top right of every screen. One click pauses all my work at once, and you can switch me on again whenever you are ready.')),
      switchDemo);
    const reach = h('div', { class: 'wb-reach' }, h('span', { class: 'muted small' }, 'You can reach me'), h('span', { class: 'chip s-ok' }, ico('laptop'), 'On your computer'), h('span', { class: 'chip s-ok' }, ico('phone'), 'On your phone, through WhatsApp'));
    return h('div', null,
      pathRow([['doc', 'I draft', 'A post or plan'], ['eye', 'You review', 'App or WhatsApp'], ['check', 'You say yes', 'Or not now'], ['spark', 'Then I act', 'Never before']], true),
      h('p', { class: 'wb-note', style: 'margin:-4px 0 14px' }, 'If you say not now, I wait and ask you again later. I never act on my own.'),
      grid, stop, reach);
  }

  function flowView(step) {
    const row = h('div', { class: 'wb-flow' });
    step.flow.forEach((f, i) => {
      row.append(h('div', { class: 'tile wb-card wb-flow-card' }, h('span', { class: 'ic' }, ico(f[0])), h('span', { class: 'wb-flow-no' }, String(i + 1)), h('h3', null, f[1]), h('p', null, f[2])));
      if (i < step.flow.length - 1) row.append(h('span', { class: 'wb-flow-arrow', 'aria-hidden': 'true' }, connector()));
    });
    return h('div', null, row, h('p', { class: 'wb-promise' }, ico('shield'), step.promise));
  }

  /* ---------------- Page: Who am I ---------------- */
  const NAME_OK = /^[\p{L}\p{N}][\p{L}\p{N} .'-]{1,23}$/u;
  function showName() {
    $('#dock-name').textContent = S.named ? S.name : 'Your Digital Marketing expert';
  }
  function chooseName(raw) {
    const text = String(raw).trim().replace(/\s+/g, ' ');
    if (!NAME_OK.test(text)) { S.nameError = true; renderWho(); const el = $('#name-input'); if (el) el.focus(); return; }
    S.nameError = false;
    const first = !S.greeted;
    S.name = text; S.named = true; S.greeted = true;
    showName();
    cheer(first ? 'all' : 'saved', first ? text + ', I love it! Thank you for choosing me. I am excited to learn about your business, and I will ask my questions one at a time.' : 'Done. Call me ' + text + ' from now on.', first ? [{ label: 'Let us start with your business', run: () => { S.bizTab = 'basics'; setPage('business'); } }] : []);
    renderWho();
  }
  function namingCard() {
    const input = h('input', { id: 'name-input', type: 'text', maxlength: '24', value: S.name, 'aria-describedby': 'name-help', 'aria-invalid': S.nameError ? 'true' : null, autocomplete: 'off' });
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); chooseName(input.value); } });
    return h('div', { class: 'tile wb-hero wb-naming m-marketing' },
      h('span', { class: 'badge dma m-marketing', 'aria-hidden': 'true' }),
      h('div', { class: 'text' },
        h('h2', null, 'Hello! I am so happy you chose me'),
        h('p', null, h('span', { id: 'name-help' }, 'Thank you for choosing me. I am your Digital Marketing expert, and I cannot wait to get to know your business. First, what would you like to call me? The WAOOAW family calls me ' + FAMILY_NAME + ', and you are welcome to keep that.')),
        h('div', { class: 'wb-fb', style: 'margin-top:10px' }, h('label', { class: 'sr', for: 'name-input' }, 'My name'), input, h('button', { type: 'button', class: 'btn primary next', onclick: () => chooseName(input.value) }, 'That is my name', ico('arrowR'))),
        S.nameError ? h('span', { class: 'wb-inline', role: 'alert' }, 'Please use 2 to 24 letters or numbers.') : null,
        h('div', { class: 'wb-counts', 'aria-label': 'Name ideas' }, NAME_IDEAS.map((n) => h('button', { type: 'button', class: 'btn small', onclick: () => { input.value = n; input.focus(); } }, n)))));
  }

  /* ---------------- Page: Who am I (body) ---------------- */
  function renderWho() {
    const root = $('#v-who');
    const c = counts();
    const step = WHO[S.whoStep];
    const labels = WHO.map((w) => w.title);
    const heroNamed = () => h('div', { class: 'tile wb-hero m-marketing' },
      h('button', { type: 'button', class: 'wb-close', 'aria-label': 'Hide this welcome', title: 'Hide this welcome', onclick: () => { S.welcomeOpen = false; renderWho(); } }, ico('x')),
      h('span', { class: 'badge dma m-marketing', 'aria-hidden': 'true' }),
      h('div', { class: 'text' },
        h('h2', null, 'Hello, I am ' + S.name + '!'),
        h('p', null, 'Thank you for choosing me. I am so excited to start, and I am curious about you: what you do, who your customers are, and what a great month looks like. I will ask one question at a time, and I will take good care of everything you share.'),
        h('p', { class: 'muted small' }, 'This is your Trial, so I ask questions and give advice. I do not spend, post or act on your accounts.'),
        h('div', { class: 'wb-counts' }, chip('working', 'spark', 'Digital Marketing'), chip('idle', 'clock', 'Trial'))));
    const hero = !S.named ? namingCard() : S.welcomeOpen ? heroNamed() : null;
    const tabs = WHO.map((w, i) => ({ id: String(i), label: w.title, n: String(i + 1), dot: i < S.whoStep ? 'ok' : '' }));
    const body = h('div', { role: 'tabpanel', 'aria-labelledby': 'tab-' + S.whoStep }, h('p', { class: 'muted', style: 'margin-bottom:12px' }, step.lead));
    if (step.cards) body.append(h('div', { class: 'wb-grid ' + (step.cards.length === 4 ? 'wb-g2' : 'wb-g3') }, step.cards.map((card) => h('div', { class: 'tile wb-card' }, h('span', { class: 'ic' }, ico(card[0])), h('h3', null, card[1]), h('p', null, card[2])))));
    if (step.flow) body.append(flowView(step));
    if (step.cycle) body.append(cycleView());
    if (step.goalsView) body.append(goalsView());
    if (step.loop) body.append(loopView());
    if (step.limits) body.append(limitsView());
    if (step.rules) body.append(h('ul', { class: 'wb-rules' }, step.rules.map((r) => h('li', null, ico('shield'), r))));
    if (step.live) body.append(h('div', { class: 'tile wb-head', style: 'margin-top:14px' }, ring(c.pct, 'Business profile ' + Math.round(c.pct) + ' percent complete', 64), h('div', { class: 'text' }, h('b', null, 'Your business profile'), h('p', { class: 'muted small' }, c.reqDone + ' of ' + c.reqTotal + ' required, ' + c.optDone + ' of ' + c.optTotal + ' optional.'))));
    if (step.go) body.append(h('div', { class: 'wb-actions', style: 'margin-top:14px' }, h('button', { type: 'button', class: 'btn primary', onclick: () => setPage(step.go[1]) }, step.go[0], ico('arrowR'))));
    const rename = h('button', { type: 'button', class: 'btn small', onclick: () => { S.named = false; renderWho(); } }, ico('edit'), 'Rename me');
    root.replaceChildren(...[
      identStrip('Who am I', S.named ? 'Thank you for choosing me. Let me show you how we will work together.' : 'Thank you for choosing me! I am so excited to meet you.', S.named ? [rename] : null),
      hero,
      tabList(tabs, String(S.whoStep), 'Agent introduction steps', (id, focus) => { S.whoStep = Number(id); renderWho(); if (focus) $('#tab-' + id).focus(); }),
      body,
      footer(S.whoStep, WHO.length, labels, (i) => { S.whoStep = i; renderWho(); })].filter(Boolean));
  }

  /* ---------------- Page: Our Business ---------------- */
  function business(focusSel) {
    renderBusiness();
    if (focusSel) { const el = $(focusSel); if (el) el.focus(); }
  }
  const fieldHandlers = {
    focus(def) {
      if (S.focus !== def.id) { S.focus = def.id; say('alex', def.ask); }
    },
    ask(def) {
      const st = S.fields.get(def.id);
      st.value = def.draft;
      st.draft = true;
      say('alex', 'I drafted an answer for ' + def.label + ' from what you have told me. Please review it and save it if it is right.');
      business('#f-' + def.id);
    },
    save(def, value) { saveField(def, value); },
  };
  function saveField(def, value) {
    const st = S.fields.get(def.id);
    const text = String(value).trim();
    if (!text) { st.error = true; business('#f-' + def.id); return; }
    const wasDone = st.saved;
    st.value = text; st.saved = true; st.draft = false; st.error = false;
    const tabBefore = tabStatus(def.tab);
    const c = counts();
    const next = firstOpenField();
    const nextAction = next ? [{ label: 'Take me to ' + next.label, run: () => { S.bizTab = next.tab; setPage('business'); business('#f-' + next.id); } }] : [];
    if (c.reqDone === c.reqTotal && !wasDone && def.req) {
      cheer('all', 'All required items are done. I have what I need to start, and the optional items sharpen my work.', nextAction);
    } else if (tabBefore.kind === 'ok' && !wasDone) {
      cheer('section', def.label + ' saved. ' + TABS.find((t) => t.id === def.tab).label + ' is complete.', nextAction);
    } else if (!wasDone) {
      cheer('saved', 'Saved: ' + def.label + '.' + (next ? ' Next I would like to know about ' + next.label.toLowerCase() + '.' : ''), nextAction);
    } else {
      say('alex', 'Updated: ' + def.label + '.');
    }
    business('#f-' + def.id);
  }
  function letAlexFill() {
    const open = FIELDS.filter((f) => !fieldDone(f.id) && f.draft);
    if (!open.length) { say('alex', 'There is nothing more I can draft yet. I need your answers for the rest.'); return; }
    for (const f of open) { const st = S.fields.get(f.id); st.value = f.draft; st.draft = true; }
    say('alex', 'I drafted ' + open.length + ' answers from what you have told me. Each is marked as a draft. Review and save the ones that are right.');
    const first = open[0];
    S.bizTab = first.tab;
    business('#f-' + first.id);
  }

  function platformCard(p) {
    const st = S.plats.get(p.id);
    const logo = h('span', { class: 'wb-logo', 'aria-hidden': 'true' }, p.icon ? ico(p.icon) : p.mark);
    const status = st.state === 'connected' ? chip('ok', 'check', 'Connected') : st.state === 'soon' ? h('span', { class: 'tag' }, 'Coming soon') : chip('idle', 'link', 'Ready to connect');
    const card = h('div', { class: 'tile wb-plat', 'data-state': st.state, 'data-id': p.id, style: '--brand:' + p.brand });
    const inner = h('div', { class: 'wb-plat-in' }, h('div', { class: 'wb-plat-top' }, logo, h('h3', null, p.name), status));
    if (st.state === 'soon') {
      inner.append(h('p', { class: 'muted small' }, p.note));
    } else {
      inner.append(h('ul', { class: 'wb-sees', 'aria-label': 'What I can see' }, p.sees.map((t) => h('li', null, ico('eye'), t)), p.never.map((t) => h('li', { class: 'never' }, ico('lock'), t))));
      if (st.state === 'connected') {
        inner.append(h('div', { class: 'wb-meta' }, h('span', null, 'Account: ' + p.account), h('span', null, 'Connected ' + (p.since || 'just now')), h('span', null, 'Last verified ' + (p.checked || 'just now'))));
        inner.append(st.confirm
          ? h('div', { class: 'wb-actions' }, h('span', { class: 'wb-note' }, 'Disconnect ' + p.name + '? I will stop seeing it.'), h('button', { type: 'button', class: 'btn small', onclick: () => disconnect(p) }, 'Confirm disconnect'), h('button', { type: 'button', class: 'btn small', onclick: () => { st.confirm = false; renderBusiness(); } }, 'Keep connected'))
          : h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn small', onclick: () => testConnection(p) }, 'Test connection'), h('button', { type: 'button', class: 'btn small', onclick: () => { st.confirm = true; renderBusiness(); } }, 'Disconnect')));
      } else {
        if (st.notice) inner.append(h('div', { class: 'wb-inline', role: 'status' }, st.notice, ' ', h('button', { type: 'button', class: 'btn small', onclick: () => connect(PLATFORMS.find((x) => x.id === p.needs)) }, 'Connect Facebook Page first')));
        inner.append(h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn primary small', disabled: st.busy, onclick: () => connect(p) }, st.busy ? 'Waiting for permission…' : 'Connect ' + p.name)));
      }
    }
    card.append(inner);
    return card;
  }
  function connect(p) {
    const st = S.plats.get(p.id);
    if (p.needs && S.plats.get(p.needs).state !== 'connected') {
      st.notice = p.name + ' is read through your Facebook Page.';
      renderBusiness();
      return;
    }
    st.notice = ''; st.busy = true;
    renderBusiness();
    setTimeout(() => {
      st.busy = false; st.state = 'connected';
      p.since = 'just now'; p.checked = 'just now';
      cheer('connect', p.name + ' is connected. ' + (p.id === 'youtube' ? 'I can now see your channel activity. Viewing only.' : 'I can now see your ' + p.name + ' activity within the limits shown on this card.'));
      renderBusiness();
    }, 1100);
  }
  function disconnect(p) {
    const st = S.plats.get(p.id);
    st.state = 'ready'; st.confirm = false;
    say('alex', p.name + ' is disconnected. I no longer see it.');
    renderBusiness();
  }
  function testConnection(p) {
    p.checked = 'just now';
    say('alex', 'Tested ' + p.name + ': the connection is working.');
    renderBusiness();
  }

  function reviewPanel() {
    const c = counts();
    const missing = reqFields.filter((f) => !fieldDone(f.id));
    const panel = h('div', { class: 'wb-grid' });
    panel.append(h('div', { class: 'tile wb-card' }, h('h3', null, 'Before I start'), missing.length ? h('div', null, h('p', null, c.reqDone + ' of ' + c.reqTotal + ' required items are done. These remain:'), missing.map((f) => h('div', { class: 'wb-li' }, h('span', null, f.label), h('button', { type: 'button', class: 'btn small', onclick: () => { S.bizTab = f.tab; business('#f-' + f.id); } }, 'Go to ' + TABS.find((t) => t.id === f.tab).label)))) : h('p', null, 'All required items are done. I have what I need to start.'),
      h('div', { class: 'wb-actions', style: 'margin-top:8px' }, h('button', { type: 'button', class: 'btn primary', disabled: missing.length > 0, onclick: () => cheer('all', 'I checked what you have told me and I have enough to begin the digital marketing assessment.') }, 'Check I have enough'), h('button', { type: 'button', class: 'btn', disabled: true }, 'Business maturity assessment · Coming soon'))));
    return panel;
  }

  function renderBusiness() {
    const root = $('#v-business');
    const c = counts();
    const tabs = TABS.map((t) => { const s = tabStatus(t.id); return { id: t.id, label: t.label, n: s.done + '/' + s.total, dot: s.kind === 'none' ? '' : s.kind }; });
    const labels = TABS.map((t) => t.label);
    const index = TABS.findIndex((t) => t.id === S.bizTab);
    const head = h('div', { class: 'tile wb-head' }, ring(c.pct, 'Business profile ' + Math.round(c.pct) + ' percent complete', 84),
      h('div', { class: 'text' }, h('h2', null, 'Business profile'), h('p', { class: 'muted' }, 'I work from what you record here. Required items let me start. Optional items sharpen my work.'),
        h('div', { class: 'wb-counts' }, h('span', { class: 'tag wb-req' }, 'Required ' + c.reqDone + ' of ' + c.reqTotal), h('span', { class: 'tag' }, 'Optional ' + c.optDone + ' of ' + c.optTotal)), h('div', { class: 'wb-bar', 'aria-hidden': 'true' }, h('i', { style: '--w:' + Math.round(c.pct) + '%' }))),
      h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn primary next', onclick: () => { const f = firstOpenField(); if (f) { S.bizTab = f.tab; business('#f-' + f.id); } else { S.bizTab = 'review'; renderBusiness(); } } }, 'Continue where you left off', ico('arrowR')), h('button', { type: 'button', class: 'btn', onclick: letAlexFill }, ico('spark'), 'Let me fill what I can')));
    const panel = h('div', { role: 'tabpanel', 'aria-labelledby': 'tab-' + S.bizTab });
    if (S.bizTab === 'accounts') {
      const connected = PLATFORMS.filter((p) => S.plats.get(p.id).state === 'connected').length;
      panel.append(
        h('div', { class: 'wb-journey' }, [['1', 'Authorise', 'You sign in on the platform’s own page and choose what to allow.'], ['2', 'Verify', 'WAOOAW checks the connection daily and shows when it last did.'], ['3', 'I work', 'Within what you allow, and nothing is posted without your approval.']].map((s) => h('div', { class: 'tile wb-jstep' }, h('span', { class: 'no' }, s[0]), h('div', null, h('b', null, s[1]), h('span', null, s[2]))))),
        h('div', { class: 'wb-plats' }, PLATFORMS.map(platformCard)),
        h('p', { class: 'wb-trust' }, ico('lock'), 'WAOOAW keeps the access in a private store and never shows it to me. You can disconnect any account at any time. ' + connected + ' of 3 available accounts are connected.'));
    } else if (S.bizTab === 'review') {
      panel.append(reviewPanel());
    } else {
      const fields = FIELDS.filter((f) => f.tab === S.bizTab);
      panel.append(h('div', { class: 'wb-fields' }, fields.map((f) => fieldCard(f, S.fields.get(f.id), fieldHandlers))));
    }
    root.replaceChildren(
      identStrip('Our Business', 'Tell me about your business, and connect the accounts I should see.'),
      head,
      tabList(tabs, S.bizTab, 'Business profile sections', (id, focus) => { S.bizTab = id; renderBusiness(); if (focus) $('#tab-' + id).focus(); }),
      panel,
      footer(index, TABS.length, labels, (i) => { S.bizTab = TABS[i].id; renderBusiness(); }));
  }

  /* ---------------- Page: Set My Goals ---------------- */
  const GOAL_TABS = [{ id: 'goals', label: 'Goals' }, { id: 'calendar', label: 'Calendar' }, { id: 'advanced', label: 'Advanced view' }];
  const goalHandlers = {
    focus(def) { if (S.focus !== 'g-' + def.id) { S.focus = 'g-' + def.id; say('alex', 'What would you like me to achieve for ' + def.label.toLowerCase() + '?'); } },
    ask(def) { const st = S.goals.get(def.id); st.value = def.draft; st.draft = true; say('alex', 'I suggest a goal for ' + def.label + '. Review it and save it if it is right.'); renderGoals(); },
    save(def, value) {
      const st = S.goals.get(def.id);
      const text = String(value).trim();
      if (!text) { st.error = true; renderGoals(); return; }
      const wasDone = st.saved;
      st.value = text; st.saved = true; st.draft = false; st.error = false;
      const total = [...S.goals.values()].filter((g) => g.saved).length;
      if (!wasDone) cheer(total === SKILLS.length ? 'all' : 'goal', total === SKILLS.length ? 'Every skill now has a goal. I only work from the goals you approved.' : 'Goal saved for ' + def.label + '. ' + total + ' of ' + SKILLS.length + ' goals are set.');
      else say('alex', 'Goal updated for ' + def.label + '.');
      renderGoals();
    },
  };
  function renderGoals() {
    const root = $('#v-goals');
    const set = [...S.goals.values()].filter((g) => g.saved).length;
    const themes = S.weeks.filter((w) => w.theme).length;
    const tabs = GOAL_TABS.map((t) => ({ id: t.id, label: t.label, dot: t.id === 'goals' ? (set === SKILLS.length ? 'ok' : set ? 'part' : '') : '' }));
    const index = GOAL_TABS.findIndex((t) => t.id === S.goalTab);
    const head = h('div', { class: 'tile wb-head' }, ring((set / SKILLS.length) * 100, set + ' of ' + SKILLS.length + ' goals set', 84), h('div', { class: 'text' }, h('h2', null, 'Goals for each skill'), h('p', { class: 'muted' }, 'You see what is included before anything starts. Anything not listed is not part of your plan.')), h('div', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn', onclick: () => { for (const g of SKILLS) { const st = S.goals.get(g.id); if (!st.saved) { st.value = g.draft; st.draft = true; } } say('alex', 'I suggested a goal for each open skill. Review them and save the ones that are right.'); renderGoals(); } }, ico('spark'), 'Ask me to suggest goals')));
    const panel = h('div', { role: 'tabpanel', 'aria-labelledby': 'tab-' + S.goalTab });
    if (S.goalTab === 'goals') {
      panel.append(h('div', { class: 'wb-fields' }, SKILLS.map((g) => fieldCard({ id: 'g-' + g.id, label: g.label, help: g.help, type: 'text', draft: g.draft, req: undefined }, S.goals.get(g.id), { focus: () => goalHandlers.focus(g), ask: () => goalHandlers.ask(g), save: (_d, v) => goalHandlers.save(g, v) }))));
    } else if (S.goalTab === 'calendar') {
      panel.append(
        h('div', { class: 'wb-counters' }, [['Events', 'none yet'], ['Themes', themes ? String(themes) : 'none yet'], ['Posts', 'none yet'], ['Performance', 'none yet']].map((k) => h('div', { class: 'tile wb-counter' }, h('span', { class: 'label' }, k[0]), h('b', null, k[1])))),
        h('div', { class: 'wb-li', style: 'border:0;padding-top:0' }, h('h3', null, 'December 2026'), chip('ok', 'check', 'Ready to run')),
        h('div', { class: 'wb-weeks' }, S.weeks.map((w, i) => h('div', { class: 'tile wb-week' }, h('h3', null, 'Week ' + (i + 1)), h('div', { class: 'theme' }, w.theme ? w.theme : h('span', { class: 'muted' }, 'No theme yet')),
          !w.theme ? h('button', { type: 'button', class: 'btn small', onclick: () => { w.theme = THEMES[i]; say('alex', 'I suggest "' + THEMES[i] + '" as the theme for week ' + (i + 1) + '. It needs your yes.'); renderGoals(); } }, 'Ask me for a theme')
            : w.approved ? chip('ok', 'check', 'Approved')
              : h('div', { class: 'wb-actions' }, chip('wait', 'clock', 'Needs your yes'), h('button', { type: 'button', class: 'btn primary small', onclick: () => { w.approved = true; cheer('approve', 'Week ' + (i + 1) + ' theme approved: ' + w.theme + '.'); renderGoals(); } }, 'Approve'))))));
    } else {
      const lines = ['Included in my plan'].concat(SKILLS.map((g) => '- ' + g.label + ': ' + (S.goals.get(g.id).saved ? S.goals.get(g.id).value : 'goal not set yet')), ['', 'Not included', '- Nothing you turned off.', '', 'Anything not listed here is not part of your plan, and I will not do it.']);
      panel.append(h('p', { class: 'wb-note', style: 'margin-bottom:10px' }, 'Read only. This is the sheet I work from. Change goals in the Goals tab.'), h('pre', { class: 'wb-sheet' }, lines.join('\n')));
    }
    root.replaceChildren(identStrip('Set My Goals', 'Decide what I work towards, and plan the month.'), head, tabList(tabs, S.goalTab, 'Goal sections', (id, focus) => { S.goalTab = id; renderGoals(); if (focus) $('#tab-' + id).focus(); }), panel, footer(index, GOAL_TABS.length, GOAL_TABS.map((t) => t.label), (i) => { S.goalTab = GOAL_TABS[i].id; renderGoals(); }));
  }

  /* ---------------- Page: Tune my performance ---------------- */
  function renderTune() {
    const root = $('#v-tune');
    const toggle = h('label', { class: 'wb-sw' }, h('input', { type: 'checkbox', checked: S.sample, onchange: (e) => { S.sample = e.target.checked; renderTune(); } }), 'Preview with sample results');
    const empty = (icon, text) => h('div', { class: 'wb-empty' }, ico(icon), h('span', null, text));
    const doing = h('div', { class: 'tile wb-card' }, h('h3', null, 'How I am doing'),
      S.sample ? h('div', null, h('div', { class: 'wb-kpis' }, [['12', 'Posts published'], ['4,200', 'People reached'], ['18', 'Enquiries']].map((k) => h('div', { class: 'wb-kpi' }, h('b', null, k[0]), h('span', null, k[1])))), h('div', { class: 'bars', style: 'margin-top:14px', 'aria-hidden': 'true' }, [30, 44, 38, 60, 52, 74, 90].map((v) => h('i', { style: '--h:' + v + '%' }))), h('p', { class: 'wb-note', style: 'margin-top:8px' }, 'Sample results, for illustration only.'))
        : empty('chart', 'Results appear here after your first posts go out.'));
    const openSug = S.suggestions.filter((s) => s.open);
    const sug = h('div', { class: 'tile wb-card' }, h('h3', null, 'Changes I suggest'),
      S.sample && openSug.length ? openSug.map((s) => h('div', { class: 'wb-li' }, h('span', null, s.text), h('span', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn primary small', onclick: () => { s.open = false; cheer('approve', 'Change accepted. I will apply it from the next post.'); renderTune(); } }, 'Accept'), h('button', { type: 'button', class: 'btn small', onclick: () => { s.open = false; renderTune(); } }, 'Not now'))))
        : empty('spark', S.sample ? 'No more suggestions right now.' : 'No changes to suggest yet. They appear after results come in.'));
    const openApp = S.approvals.filter((s) => s.open);
    const wait = h('div', { class: 'tile wb-card' }, h('h3', null, 'Waiting for you'),
      S.sample && openApp.length ? openApp.map((s) => h('div', { class: 'wb-li' }, h('span', null, s.text), h('span', { class: 'wb-actions' }, h('button', { type: 'button', class: 'btn primary small', onclick: () => { s.open = false; cheer('approve', 'Approved. I will publish it as planned.'); renderTune(); } }, 'Approve'), h('button', { type: 'button', class: 'btn small', onclick: () => { s.open = false; renderTune(); } }, 'Not now'))))
        : empty('check', 'Nothing is waiting for your approval.'));
    root.replaceChildren(identStrip('Tune my performance', 'See how I am doing, and decide what changes.', toggle), doing, h('div', { class: 'wb-grid wb-g2', style: 'margin-top:14px' }, sug, wait),
      h('div', { class: 'tile wb-card', style: 'margin-top:14px' }, h('h3', null, 'I work from'), h('div', { class: 'wb-counts' }, h('button', { type: 'button', class: 'btn small', onclick: () => { S.goalTab = 'advanced'; setPage('goals'); } }, ico('doc'), 'Goal sheet'), h('button', { type: 'button', class: 'btn small', onclick: () => { S.goalTab = 'calendar'; setPage('goals'); } }, ico('doc'), 'Events'))));
  }

  /* ---------------- Chrome: nav, rail, toggles, look ---------------- */
  function buildChrome() {
    const nav = $('#nav');
    PAGES.forEach((p, i) => nav.append(h('a', { href: '#' + p.id, 'data-id': p.id, onclick: (e) => { e.preventDefault(); setPage(p.id); } }, h('span', { class: 'num', 'aria-hidden': 'true' }, String(i + 1)), p.label)));
    const rail = $('#rail');
    const stub = (name) => () => say('sys', name + ' is not part of this sketch.');
    rail.append(
      h('button', { type: 'button', onclick: stub('My Agents') }, ico('home'), 'My Agents'),
      h('button', { type: 'button', onclick: stub('Marketplace') }, ico('store'), 'Marketplace'),
      h('button', { type: 'button', onclick: stub('Alerts') }, ico('bell'), 'Alerts'),
      h('button', { type: 'button', onclick: stub('Settings') }, ico('gear'), 'Settings'),
      h('span', { class: 'sp' }),
      h('button', { type: 'button', onclick: () => $('#skin').focus() }, ico('sliders'), 'My look and feel'));
    const wb = $('#wb');
    const tMenu = $('#t-menu'); const tDock = $('#t-dock');
    tMenu.append(ico('panelL')); tDock.append(ico('chat'));
    const flip = (btn, attr) => { const on = wb.dataset[attr] !== 'on'; wb.dataset[attr] = on ? 'on' : 'off'; btn.setAttribute('aria-pressed', String(on)); };
    tMenu.addEventListener('click', () => flip(tMenu, 'menu'));
    tDock.addEventListener('click', () => flip(tDock, 'dock'));
    if (window.matchMedia('(max-width: 900px)').matches) { wb.dataset.dock = 'off'; tDock.setAttribute('aria-pressed', 'false'); }
    const root = document.documentElement;
    const save = () => { try { localStorage.setItem('waooaw-poc2', JSON.stringify({ skin: root.dataset.skin, theme: root.dataset.theme })); } catch (e) { /* storage may be unavailable */ } };
    $('#skin').value = root.dataset.skin; $('#theme').value = root.dataset.theme;
    $('#skin').addEventListener('change', (e) => { root.dataset.skin = e.target.value; save(); });
    $('#theme').addEventListener('change', (e) => { root.dataset.theme = e.target.value; save(); });
    $('#celebrate').addEventListener('change', (e) => { root.dataset.motion = e.target.checked ? 'on' : 'off'; });
    $('#compose').addEventListener('submit', (e) => {
      e.preventDefault();
      const input = $('#compose-input');
      const text = input.value.trim();
      if (!text) return;
      input.value = '';
      say('you', text);
      const def = FIELDS.find((f) => f.id === S.focus);
      if (S.page === 'business' && def && !fieldDone(def.id)) {
        saveField(def, text);
        const next = firstOpenField();
        if (next) { S.bizTab = next.tab; S.focus = next.id; renderBusiness(); say('alex', next.ask); }
      } else say('alex', 'Noted. I will use that when we reach the right section.');
    });
  }

  /* ---------------- Start ---------------- */
  buildChrome();
  say('alex', 'Hello! Thank you for choosing me. I am your Digital Marketing expert and I am really excited to meet you. This is your Trial: I only ask questions and give advice. I do not use paid services, post anywhere or act on your accounts. First, what would you like to call me?');
  retryRow();
  const start = location.hash.slice(1);
  setPage(PAGES.some((p) => p.id === start) ? start : 'who');
})();
