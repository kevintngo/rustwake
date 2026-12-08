import { World } from '../../src/sim/world';
import { gateBlocks, type DriftLane } from '../../src/sim/hazards';
import { LEVEL1 } from '../../src/data/level1';
import { AMMO, BAZOOKA, BOMBLET, BOSS, DT, FLAMER, GEO, HAZ, HERO, HOP, NEST, SNIPER } from '../../src/data/defs';
import { alive } from '../../src/sim/enemies';
import { bowX, gunnerHead, jeepBody, mountAt } from '../../src/sim/vehicles';
import { KIT } from '../../src/sim/kitAtlas';
import { CROUCH_H } from '../../src/sim/heroAtlas';
import { commanderTarget } from '../../src/sim/boss';
import { emptyInput, type Enemy, type InputFrame } from '../../src/sim/types';
import { explode } from '../../src/sim/shots';
import { flightIn, Predictor, type FlightIn, type Landing } from './predict';
import { buildGraph, reachability, type Graph } from './reach';
import { SpecialTracker, specialsTable, type SpecialRun } from './specials';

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
const SEEDS = [7, 1234, 4242];
export const WIDE_SEEDS = [7, 1234, 4242, 99, 2024, 31337, 555, 8080, 777];

const HW = HERO.w / 2;

const HOPPABLE = new Set(['rifleman', 'grenadier', 'shield', 'rusher', 'para', 'bazooka', 'sniper', 'flamer', 'heavy']);

function segHitsBox(x0: number, y0: number, x1: number, y1: number, bx0: number, by0: number, bx1: number, by1: number): boolean {
  let t0 = 0;
  let t1 = 1;
  const dx = x1 - x0;
  const dy = y1 - y0;
  const clip = (p: number, q: number): boolean => {
    if (Math.abs(p) < 1e-9) return q >= 0;
    const r = q / p;
    if (p < 0) {
      if (r > t1) return false;
      if (r > t0) t0 = r;
    } else {
      if (r < t0) return false;
      if (r < t1) t1 = r;
    }
    return true;
  };
  return clip(-dx, x0 - bx0) && clip(dx, bx1 - x0) && clip(-dy, y0 - by0) && clip(dy, by1 - y0) && t0 <= t1;
}

let GRAPH: Graph | null = null;
export function graph(): Graph {
  if (!GRAPH) GRAPH = buildGraph(LEVEL1, false);
  return GRAPH;
}

interface Node {
  on?: string;
  x?: number;
  tol?: number;
  any?: boolean;
  lo?: number;
  hi?: number;
  hop?: number;
  via?: Node[];
}

interface Variant {
  name: string;
  highRiver: boolean;
  ledge: boolean;
  towers: boolean;
}

function route(v: Variant): Node[] {
  const r: Node[] = [];
  r.push({ on: 'ground', x: 11.2 });
  r.push({ on: 'a_bough', x: 15.5 });
  r.push({ on: 'a_bough', x: 19.6 });
  r.push({ on: 'a_walkway', x: 28, via: [{ on: 'ground', x: 25.5 }] });
  r.push({ on: 'a_fungus1', x: 31.5 });
  r.push({ on: 'a_fungus2', x: 35.6 });
  r.push({ on: 'a_log', x: 42.4 });
  r.push({ on: 'a_lookout', x: 48.3 });
  r.push({ on: 'ground', x: 49.2, lo: 48.0, hi: 49.4 });
  r.push({ on: 'ground', x: 58.2, lo: 57.4, hi: 60 });
  r.push({ on: 'ground', x: 64.5, lo: 60.5, hi: 66 });
  if (v.highRiver) {
    r.push({ on: 'b_high1', x: 69.8 });
    r.push({ on: 'b_high2', x: 75.6 });
    r.push({ hop: 78.9 });
    r.push({ hop: 81.6 });
    r.push({ hop: 84.2 });
    r.push({ on: 'b_high3', x: 85.8 });
  } else {
    r.push({ on: 'b_stub', x: 69.5 });
    r.push({ on: 'b_raft1', any: true });
    r.push({ on: 'b_pier1', x: 75.8 });
    r.push({ on: 'b_raft2', any: true });
    r.push({ on: 'b_dock', x: 86.2 });
  }
  r.push({ on: 'boat', x: 89.8 });
  r.push({ on: 'ground', x: 133.5, lo: 130.5, hi: 134.5 });
  r.push({ on: 'ground', x: 149 });
  r.push({ on: 'ground', x: 151.1, lo: 150.6, hi: 151.4 });
  r.push({ on: 'c_wall_low', x: 155.3 });
  r.push({ on: 'c_step', x: 157.8 });
  r.push({ on: 'c_stair', x: 160.4 });
  r.push({ on: 'c_scaffold', x: 165.2, lo: 164.9, hi: 165.45 });
  r.push({ on: 'c_gantry', x: 166.6, lo: 165.9, hi: 167.6 });
  r.push({ on: 'c_gantry', x: 162.6, lo: 160.5, hi: 165.4, via: [{ on: 'c_scaffold', x: 165.1, lo: 164.7, hi: 165.3 }] });
  if (v.ledge) {
    r.push({ on: 'c_ledge', x: 159.6 });
    r.push({ on: 'c_gantry', x: 162.4, lo: 160.3, hi: 163.2 });
  }
  r.push({ on: 'c_gantry', x: 168.1, lo: 166.2, hi: 168.2 });
  r.push({ on: 'c_down1', x: 171.6 });
  r.push({ on: 'c_down2', x: 176.5 });
  r.push({ on: 'ground', x: 183 });
  r.push({ on: 'ground', x: 192 });
  r.push({ on: 'ground', x: 199.4, lo: 197, hi: 199.8 });
  r.push({ on: 'ground', x: 205.6, lo: 202.6, hi: 206.4 });
  r.push({ on: 'ground', x: 212.8, lo: 212.0, hi: 213.4 });
  r.push({ on: 'd_terrace1', x: 217.6 });
  if (v.towers) {
    r.push({ on: 'd_tower1', x: 216.4 });
    r.push({ on: 'd_terrace1', x: 218.2, lo: 217.8, hi: 221 });
  }
  r.push({ on: 'd_terrace1', x: 225.3, lo: 224.9, hi: 225.9 });
  r.push({ on: 'd_terrace2', x: 230.6 });
  if (v.towers) {
    r.push({ on: 'd_tower2', x: 229.4 });
  }
  r.push({ on: 'd_mast', x: 236.6, via: [{ on: 'd_terrace2', x: 230.6, lo: 230.2, hi: 231 }] });
  r.push({ on: 'd_terrace3', x: 238.8, lo: 238.3, hi: 239.1 });
  r.push({ on: 'd_terrace3', x: 243.3, lo: 242, hi: 243.9 });
  r.push({ on: 'ground', x: 248, lo: 247.2, hi: 250 });
  r.push({ on: 'ground', x: 256 });
  r.push({ on: 'ground', x: 262 });
  return r;
}

export const VARIANTS: Variant[] = [
  { name: 'low', highRiver: false, ledge: false, towers: false },
  { name: 'high+ledge', highRiver: true, ledge: true, towers: true },
  { name: 'high', highRiver: true, ledge: false, towers: true },
];

interface Goal {
  pad: number;
  st: number;
  surf: number;
  x: number;
  lo: number;
  hi: number;
  any: boolean;
  tol: number;
  y: number;
}

function newGoal(): Goal {
  return { pad: -1, st: -1, surf: -1, x: 0, lo: 0, hi: 0, any: false, tol: 0.45, y: 0 };
}

interface Plan {
  mx: number;
  mx2: number;
  switchAt: number;
  jump: boolean;
  jumpAt: number;
  hold: number;
  drop: boolean;
  dive: boolean;
  t0: number;
  air: boolean;
  expect: number;
  quiet: boolean;
  free: boolean;
  fixed?: boolean;
}

export interface BotOpts {
  variant: Variant;
  bulletsOnly: boolean;
}

export class Bot {
  private readonly pred: Predictor;
  private readonly route: Node[];
  private ni = 0;
  private stack: Node[] = [];
  private plan: Plan | null = null;
  private tick = 0;
  private readonly fin: FlightIn = flightIn();
  private readonly goal: Goal = newGoal();
  private nodeT = 0;
  private stillT = 0;
  private stillX = 0;
  private waitT = 0;
  private stopT = 0;
  private ignoreT = 0;
  private lastX = 0;
  private lastY = 0;
  private hopTryAt = -99;
  private diveAt = -99;
  private stompTries = 0;
  private stompWindow = -1;
  private lastOn = -1;
  private hopTarget = -1;
  private died = false;
  private deathsSeen = 0;
  private wetSeen = 0;
  why = '';
  private crouchT = 0;
  private backT = 0;
  private backDir = 1;
  skips = 0;
  hopTries = 0;
  readonly log: string[] = [];

  constructor(
    w: World,
    private readonly opts: BotOpts,
  ) {
    this.pred = new Predictor(w.level);
    this.route = route(opts.variant);
    this.deathsSeen = w.deaths;
    this.wetSeen = w.waterFalls;
    this.lastX = w.hero.x;
    this.lastY = w.hero.y;
    if (w.hero.x > w.level.start + 1) this.resync(w, true);
  }

  startHere(w: World): void {
    this.resync(w, true);
  }

  where(): string {
    const n = this.stack.length ? this.stack[this.stack.length - 1] : this.route[this.ni];
    return `node ${this.ni}${this.stack.length ? '+via' : ''} ${n ? (n.hop !== undefined ? `hop@${n.hop}` : `${n.on}@${n.x ?? '*'}`) : 'end'} plan=${this.plan ? (this.plan.free ? 'free' : `mx${this.plan.mx}/${this.plan.mx2}@${this.plan.switchAt} j${this.plan.jump ? 1 : 0}@${this.plan.jumpAt} h${this.plan.hold}`) : 'no'} goal=${this.goal.pad}:${this.goal.x.toFixed(2)}`;
  }

  private geoIndex(w: World, id: string): number {
    return w.level.geo.findIndex((g) => g.id === id);
  }

  private deckSurf(w: World): number {
    for (let i = w.level.geo.length; i < w.phys.surfs.length; i++) {
      const s = w.phys.surfs[i];
      if (s.kind === 'oneway' && Math.abs(s.y - BOSS.deck.y) < 0.01) return i;
    }
    return -2;
  }

  private blocked(w: World, x: number, y: number): boolean {
    for (const s of w.phys.surfs) {
      if (!s.on || s.kind !== 'solid') continue;
      if (x + HW > s.x0 && x - HW < s.x1 && s.y0 < y + HERO.h - 0.05 && s.y > y + 0.06) return true;
    }
    return false;
  }

  private inWire(w: World, x: number, y: number): boolean {
    for (const z of w.hazards) {
      if (z.active && z.kind === 'wire' && z.state === 'whole' && x + HW > z.x && x - HW < z.x + z.w && Math.abs(y - z.y) < 0.3) return true;
    }
    return false;
  }

  private standable(w: World, x: number, y: number): boolean {
    if (Math.abs(w.phys.supportY(x, y + 0.05) - y) >= 0.06 || this.blocked(w, x, y) || this.inWire(w, x, y)) return false;
    const b = w.boss;
    if (b.state !== 'off' && b.state !== 'dead' && b.state !== 'dying' && y < 3 && x + HW > b.x - BOSS.len / 2 - 1.2 && x - HW < b.x + BOSS.len / 2) return false;
    return true;
  }

  private walkable(w: World, x0: number, y: number, x1: number): boolean {
    const d = x1 > x0 ? 0.2 : -0.2;
    let x = x0;
    for (let i = 0; i < 400; i++) {
      x += d;
      if ((d > 0 && x > x1) || (d < 0 && x < x1)) x = x1;
      if (!this.standable(w, x, y)) return false;
      if (x === x1) return true;
    }
    return true;
  }

  private safeDrop(w: World, x: number, y: number, dir: number): boolean {
    const [a, b] = this.span(w, x, y);
    const edge = dir > 0 ? b : a;
    if (Math.abs(edge - x) > 3) return false;
    const x2 = edge + dir * 0.7;
    if (this.blocked(w, edge + dir * 0.25, y)) return false;
    const sy = w.phys.supportY(x2, y + 0.05);
    return sy < y - 0.4 && sy > GEO.waterY + 0.05 && !w.phys.pit(x2) && !this.inWire(w, x2, sy);
  }

  private span(w: World, x: number, y: number): [number, number] {
    let a = x;
    let b = x;
    for (let i = 0; i < 75 && this.standable(w, a - 0.2, y); i++) a -= 0.2;
    for (let i = 0; i < 75 && this.standable(w, b + 0.2, y); i++) b += 0.2;
    return [a, b];
  }

  private safeHere(w: World): boolean {
    const h = w.hero;
    return h.grounded && w.phys.safe(h.on);
  }

  private limits(w: World): [number, number] {
    const lim = w.limits({ l: 0, r: 0 });
    return [Math.max(lim.l, w.cam.x) + 0.35, lim.r - 0.35];
  }

  private pads(w: World): void {
    const P = this.pred.pads;
    P.length = 0;
    for (let i = 0; i < w.enemies.length; i++) {
      const e = w.enemies[i];
      if (!alive(e) || e.state === 'fall') continue;
      let top: number;
      let hw: number;
      if (e.ek === 'para' && e.state === 'air') {
        top = e.y + HOP.canopyTop;
        hw = HOP.canopyHalfW;
      } else if (e.ek === 'nest') {
        top = e.y + NEST.h;
        hw = NEST.w / 2;
      } else {
        top = e.y + (e.state === 'stun' ? e.h * 0.8 : e.h);
        hw = e.w / 2;
      }
      P.push({ x: e.x, top, hw, id: i, used: false });
    }
    for (const p of w.props) {
      if (!p.active || p.dead || p.flying || p.kind === 'sandbags') continue;
      P.push({ x: p.x, top: p.y + p.h, hw: p.w / 2, id: -10, used: false, stays: true });
    }
    const c = commanderTarget(w);
    if (c) P.push({ x: c.x, top: c.y, hw: c.hw, id: -100, used: false });
    for (let i = 0; i < w.vehicles.length; i++) {
      const g = gunnerHead(w.vehicles[i]);
      if (g) P.push({ x: g.x, top: g.y, hw: g.hw, id: -200 - i, used: false });
    }
  }

  private homeBoat(w: World): number {
    const defs = w.level.vehicles ?? [];
    return w.vehicles.findIndex((v) => v.active && v.def >= 0 && defs[v.def]?.moor && v.state !== 'gone' && v.state !== 'wreck' && v.state !== 'sink');
  }

  private onFootRiver(w: World): boolean {
    const h = w.hero;
    if (h.ride || h.x < 86.6 || h.x > 129.5) return false;
    const n = this.stack.length ? this.stack[this.stack.length - 1] : this.route[this.ni];
    return !n || (n.on !== 'boat' && (n.x ?? 0) > 129);
  }

  private riverGoal(w: World): void {
    const g = this.goal;
    const h = w.hero;
    g.pad = -1;
    g.st = -1;
    g.surf = -3;
    g.any = true;
    g.x = 131;
    g.y = 0;
    g.lo = 129.6;
    g.hi = 134;
    let minX = h.x + 0.4;
    if (h.grounded) {
      const z = w.hazards.find((q) => q.active && q.kind === 'drift_log' && q.surf === h.on);
      if (z && (z.load > 0.7 || z.state === 'sink' || z.x + z.w > z.len - 1.5)) minX = h.x - 2;
      if (!z) {
        let lane: DriftLane | null = null;
        for (const l of w.driftLanes) if (l.x1 > h.x + 1 && l.x0 > h.x - 2.5 && (!lane || l.x0 < lane.x0)) lane = l;
        if (lane && !this.laneClear(w, h.x, lane)) minX = 1e9;
      }
    }
    this.riverMin = minX;
  }
  private riverMin = 0;

  private seekPickup(w: World): void {
    const h = w.hero;
    const top = this.stack[this.stack.length - 1];
    if (top && top === this.pickNode && (!this.pickRef?.active || Math.abs(this.pickRef.x - this.pickX) > 0.6)) {
      this.stack.pop();
      this.pickNode = null;
      this.nodeT = 0;
    }
    if (this.stack.length || !h.grounded) return;
    for (const p of w.pickups) {
      if (!p.active || !p.grounded || (p.kind !== 'mg' && p.kind !== 'shotgun' && p.kind !== 'launcher' && p.kind !== 'arc')) continue;
      if (p.kind === 'arc' && (h.ammo === 'launcher' || h.ammo === 'mg')) continue;
      if (Math.abs(p.x - h.x) > 7 || p.y > h.y + 2.4 || Math.abs(p.x - this.pickX) < 0.05) continue;
      let on: string;
      if (p.on < 0 || p.y < 0.05) on = 'ground';
      else if (p.on < LEVEL1.geo.length) on = LEVEL1.geo[p.on].id;
      else continue;
      this.pickX = p.x;
      this.pickRef = p;
      this.pickNode = { on, x: p.x, lo: p.x - 0.25, hi: p.x + 0.25, tol: 0.25 };
      this.stack.push(this.pickNode);
      this.nodeT = 0;
      this.plan = null;
      return;
    }
  }

  private popUp(w: World, inp: InputFrame): boolean {
    const h = w.hero;
    if (!h.grounded || h.hurtT > 0 || w.hazards.some((z) => z.active && z.kind === 'drift_log' && z.surf === h.on)) return false;
    if (w.enemies.some((o) => alive(o) && o.ek !== 'nest' && Math.abs(o.x - h.x) < 8)) return false;
    for (const e of w.enemies) {
      if (!alive(e) || e.ek !== 'nest') continue;
      const dx = e.x - h.x;
      if (dx < 1 || dx > 6 || e.y - h.y < 1.2 || !w.inView(e.x, 0)) continue;
      const tx = e.x + NEST.aimDx;
      const ty = e.y + NEST.aimY;
      if (w.phys.clear(h.x, h.y + 1, tx, ty) && !gateBlocks(w, h.x, h.y + 1, tx, ty)) continue;
      if (!(e.stunT > 0.5 || (e.state === 'idle' && e.cd > 0.75 && e.cd < NEST.cycle - NEST.windup - 0.35))) continue;
      if (w.eshots.some((q) => q.active && q.x > h.x - 0.6 && q.x - h.x < 6)) continue;
      inp.jumpPressed = true;
      inp.jump = true;
      inp.mx = 0;
      this.plan = null;
      this.popT = 0.7;
      this.why = 'pop';
      return true;
    }
    return false;
  }

  private laneClear(w: World, x: number, lane: DriftLane): boolean {
    const logs = w.hazards.filter((z) => z.active && z.kind === 'drift_log' && z.x + z.w > lane.x0 && z.x < lane.x1).sort((a, b) => a.x - b.x);
    if (!logs.length || logs[0].x - x > 4.5) return false;
    let reach = logs[0].x;
    for (const z of logs) {
      if (z.state !== 'float' || z.load > 0.2) return false;
      if (z.x - reach > 1.4) return false;
      reach = Math.max(reach, z.x + z.w);
    }
    return reach >= lane.x1 - 3.5;
  }

  private rideThink(w: World, inp: InputFrame): void {
    const h = w.hero;
    const v = w.vehicles.find((q) => q.id === h.ride);
    if (!v) return;
    const c = w.cam;
    inp.auto = true;
    const bow = bowX(v);
    let ahead = 1e9;
    let gate = false;
    for (const z of w.hazards) {
      if (!z.active) continue;
      let x0 = 1e9;
      if (z.kind === 'boom' && z.state === 'whole') x0 = z.x;
      else if (z.kind === 'gate' && z.state === 'whole') x0 = z.x - KIT.gate.w / 2;
      else if (z.kind === 'float_mine' && z.state === 'float' && z.dip < 0.2) x0 = z.x - KIT.floatMine.r;
      else continue;
      const d = x0 - bow;
      if (d > -0.5 && d < ahead) {
        ahead = d;
        gate = z.kind === 'gate';
      }
    }
    for (const o of w.vehicles) {
      if (o === v || !o.active || o.owner !== 'enemy' || o.state === 'sink' || o.state === 'gone' || o.state === 'wreck') continue;
      const d = o.x - KIT.boat.size[0] / 2 - bow;
      if (d > -0.5 && d < ahead) {
        ahead = d;
        gate = false;
      }
    }
    const want = c.x + c.w * (ahead < 4 ? 0.3 : 0.38);
    if (Math.abs(want - v.x) > 0.4) inp.mx = want > v.x ? 1 : -1;
    if (ahead < (gate ? 2.6 : 2.0)) {
      if (v.ramCd <= 0) inp.rollPressed = true;
      else if (ahead < 0.8) inp.mx = -1;
    }
    mountAt(v, this.mp);
    for (const e of w.enemies) {
      if (!alive(e)) continue;
      if (e.y > this.mp.y + 2.4 && Math.abs(e.x - this.mp.x) < 7) inp.up = true;
    }
  }
  private readonly mp = { x: 0, y: 0 };

  private fromHero(w: World): FlightIn {
    const h = w.hero;
    const f = this.fin;
    f.x = h.x;
    f.y = h.y;
    f.vx = h.vx;
    f.vy = h.vy;
    f.grounded = h.grounded;
    f.on = h.on;
    f.coyote = h.coyote;
    f.cut = h.cut;
    f.airBoot = h.airBoot && !h.diving;
    f.jumpAgo = h.jumpAgo;
    f.drop = false;
    f.dive = false;
    f.jumpAt = 0;
    const [lo, hi] = this.limits(w);
    f.lo = lo;
    f.hi = hi;
    return f;
  }

  private ok(w: World, g: Goal, o: Landing): boolean {
    if (g.pad !== -1) return o.pad === g.pad;
    if (!o.landed || o.water || this.inWire(w, o.x, o.y)) return false;
    if (g.surf === -3) {
      if (o.surf >= 0 && w.hazards.some((z) => z.active && z.kind === 'drift_log' && z.surf === o.surf && z.dip > 0.12)) return false;
      return o.x > this.riverMin && (o.surf !== w.hero.on || !w.hero.grounded);
    }
    if (g.st >= 0) {
      const s = graph().stretches[g.st];
      if (s.moving >= 0) return o.geo === s.moving;
      return Math.abs(o.y - s.y) < 0.06 && o.x >= s.x0 - 0.05 && o.x <= s.x1 + 0.05;
    }
    if (g.surf === -1) {
      if (Math.abs(o.y - g.y) > 0.05) return false;
      if (o.surf >= 0 && w.phys.surfs[o.surf].kind !== 'solid') return false;
    } else if (o.surf !== g.surf) return false;
    if (g.any) return true;
    return o.x >= g.lo && o.x <= g.hi && this.walkable(w, o.x, o.y, g.x);
  }

  private score(g: Goal, o: Landing): number {
    if (g.pad !== -1) return o.ticks * 0.01;
    if (g.surf === -3) return Math.max(0, g.x - o.x) + o.ticks * 0.004 + (o.y < GEO.waterY + 0.4 ? 0.6 : 0);
    return (g.any ? 0 : Math.abs(o.x - g.x)) + o.ticks * 0.004;
  }

  private setGoal(w: World, n: Node): boolean {
    const g = this.goal;
    g.pad = -1;
    g.st = -1;
    g.tol = n.tol ?? 0.45;
    g.any = !!n.any;
    if (n.hop !== undefined) {
      let best = -1;
      let bd = 2.6;
      for (let i = 0; i < w.enemies.length; i++) {
        const e = w.enemies[i];
        if (!alive(e) || e.state === 'fall') continue;
        const d = Math.abs(e.x - n.hop);
        if (d < bd) {
          bd = d;
          best = i;
        }
      }
      if (best < 0) return false;
      g.pad = best;
      g.x = w.enemies[best].x;
      return true;
    }
    if (n.on === 'boat') {
      const vi = this.homeBoat(w);
      if (vi < 0) return false;
      const v = w.vehicles[vi];
      const head = gunnerHead(v);
      if (head) {
        if (!this.opts.bulletsOnly && (w.hero.hp >= 2 || this.dockT > 5)) {
          g.pad = -200 - vi;
          g.x = head.x;
          return true;
        }
        const di = this.geoIndex(w, 'b_dock');
        g.surf = di;
        g.y = w.phys.surfs[di].y;
        g.x = 86.5;
        g.lo = 86.2;
        g.hi = 86.75;
        if (w.hero.grounded && w.hero.on === di) this.dockT += DT;
        return true;
      }
      if (v.owner === 'enemy') return false;
      const s = w.phys.surfs[v.surfs[0]];
      mountAt(v, this.mp);
      g.surf = v.surfs[0];
      g.y = s.y;
      g.x = this.mp.x;
      g.lo = s.x0 + 0.2;
      g.hi = s.x1 - 0.2;
      g.tol = 0.3;
      return true;
    }
    if (n.on === 'ground') {
      g.surf = -1;
      g.y = 0;
      g.x = n.x ?? 0;
      g.lo = n.lo ?? g.x - 4;
      g.hi = n.hi ?? g.x + 4;
      return true;
    }
    if (n.on === 'deck') {
      g.surf = this.deckSurf(w);
      if (g.surf < 0 || !w.phys.surfs[g.surf].on) return false;
      const s = w.phys.surfs[g.surf];
      g.y = s.y;
      g.x = n.x ?? s.x0 + 1.2;
      g.lo = n.lo ?? s.x0 + 0.3;
      g.hi = n.hi ?? s.x0 + 2.6;
      return true;
    }
    const gi = this.geoIndex(w, n.on ?? '');
    if (gi < 0) throw new Error(`route: no geo ${n.on}`);
    const s = w.phys.surfs[gi];
    g.surf = gi;
    g.y = s.y;
    g.x = n.x ?? (s.x0 + s.x1) / 2;
    g.lo = n.lo ?? s.x0 + 0.25;
    g.hi = n.hi ?? s.x1 - 0.25;
    return true;
  }

  private atGoal(w: World, g: Goal): boolean {
    const h = w.hero;
    if (g.pad !== -1 || !h.grounded) return false;
    if (g.surf === -1) {
      if (Math.abs(h.y - g.y) > 0.05) return false;
      if (h.on >= 0 && w.phys.surfs[h.on].kind !== 'solid') return false;
    } else if (h.on !== g.surf) return false;
    return g.any || Math.abs(h.x - g.x) <= g.tol;
  }

  private onGoalSurface(w: World, g: Goal): boolean {
    const h = w.hero;
    if (g.pad !== -1 || !h.grounded) return false;
    return Math.abs(h.y - g.y) < 0.06 && this.walkable(w, h.x, h.y, g.x);
  }

  private blank(): Plan {
    return { mx: 0, mx2: 0, switchAt: 1e9, jump: false, jumpAt: 0, hold: 0, drop: false, dive: false, t0: 0, air: false, expect: 0, quiet: false, free: false };
  }

  private search(w: World, g: Goal, dir: number): Plan | null {
    const h = w.hero;
    if (g.pad >= 0) {
      const n = this.stack.length ? this.stack[this.stack.length - 1] : this.route[this.ni];
      if (n?.x !== undefined && n.x < h.x + 1 && g.x > Math.max(h.x, n.x) + 2) return null;
    }
    let best: Plan | null = null;
    let bs = 1e9;
    const f = this.fromHero(w);
    const tryOne = (mx: number, mx2: number, sw: number, jump: boolean, jumpAt: number, hold: number, drop: boolean): void => {
      f.x = h.x;
      f.y = h.y;
      f.vx = h.vx;
      f.vy = h.vy;
      f.grounded = h.grounded;
      f.on = h.on;
      f.mx = mx;
      f.mx2 = mx2;
      f.switchAt = sw;
      f.jump = jump;
      f.jumpAt = jumpAt;
      f.hold = hold;
      f.drop = drop;
      f.dive = false;
      f.maxTicks = jump || drop ? 170 : 120;
      const o = this.pred.run(f, w.phys);
      if (!this.ok(w, g, o)) return;
      const s = this.score(g, o) + (mx === 0 && mx2 === 0 ? 0 : 0.001) + jumpAt * 0.01;
      if (s < bs) {
        bs = s;
        best = { ...this.blank(), mx, mx2, switchAt: sw, jump, jumpAt, hold, drop, t0: this.tick, expect: o.ticks };
      }
    };
    const dirs = dir === 0 ? [0, 1, -1] : [dir, 0, -dir];
    for (const mx of dirs) for (const hold of [1, 6, 11, 999]) tryOne(mx, mx, 1e9, true, 0, hold, false);
    for (const mx of dir === 0 ? [1, -1] : [dir, -dir]) {
      for (const hold of [6, 999]) for (const sw of [6, 12, 20, 30]) tryOne(mx, 0, sw, true, 0, hold, false);
      tryOne(mx, -mx, 22, true, 0, 999, false);
      for (const sw of [8, 14]) tryOne(0, mx, sw, true, 0, 999, false);
    }
    if (dir !== 0) {
      tryOne(dir, dir, 1e9, false, 0, 0, false);
      for (const at of [4, 8, 12, 16]) tryOne(dir, dir, 1e9, true, at, 999, false);
    }
    const onPlat = h.grounded && h.on >= 0 && w.phys.surfs[h.on].kind !== 'solid';
    if (onPlat) for (const mx of dirs) tryOne(mx, mx, 1e9, true, 0, 0, true);
    return best;
  }

  private steer(w: World, g: Goal): void {
    const h = w.hero;
    const p = this.plan;
    const f = this.fromHero(w);
    const k = p ? this.tick - p.t0 : 0;
    if (p && !p.free) {
      f.mx = p.mx;
      f.mx2 = p.mx2;
      f.switchAt = Math.max(0, p.switchAt - k);
      f.jump = false;
      f.hold = Math.max(0, p.jumpAt + p.hold - k);
      f.maxTicks = 170;
      const o = this.pred.run(f, w.phys);
      if (this.ok(w, g, o)) return;
    }
    let best: Plan | null = null;
    let bs = 1e9;
    for (const mx of [1, 0, -1]) {
      for (const hold of [999, 0]) {
        for (const sw of [1e9, 8, 16]) {
          if (sw < 1e9 && mx === 0) continue;
          f.x = h.x;
          f.y = h.y;
          f.vx = h.vx;
          f.vy = h.vy;
          f.grounded = false;
          f.mx = mx;
          f.mx2 = sw < 1e9 ? 0 : mx;
          f.switchAt = sw;
          f.jump = false;
          f.hold = hold;
          f.dive = false;
          f.maxTicks = 170;
          const o = this.pred.run(f, w.phys);
          if (!this.ok(w, g, o)) continue;
          const s = this.score(g, o);
          if (s < bs) {
            bs = s;
            best = { ...this.blank(), mx, mx2: f.mx2, switchAt: sw, hold, t0: this.tick, air: true, quiet: p?.quiet ?? false };
          }
        }
      }
    }
    if (best) this.plan = best;
    else if (p?.free) this.plan = null;
  }

  think(w: World, inp: InputFrame): void {
    this.thinkInner(w, inp);
    if (inp.auto && this.tankNear(w)) inp.auto = false;
  }

  private tankNear(w: World): boolean {
    const h = w.hero;
    for (const e of w.enemies) {
      if (alive(e) && e.ek === 'flamer' && e.tank && Math.abs(e.x - h.x) < FLAMER.blast + 0.75 && Math.abs(e.y - h.y) < 2.4) return true;
    }
    return false;
  }

  private thinkInner(w: World, inp: InputFrame): void {
    const h = w.hero;
    if (w.hitstop > 0 && w.phase === 'play') {
      inp.jumpPressed = false;
      inp.rollPressed = false;
      inp.grenadePressed = false;
      return;
    }
    this.tick++;
    this.why = '';
    if (h.grounded) this.lastOn = h.on;
    inp.jumpPressed = false;
    inp.rollPressed = false;
    inp.grenadePressed = false;
    inp.down = false;
    inp.up = false;
    inp.fire = false;
    inp.auto = true;
    inp.mx = 0;
    inp.jump = false;
    if (h.down || w.phase !== 'play') {
      this.plan = null;
      if (h.down) this.died = true;
      return;
    }
    if (this.ignoreT > 0) this.ignoreT -= DT;
    const died = w.deaths !== this.deathsSeen;
    const back = h.x < this.lastX - 1.5 && w.waterFalls === this.wetSeen;
    this.deathsSeen = w.deaths;
    this.wetSeen = w.waterFalls;
    if (died || back) this.died = true;
    if (died || back || Math.abs(h.x - this.lastX) > 1.5 || Math.abs(h.y - this.lastY) > 1.5) {
      this.plan = null;
      this.stack.length = 0;
      this.hopTarget = -1;
      this.resync(w, this.died);
      this.died = false;
    }
    this.lastX = h.x;
    this.lastY = h.y;
    if (h.hurtT > 0 && this.plan && !this.plan.air) this.plan = null;
    if (h.ride) {
      this.plan = null;
      this.rideThink(w, inp);
      return;
    }
    this.pads(w);

    const g = this.goal;
    let have = false;
    const b = w.boss;
    const arena = w.arena >= 0 ? w.level.arenas[w.arena] : null;
    this.lookDir = 0;
    if (arena?.boss || (b.state !== 'off' && b.state !== 'dead')) have = this.bossGoal(w);
    else if (arena) {
      g.pad = -1;
      g.st = -1;
      g.surf = -1;
      g.y = 0;
      g.any = false;
      g.tol = 0.45;
      g.x = arena.x0 + 0.32 * (arena.x1 - arena.x0);
      g.lo = arena.x0 + 1;
      g.hi = arena.x1 - 1;
      for (const e of w.enemies) {
        if (!alive(e)) continue;
        const dy = e.y - h.y;
        if (dy < 1.5 || Math.abs(e.x - g.x) > dy * 0.5) continue;
        const side = e.x < (arena.x0 + arena.x1) / 2 ? 1 : -1;
        g.x = Math.max(g.lo, Math.min(g.hi, e.x + side * dy * 0.9));
        break;
      }
      const c = w.cam;
      let near: Enemy | null = null;
      let seen = false;
      for (const e of w.enemies) {
        if (!alive(e)) continue;
        if (e.x + e.w / 2 > c.x && e.x - e.w / 2 < c.x + c.w) seen = true;
        else if (!near || Math.abs(e.x - h.x) < Math.abs(near.x - h.x)) near = e;
      }
      this.lookDir = !seen && near ? (near.x > h.x ? 1 : -1) : 0;
      have = true;
    }
    if (!have && this.hopTarget >= 0) {
      const e = w.enemies[this.hopTarget];
      if (alive(e) && this.plan && this.plan.quiet) {
        g.pad = this.hopTarget;
        g.st = -1;
        g.x = e.x;
        have = true;
      } else this.hopTarget = -1;
    }
    if (!have && this.onFootRiver(w)) {
      this.riverGoal(w);
      have = true;
    }
    if (!have && !this.stack.length && h.grounded && h.x > 64 && h.x < 84.4 && !h.ride) {
      const n = this.route[this.ni];
      if (n && n.on !== 'boat' && (n.x ?? 0) > 129) this.stack.push({ on: 'b_dock', x: 86.2 });
    }
    if (!have) this.seekPickup(w);
    while (!have) {
      const n = this.stack.length ? this.stack[this.stack.length - 1] : this.route[this.ni];
      if (!n) break;
      if (!this.setGoal(w, n)) {
        this.advance();
        continue;
      }
      if (n.on !== 'boat' && this.atGoal(w, g)) {
        this.advance();
        continue;
      }
      have = true;
    }
    if (!have) {
      g.pad = -1;
      g.st = -1;
      g.surf = -1;
      g.y = h.y;
      g.x = w.level.length;
      g.lo = g.x - 4;
      g.hi = g.x + 4;
    }
    this.nodeT += DT;
    if (Math.abs(h.x - this.stillX) > 0.3 || !h.grounded || this.plan || h.ride) {
      this.stillX = h.x;
      this.stillT = 0;
    } else if (g.x < h.x - 5 || !w.enemies.some((e) => alive(e) && w.inView(e.x, 0))) this.stillT += DT;
    const stuckNode = this.stack.length ? null : this.route[this.ni];
    if (this.stillT > 8 && stuckNode?.via && !this.viaTried.has(stuckNode)) {
      this.viaTried.add(stuckNode);
      this.stack.push(...[...stuckNode.via].reverse());
      this.stillT = 0;
      this.log.push(`took the way round to a route node at x=${h.x.toFixed(1)} y=${h.y.toFixed(1)} (goal x ${g.x.toFixed(1)})`);
    }
    if (this.stillT > 8 && w.arena < 0 && (this.stack.length || this.route[this.ni])) {
      this.log.push(`gave up a route node out of reach at x=${h.x.toFixed(1)} y=${h.y.toFixed(1)} (goal x ${g.x.toFixed(1)})`);
      this.stillT = 0;
      this.advance();
    }
    if (this.nodeT > 40 && w.arena < 0) {
      this.log.push(`skipped a route node at x=${h.x.toFixed(1)} y=${h.y.toFixed(1)} (goal x ${g.x.toFixed(1)})`);
      this.skips++;
      this.advance();
    }

    const dir = Math.abs(g.x - h.x) < 0.05 ? 0 : g.x > h.x ? 1 : -1;
    this.grenades(w, inp);
    if (this.popT > 0) {
      this.popT -= DT;
      inp.jump = true;
      if (!(h.grounded && this.popT < 0.55)) return;
      this.popT = 0;
    }

    if (this.plan) {
      const p = this.plan;
      if (!h.grounded) p.air = true;
      if (p.air && h.grounded && this.tick > p.t0) this.plan = null;
      else if (!p.air && this.tick - p.t0 > p.expect + 30) this.plan = null;
      else if (this.tick - p.t0 > p.expect + 3 / DT) this.plan = null;
      else if (!p.air && h.grounded && (this.obstacleLive(w) || this.bombNear(w))) this.plan = null;
      else if (!p.air && h.grounded && p.jump && this.tick - p.t0 > p.jumpAt + 3) this.plan = null;
      else {
        if (p.air && !h.grounded && (this.tick & 1) === 0 && !p.fixed) this.steer(w, g);
        if (!h.grounded && !p.fixed && this.maybeDive(w, inp, g)) return;
        this.follow(inp);
        if (this.plan?.quiet) inp.auto = false;
        return;
      }
    }
    if (!h.grounded) {
      if (this.maybeDive(w, inp, g)) return;
      this.steer(w, g);
      if (this.plan) this.follow(inp);
      else inp.mx = dir;
      return;
    }

    if (this.react(w, inp, g, dir)) return;

    if (g.surf === -3) {
      if (this.popUp(w, inp)) return;
      if (this.riverMin > 1e8) {
        if (h.on >= 0) {
          const s = w.phys.surfs[h.on];
          const tx = s.x1 - 0.45;
          if (Math.abs(tx - h.x) > 0.1) inp.mx = tx > h.x ? 1 : -1;
        }
        return;
      }
      if ((this.tick & 1) === 0) {
        const p = this.search(w, g, 1);
        if (p) {
          this.plan = p;
          this.follow(inp);
        }
      }
      return;
    }
    const threat = this.threatStop(w, dir);
    if (g.pad === -1 && this.onGoalSurface(w, g)) {
      this.waitT = 0;
      if (Math.abs(h.x - g.x) > 0.12 && !threat) inp.mx = dir;
      else if (w.arena >= 0 && this.lookDir !== 0 && h.face !== this.lookDir) inp.mx = this.lookDir;
      return;
    }
    if (threat) return;
    if ((this.tick & 1) === 0 || this.waitT > 0) {
      const p = this.search(w, g, dir);
      if (p) {
        this.plan = p;
        this.waitT = 0;
        this.follow(inp);
        return;
      }
    }
    if (this.obstacleStep(w, g, dir, inp)) return;
    if (this.graphStep(w, g, inp)) return;
    if (this.backT > 0) {
      this.backT -= DT;
      inp.mx = -this.backDir;
      return;
    }
    const [a, bb] = this.span(w, h.x, h.y);
    const wallR = this.blocked(w, bb + 0.2, h.y);
    const wallL = this.blocked(w, a - 0.2, h.y);
    const tx = Math.min(Math.max(g.x, a + (wallL ? 1.0 : 0.3)), bb - (wallR ? 1.0 : 0.3));
    if (Math.abs(tx - h.x) > 0.12) inp.mx = tx > h.x ? 1 : -1;
    else {
      this.waitT += DT;
      const on = h.on >= 0 ? w.phys.surfs[h.on] : null;
      if (on && on.geo < 0 && !on.heroOnly && this.waitT > 0.5 && dir !== 0 && !wallR && !wallL) {
        inp.mx = dir;
        return;
      }
      if (this.waitT > 1.2 && (this.tick % 150) === 0 && (wallR || wallL)) {
        this.backDir = g.x > h.x ? 1 : -1;
        this.backT = 0.3;
      }
      const n = this.stack.length ? this.stack[this.stack.length - 1] : this.route[this.ni];
      if (this.waitT > 3 && n?.via && !this.stack.length) {
        this.stack.push(...[...n.via].reverse());
        this.waitT = 0;
      }
    }
  }

  private obstacleStep(w: World, g: Goal, dir: number, inp: InputFrame): boolean {
    if (g.pad !== -1 || dir === 0) return false;
    const h = w.hero;
    const cands = this.obstacleSurfs;
    cands.length = 0;
    for (const z of w.hazards) if (z.active && z.surf >= 0) cands.push(z.surf);
    for (const v of w.vehicles) if (v.active && v.body >= 0) cands.push(v.body);
    for (const zs of cands) {
      const s = w.phys.surfs[zs];
      if (!s.on || s.kind !== 'solid' || s.y <= h.y + 0.3 || s.y > h.y + 2.4) continue;
      const gap = dir > 0 ? s.x0 - h.x : h.x - s.x1;
      if (gap < -0.2 || gap > 6 || (g.x - (s.x0 + s.x1) / 2) * dir < 0) continue;
      if (gap > 2.5) {
        if (!this.walkable(w, h.x, h.y, h.x + dir * (gap - 1.2))) continue;
        inp.mx = dir;
        return true;
      }
      const sg = this.sub;
      sg.pad = -1;
      sg.st = -1;
      sg.surf = zs;
      sg.y = s.y;
      sg.lo = s.x0 + 0.3;
      sg.hi = s.x1 - 0.3;
      sg.x = (sg.lo + sg.hi) / 2;
      sg.any = true;
      const p = this.search(w, sg, dir);
      if (p) {
        this.plan = p;
        this.follow(inp);
        return true;
      }
    }
    return false;
  }

  private readonly obstacleSurfs: number[] = [];
  private lookDir = 0;
  private readonly jb = { x0: 0, y0: 0, x1: 0, y1: 0 };
  private readonly sub: Goal = newGoal();
  private readonly limBox = { l: 0, r: 0 };
  private dockT = 0;
  private popT = 0;
  private pickX = -99;
  private pickRef: { active: boolean; x: number } | null = null;
  private pickNode: Node | null = null;
  private takeoffWait = 0;
  private takeoffPick = 0;
  private readonly badEdge = new Map<string, number>();
  private edgeKey = '';
  private edgeWait = 0;
  private tkX = 0;
  private readonly viaTried = new Set<Node>();

  private graphStep(w: World, g: Goal, inp: InputFrame): boolean {
    if (g.pad !== -1) return false;
    const G = graph();
    const h = w.hero;
    const geoOf = (surf: number): number => (surf >= 0 ? w.phys.surfs[surf].geo : -1);
    let cur = G.find(h.x, h.y, geoOf(h.on));
    if (cur < 0 && h.grounded && geoOf(h.on) < 0) cur = G.find(h.x, w.phys.staticSupportY(h.x, h.y - 0.05), -1);
    const dst = g.st >= 0 ? g.st : G.find(g.x, g.y, geoOf(g.surf));
    if (cur < 0 || dst < 0 || cur === dst) return false;
    const here0 = G.stretches[cur];
    const off0 = here0.moving >= 0 && h.on >= 0 ? w.phys.surfs[h.on].x0 : 0;
    const lim = w.limits(this.limBox);
    const open = (xs: number[]): boolean => xs.some((x) => x + off0 > lim.l + 0.35 && x + off0 < lim.r - 0.35);
    const prev = new Map<number, number>([[cur, -1]]);
    const q = [cur];
    while (q.length && !prev.has(dst)) {
      const a = q.shift()!;
      const outs = G.edges.get(a);
      if (!outs) continue;
      for (const [b, xs] of outs) {
        if (prev.has(b) || (a === cur && !open(xs)) || (this.badEdge.get(`${a}>${b}`) ?? -1) > this.tick) continue;
        prev.set(b, a);
        q.push(b);
      }
    }
    if (!prev.has(dst)) return false;
    let next = dst;
    while (prev.get(next) !== cur) next = prev.get(next)!;
    const s = G.stretches[next];
    const sg = this.sub;
    sg.pad = -1;
    sg.st = next;
    sg.surf = s.moving;
    sg.y = s.y;
    sg.x = (s.x0 + s.x1) / 2;
    sg.lo = s.x0;
    sg.hi = s.x1;
    sg.any = true;
    const p = this.search(w, sg, sg.x > h.x ? 1 : -1);
    if (p) {
      this.plan = p;
      this.takeoffWait = 0;
      this.follow(inp);
      return true;
    }
    const here = G.stretches[cur];
    const off = here.moving >= 0 && h.on >= 0 ? w.phys.surfs[h.on].x0 : 0;
    const all = G.edges.get(cur)!.get(next)!.map((x) => x + off).filter((x) => x > lim.l + 0.35 && x < lim.r - 0.35);
    const xs = all.filter((x) => this.walkable(w, h.x, h.y, x));
    if (!xs.length) {
      if (!all.length) return false;
      const t0 = all.reduce((a, b) => (Math.abs(b - h.x) < Math.abs(a - h.x) ? b : a));
      const d = t0 > h.x ? 1 : -1;
      let x = h.x;
      for (let i = 0; i < 100 && !this.blocked(w, x, h.y); i++) x += d * 0.2;
      for (let i = 0; i < 100 && this.blocked(w, x, h.y); i++) x += d * 0.2;
      sg.st = -1;
      sg.surf = -1;
      sg.any = false;
      sg.y = h.y;
      sg.lo = d > 0 ? x + 0.1 : Math.min(t0, x - 1.5);
      sg.hi = d > 0 ? Math.max(t0, x + 1.5) : x - 0.1;
      sg.x = (sg.lo + sg.hi) / 2;
      const p2 = this.search(w, sg, d);
      if (p2) {
        this.plan = p2;
        this.follow(inp);
        return true;
      }
      return false;
    }
    xs.sort((a, b) => Math.abs(a - h.x) - Math.abs(b - h.x));
    const key = `${cur}>${next}`;
    if (key !== this.edgeKey) {
      this.edgeKey = key;
      this.edgeWait = 0;
    }
    if (this.takeoffWait > 1.5) {
      this.takeoffPick++;
      this.takeoffWait = 0;
      this.edgeWait += 1.5;
      if (this.edgeWait > 1.5 * xs.length + 1) {
        this.badEdge.set(key, this.tick + 20 / DT);
        this.edgeWait = 0;
        this.log.push(`left out a graph step ${key} with no flight at x=${h.x.toFixed(1)} y=${h.y.toFixed(1)}`);
      }
    }
    const tx = xs[this.takeoffPick % xs.length];
    if (Math.abs(tx - h.x) > 0.15) {
      inp.mx = tx > h.x ? 1 : -1;
      if (Math.abs(h.x - this.tkX) < 0.01) this.takeoffWait += DT;
    } else this.takeoffWait += DT;
    this.tkX = h.x;
    return true;
  }

  private follow(inp: InputFrame): void {
    const p = this.plan;
    if (!p) return;
    const k = this.tick - p.t0;
    inp.mx = k < p.switchAt ? p.mx : p.mx2;
    inp.jumpPressed = p.jump && k === p.jumpAt;
    inp.jump = p.jump ? k >= p.jumpAt && k < p.jumpAt + p.hold : k < p.hold;
    if (p.drop && k === 0) {
      inp.down = true;
      inp.jumpPressed = true;
    }
    if (p.dive && k === 0) inp.rollPressed = true;
  }

  private advance(): void {
    if (this.stack.length) this.stack.pop();
    else this.ni++;
    this.nodeT = 0;
    this.waitT = 0;
  }

  private resync(w: World, died: boolean): void {
    const h = w.hero;
    if (died) {
      const j = this.route.findIndex((n) => n.x !== undefined && n.x >= h.x - 0.5);
      if (j >= 0) this.ni = j;
    }
    this.ni = Math.min(this.ni, this.route.length);
    const rest = this.route.slice(this.ni);
    if (h.x > 60 && h.x < 87 && rest.some((n) => n.hop !== undefined || n.on === 'b_high3')) {
      const low = route(VARIANTS[0]);
      const a = low.findIndex((n) => n.on === 'b_stub');
      const z = low.findIndex((n) => n.on === 'boat');
      let seg = low.slice(a, z);
      const k = seg.findIndex((n) => (n.x !== undefined && n.x > h.x - 0.5) || (n.any && n.on && this.geoIndex(w, n.on) >= 0 && w.level.geo[this.geoIndex(w, n.on)].x1 > h.x));
      seg = k >= 0 ? seg.slice(k) : [];
      const end = this.route.findIndex((n) => n.on === 'boat');
      this.route.splice(this.ni, end - this.ni, ...seg);
      this.log.push(`left the high river route at x=${h.x.toFixed(1)}`);
    }
    this.nodeT = 0;
    this.waitT = 0;
  }

  private threatStop(w: World, dir: number): boolean {
    const h = w.hero;
    if (this.ignoreT > 0 || !this.safeHere(w)) return false;
    const R = Math.min(7, w.cam.w * 0.55, AMMO[h.ammo].range - 0.6);
    let threat = false;
    for (const e of w.enemies) {
      if (!alive(e) || e.state === 'fall') continue;
      if (e.perch && e.state === 'air') continue;
      const dx = (e.x - h.x) * (dir || 1);
      if (dx < -3.5 || dx > R) continue;
      if (e.ek === 'flamer' && dx < 0) continue;
      if (Math.abs(e.y - h.y) > 4.5 || !w.inView(e.x, 0.3)) continue;
      if (!w.phys.clear(h.x, h.y + 1, e.x, e.y + 0.9)) continue;
      const ang = (Math.atan2(e.y + e.h * 0.6 - (h.y + 0.95), Math.max(0.3, Math.abs(e.x - h.x))) * 180) / Math.PI;
      if (ang < -14 || ang > 78) continue;
      threat = true;
    }
    const fw = dir || 1;
    for (const e of w.enemies) {
      if (!alive(e) || e.ek !== 'bazooka' || (h.x - e.x) * e.face <= 0) continue;
      const d = (e.x - h.x) * fw;
      if (d < BAZOOKA.near + 0.8 || d > 6.2 || Math.abs(e.y - h.y) > 2.5 || !w.inView(e.x, 0.5)) continue;
      if (e.state === 'aim') threat = true;
    }
    for (const s of w.eshots) {
      if (!s.active || s.kind !== 'rocket' || s.dud) continue;
      const d = (s.x - h.x) * fw;
      if (d > 0 && d < 7 && s.vx * fw < 0 && Math.abs(s.y - h.y - 0.9) < 1.3) threat = true;
    }
    for (const v of w.vehicles) {
      if (!v.active || v.kind !== 'jeep' || v.gunner === 0 || (v.state !== 'in' && v.state !== 'stop')) continue;
      jeepBody(v, this.jb);
      const d = fw > 0 ? this.jb.x0 - h.x : h.x - this.jb.x1;
      if (d > 0.8 && d < 6 && h.y < 1.0 && w.inView(v.x, 0)) threat = true;
    }
    if (threat) {
      this.stopT += DT;
      if (this.stopT > 7) {
        this.stopT = 0;
        this.ignoreT = 2.5;
      }
    } else this.stopT = Math.max(0, this.stopT - DT);
    return threat;
  }

  private grenades(w: World, inp: InputFrame): void {
    const h = w.hero;
    if (this.opts.bulletsOnly || h.grenades <= 0 || h.grenCd > 0 || !h.grounded || this.plan) return;
    const reachE = Math.min(HERO.throwEnemyMax, HERO.throwEnemyFrac * w.cam.w);
    let first: Enemy | null = null;
    for (const e of w.enemies) {
      if (!alive(e) || e.state === 'fall') continue;
      const dx = (e.x - h.x) * h.face;
      if (dx < 0.4 || dx > reachE || !w.inView(e.x, 0.3) || Math.abs(e.y - h.y) > 4.5) continue;
      if (!first || dx < (first.x - h.x) * h.face) first = e;
    }
    if (first && (first.ek === 'shield' || first.ek === 'nest')) {
      const dx = Math.abs(first.x - h.x);
      if (dx > 1.5 && dx < 6.5 && Math.abs(first.y - h.y) < 1.5 && w.inView(first.x, 0)) inp.grenadePressed = true;
    }
    const b = w.boss;
    if (b.state === 'raised' && h.grenades > 0 && b.x - BOSS.len / 2 - h.x < 5.5 && b.x - BOSS.len / 2 - h.x > 0.5) inp.grenadePressed = true;
  }

  private slideOk(w: World, dir: number): boolean {
    const h = w.hero;
    if (h.rollCd > 0 || !this.safeHere(w)) return false;
    for (let d = 0.2; d <= HERO.rollDist + 0.3; d += 0.2) {
      const x = h.x + dir * d;
      if (this.blocked(w, x, h.y)) return true;
      const sy = w.phys.supportY(x, h.y + 0.05);
      if (Math.abs(sy - h.y) > 0.06) return sy > -0.1 && !w.phys.pit(x) && d > 1.5;
    }
    return true;
  }

  private startSlide(inp: InputFrame, dir: number): boolean {
    inp.rollPressed = true;
    inp.mx = dir;
    return true;
  }

  private react(w: World, inp: InputFrame, g: Goal, dir: number): boolean {
    const h = w.hero;
    const safe = this.safeHere(w);
    const kick = !this.opts.bulletsOnly;
    if (this.castB(w, inp, kick, safe)) return true;
    for (const z of w.scrap) {
      if (!z.active) continue;
      const dx = z.x - h.x;
      if (z.attached) {
        if (dx > -0.5 && dx < 3.2 && h.y < 1 && h.x > w.lockX0 + 0.8) {
          inp.mx = -1;
          return true;
        }
        if (dx > -0.5 && dx < 1.9 && h.y < 1) return this.dodgeJump(w, inp, 0);
      } else if (dx > -0.5 && dx < 2.4 && h.y < 1) {
        this.why = 'wave';
        return this.dodgeJump(w, inp, 0);
      }
    }
    for (const s of w.eshots) {
      if (!s.active || s.kind === 'bullet') continue;
      if (s.kind === 'dud') {
        const dx = s.x - h.x;
        const front = w.boss.x - BOSS.len / 2;
        if (kick && dx > -0.2 && dx < 3.6 && Math.abs(s.y - h.y) < 0.6 && h.x + HERO.rollDist + 0.4 < front - 0.7 && this.slideOk(w, 1)) return this.startSlide(inp, 1);
        continue;
      }
      if (kick && s.kind === 'grenade' && s.landed && Math.abs(s.y - h.y) < 0.5) {
        const d = s.x - h.x;
        const sd = d >= 0 ? 1 : -1;
        if (Math.abs(d) < 1.5 && this.slideOk(w, sd)) return this.startSlide(inp, sd);
      }
    }
    for (const z of w.hazards) {
      if (!z.active) continue;
      if (z.kind === 'log_swing' && z.state === 'set' && kick) {
        const tx = w.level.hazards[z.def].trig ?? z.pivotX;
        const gy = w.phys.staticSupportY(tx, z.pivotY);
        const side = h.x < tx ? 1 : -1;
        let n = 0;
        for (const e of w.enemies) if (alive(e) && Math.abs(e.x - z.pivotX) < 3.5 && e.y < z.pivotY - z.len) n++;
        if (n && Math.abs(h.y - gy) < 0.3 && Math.abs(h.x - tx) < 3 && (g.x - h.x) * side > 0) {
          this.why = 'log trip';
          inp.mx = side;
          return true;
        }
      }
      if (z.kind === 'log_swing' && h.y < z.pivotY - z.len - 0.4) {
        const s = z.surf >= 0 ? w.phys.surfs[z.surf] : null;
        const live = z.state === 'creak' || z.state === 'swing' || (z.state === 'hang' && (!s || s.kind !== 'solid'));
        const reach = 5.4;
        if (!live) continue;
        const dx = h.x - z.pivotX;
        if (Math.abs(dx) < reach) {
          this.why = 'log';
          inp.mx = dx < 0 ? -1 : 1;
          if (this.blocked(w, h.x + inp.mx * 0.3, h.y)) inp.mx = -inp.mx;
          return true;
        }
        if ((g.x - z.pivotX) * dx < 0 || Math.abs(g.x - z.pivotX) < reach) return true;
      }
      if (z.kind === 'boulder' && z.state === 'idle') {
        const rel = (h.x - z.x) * z.dir;
        const tx = w.level.hazards[z.def].trig ?? z.x + z.dir * 4;
        if (Math.abs(h.y - (z.y - KIT.boulderR)) < 0.3 && rel > -4.5 && rel < 0 && (g.x - z.x) * z.dir > 0) {
          this.why = 'boulder trip';
          inp.mx = (h.x - tx) * z.dir < 0.1 ? z.dir : 0;
          return true;
        }
      }
      if (z.kind === 'boulder' && (z.state === 'warn' || z.state === 'roll')) {
        const rel = (h.x - z.x) * z.dir;
        const level = Math.abs(h.y - (z.y - KIT.boulderR)) < 1.2;
        if (level && rel > -0.6 && rel < 9) {
          if (rel < 2.2 && z.state === 'roll') {
            this.why = 'boulder';
            return this.dodgeJump(w, inp, z.dir);
          }
          inp.mx = z.dir;
          return true;
        }
        if (rel < 0 && rel > -3 && (g.x - z.x) * z.dir > 0) return true;
      }
    }
    for (const z of w.hazards) {
      if (!z.active || z.kind !== 'mine' || z.state !== 'idle' || Math.abs(z.y - h.y) > 0.15) continue;
      const d = (z.x - h.x) * (dir || h.face);
      const sd = z.x > h.x ? 1 : -1;
      if (d < 0.3 || d > 2.4) continue;
      if (kick && d > 0.9 && this.slideOk(w, sd)) {
        this.why = 'mine kick';
        return this.startSlide(inp, sd);
      }
      if (d < 1.2) {
        this.why = 'mine jump';
        if (this.dodgeJump(w, inp, sd)) return true;
      }
    }
    if (this.danger(w, h.x, h.y)) {
      let best = 0;
      for (let d = 0.4; d <= 6 && !best; d += 0.4) {
        for (const sd of [h.face, -h.face]) {
          const x = h.x + sd * d;
          if (this.walkable(w, h.x, h.y, x) && !this.danger(w, x, h.y)) {
            best = sd * d;
            break;
          }
        }
      }
      if (best) {
        const sd = best > 0 ? 1 : -1;
        if (kick && Math.abs(best) > 1.4 && this.slideOk(w, sd) && !this.danger(w, h.x + sd * HERO.rollDist, h.y)) return this.startSlide(inp, sd);
        inp.mx = sd;
        this.why = 'evade';
        return true;
      }
      for (const sd of [h.face, -h.face]) {
        const f = this.fromHero(w);
        f.mx = sd;
        f.mx2 = sd;
        f.switchAt = 1e9;
        f.jump = false;
        f.hold = 0;
        f.maxTicks = 60;
        const o = this.pred.run(f, w.phys);
        if (o.landed && !o.water && !this.danger(w, o.x, o.y)) {
          inp.mx = sd;
          return true;
        }
      }
      if (this.dodgeJump(w, inp, 0)) return true;
    }
    let crouch = false;
    let hop = false;
    let rake = false;
    let under = false;
    let duckNow = false;
    if (safe) {
      for (const s of w.eshots) {
        if (!s.active || (s.kind !== 'bullet' && s.kind !== 'tracer')) continue;
        const dx = s.x - h.x;
        const coming = (dx > 0 && s.vx < 0) || (dx < 0 && s.vx > 0) || Math.abs(dx) < 0.7;
        if (!coming || Math.abs(dx) > (Math.abs(s.vy) < 0.3 ? 4.5 : 3.2)) continue;
        const tt = Math.abs(dx) / Math.max(0.1, Math.abs(s.vx));
        const rel = s.y + s.vy * tt - h.y;
        if (rel < -0.3 || rel > 1.7) continue;
        const at = (x: number): number => s.y + s.vy * (Math.abs(x - s.x) / Math.max(0.1, Math.abs(s.vx))) - h.y;
        const reach = HW + s.r;
        const low = Math.min(at(h.x - reach), at(h.x + reach));
        if (low > HERO.h - HERO.hurtTopInset + s.r + 0.05) continue;
        const ducks = low > CROUCH_H + s.r + 0.01;
        if (rel > 0.75 && ducks) crouch = true;
        if (rel > 0.75 && ducks && Math.abs(dx) < 1.3) duckNow = true;
        if (rel > 0.75 && ducks && w.arena >= 0 && w.level.arenas[w.arena].boss) rake = true;
        else if (Math.abs(dx) < (ducks ? 1.7 : 2.2)) hop = true;
        if (!ducks && Math.abs(dx) < 2.6) under = true;
      }
    }
    if (rake || duckNow || (crouch && this.crouchT < 1.4)) {
      this.crouchT += DT;
      inp.down = true;
      inp.grenadePressed = false;
      return true;
    }
    if (!crouch || this.crouchT >= 1.4) this.crouchT = crouch ? this.crouchT + DT : Math.max(0, this.crouchT - DT * 0.5);
    if (this.crouchT > 3) this.crouchT = 0;
    if (under && this.dropDodge(w, inp)) return true;
    if (hop && this.dodgeJump(w, inp, 0)) return true;
    if (!safe) return false;
    for (const v of w.vehicles) {
      if (!v.active || v.kind !== 'jeep' || v.state !== 'stop') continue;
      const gh = gunnerHead(v);
      if (!gh) continue;
      const dx = gh.x - h.x;
      if (Math.abs(dx) > 8 || Math.abs(dx) < 0.8 || !w.inView(gh.x, 0)) continue;
      if (dx * h.face < 0) inp.mx = dx > 0 ? 1 : -1;
      inp.auto = true;
      this.why = 'jeep gunner';
      return true;
    }
    if (!kick) return false;
    for (let i = 0; i < w.enemies.length; i++) {
      const e = w.enemies[i];
      if (!alive(e) || e.state === 'air' || e.state === 'fall' || e.ek === 'nest' || Math.abs(e.y - h.y) > 0.3) continue;
      const d = e.x - h.x;
      const sd = d >= 0 ? 1 : -1;
      if (e.ek === 'flamer' && e.state !== 'stun' && sd === -e.face) continue;
      const close = e.ek === 'rusher' ? Math.abs(d) < 2.2 : Math.abs(d) < 1.2;
      if (close && this.slideOk(w, sd)) return this.startSlide(inp, sd);
    }
    for (const p of w.props) {
      if (!p.active || p.dead || p.flying || p.kind !== 'drum' || Math.abs(p.y - h.y) > 0.3) continue;
      const d = p.x - h.x;
      const sd = d >= 0 ? 1 : -1;
      if (Math.abs(d) < 0.35 || Math.abs(d) > 1.6) continue;
      let beyond = false;
      for (const e of w.enemies) if (alive(e) && (e.x - p.x) * sd > 0 && (e.x - p.x) * sd < 9 && Math.abs(e.y - p.y) < 1.5) beyond = true;
      if (beyond && this.slideOk(w, sd)) return this.startSlide(inp, sd);
    }
    if (h.hp >= 2 && this.tick - this.hopTryAt > 2.5 / DT && g.pad === -1 && (h.x < 64 || h.x > 134) && w.boss.state === 'off') {
      for (let i = 0; i < w.enemies.length; i++) {
        const e = w.enemies[i];
        if (!alive(e) || !e.grounded || !HOPPABLE.has(e.ek) || e.state === 'stun') continue;
        if (e.ek === 'flamer' && e.state !== 'recover') continue;
        if (e.y - h.y > 1.2 || e.y - h.y < -1.6) continue;
        const d = e.x - h.x;
        if (Math.abs(d) < 1.3 || Math.abs(d) > 5 || !w.inView(e.x, 0)) continue;
        let others = 0;
        for (const o of w.enemies) if (o !== e && alive(o) && Math.abs(o.x - h.x) < 6) others++;
        if (others > 2) continue;
        this.hopTryAt = this.tick;
        const hg = newGoal();
        hg.pad = i;
        hg.x = e.x;
        const p = this.search(w, hg, d > 0 ? 1 : -1);
        if (p) {
          this.hopTries++;
          p.quiet = true;
          this.plan = p;
          this.hopTarget = i;
          this.follow(inp);
          inp.auto = false;
          return true;
        }
        break;
      }
      if (this.tick - this.hopTryAt > 2.5 / DT) {
        for (let i = 0; i < w.enemies.length; i++) {
          const e = w.enemies[i];
          if (!alive(e) || e.ek !== 'jetpack' || e.state !== 'air') continue;
          const d = e.x - h.x;
          const up = e.y + e.h - h.y;
          if (Math.abs(d) > 4.5 || up < 0.6 || up > 6.6 || !w.inView(e.x, 0)) continue;
          this.hopTryAt = this.tick;
          const hg = newGoal();
          hg.pad = i;
          hg.x = e.x;
          const p = this.search(w, hg, d > 0 ? 1 : -1);
          if (p) {
            this.hopTries++;
            p.quiet = true;
            this.plan = p;
            this.hopTarget = i;
            this.follow(inp);
            inp.auto = false;
            this.why = 'jetpack hop';
            return true;
          }
          break;
        }
      }
    }
    return false;
  }

  private shellN = 0;
  private shellIdx = -1;
  private shellAge = 0;
  private heavyTry = -99;
  private perchTry = -99;
  private flameTry = -99;

  private castB(w: World, inp: InputFrame, kick: boolean, safe: boolean): boolean {
    const h = w.hero;
    if (!h.grounded) return false;
    for (let i = 0; i < w.eshots.length; i++) {
      const s = w.eshots[i];
      if (!s.active) continue;
      if (s.kind === 'rocket' && !s.dud) {
        const dx = s.x - h.x;
        const sd = dx >= 0 ? 1 : -1;
        const rel = s.y - h.y;
        if (!kick && s.vx * sd < 0 && s.vy < -0.3 && rel > HERO.h) {
          const t = (h.x - s.x) / s.vx;
          const at = s.y + s.vy * t - h.y;
          if (t > 0 && t < 1.1 && at > -0.4 && at < HERO.h + 0.2) {
            for (const d of [sd, -sd]) {
              if (!this.walkable(w, h.x, h.y, h.x + d * 1.4)) continue;
              inp.mx = d;
              this.why = 'shell under';
              return true;
            }
          }
          continue;
        }
        if (s.vx * sd >= 0 || rel < 0.2 || rel > HERO.h || Math.abs(dx) > 3.2) continue;
        if (i !== this.shellIdx || s.age < this.shellAge) {
          this.shellIdx = i;
          this.shellN++;
        }
        this.shellAge = s.age;
        const ad = Math.abs(dx);
        const hopTurn = kick && this.shellN % 2 === 1;
        if (hopTurn && ad >= 2.25 && ad <= 2.9 && h.hp >= 2) {
          this.why = 'shell hop';
          return this.fixedJump(w, inp);
        }
        if (kick && safe && ad > 0.8 && ad < (hopTurn ? 2.2 : 2.6) && this.slideOk(w, sd)) {
          this.why = 'shell boot';
          return this.startSlide(inp, sd);
        }
        if (ad < 1.6) {
          this.why = 'shell jump';
          return this.dodgeJump(w, inp, 0);
        }
        continue;
      }
      if (kick && safe && s.kind === 'dud' && s.hp > 0 && Math.abs(s.y - h.y) < 0.3) {
        const dx = s.x - h.x;
        const sd = dx >= 0 ? 1 : -1;
        if (Math.abs(dx) < 0.4 || Math.abs(dx) > 3.0) continue;
        let beyond = false;
        for (const e of w.enemies) {
          if (alive(e) && e.state !== 'air' && (e.x - s.x) * sd > 0.3 && (e.x - s.x) * sd < 12 && e.y <= s.y + 0.5 && e.y + e.h >= s.y + 0.45) beyond = true;
        }
        const b = w.boss;
        if (b.state !== 'off' && b.state !== 'dead' && b.state !== 'dying' && (b.x - s.x) * sd > 0) beyond = true;
        if (beyond && this.slideOk(w, sd)) {
          this.why = 'dud boot';
          return this.startSlide(inp, sd);
        }
      }
    }
    for (const e of w.enemies) {
      if (!alive(e) || e.ek !== 'sniper' || e.state !== 'aim') continue;
      const left = e.sight === 1 ? SNIPER.track - e.st + SNIPER.lock : SNIPER.lock - e.st;
      if (left > 0.7) continue;
      const x0 = e.x + e.face * 0.81;
      const y0 = e.y + 0.8;
      const x1 = x0 + Math.cos(e.aimAng) * e.face * SNIPER.range;
      const y1 = y0 + Math.sin(e.aimAng) * SNIPER.range;
      const on = (x: number, y: number, top: number): boolean => segHitsBox(x0, y0, x1, y1, x - HERO.hurtHalfW, y, x + HERO.hurtHalfW, y + top) && w.phys.clear(x0, y0, x, y + top * 0.5);
      if (!on(h.x, h.y, HERO.h - HERO.hurtTopInset)) continue;
      if (!on(h.x, h.y, CROUCH_H)) {
        inp.down = true;
        this.why = 'sniper duck';
        return true;
      }
      const run = Math.max(0.3, Math.min(left, 0.5) * HERO.run * 0.7);
      const toward = e.x >= h.x ? 1 : -1;
      for (const sd of [toward, -toward]) {
        const x = h.x + sd * run;
        if (this.walkable(w, h.x, h.y, x) && !on(x, h.y, HERO.h)) {
          inp.mx = sd;
          this.why = 'sniper step';
          return true;
        }
      }
      if (this.dodgeJump(w, inp, 0)) return true;
    }
    if (kick && h.grounded && this.tick - this.flameTry > 0.2 / DT) {
      for (let i = 0; i < w.enemies.length; i++) {
        const e = w.enemies[i];
        if (!alive(e) || e.ek !== 'flamer' || e.state !== 'aim' || e.st > 0.3) continue;
        const dx = h.x - e.x;
        if (dx * e.face <= 0 || Math.abs(dx) < 1.0 || Math.abs(dx) > FLAMER.len + 1.25 || Math.abs(h.y - e.y) > 1.3) continue;
        if (this.walkable(w, h.x, h.y, h.x + (dx > 0 ? 1 : -1) * 3.0) || this.safeDrop(w, h.x, h.y, dx > 0 ? 1 : -1)) continue;
        this.flameTry = this.tick;
        const hg = newGoal();
        hg.pad = i;
        hg.x = e.x;
        const p = this.search(w, hg, dx > 0 ? -1 : 1);
        if (p) {
          p.quiet = true;
          this.plan = p;
          this.hopTarget = i;
          this.hopTries++;
          this.follow(inp);
          inp.auto = false;
          this.why = 'flamer flare hop';
          return true;
        }
      }
    }
    if (kick && h.grounded && this.tick - this.flameTry > 0.3 / DT) {
      for (let i = 0; i < w.enemies.length; i++) {
        const e = w.enemies[i];
        if (!alive(e) || e.ek !== 'flamer' || (e.state !== 'walk' && e.state !== 'recover') || !e.grounded) continue;
        const up = e.y - h.y;
        const dx = e.x - h.x;
        if (up < 0.6 || up > 1.6 || Math.abs(dx) > 3.5 || Math.abs(dx) < 0.4 || !w.inView(e.x, 0)) continue;
        this.flameTry = this.tick;
        const hg = newGoal();
        hg.pad = i;
        hg.x = e.x;
        const p = this.search(w, hg, dx > 0 ? 1 : -1);
        if (p) {
          p.quiet = true;
          this.plan = p;
          this.hopTarget = i;
          this.hopTries++;
          this.follow(inp);
          inp.auto = false;
          this.why = 'flamer ledge hop';
          return true;
        }
      }
    }
    for (const e of w.enemies) {
      if (!alive(e) || e.ek !== 'flamer' || (e.state !== 'aim' && e.state !== 'swing')) continue;
      const dx = h.x - e.x;
      if (dx * e.face <= 0 || Math.abs(dx) > FLAMER.len + 2.5 || Math.abs(h.y - e.y) > 1.3) continue;
      if (Math.abs(dx) > FLAMER.len + 1.25) {
        if (!h.grounded) continue;
        inp.mx = 0;
        this.why = 'flame wait';
        return true;
      }
      const away = dx > 0 ? 1 : -1;
      if (this.walkable(w, h.x, h.y, h.x + away * 0.5) || (h.grounded && this.safeDrop(w, h.x, h.y, away))) {
        inp.mx = away;
        this.why = 'flame back';
        return true;
      }
      if (h.grounded && this.blocked(w, h.x + away * 0.25, h.y)) {
        const top = w.phys.supportY(h.x + away * 0.7, h.y + 2.3);
        if (top > h.y + 0.3 && top < h.y + 2.2 && !this.blocked(w, h.x + away * 0.7, top) && this.dodgeJump(w, inp, away)) {
          this.why = 'flame step';
          return true;
        }
      }
      if (h.grounded) {
        inp.mx = 0;
        if (Math.abs(h.y - e.y) < 0.4) inp.down = true;
        this.why = 'flame hold';
        return true;
      }
    }
    for (const e of w.enemies) {
      if (!alive(e) || e.ek !== 'flamer' || !e.tank || e.state !== 'stun' || Math.abs(e.y - h.y) > 2.2) continue;
      const dx = h.x - e.x;
      if (Math.abs(dx) > 7) continue;
      const away = dx >= 0 ? 1 : -1;
      if (Math.abs(dx) < FLAMER.blast + 0.85) {
        if (!h.grounded || !this.walkable(w, h.x, h.y, h.x + away * 0.5)) continue;
        inp.mx = away;
        this.why = 'tank clear';
        return true;
      }
      if (h.face !== -away) inp.mx = -away;
      inp.auto = true;
      this.why = 'tank shot';
      return true;
    }
    if (kick && this.tick - this.perchTry > 0.25 / DT) {
      for (let i = 0; i < w.enemies.length; i++) {
        const e = w.enemies[i];
        if (!alive(e)) continue;
        const d = e.x - h.x;
        const up = e.y + e.h - h.y;
        if (e.ek === 'sniper') {
          if (e.y - h.y < -3 || up > 3.9 || Math.abs(d) < 0.5 || Math.abs(d) > 4.5 || !w.inView(e.x, 0)) continue;
        } else if (e.ek === 'bazooka') {
          if (!e.hold || !e.grounded || Math.abs(d) < 0.3 || Math.abs(d) > 3.6 || Math.abs(e.y - h.y) > 1.6 || !w.inView(e.x, 0)) continue;
        } else if (e.ek === 'jetpack') {
          if (e.state !== 'air' || e.st < 0.2 || Math.abs(e.vy) > 1.5 || Math.abs(d) > 3.2 || up > 3.2 || up < 0.8) continue;
        } else continue;
        this.perchTry = this.tick;
        const hg = newGoal();
        hg.pad = i;
        hg.x = e.x;
        const p = this.search(w, hg, d > 0 ? 1 : -1);
        if (p) {
          p.quiet = true;
          this.plan = p;
          this.hopTarget = i;
          this.hopTries++;
          this.follow(inp);
          inp.auto = false;
          this.why = `${e.ek} hop`;
          return true;
        }
      }
    }
    if (kick && h.hp >= 1 && this.tick - this.heavyTry > 0.4 / DT) {
      for (let i = 0; i < w.enemies.length; i++) {
        const e = w.enemies[i];
        if (!alive(e) || e.ek !== 'heavy' || !(e.state === 'aim' || e.vent)) continue;
        const d = e.x - h.x;
        if (Math.abs(d) < 0.9 || Math.abs(d) > 4.8 || Math.abs(e.y - h.y) > 0.6) continue;
        this.heavyTry = this.tick;
        const hg = newGoal();
        hg.pad = i;
        hg.x = e.x;
        const p = this.search(w, hg, d > 0 ? 1 : -1);
        if (p) {
          p.quiet = true;
          this.plan = p;
          this.hopTarget = i;
          this.hopTries++;
          this.follow(inp);
          inp.auto = false;
          this.why = e.state === 'aim' ? 'heavy interrupt' : 'heavy vent';
          return true;
        }
      }
    }
    return false;
  }

  private fixedJump(w: World, inp: InputFrame): boolean {
    const h = w.hero;
    if (!h.grounded) return false;
    const f = this.fromHero(w);
    f.mx = 0;
    f.mx2 = 0;
    f.switchAt = 1e9;
    f.jump = true;
    f.hold = 999;
    f.maxTicks = 120;
    const o = this.pred.run(f, w.phys);
    if (o.water || !o.landed) return false;
    this.plan = { ...this.blank(), jump: true, hold: 999, t0: this.tick, expect: o.ticks, free: true, fixed: true, quiet: true };
    this.follow(inp);
    inp.auto = false;
    return true;
  }

  private bombNear(w: World): boolean {
    const h = w.hero;
    for (const s of w.eshots) {
      if (!s.active || s.kind !== 'bomblet' || s.landed) continue;
      if (Math.abs(s.mark - h.x) < s.radius + 1.6 || Math.abs(s.x - h.x) < 1.2) return true;
    }
    for (const e of w.enemies) if (alive(e) && e.ek === 'jetpack' && e.burstT > 0 && Math.abs(e.x - h.x) < 2.8) return true;
    return false;
  }

  private obstacleLive(w: World): boolean {
    const h = w.hero;
    for (const z of w.hazards) {
      if (!z.active) continue;
      if (z.kind === 'log_swing' && (z.state === 'creak' || z.state === 'swing') && Math.abs(h.x - z.pivotX) < 7) return true;
      if (z.kind === 'boulder' && (z.state === 'warn' || z.state === 'roll') && Math.abs(h.x - z.x) < 10) return true;
      if (z.kind === 'boulder' && z.state === 'idle' && Math.abs(h.y - (z.y - KIT.boulderR)) < 0.3 && (z.x - h.x) * z.dir > 0 && (z.x - h.x) * z.dir < 4.5) return true;
    }
    return false;
  }

  private danger(w: World, x: number, y: number): boolean {
    for (const z of w.hazards) {
      if (!z.active) continue;
      if (z.kind === 'mine' && z.state === 'armed' && Math.abs(z.x - x) < HAZ.mine.r + 0.5 && Math.abs(z.y - y) < 1.4) return true;
      if (z.kind === 'barrage') {
        for (const m of z.marks) if (m.t < 1.1 && Math.abs(m.x - x) < m.r + 0.5 && y < m.y + 1.3 && y > m.y - 0.6) return true;
      }
    }
    for (const e of w.enemies) {
      if (!alive(e) || e.ek !== 'jetpack' || e.burstT <= 0 || y > e.y) continue;
      if (Math.max(0, Math.abs(e.x - x) - HERO.hurtHalfW) <= BOMBLET.radius * 0.85 + 0.5) return true;
    }
    for (const s of w.eshots) {
      if (!s.active || s.kind === 'bullet' || s.kind === 'tracer' || s.kind === 'dud' || s.kind === 'rocket') continue;
      if (s.kind === 'grenade' && !s.landed && s.age < 0.3) continue;
      const bomb = s.kind === 'bomblet';
      if (bomb && !s.landed && Math.abs(s.x - x) < HERO.w / 2 + s.r + 0.15 && s.y > y) return true;
      const tx = bomb ? s.mark : s.landed || s.kind === 'cannon' ? s.tx : s.x;
      const ty = bomb ? w.phys.supportY(s.mark, s.y) : s.landed || s.kind === 'cannon' ? s.ty : s.y;
      const dx = Math.max(0, Math.abs(tx - x) - HERO.hurtHalfW);
      const dy = ty < y ? y - ty : ty > y + 1.3 ? ty - y - 1.3 : 0;
      if (Math.hypot(dx, dy) <= s.radius * 0.85 + 0.4) return true;
    }
    return false;
  }

  private dodgeJump(w: World, inp: InputFrame, mx: number): boolean {
    const h = w.hero;
    if (!h.grounded) return false;
    const f = this.fromHero(w);
    f.mx = mx;
    f.mx2 = mx;
    f.switchAt = 1e9;
    f.jump = true;
    f.hold = 999;
    f.maxTicks = 120;
    const o = this.pred.run(f, w.phys);
    if (o.water) return false;
    this.plan = { ...this.blank(), mx, mx2: mx, jump: true, hold: 999, t0: this.tick, expect: o.ticks, free: true };
    this.follow(inp);
    return true;
  }

  private dropDodge(w: World, inp: InputFrame): boolean {
    const h = w.hero;
    if (!h.grounded || h.on < 0) return false;
    const k = w.phys.surfs[h.on].kind;
    if (k !== 'oneway' && k !== 'moving' && k !== 'crumble') return false;
    const f = this.fromHero(w);
    f.mx = 0;
    f.mx2 = 0;
    f.switchAt = 1e9;
    f.jump = true;
    f.jumpAt = 0;
    f.hold = 0;
    f.drop = true;
    f.maxTicks = 120;
    const o = this.pred.run(f, w.phys);
    if (!o.landed || o.water || this.danger(w, o.x, o.y)) return false;
    this.plan = { ...this.blank(), jump: true, hold: 0, drop: true, t0: this.tick, expect: o.ticks, free: true };
    this.follow(inp);
    return true;
  }

  private maybeDive(w: World, inp: InputFrame, g: Goal): boolean {
    const h = w.hero;
    if (this.opts.bulletsOnly || !h.airBoot || h.diving || this.tick - this.diveAt < 3 / DT || g.pad !== -1) return false;
    if (w.boss.state !== 'off' && w.boss.state !== 'dead') return false;
    const tan = Math.tan((40 * Math.PI) / 180);
    for (const e of w.enemies) {
      if (!alive(e) || e.state === 'air' || e.state === 'fall' || e.ek === 'nest') continue;
      const dx = (e.x - h.x) * h.face;
      if (dx < 0.8 || dx > 4.5) continue;
      const feet = h.y - tan * (dx - 0.3);
      if (feet < e.y - 0.6 || feet > e.y + e.h) continue;
      const f = this.fromHero(w);
      f.mx = h.face;
      f.mx2 = h.face;
      f.switchAt = 1e9;
      f.jump = false;
      f.hold = 0;
      f.dive = true;
      f.maxTicks = 150;
      const o = this.pred.run(f, w.phys);
      if (!o.landed || o.water || !w.phys.safe(o.surf)) return false;
      this.diveAt = this.tick;
      this.plan = { ...this.blank(), mx: h.face, mx2: h.face, dive: true, t0: this.tick, air: true, expect: o.ticks, free: true };
      this.follow(inp);
      return true;
    }
    return false;
  }

  private bossGoal(w: World): boolean {
    const g = this.goal;
    const h = w.hero;
    const b = w.boss;
    const front = b.x - BOSS.len / 2;
    g.pad = -1;
    g.st = -1;
    g.any = false;
    g.tol = 0.45;
    const ed = this.geoIndex(w, 'e_deck');
    const deck = this.deckSurf(w);
    const onDeck = h.grounded && deck >= 0 && h.on === deck;
    const offDeck = !h.grounded && deck >= 0 && this.lastOn === deck;
    const stomp = !this.opts.bulletsOnly && this.stompTries < 4 && h.hp >= 2;
    if (stomp && (onDeck || offDeck) && commanderTarget(w)) {
      g.pad = -100;
      g.x = commanderTarget(w)?.x ?? b.x + BOSS.cmd.dx;
      return true;
    }
    const going = !h.grounded && this.stompWindow === b.next;
    if (stomp && b.state === 'raised' && (going || (b.st < BOSS.shove.raised - 0.7 && h.on === ed)) && b.x - BOSS.len / 2 > w.level.geo[ed].x1 - 1.1) {
      if (!going && h.grounded && h.on === ed && h.x > front - 1.1) {
        const edDef0 = w.level.geo[ed];
        g.surf = ed;
        g.y = edDef0.y;
        g.x = Math.max(edDef0.x0 + 0.3, front - 1.4);
        g.lo = edDef0.x0 + 0.25;
        g.hi = front - 1.15;
        g.tol = 0.2;
        return true;
      }
      if (!onDeck && this.setGoal(w, { on: 'deck' })) {
        if (this.stompWindow !== b.next) {
          this.stompWindow = b.next;
          this.stompTries++;
        }
        return true;
      }
    }
    if (onDeck) {
      g.surf = deck;
      const s = w.phys.surfs[deck];
      g.y = s.y;
      g.x = s.x0 + 1;
      g.lo = s.x0;
      g.hi = s.x1;
      return true;
    }
    const edDef = w.level.geo[ed];
    if (!this.opts.bulletsOnly && b.state !== 'mgTele' && b.state !== 'mg') {
      for (const s of w.eshots) {
        if (!s.active || s.kind !== 'dud' || s.x > front - 0.8) continue;
        const x = Math.min(s.x - 1.1, front - HERO.rollDist - 1.2);
        if (s.x - x > 3.4) continue;
        if (Math.abs(s.y - edDef.y) < 0.15 && s.x > edDef.x0 && s.x < edDef.x1) {
          g.surf = ed;
          g.y = edDef.y;
          g.x = Math.max(edDef.x0 + 0.3, x);
          g.lo = edDef.x0 + 0.25;
          g.hi = g.x + 0.6;
        } else {
          g.surf = -1;
          g.y = 0;
          g.x = x;
          g.lo = g.x - 3;
          g.hi = g.x + 0.5;
        }
        return true;
      }
    }
    g.surf = ed;
    g.y = edDef.y;
    g.x = Math.min(edDef.x0 + 1.6, front - 2.8);
    g.lo = edDef.x0 + 0.3;
    g.hi = Math.min(edDef.x1 - 0.3, front - 1.2);
    return true;
  }
}

interface Result {
  ok: boolean;
  msg: string;
  ticks: number;
  time: number;
  deaths: number;
  hits: number;
  water: number;
  score: number;
  captives: number;
  chain: number;
  kills: number;
  hops: number;
  hopKinds: Map<string, number>;
  slides: number;
  dives: number;
  punts: number;
  duds: number;
  commander: number;
  deathsAt: string[];
  waterAt: string[];
  touched: Set<number>;
  awayMax: number;
  skips: number;
  hopTries: number;
  rides: number;
  beached: boolean;
  rams: number;
  logKOs: number;
  mineKicks: number;
  boulderKOs: number;
  shells: number;
  shellHits: number;
  hazardHits: Map<string, number>;
  zoneHurts: Map<string, number>;
  zoneDeaths: Map<string, number>;
  zoneCause: Map<string, number>;
  counters: Map<string, number>;
  specials: SpecialRun;
}

const COUNTERS = [
  'shells fired',
  'shells shot down',
  'shells booted back',
  'shells hopped to duds',
  'booted shells burst',
  'sniper shots',
  'hops on sniper',
  'flamer sprays',
  'tanks burst',
  'hops on flamer',
  'hops on jetpack',
  'kills jetpack',
  'heavy spin-ups',
  'spin-ups interrupted',
  'heavy vents',
  'vents punished',
  'hops on heavy',
  'arc shots',
  'arc nodes',
  'arc kills',
  'water zaps',
  'jeeps wrecked',
];

function zoneOf(x: number): string {
  for (const z of LEVEL1.zones) if (x >= z.x0 && x < z.x1) return z.id;
  return '?';
}

export function play(f: Framing, seed: number, opts: BotOpts, trace = 0, watch?: (w: World, t: number) => string | void, rec?: number[][]): Result {
  const w = new World(LEVEL1, seed);
  w.setView(f.w, f.top, f.portrait);
  w.snapCamera();
  const inp = emptyInput();
  const bot = new Bot(w, opts);
  (globalThis as { __bot?: Bot }).__bot = bot;
  const maxTicks = Math.round((15 * 60) / DT);
  let best = w.hero.x;
  let lastProgress = 0;
  const seen = new Set<string>();
  const r: Result = {
    ok: false,
    msg: '',
    ticks: 0,
    time: 0,
    deaths: 0,
    hits: 0,
    water: 0,
    score: 0,
    captives: 0,
    chain: 0,
    kills: 0,
    hops: 0,
    hopKinds: new Map(),
    slides: 0,
    dives: 0,
    punts: 0,
    duds: 0,
    commander: 0,
    deathsAt: [],
    waterAt: [],
    touched: new Set(),
    awayMax: 0,
    skips: 0,
    hopTries: 0,
    rides: 0,
    beached: false,
    rams: 0,
    logKOs: 0,
    mineKicks: 0,
    boulderKOs: 0,
    shells: 0,
    shellHits: 0,
    hazardHits: new Map(),
    zoneHurts: new Map(),
    zoneDeaths: new Map(),
    zoneCause: new Map(),
    counters: new Map(),
    specials: { sites: [], counters: {} },
  };
  const specials = new SpecialTracker();
  const bump = (m: Map<string, number>, k: string, n = 1): void => {
    m.set(k, (m.get(k) ?? 0) + n);
  };
  const heavies = new Map<number, { hp: number; vent: boolean; punished: boolean }>();
  const bouncers = LEVEL1.geo.map((g, i) => ({ g, i })).filter((o) => o.g.kind === 'bouncer');
  const finish = (ok: boolean, msg: string, t: number): Result => {
    r.ok = ok;
    r.msg = msg;
    r.ticks = t;
    r.time = w.elapsed;
    r.deaths = w.deaths;
    r.hits = w.hitsTaken;
    r.water = w.waterFalls;
    r.score = w.score;
    r.captives = w.captivesFreed;
    r.chain = w.bestChain;
    r.kills = w.kills;
    r.punts = w.puntCount;
    r.specials = specials.result(w);
    r.skips = bot.skips;
    r.hopTries = bot.hopTries;
    return r;
  };
  let px = w.hero.x;
  let py = w.hero.y;
  for (let t = 0; t < maxTicks; t++) {
    bot.think(w, inp);
    px = w.hero.x;
    py = w.hero.y;
    rec?.push([inp.mx, (inp.up ? 1 : 0) | (inp.down ? 2 : 0) | (inp.jump ? 4 : 0) | (inp.jumpPressed ? 8 : 0) | (inp.rollPressed ? 16 : 0) | (inp.grenadePressed ? 32 : 0) | (inp.fire ? 64 : 0) | (inp.auto ? 128 : 0)]);
    w.step(inp);
    const h = w.hero;
    for (let i = 0; i < w.events.n; i++) {
      const ev = w.events.items[i];
      seen.add(ev.type);
      if (ev.type === 'hop') {
        r.hops++;
        r.hopKinds.set(ev.s, (r.hopKinds.get(ev.s) ?? 0) + 1);
        if (ev.s === 'commander') r.commander++;
      } else if (ev.type === 'boot') {
        if (ev.a === 0) r.slides++;
        else r.dives++;
      } else if (ev.type === 'punt' && ev.s === 'dud') r.duds++;
      else if (ev.type === 'herodown') r.deathsAt.push(`${zoneOf(ev.x)}@${ev.x.toFixed(0)}`);
      else if (ev.type === 'ride_on') r.rides++;
      else if (ev.type === 'beach') r.beached = true;
      else if (ev.type === 'ram_hit') r.rams++;
      else if (ev.type === 'log_hit' && ev.b === 0) r.logKOs++;
      else if (ev.type === 'mine_kick') r.mineKicks++;
      else if (ev.type === 'boulder_crush') r.boulderKOs++;
      else if (ev.type === 'explode' && ev.cause === 'shell' && ev.s === 'shell') r.shells++;
      else if (ev.type === 'hurt') {
        r.hazardHits.set(ev.s, (r.hazardHits.get(ev.s) ?? 0) + 1);
        if (ev.s === 'shell') r.shellHits++;
      }
      else if (ev.type === 'water_respawn') r.waterAt.push(`${zoneOf(px)}@${px.toFixed(0)},${py.toFixed(1)}`);
      else if (ev.type === 'bounce' && ev.s === 'hero') {
        for (const o of bouncers) {
          const gg = w.geo[o.i];
          if (ev.x >= gg.x0 - 0.3 && ev.x <= gg.x1 + 0.3 && Math.abs(gg.y - ev.y) < 0.2) r.touched.add(o.i);
        }
      }
    }
    let arcTick = false;
    for (let i = 0; i < w.events.n; i++) {
      const ev = w.events.items[i];
      const c = r.counters;
      switch (ev.type) {
        case 'rocket_fire':
          bump(c, 'shells fired');
          break;
        case 'rocket_back':
          bump(c, 'shells booted back');
          break;
        case 'rocket_dud':
          bump(c, 'shells hopped to duds');
          break;
        case 'explode':
          if (ev.s === 'popped') bump(c, 'shells shot down');
          else if (ev.s === 'rocket_back') bump(c, 'booted shells burst');
          break;
        case 'sniper_fire':
          bump(c, 'sniper shots');
          break;
        case 'flame_on':
          bump(c, 'flamer sprays');
          break;
        case 'tank_burst':
          bump(c, 'tanks burst');
          break;
        case 'heavy_spinup':
          bump(c, 'heavy spin-ups');
          break;
        case 'interrupt':
          bump(c, 'spin-ups interrupted');
          break;
        case 'heavy_vent':
          bump(c, 'heavy vents');
          break;
        case 'arc':
          bump(c, 'arc shots');
          bump(c, 'arc nodes', ev.a);
          arcTick = true;
          break;
        case 'zap_water':
          bump(c, 'water zaps');
          break;
        case 'veh_wreck':
          if (ev.s === 'jeep') bump(c, 'jeeps wrecked');
          break;
        case 'hop':
          if (ev.s === 'sniper' || ev.s === 'flamer' || ev.s === 'jetpack' || ev.s === 'heavy' || ev.s === 'bazooka') bump(c, `hops on ${ev.s}`);
          break;
        case 'kill':
          bump(c, `kills ${ev.s}`);
          if (arcTick) bump(c, 'arc kills');
          break;
        case 'hurt':
          bump(r.zoneHurts, zoneOf(ev.x));
          bump(r.zoneCause, `${zoneOf(ev.x)} ${ev.s}`);
          break;
        case 'herodown':
          bump(r.zoneDeaths, zoneOf(ev.x));
          break;
      }
    }
    for (const e of w.enemies) {
      if (!e.active || e.ek !== 'heavy') continue;
      const last = heavies.get(e.id) ?? { hp: e.hp, vent: false, punished: false };
      if (e.vent && !last.vent) last.punished = false;
      if ((e.vent || last.vent) && e.hp < last.hp && !last.punished) {
        bump(r.counters, 'vents punished');
        last.punished = true;
      }
      last.hp = e.hp;
      last.vent = e.vent;
      heavies.set(e.id, last);
    }
    if (trace && t % Math.round(trace / DT) === 0) {
      console.log(`  t=${w.elapsed.toFixed(1)} x=${h.x.toFixed(2)} y=${h.y.toFixed(2)} g=${h.grounded ? 1 : 0} on=${h.on} hp=${h.hp} ${bot.where()}${bot.why ? ` why=${bot.why}` : ''} boss=${w.boss.state}/${w.boss.hp}`);
      for (const l of bot.log.splice(0)) console.log('  ' + l);
      if (process.env.TRACE_ENEMIES) {
        const list = w.enemies.filter((e) => e.active).map((e) => `${e.ek}#${e.id}:${e.state}@${e.x.toFixed(1)},${e.y.toFixed(1)} w${e.wave} hp${e.hp}`);
        console.log(`    arena=${w.arena} wave=${w.arenaWave} enemies: ${list.join(' ')}`);
      }
    }
    specials.tick(w);
    if (h.grounded && h.on >= 0 && h.on < LEVEL1.geo.length) r.touched.add(h.on);
    for (const e of w.enemies) {
      if (!alive(e) || !w.inView(e.x, 0)) continue;
      if (e.awayT > r.awayMax) r.awayMax = e.awayT;
    }
    if (r.awayMax > 1.0) return finish(false, `an enemy stood facing away from her for ${r.awayMax.toFixed(1)} s at x=${h.x.toFixed(1)}`, t);
    const err = w.check() || (watch ? watch(w, t) : '');
    w.events.clear();
    if (err) return finish(false, `invalid state at tick ${t}: ${err}`, t);
    if (w.phase === 'done') {
      const missing = ['shot', 'kill', 'explode', 'boss_death', 'victory', 'checkpoint', 'go', 'captive_free', 'pickup_weapon'].filter((k) => !seen.has(k));
      if (missing.length) return finish(false, `finished but never saw events: ${missing.join(', ')}`, t);
      if (w.captivesFreed < w.captives.length) return finish(false, `finished with only ${w.captivesFreed}/${w.captives.length} captives freed`, t);
      return finish(true, 'finished', t);
    }
    if (h.x > best + 0.5) {
      best = h.x;
      lastProgress = t;
    }
    if (w.boss.state !== 'off' && w.boss.state !== 'dead') lastProgress = t;
    if (w.arena < 0 && t - lastProgress > 90 / DT) return finish(false, `no progress for 90 s at x=${h.x.toFixed(1)} y=${h.y.toFixed(1)}`, t);
    if (w.arena >= 0 && t - lastProgress > 240 / DT) return finish(false, `stuck in arena ${w.arena} for 4 minutes`, t);
  }
  return finish(false, `ran out of time at x=${w.hero.x.toFixed(1)} (boss hp ${w.boss.hp})`, maxTicks);
}

function unseenDeathTest(f: Framing, seed: number, at: number[]): string {
  const w = new World(LEVEL1, seed);
  w.setView(f.w, f.top, f.portrait);
  w.snapCamera();
  const inp = emptyInput();
  const bot = new Bot(w, { variant: VARIANTS[0], bulletsOnly: false });
  const left = [...at];
  let best = w.hero.x;
  let still = 0;
  for (let t = 0; t < (15 * 60) / DT; t++) {
    const h = w.hero;
    if (left.length && !h.down && h.grounded && h.x >= left[0]) {
      left.shift();
      h.hp = 1;
      w.heroDown();
    }
    if (!h.down) bot.think(w, inp);
    else Object.assign(inp, emptyInput());
    const down = h.down;
    w.step(inp);
    w.events.clear();
    if (w.phase === 'done') return left.length ? `finished before dying at ${left.join(', ')}` : '';
    if (down && !h.down) best = h.x;
    if (h.x > best + 0.5 || h.down) {
      best = Math.max(best, h.x);
      still = 0;
    } else if (w.arena < 0 && ++still > 90 / DT) return `no progress for 90 s at x ${h.x.toFixed(1)} (${bot.where()})`;
  }
  return `ran out of time at x ${w.hero.x.toFixed(1)} (${bot.where()})`;
}

function captiveTouchTest(): string {
  const w = new World(LEVEL1, 5);
  w.setView(FRAMINGS[2].w, FRAMINGS[2].top, FRAMINGS[2].portrait);
  const c = w.captives.find((k) => Math.abs(k.x - 192) < 0.5);
  if (!c) return 'no captive at x 192';
  const h = w.hero;
  h.x = h.px = 187;
  h.y = h.py = 0;
  h.face = 1;
  w.snapCamera();
  const inp = emptyInput();
  inp.auto = false;
  inp.fire = true;
  let shots = 0;
  for (let t = 0; t < 90; t++) {
    w.step(inp);
    for (let i = 0; i < w.events.n; i++) if (w.events.items[i].type === 'shot') shots++;
    w.events.clear();
  }
  if (shots < 5) return `only ${shots} shots fired`;
  if (c.state !== 'tied') return 'shooting freed him';
  explode(w, c.x, c.y + 0.6, 2, 6, false, false, 'test');
  w.events.clear();
  if (c.state !== 'tied') return 'a blast freed him';
  inp.fire = false;
  inp.mx = 1;
  w.chain.n = 2;
  w.chain.t = 0.5;
  for (let t = 0; t < 120 && c.state === 'tied'; t++) {
    w.chain.t = Math.max(w.chain.t, 0.5);
    w.step(inp);
    w.events.clear();
  }
  if (c.state === 'tied') return `running past did not free him (hero at ${h.x.toFixed(2)})`;
  if (w.chain.t < 1.4) return `the touch did not refresh the chain (t ${w.chain.t.toFixed(2)})`;
  return '';
}

export function footRouteTest(f: Framing, seed: number): { ok: boolean; msg: string; time: number; water: number; hits: number; landed: Map<string, number> } {
  const w = new World(LEVEL1, seed);
  w.setView(f.w, f.top, f.portrait);
  const cp = 58;
  w.checkpoint = cp;
  w.respawn();
  for (const v of w.vehicles) {
    if (!v.active) continue;
    v.active = false;
    for (const i of v.surfs) w.phys.surfs[i].on = false;
  }
  const inp = emptyInput();
  const bot = new Bot(w, { variant: VARIANTS[0], bulletsOnly: false });
  bot.startHere(w);
  const landed = new Map<string, number>();
  const t0 = w.elapsed;
  let lastOn = -9;
  for (let t = 0; t < 120 / DT; t++) {
    for (const v of w.vehicles) {
      if (v.active && v.def >= 0 && (w.level.vehicles ?? [])[v.def]?.moor) {
        v.active = false;
        for (const i of v.surfs) w.phys.surfs[i].on = false;
      }
    }
    bot.think(w, inp);
    w.step(inp);
    const h = w.hero;
    if (process.env.FOOT_TRACE && t % Number(process.env.FOOT_EVERY ?? 15) === 0) {
      const ev = [];
      for (let i = 0; i < w.events.n; i++) ev.push(w.events.items[i].type);
      if (ev.length) console.log("    ev " + ev.join(" "));
      const logs = w.hazards.filter((z) => z.active && z.kind === 'drift_log' && z.state === 'float' && Math.abs(z.x + z.w / 2 - h.x) < 8).map((z) => `${z.x.toFixed(1)}+${z.w.toFixed(1)}`);
      const es = w.enemies.filter((e) => e.active && Math.abs(e.x - h.x) < 10).map((e) => `${e.ek}:${e.state}@${e.x.toFixed(1)},${e.y.toFixed(1)}`);
      console.log(`  t=${(t * DT).toFixed(2)} x=${h.x.toFixed(2)} y=${h.y.toFixed(2)} g=${h.grounded ? 1 : 0} on=${h.on} hp=${h.hp} ${bot.where()} logs ${logs.join(' ')} | ${es.join(' ')}`);
      for (const l of bot.log.splice(0)) console.log('  ' + l);
    }
    w.events.clear();
    if (h.grounded && h.on !== lastOn) {
      lastOn = h.on;
      const z = h.on >= 0 ? w.hazards.find((q) => q.active && q.surf === h.on) : undefined;
      const k = z ? z.kind : h.on < 0 ? 'ground' : h.on < w.level.geo.length ? w.level.geo[h.on].id : 'other';
      landed.set(k, (landed.get(k) ?? 0) + 1);
    }
    const err = w.check();
    if (err) return { ok: false, msg: `invalid state: ${err}`, time: w.elapsed - t0, water: w.waterFalls, hits: w.hitsTaken, landed };
    if (w.deaths > 0) return { ok: false, msg: `died at x=${h.x.toFixed(1)}`, time: w.elapsed - t0, water: w.waterFalls, hits: w.hitsTaken, landed };
    if (h.grounded && h.x > 130.5 && h.y < 0.05) return { ok: true, msg: 'crossed', time: w.elapsed - t0, water: w.waterFalls, hits: w.hitsTaken, landed };
  }
  return { ok: false, msg: `ran out of time at x=${w.hero.x.toFixed(1)}`, time: w.elapsed - t0, water: w.waterFalls, hits: w.hitsTaken, landed };
}

const OVERHEAD: Record<string, string> = { b_bridge: 'riflemen shoot down from it at the boat (V3.12 run step 3)' };

function main(): void {
  const args = process.argv.slice(2);
  if (args.includes('--record')) {
    const opt = (k: string, d: string): string => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
    const [vw, vt, vp] = opt('--view', '14.7,6.6,0').split(',');
    const f: Framing = { name: 'record', w: Number(vw), top: Number(vt), portrait: vp === '1' || vp === 'true' };
    const seed = Number(opt('--seed', '7'));
    const v = VARIANTS.find((x) => x.name === opt('--variant', 'low')) ?? VARIANTS[0];
    const ticks: number[][] = [];
    const r = play(f, seed, { variant: v, bulletsOnly: false }, 0, undefined, ticks);
    process.getBuiltinModule('node:fs').writeFileSync(opt('--record', 'replay.json'), JSON.stringify({ level: 1, seed, view: { w: f.w, top: f.top, portrait: f.portrait }, ticks }));
    console.log(r.ok ? 'PASS' : 'FAIL', r.msg, `ticks ${ticks.length} time ${r.time.toFixed(0)} deaths ${r.deaths} hits ${r.hits} hops ${r.hops} slides ${r.slides} dives ${r.dives} chain ${r.chain} ride ${r.rides} beached ${r.beached}`);
    return;
  }
  if (args[0] === 'foot') {
    for (const f of FRAMINGS) {
      if (args[1] && f.name !== args[1]) continue;
      const r = footRouteTest(f, 7);
      console.log(r.ok ? 'PASS' : 'FAIL', f.name, r.msg, `${r.time.toFixed(0)}s water ${r.water} hits ${r.hits}`, [...r.landed].map(([k, n]) => `${k} ${n}`).join(', '));
    }
    return;
  }
  if (args[0] === 'json') {
    const f = FRAMINGS.find((x) => x.name === args[1]) ?? FRAMINGS[0];
    for (const seed of (args[2] ?? '7').split(',').map(Number)) {
      const v = VARIANTS[Math.max(0, WIDE_SEEDS.indexOf(seed)) % VARIANTS.length];
      const r = play(f, seed, { variant: v, bulletsOnly: false });
      console.log(
        JSON.stringify({
          f: f.name,
          seed,
          v: v.name,
          ok: r.ok,
          msg: r.msg,
          time: r.time,
          deaths: r.deaths,
          hits: r.hits,
          at: r.deathsAt,
          zh: Object.fromEntries(r.zoneHurts),
          zd: Object.fromEntries(r.zoneDeaths),
          zc: Object.fromEntries(r.zoneCause),
          specials: r.specials,
        }),
      );
    }
    return;
  }
  if (args[0] === 'unseen') {
    for (const f of FRAMINGS) {
      const ud = unseenDeathTest(f, Number(args[1] ?? 7), [243.4, 264]);
      console.log(ud ? 'FAIL' : 'PASS', f.name, ud);
    }
    return;
  }
  if (args[0] === 'one') {
    const f = FRAMINGS.find((x) => x.name === args[1]) ?? FRAMINGS[0];
    const seed = Number(args[2] ?? 7);
    const v = VARIANTS.find((x) => x.name === args[3]) ?? VARIANTS[0];
    const r = play(f, seed, { variant: v, bulletsOnly: args.includes('bullets') }, Number(args[4] ?? 2));
    console.log(r.ok ? 'PASS' : 'FAIL', r.msg, `time ${r.time.toFixed(0)} deaths ${r.deaths} water ${r.water} hops ${r.hops} slides ${r.slides} dives ${r.dives} chain ${r.chain}`, r.deathsAt.join(' '), r.waterAt.join(' '));
    console.log(`  ride ${r.rides} beached ${r.beached} rams ${r.rams} logKOs ${r.logKOs} mineKicks ${r.mineKicks} boulderKOs ${r.boulderKOs} shells ${r.shells} (hit ${r.shellHits}) hurt by ${[...r.hazardHits].map(([k, n]) => `${k} ${n}`).join(', ')}`);
    console.log(`  hurts by zone ${[...r.zoneHurts].map(([k, n]) => `${k} ${n}`).join(' ')}; deaths by zone ${[...r.zoneDeaths].map(([k, n]) => `${k} ${n}`).join(' ') || '-'}`);
    console.log(`  ${COUNTERS.filter((k) => r.counters.get(k)).map((k) => `${k} ${r.counters.get(k)}`).join(', ')}`);
    return;
  }
  let failed = 0;
  const touched = new Set<number>();
  const deaths: string[] = [];
  const water: string[] = [];
  let chainMax = 0;
  let hops = 0;
  let slides = 0;
  let dives = 0;
  let runs = 0;
  let rideRuns = 0;
  let logKOs = 0;
  let mineKicks = 0;
  let boulderKOs = 0;
  const kinds = new Map<string, number>();
  const zoneHurts = new Map<string, number>();
  const zoneDeaths = new Map<string, number>();
  const counters = new Map<string, number>();
  const chains: number[] = [];
  const times: number[] = [];
  const specialRuns: SpecialRun[] = [];
  for (const f of FRAMINGS) {
    SEEDS.forEach((seed, si) => {
      const v = VARIANTS[si % VARIANTS.length];
      const r = play(f, seed, { variant: v, bulletsOnly: false });
      runs++;
      for (const g of r.touched) touched.add(g);
      deaths.push(...r.deathsAt);
      water.push(...r.waterAt);
      chainMax = Math.max(chainMax, r.chain);
      hops += r.hops;
      slides += r.slides;
      dives += r.dives;
      for (const [k, n] of r.hopKinds) kinds.set(k, (kinds.get(k) ?? 0) + n);
      for (const [k, n] of r.zoneHurts) zoneHurts.set(k, (zoneHurts.get(k) ?? 0) + n);
      for (const [k, n] of r.zoneDeaths) zoneDeaths.set(k, (zoneDeaths.get(k) ?? 0) + n);
      for (const [k, n] of r.counters) counters.set(k, (counters.get(k) ?? 0) + n);
      chains.push(r.chain);
      specialRuns.push(r.specials);
      times.push(Math.round(r.time));
      const few = r.ok && (r.hops < 2 || r.slides + r.dives < 2);
      const noRide = r.ok && !r.beached;
      const ok = r.ok && !few && !noRide;
      console.log(
        `${ok ? 'PASS' : 'FAIL'} ${f.name.padEnd(16)} seed ${String(seed).padEnd(5)} ${v.name.padEnd(10)} ${r.msg.padEnd(10)} ` +
          `${r.time.toFixed(0)}s  deaths ${r.deaths}  hits ${r.hits}  water ${r.water}  kills ${r.kills}  captives ${r.captives}/3  ` +
          `chain ${r.chain}  hops ${r.hops}  slides ${r.slides}  dives ${r.dives}  punts ${r.punts}  duds ${r.duds}  cmdr ${r.commander}  score ${r.score}` +
          (r.skips ? `  SKIPPED ${r.skips}` : '') +
          (few ? '  (too few HOPs or BOOTs)' : '') +
          (noRide ? '  (did not ride the boat to the beach)' : ''),
      );
      console.log(`       ride ${r.rides} beached ${r.beached ? 'yes' : 'no'} rams ${r.rams}  log trap KOs ${r.logKOs}  mine kicks ${r.mineKicks}  boulder KOs ${r.boulderKOs}  shells ${r.shells} (hit by ${r.shellHits})  hurt by ${[...r.hazardHits].map(([k, n]) => `${k} ${n}`).join(', ') || '-'}`);
      rideRuns += r.beached ? 1 : 0;
      logKOs += r.logKOs;
      mineKicks += r.mineKicks;
      boulderKOs += r.boulderKOs;
      if (r.deathsAt.length || r.waterAt.length) console.log(`       deaths ${r.deathsAt.join(' ') || '-'}   water ${r.waterAt.join(' ') || '-'}`);
      if (!ok) failed++;
    });
  }

  console.log(`\nper zone over ${runs} runs (hearts lost / deaths): ${LEVEL1.zones.map((z) => `${z.id} ${zoneHurts.get(z.id) ?? 0}/${zoneDeaths.get(z.id) ?? 0}`).join('  ')}`);
  console.log(`run times ${times.join(' ')} s; best CHAIN per run ${chains.join(' ')}`);
  console.log(`round B counters: ${COUNTERS.map((k) => `${k} ${counters.get(k) ?? 0}`).join(', ')}`);
  console.log(`kills by kind: ${[...counters].filter(([k]) => k.startsWith('kills ')).map(([k, n]) => `${k.slice(6)} ${n}`).join(', ')}`);
  for (const l of specialsTable(specialRuns, true).lines) console.log(l);
  console.log('');

  const bo = play(FRAMINGS[2], 99, { variant: VARIANTS[0], bulletsOnly: true });
  console.log(`${bo.ok ? 'PASS' : 'FAIL'} bullets only (desktop, seed 99): ${bo.msg}  ${bo.time.toFixed(0)}s  deaths ${bo.deaths}  hits ${bo.hits}`);
  if (!bo.ok) failed++;

  for (const f of FRAMINGS) {
    const ud = unseenDeathTest(f, 7, [243.4, 264]);
    console.log(`${ud ? 'FAIL' : 'PASS'} ${f.name}: put down unseen at 243.4 and in the boss fight (264), the bot re-plans from the checkpoint and finishes${ud ? ': ' + ud : ''}`);
    if (ud) failed++;
  }

  const ct = captiveTouchTest();
  console.log(`${ct ? 'FAIL' : 'PASS'} captives: shots and blasts do nothing, a touch on the run frees${ct ? ': ' + ct : ''}`);
  if (ct) failed++;

  for (const f of FRAMINGS) {
    const fr = footRouteTest(f, 7);
    console.log(`${fr.ok ? 'PASS' : 'FAIL'} foot route, ${f.name}: ${fr.msg} in ${fr.time.toFixed(0)} s, water ${fr.water}, hits ${fr.hits}; stood on ${[...fr.landed].map(([k, n]) => `${k} ${n}`).join(', ')}`);
    if (!fr.ok) failed++;
  }
  const turned = logKOs > 0 && mineKicks > 0 && boulderKOs > 0;
  console.log(`${turned ? 'PASS' : 'FAIL'} obstacles turned on enemies: log trap KOs ${logKOs}, mine kicks ${mineKicks}, boulder KOs ${boulderKOs}; ${rideRuns}/${runs} runs rode the boat to the beach`);
  if (!turned) failed++;

  const d1 = play(FRAMINGS[0], 7, { variant: VARIANTS[0], bulletsOnly: false });
  const d2 = play(FRAMINGS[0], 7, { variant: VARIANTS[0], bulletsOnly: false });
  const det = d1.ticks === d2.ticks && d1.score === d2.score && d1.hits === d2.hits && d1.kills === d2.kills;
  console.log(`${det ? 'PASS' : 'FAIL'} deterministic (same seed twice: ${d1.ticks}/${d2.ticks} ticks, score ${d1.score}/${d2.score})`);
  if (!det) failed++;

  const reach = reachability(LEVEL1, (LEVEL1.arenas.find((a) => a.boss)?.x0 ?? 258) + 4);
  const lines: string[] = [];
  let missing = 0;
  LEVEL1.geo.forEach((g, i) => {
    if (g.kind === 'solid') return;
    const how = touched.has(i) ? 'bot' : reach.touched.has(i) ? `arc(${reach.touched.get(i)})` : OVERHEAD[g.id] ? 'overhead' : 'MISSING';
    if (how === 'MISSING') missing++;
    lines.push(`${g.id}:${how}`);
  });
  console.log(`\npieces (${LEVEL1.geo.filter((g) => g.kind !== 'solid').length} non-solid): ${lines.join('  ')}`);
  for (const [id, why] of Object.entries(OVERHEAD)) console.log(`  (${id}: overhead by design, ${why})`);
  const proven = LEVEL1.geo.filter((g, i) => g.kind !== 'solid' && reach.touched.has(i)).length;
  console.log(`jump-arc check: ${reach.sims} flights in ${reach.ms} ms; proves ${proven} pieces; end reachable without enemies: ${reach.goalWithoutHops}; dead ends: ${reach.softlocks.length ? reach.softlocks.map((s) => `y${s.y} ${s.x0.toFixed(1)}-${s.x1.toFixed(1)}`).join(', ') : 'none'}`);
  if (missing || !reach.goalWithoutHops || reach.softlocks.length) failed++;

  console.log(`\n${runs} runs: best chain ${chainMax}; HOPs ${hops} (${[...kinds].map(([k, n]) => `${k} ${n}`).join(', ')}); slides ${slides}; dives ${dives}`);
  console.log(`deaths: ${deaths.join(' ') || 'none'}`);
  console.log(`water falls: ${water.join(' ') || 'none'}`);
  if (failed) {
    console.error(`\n${failed} check(s) FAILED`);
    process.exit(1);
  }
  console.log('\nall checks passed');
}

if (typeof process !== 'undefined' && (process.argv?.[1] ?? '').replace(/\\/g, '/').endsWith('tools/sim/bot.ts')) main();
