import { readFileSync, writeFileSync } from 'node:fs';
import { World } from '../../../src/sim/world';
import { LEVEL2 } from '../../../src/data/level2';
import { DT } from '../../../src/data/defs';
import { emptyInput, type Enemy, type InputFrame } from '../../../src/sim/types';
import { alive } from '../../../src/sim/enemies';
import { heroJeep } from '../../../src/sim/l2/l2';
import { L2, ROAD, VULT } from '../../../src/sim/l2/defs';
import type { L2State } from '../../../src/sim/l2/types';

interface Framing {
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
const SEEDS = [7, 1234, 4242, 99, 2024];
const JUMP_FULL = 22;

interface Span {
  x0: number;
  x1: number;
  t: number;
}

class Bot {
  jumpHold = 0;
  dir = 0;
  dirT = 99;
  bootCd = 0;
  hopCd = 0;
  waitT = 0;
  crouchT = 0;
  lastPhase = '';

  think(w: World, inp: InputFrame): void {
    inp.mx = 0;
    inp.up = false;
    inp.down = false;
    inp.jump = false;
    inp.jumpPressed = false;
    inp.rollPressed = false;
    inp.grenadePressed = false;
    inp.fire = false;
    inp.auto = true;
    this.dirT++;
    if (this.bootCd > 0) this.bootCd--;
    if (this.hopCd > 0) this.hopCd--;
    if (this.crouchT > 0) this.crouchT--;
    const h = w.hero;
    if (h.down || w.phase !== 'play') {
      this.jumpHold = 0;
      return;
    }
    if (this.jumpHold > 0) {
      inp.jump = true;
      this.jumpHold--;
    }
    const l2 = w.l2 as L2State;
    if (l2.phase !== this.lastPhase) {
      this.lastPhase = l2.phase;
      this.waitT = 0;
    }
    if (h.ride) {
      this.drive(w, inp);
      return;
    }
    switch (l2.phase) {
      case 'quarry':
        this.quarry(w, inp);
        break;
      case 'chase':
        this.stranded(w, inp);
        break;
      case 'leap':
        break;
      case 'catch':
        this.caught(w, inp);
        break;
      case 'convoy':
        this.convoy(w, inp);
        break;
      case 'boss':
        this.boss(w, inp);
        break;
      case 'gate':
        break;
    }
  }

  private press(inp: InputFrame, ticks = JUMP_FULL): void {
    if (this.jumpHold > 0) return;
    inp.jumpPressed = true;
    inp.jump = true;
    this.jumpHold = ticks;
  }

  private steer(inp: InputFrame, d: number): void {
    if (d !== 0 && this.dir !== 0 && d !== this.dir && this.dirT < 8) d = this.dir;
    if (d !== this.dir) {
      this.dir = d;
      this.dirT = 0;
    }
    inp.mx = d;
  }

  private go(w: World, inp: InputFrame, tx: number, tol = 0.2, jumps = true): boolean {
    const h = w.hero;
    const dx = tx - h.x;
    if (Math.abs(dx) < tol) {
      this.steer(inp, 0);
      return true;
    }
    const d = Math.sign(dx);
    this.steer(inp, d);
    if (!jumps || !h.grounded || this.jumpHold > 0) return false;
    const P = w.phys;
    const top = P.supportY(h.x + d * 0.62, h.y + 2.5);
    if (top > h.y + 0.14) {
      this.press(inp);
      return false;
    }
    const near = P.supportY(h.x + d * 0.4, h.y + 0.1);
    if (near < h.y - 0.45 && Math.abs(dx) > 0.6) {
      const road = w.stream.on;
      if (road || near < h.y - 2.0) {
        for (let k = 0.8; k <= 3.2; k += 0.1) {
          const s = P.supportY(h.x + d * k, h.y + 2.2);
          if (s > (road ? 0.5 : near + 0.3) && s >= h.y - 1.4) {
            this.press(inp);
            return false;
          }
        }
      }
    }
    return false;
  }

  private dangers(w: World): Span[] {
    const h = w.hero;
    const out: Span[] = [];
    for (const s of w.eshots) {
      if (!s.active || !(s.radius > 0)) continue;
      const k = s.kind as string;
      if (k === 'mortar' || k === 'vbomb') {
        if (s.landed || s.hp > 0) continue;
      } else if (k !== 'grenade' && k !== 'cannon' && k !== 'bomblet') continue;
      if (Math.abs(h.y - s.ty) > 1.7) continue;
      const r = s.radius * 0.85 + 0.26 + 0.35;
      out.push({ x0: s.tx - r, x1: s.tx + r, t: s.fuse });
    }
    return out;
  }

  private inDanger(sp: Span[], x: number): boolean {
    for (const s of sp) if (x > s.x0 && x < s.x1) return true;
    return false;
  }

  private standable(w: World, x: number): boolean {
    const h = w.hero;
    const s = w.phys.supportY(x, h.y + 0.3);
    if (w.stream.on && s < 0.5) return false;
    return s >= h.y - 0.7;
  }

  private dodge(w: World, inp: InputFrame): boolean {
    const h = w.hero;
    const sp = this.dangers(w);
    if (!sp.length || !this.inDanger(sp, h.x)) return false;
    let best = h.x;
    let bd = 1e9;
    for (let k = 0.2; k <= 4.5; k += 0.1) {
      for (const d of [1, -1]) {
        const x = h.x + d * k;
        if (this.inDanger(sp, x) || !this.standable(w, x)) continue;
        if (k < bd) {
          bd = k;
          best = x;
        }
      }
      if (bd < 1e9) break;
    }
    if (bd >= 1e9) return false;
    this.go(w, inp, best, 0.1, false);
    return true;
  }

  private archNear(w: World): boolean {
    const h = w.hero;
    for (const r of (w.l2 as L2State).road) {
      if (!r.active || r.kind !== 'arch') continue;
      const x0 = r.x - r.w / 2;
      const x1 = r.x + r.w / 2;
      if (r.warn > 0 && r.warn < 1.25) return true;
      if (h.x > x0 - 1.2 && h.x < x1 + 0.4) return true;
    }
    return false;
  }

  private mortars(w: World): Enemy[] {
    return w.enemies.filter((e) => alive(e) && e.ek === 'mortar');
  }

  private bootAt(w: World, inp: InputFrame, x: number): boolean {
    const h = w.hero;
    const d = Math.sign(x - h.x) || 1;
    this.steer(inp, d);
    if (h.grounded && this.bootCd === 0 && h.face === d) {
      inp.rollPressed = true;
      this.bootCd = 45;
      return true;
    }
    return false;
  }

  private quarry(w: World, inp: InputFrame): void {
    const h = w.hero;
    if (this.dodge(w, inp)) return;
    for (const e of this.mortars(w)) {
      const dx = e.x - h.x;
      if (Math.abs(h.y - e.y) < 0.4 && Math.abs(dx) < 1.9 && Math.abs(dx) > 0.3) {
        this.bootAt(w, inp, e.x);
        return;
      }
    }
    const pb = w.enemies.find((e) => alive(e) && e.ek === 'pillbox');
    if (pb && h.x < pb.x + 2.2 && h.x > pb.x - 9.5) {
      this.pillbox(w, inp, pb);
      return;
    }
    const boulder = w.hazards.find((z) => z.active && z.kind === 'boulder' && (z.state === 'idle' || z.state === 'warn'));
    if (boulder && h.x < boulder.x && h.x > boulder.x - 4 && h.y > 5) {
      if (boulder.state === 'idle' && h.x < 33.75) this.go(w, inp, 33.8, 0.08, false);
      else this.steer(inp, 0);
      return;
    }
    const log = w.hazards.find((z) => z.active && z.kind === 'log_swing');
    if (log && log.state !== 'hang' && h.x > 50 && h.x < 58) {
      if (log.state === 'set') this.go(w, inp, 55.6, 0.1);
      else this.steer(inp, h.x > 55.8 ? -1 : 0);
      return;
    }
    const j = w.vehicles.find((v) => v.active && v.kind === 'jeep');
    if (j && j.owner === 'enemy' && j.gunner > 0 && h.x > j.x - 6) {
      if (h.x < j.x - 4.2) this.go(w, inp, j.x - 4.0, 0.15);
      else this.steer(inp, 0);
      this.waitT++;
      if (this.waitT > 240 && h.grounded && this.jumpHold === 0) {
        this.waitT = 0;
        this.press(inp);
        inp.mx = 1;
      }
      return;
    }
    this.go(w, inp, j ? j.x - 1.05 : 72);
  }

  private pillbox(w: World, inp: InputFrame, pb: Enemy): void {
    const h = w.hero;
    const front = h.x < pb.x - 1.6;
    if (!h.grounded) {
      const dx = pb.x - h.x;
      this.steer(inp, Math.abs(dx) > 0.5 ? Math.sign(dx) : 0);
      return;
    }
    if (h.y > pb.y + 1.2) {
      this.press(inp, 10);
      return;
    }
    const firing = pb.state === 'aim' && pb.stunT <= 0;
    if (front && firing && h.x > pb.x - 9.5) {
      this.steer(inp, 0);
      inp.down = true;
      return;
    }
    const spot = pb.x - 3.2;
    if (front && h.x < spot - 0.15) {
      this.go(w, inp, spot, 0.12, false);
      return;
    }
    if (front && pb.cd < 0.45 && pb.stunT <= 0 && pb.state !== 'aim') {
      this.steer(inp, 0);
      inp.down = true;
      return;
    }
    this.steer(inp, 1);
    this.press(inp);
  }

  private stranded(w: World, inp: InputFrame): void {
    const h = w.hero;
    if (this.dodge(w, inp)) return;
    const l2 = w.l2 as L2State;
    const j = heroJeep(w);
    if (j && l2.fresh === -2 && j.owner === 'none' && j.x - 1.05 > h.x + 0.5) {
      this.go(w, inp, j.x - 1.05, 0.3, false);
      return;
    }
    this.steer(inp, 0);
  }

  private caught(w: World, inp: InputFrame): void {
    const h = w.hero;
    const t1 = (w.l2 as L2State).trucks[0];
    const cab = t1.x + 2.4;
    this.steer(inp, h.x < cab - 0.4 ? 1 : 0);
  }

  private drive(w: World, inp: InputFrame): void {
    const l2 = w.l2 as L2State;
    const v = heroJeep(w);
    if (!v) return;
    const c = w.cam;
    const vx = Math.max(1, v.vx);
    let want = c.x + c.w * (c.portrait ? 0.42 : 0.3);
    let urgent = false;
    let hop = false;
    let nitro = false;
    let fast = false;
    for (const r of l2.road) {
      if (!r.active) continue;
      const D = r.x - v.x;
      if (r.kind === 'rock' && r.state === 'whole') {
        if (D < -2.5 || D > 9) continue;
        fast = true;
        const lo = 1.9 + 0.08 * vx;
        const hi = 0.62 * vx - 2.0;
        const mid = lo + Math.max(0, hi - lo) * 0.4;
        if (D >= lo - 0.05 && D <= mid) hop = true;
      } else if (r.kind === 'crack' && !r.hit) {
        const enter = ROAD.crack[0] + 0.15 - 1.3;
        const d = enter - v.x;
        if (d > -1 && d < 10) fast = true;
        if (d >= 0 && d <= 0.1 * vx) hop = true;
      } else if (r.kind === 'boulder' && r.state === 'whole') {
        const gap = r.x - r.r - (v.x + 1.9);
        if (gap > 0 && gap < 6.5) nitro = true;
      } else if (r.kind === 'barricade' && r.state === 'whole') {
        const gap = r.x - r.w / 2 - (v.x + 1.9);
        if (gap > 0 && gap < 7.5) nitro = true;
        if (gap > -1 && gap < 12) fast = true;
      }
    }
    for (const b of l2.bikers) {
      if (!b.active || b.state !== 'swerve') continue;
      if (Math.abs(b.x - v.x) < 4.2 && b.t > 0.3) hop = true;
    }
    const sp: Span[] = [];
    for (const s of w.eshots) {
      if (!s.active || (s.kind as string) !== 'mortar' || s.landed || s.hp > 0) continue;
      sp.push({ x0: s.tx - s.radius - 2.3, x1: s.tx + s.radius + 2.3, t: s.fuse });
    }
    for (const r of l2.road) {
      if (!r.active || r.kind !== 'rockfall' || r.state !== 'whole' || r.t < 0) continue;
      const g = ROAD.rockfallG;
      const fall = r.warn > 0 ? Math.sqrt((2 * r.y) / g) : (r.vy + Math.sqrt(r.vy * r.vy + 2 * g * Math.max(0, r.y))) / g;
      sp.push({ x0: r.x - r.w / 2 - 2.0, x1: r.x + r.w / 2 + 2.0, t: r.warn + fall });
    }
    for (const s of sp) {
      const at = v.x + (l2.frameV + v.steer * 4) * Math.max(0, s.t);
      if (at > s.x0 && at < s.x1) {
        urgent = true;
        const tx = s.x0 - 0.6 - l2.frameV * s.t;
        const ty = s.x1 + 0.6 - l2.frameV * s.t;
        const lo = c.x + 2.6;
        const hi = c.x + c.w - 3.6;
        want = tx >= lo ? tx : ty <= hi ? ty : Math.abs(tx - v.x) < Math.abs(ty - v.x) ? tx : ty;
      }
    }
    const crew = w.enemies.find((e) => alive(e) && e.ek === 'mortar' && e.y > 1);
    if (crew && !hop && this.hopCd === 0 && v.y <= 0.001 && Math.abs(crew.x - v.x) < 9 && !fast) {
      hop = true;
      this.hopCd = 70;
    }
    const sniper = w.enemies.find((e) => alive(e) && e.ek === 'sniper' && e.x > v.x - 1 && e.x < v.x + 10);
    if (sniper) {
      inp.up = true;
      if (!fast && this.hopCd === 0 && v.y <= 0.001) {
        hop = true;
        this.hopCd = 45;
      }
    }
    let d = 0;
    if (fast && !urgent) d = v.x < c.x + c.w * 0.55 ? 1 : 0;
    else if (want > v.x + 0.5) d = 1;
    else if (want < v.x - 0.5) d = -1;
    this.steer(inp, d);
    if (hop && v.y <= 0.001 && v.vy <= 0) inp.jumpPressed = true;
    if (nitro && v.ramCd <= 0) inp.rollPressed = true;
  }

  private convoy(w: World, inp: InputFrame): void {
    if (this.archNear(w)) {
      this.steer(inp, 0);
      inp.down = true;
      return;
    }
    if (this.dodge(w, inp)) return;
    this.go(w, inp, L2.bossX + 2.2, 0.2);
    if (inp.jumpPressed && this.archSoon(w, 0.9)) {
      inp.jumpPressed = false;
      inp.jump = false;
      this.jumpHold = 0;
      this.steer(inp, 0);
    }
  }

  private archSoon(w: World, t: number): boolean {
    const h = w.hero;
    for (const r of (w.l2 as L2State).road) {
      if (!r.active || r.kind !== 'arch') continue;
      const lead = (r.x - r.w / 2 - h.x) / Math.max(0.1, -r.vx);
      if (lead > -0.9 && lead < t) return true;
    }
    return false;
  }

  private boss(w: World, inp: InputFrame): void {
    const h = w.hero;
    const l2 = w.l2 as L2State;
    const v = l2.vulture;
    if (this.archNear(w)) {
      this.steer(inp, 0);
      inp.down = true;
      return;
    }
    if (v.state === 'sweepTele' || v.state === 'sweep') {
      const x0 = v.x + VULT.skidX[0] - 2.5;
      const x1 = v.x + VULT.skidX[1] + 2.5;
      if (h.x > x0 - 6 && h.x < x1 + 6) {
        if (h.grounded) {
          this.steer(inp, 0);
          inp.down = true;
          return;
        }
      }
    }
    if (v.state === 'rake' || v.state === 'rakeTele') {
      const r = v.rake;
      const ahead = (h.x - r.x) * r.dir;
      if (v.state === 'rake' && ahead > 0.55 && ahead < 1.35 && h.grounded) {
        this.press(inp);
        return;
      }
      if (h.grounded && ahead > -0.6 && ahead < 3.5) {
        this.steer(inp, 0);
        return;
      }
    }
    if (this.dodge(w, inp)) return;
    if (v.state === 'dazed') {
      const hx = v.x + VULT.door[0] + VULT.cmdHead[0];
      const sagged = v.t > 0.6;
      if (!h.grounded) {
        const dx = hx - h.x;
        this.steer(inp, Math.abs(dx) > 0.2 ? Math.sign(dx) : 0);
        return;
      }
      if (Math.abs(hx - h.x) > 0.25) {
        this.go(w, inp, hx, 0.2, true);
        return;
      }
      if (sagged && !v.cmdSpent) this.press(inp);
      this.steer(inp, 0);
      return;
    }
    for (const s of w.eshots) {
      if (!s.active || (s.kind as string) !== 'vbomb' || !s.landed) continue;
      if (Math.abs(s.y - h.y) > 1.0 || s.fuse < 0.25) continue;
      const dx = s.x - h.x;
      if (Math.abs(dx) < 1.4 && Math.abs(dx) > 0.25) {
        if (this.bootAt(w, inp, s.x)) return;
        return;
      }
      if (Math.abs(dx) < 6) {
        const spot = s.x - Math.sign(dx) * 1.0;
        if (this.standable(w, spot)) {
          this.go(w, inp, spot, 0.15, true);
          return;
        }
      }
    }
    const home = this.home(w);
    this.go(w, inp, home, 0.4, true);
  }

  private home(w: World): number {
    const v = (w.l2 as L2State).vulture;
    if (v.state === 'rope') return w.hero.x;
    return 471.0;
  }
}

interface Result {
  ok: boolean;
  msg: string;
  ticks: number;
  time: number;
  deaths: number;
  hits: number;
  roadFalls: number;
  wrecks: number;
  hops: Map<string, number>;
  slides: number;
  dives: number;
  jeepHops: number;
  nitros: number;
  rams: number;
  duds: number;
  cmdr: number;
  archHits: number;
  acts: Map<string, number>;
  hurtBy: Map<string, number>;
  deathsAt: string[];
  score: number;
  hash: string;
}

function bump(m: Map<string, number>, k: string, n = 1): void {
  m.set(k, (m.get(k) ?? 0) + n);
}

function hashOf(w: World): string {
  const h = w.hero;
  const l2 = w.l2 as L2State;
  return [w.ticks, h.x.toFixed(6), h.y.toFixed(6), h.hp, w.score, l2.phase, l2.vulture.hp.toFixed(4), w.hitsTaken, w.rng.next().toFixed(8)].join('|');
}

export function play(f: Framing, seed: number, rec?: number[][], replay?: number[][]): Result {
  const w = new World(LEVEL2, seed);
  w.setView(f.w, f.top, f.portrait);
  w.snapCamera();
  const inp = emptyInput();
  const bot = new Bot();
  const maxTicks = Math.round((14 * 60) / DT);
  const r: Result = {
    ok: false,
    msg: '',
    ticks: 0,
    time: 0,
    deaths: 0,
    hits: 0,
    roadFalls: 0,
    wrecks: 0,
    hops: new Map(),
    slides: 0,
    dives: 0,
    jeepHops: 0,
    nitros: 0,
    rams: 0,
    duds: 0,
    cmdr: 0,
    archHits: 0,
    acts: new Map(),
    hurtBy: new Map(),
    deathsAt: [],
    score: 0,
    hash: '',
  };
  let best = w.hero.x;
  let lastProgress = 0;
  let vHp = 999;
  let phase = '';
  for (let t = 0; t < maxTicks; t++) {
    if (replay) {
      const q = replay[t];
      if (!q) break;
      inp.mx = q[0];
      inp.up = (q[1] & 1) !== 0;
      inp.down = (q[1] & 2) !== 0;
      inp.jump = (q[1] & 4) !== 0;
      inp.jumpPressed = (q[1] & 8) !== 0;
      inp.rollPressed = (q[1] & 16) !== 0;
      inp.grenadePressed = (q[1] & 32) !== 0;
      inp.fire = (q[1] & 64) !== 0;
      inp.auto = (q[1] & 128) !== 0;
    } else bot.think(w, inp);
    rec?.push([inp.mx, (inp.up ? 1 : 0) | (inp.down ? 2 : 0) | (inp.jump ? 4 : 0) | (inp.jumpPressed ? 8 : 0) | (inp.rollPressed ? 16 : 0) | (inp.grenadePressed ? 32 : 0) | (inp.fire ? 64 : 0) | (inp.auto ? 128 : 0)]);
    w.step(inp);
    const h = w.hero;
    for (let i = 0; i < w.events.n; i++) {
      const ev = w.events.items[i];
      switch (ev.type) {
        case 'hop':
          bump(r.hops, ev.s || '?');
          if (ev.s === 'commander') r.cmdr++;
          break;
        case 'boot':
          if (ev.a === 0) r.slides++;
          else r.dives++;
          break;
        case 'punt':
          if (ev.s === 'vbomb' || ev.s === 'mortar') r.duds++;
          break;
        case 'herodown':
          r.deathsAt.push(`${ev.x.toFixed(0)}`);
          break;
        case 'hurt':
          bump(r.hurtBy, ev.s || '?');
          break;
        case 'jeep_hop':
          r.jeepHops++;
          break;
        case 'nitro':
          r.nitros++;
          break;
        case 'road_fall':
          r.roadFalls++;
          break;
        case 'ride_wreck':
          r.wrecks++;
          break;
        case 'arch_hit':
          r.archHits++;
          break;
        case 'mortar_fire':
          bump(r.acts, 'mortar');
          break;
        case 'pillbox_tele':
          bump(r.acts, 'pillbox');
          break;
        case 'bike_tele':
          bump(r.acts, 'biker');
          break;
        case 'vulture_rake':
          bump(r.acts, 'rake');
          break;
        case 'bay_open':
          bump(r.acts, 'bombs');
          break;
        case 'rope_drop':
          bump(r.acts, 'rope');
          break;
        case 'vulture_sweep':
          bump(r.acts, 'sweep');
          break;
        case 'vulture_dazed':
          bump(r.acts, 'dazed');
          break;
        case 'barricade_smash':
          bump(r.acts, ev.a ? 'barricade_ram' : 'barricade_hit');
          break;
        case 'rock_smash':
          bump(r.acts, ev.a ? 'ram' : 'rock_hit');
          break;
      }
    }
    w.events.clear();
    const bad = w.check();
    if (bad) {
      r.msg = `bad state: ${bad} at tick ${t}`;
      break;
    }
    const l2 = w.l2 as L2State;
    if (h.x > best + 0.5) {
      best = h.x;
      lastProgress = t;
    }
    if (l2.vulture.hp < vHp - 0.5) {
      vHp = l2.vulture.hp;
      lastProgress = t;
    }
    if (l2.phase !== phase) {
      phase = l2.phase;
      lastProgress = t;
    }
    if (h.down) lastProgress = Math.max(lastProgress, t - 600);
    if (w.phase === 'done' || (replay && w.phase !== 'play' && w.phaseT > 3.3)) {
      r.ok = true;
      r.msg = 'finished';
      r.ticks = t + 1;
      break;
    }
    if (t - lastProgress > 75 / DT) {
      r.msg = `stuck at x ${h.x.toFixed(1)} y ${h.y.toFixed(1)} phase ${l2.phase} vulture ${l2.vulture.state} ${l2.vulture.hp.toFixed(0)}`;
      r.ticks = t + 1;
      break;
    }
    r.ticks = t + 1;
  }
  if (!r.ok && !r.msg) r.msg = `timeout at x ${w.hero.x.toFixed(1)} phase ${(w.l2 as L2State).phase}`;
  r.time = r.ticks * DT;
  r.deaths = r.deathsAt.length;
  r.hits = w.hitsTaken;
  r.score = w.score;
  r.hash = hashOf(w);
  return r;
}

function line(f: Framing, seed: number, r: Result): string {
  const hops = [...r.hops].map(([k, n]) => `${k} ${n}`).join(', ') || '-';
  const acts = [...r.acts].map(([k, n]) => `${k} ${n}`).join(', ') || '-';
  const hurt = [...r.hurtBy].map(([k, n]) => `${k} ${n}`).join(', ') || '-';
  return [
    `${r.ok ? 'PASS' : 'FAIL'} ${f.name.padEnd(15)} seed ${String(seed).padEnd(5)} ${r.msg}  time ${r.time.toFixed(0)} s  deaths ${r.deaths}${r.deathsAt.length ? ` (${r.deathsAt.join(' ')})` : ''}  hits ${r.hits}  score ${r.score}`,
    `       hops ${hops}; slides ${r.slides} dives ${r.dives}; jeep hops ${r.jeepHops} nitros ${r.nitros}; duds booted ${r.duds}; commander ${r.cmdr}; road falls ${r.roadFalls}; arch hits ${r.archHits}; wrecks ${r.wrecks}`,
    `       acted: ${acts}`,
    `       hurt by: ${hurt}`,
  ].join('\n');
}

function opt(args: string[], k: string, d: string): string {
  const i = args.indexOf(k);
  return i >= 0 && i + 1 < args.length ? args[i + 1] : d;
}

function framingOf(args: string[]): Framing | null {
  if (!args.includes('--view')) return null;
  const [vw, vt, vp] = opt(args, '--view', '14.7,6.6,0').split(',');
  return { name: 'view', w: Number(vw), top: Number(vt), portrait: vp === '1' || vp === 'true' || vp === 'portrait' };
}

function main(): void {
  const args = process.argv.slice(2);
  if (args.includes('--replay')) {
    const data = JSON.parse(readFileSync(opt(args, '--replay', 'replay.json'), 'utf8')) as { seed: number; view: { w: number; top: number; portrait: boolean }; ticks: number[][] };
    const f: Framing = { name: 'replay', ...data.view };
    const r = play(f, data.seed, undefined, data.ticks);
    console.log(line(f, data.seed, r));
    console.log(`hash ${r.hash}`);
    process.exit(r.ok ? 0 : 1);
  }
  const one = framingOf(args);
  if (args.includes('--record')) {
    const f = one ?? FRAMINGS[2];
    const seed = Number(opt(args, '--seed', '7'));
    const ticks: number[][] = [];
    const r = play(f, seed, ticks);
    writeFileSync(opt(args, '--record', 'replay.json'), JSON.stringify({ level: 2, seed, view: { w: f.w, top: f.top, portrait: f.portrait }, ticks }));
    console.log(line(f, seed, r));
    console.log(`hash ${r.hash}`);
    process.exit(r.ok ? 0 : 1);
  }
  const named = args.includes('--framing') ? FRAMINGS.filter((f) => f.name === opt(args, '--framing', '')) : FRAMINGS;
  const framings = one ? [one] : named;
  const seeds = args.includes('--seed') ? [Number(opt(args, '--seed', '7'))] : SEEDS;
  let fails = 0;
  let total = 0;
  for (const f of framings) {
    for (const seed of seeds) {
      const r = play(f, seed);
      total++;
      if (!r.ok) fails++;
      console.log(line(f, seed, r));
    }
  }
  if (!args.includes('--no-det')) {
    const f = framings[0];
    const seed = seeds[0];
    const ticks: number[][] = [];
    const a = play(f, seed, ticks);
    const b = play(f, seed, undefined, ticks);
    const same = a.hash === b.hash;
    console.log(`determinism (${f.name}, seed ${seed}): ${same ? 'replay matches' : `MISMATCH ${a.hash} vs ${b.hash}`}`);
    if (!same) fails++;
  }
  console.log(fails ? `\nsim:l2 FAILED: ${fails} of ${total} run(s)` : `\nsim:l2 passed: ${total} run(s)`);
  if (fails) process.exit(1);
}

main();
