/* Shared engine for specimens A, B and C: state, surfaces, composer, rights, preferences.
   Variants only decide layout and navigation (W.cfg hooks). Everything is local and synthetic; nothing leaves the page. */
(() => {
  const F = window.FIX, $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const Q = new URLSearchParams(location.search);
  const store = { get(k) { try { return localStorage.getItem('wc232.' + k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem('wc232.' + k, v); } catch (e) { /* storage may be blocked */ } } };
  const W = window.W = { cfg: {}, surfaces: {}, F };
  const IC = { attach: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M21 11l-8.5 8.5a5 5 0 0 1-7-7L14 4a3.5 3.5 0 0 1 5 5l-8.5 8.5a2 2 0 0 1-3-3L15 7"/></svg>', mic: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>', send: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M3 11l18-8-8 18-2-8z"/></svg>', stop: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M8 3h8l5 5v8l-5 5H8l-5-5V8z"/><path d="M9 9l6 6M15 9l-6 6"/></svg>' }; W.IC = IC;
  let S, timers = [];
  const later = (fn, ms) => { const t = setTimeout(fn, ms); timers.push(t); return t; };
  const prefs = { theme: Q.get('theme') || store.get('theme') || 'dark', skin: Q.get('skin') || store.get('skin') || 'pulse', lang: Q.get('lang') || store.get('lang') || 'en', motion: Q.get('motion') || store.get('motion') || 'system', density: store.get('density') || 'comfortable' };
  const T = k => (F.i18n[prefs.lang] && F.i18n[prefs.lang][k]) || F.i18n.en[k] || k;
  W.T = T; W.esc = esc; W.prefs = prefs;
  const reduced = () => prefs.motion === 'reduce' || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clock = () => new Date().toTimeString().slice(0, 5);
  const doneCount = () => F.tiles.filter(t => S.tiles[t.id] === 'done').length;
  const tileOf = id => F.tiles.find(t => t.id === id);
  const live = m => { const l = $('#live'); if (l) l.textContent = m; };
  W.announce = live;

  /* ---------- state ---------- */
  function fresh(stage) {
    const n = { visitor: 0, profiling: 3, complete: 6, employed: 6 }[stage];
    S = {
      stage, emp: stage === 'employed' ? 'employed' : stage === 'visitor' ? 'visitor' : 'profiling',
      tiles: Object.fromEntries(F.tiles.map((t, i) => [t.id, i < n ? 'done' : 'todo'])), stageOf: null, sel: null,
      hire: { step: 'idle', consent: false, welcomed: stage === 'employed', when: null }, fit: 'suitable', profileVer: 1,
      ver: 2, accepted: null, scope: null, revision: false, cmp: false, authority: 'active', stopped: false, ended: false,
      insight: 'open', repeats: 0, lessons: F.lessons.map(l => ({ ...l, corr: null })), receipts: [], exportSt: null,
      net: S ? S.net : 'online', inference: S ? S.inference : 'up', sim: S ? S.sim : 'normal',
      draft: S ? S.draft : '', att: S ? S.att : [], ctx: null, msgs: [], mid: 0, inflight: false, view: 'today', why: null, wa: { stop: false, log: [] }, from: null, modal: null
    };
    timers.forEach(clearTimeout); timers = [];
    const hello = (m, o) => say('dimap', m, o);
    if (stage === 'visitor') hello('Hello, I am DiMaP, a digital marketing professional. Tell me a little about your business and I will start building a picture. It is free, and nothing here needs payment.');
    if (stage === 'profiling') { hello('Welcome back. We have understood 3 of 6 parts of your business so far. Pick any piece, or just tell me more.'); say('me', 'हमें वीकडे बुकिंग बढ़ानी है, वीकेंड तो पहले ही भरे रहते हैं।'); say('dimap', 'Understood: weekends are full, weekdays have room. I will keep that in mind for goals.'); }
    if (stage === 'complete') hello('Your business picture is complete. I have a profile and a package suggestion ready. Review it whenever you like.', { link: ['profile', 'Open our profile'] });
    if (stage === 'employed') { hello('Good morning. Our bridal campaign is taking shape. One creative needs your review and I found an opportunity for weekday bookings.', { link: ['creative', 'Review bridal creative v2'], card: 'creative' }); say('me', 'हमें वीकडे बुकिंग बढ़ानी है, वीकेंड तो पहले ही भरे रहते हैं।', { meta: 'Original Hindi, kept as written' }); say('dimap', 'Noted. That is the basis of the weekday trial idea.', { card: 'insight' }); }
    S.view = stage === 'profiling' ? 'understanding' : stage === 'complete' ? 'profile' : 'today';
    S.msgs.forEach(m => m.st = 'sent');
  }
  function say(who, text, o = {}) { S.msgs.push({ id: ++S.mid, who, text, st: o.st || 'sent', ...o }); }
  W.state = () => S;
  W.scenario = name => { fresh(name); W.refresh(); W.go(S.view, { quiet: true }); live('Stage reset: ' + name); };
  const authOK = () => S.authority === 'active' && !S.stopped && !S.ended;

  /* ---------- navigation ---------- */
  W.nav = ['today', 'understanding', 'profile', 'plan', 'creative', 'results', 'learning', 'whatsapp', 'rights'];
  W.go = (view, o = {}) => { S.view = view; S.why = o.why || null; W.refresh(); if (W.cfg.onGo) W.cfg.onGo(view, o); };
  W.attention = () => {
    if (S.emp !== 'employed') return doneCount() < 6 ? [{ label: 'Continue free profiling: ' + doneCount() + ' of 6', view: 'understanding' }] : [{ label: 'Review profile and package suggestion', view: 'profile' }];
    const a = [];
    if (S.accepted !== S.ver) a.push({ label: 'Creative v' + S.ver + ' awaits your review', view: 'creative' });
    else if (!S.scope) a.push({ label: 'v' + S.ver + ' accepted. Publishing scope not yet confirmed', view: 'creative' });
    if (S.insight === 'open') a.push({ label: 'Proposal: weekday bridal trial', view: 'today' });
    return a;
  };
  W.point = (label, kind, id) => { S.ctx = { label, kind, id }; renderComposerCtx(); if (W.cfg.onPoint) W.cfg.onPoint(label); live('Discussing ' + label); };

  /* ---------- surfaces ---------- */
  const lock = (t, b) => `<div class="card"><h1>${t}</h1><p class="muted">${b}</p><p><span class="chip">Available after hire</span></p><button class="btn primary" data-go="hire">${T('hire')}</button> <small class="muted">You keep everything learned so far.</small></div>`;
  const banners = () => (S.ended ? '<div class="banner bad" role="status"><b>Employment ended.</b> Work is stopped; your data rights remain open.</div>' : S.stopped ? '<div class="banner bad" role="status"><b>Emergency stop in effect</b> since ' + S.stopAt + '. No new work, reasoning or delivery.</div>' : S.authority === 'paused' ? '<div class="banner warn" role="status"><b>Paused.</b> DiMaP will not start new work until you resume.</div>' : S.authority === 'revoked' ? '<div class="banner bad" role="status"><b>Authority revoked.</b> DiMaP cannot read or propose.</div>' : '') + (S.net === 'offline' ? '<div class="banner warn" role="status">You are offline. Showing last known state. Changes cannot be saved.</div>' : '') + (S.from ? `<div class="banner" role="status">${esc(S.from)}</div>` : '') + (S.why ? `<div class="banner" role="status">Opened because ${esc(S.why)}. <button class="btn quiet" data-act="dismiss-why">Dismiss</button></div>` : '');
  const S_ = W.surfaces;

  S_.home = () => `<h1>${T('home')}</h1><p class="muted">Signed-in home (shared shell: My professionals, Marketplace, Alerts, Settings)</p>
    <button class="card flat" style="width:100%;text-align:start;display:block" data-act="open-professional"><div class="row"><div class="avatar">D</div><div><b>DiMaP</b> <small>${F.persona.full}</small><br><small>${F.business} · ${S.emp === 'employed' ? 'Employed' : S.emp === 'profiling' ? 'Free profiling' : 'Not started'}</small></div><span class="sp"></span>${W.attention().length ? '<span class="chip st-wait">' + W.attention().length + ' need you</span>' : ''}</div></button>
    <div class="card flat"><b>Marketplace</b><p class="muted">Other professionals are outside this specimen.</p></div>`;

  S_.today = () => {
    if (S.emp === 'visitor') return `<div class="card"><span class="label">Free · no payment</span><h1>Meet DiMaP, your Digital Marketing Professional</h1><p>Start with a conversation about your business. DiMaP builds a living picture of it, finds your marketing opportunities and suggests the package that fits. Hiring is optional, available at any moment, and never restarts what you have done.</p><div class="row"><button class="btn primary" data-act="start-free">${T('free')}</button><button class="btn" data-go="hire">${T('hire')}</button><button class="btn quiet" data-go="rights">${T('data')}</button></div></div>
      <div class="grid2"><div class="card flat"><h3>What you get free</h3><ul><li>A picture of your business, piece by piece</li><li>A marketing profile with honest uncertainty</li><li>A suggested package and why</li></ul></div><div class="card flat"><h3>What hiring adds</h3><ul><li>Weekly plan, creative and review</li><li>Results and learning in context</li><li>Same induction, no repeated questions</li></ul></div></div>`;
    if (S.emp === 'profiling') return `<div class="card"><h1>Welcome back</h1><p>${doneCount()} of 6 parts understood. ${doneCount() === 6 ? 'Your profile is ready.' : 'Continue where you stopped.'}</p><div class="row"><button class="btn primary" data-go="${doneCount() === 6 ? 'profile' : 'understanding'}">${doneCount() === 6 ? 'Open profile' : 'Continue profiling'}</button><button class="btn" data-go="hire">${T('hire')}</button></div></div>`;
    const ins = S.insight === 'open' ? `<div class="card" id="insight"><span class="label">DiMaP noticed · proactive</span><h3>Weekday bookings have room to grow</h3>${S.repeats ? '<p><span class="chip st-info">Same event seen ' + (S.repeats + 1) + ' times, merged, no new alert</span></p>' : ''}<p>Weekday trial enquiries: 3 against 1 the week before. Weekend slots are full. <small>Small sample, correlation only (illustrative).</small></p><p><b>Proposed, not authorised, not executed:</b> a weekday bridal-trial offer announced in Wednesday's customer story.</p><div class="row"><button class="btn primary" data-act="discuss-insight">Discuss</button><button class="btn" data-act="insight-later">Not now</button><button class="btn quiet" data-act="insight-repeat">Simulate repeated event</button></div><small class="muted">Sent once to WhatsApp (you consented). No daily noise: no-action findings create no alert.</small></div>` : '<div class="card flat"><small>Proposal parked. DiMaP will not repeat it unless evidence changes.</small> <button class="btn quiet" data-act="insight-reopen">Reopen</button></div>';
    const att = W.attention().map(a => `<li><button class="btn" style="width:100%;justify-content:space-between" data-go="${a.view}">${esc(a.label)} <span>→</span></button></li>`).join('') || '<li class="muted">Nothing needs you right now.</li>';
    return `${S.hire.step === 'done' && S.hire.fresh ? '<div class="banner" role="status"><b>Welcome aboard.</b> Thank you for trusting us with our business.</div>' : ''}<h1>Our week, in focus</h1><p class="muted">${F.business} · Week 3 · synthetic</p><div class="row"><div class="card flat" style="flex:1"><b style="font-size:28px">4</b><br>Planned activities</div><div class="card flat" style="flex:1"><b style="font-size:28px">${W.attention().length}</b><br>Need you</div></div><h3 style="margin-top:16px">Your attention</h3><ul class="list">${att}</ul>${ins}`;
  };

  function jigMarkup() {
    const sel = S.sel, stg = S.stageOf;
    const st = id => stg && stg.id === id ? stg.s : S.tiles[id];
    const label = { todo: 'Not yet understood', clarify: 'Needs clarification', done: 'Understood ✓', processing: '🧠 Reviewing…', enlight: '💡 Insight found', fit: '🧩 Fitting in…', celebrate: '🎉 Understood!' };
    return `<div class="jigwrap" style="position:relative"><div class="jig" role="group" aria-label="Business understanding pieces">${F.tiles.map(t => { const s = st(t.id); return `<button class="tile" data-act="tile" data-id="${t.id}" data-s="${s}" aria-pressed="${sel === t.id}" aria-label="${esc(t.name)}: ${label[s]}. ${esc(t.why)}"><span class="nm">${sel === t.id && s === 'todo' ? '👁👂 ' : ''}${esc(t.name)}</span><span class="why">${esc(t.why)}</span><span class="stt ${s === 'done' || s === 'celebrate' ? 'st-ok' : s === 'clarify' ? 'st-wait' : ''}">${label[s]}</span></button>`; }).join('')}</div>${stg && stg.s === 'celebrate' && !reduced() ? '<div class="confetti">' + Array.from({ length: 14 }, (_, i) => `<i style="inset-inline-start:${i * 7 + 2}%;animation-delay:${(i % 5) * 90}ms"></i>`).join('') + '</div>' : ''}</div>`;
  }
  W.jigMini = jigMarkup;
  S_.understanding = () => {
    const t = S.sel && tileOf(S.sel);
    const listen = t ? `<div class="banner" role="status"><b>👁👂 Listening</b> on “${esc(t.name)}”: ${esc(t.q)}<br><small>Answer in the message box. A short or unclear answer keeps this piece open; acceptance is decided by DiMaP, not by pressing send.</small></div>` : '<p class="muted">Choose any piece, or simply tell DiMaP about your business. An explicit choice always wins over a suggestion.</p>';
    return `${S.emp === 'employed' ? '<span class="label">Induction · same journey as before hire</span>' : '<span class="label">Free profiling</span>'}<h1>Our business picture</h1><p>${doneCount()} of 6 understood. This measures completeness, not marketing maturity.</p>${listen}${jigMarkup()}<details style="margin-top:12px"><summary>The five states, for review</summary><p class="muted">Specimen of each state. Geometry is low fidelity (D08). Animation only follows accepted evidence; on reload everything settles without replay; reduced motion shows the final state with a text status.</p><div class="state-strip">${F.jigStates.map(([id, ic, n, d]) => `<div class="tile" data-s="${id === 'attentive' ? 'todo' : id}"><span class="nm">${ic} ${n}</span><span class="why">${d}</span></div>`).join('')}</div></details><ul class="list" aria-label="Pieces as a list" style="margin-top:10px">${F.tiles.map(x => `<li><b>${esc(x.name)}</b> · ${S.tiles[x.id] === 'done' ? 'Understood' : S.tiles[x.id] === 'clarify' ? 'Needs clarification' : 'Not yet'}</li>`).join('')}</ul>${doneCount() === 6 ? '<button class="btn primary" data-go="profile">See our profile</button>' : '<button class="btn" data-go="hire">' + T('hire') + '</button> <small class="muted">Hire any time; progress is kept.</small>'}`;
  };

  S_.profile = () => {
    const n = doneCount(), rows = F.profile.map(([nm, a, b, ev]) => n < 2 ? `<li><b>${nm}</b> · <span class="muted">Unknown, needs evidence (not zero)</span></li>` : `<li><button class="btn quiet" style="padding:0" data-act="point" data-label="Profile · ${nm}">${nm} · ${a}–${b} of 5 ${n < 6 ? '(provisional)' : ''}</button><div class="meter" role="img" aria-label="${nm} between ${a} and ${b} of 5"><i class="range" style="inset-inline-start:${a * 20}%;width:${(b - a) * 20 + 2}%"></i></div><small class="muted">Evidence: ${ev}</small></li>`).join('');
    let fit;
    if (S.emp !== 'employed') fit = n < 6 ? '<p>A package suggestion firms up as the picture completes. You can hire now and keep your progress.</p>' : `<p><b>Suggested: ${F.pkg.name}</b> because weekday capacity and enquiry handling are the clearest gaps.</p><p class="muted">${F.pkg.price}</p><div class="row"><button class="btn primary" data-go="hire">${T('hire')}</button><button class="btn" data-act="point" data-label="Package comparison">Compare packages on request</button></div>`;
    else fit = `<div class="row"><label for="fit">Fixture: fit outcome</label><select id="fit" data-act="fit">${[['suitable', 'Suitable'], ['insufficient', 'Insufficient capacity'], ['spare', 'Spare capacity']].map(([v, l]) => `<option value="${v}" ${S.fit === v ? 'selected' : ''}>${l}</option>`).join('')}</select></div>` + ({ suitable: '<p><b>Your current package fits these goals.</b> Proposed agenda: weekday trials, search visibility, booking evidence.</p>', insufficient: '<p><b>Current package cannot cover all priorities.</b> Here is what fits now: weekday trials first, then search visibility. An upgrade is optional and would add measurement and weekly reviews, justified by the evidence above.</p><button class="btn" data-act="point" data-label="Upgrade justification">Discuss optional upgrade</button>', spare: '<p><b>Spare capacity.</b> DiMaP will use it on agreed goals. No change to your package is suggested.</p>' }[S.fit]) + '<small class="muted">No downgrade is ever suggested. Rights stay as they are.</small>';
    return `<h1>Our marketing profile</h1><p class="muted">Version ${S.profileVer}${S.profileVer > 1 ? ' (includes your correction; v1 kept)' : ''} · illustrative evidence ranges, not computed scores</p><ul class="list">${rows}</ul><div class="row"><button class="btn" data-act="correct-profile">Challenge a finding</button></div><div class="card flat" style="margin-top:12px"><h3>${S.emp === 'employed' ? 'Package check' : 'Recommendation'}</h3>${fit}</div>`;
  };

  S_.hire = () => {
    const h = S.hire, n = doneCount(), when = S.emp === 'employed' ? S.hire.when : n === 0 ? 'before' : n < 6 ? 'during' : 'after';
    if (S.emp === 'employed' && h.step !== 'pending') return `<div class="card"><h1>You have hired DiMaP</h1><p>Hired <b>${h.when || 'earlier'}</b> profiling. ${doneCount()} of 6 pieces and your profile are kept; nothing is repeated.</p><button class="btn primary" data-go="today">Go to Today</button></div>`;
    const carry = { before: 'Hiring before profiling: the same induction starts right after, nothing else changes.', during: `Hiring during profiling: your ${n} confirmed pieces carry over. DiMaP continues from where you stopped.`, after: 'Hiring after profiling: your complete profile carries over and DiMaP validates the package against it.' }[when];
    return `<div class="card"><span class="label">Hire · ${when} profiling</span><h1>Hire DiMaP</h1><p>${carry}</p><dl class="kv"><dt>Package</dt><dd>${F.pkg.name}</dd><dt>Price</dt><dd>${F.pkg.price}</dd><dt>Rights</dt><dd>Pause, stop, terminate and data controls stay direct.</dd></dl><label class="row"><input type="checkbox" data-act="consent" ${h.consent ? 'checked' : ''}> I accept the terms (illustrative)</label><div class="row"><button class="btn primary" data-act="pay" ${!h.consent || h.step === 'pending' ? 'disabled' : ''}>${h.step === 'pending' ? 'Payment pending…' : 'Pay and hire (simulated)'}</button><button class="btn quiet" data-go="${n ? 'understanding' : 'today'}">Not now</button></div>${h.step === 'pending' ? '<p role="status" class="st-wait">Payment pending. Do not pay again; this request is protected against duplicates. Your progress is safe.</p>' : ''}<small class="muted">Payment does not approve any plan or publishing; those are separate decisions.</small></div>`;
  };

  S_.plan = () => S.emp !== 'employed' ? lock('Plan and calendar', 'Direction, theme and a working weekly calendar appear here once DiMaP is hired.') : `<h1>Direction and plan</h1><div class="card flat"><span class="label">Direction</span><h3 style="font-family:Georgia,serif">Naturally you. Beautifully bridal.</h3><div class="row">${F.palette.map(c => `<i style="background:${c};width:34px;height:34px;border-radius:8px;display:block" title="${c}"></i>`).join('')}</div><p>Narrative: confidence without transformation. Tone: warm, reassuring, elegant. <button class="btn quiet" data-act="point" data-label="Direction · narrative">Discuss</button></p></div><h3>Our working week</h3><ul class="list">${F.plan.map(([d, t, ch, st, v]) => `<li><button class="btn" style="width:100%;justify-content:space-between" ${v ? `data-go="${v}"` : `data-act="point" data-label="Plan · ${t}"`}><span><b>${d}</b> ${t} <small>${ch}</small></span><span class="chip">${st}</span></button></li>`).join('')}</ul><small class="muted">A schedule hint is not a booked slot. Plan-only work is never shown as published.</small>`;

  S_.creative = () => {
    if (S.emp !== 'employed') return lock('Creative review', 'Actual creative, versions and approvals appear here once DiMaP is hired.');
    const v = n => F.creative['v' + n], c = v(S.ver), acc = S.accepted === S.ver, can = authOK();
    const art = (n, p) => `<div class="art v${n}"><div class="pointable" tabindex="0" role="button" data-act="point" data-label="Creative v${n} · headline"><h1>${v(n).head}</h1></div><p class="pointable" tabindex="0" role="button" data-act="point" data-label="Creative v${n} · subline">${v(n).sub}</p><div class="sw pointable" tabindex="0" role="button" data-act="point" data-label="Creative v${n} · palette">${F.palette.map(x => `<i style="background:${x}"></i>`).join('')}</div><small>Synthetic specimen, CSS only</small></div>${p ? '' : ''}`;
    const status = acc ? `<span class="chip st-ok">✓ v${S.ver} accepted</span>` : S.revision ? '<span class="chip st-wait">Revision requested, not yet done</span>' : '<span class="chip st-wait">Awaiting your review</span>';
    return `<h1>Bridal campaign · v${S.ver}</h1><div class="statusline">${status}<small>Digest ${c.digest}</small><small class="muted">Plan-only: no executor connected</small></div>
    ${S.cmp ? `<div class="cmp"><div><small>v${S.ver - 1} (superseded)</small>${art(S.ver - 1 || 1)}</div><div><small>v${S.ver} (current)</small>${art(S.ver)}</div></div>` : art(S.ver)}
    <p>${c.caption}</p><small class="muted">Tap headline, subline or palette to discuss that exact element.</small>
    <div class="row" style="margin-top:10px"><button class="btn primary" data-act="accept" ${acc || !can ? 'disabled' : ''}>Accept v${S.ver}</button><button class="btn" data-act="revise" ${!can ? 'disabled' : ''}>Request revision</button><button class="btn" data-act="compare" aria-pressed="${S.cmp}">${S.cmp ? 'Hide' : 'Compare with'} v${Math.max(1, S.ver - 1)}</button><button class="btn quiet" data-act="newver">Simulate: DiMaP delivers v${S.ver + 1}</button></div>
    <small class="muted">Accepting creative is not permission to publish.</small>
    ${S.accepted && S.accepted !== S.ver ? '<div class="banner warn" role="status">Earlier acceptance of v' + S.accepted + ' does not apply to v' + S.ver + '.</div>' : ''}
    <div class="card flat" style="margin-top:12px"><h3>Publishing scope (separate decision)</h3><dl class="kv"><dt>Item</dt><dd>This post only (v${S.ver}, digest ${c.digest})</dd><dt>Channel</dt><dd>Instagram (synthetic)</dd><dt>Window</dt><dd>Within 24 hours of confirmation</dd></dl><button class="btn" data-act="scope" ${!acc || S.scope === S.ver || !can ? 'disabled' : ''}>${S.scope === S.ver ? '✓ Scope confirmed for v' + S.ver : 'Confirm scope for v' + S.ver}</button>${S.scope === S.ver ? '<p class="st-wait">Confirmed, not published: no executor is connected in this specimen, so nothing was sent.</p>' : !acc ? '<small class="muted">Accept this version first.</small>' : ''}${!can ? '<p class="st-bad">Disabled: authority is paused, revoked or stopped.</p>' : ''}</div>`;
  };

  S_.results = () => S.emp !== 'employed' ? lock('Results', 'Evidence-backed results appear here once DiMaP is hired and work has run.') : `<h1>Business contribution</h1><div class="row"><div class="card flat" style="flex:1"><b style="font-size:28px">12</b><br>Enquiries<br><small>8–14 Dec vs 5 the week before · source: studio inbox (synthetic) · updated 2h ago</small></div><div class="card flat" style="flex:1"><b style="font-size:28px">—</b><br>Verified bookings<br><small>Not measured. Missing is not zero.</small></div></div>
    <ul class="list"><li><b>Observed</b> enquiries rose; <b>attribution unverified</b>, a contribution proxy at most.</li><li><b>Actual cost</b> comes from billing, not estimated here.</li><li><b>Work states:</b> <span class="chip">Proposed 2</span> <span class="chip">Authorised 0</span> <span class="chip">Executed 0</span> <span class="chip">Measured 0</span></li></ul><button class="btn" data-act="point" data-label="Results · enquiries">Discuss these results</button> <small class="muted">One before/after difference does not prove cause.</small>`;

  S_.learning = () => S.emp !== 'employed' ? lock('Learning', 'What DiMaP learned, what was applied, and your corrections appear here.') : `<h1>What DiMaP has learned</h1><p class="muted">Applied is not the same as improved.</p><ul class="list">${S.lessons.map(l => `<li><b>${esc(l.corr || l.text)}</b> <span class="chip">${l.corr ? 'Corrected by you' : l.state}</span><br><small class="muted">Source: ${l.src}${l.corr ? ' · original kept in history: “' + esc(l.text) + '”' : ''}</small><div class="row"><button class="btn" data-act="correct" data-id="${l.id}">Correct</button><button class="btn" data-act="erase-lesson" data-id="${l.id}">Request erasure</button></div></li>`).join('')}</ul><div class="row"><button class="btn" data-act="export">Export learning record</button></div><small class="muted">Some operation text may sit outside selective erasure; the receipt states exactly what was covered.</small>`;

  S_.rights = () => {
    const st = S.ended ? 'Ended' : S.emp === 'employed' ? 'Employed' : S.emp === 'profiling' ? 'Free profiling' : 'Not started';
    return `<h1>Employment and rights</h1><p class="muted">Direct controls. They work without DiMaP or any AI being available.</p>
    <div class="card flat"><div class="statusline"><span class="chip">Relationship: ${st}</span><span class="chip ${S.authority === 'active' ? 'st-ok' : 'st-wait'}">Authority: ${S.authority === 'active' ? 'Read and propose' : S.authority}</span><span class="chip ${S.stopped ? 'st-bad' : ''}">Emergency stop: ${S.stopped ? 'In effect since ' + S.stopAt : 'Not stopped'}</span><span class="chip">Publishing: none granted</span></div></div>
    <div class="card flat" id="r-stop"><h3>Stop and authority (all separate)</h3><div class="row"><button class="btn" data-act="pause" ${S.authority !== 'active' || S.stopped || S.emp !== 'employed' ? 'disabled' : ''}>Pause</button><button class="btn" data-act="resume" ${S.authority !== 'paused' || S.stopped ? 'disabled' : ''}>Resume</button><button class="btn" data-act="revoke" ${S.authority === 'revoked' || S.emp !== 'employed' ? 'disabled' : ''}>Revoke</button></div><div class="row" style="margin-top:8px"><button class="btn stop" data-act="stop" ${S.stopped ? 'disabled' : ''}>${IC.stop} ${T('stop')}</button></div><small class="muted">Pause holds new work. Revoke removes authority. Emergency stop halts everything immediately.</small></div>
    <div class="card flat" id="r-billing"><h3>${T('billing')}</h3><dl class="kv"><dt>Package</dt><dd>${S.emp === 'employed' ? F.pkg.name : 'None (free profiling)'}</dd><dt>Amount</dt><dd>Shown from the billing service; not invented in this specimen.</dd><dt>Receipts</dt><dd>${S.emp === 'employed' ? 'R-2026-0412 (synthetic)' : 'None'}</dd></dl><button class="btn" data-act="end" ${S.emp !== 'employed' || S.ended ? 'disabled' : ''}>End employment…</button><small class="muted"> Immediate by default; pro-rata settlement and any unused top-up refund shown before you confirm.</small></div>
    <div class="card flat" id="r-data"><h3>${T('data')}</h3><div class="row"><button class="btn" data-act="export">Export my data</button><button class="btn" data-act="correct-data">Correct my data</button><button class="btn" data-act="erase">Request erasure</button></div>${S.exportSt ? `<p role="status">Export: <b>${S.exportSt}</b></p>` : ''}<small class="muted">Free profiling data is covered too. Erasure scope and exclusions are stated on the receipt.</small></div>
    <div class="card flat"><h3>Authority visibility and appeal</h3><p>DiMaP may read and propose only. It cannot spend or publish without your separate approval.</p><button class="btn" data-act="appeal">Appeal a decision</button></div>
    <div class="card flat"><h3>Receipts</h3>${S.receipts.length ? '<ul class="list">' + S.receipts.map(r => `<li>${r.id} · ${esc(r.what)} <small>${r.at}</small></li>`).join('') + '</ul>' : '<small class="muted">No actions yet.</small>'}</div>`;
  };

  S_.whatsapp = () => {
    const wa = S.wa, c = F.creative['v' + S.ver];
    const art = `<div class="media" style="background:#e9dfd1;color:#604c46;padding:14px;text-align:center"><b style="font-family:Georgia,serif">${c.head}</b><br><small style="color:#604c46">${c.sub}</small></div>`;
    return `<h1>${T('whatsapp')} continuity</h1><p class="muted">Same relationship, same work, same version. WhatsApp keeps its own look; WAOOAW supplies identity, wording and actions only.</p>
    <div class="wa" aria-label="WhatsApp host specimen"><div class="hd"><b>WAOOAW · DiMaP</b></div>
      <div class="in">${S.emp === 'employed' ? 'DiMaP: Creative v' + S.ver + ' for the bridal campaign is ready for you.' : 'DiMaP: Your profile has ' + doneCount() + ' of 6 pieces. Continue here or on the web.'}${S.emp === 'employed' ? art : ''}<button data-act="wa-open" data-v="${S.ver}">${S.emp === 'employed' ? 'Review campaign' : 'Open my profile'}</button><button data-act="wa-later">Later</button><div class="note">${clock()} · concise summary; approvals happen on the web</div></div>
      ${wa.log.map(l => `<div class="${l.out ? 'out' : 'in'}">${esc(l.t)}</div>`).join('')}${wa.stop ? '<div class="sys">Messages paused. Reply START to resume.</div>' : ''}</div>
    <div class="row" style="margin-top:10px">${S.emp === 'employed' ? '<button class="btn" data-act="wa-stale">Open old link (v1)</button>' : ''}<button class="btn" data-act="wa-foreign">Open link for another business</button><button class="btn" data-act="wa-voice">Send voice note</button><button class="btn" data-act="wa-stop">Reply STOP</button><button class="btn" data-act="wa-dup">Replay duplicate delivery</button></div><small class="muted">Drafts typed on the web are not synced to WhatsApp, by design. Switching never asks you to repeat something already accepted.</small>`;
  };

  /* ---------- surface rendering with simulated states ---------- */
  function renderSurface(id) {
    const KNOWN = ['creative', 'hire', 'home', 'learning', 'plan', 'profile', 'results', 'rights', 'today', 'understanding', 'whatsapp'];
    const key = KNOWN.find(k => k === id) || 'today';
    const f = () => {
      switch (key) {
        case 'creative': return S_.creative();
        case 'hire': return S_.hire();
        case 'home': return S_.home();
        case 'learning': return S_.learning();
        case 'plan': return S_.plan();
        case 'profile': return S_.profile();
        case 'results': return S_.results();
        case 'rights': return S_.rights();
        case 'understanding': return S_.understanding();
        case 'whatsapp': return S_.whatsapp();
        default: return S_.today();
      }
    };
    if (id !== 'rights' && id !== 'home' && S.sim !== 'normal') {
      const m = S.sim;
      if (m === 'loading') return banners() + '<div class="card" aria-busy="true" role="status"><div class="meter"><i style="width:55%;inset-inline-start:0"></i></div><div class="meter"><i style="width:35%;inset-inline-start:0"></i></div><p class="muted">Loading…</p></div>';
      if (m === 'empty') return banners() + '<div class="card"><h3>Nothing here yet</h3><p class="muted">When there is something to show, it appears here. Nothing is hidden.</p></div>';
      if (m === 'error') return banners() + '<div class="card" role="alert"><h3 class="st-bad">Could not load this</h3><p>Your work is safe. Rights controls are still available.</p><button class="btn" data-act="sim-normal">Retry</button> <button class="btn quiet" data-go="rights">' + T('rights') + '</button></div>';
      if (m === 'stale') return banners() + '<div class="banner warn" role="status"><b>This view may be out of date.</b> Refreshing before any decision. <button class="btn" data-act="sim-normal">Refresh</button></div>' + f();
    }
    return banners() + f();
  }
  W.renderSurface = renderSurface;

  /* ---------- thread ---------- */
  W.renderThread = () => {
    const el = $('#thread'); if (!el) return;
    const cards = W.cfg.inlineCards;
    el.innerHTML = S.msgs.map(m => `<div class="msg ${m.who === 'me' ? 'me' : ''} ${m.st === 'failed' ? 'failed' : ''}" ${/[\u0600-\u06FF]/.test(m.text || '') ? 'dir="rtl"' : ''}>${esc(m.text || '')}${(m.att || []).map(a => `<br>📎 ${esc(a)}`).join('')}${m.link ? `<button class="cardlink" data-go="${m.link[0]}">${esc(m.link[1])} →</button>` : ''}${cards && m.card ? `<div class="card flat" style="margin-top:8px">${inline(m.card)}</div>` : ''}<span class="meta">${m.who === 'me' ? (m.st === 'failed' ? 'Not sent. Offline. <button class="btn quiet" data-act="retry" data-id="' + m.id + '">Retry</button> <button class="btn quiet" data-act="discard" data-id="' + m.id + '">Delete</button>' : m.st === 'queued' ? 'Queued, not read yet' : 'Sent') : 'DiMaP'}${m.meta ? ' · ' + esc(m.meta) : ''}</span></div>`).join('') + (S.typing ? '<div class="typing" role="status">DiMaP is thinking…</div>' : '');
    el.scrollTop = el.scrollHeight;
  };
  function inline(kind) {
    if (kind === 'creative') { const c = F.creative['v' + S.ver]; return `<div class="art v${S.ver}" style="padding:16px"><b style="font-family:Georgia,serif">${c.head}</b><br>${c.sub}</div><div class="row" style="margin-top:8px"><span class="chip">v${S.ver} · ${S.accepted === S.ver ? 'accepted' : 'awaiting review'}</span><span class="sp"></span><button class="btn primary" data-go="creative">Review</button></div>`; }
    if (kind === 'insight') return `<b>Weekday bookings have room to grow</b><br><small>Proposed, not executed · evidence: 3 vs 1 trial enquiries (small sample)</small><div class="row" style="margin-top:8px"><button class="btn" data-go="today">Open</button></div>`;
    return '';
  }

  /* ---------- composer ---------- */
  W.mountComposer = slot => {
    slot.innerHTML = `<div class="composer" id="cmp"><div class="ctx" id="cctx"></div><div class="attach" id="catt"></div><label class="sr" for="draft">Message DiMaP</label><textarea id="draft" rows="2" aria-describedby="cstat" enterkeyhint="send"></textarea><div class="tools"><button class="iconbtn" id="cattach" type="button" aria-label="">${IC.attach}</button><input type="file" id="cfile" hidden multiple accept=".png,.jpg,.jpeg,.pdf"><button class="iconbtn" id="cmic" type="button" aria-pressed="false">${IC.mic}</button><span class="cstatus" id="cstat" role="status" aria-live="polite"></span><span class="sp"></span><button class="iconbtn send" id="csend" type="button" aria-label="">${IC.send}</button></div></div>`;
    const d = $('#draft'); let composing = false, lastEnter = 0;
    d.value = S.draft;
    d.addEventListener('compositionstart', () => composing = true); d.addEventListener('compositionend', () => composing = false);
    d.addEventListener('input', () => { S.draft = d.value; d.style.height = 'auto'; d.style.height = Math.min(140, d.scrollHeight) + 'px'; syncSend(); });
    d.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && !composing && e.keyCode !== 229 && !matchMedia('(pointer: coarse)').matches) { e.preventDefault(); if (Date.now() - lastEnter < 400) return status('Duplicate submission ignored'); lastEnter = Date.now(); send(); }
      if (e.key === 'Escape' && S.rec) stopMic(true);
    });
    $('#csend').onclick = send;
    $('#cattach').onclick = () => $('#cfile').click();
    $('#cfile').onchange = e => addFiles([...e.target.files]);
    $('#cmic').onclick = () => S.rec ? stopMic(false) : startMic();
    applyChrome(); renderComposerCtx(); renderAtt(); syncSend();
  };
  const status = m => { const s = $('#cstat'); if (s) s.textContent = m; };
  function syncSend() { const b = $('#csend'); if (!b) return; const empty = !S.draft.trim() && !S.att.length; b.disabled = empty; b.setAttribute('aria-disabled', empty); }
  function renderComposerCtx() { const c = $('#cctx'); if (!c) return; c.innerHTML = S.ctx ? `<span class="chip st-info">Discussing: ${esc(S.ctx.label)} <button class="btn quiet" style="min-height:0;padding:0 4px" data-act="clear-ctx" aria-label="Stop discussing ${esc(S.ctx.label)}">✕</button></span>` : `<small class="muted">General conversation · pick something to discuss it precisely</small>`; if (S.inference === 'down') c.innerHTML += ' <span class="chip st-wait">DiMaP unavailable: messages will queue</span>'; }
  function renderAtt() { const a = $('#catt'); if (!a) return; a.innerHTML = S.att.map((f, i) => `<span class="chip">📎 ${esc(f.name)} · ${f.st === 'scan' ? 'checking…' : 'ready'} <button type="button" data-act="rm-att" data-i="${i}" aria-label="Remove ${esc(f.name)}">✕</button></span>`).join(''); }
  function addFiles(fs) {
    let rej = '';
    for (const f of fs) {
      const ok = /\.(png|jpe?g|pdf)$/i.test(f.name) && f.size <= 5 * 1024 * 1024;
      if (!ok) { rej = ' Not attached: ' + f.name + '. Accepted: PNG, JPG or PDF up to 5 MB (illustrative limits).'; status(rej.trim()); continue; }
      const a = { name: f.name, st: 'scan' }; S.att.push(a); later(() => { a.st = 'ready'; renderAtt(); syncSend(); status(f.name + ' is ready. Nothing is uploaded in this specimen.' + rej); }, 700);
    }
    renderAtt(); syncSend(); $('#cfile').value = '';
  }
  function startMic() {
    if (S.net === 'offline') return status('Voice needs a connection. Type instead, or try again when online.');
    S.rec = Date.now(); const b = $('#cmic'); b.classList.add('rec'); b.setAttribute('aria-pressed', 'true'); status('Listening (simulated)… tap again to stop, Esc to cancel.');
    S.recT = setInterval(() => status('Listening (simulated) ' + Math.round((Date.now() - S.rec) / 1000) + 's… tap again to stop'), 1000);
  }
  function stopMic(cancel) {
    clearInterval(S.recT); S.rec = null; const b = $('#cmic'); b.classList.remove('rec'); b.setAttribute('aria-pressed', 'false');
    if (cancel) return status('Voice cancelled.');
    status('Transcribing (simulated)…');
    later(() => { const d = $('#draft'); d.value = (d.value ? d.value + ' ' : '') + 'Can we try a weekday offer for bridal trials?'; S.draft = d.value; syncSend(); status('Transcript ready. Review and edit before sending. Voice availability depends on a reviewed transcription contract.'); }, 700);
  }
  function send() {
    const text = S.draft.trim(); if (!text && !S.att.length) return;
    if (S.att.some(a => a.st === 'scan')) return status('Wait: attachment is still being checked.');
    if (S.inflight) return status('Already sending. Duplicate ignored.');
    const m = { id: ++S.mid, who: 'me', text, att: S.att.map(a => a.name), st: S.net === 'offline' ? 'failed' : 'sent', ctx: S.ctx, key: 'K' + S.mid };
    S.msgs.push(m); S.draft = ''; S.att = []; const d = $('#draft'); d.value = ''; d.style.height = 'auto'; renderAtt(); syncSend();
    if (m.st === 'failed') { status('Not sent: you are offline. Your message is kept; retry when back online.'); W.renderThread(); return; }
    S.inflight = true; later(() => S.inflight = false, 350); status('Sent.'); respond(m);
  }
  W.send = send;
  function respond(m) {
    if (S.inference === 'down') { m.st = 'queued'; S.msgs.push({ id: ++S.mid, who: 'dimap', text: 'DiMaP cannot respond right now. Your message is queued, not read yet. Your rights controls still work.', st: 'sent', meta: 'system' }); W.renderThread(); return; }
    S.typing = true; W.renderThread();
    later(() => {
      S.typing = false; const c = m.ctx;
      if (c && c.kind === 'tile') evaluate(c.id, m.text);
      else if (c && /^Creative/.test(c.label)) { S.revision = true; say('dimap', 'Noted as a revision request for ' + c.label + '. It is a request, not done yet; I will bring a new version for you to review.'); }
      else if (/[\u0900-\u097F]/.test(m.text)) say('dimap', 'ठीक है, I will plan weekday offers around this. Any timing in mind?');
      else say('dimap', 'Noted. I will fold this into our plan. Is there a date this has to land by?');
      W.refresh();
    }, 600);
  }
  function evaluate(id, text) {
    const t = tileOf(id);
    if (text.length < 18) { S.tiles[id] = 'clarify'; say('dimap', 'Thank you. I need a little more to be sure: ' + t.q + ' This piece stays open until I can use it.'); S.sel = id; return; }
    say('dimap', 'Thank you, that is useful.');
    if (reduced()) { S.tiles[id] = 'done'; S.stageOf = null; S.sel = null; if (S.ctx && S.ctx.id === id) S.ctx = null; say('dimap', '“' + t.name + '” is now understood.'); live(t.name + ' understood'); return; }
    const seq = [['processing', 900], ['enlight', 800], ['fit', 600], ['celebrate', 1000]]; let at = 0;
    S.stageOf = { id, s: 'processing' }; live('Reviewing your answer');
    seq.forEach(([s, ms], i) => { at += i === 0 ? 0 : seq[i - 1][1]; later(() => { S.stageOf = { id, s }; if (s === 'enlight') live('Insight found'); if (s === 'celebrate') live(t.name + ' understood'); W.refresh(); }, at); });
    later(() => { S.tiles[id] = 'done'; S.stageOf = null; S.sel = null; if (S.ctx && S.ctx.id === id) S.ctx = null; say('dimap', '“' + t.name + '” is now part of our picture.' + (doneCount() === 6 ? ' That completes it: your profile is ready.' : '')); W.refresh(); }, at + 1000);
  }

  /* ---------- receipts and dialogs ---------- */
  const receipt = what => { const r = { id: 'RC-' + String(S.receipts.length + 101), what, at: clock() }; S.receipts.unshift(r); return r; };
  W.modal = o => {
    S.modal = o; const host = $('#stage'); let m = $('#modal'); if (m) m.remove();
    m = document.createElement('div'); m.id = 'modal'; m.innerHTML = `<div class="scrim" data-act="modal-cancel"></div><div class="drawer" role="dialog" aria-modal="true" aria-labelledby="mt" style="top:auto;bottom:0;inset-inline-start:0;width:auto;border-radius:var(--skin-r-l) var(--skin-r-l) 0 0;max-height:80%"><h2 id="mt">${o.title}</h2><div>${o.body}</div>${o.type ? `<label>Type <b>${o.type}</b> to confirm <input id="mtype" autocomplete="off" style="padding:6px;border:1px solid var(--line);border-radius:8px;background:var(--surface)"></label>` : ''}<div class="row" style="margin-top:12px"><button class="btn ${o.danger ? 'stop solid' : 'primary'}" data-act="modal-ok">${o.ok}</button><button class="btn" data-act="modal-cancel">Cancel</button></div></div>`;
    host.appendChild(m); const b = $('#modal [data-act=modal-cancel].btn'); b && b.focus();
  };
  const closeModal = () => { const m = $('#modal'); if (m) m.remove(); S.modal = null; };

  /* ---------- actions ---------- */
  const actions = {
    'start-free'() { S.emp = 'profiling'; say('dimap', 'Wonderful. Tell me about your business, or pick a piece to start.'); W.go('understanding'); },
    'open-professional'() { W.openProfessional(); },
    'dismiss-why'() { S.why = null; W.refresh(); },
    tile(el) { const id = el.dataset.id, t = tileOf(id); S.sel = id; W.point('Piece · ' + t.name, 'tile', id); say('dimap', t.q, { meta: 'Asked because you chose “' + t.name + '”' }); W.refresh(); if (W.cfg.onPick) W.cfg.onPick(id); },
    point(el) { W.point(el.dataset.label); },
    'correct-profile'() { S.profileVer++; W.point('Profile · correction (creates v' + S.profileVer + ', v' + (S.profileVer - 1) + ' kept)'); W.refresh(); },
    fit(el) { S.fit = el.value; W.refresh(); },
    consent(el) { S.hire.consent = el.checked; W.refresh(); },
    pay() {
      if (S.hire.step === 'pending') return;
      S.hire.when = doneCount() === 0 ? 'before' : doneCount() < 6 ? 'during' : 'after'; S.hire.step = 'pending'; W.refresh();
      later(() => { S.hire.step = 'done'; S.emp = 'employed'; S.hire.fresh = true; if (!S.hire.welcomed) { S.hire.welcomed = true; say('dimap', 'Thank you. I am delighted to join you. From today this is our business, and I will treat it that way. ' + ({ before: 'Let us start building our picture together.', during: 'Everything you told me is kept; we continue from where we stopped.', after: 'Your complete profile is kept; I am checking it against our package now.' }[S.hire.when]), { card: S.hire.when === 'after' ? 'insight' : null }); } W.go(doneCount() === 6 ? 'today' : 'understanding', { why: 'you hired DiMaP (' + S.hire.when + ' profiling)' }); live('Hired. Welcome.'); }, 1200);
    },
    'discuss-insight'() { W.point('Weekday bridal trial proposal'); },
    'insight-later'() { S.insight = 'parked'; W.refresh(); },
    'insight-reopen'() { S.insight = 'open'; W.refresh(); },
    'insight-repeat'() { S.repeats++; live('Repeated event merged into the same proposal'); W.refresh(); },
    accept() { if (!authOK()) return; S.accepted = S.ver; S.revision = false; live('Version ' + S.ver + ' accepted'); say('dimap', 'Thank you. v' + S.ver + ' is accepted. Publishing needs your separate scope confirmation.'); W.refresh(); },
    revise() { W.point('Creative v' + S.ver + ' · revision request'); },
    compare() { S.cmp = !S.cmp; W.refresh(); },
    newver() { S.ver++; F.creative['v' + S.ver] = F.creative.v2; S.revision = false; S.scope = null; say('dimap', 'Creative v' + S.ver + ' is ready. Earlier acceptance does not carry over.', { link: ['creative', 'Review v' + S.ver] }); W.refresh(); },
    scope() { if (!authOK()) return; W.modal({ title: 'Confirm publishing scope', body: `<p>Exactly this: <b>v${S.ver}</b> (digest ${F.creative['v' + S.ver].digest}), this post only, Instagram, within 24 hours.</p><p class="muted">This confirms scope only. Nothing publishes in this specimen.</p>`, ok: 'Confirm scope', cb() { S.scope = S.ver; receipt('Scope confirmed for v' + S.ver); } }); },
    correct(el) { const l = S.lessons.find(x => x.id === el.dataset.id); W.modal({ title: 'Correct this lesson', body: `<p>Original: “${esc(l.text)}”. It stays in history.</p><textarea id="mcorr" rows="3" style="width:100%;border:1px solid var(--line);border-radius:8px;background:var(--surface)">${esc(l.text)}</textarea>`, ok: 'Save correction', cb() { const v = $('#mcorr').value.trim(); if (v) { l.corr = v; receipt('Lesson ' + l.id + ' corrected'); } } }); },
    'erase-lesson'(el) { const l = S.lessons.find(x => x.id === el.dataset.id); W.modal({ title: 'Request erasure of this lesson', body: '<p>The receipt will list what was covered and what is outside selective erasure.</p>', ok: 'Request erasure', danger: true, cb() { receipt('Erasure requested: lesson ' + l.id); } }); },
    export() { S.exportSt = 'requested'; receipt('Data export requested'); W.refresh(); later(() => { S.exportSt = 'ready to download (simulated)'; W.refresh(); }, 1200); },
    'correct-data'() { W.go('learning'); },
    erase() { W.modal({ title: 'Request data erasure', body: '<p>Eligible customer-owned data will be erased. Some records must be kept by law; your receipt will say which.</p>', ok: 'Request erasure', danger: true, type: 'ERASE', cb() { receipt('Erasure requested'); } }); },
    appeal() { receipt('Appeal submitted'); W.refresh(); },
    pause() { S.authority = 'paused'; receipt('Paused'); say('dimap', 'Paused as requested. I will not start new work.'); W.refresh(); },
    resume() { S.authority = 'active'; receipt('Resumed'); W.refresh(); },
    revoke() { W.modal({ title: 'Revoke authority', body: '<p>DiMaP will be unable to read or propose. You can grant it again later.</p>', ok: 'Revoke', danger: true, cb() { S.authority = 'revoked'; S.scope = null; receipt('Authority revoked'); } }); },
    stop() { W.modal({ title: 'Emergency stop', body: '<p>All work, reasoning and delivery stop immediately. Pending scope confirmations are cancelled.</p>', ok: 'Stop everything now', danger: true, cb() { S.stopped = true; S.stopAt = clock(); S.scope = null; receipt('Emergency stop'); } }); },
    end() { W.modal({ title: 'End employment', body: '<p>Ends immediately. <b>Settlement:</b> the billing service computes the pro-rata amount and any unused top-up refund and shows it here before you confirm. This specimen shows no amount.</p>', ok: 'End employment', danger: true, type: 'END', cb() { S.ended = true; S.authority = 'revoked'; S.scope = null; receipt('Employment ended'); } }); },
    'modal-ok'() { const o = S.modal; if (!o) return; if (o.type && ($('#mtype').value || '').trim() !== o.type) { $('#mtype').focus(); return; } o.cb(); closeModal(); W.refresh(); },
    'modal-cancel'() { closeModal(); },
    'clear-ctx'() { S.ctx = null; renderComposerCtx(); },
    'rm-att'(el) { S.att.splice(+el.dataset.i, 1); renderAtt(); syncSend(); },
    retry(el) { const m = S.msgs.find(x => x.id === +el.dataset.id); if (S.net === 'offline') return status('Still offline.'); m.st = 'sent'; respond(m); },
    discard(el) { S.msgs = S.msgs.filter(x => x.id !== +el.dataset.id); W.refresh(); },
    'sim-normal'() { S.sim = 'normal'; const s = $('#rb-sim'); if (s) s.value = 'normal'; W.refresh(); },
    'wa-open'(el) { S.from = 'Opened from WhatsApp: exact work, v' + el.dataset.v + '.'; W.go(S.emp === 'employed' ? 'creative' : 'profile'); },
    'wa-later'() { S.wa.log.push({ t: 'Later' }, { t: 'No problem. I will keep it for you.' }); W.refresh(); },
    'wa-stale'() { S.from = 'That link was for v1, which is out of date. Showing the current v' + S.ver + '. Earlier acceptance does not apply.'; W.go('creative'); },
    'wa-foreign'() { S.wa.log.push({ t: 'Link to another business', out: true }, { t: 'This link does not belong to your account, so I did not open it.' }); W.refresh(); },
    'wa-voice'() { S.wa.log.push({ t: '🎤 Voice note', out: true }, { t: 'I cannot process voice notes here yet. Please type, or open the web app.' }); W.refresh(); },
    'wa-stop'() { S.wa.stop = true; S.wa.log.push({ t: 'STOP', out: true }); receipt('WhatsApp messages paused'); W.refresh(); },
    'wa-dup'() { S.wa.log.push({ t: 'Duplicate delivery ignored: your message counted once.' }); W.refresh(); }
  };
  document.addEventListener('click', e => {
    const a = e.target.closest('[data-act]'), g = e.target.closest('[data-go]');
    if (a && a.tagName !== 'SELECT' && a.type !== 'checkbox' && actions[a.dataset.act]) { actions[a.dataset.act](a); if (a.dataset.act !== 'modal-ok') W.refresh(); return; }
    if (g) { S.from = null; W.go(g.dataset.go); }
  });
  document.addEventListener('change', e => { const a = e.target.closest('[data-act]'); if (a && (a.tagName === 'SELECT' || a.type === 'checkbox') && actions[a.dataset.act]) actions[a.dataset.act](a); });
  document.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('.pointable')) { e.preventDefault(); actions.point(e.target); } if (e.key === 'Escape' && S.modal) closeModal(); });

  /* ---------- refresh ---------- */
  W.refresh = () => {
    const o = $('#outcome'); if (o && !(W.cfg.outcomeHidden && W.cfg.outcomeHidden())) o.innerHTML = renderSurface(S.view);
    W.renderThread();
    $$('[data-status]').forEach(el => el.innerHTML = W.statusLine());
    $$('[data-hire-cta]').forEach(el => el.hidden = S.emp === 'employed');
    if (W.cfg.onRefresh) W.cfg.onRefresh();
    syncSend(); renderComposerCtx();
  };
  W.statusLine = () => `<span class="chip">${S.ended ? 'Ended' : S.emp === 'employed' ? 'Employed' : S.emp === 'profiling' ? 'Free profiling' : 'Not started'}</span><span class="chip ${S.authority === 'active' && !S.stopped ? 'st-ok' : 'st-wait'}">${S.stopped ? 'Stopped' : S.authority === 'active' ? 'Active' : S.authority}</span>`;
  W.rightsDock = () => `<div class="rights" role="region" aria-label="${T('rights')}"><div class="statusline" data-status>${W.statusLine()}</div><div class="row" style="margin-top:8px"><button class="btn stop" data-act="stop" ${S.stopped ? 'disabled' : ''}>${IC.stop} ${T('stop')}</button><button class="btn" data-go="rights" data-sec="billing">${T('billing')}</button><button class="btn" data-go="rights">${T('data')}</button></div></div>`;
  W.openProfessional = () => { if (W.cfg.onOpenProfessional) W.cfg.onOpenProfessional(); else W.go(S.view === 'home' ? 'today' : S.view); };

  /* ---------- chrome, preferences, review bar ---------- */
  function applyChrome() {
    const r = document.documentElement; r.dataset.theme = prefs.theme; r.lang = prefs.lang; r.dir = prefs.lang === 'ur' ? 'rtl' : 'ltr';
    const sh = $('.app-shell'); if (sh) { sh.dataset.skin = prefs.skin; sh.dataset.density = prefs.density; sh.dataset.reduceMotion = prefs.motion === 'reduce' ? 'true' : 'false'; }
    const d = $('#draft'); if (d) d.placeholder = T('ph');
    const sb = $('#csend'); if (sb) sb.setAttribute('aria-label', T('send')); const ab = $('#cattach'); if (ab) { ab.setAttribute('aria-label', T('attach') + ' (PNG, JPG, PDF)'); ab.title = T('attach'); } const mb = $('#cmic'); if (mb) { mb.setAttribute('aria-label', T('mic')); mb.title = T('mic'); }
  }
  W.applyChrome = applyChrome;
  W.setPref = (k, v) => { prefs[k] = v; store.set(k, v); applyChrome(); W.refresh(); if (W.cfg.onRefresh) W.cfg.onRefresh(); };
  W.prefsPanel = () => `<h2>${T('prefs')}</h2><p class="muted">Existing semantic tokens, skins and layout choices. Interface language changes only the interface layer.</p><div class="col">
    <label>Theme <select data-pref="theme">${['dark', 'light'].map(v => `<option ${prefs.theme === v ? 'selected' : ''}>${v}</option>`).join('')}</select></label>
    <label>Skin <select data-pref="skin">${[['pulse', 'Calm Pulse'], ['classic', 'Classic'], ['sunrise', 'Sunrise']].map(([v, n]) => `<option value="${v}" ${prefs.skin === v ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
    <label>Language <select data-pref="lang">${F.locales.map(v => `<option ${prefs.lang === v ? 'selected' : ''}>${v}</option>`).join('')}</select></label>
    <label>Motion <select data-pref="motion">${['system', 'reduce'].map(v => `<option ${prefs.motion === v ? 'selected' : ''}>${v}</option>`).join('')}</select></label>
    <label>Density <select data-pref="density">${['comfortable', 'compact'].map(v => `<option ${prefs.density === v ? 'selected' : ''}>${v}</option>`).join('')}</select></label></div>
    ${F.i18n[prefs.lang] ? '' : '<div class="banner warn">This locale falls back to English in the specimen; production supports all eleven.</div>'}
    <div class="card flat"><b>Four language layers</b><ul><li>Interface: changes now</li><li>Conversation: follows you; originals never rewritten</li><li>Labels: interface layer</li><li>Work artefacts: <span dir="auto">“${F.creative.v2.head}”</span> unchanged (digest ${F.creative.v2.digest})</li></ul><p dir="auto">Mixed text stays readable: <bdi>DiMaP</bdi> · <bdi>₹ 10,000</bdi> · <bdi>09:14</bdi> · <bdi>WC-232</bdi></p><small class="muted">${F.i18nNote}</small></div>
    <button class="btn" data-act="modal-cancel" data-close-prefs>Close</button>`;
  W.openPrefs = () => {
    const host = $('#stage'); if ($('#prefs')) return; const d = document.createElement('div'); d.id = 'prefs';
    d.innerHTML = `<div class="scrim" data-close-prefs></div><div class="drawer" role="dialog" aria-modal="true" aria-label="${T('prefs')}">${W.prefsPanel()}</div>`; host.appendChild(d);
    d.addEventListener('change', e => { const k = e.target.dataset.pref; if (k) { W.setPref(k, e.target.value); d.querySelector('.drawer').innerHTML = W.prefsPanel(); } });
    d.addEventListener('click', e => { if (e.target.closest('[data-close-prefs]')) { d.remove(); const b = $('#prefsbtn'); if (b) b.focus(); } });
    $('select', d).focus();
  };
  W.closePrefs = () => { const d = $('#prefs'); if (d) d.remove(); };
  W.topbarTools = () => `<button class="btn" data-hire-cta data-go="hire">${T('hire')}</button><button class="btn" id="prefsbtn" aria-label="${T('prefs')}" onclick="W.openPrefs()">🎨 🌐</button>`;
  W.reviewbar = (variant) => {
    const search = encodeURI(location.search).replace(/[&<>"'`]/g, c => '&#' + c.charCodeAt(0) + ';');
    const L = (id, n) => `<a href="${id}.html${search}" ${variant === id ? 'aria-current="page"' : ''}>${variant === id ? '<b>' + n + '</b>' : n}</a>`;
    return `<details class="rb" ${innerWidth >= 800 ? 'open' : ''}><summary>Specimen controls (not product UI)</summary><div class="reviewbar" role="toolbar" aria-label="Specimen controls"><b>WC-232 DS-1 · illustrative · synthetic</b>${L('a-workbench', 'A Workbench')} · ${L('b-conversation', 'B Conversation')} · ${L('c-hub', 'C Hub')} · <a href="index.html">Index</a><span class="sp"></span>
    <label>Stage <select id="rb-stage"><option value="visitor">New visitor</option><option value="profiling">Mid-profiling 3/6</option><option value="complete">Profile complete</option><option value="employed">Employed</option></select></label>
    <label>View <select id="rb-vp"><option value="auto">Auto (window)</option><option value="mobile">Mobile 390 frame</option></select></label>
    <label>Network <select id="rb-net"><option>online</option><option>offline</option></select></label>
    <label>DiMaP <select id="rb-inf"><option value="up">available</option><option value="down">unavailable</option></select></label>
    <label>State <select id="rb-sim"><option value="normal">normal</option><option>loading</option><option>empty</option><option>error</option><option>stale</option></select></label></div></details>`;
  };
  function bindReviewbar() {
    const sh = $('.app-shell'), st = $('#stage');
    const vp = () => { const forced = $('#rb-vp').value === 'mobile'; st.classList.toggle('vp-frame', forced); const m = forced || innerWidth < 800; sh.classList.toggle('is-mobile', m); document.body.dataset.mobile = m; if (W.cfg.onViewport) W.cfg.onViewport(m); };
    $('#rb-stage').onchange = e => W.scenario(e.target.value);
    $('#rb-vp').onchange = vp; addEventListener('resize', vp);
    $('#rb-net').onchange = e => { S.net = e.target.value; if (S.net === 'online') S.msgs.filter(m => m.st === 'failed').forEach(m => { /* retry stays explicit */ }); W.refresh(); };
    $('#rb-inf').onchange = e => { S.inference = e.target.value; W.refresh(); };
    $('#rb-sim').onchange = e => { S.sim = e.target.value; W.refresh(); };
    if (Q.get('vp') === 'mobile') $('#rb-vp').value = 'mobile';
    vp();
  }
  W.boot = cfg => {
    W.cfg = cfg; const stage = Q.get('stage') || 'employed'; fresh(stage);
    const ok = document.getElementById('app'); ok.className = 'app-shell'; ok.innerHTML = W.reviewbar(cfg.id) + '<div id="stage">' + cfg.html() + '<div id="live" class="sr" role="status" aria-live="polite"></div></div>';
    $('#rb-stage').value = stage; if (Q.get('net')) { S.net = Q.get('net'); $('#rb-net').value = S.net; }
    const slot = $('#composer-slot'); if (slot) W.mountComposer(slot);
    applyChrome(); bindReviewbar(); if (Q.get('view')) S.view = Q.get('view'); if (Q.get('mode') === 'home') S.view = 'home';
    W.refresh(); if (cfg.onBoot) cfg.onBoot();
  };
})();
