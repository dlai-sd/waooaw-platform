
const root = document.documentElement;
const biz = document.getElementById('biz');
const lang = document.getElementById('lang');
const theme = document.getElementById('theme');
const note = document.getElementById('proto-note');
lang.value = localStorage.getItem('wc220.lang') || lang.value;
theme.value = localStorage.getItem('wc220.theme') || theme.value;
root.dataset.theme = theme.value;

const fmt = (iso) => new Date(iso + 'T00:00:00').toLocaleDateString(lang.value === 'en' ? 'en-IN' : lang.value + '-IN', { day: 'numeric', month: 'short', year: 'numeric' });

function render() {
  const t = COPY[lang.value];
  root.lang = lang.value;
  document.querySelectorAll('[data-i]').forEach((el) => {
    if (t[el.dataset.i] !== undefined) el.textContent = t[el.dataset.i];
  });
  document.querySelectorAll('[data-date]').forEach((el) => { el.textContent = fmt(el.dataset.date); });
  const orbName = document.getElementById('orb-name');
  if (orbName) orbName.textContent = (biz && biz.value.trim()) || document.body.dataset.business || t.blank;
  if (note) note.textContent = '';
}

if (biz) biz.addEventListener('input', render);
lang.addEventListener('change', () => { localStorage.setItem('wc220.lang', lang.value); render(); });
theme.addEventListener('change', (e) => { localStorage.setItem('wc220.theme', e.target.value); root.dataset.theme = e.target.value; });
document.getElementById('motion').addEventListener('change', (e) => { root.classList.toggle('no-motion', !e.target.checked); });
const startBtn = document.getElementById('start');
if (startBtn) startBtn.addEventListener('click', () => {
  if (startBtn.dataset.href) { location.href = startBtn.dataset.href; return; }
  note.textContent = COPY[lang.value][startBtn.dataset.note || 'note'];
});
document.querySelectorAll('.chipbtn').forEach((b) => b.addEventListener('click', () => { if (note) note.textContent = COPY[lang.value].chipNote; }));
render();
function drawLinks() {
  const svg = document.querySelector('.links');
  const stage = document.querySelector('.stage');
  if (!svg || !stage || getComputedStyle(svg).display === 'none') return;
  const s = stage.getBoundingClientRect();
  const sp = document.getElementById('sphere').getBoundingClientRect();
  const c = { x: sp.left + sp.width / 2 - s.left, y: sp.top + sp.height / 2 - s.top };
  const R = sp.width / 2;
  svg.setAttribute('viewBox', `0 0 ${s.width} ${s.height}`);
  let out = '';
  document.querySelectorAll('.tile').forEach((tile, i) => {
    const b = tile.querySelector('.badge').getBoundingClientRect();
    const left = i < 2;
    const a = { x: (left ? b.right : b.left) - s.left, y: b.top + b.height / 2 - s.top };
    const d = Math.hypot(a.x - c.x, a.y - c.y) || 1;
    const u = { x: (a.x - c.x) / d, y: (a.y - c.y) / d };
    const p = { x: c.x + R * u.x, y: c.y + R * u.y };
    const k = Math.abs(p.x - a.x) * 0.55;
    const c1 = { x: a.x + (left ? k : -k), y: a.y };
    const c2 = { x: p.x + u.x * R * 0.9, y: p.y + u.y * R * 0.9 };
    out += `<path class="lk" d="M${a.x} ${a.y} C${c1.x} ${c1.y} ${c2.x} ${c2.y} ${p.x} ${p.y}"/>`;
    out += `<circle class="nd" cx="${a.x}" cy="${a.y}" r="3.5"/><circle class="nd" cx="${p.x}" cy="${p.y}" r="4.5"/>`;
  });
  svg.innerHTML = out;
}
window.addEventListener('resize', drawLinks);
const stageEl = document.querySelector('.stage');
if (stageEl) new ResizeObserver(drawLinks).observe(stageEl);
if (document.fonts) document.fonts.ready.then(drawLinks);
drawLinks();
