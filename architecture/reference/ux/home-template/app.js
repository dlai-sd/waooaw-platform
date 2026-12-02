// Hero preview tabs (still graphics), reveal on scroll, spotlight cards, the live tuning card and the Emergency Stop demo. No libraries.
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const el = (tag, cls, html) => { const n = document.createElement(tag); if (cls) n.className = cls; if (html != null) n.innerHTML = html; return n; };

  // Mobile menu
  const menu = document.querySelector('.menu-btn');
  const nav = document.getElementById('nav');
  menu.addEventListener('click', () => {
    menu.setAttribute('aria-expanded', String(nav.classList.toggle('open')));
  });

  // Hero preview: four still graphics, one per tab. Nothing moves by itself.
  const frame = document.getElementById('phone');
  const tabs = [...document.querySelectorAll('.tab')];
  const panes = [1, 2, 3, 4].map((n) => document.getElementById(`p${n}`));
  const accents = { 1: 'blue', 2: 'green', 3: 'teal', 4: 'violet' };
  function show(k) {
    tabs.forEach((t) => t.setAttribute('aria-selected', String(t.dataset.k === String(k))));
    panes.forEach((p, i) => { p.hidden = i + 1 !== Number(k); });
    frame.dataset.accent = accents[k];
  }
  tabs.forEach((t) => t.addEventListener('click', () => show(t.dataset.k)));
  document.getElementById('seechat').addEventListener('click', () => show(4));

  // Reveal on scroll
  const io = new IntersectionObserver((entries) => entries.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  }), { threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach((n) => io.observe(n));

  // Spotlight that follows the pointer on cards
  document.querySelectorAll('.spot').forEach((n) => n.addEventListener('pointermove', (e) => {
    const r = n.getBoundingClientRect();
    n.style.setProperty('--mx', `${e.clientX - r.left}px`);
    n.style.setProperty('--my', `${e.clientY - r.top}px`);
  }));

  // Emergency Stop demo: quiet until used
  const stop = document.getElementById('stop');
  const stopState = document.getElementById('stop-state');
  stop.addEventListener('click', () => {
    const on = stop.getAttribute('aria-checked') !== 'true';
    stop.setAttribute('aria-checked', String(on));
    stopState.textContent = on ? 'All work paused. Switch back to resume.' : 'Work running. Try it.';
  });

  // Tuning card: the week changes as the controls change; it also plays by itself until the visitor takes over
  const tune = document.getElementById('tune');
  const week = document.getElementById('week');
  const note = document.getElementById('autonote');
  const goals = [...tune.querySelectorAll('[data-goal]')];
  const asks = [...tune.querySelectorAll('[data-ask]')];
  const skillBoxes = [...tune.querySelectorAll('[data-skill]')];
  const radio = (group, btn) => group.forEach((b) => b.setAttribute('aria-checked', String(b === btn)));

  function render() {
    const goal = goals.find((b) => b.getAttribute('aria-checked') === 'true').dataset.goal;
    const ask = asks.find((b) => b.getAttribute('aria-checked') === 'true').dataset.ask;
    const on = new Set(skillBoxes.filter((i) => i.checked).map((i) => i.dataset.skill));
    const rows = [];
    if (on.has('plan')) rows.push([`Campaign plan to grow ${goal}`, ask === 'every' ? 'ask' : 'go']);
    if (on.has('posts')) rows.push(['Posts drafted for your pages', ask === 'every' ? 'ask' : 'go']);
    if (on.has('ads')) rows.push(['Ad boost proposed within your budget', 'ask']);
    week.replaceChildren(...(rows.length
      ? rows.map(([t, s]) => el('li', '', `<span>${t}</span><span class="st ${s}">${s === 'ask' ? 'Needs your yes' : 'Goes ahead'}</span>`))
      : [el('li', 'empty', 'Nothing is scheduled. Switch a skill on.')]));
  }

  const presets = [
    { goal: 0, skills: ['plan', 'posts'], ask: 0 },
    { goal: 1, skills: ['plan', 'posts', 'ads'], ask: 0 },
    { goal: 2, skills: ['plan', 'posts', 'ads'], ask: 1 }
  ];
  function apply(p) {
    radio(goals, goals[p.goal]);
    radio(asks, asks[p.ask]);
    skillBoxes.forEach((i) => { i.checked = p.skills.includes(i.dataset.skill); });
    render();
  }

  let auto = null;
  function takeOver() {
    if (auto) { clearInterval(auto); auto = null; note.textContent = 'You’re in control'; }
  }
  tune.querySelectorAll('.seg').forEach((group) => group.addEventListener('click', (e) => {
    const btn = e.target.closest('button');
    if (!btn) return;
    takeOver();
    radio([...group.querySelectorAll('button')], btn);
    render();
  }));
  skillBoxes.forEach((i) => i.addEventListener('change', () => { takeOver(); render(); }));
  tune.addEventListener('pointerdown', takeOver);
  tune.addEventListener('keydown', takeOver);

  render();
  if (!reduced) {
    new IntersectionObserver((entries, o) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      o.disconnect();
      let i = 0;
      auto = setInterval(() => { i = (i + 1) % presets.length; apply(presets[i]); }, 3200);
    }, { threshold: 0.5 }).observe(tune);
  } else {
    note.textContent = 'Tap anything to try it';
  }
})();
