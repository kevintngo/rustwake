import { readFileSync, writeFileSync } from 'node:fs';
import { DT, GEO, HERO } from '../../../src/data/defs';
import { LEVEL3, L3 as D } from '../../../src/data/level3';
import { alive } from '../../../src/sim/enemies';
import { emptyInput, type Enemy, type EShot, type InputFrame } from '../../../src/sim/types';
import { World } from '../../../src/sim/world';
import { ANVIL, LOADS, PLANE, SAPPER, STORM, WAVE, WELDER } from '../../../src/sim/l3/defs';
import { FRONT, hoistAt } from '../../../src/sim/l3/deck';
import { rt } from '../../../src/sim/l3/index';
import { CROUCH_H } from '../../../src/sim/heroAtlas';
import type { Anvil, Barge, Flak, Jet, Load, Plane, Rod, Strike } from '../../../src/sim/l3/types';
import { flightIn, Predictor } from '../predict';

export interface Framing {
  name: string;
  w: number;
  top: number;
  portrait: boolean;
}

export const FRAMINGS: Framing[] = [
  { name: 'phone-landscape', w: 15.15, top: 5.6, portrait: false },
  { name: 'phone-portrait', w: 9.6, top: 11.0, portrait: true },
  { name: 'desktop', w: 14.7, top: 6.6, portrait: false },
];

type WaveQ = { active: boolean; side: number; x: number; warn: number; t: number };

const BITS = ['up', 'down', 'jump', 'jumpPressed', 'rollPressed', 'grenadePressed', 'fire', 'auto'] as const;

type MatRun = { x0: number; x1: number; y: number; mat: string };

class Rand {
  private s: number;
  constructor(seed: number) {
    this.s = (seed * 2654435761) >>> 0 || 1;
  }
  next(): number {
    let t = (this.s += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  int(a: number, b: number): number {
    return a + Math.floor(this.next() * (b - a + 1));
  }
}

const GROUND_RUNS: MatRun[] = D.runs.filter((r) => r.y === 0);

function runAt(x: number, y: number): MatRun | null {
  for (const r of D.runs) if (x >= r.x0 && x <= r.x1 && Math.abs(y - r.y) < 0.12) return r;
  return null;
}

function steelAt(x: number, y: number): MatRun | null {
  const r = runAt(x, y);
  return r && r.mat === 'steel' ? r : null;
}

interface Intent {
  dir: number;
  stopAt: number;
  crouch: boolean;
  boot: boolean;
  gren: boolean;
  jumpNow: boolean;
  face: number;
  why: string;
}

export interface RunResult {
  print: string;
  ok: boolean;
  msg: string;
  ticks: number;
  time: number;
  deaths: number;
  hits: number;
  hops: number;
  boots: number;
  rolls: number;
  bombs: number;
  armour: number;
  duds: number;
  rodArcs: number;
  capHops: number;
}

export class L3Bot {
  readonly w: World;
  readonly r: Rand;
  readonly pred: Predictor;
  t = 0;
  holdJump = 0;
  lastJump = -99;
  lastBoot = -99;
  lastGren = -99;
  mxNow = 0;
  mxSince = 0;
  crouchUntil = -1;
  runupUntil = -1;
  runupDir = 1;
  seen = new Map<string, number>();
  shotSeen = new Map<EShot, { born: number; at: number }>();
  flightAct = { mx: 0, climb: 0, until: -1 };
  rollQueued = -1;
  tapRelease = -1;
  stats = { boots: 0, rolls: 0, bombs: 0 };
  log: string[] = [];
  debug = false;
  dense = false;
  why = '';
  landX = 0;
  landY = 0;
  wallH = -1;
  waitFrom = 0;
  commitAir = true;

  constructor(w: World, seed: number) {
    this.w = w;
    this.r = new Rand(seed + 17);
    this.pred = new Predictor(LEVEL3);
  }

  private awareShot(g: EShot, lo: number, hi: number): boolean {
    const born = this.t - Math.round(g.age / DT);
    let m = this.shotSeen.get(g);
    if (!m || Math.abs(m.born - born) > 3) {
      m = { born, at: this.t + this.r.int(lo, hi) };
      this.shotSeen.set(g, m);
    }
    return this.t >= m.at;
  }

  private aware(key: string, lo = 9, hi = 15): boolean {
    let at = this.seen.get(key);
    if (at === undefined) {
      at = this.t + this.r.int(lo, hi);
      this.seen.set(key, at);
    }
    return this.t >= at;
  }

  step(): InputFrame {
    const w = this.w;
    const inp = emptyInput();
    inp.auto = true;
    const s = w.l3!;
    if (w.phase === 'play' && !w.hero.down) {
      if (s.phase === 'flight' || s.phase === 'landing') this.flight(inp);
      else this.foot(inp);
    }
    this.t++;
    return inp;
  }

  private setMx(inp: InputFrame, mx: number, urgent: boolean): void {
    if (mx !== this.mxNow && (urgent || this.t - this.mxSince >= 4)) {
      this.mxNow = mx;
      this.mxSince = this.t;
    }
    inp.mx = this.mxNow;
  }

  private foot(inp: InputFrame): void {
    const w = this.w;
    const h = w.hero;
    const s = w.l3!;
    const it: Intent = { dir: 1, stopAt: NaN, crouch: false, boot: false, gren: false, jumpNow: false, face: 0, why: 'go' };
    this.route(it);
    this.enemies(it);
    this.satchels(it);
    this.storm(it);
    this.waves(it);
    this.loadGuard(it);
    this.boss(it);
    this.bullets(it);
    this.harpoons(it);
    this.why = it.why;
    if (this.holdJump > 0) {
      this.holdJump--;
      inp.jump = true;
      if (h.grounded && this.t - this.lastJump > 6) this.holdJump = 0;
    }
    let dir = it.dir;
    if (!Number.isNaN(it.stopAt)) {
      const d = it.stopAt - h.x;
      dir = Math.abs(d) < 0.18 ? 0 : Math.sign(d);
    }
    if (!h.grounded && this.commitAir && this.t - this.lastJump > 2 && this.t - this.lastJump < 45) dir = this.mxNow;
    if (it.crouch && h.grounded) {
      inp.down = true;
      this.setMx(inp, 0, true);
      return;
    }
    if (it.boot && h.grounded && this.t - this.lastBoot > 20) {
      inp.rollPressed = true;
      this.lastBoot = this.t;
      this.stats.boots++;
    }
    if (it.gren && this.t - this.lastGren > 40 && h.grenades > 0) {
      inp.grenadePressed = true;
      this.lastGren = this.t;
    }
    if (this.t < this.runupUntil && h.grounded) {
      this.setMx(inp, -this.runupDir, true);
      return;
    }
    if (dir !== 0 && h.grounded && this.holdJump === 0) {
      const j = this.jumpFor(dir);
      if (j === 'stop') dir = 0;
      else if (j === 'back') {
        this.runupUntil = this.t + this.r.int(16, 22);
        this.runupDir = dir;
        this.setMx(inp, -dir, true);
        return;
      } else if (j === 'jump') {
        const short = this.wallH > 0 && this.wallH <= 1.15 && (s.loads ?? []).some((l) => l.kind === 'swing' && Math.abs(l.pivotX - h.x) < 7);
        if (!this.jumpSafe(dir, short)) dir = 0;
        else if (this.foeAtLanding() && this.t - this.waitFrom < 150) {
          dir = 0;
          it.why = 'wait foe';
        } else {
          this.press(inp, short ? 6 : 40);
          this.commitAir = true;
        }
      }
    }
    if (dir === 0 && it.face !== 0 && h.face !== it.face && h.grounded && !it.jumpNow) {
      this.setMx(inp, it.face, true);
      return;
    }
    if (it.jumpNow && h.grounded && this.holdJump === 0 && this.t - this.lastJump > 10 && this.jumpSafe(Number.isNaN(it.stopAt) ? it.dir : Math.abs(it.stopAt - h.x) < 0.18 ? 0 : Math.sign(it.stopAt - h.x))) {
      this.press(inp);
      this.commitAir = false;
    }
    this.setMx(inp, dir, Math.abs(dir - this.mxNow) > 0 && (dir === 0 || this.why !== 'go'));
  }

  private press(inp: InputFrame, hold = 40): void {
    if (this.debug) this.log.push(`${(this.w.ticks * DT).toFixed(2)} press ${this.why} x ${this.w.hero.x.toFixed(2)} vx ${this.w.hero.vx.toFixed(2)}`);
    inp.jump = true;
    inp.jumpPressed = true;
    this.lastJump = this.t;
    this.holdJump = hold;
  }

  private safeFromTorch(ex: number, reach: number): number {
    const w = this.w;
    const h = w.hero;
    const lim = { l: 0, r: 0 };
    w.limits(lim);
    let best = NaN;
    let bd = Infinity;
    for (let x = h.x - 6; x <= h.x + 6; x += 0.25) {
      if (x < lim.l + 0.5 || x > lim.r - 0.5) continue;
      const top = w.phys.supportY(x, h.y + 0.6);
      const raised = top > h.y + 0.2 && top < h.y + 0.6;
      if (!raised && Math.abs(top - h.y) > 0.05) continue;
      if (!raised && steelAt(x, h.y) && Math.abs(x - ex) < reach) continue;
      if (Math.abs(x - ex) < 1.0) continue;
      if ((x - ex) * (h.x - ex) < 0) continue;
      const d = Math.abs(x - h.x);
      if (d < bd) {
        bd = d;
        best = x;
      }
    }
    return best;
  }

  private foeAtLanding(): boolean {
    const w = this.w;
    const hit = this.foes().some((e) => e.state !== 'stun' && Math.abs(e.x - this.landX) < 2.4 && Math.abs(e.y - this.landY) < 1.0 && w.inView(e.x, 0));
    if (!hit) this.waitFrom = this.t;
    return hit;
  }

  private jumpFor(dir: number): 'jump' | 'stop' | 'walk' | 'back' {
    const w = this.w;
    const h = w.hero;
    const P = w.phys;
    let gap = -1;
    let wall = -1;
    let wallTop = 0;
    for (let d = 0.05; d <= 2.0; d += 0.05) {
      const x = h.x + dir * (d + HERO.w / 2);
      const sup = P.supportY(h.x + dir * d, h.y + 0.14);
      if (sup < h.y - 0.25) {
        if (sup <= GEO.waterY + 0.01) gap = d;
        break;
      }
      if (P.wallAt(x, h.y)) {
        wall = d;
        wallTop = P.supportY(x, h.y + 3);
        break;
      }
    }
    if (gap < 0 && wall < 0) return 'walk';
    const lim = { l: 0, r: 0 };
    w.limits(lim);
    const p = flightIn();
    p.x = h.x;
    p.y = h.y;
    p.vx = h.vx;
    p.vy = 0;
    p.grounded = true;
    p.on = h.on;
    p.coyote = HERO.coyote;
    p.mx = dir;
    p.mx2 = dir;
    p.jump = true;
    p.jumpAt = 0;
    p.hold = 999;
    p.maxTicks = 160;
    p.lo = lim.l + HERO.w / 2;
    p.hi = lim.r - HERO.w / 2;
    const o = this.pred.run(p, w.phys);
    this.landX = o.x;
    this.landY = o.y;
    this.wallH = wall >= 0 ? wallTop - h.y : -1;
    if (gap >= 0) {
      const ok = o.landed && !o.water && (o.x - h.x) * dir > gap + 0.6;
      if (ok && gap < 0.8) return 'jump';
      if (gap < 0.1) return Math.abs(h.vx) < HERO.run * 0.9 ? 'back' : 'stop';
      return 'walk';
    }
    const ok = o.landed && !o.water && (o.y >= wallTop - 0.05 || (o.x - h.x) * dir > wall + 1.2);
    if (ok && wall < 0.6) return 'jump';
    if (wall < 0.08) return 'stop';
    return 'walk';
  }

  private route(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    const s = w.l3!;
    if (s.phase === 'docks') {
      it.stopAt = D.boardX + 0.5;
      return;
    }
    it.stopAt = NaN;
    it.dir = 1;
    if (h.x > D.bossX0 - 1 && (s.phase === 'boss' || s.anvil.state === 'off')) it.stopAt = 494.8;
    if (w.arena >= 0 && !w.level.arenas[w.arena].boss) {
      const left = this.foes(true);
      if (left.length && !left.some((e) => w.inView(e.x, 0.5))) {
        let near = left[0];
        for (const e of left) if (Math.abs(e.x - h.x) < Math.abs(near.x - h.x)) near = e;
        it.stopAt = near.x;
        it.why = 'seek';
      }
    }
  }

  private foes(all = false): Enemy[] {
    const w = this.w;
    return w.enemies.filter((e) => alive(e) && (all || !(e.ek === 'diver' && e.hover > 0 && e.spot === 0)) && e.state !== 'dead');
  }

  private enemies(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    const c = w.cam;
    let nearest: Enemy | null = null;
    for (const e of this.foes()) {
      if (e.x < c.x - 0.5 || e.x > c.x + c.w + 0.5) continue;
      if (e.x < h.x - 1.5) continue;
      if (!nearest || e.x < nearest.x) nearest = e;
    }
    if (!nearest) return;
    const e = nearest;
    const d = e.x - h.x;
    if (!this.aware(`foe${e.id}`, 6, 12)) return;
    if (e.ek === 'welder') {
      const stopX = e.x - 3.8;
      if (d < 7.2 && d > 2.6 && h.grounded && Math.abs(e.y - h.y) < 1) {
        it.gren = true;
        if (h.face < 0) it.stopAt = h.x + 0.3;
      }
      if (e.state === 'recover') {
        it.stopAt = Math.min(Number.isNaN(it.stopAt) ? 1e9 : it.stopAt, e.x - 4);
        it.why = 'welder vent';
        return;
      }
      if (h.grenades <= 0 && d < 3.2 && e.state !== 'aim') {
        it.why = 'welder hop';
        it.stopAt = NaN;
        it.dir = 1;
        if (d < 2.2) it.jumpNow = true;
        return;
      }
      it.stopAt = Math.min(Number.isNaN(it.stopAt) ? 1e9 : it.stopAt, stopX);
      it.why = 'welder';
      if (e.state === 'swing') {
        const live = Math.abs(h.x - e.x) < WELDER.reach + 0.6 && steelAt(h.x, h.y);
        if (live) {
          const safe = this.safeFromTorch(e.x, WELDER.reach + 0.7);
          if (!Number.isNaN(safe)) {
            it.stopAt = safe;
            it.why = 'torch dodge';
            it.jumpNow = w.level.geo.some((g) => g.kind === 'solid' && g.y > 0.2 && g.y < 0.6 && safe >= g.x0 && safe <= g.x1) && Math.abs(safe - h.x) < 1.6;
          }
        }
      }
      return;
    }
    if (e.ek === 'heavy') {
      it.stopAt = Math.min(Number.isNaN(it.stopAt) ? 1e9 : it.stopAt, e.x - 5.6);
      it.why = 'heavy';
      const lvl = Math.abs(e.y - h.y) < 0.4;
      if ((e.state === 'aim' || e.state === 'swing') && lvl && this.aware(`spin${e.id}.${e.acts}`, 6, 12)) {
        this.crouchUntil = Math.max(this.crouchUntil, this.t + 6);
        it.stopAt = h.x;
        it.why = 'heavy duck';
        return;
      }
      if (e.state === 'recover' && d > 3.6 && d < 7.4 && h.grounded && h.face > 0) it.gren = true;
      return;
    }
    if (Math.abs(d) < 1.1 && Math.abs(e.y - h.y) < 0.5) {
      const back = h.x - (Math.sign(d) || 1) * 1.4;
      if (!w.phys.pit(back) && !w.phys.wallAt(back, h.y) && Math.abs(w.phys.supportY(back, h.y + 0.1) - h.y) < 0.05) {
        it.stopAt = back;
        it.why = `room from ${e.ek}`;
        return;
      }
    }
    if (e.y < h.y - 0.5 && h.grounded) {
      it.why = `drop to ${e.ek}`;
      return;
    }
    if (d < 9 && e.y <= h.y + 3.5) {
      const hold = e.x - (e.ek === 'sapper' ? 4.5 : 3.0);
      it.stopAt = Math.min(Number.isNaN(it.stopAt) ? 1e9 : it.stopAt, Math.max(h.x, hold));
      it.why = `foe ${e.ek}`;
    }
  }

  private grenades(it: Intent): boolean {
    const w = this.w;
    const h = w.hero;
    for (const g of w.eshots) {
      if (!g.active || g.kind !== 'grenade') continue;
      const x = g.landed ? g.x : g.tx;
      const cy = (g.landed ? g.y : g.ty) + 0.15;
      const bx = Math.min(Math.max(x, h.x - 0.3), h.x + 0.3);
      const by = Math.min(Math.max(cy, h.y), h.y + HERO.h);
      const rad = g.radius || 1.8;
      if (Math.hypot(x - bx, cy - by) > rad + 0.4) {
        const goal = Number.isNaN(it.stopAt) ? h.x + it.dir * 4 : it.stopAt;
        const sg = Math.sign(goal - h.x);
        for (let d = 0.5; d <= Math.min(4, Math.abs(goal - h.x)); d += 0.5) {
          const px = h.x + sg * d;
          const py = Math.max(w.phys.supportY(px, h.y + 1.8), 0);
          const qx = Math.min(Math.max(x, px - 0.3), px + 0.3);
          const qy = Math.min(Math.max(cy, py), py + HERO.h);
          if (Math.hypot(x - qx, cy - qy) < rad + 0.5) {
            it.stopAt = h.x;
            it.why = 'wait grenade';
            return true;
          }
        }
        continue;
      }
      const r = Math.sqrt(Math.max(0, (rad + 0.4) ** 2 - (cy - by) ** 2)) + 0.3;
      if (!this.awareShot(g, 6, 12)) continue;
      const dir = Math.sign(x - h.x) || 1;
      if (g.landed && g.fuse > 0.5 && Math.abs(x - h.x) < 1.3 && Math.abs(g.y - h.y) < 0.4) {
        it.stopAt = x - dir * 0.55;
        it.why = 'kick grenade';
        if (Math.abs(h.x - (x - dir * 0.55)) < 0.35 && h.face === dir) it.boot = true;
        return true;
      }
      for (const side of [-dir, dir]) {
        const to = x + side * r + side * 0.3;
        if (this.walkable(to)) {
          it.stopAt = to;
          it.why = 'flee grenade';
          return true;
        }
      }
    }
    return false;
  }

  private satchels(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    if (this.grenades(it)) return;
    let best: EShot | null = null;
    for (const s of w.eshots) {
      if (!s.active || s.kind !== 'satchel' || !s.landed || s.dud) continue;
      if (Math.abs(s.y - h.y) > 0.8 || Math.abs(s.x - h.x) > 5) continue;
      if (!best || Math.abs(s.x - h.x) < Math.abs(best.x - h.x)) best = s;
    }
    if (!best || !this.aware(`sat${best.tx.toFixed(2)}`, 8, 13)) return;
    const d = best.x - h.x;
    if (best.fuse > 0.75 && Math.abs(d) < 3.6) {
      const dir = Math.sign(d) || 1;
      it.stopAt = best.x - dir * 0.55;
      it.why = 'kick satchel';
      if (Math.abs(d) < 0.95 && h.face === dir) it.boot = true;
      return;
    }
    if (Math.abs(d) < SAPPER.radius + 0.9) {
      it.stopAt = best.x - (Math.sign(d) || 1) * (SAPPER.radius + 1.2);
      it.why = 'flee satchel';
    }
  }

  private harpoons(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    if (!h.grounded) return;
    let duck = false;
    for (const e of w.enemies) {
      if (!alive(e) || e.ek !== 'diver' || e.state !== 'aim' || e.burst !== 0) continue;
      if (Math.abs(e.y - h.y) > 0.4 || Math.sign(h.x - e.x) !== e.face || Math.abs(h.x - e.x) > 14) continue;
      if (this.aware(`aim${e.id}${Math.floor(e.st * 0)}${e.cd.toFixed(0)}`, 5, 10)) duck = true;
    }
    for (const s of w.eshots) {
      if (!s.active || s.kind !== 'harpoon' || s.landed) continue;
      if (Math.abs(s.y - (h.y + 1.1)) > 0.5) continue;
      const d = h.x - s.x;
      if (Math.sign(d) === Math.sign(s.vx) && Math.abs(d) < 5) duck = true;
    }
    if (duck) this.crouchUntil = this.t + 10;
    if (it.why.startsWith('storm') || it.why === 'ramp' || it.why === 'torch dodge') return;
    if ((it.why === 'wave climb' || it.why === 'wave run' || it.why === 'wave step' || it.why === 'wave shift') && Math.abs(it.stopAt - h.x) > 0.3) return;
    if (this.t < this.crouchUntil) {
      it.crouch = true;
      it.why = 'duck';
    }
  }

  private plateOn(x0: number, x1: number): boolean {
    const a = Math.min(x0, x1);
    const b = Math.max(x0, x1);
    return this.w.l3!.plates.some((p) => p.y < 0.2 && p.x1 > a && p.x0 < b);
  }

  private plateLive(r: MatRun): number {
    let t = 0;
    for (const p of this.w.l3!.plates) if (p.y === r.y && p.x1 > r.x0 + 0.01 && p.x0 < r.x1 - 0.01) t = Math.max(t, p.t);
    return t;
  }

  private boltRuns(k: Strike): MatRun | 'hero' | null {
    const w = this.w;
    const s = w.l3!;
    switch (k.target) {
      case 'hero':
        return 'hero';
      case 'ground':
        return steelAt(k.x, k.gy ?? 0);
      case 'mast':
      case 'crane': {
        const m = D.masts.find((q) => Math.abs(q.x - k.x) < 0.01);
        if (!m || k.col) return null;
        return steelAt((m.x0 + m.x1) / 2, m.y);
      }
      case 'rod': {
        const r = s.rods[k.ref ?? 0];
        return r ? steelAt(r.x, r.y) : null;
      }
      case 'welder':
        return steelAt(k.x, k.gy ?? 0);
      default:
        return null;
    }
  }

  private storm(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    const s = w.l3!;
    if (!h.grounded) return;
    if (s.phase === 'boss') return;
    const zone = D.storms.find((q) => !q.col && h.x >= q.x0 - 3 && h.x <= q.x1 + 1);
    const pend: { run: MatRun | 'hero'; t: number }[] = [];
    for (const k of s.strikes as Strike[]) {
      if (!k.active || k.warn <= 0 || k.col) continue;
      if (!this.aware(`k${k.id}`, 8, 13)) continue;
      const run = this.boltRuns(k);
      if (run) pend.push({ run, t: k.warn });
    }
    const live = s.plates.length > 0;
    if (!zone && !pend.length && !live) return;
    const v = HERO.run;
    let tw = Infinity;
    if (zone && h.x >= zone.x0 && s.stormNext !== undefined) tw = s.stormNext;
    const here = steelAt(h.x, h.y);
    const dir = Number.isNaN(it.stopAt) ? it.dir : Math.sign(it.stopAt - h.x) || 0;
    const blocked = (r: MatRun, te: number, tx: number): boolean => {
      const lv = this.plateLive(r);
      if (lv > 0 && lv > te - 0.05) return true;
      for (const q of pend) {
        if (q.run === 'hero') {
          if (q.t > te - 0.1 && q.t < tx + 0.1) return true;
        } else if (q.run === r && q.t < tx + 0.1 && q.t + STORM.live > te - 0.1) return true;
      }
      if (tw < tx && tx > tw + 0.75) return true;
      return false;
    };
    if (here) {
      const tf = (here.x1 - h.x) / v + 0.12;
      const tb = (h.x - here.x0) / v + 0.12;
      let danger = Infinity;
      for (const p of s.plates) {
        if (p.y !== here.y || p.x1 < here.x0 + 0.01 || p.x0 > here.x1 - 0.01) continue;
        if (h.x > p.x0 - 0.45 && h.x < p.x1 + 0.45) danger = 0;
        else if (dir >= 0 && p.x0 > h.x) {
          it.stopAt = Math.min(Number.isNaN(it.stopAt) ? 1e9 : it.stopAt, p.x0 - 0.6);
          it.why = 'storm wait';
          it.boot = false;
        } else if (dir <= 0 && p.x1 < h.x) {
          it.stopAt = Math.max(Number.isNaN(it.stopAt) ? -1e9 : it.stopAt, p.x1 + 0.6);
          it.why = 'storm wait';
          it.boot = false;
        }
      }
      if (it.why === 'storm wait' && danger > 0) return;
      for (const q of pend) if (q.run === 'hero' || q.run === here) danger = Math.min(danger, q.t);
      if (tw + 1.0 < danger && Math.min(tf, tb) > tw) danger = tw + 1.0;
      const fwd = dir >= 0 ? tf : tb;
      if (danger < Infinity && fwd > danger - 0.05) {
        const other = dir >= 0 ? tb : tf;
        if (other < danger - 0.05) {
          it.stopAt = dir >= 0 ? here.x0 - 0.45 : here.x1 + 0.45;
          it.why = 'storm back';
          return;
        }
      }
      if (danger < Infinity) {
        it.stopAt = dir >= 0 ? here.x1 + 0.5 : here.x0 - 0.5;
        it.why = 'storm cross';
        if (Number.isNaN(it.stopAt)) it.dir = dir || 1;
      }
      return;
    }
    const d0 = Number.isNaN(it.stopAt) ? Infinity : it.stopAt - h.x;
    for (const r of GROUND_RUNS.concat(D.runs.filter((q) => q.y > 0))) {
      if (r.mat !== 'steel' || Math.abs(r.y - h.y) > 0.12) continue;
      const ahead = dir >= 0 ? r.x0 - h.x : h.x - r.x1;
      if (ahead < -0.05 || ahead > 1.2) continue;
      if (dir > 0 && d0 < ahead) continue;
      const te = Math.max(0, ahead - 0.35) / v;
      const len = r.x1 - r.x0;
      const tx = te + len / v + 0.25;
      if (blocked(r, te, tx)) {
        it.stopAt = dir >= 0 ? r.x0 - 0.42 : r.x1 + 0.42;
        it.why = 'storm wait';
        it.boot = false;
      }
      break;
    }
  }

  private waveSpan(q: WaveQ, x: number): [number, number] | null {
    const dist = q.side > 0 ? x - q.x : q.x - x;
    if (dist < -0.05) return null;
    let fIn = -1;
    let fOut = -1;
    for (let f = WAVE.hitFrom; f <= WAVE.hitTo; f++) {
      if (FRONT[f] >= dist) {
        if (fIn < 0) fIn = f;
        fOut = f;
      }
    }
    if (fIn < 0) return null;
    return [fIn * WAVE.frame, (fOut + 1) * WAVE.frame];
  }

  private waves(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    const s = w.l3!;
    const q = (s.waves as WaveQ[]).find((v) => v.active && (v.warn > 0 || v.t < 0.75));
    if (!q) return;
    if (!this.aware(`wave${q.x.toFixed(1)}${q.side}`, 8, 13)) return;
    const now = q.warn > 0 ? -q.warn : q.t;
    if (h.y >= WAVE.safeY + 0.02 && h.grounded) {
      if (!this.waveSpan(q, h.x)) return;
      it.stopAt = h.x;
      it.why = 'wave high';
      return;
    }
    if (!h.grounded) return;
    const reachEnd = q.side > 0 ? q.x + FRONT[5] + 0.3 : q.x - FRONT[5] - 0.3;
    const span = this.waveSpan(q, h.x);
    const goingIn = !Number.isNaN(it.stopAt) ? this.waveSpan(q, it.stopAt) : this.waveSpan(q, h.x + it.dir * 2);
    if (!span && !goingIn) return;
    if (!span) {
      it.stopAt = h.x;
      it.why = 'wave wait';
      return;
    }
    const hitIn = span[0] - now;
    let best = NaN;
    let bd = Infinity;
    let bestG: { x0: number; x1: number; y: number } | null = null;
    for (const g of w.level.geo) {
      if (g.kind !== 'solid' || g.y < WAVE.safeY + 0.05 || g.y > 1.7 || g.x1 < 396) continue;
      const sx = Math.min(Math.max(h.x, g.x0 + 0.45), g.x1 - 0.45);
      const dist = Math.abs(sx - h.x);
      const tt = dist / HERO.run + (g.y > 0.6 ? 0.5 : 0.35);
      if (tt > hitIn - 0.05 || dist > 9) continue;
      if (this.loadHits(() => [sx - 0.45, g.y, sx + 0.45, g.y + HERO.h], hitIn + 1.0)) continue;
      if (dist < bd) {
        bd = dist;
        best = sx;
        bestG = g;
      }
    }
    const ed = Math.abs(reachEnd - h.x);
    const walkable = this.flatTo(reachEnd);
    if (walkable && ed / HERO.run + 0.1 < hitIn && ed < bd) {
      it.stopAt = reachEnd;
      it.why = 'wave run';
      return;
    }
    if (bestG) {
      it.stopAt = best;
      it.why = 'wave climb';
      if (Math.abs(h.x - best) < 0.9 + (bestG.x1 - bestG.x0) / 2 && h.y < bestG.y - 0.1 && Math.abs(h.x - best) > 0.05) it.jumpNow = true;
      return;
    }
    const dist = q.side > 0 ? h.x - q.x : q.x - h.x;
    if (dist < 3.0 && q.warn > 0.25) {
      const x = q.side > 0 ? q.x + 3.4 : q.x - 3.4;
      if (this.flatTo(x)) {
        it.stopAt = x;
        it.why = 'wave step';
        return;
      }
    }
    it.why = 'wave jump';
    it.stopAt = h.x;
    const lo = span[1] - 0.6 + 0.02;
    const hi = span[0] - 0.05;
    let tj = (lo + hi) / 2;
    if (hi < lo) tj = hi;
    const key = `wj${q.x.toFixed(1)}`;
    let jit = this.seen.get(key);
    if (jit === undefined) {
      jit = this.r.int(-2, 2);
      this.seen.set(key, jit);
    }
    tj += Math.max(-1, Math.min(1, jit / Math.max(1, (hi - lo) / DT / 2))) * Math.max(0, (hi - lo) / 2 - DT);
    const lead = Math.max(0, tj - now);
    if (!this.jumpSafeAt(h.x, h.y, 0, false, lead)) {
      let bx = NaN;
      for (let k = 1; k <= 24; k++) {
        for (const sg of [1, -1]) {
          const x = h.x + sg * k * 0.25;
          if (!Number.isNaN(bx)) break;
          if ((k * 0.25) / HERO.run > lead - 0.12 || !this.flatTo(x)) continue;
          const sp = this.waveSpan(q, x);
          if (sp && !this.jumpSafeAt(x, h.y, 0, false, lead)) continue;
          bx = x;
        }
        if (!Number.isNaN(bx)) break;
      }
      if (!Number.isNaN(bx)) {
        it.stopAt = bx;
        it.why = 'wave shift';
        return;
      }
    }
    if (now >= tj - DT / 2 && now < span[1]) it.jumpNow = true;
  }

  private walkable(x: number): boolean {
    const w = this.w;
    const h = w.hero;
    const dir = Math.sign(x - h.x);
    for (let d = 0; d <= Math.abs(x - h.x); d += 0.25) {
      const px = h.x + dir * d;
      if (w.phys.wallAt(px + (dir * HERO.w) / 2, h.y + 0.1) || w.phys.supportY(px, h.y + 0.14) <= GEO.waterY + 0.01) return false;
    }
    return true;
  }

  private flatTo(x: number): boolean {
    const w = this.w;
    const h = w.hero;
    const dir = Math.sign(x - h.x);
    for (let d = 0; d <= Math.abs(x - h.x); d += 0.25) {
      const px = h.x + dir * d;
      if (Math.abs(w.phys.supportY(px, h.y + 0.14) - h.y) > 0.05 || w.phys.wallAt(px + dir * HERO.w / 2, h.y)) return false;
    }
    return true;
  }

  private loadAt(l: Load, ahead: number): { x: number; y: number; v: number } {
    const t = l.t + ahead;
    const k = (2 * Math.PI * t) / l.period;
    const ang = l.amp * Math.sin(k);
    const dang = l.amp * Math.cos(k) * ((2 * Math.PI) / l.period);
    return { x: l.pivotX + l.len * Math.sin(ang), y: l.pivotY - l.len * Math.cos(ang), v: l.len * Math.cos(ang) * dang };
  }

  private loadHits(box: (tau: number) => [number, number, number, number] | null, T: number, t0 = 0): boolean {
    const s = this.w.l3!;
    for (const l of s.loads ?? []) {
      if (l.kind !== 'swing') continue;
      for (let tau = 0; tau <= T; tau += 2 * DT) {
        const b = box(tau);
        if (!b) break;
        const p = this.loadAt(l, t0 + tau);
        if (Math.abs(p.v) < LOADS.hurtV * 0.6) continue;
        if (b[2] + 0.15 < p.x - l.w / 2 || b[0] - 0.15 > p.x + l.w / 2) continue;
        if (b[3] + 0.1 < p.y - l.h / 2 || b[1] > p.y + l.h / 2 - 0.15) continue;
        return true;
      }
    }
    return false;
  }

  private jumpSafe(dir: number, short = false): boolean {
    const h = this.w.hero;
    return this.jumpSafeAt(h.x, h.y, dir, short, 0);
  }

  private jumpSafeAt(x0: number, y0: number, dir: number, short: boolean, t0: number): boolean {
    const vx = dir * HERO.run;
    const arc: number[] = [];
    let y = 0;
    let vy = HERO.launch;
    for (let t = 0; t < 1.2; t += DT) {
      if (short && t >= 6 * DT && vy > 0 && arc.length === 6) vy *= HERO.cut;
      vy -= HERO.gravity * (vy < 0 ? HERO.fallMul : 1) * DT;
      y += vy * DT;
      arc.push(y);
      if (y < -0.2) break;
    }
    const bounce = this.foes().some((e) => Math.abs(e.x - (x0 + vx * 0.4)) < 2.2 && Math.abs(e.y - y0) < 1.2);
    return !this.loadHits((tau) => {
      if (bounce) {
        const x = x0 + vx * Math.min(tau, 0.7);
        return tau > 1.4 ? null : [x - 0.4, y0, x + 0.4, y0 + 5.5];
      }
      const k = Math.round(tau / DT);
      if (k >= arc.length) return null;
      const x = x0 + vx * tau;
      return [x - 0.4, y0 + arc[k], x + 0.4, y0 + arc[k] + HERO.h];
    }, 1.4, t0);
  }

  private loadGuard(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    if (!h.grounded || h.y < 0.2) return;
    const s = w.l3!;
    const l = (s.loads ?? []).find((q) => q.kind === 'swing' && Math.abs(q.x - h.x) < 6);
    if (!l) return;
    if (rt(w).loadSurf.some((sf) => w.phys.surfs.indexOf(sf) === h.on)) return;
    if (!this.loadHits(() => [h.x - 0.4, h.y, h.x + 0.4, h.y + HERO.h], 0.8)) return;
    const away = Math.sign(h.x - l.pivotX) || -1;
    it.stopAt = h.x + away * 1.6;
    it.why = 'load dodge';
  }

  private bullets(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    if (!h.grounded) return;
    let duck = false;
    for (const sh of w.eshots) {
      if (!sh.active || (sh.kind !== 'bullet' && sh.kind !== 'tracer')) continue;
      const dx = sh.x - h.x;
      const coming = (dx > 0 && sh.vx < 0) || (dx < 0 && sh.vx > 0) || Math.abs(dx) < 0.7;
      if (!coming || Math.abs(dx) > 5) continue;
      const at = (x: number): number => sh.y + sh.vy * (Math.abs(x - sh.x) / Math.max(0.1, Math.abs(sh.vx))) - h.y;
      const reach = HERO.hurtHalfW + sh.r;
      const low = Math.min(at(h.x - reach), at(h.x + reach));
      if (low > HERO.h - HERO.hurtTopInset + sh.r + 0.05 || low < -0.3) continue;
      if (low > CROUCH_H + sh.r + 0.01) duck = true;
    }
    if (duck) this.crouchUntil = Math.max(this.crouchUntil, this.t + 4);
  }

  private landIn(): { t: number; k: Strike | null } {
    const s = this.w.l3!;
    let best: Strike | null = null;
    for (const k of s.strikes as Strike[]) if (k.active && k.warn > 0 && (!best || k.warn < best.warn)) best = k;
    if (best) return { t: best.warn, k: best };
    return { t: (s.anvil.stormT ?? 4) + STORM.warn, k: null };
  }

  private steelBad(x: number, by: number): boolean {
    if (!steelAt(x, 0)) return false;
    if (this.plateOn(x - 0.45, x + 0.45)) return true;
    const s = this.w.l3!;
    if (s.phase !== 'boss' || s.anvil.half !== 2) return false;
    const L = this.landIn();
    if (L.k && L.k.target !== 'hero' && L.k.target !== 'ground' && L.k.target !== 'rod') return false;
    return L.t < by;
  }

  private boss(it: Intent): void {
    const w = this.w;
    const h = w.hero;
    const s = w.l3!;
    if (s.phase !== 'boss') return;
    const a = s.anvil as Required<Anvil>;
    if (a.state === 'off' || a.state === 'dead' || a.state === 'dying' || a.state === 'enter') return;
    it.face = 1;
    const half2 = a.half === 2;
    const lo = D.bossX0 + 0.5;
    const rod = (s.rods as Required<Rod>[])[1];
    const onSteel = h.y < 0.2 && !!steelAt(h.x, 0);
    const wood = [491.95, 495.7];
    let woodX = wood[0];
    for (const x of wood) if (Math.abs(x - h.x) < Math.abs(woodX - h.x)) woodX = x;
    if (half2 && onSteel && h.grounded) {
      const L = this.landIn();
      const danger = this.plateOn(h.x - 0.45, h.x + 0.45) || !L.k || L.k.target === 'hero' || L.k.target === 'ground' || L.k.target === 'rod';
      const edge = h.x > 496.4 ? 496.4 - 0.45 : h.x;
      const need = Math.abs(h.x - edge) / HERO.run + 0.35;
      if (danger && L.t < need + 0.25) {
        it.stopAt = edge - 0.3;
        it.why = 'storm out';
        it.boot = false;
        if (L.t < need - 0.05 && Math.abs(h.x - edge) < 3.2) it.jumpNow = true;
        return;
      }
    }
    if (a.state === 'blastTele' || (a.state === 'blast' && a.t < 0.2)) {
      if (this.aware(`blast${a.cycle}`, 6, 12)) {
        if (h.x < 493.2 && h.grounded) it.stopAt = h.x;
        else if (h.grounded) it.crouch = true;
        it.why = 'blast';
        return;
      }
    }
    for (const sh of w.eshots) {
      if (!sh.active || sh.kind !== 'cannon') continue;
      if (!this.aware(`shell${sh.tx.toFixed(2)}${sh.ty.toFixed(2)}`, 8, 13)) continue;
      const r = (sh.radius || ANVIL.shellR) + 0.6;
      if (Math.abs(h.x - sh.tx) < r) {
        const others = w.eshots.filter((q) => q.active && q.kind === 'cannon');
        let best = h.x;
        let bd = Infinity;
        for (let x = lo; x <= 498.8; x += 0.25) {
          if (others.some((q) => Math.abs(x - q.tx) < (q.radius || ANVIL.shellR) + 0.6)) continue;
          const d = Math.abs(x - h.x);
          if (this.steelBad(x, d / HERO.run + 1.2)) continue;
          if (d < bd) {
            bd = d;
            best = x;
          }
        }
        it.stopAt = best;
        it.why = 'dodge shell';
        return;
      }
    }
    for (const sh of w.eshots) {
      if (!sh.active || sh.kind !== 'dud' || sh.hp > 0) continue;
      if (w.eshots.some((q) => q.active && q.kind === 'cannon')) break;
      if (!this.aware(`dud${sh.x.toFixed(2)}`, 8, 14)) continue;
      if (a.state === 'blastTele' || a.state === 'blast') break;
      const bx = sh.x - 0.55;
      const by = Math.abs(bx - h.x) / HERO.run + 1.6;
      if (this.steelBad(bx, by) || this.steelBad(bx + 1.0, by) || this.steelBad(bx + 2.0, by)) break;
      it.stopAt = bx;
      it.why = 'boot dud';
      if (Math.abs(h.x - bx) < 0.35 && h.face > 0) it.boot = true;
      return;
    }
    if (a.state === 'dazed' && a.ramp && (a.dazeT > 0.8 || h.y > 0.5) && a.cmdr !== 'bonk' && !this.plateOn(h.x, a.rampX0) && !(h.y < 0.2 && this.steelBad(a.rampX0, 1.6))) {
      it.why = 'ramp';
      it.stopAt = NaN;
      it.dir = 1;
      if (!h.grounded && h.x > ANVIL.bodyX0 + 0.5) it.stopAt = ANVIL.x + ANVIL.cupola[0] - 0.3;
      else if (h.y > ANVIL.bodyTop - 0.2 && h.grounded) {
        it.stopAt = ANVIL.x + ANVIL.cupola[0] - 0.8;
        if (Math.abs(h.x - it.stopAt) < 0.3 && Math.abs(h.vx) < 1.0) it.jumpNow = true;
      } else if (h.grounded && h.y > 0.5 && h.x > a.rampX1 - 0.9) it.jumpNow = true;
      else if (h.grounded && h.y < 0.5) {
        const up = Math.abs(a.barrels - ANVIL.droop) < 1;
        const r = (ANVIL.droop * Math.PI) / 180;
        const rx0 = ANVIL.x + ANVIL.pivot[0] + ANVIL.ramp0[0] * Math.cos(r) + ANVIL.ramp0[1] * Math.sin(r);
        if (!up && h.x > rx0 - 1.6) it.stopAt = rx0 - 1.2;
        else if (up && h.x > rx0 - 1.3 && h.x < ANVIL.bodyX0 - 0.6) it.jumpNow = true;
      }
      return;
    }
    if (h.y > ANVIL.bodyTop - 0.2 && h.x > ANVIL.bodyX0) {
      it.stopAt = ANVIL.bodyX0 - 1.5;
      it.why = 'off turret';
      return;
    }
    const fresh = this.foes().filter((e) => e.ek === 'diver' && e.spot === 3);
    if (!half2) {
      if (fresh.length) return;
      it.stopAt = 494.9;
      it.why = 'boss stand';
      return;
    }
    if (rod && rod.active && rod.state === 'lying' && !rod.armed) {
      const bx = rod.x - 0.6;
      const L = this.landIn();
      const trip = Math.abs(bx - h.x) / HERO.run + 1.2;
      const woodBoot = !steelAt(bx, 0);
      const ok = woodBoot || (!L.k && (s.anvil.stormT ?? 0) > trip + 0.15 && !this.plateOn(Math.min(h.x, bx), Math.max(h.x, bx)));
      if (ok && a.state !== 'blastTele' && a.state !== 'salvoTele') {
        it.stopAt = bx;
        it.why = 'boot rod';
        if (Math.abs(h.x - bx) < 0.3 && h.face > 0) it.boot = true;
        return;
      }
    }
    if (rod && rod.active && rod.state === 'lying' && Math.abs(rod.x - 495.7) < 0.5) woodX = 495.1;
    it.stopAt = woodX;
    it.why = 'half2 wood';
  }

  private flight(inp: InputFrame): void {
    const w = this.w;
    const s = w.l3!;
    const p = s.plane as Required<Plane>;
    if (s.phase === 'landing' || (p.state !== 'fly' && p.state !== 'roll')) return;
    if (this.tapRelease === this.t) {
      inp.jump = false;
    }
    const threat = this.rollThreat(p);
    if (threat && p.rollCd <= 0 && p.state === 'fly' && this.t - this.lastJump > 12) {
      inp.jump = true;
      inp.jumpPressed = true;
      this.lastJump = this.t;
      this.tapRelease = this.t + this.r.int(3, 6);
      this.stats.rolls++;
    } else if (this.t < this.tapRelease) inp.jump = true;
    if (this.t >= this.flightAct.until) {
      const best = this.plan(p);
      this.flightAct = { mx: best.mx, climb: best.climb, until: this.t + this.r.int(4, 7) };
    }
    inp.mx = this.flightAct.mx;
    if (this.flightAct.climb > 0) inp.up = true;
    if (this.flightAct.climb < 0) inp.down = true;
    if (this.bombNow(p) && this.t - this.lastBoot > 30) {
      inp.rollPressed = true;
      this.lastBoot = this.t;
      this.stats.bombs++;
    }
    const jets = (s.jets as Required<Jet>[]).filter((j) => j.active && j.state !== 'fall' && j.state !== 'out');
    if (jets.some((j) => Math.abs(j.y - p.y) < 1.2 && j.x > p.x)) inp.fire = true;
  }

  private maxY(): number {
    return Math.min(this.w.camTop - PLANE.topPad, 6.0);
  }

  private inPlane(px: number, py: number, x: number, y: number, r: number): boolean {
    const a = x >= px - PLANE.hw - r && x <= px + PLANE.hw + r && y >= py + PLANE.hy0 - r && y <= py + PLANE.hy1 + r;
    const b = x >= px - 2.2 - r && x <= px + 2.2 + r && y >= py + PLANE.fy0 - r && y <= py + PLANE.fy1 + r;
    return a || b;
  }

  private boxHits(px: number, py: number, x0: number, y0: number, x1: number, y1: number): boolean {
    const a = x1 >= px - PLANE.hw && x0 <= px + PLANE.hw && y1 >= py + PLANE.hy0 && y0 <= py + PLANE.hy1;
    const b = x1 >= px - 2.2 && x0 <= px + 2.2 && y1 >= py + PLANE.fy0 && y0 <= py + PLANE.fy1;
    return a || b;
  }

  private danger(px: number, py: number, t: number, step: number): number {
    const w = this.w;
    const s = w.l3!;
    let cost = 0;
    for (const f of s.flak as Required<Flak>[]) {
      if (!f.active || f.warn <= 0) continue;
      if (Math.abs(f.warn - t) <= step / 2 + 1e-6 && this.inPlane(px, py, f.x, f.y, f.r * 0.75 + 0.15)) cost += 10;
    }
    for (const e of w.eshots) {
      if (!e.active || (e.kind !== 'tracer' && e.kind !== 'bullet')) continue;
      const ex = e.x + e.vx * t;
      const ey = e.y + e.vy * t;
      if (this.inPlane(px, py, ex, ey, e.r + 0.15)) cost += 5;
    }
    for (const cb of s.cables ?? []) {
      if (px + PLANE.hw < cb.x0 || px - PLANE.hw > cb.x1) continue;
      for (let x = Math.max(cb.x0, px - PLANE.hw); x <= Math.min(cb.x1, px + PLANE.hw); x += 0.4) {
        const u = (x - cb.x0) / (cb.x1 - cb.x0);
        const y = cb.y0 + (cb.y1 - cb.y0) * u - cb.sag * 4 * u * (1 - u);
        if (this.inPlane(px, py, x, y, 0.2)) {
          cost += 9;
          break;
        }
      }
    }
    for (const l of (s.loads ?? []) as Required<Load>[]) {
      if (l.kind !== 'hoist') continue;
      const y = l.lo + (l.hi - l.lo) * hoistAt((l.t + t) / l.period);
      if (this.boxHits(px, py, l.x - l.w / 2 - 0.2, y - l.h / 2 - 0.2, l.x + l.w / 2 + 0.2, y + l.h / 2 + 0.2)) cost += 9;
    }
    for (const b of s.barges as Required<Barge>[]) {
      if (!b.active || b.state !== 'float') continue;
      if (this.boxHits(px, py, b.x - 3.2, 0, b.x + 3.2, 1.8)) cost += 9;
    }
    for (const k of s.strikes as Required<Strike>[]) {
      if (!k.active || !k.col || k.warn <= 0 || k.target !== 'sea') continue;
      if (Math.abs(k.warn - t) <= step / 2 + 1e-6 && Math.abs(px - k.x) < STORM.colHalf + PLANE.hw * 0.7 + 0.3) cost += 9;
    }
    const sc = s.scrollV ?? 0;
    for (const j of s.jets as Required<Jet>[]) {
      if (!j.active || j.state === 'fall') continue;
      const jx = j.x + sc * t;
      if (this.boxHits(px, py, jx - 0.5, j.y - 0.1, jx + 0.5, j.y + 1.5)) cost += 2;
    }
    for (const bm of s.beams ?? []) {
      if (!bm.active) continue;
      const dx = px - bm.x;
      const dy = py - bm.y;
      const along = dx * Math.cos(bm.ang) + dy * Math.sin(bm.ang);
      const across = Math.abs(-dx * Math.sin(bm.ang) + dy * Math.cos(bm.ang));
      if (along > 0 && along < bm.len && across < 1.2) cost += 0.6;
    }
    return cost;
  }

  private plan(p: Required<Plane>): { mx: number; climb: number } {
    const w = this.w;
    const s = w.l3!;
    const c = w.cam;
    const sc = s.scrollV ?? 0;
    const top = this.maxY();
    const jets = (s.jets as Required<Jet>[]).filter((j) => j.active && j.state !== 'fall' && j.state !== 'out');
    let prefY = Math.min(top, 3.2);
    if (jets.length) prefY = Math.max(PLANE.minY, Math.min(top, jets[0].y));
    const ahead = (x0: number, x1: number): boolean => x1 > p.x - 4 && x0 < p.x + 16;
    if (s.barges.some((b) => b.active && b.state === 'float' && ahead(b.x - 3, b.x + 3))) prefY = Math.max(prefY, Math.min(top, 3.4));
    for (const cb of s.cables ?? []) if (ahead(cb.x0, cb.x1)) prefY = top >= 3.75 ? Math.max(3.75, Math.min(top, 4.1)) : PLANE.minY;
    const prefX = c.x + c.w * 0.42;
    let best = { mx: 0, climb: 0 };
    let bc = Infinity;
    const H = 1.3;
    const step = 0.05;
    for (const mx of [0, 1, -1]) {
      for (const climb of [0, 1, -1]) {
        let x = p.x;
        let y = p.y;
        let cost = 0;
        for (let t = step; t <= H + 1e-6; t += step) {
          const camX = c.x + sc * t;
          x = Math.min(Math.max(x + (sc + mx * PLANE.speed) * step, camX + PLANE.marginX), camX + c.w - PLANE.marginX);
          y = Math.min(Math.max(y + climb * PLANE.speed * step, PLANE.minY), Math.max(PLANE.minY, top));
          const k = this.danger(x, y, t, step);
          cost += k * (1.4 - t * 0.5);
        }
        cost += Math.abs(y - prefY) * 0.6 + Math.abs(x - (prefX + sc * H)) * 0.08;
        if (mx === this.flightAct.mx && climb === this.flightAct.climb) cost -= 0.15;
        if (cost < bc - 1e-9) {
          bc = cost;
          best = { mx, climb };
        }
      }
    }
    return best;
  }

  private rollThreat(p: Required<Plane>): boolean {
    const w = this.w;
    const s = w.l3!;
    if (p.inv > 0.3) return false;
    for (const f of s.flak as Required<Flak>[]) {
      if (!f.active || f.warn <= 0 || f.warn > 0.12) continue;
      if (this.inPlane(p.x, p.y, f.x, f.y, f.r * 0.75)) return true;
    }
    for (const e of w.eshots) {
      if (!e.active || (e.kind !== 'tracer' && e.kind !== 'bullet')) continue;
      for (let t = 0; t <= 0.12; t += 0.02) {
        const vx = p.vx;
        if (this.inPlane(p.x + vx * t, p.y + p.vy * t, e.x + e.vx * t, e.y + e.vy * t, e.r)) return true;
      }
    }
    for (const j of s.jets as Required<Jet>[]) {
      if (!j.active || j.state === 'fall') continue;
      if (this.boxHits(p.x + 1.0, p.y, j.x - 0.5, j.y, j.x + 0.5, j.y + 1.4)) return true;
    }
    for (const k of s.strikes as Required<Strike>[]) {
      if (!k.active || !k.col || k.warn <= 0 || k.warn > 0.1 || k.target !== 'sea') continue;
      if (Math.abs(p.x - k.x) < STORM.colHalf + PLANE.hw * 0.7) return true;
    }
    return false;
  }

  private bombNow(p: Required<Plane>): boolean {
    const s = this.w.l3!;
    if (p.bombCd > 0 || p.state !== 'fly') return false;
    const fall = Math.sqrt((2 * Math.max(0.1, p.y + PLANE.bay[1] - 1.2)) / PLANE.bombG);
    const vx = (s.scrollV ?? 0) + (p.vx - (s.scrollV ?? 0)) * 0.6;
    const lx = p.x + PLANE.bay[0] + vx * fall;
    for (const b of s.barges as Required<Barge>[]) {
      if (!b.active || b.state !== 'float') continue;
      if (Math.abs(lx - b.x) < 1.6) return true;
    }
    return false;
  }
}

export function play(f: Framing, seed: number, ticks?: number[][], debug = false): RunResult {
  const w = new World(LEVEL3, seed);
  w.setView(f.w, f.top, f.portrait);
  w.snapCamera();
  const bot = new L3Bot(w, seed);
  bot.debug = debug;
  bot.dense = process.argv.includes('--dense');
  const max = 60 * 60 * 9;
  let duds = 0;
  let rodArcs = 0;
  let capHops = 0;
  let lastLog = -1;
  for (let i = 0; i < max; i++) {
    const inp = bot.step();
    if (ticks) {
      let bits = 0;
      BITS.forEach((k, b) => {
        if (inp[k]) bits |= 1 << b;
      });
      ticks.push([inp.mx, bits]);
    }
    w.step(inp);
    for (let k = 0; k < w.events.n; k++) {
      const e = w.events.items[k];
      if (e.type === 'punt' && e.s === 'dud') duds++;
      if (e.type === 'rod_arc') rodArcs++;
      if (e.type === 'captain_bonk') capHops++;
      if (debug && /herodown|hurt|checkpoint|respawn|plane_hit|anvil_|turret_death|captain|rod_|dawn|wave_hit|ride_|plane_burn/.test(e.type)) {
        bot.log.push(`${(w.ticks * DT).toFixed(2)} ${e.type} ${e.x.toFixed(2)},${e.y.toFixed(2)} ${e.a.toFixed(2)} ${e.b.toFixed(2)} ${e.s} | hero ${w.hero.x.toFixed(2)},${w.hero.y.toFixed(2)} hp ${w.hero.hp} why ${bot.why}`);
      }
    }
    w.events.clear();
    if (debug) {
      const sec = Math.floor(w.ticks / (bot.dense ? 6 : 30));
      if (sec !== lastLog) {
        lastLog = sec;
        const s = w.l3!;
        const p = s.plane;
        const h = w.hero;
        const extra = s.phase === 'flight' ? `plane ${p.x.toFixed(1)},${p.y.toFixed(2)} ${p.state} arm ${p.armour}` : s.phase === 'boss' ? `anvil ${s.anvil.state} hp ${s.anvil.hp.toFixed(1)} barrels ${s.anvil.barrels.toFixed(0)}` : '';
        const ks = (s.strikes as Strike[]).filter((k) => k.active).map((k) => `K:${k.target}@${k.x.toFixed(1)} w${k.warn.toFixed(2)}`);
        const pl = s.plates.map((q) => `P:${q.x0.toFixed(1)}-${q.x1.toFixed(1)} ${q.t.toFixed(2)}`);
        const wv = (s.waves as { active: boolean; side: number; x: number; warn: number; t: number }[]).filter((q) => q.active).map((q) => `W:${q.side > 0 ? '>' : '<'}${q.x.toFixed(1)} w${q.warn.toFixed(2)} t${q.t.toFixed(2)}`);
        const ld = (s.loads ?? []).filter((l) => l.kind === 'swing' && Math.abs(l.x - h.x) < 6).map((l) => `L:${l.x.toFixed(2)},${l.y.toFixed(2)}`);
        const es0 = ks.concat(pl, wv, ld);
        const es = es0.concat(w.enemies.filter((e) => e.active && e.state !== 'dead' && Math.abs(e.x - h.x) < 12).map((e) => `${e.ek}:${e.state}/${e.anim}@${e.x.toFixed(1)},${e.y.toFixed(1)}`));
        console.log(`t=${(w.ticks * DT).toFixed(2)} ${s.phase} x=${h.x.toFixed(2)} y=${h.y.toFixed(2)} vx=${h.vx.toFixed(1)} mx=${bot.mxNow} g=${h.grounded ? 1 : 0} hp=${h.hp} gr=${h.grenades} why=${bot.why} ${extra} | ${es.join(' ')}`);
      }
      for (const l of bot.log.splice(0)) console.log('   ' + l);
    }
    const err = w.check();
    if (err) return result(w, bot, false, `invalid state: ${err}`, duds, rodArcs, capHops);
    if (w.phase === 'done' || w.phase === 'victory') return result(w, bot, true, 'victory', duds, rodArcs, capHops);
    if (w.deaths > 8) return result(w, bot, false, `too many deaths at x=${w.hero.x.toFixed(1)}`, duds, rodArcs, capHops);
  }
  return result(w, bot, false, `ran out of time at x=${w.hero.x.toFixed(1)} (${w.l3!.phase})`, duds, rodArcs, capHops);
}

export function fingerprint(w: World): string {
  const h = w.hero;
  const s = w.l3!;
  return `${w.ticks} ${w.phase} ${s.phase} ${h.x.toFixed(6)},${h.y.toFixed(6)} hp ${h.hp} deaths ${w.deaths} hits ${w.hitsTaken} anvil ${s.anvil.hp.toFixed(4)} ${s.anvil.state} score ${w.score}`;
}

export function replay(file: string): { print: string; ticks: number } {
  const r = JSON.parse(readFileSync(file, 'utf8')) as { level: number; seed: number; view: { w: number; top: number; portrait: boolean }; ticks: [number, number][] };
  const w = new World(LEVEL3, r.seed);
  w.setView(r.view.w, r.view.top, !!r.view.portrait);
  w.snapCamera();
  const f = emptyInput();
  for (const t of r.ticks) {
    f.mx = t[0];
    for (let k = 0; k < BITS.length; k++) (f as unknown as Record<string, boolean>)[BITS[k]] = (t[1] & (1 << k)) !== 0;
    w.step(f);
    w.events.clear();
  }
  return { print: fingerprint(w), ticks: r.ticks.length };
}

function result(w: World, bot: L3Bot, ok: boolean, msg: string, duds: number, rodArcs: number, capHops: number): RunResult {
  return {
    print: fingerprint(w),
    ok,
    msg,
    ticks: w.ticks,
    time: w.ticks * DT,
    deaths: w.deaths,
    hits: w.hitsTaken,
    hops: w.hopCount,
    boots: bot.stats.boots,
    rolls: bot.stats.rolls,
    bombs: bot.stats.bombs,
    armour: w.l3!.plane.armour,
    duds,
    rodArcs,
    capHops,
  };
}

function line(r: RunResult): string {
  return `${r.ok ? 'PASS' : 'FAIL'} ${r.msg} | ${r.time.toFixed(0)} s, deaths ${r.deaths}, hits ${r.hits}, hops ${r.hops}, boots ${r.boots}, rolls ${r.rolls}, bombs ${r.bombs}, duds back ${r.duds}, rod arcs ${r.rodArcs}, captain hops ${r.capHops}`;
}

function main(): void {
  const args = process.argv.slice(2);
  const opt = (k: string, d: string): string => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
  const debug = args.includes('--debug');
  let framings = FRAMINGS;
  if (args.includes('--view')) {
    const [vw, vt, vp] = opt('--view', '14.7,6.6,0').split(',');
    framings = [{ name: 'custom', w: Number(vw), top: Number(vt), portrait: vp === '1' || vp === 'true' }];
  } else if (args.includes('--framing')) framings = FRAMINGS.filter((f) => f.name === opt('--framing', ''));
  const seeds = args.includes('--seed') ? [Number(opt('--seed', '1'))] : (args.includes('--seeds') ? opt('--seeds', '1,2,3,4,5') : '1,2,3,4,5').split(',').map(Number);
  if (args.includes('--record')) {
    const f = framings[0];
    const seed = seeds[0];
    const ticks: number[][] = [];
    const r = play(f, seed, ticks, debug);
    const file = opt('--record', 'replay.json');
    writeFileSync(file, JSON.stringify({ level: 3, seed, view: { w: f.w, top: f.top, portrait: f.portrait }, ticks }));
    console.log(`${f.name} seed ${seed}: ${line(r)} (recorded ${ticks.length} ticks to ${file})`);
    const back = replay(file);
    const same = back.print === r.print;
    console.log(`replay ${same ? 'matches' : 'DIFFERS'}: ${back.print}${same ? '' : `\n   bot run: ${r.print}`}`);
    if (!r.ok || !same) process.exit(1);
    return;
  }
  if (args.includes('--replay')) {
    const back = replay(opt('--replay', 'replay.json'));
    console.log(`replayed ${back.ticks} ticks: ${back.print}`);
    return;
  }
  let fails = 0;
  for (const f of framings) {
    for (const seed of seeds) {
      const r = play(f, seed, undefined, debug);
      if (!r.ok) fails++;
      console.log(`${f.name.padEnd(16)} seed ${seed}: ${line(r)}`);
    }
  }
  console.log(fails ? `\nlevel 3 bot: ${fails} run(s) failed` : '\nlevel 3 bot: every run reached the victory');
  if (fails) process.exit(1);
}

if ((process.argv[1] ?? '').replace(/\\/g, '/').endsWith('tools/sim/l3/bot.ts')) main();
