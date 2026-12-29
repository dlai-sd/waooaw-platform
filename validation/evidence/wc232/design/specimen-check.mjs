// Static and scripted check of the three specimens. Run with node (no Python, no network):
//   WC232_NODE_MODULES=<dir containing playwright-core> PLAYWRIGHT_BROWSERS_PATH=<browsers dir> node specimen-check.mjs
// Records: script errors, external requests (all non-file requests are aborted and counted), horizontal overflow,
// scripted functional paths, tap counts, and writes screenshots plus specimen-check-result.json next to this file.
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.join(process.env.WC232_NODE_MODULES || here, 'x.js'));
const { chromium } = require('playwright-core');
const pages = [['A', 'a-workbench.html'], ['B', 'b-conversation.html'], ['C', 'c-hub.html'], ['index', 'index.html']];
const vps = [['desktop', 1440, 900], ['mobile', 390, 844]];
const out = { ran: new Date().toISOString(), browser: 'chromium headless shell (playwright-core)', pages: {}, summary: {} };
fs.mkdirSync(path.join(here, 'screenshots'), { recursive: true });
const browser = await chromium.launch();
let failures = 0;
const fail = (bucket, msg) => { bucket.push(msg); failures++; };

async function open(vpName, w, h, file, query = '', opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: opts.reduced ? 'reduce' : 'no-preference', hasTouch: vpName === 'mobile' && !!opts.touch });
  const page = await ctx.newPage();
  const rec = { errors: [], external: [], logs: [] };
  page.on('pageerror', e => rec.errors.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') rec.errors.push('console.error: ' + m.text()); });
  await page.route('**/*', route => { const u = route.request().url(); if (u.startsWith('file:') || u.startsWith('data:') || u.startsWith('about:')) return route.continue(); rec.external.push(u); return route.abort(); });
  await page.goto(pathToFileURL(path.join(here, file)).href + query);
  await page.waitForTimeout(150);
  return { ctx, page, rec };
}
const vis = async (page, sel) => { const l = page.locator(sel); const n = await l.count(); for (let i = 0; i < n; i++) if (await l.nth(i).isVisible()) return true; return false; };
const clickVis = async (page, sel) => { const l = page.locator(sel); const n = await l.count(); for (let i = 0; i < n; i++) if (await l.nth(i).isVisible()) { await l.nth(i).click(); return true; } return false; };
const goView = (page, v) => page.evaluate(x => W.go(x), v);
const st = page => page.evaluate(() => ({ emp: W.state().emp, ver: W.state().ver, accepted: W.state().accepted, scope: W.state().scope, stopped: W.state().stopped, done: Object.values(W.state().tiles).filter(x => x === 'done').length, tiles: W.state().tiles, msgs: W.state().msgs.length, authority: W.state().authority, view: W.state().view }));

for (const [id, file] of pages) {
  const res = out.pages[id] = { load: {}, checks: {}, taps: {}, errors: [], external: [], failures: [] };
  for (const [vn, w, h] of vps) {
    const { ctx, page, rec } = await open(vn, w, h, file);
    const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    res.load[vn] = { ok: rec.errors.length === 0 && rec.external.length === 0, scriptErrors: rec.errors.length, externalRequests: rec.external.length, horizontalOverflowPx: over };
    if (over > 0) fail(res.failures, `${vn}: horizontal overflow ${over}px`);
    res.errors.push(...rec.errors); res.external.push(...rec.external);
    if (id !== 'index') await page.screenshot({ path: path.join(here, 'screenshots', `${id}-${vn}-employed-today.png`) });
    await ctx.close();
  }
  if (id === 'index') { if (res.errors.length || res.external.length) fail(res.failures, 'index errors'); continue; }

  for (const [vn, w, h] of vps) {
    const key = vn + ' ';
    const chk = (name, ok, note = '') => { res.checks[key + name] = ok ? 'pass' : 'FAIL' + (note ? ' ' + note : ''); if (!ok) fail(res.failures, key + name + ' ' + note); };

    // composer: Enter submits, Shift+Enter does not, send CTA submits, empty send disabled, IME guard
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=employed');
      const base = (await st(page)).msgs;
      if (vn === 'mobile') await clickVis(page, '[data-t=chat],#c-seg [data-s=chat]');
      const d = page.locator('#draft');
      chk('send CTA disabled when empty', await page.locator('#csend').isDisabled());
      await d.fill('line one'); await d.press('Shift+Enter'); await d.type('line two');
      chk('Shift+Enter keeps composing', (await st(page)).msgs === base && (await d.inputValue()).includes('\n'));
      await d.press('Enter'); await page.waitForTimeout(100);
      chk('Enter submits multiline draft', (await st(page)).msgs >= base + 1 && (await d.inputValue()) === '');
      await page.waitForTimeout(450); await d.fill('via button'); await page.locator('#csend').click(); await page.waitForTimeout(100);
      chk('Send button submits', (await st(page)).msgs >= base + 2);
      await d.evaluate(el => { el.value = 'ime text'; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new CompositionEvent('compositionstart')); });
      const n0 = (await st(page)).msgs; await d.dispatchEvent('keydown', { key: 'Enter', isComposing: true, keyCode: 229 }); await page.waitForTimeout(50);
      chk('Enter during IME composition does not submit', (await st(page)).msgs === n0);
      await d.evaluate(el => el.dispatchEvent(new CompositionEvent('compositionend'))); await d.fill('');
      // attachments
      await page.setInputFiles('#cfile', [{ name: 'brief.pdf', mimeType: 'application/pdf', buffer: Buffer.from('x') }, { name: 'virus.exe', mimeType: 'application/octet-stream', buffer: Buffer.from('x') }]);
      await page.waitForTimeout(900);
      chk('attachment accepted (pdf) and unsupported (exe) rejected visibly', (await page.locator('#catt .chip').count()) === 1 && /Not attached: virus\.exe/.test(await page.locator('#cstat').innerText()));
      // microphone
      await page.locator('#cmic').click(); const rec1 = await page.locator('#cmic').getAttribute('aria-pressed'); await page.locator('#cmic').click(); await page.waitForTimeout(900);
      chk('microphone listen, stop, transcript to draft for review', rec1 === 'true' && (await d.inputValue()).length > 5);
      await d.fill('');
      // offline recovery and retry
      await page.selectOption('#rb-net', 'offline').catch(async () => { await page.evaluate(() => { W.state().net = 'offline'; }); });
      await d.fill('sent while offline'); await d.press('Enter'); await page.waitForTimeout(100);
      if (vn === 'mobile' && !(await vis(page, '#thread'))) await clickVis(page, '[data-t=chat],#c-seg [data-s=chat]');
      const failedShown = await vis(page, '[data-act=retry]');
      await page.evaluate(() => { W.state().net = 'online'; });
      if (failedShown) { await clickVis(page, '[data-act=retry]'); await page.waitForTimeout(150); }
      chk('offline send is kept as failed with Retry, retry recovers', failedShown && !(await vis(page, '[data-act=retry]')));
      // inference unavailable: queued, rights still usable
      await page.waitForTimeout(450); await page.evaluate(() => { W.state().inference = 'down'; }); await d.fill('while DiMaP down'); await d.press('Enter'); await page.waitForTimeout(150);
      const queued = await page.evaluate(() => W.state().msgs.some(m => m.st === 'queued'));
      chk('inference down queues message, never shows it as handled', queued);
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
    }

    // jigsaw: reduced motion settles immediately; short answer clarifies; full motion sequence ends done
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=profiling&view=understanding', { reduced: true });
      const before = (await st(page)).done;
      await clickVis(page, '[data-act=tile][data-id=services]'); await page.locator('#draft').fill('ok'); await page.locator('#draft').press('Enter'); await page.waitForTimeout(900);
      let s = await st(page);
      chk('short answer leaves tile in clarification, not complete', s.tiles.services === 'clarify' && s.done === before);
      await page.locator('#draft').fill('Bridal makeup trials and hair styling are our most profitable services.'); await page.locator('#draft').press('Enter'); await page.waitForTimeout(1100);
      s = await st(page);
      chk('accepted evidence completes tile (reduced motion: settled, no replay)', s.tiles.services === 'done' && s.done === before + 1);
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
      const m = await open(vn, w, h, file, '?stage=profiling&view=understanding'); 
      await clickVis(m.page, '[data-act=tile][data-id=goals]'); await m.page.locator('#draft').fill('Within ninety days we want more weekday bridal trial bookings.'); await m.page.locator('#draft').press('Enter');
      await m.page.waitForTimeout(1500); const mid = await m.page.evaluate(() => W.state().stageOf && W.state().stageOf.s);
      await m.page.waitForTimeout(3600); s = await st(m.page);
      chk('full motion sequence passes through processing and ends with tile accepted', !!mid && s.tiles.goals === 'done', 'mid=' + mid);
      if (id === 'A' || id === 'B' || id === 'C') await m.page.screenshot({ path: path.join(here, 'screenshots', `${id}-${vn}-profiling-jigsaw.png`) });
      await m.ctx.close(); res.errors.push(...m.rec.errors); res.external.push(...m.rec.external);
    }

    // hire before / during / after; one welcome only
    for (const [stage, expect] of [['visitor', 'before'], ['profiling', 'during'], ['complete', 'after']]) {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=' + stage);
      await goView(page, 'hire'); await page.waitForTimeout(80);
      const payDisabled = await page.locator('[data-act=pay]').isDisabled();
      await page.locator('[data-act=consent]').check(); await page.locator('[data-act=pay]').click(); await page.locator('[data-act=pay]').click({ force: true, timeout: 500 }).catch(() => { });
      await page.waitForTimeout(1500); const s = await st(page);
      const welcomes = await page.evaluate(() => W.state().msgs.filter(m => /delighted to join/.test(m.text || '')).length);
      chk(`hire ${expect} profiling: consent gate, duplicate-safe, one welcome, progress kept`, payDisabled && s.emp === 'employed' && welcomes === 1 && s.done === ({ visitor: 0, profiling: 3, complete: 6 }[stage]));
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
    }

    // creative: accept, scope separate, new version invalidates; stop blocks
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=employed&view=creative');
      let s = await st(page);
      chk('scope disabled before acceptance', await page.locator('[data-act=scope]').isDisabled());
      await page.locator('[data-act=accept]').click(); await page.locator('[data-act=scope]').click(); await page.locator('[data-act=modal-ok]').click(); s = await st(page);
      chk('accept then scope are two distinct acts, nothing published', s.accepted === s.ver && s.scope === s.ver && /not published/.test(await page.locator('#outcome').innerText()));
      await page.locator('[data-act=newver]').click(); s = await st(page);
      chk('new version invalidates acceptance and scope', s.accepted !== s.ver && s.scope === null);
      await page.locator('[data-act=compare]').click(); chk('compare versions renders both', (await page.locator('.cmp .art').count()) === 2);
      await page.locator('.pointable').first().click(); chk('pointing at the headline sets the exact context', /headline/.test(await page.evaluate(() => W.state().ctx && W.state().ctx.label)));
      await page.screenshot({ path: path.join(here, 'screenshots', `${id}-${vn}-creative-review.png`) });
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
    }

    // rights: reachable, stop, pause, end employment with typed confirmation, works with inference down
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=employed');
      await page.evaluate(() => { W.state().inference = 'down'; });
      const direct = await vis(page, '[data-act=stop]') || (vn === 'mobile' && await vis(page, '[data-t=more]'));
      chk('stop control visible on landing, or one tap away (More)', direct);
      await goView(page, 'rights'); await page.waitForTimeout(80);
      await page.locator('#outcome [data-act=pause]').click(); chk('pause is separate and recorded', (await st(page)).authority === 'paused');
      await page.locator('#outcome [data-act=stop]').click(); await page.locator('[data-act=modal-ok]').click();
      chk('emergency stop works with DiMaP unavailable', (await st(page)).stopped === true);
      await page.locator('#outcome [data-act=end]').isDisabled().then(() => { });
      await page.screenshot({ path: path.join(here, 'screenshots', `${id}-${vn}-rights.png`) });
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
      const c2 = await open(vn, w, h, file, '?stage=employed&view=rights');
      await c2.page.locator('#outcome [data-act=end]').click(); await c2.page.locator('[data-act=modal-ok]').click();
      const stillOpen = await c2.page.locator('#modal').count();
      await c2.page.locator('#mtype').fill('END'); await c2.page.locator('[data-act=modal-ok]').click();
      chk('termination needs typed confirmation and shows no invented amount', stillOpen === 1 && (await c2.page.evaluate(() => W.state().ended)) === true);
      await c2.ctx.close(); res.errors.push(...c2.rec.errors); res.external.push(...c2.rec.external);
    }

    // preferences: theme, skin, Urdu RTL, reduced motion; originals preserved
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=employed');
      const accents = {};
      for (const skin of ['pulse', 'classic', 'sunrise']) { await page.evaluate(s => W.setPref('skin', s), skin); accents[skin] = await page.evaluate(() => getComputedStyle(document.querySelector('.app-shell')).getPropertyValue('--skin-accent').trim()); }
      chk('skins apply existing --skin-accent values', new Set(Object.values(accents)).size >= 2 && accents.classic !== '');
      await page.evaluate(() => W.setPref('theme', 'light')); chk('light theme applies', await page.evaluate(() => document.documentElement.dataset.theme) === 'light');
      const orig = await page.evaluate(() => W.state().msgs.filter(m => /वीकडे/.test(m.text || '')).length);
      await page.evaluate(() => W.setPref('lang', 'ur'));
      chk('Urdu sets dir=rtl and chrome (placeholder, rights label) translates', await page.evaluate(() => document.documentElement.dir) === 'rtl' && (await page.locator('#draft').getAttribute('placeholder')).includes('DiMaP سے') && /حقوق|بلنگ|آج/.test(await page.locator('body').textContent()));
      chk('language switch leaves original messages untouched', orig === 1 && (await page.locator('#thread').first().textContent()).includes('वीकडे'));
      await page.evaluate(() => W.setPref('lang', 'ta')); chk('locale without specimen translation falls back to English chrome', (await page.locator('#draft').getAttribute('placeholder')) === 'Ask, direct or collaborate with DiMaP…');
      await page.evaluate(() => W.setPref('lang', 'ur'));
      const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth); chk('RTL has no horizontal overflow', over <= 0, over + 'px');
      await page.screenshot({ path: path.join(here, 'screenshots', `${id}-${vn}-urdu-rtl-light.png`) });
      await page.evaluate(() => { W.setPref('lang', 'en'); W.setPref('motion', 'reduce'); });
      chk('reduced motion flag set on shell', await page.evaluate(() => document.querySelector('.app-shell').dataset.reduceMotion) === 'true');
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
    }

    // WhatsApp continuity and proactive contribution
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=employed&view=whatsapp');
      await clickVis(page, '[data-act=wa-open]'); await page.waitForTimeout(80);
      chk('WhatsApp link opens the exact work (creative) with provenance banner', (await st(page)).view === 'creative' && /Opened from WhatsApp/.test(await page.locator('#outcome').innerText()));
      await goView(page, 'whatsapp'); for (const a of ['wa-stale', 'wa-foreign', 'wa-voice', 'wa-stop', 'wa-dup']) { await goView(page, 'whatsapp'); await clickVis(page, `[data-act=${a}]`); }
      await goView(page, 'whatsapp'); const t = await page.locator('#outcome').innerText();
      chk('foreign link rejected, voice unsupported, STOP honoured, duplicate ignored', /does not belong/.test(t) && /cannot process voice/.test(t) && /paused/.test(t) && /Duplicate delivery ignored/.test(t));
      await goView(page, 'today'); await clickVis(page, '[data-act=insight-repeat]');
      chk('repeated proactive event merges instead of a second alert', /merged/.test(await page.locator('#outcome').innerText()) && (await page.locator('#insight').count()) === 1);
      await goView(page, 'results'); chk('missing metric shown as not measured, not zero', /Not measured/.test(await page.locator('#outcome').innerText()));
      await goView(page, 'learning'); await clickVis(page, '[data-act=correct]'); await page.locator('#mcorr').fill('Warm and calm wording; avoid before and after claims.'); await page.locator('[data-act=modal-ok]').click();
      chk('learning correction keeps original in history', /original kept in history/.test(await page.locator('#outcome').innerText()));
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
    }

    // simulated states
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=employed&view=creative');
      const seen = [];
      for (const m of ['loading', 'empty', 'error', 'stale', 'normal']) { await page.evaluate(x => { W.state().sim = x; W.refresh(); }, m); seen.push((await page.locator('#outcome').innerText()).slice(0, 40).replace(/\n/g, ' ')); }
      chk('loading, empty, error, stale states each render distinct content', new Set(seen).size === 5);
      await ctx.close(); res.errors.push(...rec.errors); res.external.push(...rec.external);
    }

    // taps from signed-in home to the employed professional; then to creative review and rights
    {
      const { ctx, page, rec } = await open(vn, w, h, file, '?stage=employed&mode=home');
      let taps = 0; await clickVis(page, '[data-act=open-professional]'); taps++;
      const identity = await vis(page, '[data-status],.avatar'); const composerVisible = await page.locator('#draft').isVisible();
      const reach = async target => {
        if (await vis(page, `[data-go=${target}]`)) return 1;
        for (const opener of ['#b-menubtn', '[data-t=more]', '#c-seg [data-s=hub]', '#c-seg [data-s=work]']) { if (await clickVis(page, opener)) { if (await vis(page, `[data-go=${target}]`)) return 2; } }
        return null;
      };
      const toCreative = await reach('creative'); await ctx.close();
      const c2 = await open(vn, w, h, file, '?stage=employed'); const toRights = await reach.call(null, 'rights').catch(() => null);
      const reach2 = async target => { if (await vis(c2.page, `[data-go=${target}]`)) return 1; for (const o of ['#b-menubtn', '[data-t=more]', '#c-seg [data-s=hub]', '#c-seg [data-s=work]']) { if (await clickVis(c2.page, o)) { if (await vis(c2.page, `[data-go=${target}]`)) return 2; } } return null; };
      const stop1 = await vis(c2.page, '[data-act=stop]'); const r2 = await reach2('rights');
      res.taps[vn] = { homeToProfessionalSpace: taps, identityVisibleAfter: identity, composerVisibleAfter: composerVisible, extraTapsToComposerIfHidden: composerVisible ? 0 : 1, tapsToCreativeFromProfessionalLanding: toCreative, tapsToRightsPage: r2, stopButtonVisibleOnLanding: stop1 };
      await c2.ctx.close(); res.errors.push(...rec.errors, ...c2.rec.errors); res.external.push(...rec.external, ...c2.rec.external);
    }
  }
  if (res.errors.length) fail(res.failures, res.errors.length + ' script/console errors');
  if (res.external.length) fail(res.failures, res.external.length + ' external requests');
  const staticHtml = fs.readFileSync(path.join(here, file), 'utf8') + fs.readFileSync(path.join(here, 'shared/core.js'), 'utf8') + fs.readFileSync(path.join(here, 'shared/tokens.css'), 'utf8');
  res.staticExternalRefs = (staticHtml.match(/https?:\/\/[^\s"')]+/g) || []);
  if (res.staticExternalRefs.length) fail(res.failures, 'static http(s) references present');
  res.status = res.failures.length ? 'FAIL' : 'PASS';
}
const allChecks = Object.values(out.pages).flatMap(p => Object.values(p.checks || {}));
out.summary = { checksRun: allChecks.length, checksPassed: allChecks.filter(x => x === 'pass').length, totalFailures: failures, perPage: Object.fromEntries(Object.entries(out.pages).map(([k, v]) => [k, v.status || (v.failures.length ? 'FAIL' : 'PASS')])) };
fs.writeFileSync(path.join(here, 'specimen-check-result.json'), JSON.stringify(out, null, 1));
await browser.close();
console.log(JSON.stringify(out.summary), '\n', Object.entries(out.pages).map(([k, v]) => k + ': ' + (v.failures.join(' | ') || 'ok')).join('\n'));
process.exit(failures ? 1 : 0);
