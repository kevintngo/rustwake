import fs from 'node:fs';
import path from 'node:path';
import { open } from './rig.mjs';
import { ROOT } from './script.mjs';

const args = process.argv.slice(2);
const opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const outFile = opt('--out', null);
if (!outFile) {
  console.log('usage: npx tsx tools/film/play.mjs --out film/runs/x.json --view w,top,0 [--level 1] [--seed n] [--variant name] [--bot tools/sim/bot.ts] [--snap id] [--cp x] [--ppu n] [--after ticks] [--stuck seconds] [--hand script.json] [--base run.json --from tick] [--ticks n] [--cam]');
  process.exit(1);
}
const level = Number(opt('--level', '1'));
const seed = Number(opt('--seed', '7'));
const variant = opt('--variant', 'low');
const botPath = opt('--bot', 'tools/sim/bot.ts');
const snapId = opt('--snap', null);
const after = Number(opt('--after', '240'));
const stuck = Number(opt('--stuck', '90')) * 60;
const [vw, vt, vp] = opt('--view', '12,9.6,0').split(',');
const view = { w: Number(vw), top: Number(vt), portrait: vp === '1' || vp === 'true' };
const snapRel = snapId ? `film/snap/${snapId}` : null;
const film = await open({ level, view, scale: 1, snap: snapRel, ppu: opt('--ppu', null) ? Number(opt('--ppu', null)) : undefined });
const url = `/${snapRel ? snapRel + '/' : ''}${botPath}`;
const t0 = Date.now();
const cp = Number(opt('--cp', '0'));
const hand = opt('--hand', null) ? JSON.parse(fs.readFileSync(path.resolve(ROOT, opt('--hand', null)), 'utf8')) : null;
const limit = Number(opt('--ticks', '0'));
const baseRun = opt('--base', null) ? JSON.parse(fs.readFileSync(path.resolve(ROOT, opt('--base', null)), 'utf8')) : null;
const from = Number(opt('--from', '0'));
const base = baseRun ? baseRun.ticks.slice(0, from) : null;
const info = await film.eval(async ({ url, level, seed, view, variant, cp, hand, base }) => {
  const D = window.__dir;
  const g = window.rustwake;
  const mod = await import(url);
  D.start(level, seed, view, cp, []);
  const v = (mod.VARIANTS || []).find((x) => x.name === variant) ?? (mod.VARIANTS || [])[0];
  const bot = mod.L3Bot ? new mod.L3Bot(g.world, seed) : new mod.Bot(g.world, { variant: v, bulletsOnly: false });
  const botThink = mod.L3Bot ? (w) => Object.assign(inp, bot.step()) : (w) => bot.think(w, inp);
  const inp = { mx: 0, up: false, down: false, jump: false, jumpPressed: false, rollPressed: false, grenadePressed: false, fire: false, auto: false };
  const BITS = ['up', 'down', 'jump', 'jumpPressed', 'rollPressed', 'grenadePressed', 'fire', 'auto'];
  const seen = new Set();
  let si = 0;
  let s0 = -1;
  const ended = (s, w) => {
    const el = (w.ticks - s0) / 60;
    if (s.t != null && el >= s.t) return true;
    if (s.until && seen.has(s.until)) return true;
    if (s.x != null && ((s.mx ?? 0) < 0 ? w.hero.x <= s.x : w.hero.x >= s.x)) return true;
    return false;
  };
  const steer = !hand ? botThink : (w) => {
    while (si < hand.length) {
      if (s0 < 0) {
        s0 = w.ticks;
        seen.clear();
      }
      if (!ended(hand[si], w)) break;
      si++;
      s0 = -1;
    }
    const s = hand[si];
    if (!s || s.bot) {
      botThink(w);
      if (s?.hold) for (const b of s.hold) inp[b] = true;
      return;
    }
    const first = w.ticks === s0;
    inp.mx = s.mx ?? 0;
    for (const b of BITS) inp[b] = false;
    for (const b of s.hold ?? []) inp[b] = true;
    if (first) for (const b of s.tap ?? []) inp[b] = true;
    if (s.every) {
      const k = Math.floor((w.ticks - s0) / Math.round(s.every * 60));
      if ((w.ticks - s0) % Math.round(s.every * 60) === 0 && k > 0) for (const b of s.tap ?? []) inp[b] = true;
    }
  };
  const think = !base ? steer : (w) => {
    const i = D.rec.length;
    if (i >= base.length) return steer(w);
    const [mx, bits] = base[i];
    inp.mx = mx;
    BITS.forEach((k, j) => {
      inp[k] = !!(bits & (1 << j));
    });
  };
  D.rec = [];
  D.evlog = [];
  g.bot = {
    think(w, f) {
      think(w);
      let bits = 0;
      f.mx = inp.mx;
      BITS.forEach((b, i) => {
        f[b] = !!inp[b];
        if (inp[b]) bits |= 1 << i;
      });
      D.rec.push([inp.mx, bits]);
    },
  };
  const orig = g.event;
  g.event = function (e) {
    const w = g.world;
    seen.add(e.type);
    if (e.s) seen.add(e.type + '/' + e.s);
    D.evlog.push({ tick: w.ticks, type: e.type, x: +e.x.toFixed(3), y: +e.y.toFixed(3), a: +(+e.a).toFixed(3), b: +(+e.b).toFixed(3), s: e.s || '', cause: e.cause || '', hx: +w.hero.x.toFixed(3), hy: +w.hero.y.toFixed(3) });
    return orig.call(this, e);
  };
  return { variant: v ? v.name : null };
}, { url, level, seed, view, variant, cp, hand, base });
const check = {};
let best = -Infinity;
let lastMove = 0;
let doneAt = -1;
let verdict = '';
for (;;) {
  const st = await film.eval(({ n, cam }) => {
    const g = window.rustwake;
    const out = [];
    for (let i = 0; i < n; i++) {
      g.step();
      const w = g.world;
      if (w.ticks % 500 === 0) out.push([w.ticks, w.hero.x, w.hero.y]);
      if (cam) (window.__dir.cam ??= []).push([w.ticks, +w.cam.x.toFixed(3), +w.cam.y.toFixed(3)]);
    }
    const w = g.world;
    return { tick: w.ticks, x: w.hero.x, phase: w.phase, marks: out, deaths: window.__dir.evlog.filter((e) => e.type === 'herodown').length };
  }, { n: 300, cam: args.includes('--cam') });
  for (const [t, x, y] of st.marks) check[t] = [x, y];
  if (st.x > best + 0.5) {
    best = st.x;
    lastMove = st.tick;
  }
  if ((st.phase === 'done' || st.phase === 'victory') && doneAt < 0) doneAt = st.tick;
  if (limit && st.tick >= limit) {
    verdict = `CUT at tick ${st.tick}`;
    break;
  }
  if (doneAt >= 0 && st.tick >= doneAt + after) {
    verdict = `PASS finished at tick ${doneAt}`;
    break;
  }
  if (st.tick - lastMove > stuck) {
    verdict = `FAIL no progress for ${stuck / 60} s at x=${best.toFixed(1)}`;
    break;
  }
  if (st.tick > 60 * 60 * 15) {
    verdict = 'FAIL out of time';
    break;
  }
}
const rec = await film.eval(() => ({ ticks: window.__dir.rec, events: window.__dir.evlog, cam: window.__dir.cam, end: [window.rustwake.world.ticks, window.rustwake.world.hero.x, window.rustwake.world.hero.y] }));
const deaths = rec.events.filter((e) => e.type === 'herodown').length;
const hits = rec.events.filter((e) => e.type === 'hurt').length;
fs.mkdirSync(path.dirname(path.resolve(ROOT, outFile)), { recursive: true });
fs.writeFileSync(path.resolve(ROOT, outFile), JSON.stringify({ level, seed, view, cp, ppu: opt('--ppu', null) ? Number(opt('--ppu', null)) : undefined, engine: 'page', snap: snapRel, bot: botPath, hand: hand ?? undefined, base: baseRun ? { file: opt('--base', null), from } : undefined, variant: info.variant, verdict, ticks: rec.ticks, check, end: rec.end, events: rec.events, cam: rec.cam ?? undefined }));
if (film.logs.length) console.log('page:', film.logs.slice(0, 4).join(' | '));
await film.close();
console.log(`${verdict} ticks ${rec.ticks.length} deaths ${deaths} hits ${hits} events ${rec.events.length} in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
