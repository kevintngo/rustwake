import { L3 as D } from '../../data/level3';
import { alive, damageEnemy, launchBody } from '../enemies';
import { heroBox, hurtHero } from '../hero';
import type { World } from '../world';
import { LOADS, TILT, WAVE } from './defs';
import { L, rt, type WaveX } from './index';

export const FRONT = [3.494, 4.013, 4.744, 6.475, 7.638, 7.975, 7.812, 2.688];
const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };

export function hoistAt(u: number): number {
  const f = u - Math.floor(u);
  if (f < 0.45) return 1;
  if (f < 0.6) return 0.5 + 0.5 * Math.cos((Math.PI * (f - 0.45)) / 0.15);
  if (f < 0.85) return 0;
  return 0.5 - 0.5 * Math.cos((Math.PI * (f - 0.85)) / 0.15);
}

export function deckMotion(w: World, dt: number): void {
  const s = L(w);
  const R = rt(w);
  s.loads.forEach((l, i) => {
    l.px = l.x;
    l.py = l.y;
    l.t += dt;
    const k = (2 * Math.PI * l.t) / l.period;
    if (l.kind === 'swing') {
      l.ang = l.amp * Math.sin(k);
      l.x = l.pivotX + l.len * Math.sin(l.ang);
      l.y = l.pivotY - l.len * Math.cos(l.ang);
      w.phys.place(R.loadSurf[i], l.x - l.w / 2, l.y + l.h / 2, dt);
    } else {
      l.ang = 0;
      l.x = l.pivotX;
      l.y = l.lo + (l.hi - l.lo) * hoistAt(l.t / l.period);
      l.len = l.pivotY - (l.y + 2.159);
    }
  });
}

function startWave(w: World): void {
  const s = L(w);
  const q = s.waves.find((v) => !v.active) as WaveX | undefined;
  if (!q) return;
  const c = w.cam;
  const side: 1 | -1 = s.tilt > 0 ? -1 : s.tilt < 0 ? 1 : s.waveSide;
  s.waveSide = (-side) as 1 | -1;
  q.active = true;
  q.side = side;
  q.x = side > 0 ? c.x + WAVE.inset : c.x + c.w - WAVE.inset;
  q.warn = WAVE.warn;
  q.t = 0;
  q.hit = false;
  w.events.emit('wave_warn', q.x, 0, side, WAVE.warn);
}

function updateWaves(w: World, dt: number): void {
  const s = L(w);
  const h = w.hero;
  const on = s.phase === 'deck' && h.x >= D.waveX0 && h.x <= D.waveX1 && !h.down && w.phase === 'play';
  if (on) {
    s.waveNext -= dt;
    if (s.waveNext <= 0) {
      startWave(w);
      s.waveNext = WAVE.every;
    }
  }
  for (const q of s.waves as WaveX[]) {
    if (!q.active) continue;
    if (q.warn > 0) {
      q.warn -= dt;
      continue;
    }
    const f0 = Math.floor(q.t / WAVE.frame);
    q.t += dt;
    const f = Math.floor(q.t / WAVE.frame);
    if (f >= WAVE.frames) {
      q.active = false;
      continue;
    }
    if (f === 4 && f0 !== 4) w.events.emit('wave_crash', q.x + q.side * FRONT[4], 0, q.side);
    if (f < WAVE.hitFrom || f > WAVE.hitTo) continue;
    const reach = FRONT[Math.min(f, FRONT.length - 1)];
    const a = q.side > 0 ? q.x : q.x - reach;
    const b = q.side > 0 ? q.x + reach : q.x;
    if (!q.hit && h.x >= a && h.x <= b && h.y < WAVE.safeY && !h.down) {
      if (hurtHero(w, h.x - q.side, 'wave', WAVE.knock)) {
        q.hit = true;
        w.events.emit('wave_hit', h.x, h.y, q.side);
      }
    }
    for (const e of w.enemies) {
      if (!alive(e) || e.state === 'air' || e.y >= WAVE.safeY || e.x < a || e.x > b) continue;
      if (e.ek === 'heavy') {
        if (e.state !== 'stagger') damageEnemy(w, e, 2, q.side, 'explosion', 3);
        continue;
      }
      launchBody(w, e, q.side);
      w.events.emit('wave_wash', e.x, e.y, q.side, 0, e.ek);
    }
  }
}

function updateLoads(w: World): void {
  const s = L(w);
  const h = w.hero;
  if (h.down || s.phase === 'flight' || s.phase === 'landing') return;
  const R = rt(w);
  heroBox(w, hb);
  s.loads.forEach((l, i) => {
    if (l.kind !== 'swing') return;
    if (h.grounded && h.on === w.phys.surfs.indexOf(R.loadSurf[i])) return;
    const x0 = l.x - l.w / 2;
    const x1 = l.x + l.w / 2;
    const y0 = l.y - l.h / 2;
    const y1 = l.y + l.h / 2;
    if (hb.x1 < x0 || hb.x0 > x1 || hb.y1 < y0 || hb.y0 > y1 - 0.15) return;
    const v = (l.x - l.px) / Math.max(1e-6, w.phys.dt);
    if (Math.abs(v) < LOADS.hurtV) return;
    if (hurtHero(w, l.x - Math.sign(v) * 2, 'load', 6)) w.events.emit('load_hit', h.x, h.y + 1, Math.sign(v));
  });
}

export function updateDeck(w: World, dt: number): void {
  const s = L(w);
  if (w.hero.x >= D.deckX0 && s.phase !== 'flight' && s.phase !== 'docks') {
    s.tiltT += dt;
    s.tilt = TILT.deg * Math.sin((2 * Math.PI * s.tiltT) / TILT.period);
  } else s.tilt = 0;
  updateWaves(w, dt);
  updateLoads(w);
  if (s.tilt !== 0) {
    const v = (s.tilt / TILT.deg) * TILT.propSlide * 0.5;
    for (const p of w.props) {
      if (!p.active || p.dead || p.flying || !p.grounded || p.x < D.deckX0 + 8) continue;
      const nx = p.x + v * dt;
      if (w.phys.clear(p.x, p.y + 0.3, nx + Math.sign(v) * (p.w / 2), p.y + 0.3) && Math.abs(w.phys.supportY(nx, p.y + 0.1) - p.y) < 0.05) p.x = nx;
    }
  }
}
