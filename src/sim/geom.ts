import { FLOAT, GEO } from '../data/defs';
import { segBox } from './core';
import type { GeoDef, GeoKind, GeoRuntime, LevelDef } from './types';

export interface Body {
  x: number;
  y: number;
  vx: number;
  vy: number;
  w: number;
  h: number;
  grounded: boolean;
  dropT: number;
  on: number;
  rvx?: number;
  rvy?: number;
}

export interface Surf {
  kind: GeoKind;
  x0: number;
  x1: number;
  y: number;
  py: number;
  y0: number;
  dx: number;
  dy: number;
  on: boolean;
  heroOnly: boolean;
  blocksShots: boolean;
  geo: number;
  vx: number;
  vy: number;
}

interface MoveResult {
  hitWall: boolean;
  landed: boolean;
  surf: number;
  bounced: number;
  bumped: boolean;
  platform: number;
}

const EPS = 0.002;
const STEP = 0.13;

interface MoveDef {
  ax: number;
  ay: number;
  bx: number;
  by: number;
  w: number;
  travel: number;
  pause: number;
  period: number;
}

export class Geometry {
  readonly length: number;
  readonly geo: GeoRuntime[] = [];
  readonly defs: GeoDef[];
  readonly surfs: Surf[] = [];
  readonly ground: { x0: number; x1: number }[];
  readonly water: { x0: number; x1: number }[];
  readonly res: MoveResult = { hitWall: false, landed: false, surf: -1, bounced: -1, bumped: false, platform: -1 };
  private readonly moves: (MoveDef | null)[] = [];
  clock = 0;
  dt = 1 / 60;
  private readonly floatPer: number[] = [];
  private readonly floatPh: number[] = [];
  readonly dip: number[] = [];
  readonly load: boolean[] = [];

  constructor(level: LevelDef) {
    this.length = level.length;
    this.defs = level.geo;
    this.ground = level.ground.map((g) => ({ x0: g.x0, x1: g.x1 })).sort((a, b) => a.x0 - b.x0);
    this.water = level.water.map((g) => ({ x0: g.x0, x1: g.x1 }));
    level.geo.forEach((d, i) => {
      const y0 = d.kind === 'solid' ? (d.h !== undefined ? d.y - d.h : d.y > 0.01 ? 0 : d.y - GEO.pierDepth) : d.y;
      this.geo.push({
        x0: d.x0,
        x1: d.x1,
        y: d.y,
        state: 'idle',
        t: 0,
        id: d.id,
        kind: d.kind,
        art: d.art,
        support: d.support,
        y0,
        px0: d.x0,
        py: d.y,
        vx: 0,
        vy: 0,
        on: true,
      });
      this.surfs.push({
        kind: d.kind,
        x0: d.x0,
        x1: d.x1,
        y: d.y,
        py: d.y,
        y0,
        dx: 0,
        dy: 0,
        on: true,
        heroOnly: false,
        blocksShots: d.kind === 'solid',
        geo: i,
        vx: 0,
        vy: 0,
      });
      if (d.kind === 'moving' && d.to) {
        const dx = d.to.x - d.x0;
        const dy = d.to.y - d.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        const travel = dist / Math.max(0.1, d.speed ?? GEO.moveSpeed);
        const pause = d.pause ?? GEO.movePause;
        this.moves.push({ ax: d.x0, ay: d.y, bx: d.to.x, by: d.to.y, w: d.x1 - d.x0, travel, pause, period: 2 * (travel + pause) });
      } else this.moves.push(null);
      const floats = d.support === 'float';
      this.floatPer.push(floats ? FLOAT.period : 0);
      this.floatPh.push(floats ? (d.x0 * 0.35) % (Math.PI * 2) : 0);
      this.dip.push(0);
    });
    this.placeMoving(0);
    for (const s of this.surfs) s.py = s.y;
    for (const g of this.geo) {
      g.px0 = g.x0;
      g.py = g.y;
    }
  }

  syncFrom(o: Geometry): void {
    this.clock = o.clock;
    for (let i = 0; i < o.surfs.length; i++) {
      const a = o.surfs[i];
      let b = this.surfs[i];
      if (!b) {
        b = { ...a };
        this.surfs.push(b);
      }
      b.kind = a.kind;
      b.x0 = a.x0;
      b.x1 = a.x1;
      b.y = a.y;
      b.py = a.py;
      b.y0 = a.y0;
      b.dx = a.dx;
      b.dy = a.dy;
      b.on = a.on;
      b.heroOnly = a.heroOnly;
      b.blocksShots = a.blocksShots;
      b.geo = a.geo;
      b.vx = a.vx;
      b.vy = a.vy;
    }
    this.surfs.length = o.surfs.length;
    for (let i = 0; i < o.geo.length; i++) Object.assign(this.geo[i], o.geo[i]);
    for (let i = 0; i < o.dip.length; i++) this.dip[i] = o.dip[i];
    this.load.length = 0;
    this.dt = o.dt;
    this.fell.length = 0;
  }

  addSurf(kind: GeoKind, x0: number, x1: number, y0: number, y1: number, heroOnly: boolean, blocksShots: boolean): Surf {
    const s: Surf = { kind, x0, x1, y: y1, py: y1, y0, dx: 0, dy: 0, on: true, heroOnly, blocksShots, geo: -1, vx: 0, vy: 0 };
    this.surfs.push(s);
    return s;
  }

  place(s: Surf, x0: number, y: number, dt: number): void {
    const w = s.x1 - s.x0;
    const h = s.y - s.y0;
    s.dx += x0 - s.x0;
    s.dy += y - s.y;
    s.vx = (x0 - s.x0) / Math.max(1e-6, dt);
    s.vy = (y - s.y) / Math.max(1e-6, dt);
    s.x0 = x0;
    s.x1 = x0 + w;
    s.y = y;
    s.y0 = y - h;
  }

  extrapolate = false;

  movingAt(i: number, t: number, out: { x: number; y: number }): { x: number; y: number } {
    const m = this.moves[i];
    if (!m) {
      out.x = this.defs[i].x0;
      out.y = this.defs[i].y;
      return out;
    }
    let u = t % m.period;
    if (u < 0) u += m.period;
    let k: number;
    if (u < m.pause) k = 0;
    else if (u < m.pause + m.travel) k = ease((u - m.pause) / m.travel);
    else if (u < 2 * m.pause + m.travel) k = 1;
    else k = 1 - ease((u - 2 * m.pause - m.travel) / m.travel);
    out.x = m.ax + (m.bx - m.ax) * k;
    out.y = m.ay + (m.by - m.ay) * k;
    return out;
  }

  private readonly tmp = { x: 0, y: 0 };

  floatOff(i: number, t: number): number {
    const per = this.floatPer[i];
    if (!per) return 0;
    return FLOAT.bob * Math.sin((t / per) * Math.PI * 2 + this.floatPh[i]) - this.dip[i];
  }

  mark(i: number): void {
    if (i >= 0) this.load[i] = true;
  }

  private placeMoving(t: number): void {
    for (let i = 0; i < this.moves.length; i++) {
      const m = this.moves[i];
      if (!m) continue;
      const p = this.movingAt(i, t, this.tmp);
      const s = this.surfs[i];
      const y = p.y + this.floatOff(i, t);
      s.dx = p.x - s.x0;
      s.dy = y - s.y;
      s.x0 = p.x;
      s.x1 = p.x + m.w;
      s.y = y;
      s.y0 = y;
      const g = this.geo[i];
      g.x0 = s.x0;
      g.x1 = s.x1;
      g.y = s.y;
    }
  }

  update(dt: number): void {
    for (const s of this.surfs) {
      s.py = s.y;
      s.dx = 0;
      s.dy = 0;
    }
    for (const g of this.geo) {
      g.px0 = g.x0;
      g.py = g.y;
    }
    this.clock += dt;
    this.dt = dt;
    for (let i = 0; i < this.geo.length; i++) {
      if (!this.floatPer[i]) continue;
      const want = this.load[i] && this.geo[i].state !== 'fallen' ? FLOAT.dip : 0;
      const d0 = this.dip[i];
      this.dip[i] = d0 < want ? Math.min(want, d0 + FLOAT.dipRate * dt) : Math.max(want, d0 - FLOAT.dipRate * dt);
    }
    this.placeMoving(this.clock);
    if (this.extrapolate) {
      for (let i = this.geo.length; i < this.surfs.length; i++) {
        const s = this.surfs[i];
        if (!s.on || (s.vx === 0 && s.vy === 0)) continue;
        s.dx = s.vx * dt;
        s.dy = s.vy * dt;
        s.x0 += s.dx;
        s.x1 += s.dx;
        s.y += s.dy;
        s.y0 += s.dy;
      }
    }
    for (let i = 0; i < this.geo.length; i++) {
      const g = this.geo[i];
      const d = this.defs[i];
      if (this.floatPer[i] && !this.moves[i] && g.state !== 'fallen') {
        const s = this.surfs[i];
        const y = d.y + this.floatOff(i, this.clock);
        s.dy = y - s.y;
        s.y = y;
        if (s.kind !== 'solid') s.y0 = y;
        g.y = y;
      }
      g.vx = this.surfs[i].dx / dt;
      g.vy = this.surfs[i].dy / dt;
      if (g.state === 'idle') continue;
      g.t += dt;
      if (g.state === 'squash') {
        if (g.t >= GEO.squashTime) {
          g.state = 'idle';
          g.t = 0;
        }
      } else if (g.state === 'shake') {
        if (g.t >= GEO.crumbleShake) {
          g.state = 'fallen';
          g.t = 0;
          g.on = false;
          this.surfs[i].on = false;
          this.fell.push(i);
        }
      } else if (g.state === 'fallen') {
        if (g.t < 1) {
          g.vy = -GEO.crumbleFall * g.t;
          g.y = d.y - 0.5 * GEO.crumbleFall * g.t * g.t;
        }
        if (g.t >= GEO.crumbleReturn) {
          g.state = 'idle';
          g.t = 0;
          g.y = g.py = d.y;
          g.vy = 0;
          g.on = true;
          this.surfs[i].on = true;
          this.surfs[i].y = this.surfs[i].py = d.y;
          this.dip[i] = 0;
        }
      }
    }
  }

  readonly fell: number[] = [];

  touch(i: number): boolean {
    if (i < 0 || i >= this.geo.length) return false;
    const g = this.geo[i];
    if (g.kind !== 'crumble' || g.state !== 'idle') return false;
    g.state = 'shake';
    g.t = 0;
    return true;
  }

  squash(i: number): void {
    if (i < 0 || i >= this.geo.length) return;
    const g = this.geo[i];
    g.state = 'squash';
    g.t = 0;
  }

  carry(b: Body): void {
    b.rvx = 0;
    b.rvy = 0;
    if (!b.grounded || b.on < 0) return;
    const s = this.surfs[b.on];
    if (!s || !s.on) {
      b.grounded = false;
      b.on = -1;
      return;
    }
    if (s.dx !== 0 || s.dy !== 0) {
      b.x += s.dx;
      b.y = s.y;
    }
    b.rvx = s.dx / this.dt;
    b.rvy = s.dy / this.dt;
  }

  unstick(b: Body, isHero: boolean): boolean {
    const hw = b.w * 0.5;
    let moved = false;
    for (const s of this.surfs) {
      if (s.kind !== 'solid' || !s.on || (s.heroOnly && !isHero)) continue;
      if (b.x + hw <= s.x0 + EPS || b.x - hw >= s.x1 - EPS || b.y >= s.y - EPS || b.y + b.h <= s.y0 + EPS) continue;
      if (b.y > (s.y0 + s.y) * 0.5 || s.y - b.y < 0.35) {
        b.y = s.y;
        b.vy = Math.max(0, b.vy);
      } else if (b.x < (s.x0 + s.x1) * 0.5) b.x = s.x0 - hw - EPS;
      else b.x = s.x1 + hw + EPS;
      moved = true;
    }
    return moved;
  }

  groundAt(x: number, grace = 0): boolean {
    for (const g of this.ground) if (x >= g.x0 - grace && x <= g.x1 + grace) return true;
    return false;
  }

  pit(x: number): boolean {
    return !this.groundAt(x, 0);
  }

  waterAt(x: number): boolean {
    for (const g of this.water) if (x >= g.x0 && x <= g.x1) return true;
    return false;
  }

  supportY(x: number, y: number, withPlatforms = true): number {
    let best = this.groundAt(x, 0) ? 0 : GEO.waterY;
    for (const s of this.surfs) {
      if (!s.on || s.heroOnly) continue;
      if (s.kind !== 'solid' && !withPlatforms) continue;
      if (x < s.x0 - (s.kind === 'solid' ? 0 : GEO.ledge) || x > s.x1 + (s.kind === 'solid' ? 0 : GEO.ledge)) continue;
      if (s.y <= y + 0.05 && s.y > best) best = s.y;
    }
    return best;
  }

  staticSupportY(x: number, y: number): number {
    let best = this.groundAt(x, 0) ? 0 : -1e9;
    for (let i = 0; i < this.surfs.length; i++) {
      const s = this.surfs[i];
      if (s.geo < 0 || (s.kind !== 'solid' && s.kind !== 'oneway')) continue;
      if (x < s.x0 || x > s.x1) continue;
      if (s.y <= y + 0.05 && s.y > best) best = s.y;
    }
    return best;
  }

  surfAt(x: number, y: number): number {
    for (let i = 0; i < this.surfs.length; i++) {
      const s = this.surfs[i];
      if (!s.on || s.heroOnly) continue;
      if (Math.abs(s.y - y) < 0.06 && x >= s.x0 - GEO.ledge && x <= s.x1 + GEO.ledge) return i;
    }
    return -1;
  }

  safe(i: number): boolean {
    if (i < 0) return true;
    const s = this.surfs[i];
    return s.geo >= 0 && (s.kind === 'solid' || s.kind === 'oneway');
  }

  walkSpan(x: number, y: number, out: { x0: number; x1: number }): { x0: number; x1: number } {
    const step = 0.25;
    const at = (xx: number): boolean => Math.abs(this.supportY(xx, y + 0.02) - y) < 0.06 && !this.wallAt(xx, y);
    let a = x;
    let b = x;
    for (let i = 0; i < 120 && at(a - step); i++) a -= step;
    for (let i = 0; i < 120 && at(b + step); i++) b += step;
    out.x0 = a;
    out.x1 = b;
    return out;
  }

  wallAt(x: number, y: number): boolean {
    for (const s of this.surfs) {
      if (!s.on || s.heroOnly || s.kind !== 'solid') continue;
      if (x > s.x0 && x < s.x1 && s.y0 < y + 0.8 && s.y > y + 0.1) return true;
    }
    return false;
  }

  move(b: Body, dt: number, isHero: boolean, platforms = true): MoveResult {
    const r = this.res;
    r.hitWall = false;
    r.landed = false;
    r.surf = -1;
    r.platform = -1;
    r.bounced = -1;
    r.bumped = false;
    const hw = b.w * 0.5;
    const ox = b.x;
    let oy = b.y;
    const ride = b.grounded ? b.on : -1;
    b.x += b.vx * dt;
    for (let i = 0; i < this.surfs.length; i++) {
      const s = this.surfs[i];
      if (s.kind !== 'solid' || !s.on || (s.heroOnly && !isHero)) continue;
      if (b.y >= s.y - EPS || b.y + b.h <= s.y0 + EPS) continue;
      if (b.x + hw <= s.x0 || b.x - hw >= s.x1) continue;
      if (b.grounded && s.y - b.y < STEP && b.vy <= 0) {
        if (b.x + hw * 0.8 > s.x0 && b.x - hw * 0.8 < s.x1) b.y = oy = s.y;
        continue;
      }
      if (ox + hw <= s.x0 + EPS) b.x = s.x0 - hw;
      else if (ox - hw >= s.x1 - EPS) b.x = s.x1 + hw;
      else b.x = ox < (s.x0 + s.x1) * 0.5 ? s.x0 - hw : s.x1 + hw;
      b.vx = 0;
      r.hitWall = true;
    }
    b.y += b.vy * dt;
    const was = b.grounded;
    b.grounded = false;
    if (b.vy <= 0) {
      let floor = -1e9;
      let surf = -1;
      const grace = isHero ? GEO.ledge : 0;
      if (b.y <= 0 && oy >= -EPS && this.groundAt(b.x, grace)) floor = 0;
      for (let i = 0; i < this.surfs.length; i++) {
        const s = this.surfs[i];
        if (!s.on || (s.heroOnly && !isHero)) continue;
        if (s.kind === 'solid') {
          if (oy >= (i === ride ? s.y : s.py) - EPS && b.y <= s.y && b.x + hw * 0.8 > s.x0 && b.x - hw * 0.8 < s.x1 && s.y > floor) {
            floor = s.y;
            surf = i;
          }
        } else {
          if (!platforms || b.dropT > 0) continue;
          if (oy >= (i === ride ? s.y : s.py) - (was ? STEP : EPS) && b.y <= s.y && b.x >= s.x0 - GEO.ledge && b.x <= s.x1 + GEO.ledge && s.y > floor) {
            floor = s.y;
            surf = i;
          }
        }
      }
      if (floor > -1e8) {
        b.y = floor;
        r.surf = surf;
        r.platform = surf;
        if (surf >= 0 && this.surfs[surf].kind === 'bouncer') {
          b.vy = GEO.bounce;
          b.grounded = false;
          b.on = -1;
          r.bounced = surf;
          this.squash(this.surfs[surf].geo);
        } else {
          b.vy = 0;
          b.grounded = true;
          b.on = surf;
          r.landed = !was;
        }
      } else b.on = -1;
    } else {
      b.on = -1;
      for (let i = 0; i < this.surfs.length; i++) {
        const s = this.surfs[i];
        if (s.kind !== 'solid' || !s.on || (s.heroOnly && !isHero)) continue;
        if (oy + b.h <= s.y0 + EPS && b.y + b.h > s.y0 && b.x + hw > s.x0 && b.x - hw < s.x1) {
          if (isHero && b.x + hw - s.x0 < GEO.corner && !this.blockedAt(s.x0 - hw - 0.01, b.y, b.h, hw)) {
            b.x = s.x0 - hw - 0.01;
            continue;
          }
          if (isHero && s.x1 - (b.x - hw) < GEO.corner && !this.blockedAt(s.x1 + hw + 0.01, b.y, b.h, hw)) {
            b.x = s.x1 + hw + 0.01;
            continue;
          }
          b.y = s.y0 - b.h;
          b.vy = 0;
          r.bumped = true;
        }
      }
    }
    if (!b.grounded && (b.rvx || b.rvy) && r.bounced < 0) {
      b.vx += b.rvx ?? 0;
      if (!r.bumped) b.vy += b.rvy ?? 0;
    }
    b.rvx = 0;
    b.rvy = 0;
    return r;
  }

  private blockedAt(x: number, y: number, h: number, hw: number): boolean {
    for (const s of this.surfs) {
      if (s.kind !== 'solid' || !s.on) continue;
      if (y < s.y && y + h > s.y0 && x + hw > s.x0 && x - hw < s.x1) return true;
    }
    return false;
  }

  shotBlocked(x0: number, y0: number, x1: number, y1: number): number {
    let best = -1;
    if (y1 < 0 && y0 >= 0) {
      const t = y0 > 0 ? y0 / (y0 - y1) : 0;
      const gx = x0 + (x1 - x0) * t;
      if (this.groundAt(gx)) best = t;
    }
    if (best < 0 && y1 < GEO.waterY && y0 >= GEO.waterY) best = (y0 - GEO.waterY) / Math.max(1e-6, y0 - y1);
    for (const s of this.surfs) {
      if (!s.on || !s.blocksShots) continue;
      const t = segBox(x0, y0, x1, y1, s.x0, s.y0, s.x1, s.y);
      if (t >= 0 && (best < 0 || t < best)) best = t;
    }
    return best;
  }

  clear(x0: number, y0: number, x1: number, y1: number): boolean {
    for (const s of this.surfs) {
      if (!s.on || !s.blocksShots) continue;
      if (segBox(x0, y0, x1, y1, s.x0, s.y0, s.x1, s.y) >= 0) return false;
    }
    return true;
  }
}

function ease(k: number): number {
  return k * k * (3 - 2 * k);
}
