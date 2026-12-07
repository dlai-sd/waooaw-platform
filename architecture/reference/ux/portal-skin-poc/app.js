// Wireframe behaviour only: view switching, skin/theme choice, ring fill and one honest approve flow.
(function () {
  var root = document.documentElement;
  var views = ['agents', 'workspace', 'market', 'alerts', 'settings'];
  var navFor = { workspace: 'agents' };

  function save() {
    try { localStorage.setItem('waooaw-poc', JSON.stringify({ skin: root.dataset.skin, theme: root.dataset.theme, custom: custom })); } catch (e) {}
  }
  function syncPressed() {
    document.querySelectorAll('[data-set-skin]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.setSkin === root.dataset.skin)); });
    document.querySelectorAll('[data-set-theme]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.setTheme === root.dataset.theme)); });
  }
  document.addEventListener('click', function (e) {
    var s = e.target.closest('[data-set-skin]');
    var t = e.target.closest('[data-set-theme]');
    if (s) { root.dataset.skin = s.dataset.setSkin; custom = {}; }
    if (t) root.dataset.theme = t.dataset.setTheme;
    if (s || t) { save(); applyCustom(); syncPressed(); }
  });

  function fillRings(scope) {
    scope.querySelectorAll('.ring').forEach(function (r) {
      var bar = r.querySelector('.bar');
      bar.style.strokeDashoffset = '100';
      requestAnimationFrame(function () { requestAnimationFrame(function () { bar.style.strokeDashoffset = String(100 - Number(r.dataset.pct)); }); });
    });
  }

  function show() {
    var name = (location.hash || '#agents').slice(1);
    if (views.indexOf(name) < 0) name = 'agents';
    views.forEach(function (v) { document.getElementById('v-' + v).classList.toggle('active', v === name); });
    var current = navFor[name] || name;
    document.querySelectorAll('[data-nav]').forEach(function (a) {
      if (a.dataset.nav === current) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    var view = document.getElementById('v-' + name);
    document.getElementById('crumb').textContent = 'Customer portal / ' + view.dataset.title;
    fillRings(view);
    window.scrollTo(0, 0);
  }
  window.addEventListener('hashchange', show);

  document.getElementById('filters').addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (!b) return;
    document.querySelectorAll('#filters button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
    document.querySelectorAll('#v-market [data-d]').forEach(function (c) { c.style.display = b.dataset.f === 'all' || c.dataset.d === b.dataset.f ? '' : 'none'; });
  });

  // Approve: show the pending state first (orange), and the confirmed state (green) only after evidence arrives.
  var approve = document.getElementById('d-approve');
  approve.addEventListener('click', function () {
    var d = document.getElementById('decision');
    var status = document.getElementById('d-status');
    document.getElementById('d-opts').style.display = 'none';
    d.dataset.state = 'pending';
    status.style.display = '';
    status.innerHTML = '<span class="chip s-wait"><span class="dot"></span>Approved, waiting for confirmation</span>';
    setTimeout(function () {
      d.dataset.state = 'done';
      document.getElementById('d-title').textContent = 'Plan approved';
      document.getElementById('d-body').textContent = 'Recorded as evidence. Publishing starts tomorrow at 9:00.';
      status.innerHTML = '<span class="chip s-ok"><svg class="icon"><use href="#i-check"/></svg>Evidence confirmed</span>';
      var step = document.getElementById('step-approve');
      step.className = 'done';
      step.querySelector('.node').innerHTML = '<svg class="icon" style="width:14px;height:14px"><use href="#i-check"/></svg>';
      step.querySelector('.small').textContent = 'Approved and recorded';
      var next = step.nextElementSibling;
      next.className = 'now';
      next.querySelector('.small').textContent = 'Starts tomorrow 9:00';
      var ring = document.getElementById('plan-ring');
      ring.dataset.pct = '80';
      document.getElementById('plan-ring-text').textContent = '4/5';
      document.getElementById('plan-sub').textContent = '4 of 5 steps done';
      fillRings(ring.parentNode);
      var li = document.createElement('li');
      li.style.color = 'var(--ok)';
      li.innerHTML = '<svg class="icon"><use href="#i-check"/></svg><span style="color:var(--ink)">Post plan approved<br><span class="small muted">Confirmed just now</span></span>';
      document.getElementById('evidence').prepend(li);
    }, 1400);
  });


  // ---------- Customer palette studio ----------
  // Guardrails: only decorative tokens change. Status colours, Emergency stop and text contrast are computed, never chosen.
  var custom = {};
  try { custom = (JSON.parse(localStorage.getItem('waooaw-poc') || '{}')).custom || {}; } catch (e) { custom = {}; }
  var TONES = {
    dark: {
      neutral: { bg: '#0f1114', panel: '#16191d', panel2: '#1e2227', line: '#23282d' },
      cool: { bg: '#0e1621', panel: '#141f2c', panel2: '#1b2837', line: '#26364a' },
      warm: { bg: '#14110f', panel: '#1c1815', panel2: '#26211d', line: '#312a24' },
      ink: { bg: '#050607', panel: '#0c0e10', panel2: '#14171a', line: '#1c2024' }
    },
    light: {
      neutral: { bg: '#f5f5f6', panel: '#ffffff', panel2: '#efeff1', line: '#e4e5e8' },
      cool: { bg: '#f3f6fa', panel: '#ffffff', panel2: '#eef3f9', line: '#dbe4ee' },
      warm: { bg: '#faf6f1', panel: '#ffffff', panel2: '#f5eee6', line: '#e6dccf' },
      ink: { bg: '#fbfaf7', panel: '#fffefb', panel2: '#f4f1ea', line: '#e8e4da' }
    }
  };
  var SHAPES = { sharp: ['2px', '4px', '6px'], soft: ['10px', '16px', '22px'], round: ['16px', '26px', '34px'] };
  var OWNED = ['--accent', '--on-accent', '--accent-ink', '--bg-wash', '--bg', '--panel', '--panel-2', '--line', '--r-s', '--r-m', '--r-l', '--tint', '--glow', '--elev-1', '--pulse'];

  function rgb(h) { h = h.replace('#', ''); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function hex(c) { return '#' + c.map(function (v) { return Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0'); }).join(''); }
  function mix(a, b, t) { var x = rgb(a), y = rgb(b); return hex(x.map(function (v, i) { return v + (y[i] - v) * t; })); }
  function lum(h) { var c = rgb(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function best(bg) { return ratio(bg, '#ffffff') >= ratio(bg, '#0b0f14') ? '#ffffff' : '#0b0f14'; }

  function applyCustom() {
    var st = root.style;
    OWNED.forEach(function (p) { st.removeProperty(p); });
    var dark = root.dataset.theme === 'dark';
    var tone = TONES[dark ? 'dark' : 'light'][custom.tone];
    var panel = tone ? tone.panel : (dark ? '#141f2c' : '#ffffff');
    if (tone) { st.setProperty('--bg', tone.bg); st.setProperty('--panel', tone.panel); st.setProperty('--panel-2', tone.panel2); st.setProperty('--line', tone.line); }
    if (custom.accent) {
      var a = custom.accent, ink = a;
      if (dark) { for (var i = 0; i < 12 && ratio(a, panel) < 4.5; i++) a = mix(a, '#ffffff', 0.12); ink = a; }
      else { for (var j = 0; j < 12 && ratio(ink, '#ffffff') < 4.5; j++) ink = mix(ink, '#000000', 0.1); }
      st.setProperty('--accent', a); st.setProperty('--accent-ink', dark ? a : ink); st.setProperty('--on-accent', best(a));
      var c = rgb(a); st.setProperty('--bg-wash', 'rgb(' + c.join(' ') + ' / ' + (dark ? 9 : 8) + '%)');
    }
    if (custom.round && SHAPES[custom.round]) { st.setProperty('--r-s', SHAPES[custom.round][0]); st.setProperty('--r-m', SHAPES[custom.round][1]); st.setProperty('--r-l', SHAPES[custom.round][2]); }
    if (custom.depth === 'flat') { st.setProperty('--tint', '0%'); st.setProperty('--glow', '0'); st.setProperty('--elev-1', 'none'); }
    if (custom.depth === 'rich') { st.setProperty('--tint', '22%'); st.setProperty('--glow', '1'); st.setProperty('--elev-1', '0 1px 0 rgb(255 255 255 / 5%) inset, 0 8px 24px var(--scrim)'); }
    if (custom.pulse === 'off') st.setProperty('--pulse', 'none');
    if (custom.pulse === 'on') st.setProperty('--pulse', 'pulse 2400ms ease-out infinite');
    syncPalette();
  }
  function syncPalette() {
    var preset = false;
    document.querySelectorAll('#pal-accents [data-accent]').forEach(function (b) {
      var on = custom.accent && b.dataset.accent.toLowerCase() === custom.accent.toLowerCase();
      if (on) preset = true;
      b.setAttribute('aria-pressed', String(!!on));
    });
    var lab = document.querySelector('.custom-colour');
    lab.dataset.active = String(!!custom.accent && !preset);
    document.querySelectorAll('[data-pal]').forEach(function (g) {
      g.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(custom[g.dataset.pal] === b.dataset.val)); });
    });
  }
  function setCustom(k, v) { custom[k] = v; save(); applyCustom(); }
  document.getElementById('pal-accents').addEventListener('click', function (e) { var b = e.target.closest('[data-accent]'); if (b) setCustom('accent', b.dataset.accent); });
  document.getElementById('pal-custom').addEventListener('input', function (e) { setCustom('accent', e.target.value); });
  document.getElementById('palette').addEventListener('click', function (e) {
    var b = e.target.closest('[data-pal] button');
    if (b) setCustom(b.parentNode.dataset.pal, b.dataset.val);
  });
  document.getElementById('pal-reset').addEventListener('click', function () { custom = {}; save(); applyCustom(); });
  applyCustom();
  syncPressed();
  show();
})();
