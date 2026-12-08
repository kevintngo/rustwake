import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

export const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
export const BASE = process.env.RUSTWAKE_URL || 'http://127.0.0.1:5188/';
export const FPS = 60;
export const FRAME = 1000 / FPS;
export const SIZE = 1080;
export const GROUND = 0.8;

export function pageOf(view, ppu = SIZE / (view.top / GROUND)) {
  const W = Math.round(view.w * ppu);
  const H = Math.round((view.top / GROUND) * ppu);
  if (Math.abs(W - view.w * ppu) > 1e-6 || Math.abs(H - (view.top / GROUND) * ppu) > 1e-6) throw new Error(`view ${view.w},${view.top} at ${ppu} px a unit: the page would be ${view.w * ppu} x ${(view.top / GROUND) * ppu} px; pick numbers that make it whole`);
  return { W, H, ppu };
}

const CLOCK = `(() => {
  let now = 0;
  const dateBase = Date.now();
  const timers = new Map();
  let seq = 1;
  const rafs = new Map();
  const starts = new WeakMap();
  performance.now = () => now;
  Date.now = () => dateBase + now;
  window.setTimeout = (fn, ms = 0, ...a) => { const id = seq++; timers.set(id, { due: now + Math.max(0, +ms || 0), fn, a, every: 0 }); return id; };
  window.setInterval = (fn, ms = 0, ...a) => { const id = seq++; const every = Math.max(1, +ms || 0); timers.set(id, { due: now + every, fn, a, every }); return id; };
  window.clearTimeout = window.clearInterval = (id) => { timers.delete(id); };
  window.requestAnimationFrame = (cb) => { const id = seq++; rafs.set(id, cb); return id; };
  window.cancelAnimationFrame = (id) => { rafs.delete(id); };
  const call = (f, a) => { try { f(...a); } catch (e) { console.error(String(e && e.stack || e)); } };
  window.__film = {
    get now() { return now; },
    before: null,
    advance(ms) {
      const end = now + ms;
      for (let guard = 0; guard < 10000; guard++) {
        let best = null, bestId = 0;
        for (const [id, t] of timers) if (t.due <= end && (!best || t.due < best.due)) { best = t; bestId = id; }
        if (!best) break;
        now = Math.max(now, best.due);
        if (best.every) best.due += best.every; else timers.delete(bestId);
        if (typeof best.fn === 'function') call(best.fn, best.a);
      }
      now = end;
      if (this.before) call(this.before, []);
      const cbs = [...rafs.values()];
      rafs.clear();
      for (const cb of cbs) call(cb, [now]);
      this.sync();
    },
    sync() {
      for (const a of document.getAnimations()) {
        let st = starts.get(a);
        if (st === undefined) { st = now; starts.set(a, st); try { a.pause(); } catch {} }
        const t = now - st;
        let end = Infinity;
        try { end = a.effect.getComputedTiming().endTime; } catch {}
        if (end !== Infinity && t >= end) { try { a.finish(); } catch {} }
        else { try { a.currentTime = t; } catch {} }
      }
    },
    run(frames) { for (let i = 0; i < frames; i++) this.advance(${FRAME}); },
  };
})();`;

const DIRECTOR = `(() => {
  const DT = 1 / 60;
  const BITS = ['up', 'down', 'jump', 'jumpPressed', 'rollPressed', 'grenadePressed', 'fire', 'auto'];
  const D = window.__dir = {
    sfx: [],
    loops: new Map(),
    last: new Map(),
    music: '',
    ticks: [],
    ti: 0,
    speed: 1,
    T: 0,
    n: 0,
    frame: 0,
    samples: {},
    g() { return window.rustwake; },
    w() { return window.rustwake.world; },
    push(e) { D.sfx.push({ f: D.frame, tick: D.w() ? D.w().ticks : 0, t: window.__film.now / 1000, ...e }); },
    record() {
      const a = D.g().audio;
      if (a.__film) return;
      a.__film = true;
      const gain = (name, vol) => (a.gains.get(name) ?? 1) * vol;
      a.play = (name, vol = 1, rate = 1, pan = 0, minGap = 0.035) => {
        if (!a.has(name)) return;
        const now = window.__film.now / 1000;
        if (now - (D.last.get(name) ?? -1) < minGap) return;
        D.last.set(name, now);
        D.push({ k: 'play', name, gain: gain(name, vol), rate, pan });
      };
      a.solo = (name, vol = 1, pan = 0) => {
        if (!a.has(name)) return;
        D.push({ k: 'solo', name, gain: gain(name, vol), rate: 1, pan });
      };
      a.loop = (name, on, vol = 1, fade = 0.15) => {
        const cur = D.loops.get(name);
        if (!on) {
          if (cur !== undefined) { D.loops.delete(name); D.push({ k: 'loop', name, on: false, fade }); }
          return;
        }
        const target = gain(name, vol);
        if (cur !== undefined) {
          if (Math.abs(cur - target) > 0.003) { D.loops.set(name, target); D.push({ k: 'loop', name, on: true, gain: target, fade: 0.1 }); }
          return;
        }
        if (!a.has(name)) return;
        D.loops.set(name, target);
        D.push({ k: 'loop', name, on: true, gain: target, fade: Math.max(0.03, fade + 0.05), start: true });
      };
      a.stopLoops = () => { for (const k of [...D.loops.keys()]) a.loop(k, false); };
      a.music = (name, fade = 1.2) => { if (name === D.music) return; D.music = name; D.push({ k: 'music', name, fade }); };
      a.duck = (level, time = 0.3) => D.push({ k: 'duck', level, time });
    },
    clean() {
      if (!document.getElementById('film-clean')) {
        const s = document.createElement('style');
        s.id = 'film-clean';
        s.textContent = '#game * { visibility: hidden !important; } #game canvas { visibility: visible !important; } body { cursor: none !important; }';
        document.head.appendChild(s);
      }
      const v = D.g().view;
      if (v.popups) v.popups.root.visible = false;
    },
    tidy() {
      const v = D.g().view;
      if (!v) return;
      for (const s of v.hints || []) s.visible = false;
      if (v.aimHint) v.aimHint.visible = false;
      const road = v.l2 && v.l2.road;
      if (road) { road.warnS.visible = false; road.warnBar.visible = false; }
      const deck = v.l3 && v.l3.deck;
      if (deck) for (const w of deck.waves) if (w) for (const s of w.edge) s.visible = false;
      if (v.popups) v.popups.root.visible = false;
      if (v.screenFlash && v.screenFlash.alpha > D.flashCap) v.screenFlash.alpha = D.flashCap;
      for (const f of D.hide) { try { f(v, D.g()); } catch {} }
    },
    hide: [],
    flashCap: 1,
    install() {
      const g = D.g();
      D.record();
      D.clean();
      if (!g.app.__film) {
        g.app.__film = true;
        g.app.ticker.add(() => D.tidy(), null, -10);
      }
      g.bot = {
        think(w, f) {
          const t = D.ticks[D.ti++];
          if (t) {
            f.mx = t[0];
            for (let i = 0; i < BITS.length; i++) f[BITS[i]] = (t[1] & (1 << i)) !== 0;
          } else {
            f.mx = 0;
            for (const b of BITS) f[b] = false;
            f.auto = true;
          }
        },
      };
    },
    start(level, seed, view, cp, ticks) {
      const g = D.g();
      const W = g.world.constructor;
      const w = new W(g.level, seed);
      w.setView(view.w, view.top, !!view.portrait);
      w.snapCamera();
      if (cp > 0) {
        w.checkpoint = cp;
        g.level.triggers.forEach((t, i) => (w.triggerDone[i] = t.at <= cp + 0.5));
        w.respawn();
        w.events.clear();
      }
      g.world = w;
      g.view.setWorld(w);
      g.audio.stopLoops();
      g.engineOn = false;
      g.chainSeen = false;
      g.acc = 0;
      if (g.loopsOn) g.loopsOn.clear();
      D.loops.clear();
      D.last.clear();
      D.ticks = ticks;
      D.ti = 0;
      D.n = 0;
      D.T = 0;
      D.speed = 1;
      return { w: w.cam.w, top: w.cam.top, portrait: w.cam.portrait, x: w.hero.x, y: w.hero.y, level: g.levelN };
    },
    ff(n, want) {
      const g = D.g();
      const out = {};
      const set = new Set(want || []);
      for (let i = 0; i < n; i++) {
        g.step();
        const w = g.world;
        if (set.has(w.ticks)) out[w.ticks] = [w.hero.x, w.hero.y];
      }
      return out;
    },
    before() {
      const g = D.g();
      if (!g || !D.lock) return;
      const s = D.speed;
      D.T += s;
      const want = Math.ceil(D.T - 1e-9);
      const steps = Math.max(0, want - D.n);
      D.n = want;
      const alpha = Math.min(0.9999, Math.max(0.0001, D.T - (want - 1)));
      g.app.ticker.speed = s;
      g.acc = (alpha + steps - s) * DT;
    },
    lock: false,
    state() {
      const g = D.g();
      const w = g.world;
      return { state: g.state, level: g.levelN, tick: w.ticks, ti: D.ti, x: +w.hero.x.toFixed(3), y: +w.hero.y.toFixed(3), hp: w.hero.hp, cam: [+w.cam.x.toFixed(2), +w.cam.y.toFixed(2), w.cam.w, w.cam.top], boss: w.boss.state, phase: w.phase };
    },
    pose() {
      const g = D.g();
      const w = g.world;
      const v = g.view;
      const a = v.alpha ?? 1;
      const lerp = (p, q) => p + (q - p) * a;
      const r = (n) => Math.round(n * 1000) / 1000;
      const vu = w.l2 && w.l2.vulture;
      const an = w.l3 && w.l3.anvil;
      let b = null;
      let bb;
      if (vu && vu.state !== 'off' && vu.state !== 'dead') {
        b = { x: lerp(vu.px, vu.x), y: lerp(vu.py, vu.y) };
        bb = [-4, -1.6, 4, 2.3];
      } else if (an && an.state !== 'off' && !(an.state === 'dead' && (an.over ?? 0) >= 1)) {
        b = { x: 503.24, y: 0 };
        bb = [-6.6, -0.1, 3.5, 5.0];
      } else if (w.boss && w.boss.state !== 'off' && w.boss.state !== 'dead') {
        const q = w.boss;
        b = { x: q.px !== undefined ? lerp(q.px, q.x) : q.x, y: q.y };
      }
      const pl = w.l3 && w.l3.plane;
      const flying = pl && ['taxi', 'fly', 'roll', 'burn', 'skid'].includes(pl.state);
      const hx = flying ? lerp(pl.px, pl.x) : lerp(w.hero.px, w.hero.x);
      const hy = flying ? lerp(pl.py, pl.y) : lerp(w.hero.py, w.hero.y);
      return { cx: r(lerp(w.cam.px, w.cam.x)), gy: r(v.gy), ppu: r(v.L.ppu), hx: r(hx), hy: r(hy), hb: flying ? [-3.3, -1.3, 3.3, 1.2] : undefined, bx: b ? r(b.x) : null, by: b ? r(b.y) : null, bb };
    },
  };
  window.__film.before = () => D.before();
})();`;

export async function open({ level = 1, view, scale = 1, log = false, snap = null, frame = [SIZE, SIZE], ppu }) {
  const { W, H } = pageOf(view, ppu);
  const aspect = frame[0] / frame[1];
  const browser = await chromium.launch({
    headless: true,
    executablePath: CHROME,
    args: ['--hide-scrollbars', '--mute-audio', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--autoplay-policy=no-user-gesture-required'],
  });
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: scale });
  const logs = [];
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text());
    if (log) console.log('page:', m.text());
  });
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  await page.addInitScript(CLOCK);
  const url = `${BASE}${snap ? snap.replace(/\/$/, '') + '/index.html' : ''}?hold=1&tier=full&coach=0&film=${view.w},${view.top}&play=${level}`;
  await page.goto(url, { waitUntil: 'load' });
  let ready = false;
  for (let i = 0; i < 3000 && !ready; i++) {
    ready = await page.evaluate((n) => {
      const g = window.rustwake;
      return !!(g && g.world && g.view && g.state === 'play' && g.levelN === n);
    }, level);
    if (!ready) {
      await page.evaluate(() => window.__film.run(1));
      await page.waitForTimeout(10);
    }
  }
  if (!ready) {
    await browser.close();
    throw new Error('the game did not reach play on level ' + level + ': ' + logs.slice(0, 6).join(' | '));
  }
  await page.evaluate(DIRECTOR);
  await page.evaluate(() => window.__dir.install());
  let last = -1;
  let same = 0;
  for (let i = 0; i < 600 && same < 25; i++) {
    const n = await page.evaluate(() => window.rustwake.audio.buffers.size);
    same = n === last && n > 0 ? same + 1 : 0;
    last = n;
    await page.evaluate(() => window.__film.run(1));
    await page.waitForTimeout(20);
  }
  await page.evaluate(() => window.__film.run(30));
  const cdp = await page.context().newCDPSession(page);
  const film = {
    page,
    logs,
    browser,
    scale,
    eval: (fn, arg) => page.evaluate(fn, arg),
    async start(rep) {
      const info = await page.evaluate((r) => window.__dir.start(r.level, r.seed, r.view, r.cp || 0, r.ticks), rep);
      if (info.w !== rep.view.w || info.top !== rep.view.top || info.portrait !== !!rep.view.portrait) throw new Error(`view mismatch: page ${info.w},${info.top},${info.portrait} replay ${rep.view.w},${rep.view.top},${rep.view.portrait}`);
      return info;
    },
    async ff(n, want = []) {
      const out = {};
      for (let left = n; left > 0; left -= 600) Object.assign(out, await page.evaluate(({ k, want }) => window.__dir.ff(k, want), { k: Math.min(600, left), want }));
      return out;
    },
    async run(frames, speed = 1) {
      await page.evaluate((s) => { window.__dir.lock = true; window.__dir.speed = s; }, speed);
      for (let left = frames; left > 0; left -= 60) await page.evaluate((n) => { for (let i = 0; i < n; i++) { window.__dir.frame++; window.__film.advance(1000 / 60); } }, Math.min(60, left));
    },
    page: { W, H },
    aspect,
    frame,
    async shoot(dir, frames, { slow = [], zoom = 1, center = [0.5, 0.5], move = null, path: track = null, follow = null, quality = 93, peek = null, flash = 1 } = {}) {
      const keys = move && move.length ? [...move].sort((p, q) => p[0] - q[0]) : null;
      const ease = (t) => t * t * (3 - 2 * t);
      const lens = (i) => {
        if (track) return { z: track[Math.min(i, track.length - 1)][2] ?? 1, c: track[Math.min(i, track.length - 1)] };
        if (!keys) return { z: zoom, c: center };
        let a = keys[0];
        let b = keys[keys.length - 1];
        if (i <= a[0]) return { z: a[1], c: [a[2], a[3]] };
        if (i >= b[0]) return { z: b[1], c: [b[2], b[3]] };
        for (let k = 0; k < keys.length - 1; k++) if (i >= keys[k][0] && i <= keys[k + 1][0]) { a = keys[k]; b = keys[k + 1]; break; }
        const t = ease((i - a[0]) / Math.max(1, b[0] - a[0]));
        return { z: Math.exp(Math.log(a[1]) + (Math.log(b[1]) - Math.log(a[1])) * t), c: [a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t] };
      };
      const save = peek === null || peek.length > 0;
      if (save) {
        fs.mkdirSync(dir, { recursive: true });
        for (const f of fs.readdirSync(dir)) if (f.endsWith('.jpg') || f.endsWith('.png')) fs.rmSync(path.join(dir, f));
      }
      await page.evaluate((c) => { window.__dir.flashCap = c; window.__dir.lock = true; }, flash);
      const mark = await page.evaluate(() => window.__dir.sfx.length);
      const loops = await page.evaluate(() => [...window.__dir.loops].map(([name, gain]) => ({ name, gain })));
      const f0 = await page.evaluate(() => window.__dir.frame + 1);
      const t0 = await page.evaluate(() => (window.__film.now + 1000 / 60) / 1000);
      const tick0 = await page.evaluate(() => window.__dir.w().ticks);
      let speed = 1;
      let fc = null;
      const meta = [];
      for (let i = 0; i < frames; i++) {
        for (const [at, s] of slow) if (at === i) speed = s;
        const st = await page.evaluate(({ s }) => { const D = window.__dir; D.speed = s; D.frame++; window.__film.advance(1000 / 60); return { tick: D.w().ticks, pose: D.pose() }; }, { s: speed });
        const { z, c } = lens(i);
        let wh = z >= 1 ? Math.min(H, frame[1]) / z : Math.min(H, Math.min(H, frame[1]) / z);
        let ww = wh * aspect;
        if (ww > W) {
          ww = W;
          wh = W / aspect;
        }
        let cx = c[0] * W;
        let cy = c[1] * H;
        if (follow) {
          const p = st.pose;
          const tx = (p.hx - p.cx + (follow.dx || 0)) * p.ppu;
          const ty = p.gy - (p.hy + 0.8 + (follow.dy || 0)) * p.ppu;
          if (!fc) fc = { x: tx, y: ty, vx: 0, vy: 0 };
          const k = follow.omega || 4;
          const h = 1 / FPS;
          fc.vx += (k * k * (tx - fc.x) - 2 * k * fc.vx) * h;
          fc.vy += (k * k * (ty - fc.y) - 2 * k * fc.vy) * h;
          fc.x += fc.vx * h;
          fc.y += fc.vy * h;
          cx = fc.x * (follow.x ?? 1) + cx * (1 - (follow.x ?? 1));
          cy = fc.y * (follow.y ?? 0) + cy * (1 - (follow.y ?? 0));
        }
        const x = Math.max(0, Math.min(W - ww, cx - ww / 2));
        const y = Math.max(0, Math.min(H - wh, cy - wh / 2));
        const whole = Math.abs(ww - W) < 0.01 && Math.abs(wh - H) < 0.01;
        const clip = whole ? null : { x, y, width: ww, height: wh, scale: H / wh };
        const r1 = (v) => Math.round(v * 10) / 10;
        meta.push({ i, tick: st.tick, speed, clip, win: [r1(x), r1(y), r1(ww), r1(wh)], pose: st.pose });
        if (!save || (peek && !peek.includes(i))) continue;
        const name = path.join(dir, String(i).padStart(4, '0') + '.jpg');
        const opts = { format: 'jpeg', quality, optimizeForSpeed: true, captureBeyondViewport: false };
        if (clip) opts.clip = clip;
        const { data } = await cdp.send('Page.captureScreenshot', opts);
        fs.writeFileSync(name, Buffer.from(data, 'base64'));
      }
      const heard = await page.evaluate(({ m }) => window.__dir.sfx.slice(m), { m: mark });
      const sfx = { fps: FPS, t0, f0, tick0, loops, events: heard.map((e) => ({ ...e, i: e.f - f0, t: e.t - t0 })) };
      if (save) {
        fs.writeFileSync(path.join(dir, 'sfx.json'), JSON.stringify(sfx));
        fs.writeFileSync(path.join(dir, 'meta.json'), JSON.stringify({ frames, tick0, page: { W, H }, frame, scale, meta }));
      }
      return { sfx, meta };
    },
    async close() { await browser.close(); },
  };
  return film;
}
