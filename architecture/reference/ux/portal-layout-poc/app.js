// Wireframe behaviour only. Sample data. Shows: look and feel, layout toggles, edit styles, completeness, agent and guide.
(function () {
  'use strict';
  var root = document.documentElement;
  var KEY = 'waooaw-poc2';
  var DEF = { skin: 'pulse', theme: 'dark', accent: '', edit: 'side', dock: 'right', density: null, voice: 'both', motion: true, menu: true, dockOpen: true, sections: 'auto', seen: {} };
  var fresh = function () { return JSON.parse(JSON.stringify(DEF)); };
  var S = fresh();
  var stored = null;
  try { stored = JSON.parse(localStorage.getItem(KEY) || 'null'); Object.assign(S, stored || {}); } catch (e) {}
  if (!stored && window.matchMedia('(max-width: 900px)').matches) S.dockOpen = false;

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var icon = function (n) { return '<svg class="icon" aria-hidden="true"><use href="#i-' + n + '"/></svg>'; };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var narrow = window.matchMedia('(max-width: 900px)');

  // ---------- Sample data ----------
  function business() {
    var G1 = 'Business basics', G2 = 'What you offer', G3 = 'Your customers', G4 = 'Competition', G5 = 'Legal and money';
    return [
      { id: 'b1', group: G1, label: 'Business name', req: 1, status: 'done', value: 'Sharma Sweets and Snacks' },
      { id: 'b2', group: G1, label: 'Website', req: 1, status: 'done', value: 'sharmasweets.example' },
      { id: 'b3', group: G1, label: 'Domain', req: 1, status: 'done', value: 'Food and hospitality' },
      { id: 'b4', group: G1, label: 'Location', req: 1, status: 'done', value: 'Pune, Maharashtra' },
      { id: 'b5', group: G1, label: 'Year started', req: 0, status: 'todo', owner: 'agent', draft: '2012, from your website footer' },
      { id: 'b6', group: G2, label: 'Main offering', req: 1, status: 'done', value: 'Sweets, snacks and gift boxes' },
      { id: 'b7', group: G2, label: 'Price range', req: 1, status: 'todo', owner: 'you', q: 'What price range do your customers usually pay for a gift box?' },
      { id: 'b8', group: G2, label: 'Specialization', req: 1, status: 'todo', owner: 'agent', draft: 'Traditional sweets and festival gift boxes' },
      { id: 'b9', group: G2, label: 'Brand voice', req: 0, status: 'todo', owner: 'agent', draft: 'Warm, family-run, proud of tradition' },
      { id: 'b10', group: G3, label: 'Target customers', req: 1, status: 'done', value: 'Families and office gifting' },
      { id: 'b11', group: G3, label: 'Customer location', req: 1, status: 'todo', owner: 'agent', draft: 'Pune and nearby suburbs' },
      { id: 'b12', group: G3, label: 'Age and gender mix', req: 0, status: 'todo', owner: 'agent', draft: 'Mostly families, 25 to 55' },
      { id: 'b13', group: G3, label: 'Top customer question', req: 0, status: 'done', value: 'Do you deliver on Sundays?' },
      { id: 'b14', group: G4, label: 'Main competitors', req: 1, status: 'todo', owner: 'agent', draft: 'Three sweet shops within 5 km' },
      { id: 'b15', group: G4, label: 'Why customers choose you', req: 1, status: 'done', value: 'Fresh daily, trusted for 12 years' },
      { id: 'b16', group: G4, label: 'Competitor pricing', req: 0, status: 'todo', owner: 'agent', draft: 'Similar, slightly lower on gift boxes' },
      { id: 'b17', group: G5, label: 'Legal form', req: 1, status: 'done', value: 'Proprietorship' },
      { id: 'b18', group: G5, label: 'GST number', req: 1, status: 'todo', owner: 'you', q: 'What is your 15-character GST number?' },
      { id: 'b19', group: G5, label: 'Monthly marketing budget', req: 1, status: 'todo', owner: 'you', q: 'How much would you like to spend on marketing each month?' },
      { id: 'b20', group: G5, label: 'Decision maker contact', req: 0, status: 'todo', owner: 'you', q: 'Who should approve posts when you are away?' }
    ];
  }
  function pricing() {
    var G1 = 'Platform fees', G2 = 'Provider usage', G3 = 'Offers';
    return [
      { id: 'p1', group: G1, label: 'Base monthly fee', req: 1, status: 'done', value: '2,000 rupees per month, GST included' },
      { id: 'p2', group: G1, label: 'Included conversations', req: 1, status: 'done', value: '300 per month' },
      { id: 'p3', group: G1, label: 'Trial length', req: 1, status: 'done', value: '14 days' },
      { id: 'p4', group: G2, label: 'Extra conversation rate', req: 1, status: 'todo', owner: 'agent', draft: '4 rupees per conversation' },
      { id: 'p5', group: G2, label: 'WhatsApp pass-through cost', req: 1, status: 'todo', owner: 'you', q: 'What is the current provider rate for a utility message?' },
      { id: 'p6', group: G2, label: 'Minimum margin guard', req: 1, status: 'done', value: 'At least 25 percent' },
      { id: 'p7', group: G3, label: 'Setup help', req: 0, status: 'todo', owner: 'agent', draft: 'Included for the first month' },
      { id: 'p8', group: G3, label: 'Annual discount', req: 0, status: 'todo', owner: 'agent', draft: '10 percent' }
    ];
  }
  var DATA = {
    business: { agent: 'Alex', noun: 'profile', items: business() },
    pricing: { agent: 'Platform assistant', noun: 'package', items: pricing() }
  };
  var flt = { business: 'all', pricing: 'all' };
  var sec = { business: 0, pricing: 0 };
  var wizardNow = {};
  var celebrated = {};
  var edit = null;      // { key, id }
  var view = 'home';
  var full = null;      // { step }
  var working = {};
  var dismissed = {};
  var cardIdx = new Map();
  var agentMsgs = [];
  var guideMsgs = [];
  var seeded = {};
  var spotOpen = null;

  // ---------- Maths ----------
  function counts(items) {
    var c = { total: items.length, done: 0, reqTotal: 0, reqDone: 0, optTotal: 0, optDone: 0, waiting: 0, attn: 0, draftable: 0 };
    items.forEach(function (i) {
      var done = i.status === 'done';
      if (i.req) { c.reqTotal++; if (done) c.reqDone++; } else { c.optTotal++; if (done) c.optDone++; }
      if (done) c.done++;
      if (i.status === 'waiting') c.waiting++;
      if (i.req && !done) c.attn++;
      if (i.status === 'todo' && i.owner === 'agent') c.draftable++;
    });
    return c;
  }
  function nextAttn(key) {
    var items = DATA[key].items;
    return items.filter(function (i) { return i.req && i.status === 'waiting'; })[0] ||
      items.filter(function (i) { return i.req && i.status === 'todo' && i.owner === 'agent'; })[0] ||
      items.filter(function (i) { return i.req && i.status === 'todo'; })[0] || null;
  }
  function find(key, id) { return DATA[key].items.filter(function (i) { return i.id === id; })[0]; }
  function agentName() { return view === 'pricing' ? DATA.pricing.agent : DATA.business.agent; }
  function keyOfView() { return view === 'pricing' ? 'pricing' : 'business'; }

  // Accent maths, the same guarantee as the real portal: readable text and icon colours for any accent.
  function rgb(h) { h = h.replace('#', ''); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function hex(c) { return '#' + c.map(function (v) { return Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0'); }).join(''); }
  function mix(a, b, t) { var x = rgb(a), y = rgb(b); return hex(x.map(function (v, i) { return v + (y[i] - v) * t; })); }
  function lum(h) { var c = rgb(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  var OWNED = ['--accent', '--on-accent', '--accent-ink', '--bg-wash'];
  function applyAccent() {
    OWNED.forEach(function (p) { root.style.removeProperty(p); });
    if (!S.accent) return;
    var dark = S.theme === 'dark', panel = dark ? '#141f2c' : '#ffffff', a = S.accent, ink = a, i;
    if (dark) { for (i = 0; i < 12 && ratio(a, panel) < 4.5; i++) a = mix(a, '#ffffff', 0.12); ink = a; }
    else { for (i = 0; i < 12 && ratio(ink, panel) < 4.5; i++) ink = mix(ink, '#000000', 0.1); }
    root.style.setProperty('--accent', a);
    root.style.setProperty('--accent-ink', ink);
    root.style.setProperty('--on-accent', ratio(a, '#ffffff') >= ratio(a, '#0b0f14') ? '#ffffff' : '#0b0f14');
    root.style.setProperty('--bg-wash', 'rgb(' + rgb(a).join(' ') + ' / ' + (dark ? 9 : 8) + '%)');
  }

  // Screens may suggest a density; the person's own choice always wins.
  function effDensity() { return S.density || (view === 'pricing' ? 'compact' : 'comfortable'); }
  // A side panel needs about 480px for the list beside it. When the room is tighter (left tabs plus the conversation, or a phone) the pop-up is used for that moment, so nothing scrolls sideways.
  function effEdit() {
    if (S.edit !== 'side') return S.edit;
    if (narrow.matches) return 'modal';
    var main = $('#main');
    if (!main || view === 'home' || full) return 'side';
    var room = main.clientWidth - (sectionMode(keyOfView()) === 'left' ? 216 : 0) - 358;
    return room < 480 ? 'modal' : 'side';
  }
  function effDock() { return narrow.matches ? 'bottom' : S.dock; }

  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }

  // ---------- Parts ----------
  function ring(pct, size, text, color) {
    return '<div class="ring" style="--s:' + size + 'px' + (color ? ';--c:' + color : ';--c:var(--accent-ink,var(--accent))') + '" data-pct="' + pct + '"><svg viewBox="0 0 36 36"><circle class="track" cx="18" cy="18" r="15" pathLength="100"/><circle class="bar" cx="18" cy="18" r="15" pathLength="100"/></svg><div class="center">' + text + '</div></div>';
  }
  function fillRings(scope) {
    $$('.ring', scope).forEach(function (r) {
      var bar = $('.bar', r);
      bar.style.strokeDashoffset = '100';
      requestAnimationFrame(function () { requestAnimationFrame(function () { bar.style.strokeDashoffset = String(100 - Number(r.dataset.pct)); }); });
    });
  }
  function band(c) {
    var w = c.waiting, d = c.done, t = c.total - d - w;
    return '<div class="band" role="img" aria-label="' + d + ' done, ' + w + ' waiting for you, ' + t + ' to do">' +
      (d ? '<i class="b-done" style="--w:' + d + '"></i>' : '') + (w ? '<i class="b-wait" style="--w:' + w + '"></i>' : '') + (t ? '<i class="b-rest" style="--w:' + t + '"></i>' : '') + '</div>';
  }
  function spot(id, title, text) {
    if (S.voice === 'agent') return '';
    return '<span class="lx-spotwrap"><button type="button" class="lx-spot" data-spot="' + id + '" aria-expanded="' + (spotOpen === id) + '" aria-label="Hint: ' + esc(title) + '"><i></i></button>' +
      (spotOpen === id ? '<div class="lx-pop" role="status"><div class="lx-card-top">' + icon('spark') + '<b>Hint</b></div>' + esc(text) + '</div>' : '') + '</span>';
  }
  function chipFor(i) {
    if (i.status === 'done') return '<span class="chip s-done">' + icon('check') + 'Done</span>';
    if (i.status === 'waiting') return '<span class="chip s-wait"><span class="dot"></span>Waiting for you</span>';
    return '<span class="chip s-idle"><span class="dot"></span>To do</span>';
  }
  function actionFor(key, i) {
    var n = DATA[key].agent;
    if (i.status === 'done') return '<button type="button" class="lx-ghost" data-edit="' + key + ':' + i.id + '">' + icon('edit') + ' Edit</button>';
    if (i.status === 'waiting') return '<button type="button" class="btn small primary" data-approve="' + key + ':' + i.id + '">Approve</button>';
    if (i.owner === 'agent') return '<button type="button" class="lx-ask" data-askone="' + key + ':' + i.id + '">' + icon('wand') + 'Ask ' + esc(n) + '</button>';
    return '<button type="button" class="lx-ask you" data-edit="' + key + ':' + i.id + '">' + icon('lock') + 'Only you</button>';
  }

  function table(key, group) {
    var d = DATA[key], f = flt[key];
    var items = d.items.filter(function (i) {
      if (i.group !== group) return false;
      if (f === 'attn') return i.req && i.status !== 'done';
      if (f === 'waiting') return i.status === 'waiting';
      if (f === 'opt') return !i.req && i.status !== 'done';
      return true;
    });
    if (!items.length) return '<div class="lx-gridwrap"><p style="padding:22px" class="muted">Nothing matches in this section. ' + (f === 'attn' ? 'Every required item here is done.' : 'All clear.') + '</p></div>';
    var html = '<div class="lx-gridwrap"><table class="lx-table"><thead><tr><th scope="col">' + (key === 'pricing' ? 'Component' : 'Item') + '</th><th scope="col" class="col-value">Value</th><th scope="col" class="col-need">Need</th><th scope="col">Status</th><th scope="col"><span class="sr">Action</span></th></tr></thead><tbody>';
    items.forEach(function (i) {
      var cls = (i.status === 'waiting' ? 'waiting' : (i.req && i.status !== 'done' ? 'needs' : '')) + (edit && edit.key === key && edit.id === i.id ? ' sel' : '');
      var val = i.value ? esc(i.value) + (i.status === 'waiting' ? '<em>draft</em>' : '') : '<span class="muted">Not added yet</span>';
      html += '<tr data-id="' + i.id + '" data-key="' + key + '" class="' + cls + '"><td><button type="button" class="lx-rowbtn" data-edit="' + key + ':' + i.id + '">' + esc(i.label) + '</button><small class="lx-need-inline">' + (i.req ? 'Required' : 'Optional') + '</small><small class="lx-val-inline">' + (i.value ? esc(i.value) : 'Not added yet') + '</small></td>' +
        '<td class="lx-val col-value">' + val + '</td><td class="col-need"><span class="tag' + (i.req ? ' lx-need-req' : '') + '">' + (i.req ? 'Required' : 'Optional') + '</span></td><td>' + chipFor(i) + '</td><td style="text-align:right">' + actionFor(key, i) + '</td></tr>';
    });
    return html + '</tbody></table></div>';
  }

  // ---------- Sections: tabs (top or left), a select on small screens, or a step-by-step wizard ----------
  function groupsOf(key) {
    var g = [];
    DATA[key].items.forEach(function (i) { if (g.indexOf(i.group) < 0) g.push(i.group); });
    return g;
  }
  function groupStat(key, g) {
    var s = { done: 0, total: 0, waiting: 0, reqLeft: 0, draft: 0 };
    DATA[key].items.forEach(function (i) {
      if (i.group !== g) return;
      s.total++;
      if (i.status === 'done') s.done++;
      if (i.status === 'waiting') s.waiting++;
      if (i.req && i.status !== 'done') s.reqLeft++;
      if (i.status === 'todo' && i.owner === 'agent') s.draft++;
    });
    return s;
  }
  // Auto: a first visit to Our Business is a wizard; afterwards five or more sections go to the left, fewer go on top,
  // and a tight space (the conversation is open, or a phone) falls back to top tabs or a select. Never a sideways scroll.
  function sectionMode(key) {
    var gs = groupsOf(key), m = S.sections;
    if (m === 'wizard' || wizardNow[key]) return 'wizard';
    var room = $('#main') ? $('#main').clientWidth : 1000;
    if (narrow.matches) return m === 'auto' && key === 'business' && !S.seen[key] ? 'wizard' : 'select';
    if (m === 'top') return 'top';
    if (m === 'left') return room < 760 ? 'top' : 'left';
    if (key === 'business' && !S.seen[key]) return 'wizard';
    return gs.length >= 5 && room >= 760 ? 'left' : 'top';
  }
  function sectionNav(key, gs, idx, mode) {
    if (mode === 'select') {
      return '<div class="lx-secsel"><label class="label" for="secsel">Section</label><select id="secsel" data-secsel="' + key + '">' + gs.map(function (g, n) {
        var s = groupStat(key, g); return '<option value="' + n + '"' + (n === idx ? ' selected' : '') + '>' + esc(g) + ' (' + s.done + ' of ' + s.total + ')</option>';
      }).join('') + '</select></div>';
    }
    if (mode === 'wizard') {
      return '<p class="lx-wmobile">Step ' + (idx + 1) + ' of ' + gs.length + ': ' + esc(gs[idx]) + '</p><ol class="lx-wpath" aria-label="Steps">' + gs.map(function (g, n) {
        var s = groupStat(key, g), done = s.done === s.total;
        return '<li class="' + (done ? 'done' : '') + (n === idx ? ' now' : '') + '"><button type="button" data-tab="' + key + ':' + n + '"' + (n === idx ? ' aria-current="step"' : '') + '><span class="lx-wnode">' + (done ? icon('check') : (n + 1)) + '</span><span class="lx-wlabel">' + esc(g) + '</span></button></li>';
      }).join('') + '</ol>';
    }
    return '<div class="lx-tabs lx-tabs-' + mode + '" role="tablist" aria-orientation="' + (mode === 'left' ? 'vertical' : 'horizontal') + '" aria-label="Sections">' + gs.map(function (g, n) {
      var s = groupStat(key, g), on = n === idx;
      return '<button type="button" role="tab" id="tab-' + n + '" aria-selected="' + on + '" tabindex="' + (on ? 0 : -1) + '" data-tab="' + key + ':' + n + '"><span class="lx-tab-label">' + esc(g) + '</span><span class="lx-tab-count">' +
        (s.done === s.total ? icon('check') : s.done + ' of ' + s.total) + (s.waiting ? '<i class="lx-wdot" title="Waiting for you"></i>' : '') + '</span></button>';
    }).join('') + '</div>';
  }
  function wizardFooter(key, gs, idx) {
    var s = groupStat(key, gs[idx]), last = idx === gs.length - 1, n = DATA[key].agent;
    return '<div class="lx-wfoot"><div>' + (idx > 0 ? '<button type="button" class="btn" data-wz="prev">Back</button>' : '') + '</div>' +
      '<p class="small muted">' + (s.reqLeft ? s.reqLeft + ' required here. You can move on, and ' + esc(n) + ' can help.' : 'This section is ready.') + '</p>' +
      '<div style="display:flex;gap:10px;align-items:center"><button type="button" class="lx-ghost" data-wz="skip">Skip to tabs</button><button type="button" class="btn primary next" data-wz="next">' + (last ? 'Finish' : 'Next: ' + esc(gs[idx + 1])) + ' ' + icon('arrow') + '</button></div></div>';
  }

  function progress(key) {
    var d = DATA[key], c = counts(d.items), left = c.total - c.done, n = d.agent;
    var complete = c.reqDone === c.reqTotal;
    var isPricing = key === 'pricing';
    var acts = '';
    if (c.draftable > 0) acts += '<button type="button" class="btn tonal" data-fill="' + key + '">' + icon('wand') + 'Let ' + esc(n) + ' fill what it can (' + c.draftable + ')</button>';
    if (c.waiting > 0) acts += '<button type="button" class="btn" data-approveall="' + key + '">Approve all ' + c.waiting + ' drafts</button>';
    if (isPricing) {
      acts += complete ? '<button type="button" class="btn primary next" data-publish>Publish package</button>' :
        '<button type="button" class="btn" disabled aria-describedby="pub-why">Publish package</button><span class="lx-reason" id="pub-why">' + icon('lock') + (c.reqTotal - c.reqDone) + ' required ' + ((c.reqTotal - c.reqDone) === 1 ? 'item' : 'items') + ' left. The platform needs these before it can publish.</span>';
    } else if (complete) acts += '<span class="chip s-done">' + icon('check') + 'All required items done</span>';
    var sp = spot(key + '-main', 'What do Required and Optional mean?', 'Required items are what ' + n + ' needs before it can start. Optional items make the work sharper. They are counted separately, so you never chase a number.');
    return '<section class="tile lx-progress" aria-label="Progress">' + ring(Math.round(c.done / c.total * 100), 72, c.done + '/' + c.total) +
      '<div class="lx-pg-text"><h2>' + c.done + ' of ' + c.total + ' done, ' + left + ' to go' + sp + '</h2>' +
      '<p class="muted"><b style="color:var(--ink)">' + c.reqDone + ' of ' + c.reqTotal + ' required</b> · ' + c.optDone + ' of ' + c.optTotal + ' optional' +
      (working[key] ? ' · <span class="lx-live"></span> ' + esc(n) + ' is drafting' : '') + '</p>' + band(c) + '</div>' +
      '<div class="lx-pg-actions">' + acts + '</div></section>';
  }
  function filters(key) {
    var c = counts(DATA[key].items), f = flt[key];
    var opt = DATA[key].items.filter(function (i) { return !i.req && i.status !== 'done'; }).length;
    function b(id, label, n) { return '<button type="button" data-flt="' + key + ':' + id + '" aria-pressed="' + (f === id) + '">' + label + (n === null ? '' : '<b>' + n + '</b>') + '</button>'; }
    return '<div class="lx-filters" role="group" aria-label="Filter">' + b('all', 'All', c.total) + b('attn', 'Needs attention', c.attn) + b('waiting', 'Waiting for you', c.waiting) + b('opt', 'Optional left', opt) + '</div>';
  }
  function dataView(key, title, sub) {
    var hint = key === 'pricing' && !S.density ? '<p class="lx-hintline">' + icon('sliders') + ' Compact view is suggested for tables. Your own choice in My look and feel always wins.</p>' : '';
    var gs = groupsOf(key), idx = Math.max(0, Math.min(sec[key] || 0, gs.length - 1)); sec[key] = idx;
    var mode = sectionMode(key), g = gs[idx], st = groupStat(key, g), n = DATA[key].agent;
    var extra = (key === 'pricing' ? '<button type="button" class="btn" data-full>' + icon('plus') + 'Add component (long edit)</button>' : '') +
      (mode !== 'wizard' && key === 'business' ? '<button type="button" class="btn" data-walk="business">Walk me through step by step</button>' : '');
    var fillBtn = st.draft ? '<button type="button" class="btn small tonal" data-fillsec="' + key + ':' + idx + '">' + icon('wand') + 'Let ' + esc(n) + ' fill this section (' + st.draft + ')</button>' : '';
    var head = '<div class="lx-sechead"><div><h2>' + esc(g) + '</h2><p class="small muted">' + st.done + ' of ' + st.total + ' done · ' + (st.reqLeft ? st.reqLeft + ' required left' : 'all required done') + '</p></div>' + fillBtn + '</div>';
    return '<div class="lx-pagehead"><div><h1>' + title + '</h1><p class="muted">' + sub + '</p></div><div class="lx-pg-actions">' + extra + '</div></div>' + progress(key) + filters(key) + hint +
      '<div class="lx-sections lx-sec-' + mode + '" data-mode="' + mode + '">' + sectionNav(key, gs, idx, mode) + '<div class="lx-secpanel" role="' + (mode === 'top' || mode === 'left' ? 'tabpanel' : 'region') + '" aria-label="' + esc(g) + '">' + head +
      '<div class="lx-split" data-open="false"><div>' + table(key, g) + '<div class="lx-below lx-slot-below"></div></div><div class="lx-slot-side"></div></div>' +
      (mode === 'wizard' ? wizardFooter(key, gs, idx) : '') + '</div></div>';
  }

  function homeView() {
    var b = counts(DATA.business.items), p = counts(DATA.pricing.items), left = b.total - b.done;
    var sp = spot('home-main', 'Rings show real progress', 'Rings fill only when something is really done. The glowing button is always your next step.');
    return '<div class="lx-pagehead"><div><h1>Good morning</h1><p class="muted">Here is where your team stands today.</p></div></div>' +
      '<div class="lx-tiles">' +
      '<div class="tile"><p class="label">Waiting for you</p><div class="lx-tile-row"><div class="fig">' + b.waiting + '<small>drafts</small></div>' + (b.waiting ? '<span class="chip s-wait"><span class="dot"></span>Needs you</span>' : '<span class="chip s-done">' + icon('check') + 'All clear</span>') + '</div>' +
      (b.waiting ? '<a class="btn primary next small" href="#business" data-gofilter="business:waiting" style="margin-top:16px">Review now ' + icon('arrow') + '</a>' : '<p class="small muted" style="margin-top:14px">Nothing is waiting on you.</p>') + '</div>' +
      '<div class="tile m-marketing"><p class="label" style="display:flex;align-items:center;gap:6px">Business profile ' + sp + '</p><div class="lx-tile-row"><div><div class="fig">' + b.done + '<small>of ' + b.total + ' done</small></div><p class="small muted" style="margin-top:8px">' + b.reqDone + ' of ' + b.reqTotal + ' required</p></div>' + ring(Math.round(b.done / b.total * 100), 76, Math.round(b.done / b.total * 100) + '%') + '</div></div>' +
      '<div class="tile"><p class="label">Connections</p><div class="lx-tile-row"><div><div class="fig">3<small>of 3 healthy</small></div><p class="small muted" style="margin-top:8px">YouTube, WhatsApp, Email</p></div>' + ring(100, 76, icon('check'), 'var(--accent-ink,var(--accent))') + '</div></div>' +
      '</div>' +
      '<div class="lx-tiles2">' +
      '<article class="tile lift m-marketing"><div class="lx-agent-top"><div class="ident"><div class="badge dma" role="img" aria-label="Digital Marketing Agent"></div><div><h2>Digital Marketing Agent</h2><p class="small muted">Posts, replies and reports for your brand</p></div></div><span class="tag">Hired</span></div>' +
      '<div style="margin:18px 0 6px"><span class="chip s-working"><span class="dot"></span>Working now</span><div class="fig" style="margin-top:14px">42<small>enquiries handled</small></div></div>' +
      '<div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap">' + (left ? '<a class="btn primary next" href="#business">Finish profile (' + left + ' to go) ' + icon('arrow') + '</a>' : '') + '<a class="btn" href="#business">Open</a></div></article>' +
      '<article class="tile lift"><div class="lx-agent-top"><div><p class="label">Staff tool</p><h2>Pricing package</h2><p class="small muted">Components needed before a package can be published</p></div>' + ring(Math.round(p.reqDone / p.reqTotal * 100), 76, p.reqDone + '/' + p.reqTotal) + '</div>' +
      '<p class="small muted" style="margin-top:14px">' + p.reqDone + ' of ' + p.reqTotal + ' required done. The same ring, count and "Ask" chips as every other screen.</p><div style="margin-top:14px"><a class="btn" href="#pricing">Open ' + icon('arrow') + '</a></div></article>' +
      '</div>';
  }

  function fullView() {
    var st = full ? full.step : 1;
    function stepc(n, t) { return '<span class="' + (st === n ? 'on' : '') + '">' + n + '. ' + t + '</span>'; }
    var body = st === 1 ? '<div class="field"><label class="label" for="f1">Component name</label><input type="text" id="f1" value="Extra storage"></div><div class="field"><label class="label" for="f2">Kind</label><select id="f2"><option>Provider usage</option><option>Platform fee</option><option>Offer</option></select></div>' :
      st === 2 ? '<div class="field"><label class="label" for="f3">Rate</label><input type="text" id="f3" placeholder="For example 3 rupees per GB"></div><div class="field"><label class="label" for="f4">Minimum margin</label><input type="text" id="f4" value="25 percent"></div>' :
        '<p>Review: <b>Extra storage</b>, provider usage, minimum margin 25 percent. It joins the package as a required component and the count updates.</p>';
    return '<div class="lx-full"><nav class="lx-crumbs" aria-label="Where you are"><a data-backfull>Pricing package</a><span>/</span><span aria-current="page">New component</span></nav>' +
      '<h1>New component</h1><p class="muted">Long edits open full page, for every skin and every edit style, because a panel makes them harder.</p><div class="lx-steps">' + stepc(1, 'Basics') + stepc(2, 'Rate') + stepc(3, 'Review') + '</div>' +
      '<div class="tile" style="display:grid;gap:16px">' + body + '<div class="acts" style="display:flex;gap:10px">' + (st > 1 ? '<button type="button" class="btn" data-fstep="-1">Back</button>' : '<button type="button" class="btn" data-backfull>Cancel</button>') +
      (st < 3 ? '<button type="button" class="btn primary next" data-fstep="1">Next</button>' : '<button type="button" class="btn primary next" data-fdone>Add component</button>') + '</div></div></div>';
  }

  // ---------- Editor ----------
  function renderEditor() {
    var ed = $('#editor');
    if (!edit) { ed.hidden = true; ed.innerHTML = ''; return; }
    var i = find(edit.key, edit.id), n = DATA[edit.key].agent;
    if (!i) { edit = null; ed.hidden = true; return; }
    var note = i.status === 'done' ? '' :
      i.status === 'waiting' ? '<div class="draftbox"><b>' + esc(n) + ' drafted this.</b> It counts as done only after you approve it.</div>' :
        i.owner === 'agent' ? '<p class="note">' + icon('wand') + '<span>' + esc(n) + ' can draft this from what it already knows. You approve before it counts.</span></p>' :
          '<p class="note">' + icon('lock') + '<span>Only you can add this one. ' + esc(n) + ' will not guess it.</span></p>';
    var acts = i.status === 'waiting' ? '<button type="button" class="btn primary next" data-approve="' + edit.key + ':' + i.id + '">Approve draft</button><button type="button" class="btn" data-save>Save my edit</button>' :
      '<button type="button" class="btn primary next" data-save>Save</button>' + (i.status === 'todo' ? (i.owner === 'agent' ? '<button type="button" class="btn" data-askone="' + edit.key + ':' + i.id + '">' + icon('wand') + ' Ask ' + esc(n) + ' to draft</button>' : '<button type="button" class="btn" data-askme="' + edit.key + ':' + i.id + '">' + icon('chat') + ' Let ' + esc(n) + ' ask me</button>') : '');
    ed.innerHTML = '<header><div><p class="label">' + esc(i.group) + ' · ' + (i.req ? 'Required' : 'Optional') + '</p><h2 id="ed-title">' + esc(i.label) + '</h2></div><button type="button" class="lx-iconbtn" data-closeedit aria-label="Close editor">' + icon('x') + '</button></header>' +
      note + '<div class="field"><label class="label" for="ed-input">Value</label><input type="text" id="ed-input" value="' + esc(i.value || '') + '" placeholder="' + (i.owner === 'you' ? 'Type it here' : 'Type a value') + '"></div>' +
      '<div class="acts">' + acts + '</div><p class="lx-longnote">Quick edit. Long, multi-step edits open full page.</p>';
    ed.hidden = false;
  }
  function parkEditor() { $('#editor-holder').appendChild($('#editor')); }
  function placeEditor() {
    var ed = $('#editor'), modal = $('#modal'), style = effEdit();
    $$('.lx-split').forEach(function (s) { s.dataset.open = 'false'; });
    modal.hidden = true;
    if (!edit || ed.hidden) { $('#t-detail').setAttribute('aria-pressed', 'false'); return; }
    $('#t-detail').setAttribute('aria-pressed', 'true');
    var vw = $('#v-' + view);
    ed.removeAttribute('role'); ed.removeAttribute('aria-modal');
    if (style === 'modal') {
      modal.appendChild(ed); modal.hidden = false; ed.setAttribute('role', 'dialog'); ed.setAttribute('aria-modal', 'true');
    } else if (style === 'below') {
      $('.lx-slot-below', vw).appendChild(ed);
    } else {
      $('.lx-slot-side', vw).appendChild(ed); $('.lx-split', vw).dataset.open = 'true';
    }
  }
  function focusEditor() { var el = $('#ed-input'); if (el) el.focus({ preventScroll: true }); }

  // ---------- Dock: agent, guide, both ----------
  function postAgent(name, text, extra) { agentMsgs.push(Object.assign({ from: 'agent', name: name, text: text }, extra || {})); updateConvo(); }
  function postGuide(text) { guideMsgs.push({ from: 'guide', text: text }); updateConvo(); }

  function guideCards() {
    var key = keyOfView(), d = DATA[key], c = counts(d.items), n = d.agent, cards = [], nx = nextAttn(key);
    var stories = {
      home: 'This is your team at a glance. Rings fill only when something is really done, and the glowing button is your next step.',
      business: n + ' works from this briefing. The more it knows about your business, the better the work. Required items come first.',
      pricing: 'A package can be published only when every required component has a value. Optional ones can wait.'
    };
    cards.push({ id: view + ':story', type: 'Story', text: stories[view] || stories.business });
    if (view !== 'home' && nx) {
      var t = nx.status === 'waiting' ? 'Check ' + n + '\'s draft for "' + nx.label + '" and approve it.' : nx.owner === 'agent' ? '"' + nx.label + '" is next. ' + n + ' can draft it for you.' : '"' + nx.label + '" is next. Only you can add this one.';
      cards.push({ id: key + ':step:' + nx.id, type: 'Step ' + (c.reqDone + 1) + ' of ' + c.reqTotal, text: t, act: { label: nx.status === 'waiting' ? 'Take me there' : 'Open it', open: key + ':' + nx.id } });
    }
    if (view === 'home') {
      var bn = nextAttn('business');
      if (bn) cards.push({ id: 'home:step', type: 'Step', text: 'Your Business profile has ' + counts(DATA.business.items).attn + ' required items left. Start with "' + bn.label + '".', act: { label: 'Go to Our Business', go: 'business' } });
    }
    if (view !== 'home') cards.push({ id: key + ':hint', type: 'Hint', text: 'Tap the wand beside any item to ask ' + n + '. You approve every change, and nothing counts as done until you do.', act: c.draftable ? { label: 'Let ' + n + ' fill what it can', fill: key } : null });
    if (c.reqDone === c.reqTotal && view !== 'home') cards.unshift({ id: key + ':celebrate', type: 'Nice work', cls: 'celebrate', text: 'Every required item is done. ' + (key === 'pricing' ? 'The package can be published.' : n + ' has what it needs to start.') });
    return cards.filter(function (x) { return !dismissed[x.id]; });
  }
  function renderGuideStrip() {
    var slot = $('#guide-slot');
    if (S.voice !== 'both') { slot.innerHTML = ''; return; }
    var cards = guideCards();
    if (!cards.length) { slot.innerHTML = '<div class="lx-showtips"><button type="button" class="lx-ghost" data-showtips>' + icon('spark') + ' Show tips again</button></div>'; return; }
    var idx = (cardIdx.get(view) || 0) % cards.length, c = cards[idx];
    slot.innerHTML = '<div class="lx-card ' + (c.cls || '') + '" role="region" aria-label="Guide tip"><div class="lx-card-top">' + icon('spark') + '<b>' + esc(c.type) + '</b><span>' + (idx + 1) + ' of ' + cards.length + '</span><button type="button" class="lx-ghost" data-dismiss="' + esc(c.id) + '" aria-label="Dismiss tip">' + icon('x') + '</button></div><p>' + esc(c.text) + '</p><div class="lx-card-actions">' +
      (c.act ? '<button type="button" class="btn small tonal" ' + (c.act.open ? 'data-edit="' + c.act.open + '"' : c.act.go ? 'data-go="' + c.act.go + '"' : 'data-fill="' + c.act.fill + '"') + '>' + esc(c.act.label) + '</button>' : '') +
      (cards.length > 1 ? '<button type="button" class="btn small" data-nexttip>Next tip</button>' : '') + '</div></div>';
  }
  function guideChips() {
    var n = agentName();
    return [['What is this page?', 'story'], ['What should I do next?', 'next'], ['What does Required mean?', 'req'], ['How does ' + n + ' help?', 'help']];
  }
  function guideAnswer(kind) {
    var cards = guideCards(), key = keyOfView(), n = DATA[key].agent, nx = nextAttn(key);
    if (kind === 'story') return cards.filter(function (c) { return /story$/.test(c.id); }).map(function (c) { return c.text; })[0] || 'This page shows real progress and your next step.';
    if (kind === 'next') return view === 'home' ? 'Your Business profile has the most left to do. Open Our Business.' : nx ? (nx.status === 'waiting' ? 'Approve ' + n + '\'s draft for "' + nx.label + '".' : '"' + nx.label + '" is next. ' + (nx.owner === 'agent' ? n + ' can draft it.' : 'Only you can add it.')) : 'Every required item is done. Nothing is waiting on you.';
    if (kind === 'req') return 'Required items are what ' + n + ' needs before it can start. Optional items are extras. They are counted separately.';
    return n + ' can draft many items from what it already knows, and ask you for the rest. You approve each one.';
  }
  function updateDock() {
    var n = agentName();
    $('#dock-title').textContent = S.voice === 'guide' ? 'Guide' : S.voice === 'both' ? n + ' + Guide' : n;
    var badge = $('#dock-badge');
    badge.classList.toggle('dma', S.voice !== 'guide' && view !== 'pricing');
    badge.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-spark"/></svg>';
    $$('[data-voice]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.voice === S.voice)); });
    var chips = $('#chips');
    chips.innerHTML = S.voice === 'guide' ? guideChips().map(function (c) { return '<button type="button" data-q="' + c[1] + '">' + esc(c[0]) + '</button>'; }).join('') : '';
    chips.hidden = S.voice !== 'guide';
    $('#composer').hidden = S.voice === 'guide';
    $('#cardsonly').hidden = S.voice !== 'guide';
    renderGuideStrip();
    updateConvo();
  }
  function updateConvo() {
    var box = $('#convo'), msgs = S.voice === 'guide' ? guideMsgs : agentMsgs;
    box.innerHTML = msgs.map(function (m) {
      if (m.from === 'me') return '<div class="msg me"><p class="who">You</p>' + esc(m.text) + '</div>';
      if (m.from === 'guide') return '<div class="msg guide"><p class="who">' + icon('spark') + 'Guide</p>' + esc(m.text) + '</div>';
      return '<div class="msg"><p class="who">' + (m.live ? '<span class="lx-live"></span>' : '') + esc(m.name) + '</p>' + esc(m.text) + '</div>';
    }).join('');
    box.scrollTop = box.scrollHeight;
    var waiting = counts(DATA.business.items).waiting + counts(DATA.pricing.items).waiting;
    $('#launcher-live').hidden = !waiting;
  }
  function seedFor(v) {
    var n = v === 'pricing' ? DATA.pricing.agent : DATA.business.agent;
    if (!seeded['a:' + n]) { seeded['a:' + n] = 1; postAgent(n, v === 'pricing' ? 'I can suggest rates for the open components. You decide what goes into the package.' : 'Good morning. I replied to 12 enquiries overnight. I will not publish anything until you approve it.'); }
    if (!seeded['g:' + v]) {
      seeded['g:' + v] = 1;
      guideMsgs.push({ from: 'guide', text: guideAnswer('story') });
    }
  }

  // ---------- Actions ----------
  function setStatus(key, id, status, value) {
    var i = find(key, id); if (!i) return;
    i.status = status; if (value !== undefined) i.value = value;
  }
  function checkCelebrate(key) {
    var c = counts(DATA[key].items);
    if (c.reqDone === c.reqTotal && !celebrated[key]) {
      celebrated[key] = true;
      toast(key === 'pricing' ? 'All required components done. Ready to publish.' : 'All required items done. ' + DATA[key].agent + ' can start.');
      if (S.voice === 'guide') postGuide('All required items are done. ' + (key === 'pricing' ? 'The package can be published.' : DATA[key].agent + ' has what it needs to start.'));
    }
  }
  function toast(text) {
    var t = document.createElement('div'); t.className = 'lx-toast'; t.setAttribute('role', 'status'); t.innerHTML = icon('check') + esc(text);
    document.body.appendChild(t); setTimeout(function () { t.remove(); }, 3200);
  }
  function fill(key, only, group) {
    var d = DATA[key];
    var targets = d.items.filter(function (i) { return i.status === 'todo' && i.owner === 'agent' && (!only || i.id === only) && (!group || i.group === group); });
    if (!targets.length || working[key]) return;
    working[key] = true;
    postAgent(d.agent, 'On it. I will draft ' + targets.length + ' item' + (targets.length > 1 ? 's' : '') + ' and show them for your approval.', { live: true });
    renderAll();
    setTimeout(function () {
      targets.forEach(function (i) { i.status = 'waiting'; i.value = i.draft; });
      working[key] = false;
      postAgent(d.agent, 'Done drafting ' + targets.length + '. They are marked Waiting for you. Approve each one or change it. Nothing counts until you do.');
      renderAll();
    }, 1100);
  }
  function openEdit(key, id) {
    var it = find(key, id); if (it) sec[key] = Math.max(0, groupsOf(key).indexOf(it.group));
    edit = { key: key, id: id };
    renderAll();
    focusEditor();
  }
  function closeEdit() { edit = null; renderAll(); }
  function gotoSection(key, n, focusTab) {
    var last = groupsOf(key).length - 1;
    sec[key] = Math.max(0, Math.min(n, last)); edit = null; renderAll();
    if (focusTab) { var t = $('#tab-' + sec[key]); if (t) t.focus(); }
    $('#main').scrollTop = 0;
  }
  function wizardStep(key, how) {
    var last = groupsOf(key).length - 1;
    if (how === 'prev') { gotoSection(key, sec[key] - 1); return; }
    if (how === 'next' && sec[key] < last) { gotoSection(key, sec[key] + 1); return; }
    S.seen[key] = true; wizardNow[key] = false; save(); sec[key] = 0; edit = null; renderAll();
    toast(how === 'next' ? 'Walked through every section. Tabs are here whenever you come back.' : 'Skipped to tabs. You can walk through again any time.');
  }
  function onResizeMode() {
    var cur = $('.lx-sections')[0]; if (!cur || full) return;
    var m = sectionMode(keyOfView()); if (cur.dataset.mode !== m) renderAll();
  }

  // ---------- Rendering ----------
  function renderView() {
    parkEditor();
    var v = full ? 'full' : view;
    $$('.lx-view').forEach(function (el) { el.classList.toggle('active', el.id === 'v-' + v); });
    if (full) $('#v-full').innerHTML = fullView();
    else if (view === 'home') $('#v-home').innerHTML = homeView();
    else if (view === 'business') $('#v-business').innerHTML = dataView('business', 'Our Business', 'What your agent needs to know about your business. Required first, optional to sharpen it.');
    else $('#v-pricing').innerHTML = dataView('pricing', 'Pricing package', 'Everything a package needs before it can be published.');
    renderEditor(); placeEditor(); fillRings($('#v-' + v));
  }
  function renderRail() {
    var c = counts(DATA.business.items);
    var el = $('#rail-count'); el.textContent = c.attn; el.hidden = !c.attn;
    $$('[data-nav]').forEach(function (a) { if (a.dataset.nav === view) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
    $('#crumb').textContent = 'Customer portal / ' + $('#v-' + view).dataset.title + (full ? ' / New component' : '');
  }
  function renderAll() { renderView(); renderRail(); applyAttrs(); updateDock(); }

  function applyAttrs() {
    root.dataset.skin = S.skin; root.dataset.theme = S.theme;
    root.dataset.editstyle = effEdit(); root.dataset.dock = effDock(); root.dataset.density = effDensity();
    root.dataset.menu = S.menu ? 'on' : 'off'; root.dataset.dockopen = S.dockOpen ? 'on' : 'off'; root.dataset.motion = S.motion ? 'on' : 'off';
    applyAccent();
    $$('[data-k]').forEach(function (b) {
      var cur = b.dataset.k === 'density' ? effDensity() : S[b.dataset.k];
      b.setAttribute('aria-pressed', String(String(cur) === b.dataset.v));
    });
    $$('#accents [data-accent]').forEach(function (b) { b.setAttribute('aria-pressed', String((S.accent || '') === b.dataset.accent)); });
    var preset = $$('#accents [data-accent]').some(function (b) { return b.dataset.accent && b.dataset.accent === S.accent; });
    $('.custom-colour').dataset.active = String(!!S.accent && !preset);
    $('#motion-off').checked = !S.motion;
    $('#t-menu').setAttribute('aria-pressed', String(S.menu));
    $('#t-dock').setAttribute('aria-pressed', String(S.dockOpen));
    $('#launcher').hidden = S.dockOpen;
    var dm = $('#dock-move'); var bottom = effDock() === 'bottom';
    dm.innerHTML = icon(bottom ? 'panel-right' : 'panel-bottom'); dm.setAttribute('aria-label', bottom ? 'Move conversation to the right' : 'Move conversation to the bottom');
    $('#density-note').textContent = S.density ? 'Your choice applies to every screen.' : 'No choice yet. Screens suggest a density; this page suggests ' + effDensity() + '.';
  }

  // ---------- Events ----------
  document.addEventListener('click', function (e) {
    var t = e.target, el;
    if ((el = t.closest('[data-k]'))) {
      var k = el.dataset.k, v = el.dataset.v;
      S[k] = v; if (k === 'skin') S.accent = '';
      save(); renderAll(); return;
    }
    if ((el = t.closest('#accents [data-accent]'))) { S.accent = el.dataset.accent; save(); renderAll(); return; }
    if ((el = t.closest('[data-voice]'))) { S.voice = el.dataset.voice; save(); spotOpen = null; seedFor(view); renderAll(); return; }
    if ((el = t.closest('[data-approveall]'))) {
      var k2 = el.dataset.approveall, n = 0;
      DATA[k2].items.forEach(function (i) { if (i.status === 'waiting') { i.status = 'done'; n++; } });
      postAgent(DATA[k2].agent, 'Thank you. ' + n + ' approved and recorded.'); checkCelebrate(k2); renderAll(); return;
    }
    if ((el = t.closest('[data-approve]'))) {
      var p = el.dataset.approve.split(':'); setStatus(p[0], p[1], 'done'); checkCelebrate(p[0]);
      if (edit && edit.id === p[1]) edit = null;
      renderAll(); return;
    }
    if ((el = t.closest('[data-askone]'))) { var q = el.dataset.askone.split(':'); fill(q[0], q[1]); return; }
    if ((el = t.closest('[data-askme]'))) {
      var r = el.dataset.askme.split(':'), it = find(r[0], r[1]);
      if (S.voice === 'guide') { S.voice = 'both'; save(); }
      if (!S.dockOpen) S.dockOpen = true;
      postAgent(DATA[r[0]].agent, it.q || 'What should I put for ' + it.label + '?'); renderAll(); return;
    }
    if ((el = t.closest('[data-fillsec]'))) { var fs2 = el.dataset.fillsec.split(':'); fill(fs2[0], null, groupsOf(fs2[0])[Number(fs2[1])]); return; }
    if ((el = t.closest('[data-fill]'))) { fill(el.dataset.fill); return; }
    if ((el = t.closest('[data-tab]'))) { var tb = el.dataset.tab.split(':'); gotoSection(tb[0], Number(tb[1])); return; }
    if ((el = t.closest('[data-wz]'))) { wizardStep(keyOfView(), el.dataset.wz); return; }
    if ((el = t.closest('[data-walk]'))) { wizardNow[el.dataset.walk] = true; sec[el.dataset.walk] = 0; edit = null; renderAll(); return; }
    if ((el = t.closest('[data-flt]'))) { var f = el.dataset.flt.split(':'); if (Object.prototype.hasOwnProperty.call(flt, f[0])) flt[f[0]] = f[1]; renderAll(); return; }
    if ((el = t.closest('[data-gofilter]'))) { var g = el.dataset.gofilter.split(':'); if (Object.prototype.hasOwnProperty.call(flt, g[0])) flt[g[0]] = g[1]; return; }
    if (t.closest('[data-closeedit]')) { closeEdit(); return; }
    if (t.closest('[data-save]')) {
      var v2 = $('#ed-input').value.trim();
      if (!v2) { $('#ed-input').focus(); return; }
      setStatus(edit.key, edit.id, 'done', v2); var kk = edit.key; edit = null; checkCelebrate(kk); renderAll(); return;
    }
    if ((el = t.closest('[data-edit]'))) { var e2 = el.dataset.edit.split(':'); openEdit(e2[0], e2[1]); return; }
    var row = t.closest('tr[data-id]');
    if (row && !t.closest('button')) { openEdit(row.dataset.key, row.dataset.id); return; }
    if ((el = t.closest('[data-spot]'))) { spotOpen = spotOpen === el.dataset.spot ? null : el.dataset.spot; renderView(); return; }
    if (spotOpen && !t.closest('.lx-pop')) { spotOpen = null; renderView(); }
    if ((el = t.closest('[data-dismiss]'))) { dismissed[el.dataset.dismiss] = true; renderGuideStrip(); return; }
    if (t.closest('[data-nexttip]')) { cardIdx.set(view, (cardIdx.get(view) || 0) + 1); renderGuideStrip(); return; }
    if (t.closest('[data-showtips]')) { dismissed = {}; renderGuideStrip(); return; }
    if ((el = t.closest('[data-go]'))) { location.hash = '#' + el.dataset.go; return; }
    if ((el = t.closest('[data-q]'))) {
      var kind = el.dataset.q, label = $$('#chips button').filter(function (b) { return b.dataset.q === kind; })[0].textContent;
      guideMsgs.push({ from: 'me', text: label }); postGuide(guideAnswer(kind)); return;
    }
    if (t.closest('[data-full]')) { full = { step: 1 }; renderAll(); return; }
    if (t.closest('[data-backfull]')) { full = null; renderAll(); return; }
    if ((el = t.closest('[data-fstep]'))) { full.step += Number(el.dataset.fstep); renderView(); return; }
    if (t.closest('[data-fdone]')) {
      DATA.pricing.items.push({ id: 'p9', group: 'Provider usage', label: 'Extra storage', req: 1, status: 'done', value: 'Added just now' });
      celebrated.pricing = false; full = null; toast('Component added. The count updated.'); renderAll(); return;
    }
    if (t.closest('[data-publish]')) { toast('Publishing needs your approval. This is a wireframe.'); return; }
    if (t.closest('#modal') && t.id === 'modal') { closeEdit(); return; }
  });

  $('#t-menu').addEventListener('click', function () { S.menu = !S.menu; save(); applyAttrs(); });
  $('#t-dock').addEventListener('click', function () { S.dockOpen = !S.dockOpen; save(); applyAttrs(); });
  $('#launcher').addEventListener('click', function () { S.dockOpen = true; save(); applyAttrs(); });
  $('#dock-close').addEventListener('click', function () { S.dockOpen = false; save(); applyAttrs(); });
  $('#dock-move').addEventListener('click', function () { S.dock = effDock() === 'bottom' ? 'right' : 'bottom'; save(); applyAttrs(); });
  $('#t-detail').addEventListener('click', function () {
    if (edit) { closeEdit(); return; }
    var key = keyOfView(); if (view === 'home') return;
    var nx = nextAttn(key) || DATA[key].items[0]; openEdit(key, nx.id);
  });
  $('#open-look').addEventListener('click', function (e) {
    e.stopPropagation(); var l = $('#look'); l.hidden = !l.hidden; this.setAttribute('aria-expanded', String(!l.hidden));
  });
  $('#look-close').addEventListener('click', function () { $('#look').hidden = true; $('#open-look').setAttribute('aria-expanded', 'false'); $('#open-look').focus(); });
  document.addEventListener('pointerdown', function (e) {
    var l = $('#look');
    if (!l.hidden && !e.target.closest('#look') && !e.target.closest('#open-look')) { l.hidden = true; $('#open-look').setAttribute('aria-expanded', 'false'); }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (!$('#look').hidden) { $('#look-close').click(); return; }
    if (spotOpen) { spotOpen = null; renderView(); return; }
    if (edit) closeEdit();
  });
  $('#accent-custom').addEventListener('input', function (e) { S.accent = e.target.value.toLowerCase(); save(); renderAll(); });
  $('#motion-off').addEventListener('change', function (e) { S.motion = !e.target.checked; save(); applyAttrs(); });
  $('#reset-look').addEventListener('click', function () { S = fresh(); wizardNow = {}; save(); renderAll(); });
  $('#reset-data').addEventListener('click', function () {
    DATA.business.items = business(); DATA.pricing.items = pricing(); S.seen = {}; wizardNow = {}; sec = { business: 0, pricing: 0 }; save(); celebrated = {}; edit = null; full = null; dismissed = {}; agentMsgs = []; guideMsgs = []; seeded = {}; seedFor(view); renderAll();
  });
  $('#composer').addEventListener('submit', function (e) {
    e.preventDefault(); var inp = $('#composer-input'), v = inp.value.trim(); if (!v) return;
    inp.value = ''; agentMsgs.push({ from: 'me', text: v }); updateConvo();
    var n = agentName();
    setTimeout(function () { postAgent(n, 'Noted. I will prepare that and show it for your approval before anything changes.'); }, 600);
  });
  $('#editor').addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.id === 'ed-input') { e.preventDefault(); var b = $('[data-save]'); if (b) b.click(); } });
  narrow.addEventListener('change', function () { renderAll(); });
  var rz; window.addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(onResizeMode, 120); });
  document.addEventListener('change', function (e) { if (e.target.id === 'secsel') gotoSection(e.target.dataset.secsel, Number(e.target.value)); });
  document.addEventListener('keydown', function (e) {
    var tab = e.target.closest && e.target.closest('[role="tab"]'); if (!tab) return;
    var vert = tab.parentNode.getAttribute('aria-orientation') === 'vertical', key = keyOfView(), cur = sec[key], k = e.key, n = null;
    if (k === (vert ? 'ArrowDown' : 'ArrowRight')) n = cur + 1;
    else if (k === (vert ? 'ArrowUp' : 'ArrowLeft')) n = cur - 1;
    else if (k === 'Home') n = 0; else if (k === 'End') n = groupsOf(key).length - 1;
    if (n === null) return; e.preventDefault(); gotoSection(key, n, true);
  });

  function route() {
    var name = (location.hash || '#home').slice(1);
    if (['home', 'business', 'pricing'].indexOf(name) < 0) name = 'home';
    view = name; full = null; edit = null; spotOpen = null; seedFor(view); renderAll(); $('#main').scrollTop = 0;
  }
  window.addEventListener('hashchange', route);
  route();
})();
