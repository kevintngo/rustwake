import { BOOT, DT, GEO, HERO, HOP } from '../../src/data/defs';
import { Geometry, type Body } from '../../src/sim/geom';
import type { LevelDef } from '../../src/sim/types';

const DEG = Math.PI / 180;

export interface Pad {
  x: number;
  top: number;
  hw: number;
  id: number;
  used: boolean;
  stays?: boolean;
}

export interface FlightIn {
  x: number;
  y: number;
  vx: number;
  vy: number;
  grounded: boolean;
  on: number;
  coyote: number;
  cut: boolean;
  airBoot: boolean;
  mx: number;
  mx2: number;
  switchAt: number;
  jump: boolean;
  jumpAt: number;
  hold: number;
  drop: boolean;
  dive: boolean;
  jumpAgo: number;
  maxTicks: number;
  lo: number;
  hi: number;
}

export interface Landing {
  landed: boolean;
  water: boolean;
  surf: number;
  geo: number;
  x: number;
  y: number;
  ticks: number;
  pad: number;
  touched: number[];
  apex: number;
}

export function flightIn(): FlightIn {
  return {
    x: 0,
    y: 0,
    vx: 0,
    vy: 0,
    grounded: true,
    on: -1,
    coyote: 0,
    cut: false,
    airBoot: true,
    mx: 0,
    mx2: 0,
    switchAt: 1e9,
    jump: false,
    jumpAt: 0,
    hold: 0,
    drop: false,
    dive: false,
    jumpAgo: 99,
    maxTicks: 180,
    lo: -1e9,
    hi: 1e9,
  };
}

function approach(v: number, t: number, d: number): number {
  return v < t ? Math.min(t, v + d) : Math.max(t, v - d);
}

export class Predictor {
  readonly geo: Geometry;
  readonly pads: Pad[] = [];
  private readonly b: Body = { x: 0, y: 0, vx: 0, vy: 0, w: HERO.w, h: HERO.h, grounded: true, dropT: 0, on: -1 };
  readonly out: Landing = { landed: false, water: false, surf: -1, geo: -1, x: 0, y: 0, ticks: 0, pad: -2, touched: [], apex: 0 };

  constructor(level: LevelDef) {
    this.geo = new Geometry(level);
    this.geo.extrapolate = true;
  }

  sync(from: Geometry): void {
    this.geo.syncFrom(from);
  }

  run(p: FlightIn, src: Geometry | null): Landing {
    if (src) this.geo.syncFrom(src);
    for (const pad of this.pads) pad.used = false;
    const g = this.geo;
    const b = this.b;
    const o = this.out;
    b.x = p.x;
    b.y = p.y;
    b.vx = p.vx;
    b.vy = p.vy;
    b.h = HERO.h;
    b.grounded = p.grounded;
    b.on = p.on;
    b.dropT = 0;
    let coyote = p.coyote;
    let cut = p.cut;
    let buffer = 0;
    let jumpAgo = p.jumpAgo;
    let air = !p.grounded;
    let diving = false;
    let diveT = 0;
    o.landed = false;
    o.water = false;
    o.surf = -1;
    o.geo = -1;
    o.pad = -2;
    o.touched.length = 0;
    o.apex = b.y;
    for (let t = 0; t < p.maxTicks; t++) {
      g.update(DT);
      g.carry(b);
      const pressed = p.jump && t === p.jumpAt;
      const held = p.jump ? t >= p.jumpAt && t < p.jumpAt + p.hold : t < p.hold;
      jumpAgo = pressed ? 0 : jumpAgo + DT;
      const mx = t < p.switchAt ? p.mx : p.mx2;
      if (pressed) buffer = HERO.buffer;
      else if (buffer > 0) buffer -= DT;
      if (b.dropT > 0) b.dropT -= DT;
      const onPlat = b.grounded && b.on >= 0 && g.surfs[b.on].kind !== 'solid';
      if (t === 0 && p.drop && onPlat) {
        b.dropT = HERO.dropThrough;
        b.grounded = false;
        b.on = -1;
        buffer = 0;
        b.y -= 0.02;
        b.vy = -1;
        air = true;
      }
      if (t === 0 && p.dive && !b.grounded && p.airBoot) {
        const dir = mx >= 0 ? 1 : -1;
        diving = true;
        diveT = 0;
        b.vx = dir * BOOT.diveSpeed * Math.cos(BOOT.diveDeg * DEG);
        b.vy = -BOOT.diveSpeed * Math.sin(BOOT.diveDeg * DEG);
      }
      if (diving) diveT += DT;
      else {
        const target = mx * HERO.run;
        const acc = b.grounded ? (mx === 0 || Math.sign(target) !== Math.sign(b.vx) ? HERO.stopGround : HERO.accGround) : HERO.accAir;
        b.vx = approach(b.vx, target, acc * DT);
      }
      if (buffer > 0 && (b.grounded || coyote > 0) && !diving && !(p.drop && onPlat)) {
        b.vy = HERO.launch;
        b.grounded = false;
        b.on = -1;
        coyote = 0;
        buffer = 0;
        cut = false;
        air = true;
      }
      if (!held && !pressed && b.vy > 0 && !cut) {
        b.vy *= HERO.cut;
        cut = true;
      }
      if (!diving) {
        b.vy -= HERO.gravity * (b.vy < 0 ? HERO.fallMul : 1) * DT;
        if (b.vy < -HERO.maxFall) b.vy = -HERO.maxFall;
      }
      const fallV = b.vy;
      const py = b.y;
      const r = g.move(b, DT, true);
      if (r.bounced >= 0) {
        b.vy = held ? GEO.bounceHeld : GEO.bounce;
        cut = !held;
        diving = false;
        air = true;
        o.touched.push(g.surfs[r.bounced].geo);
      }
      if (r.landed && diving) {
        diving = false;
        b.vx *= 0.3;
      }
      if (diving && (r.hitWall || r.bumped || diveT > BOOT.diveMax)) {
        diving = false;
        b.vx *= 0.2;
      }
      if (b.grounded) {
        coyote = HERO.coyote;
        if (b.on >= 0) g.touch(g.surfs[b.on].geo);
      } else {
        air = true;
        if (coyote > 0) coyote -= DT;
      }
      if (b.y + b.h > GEO.ceiling) {
        b.y = GEO.ceiling - b.h;
        if (b.vy > 0) b.vy = 0;
      }
      if (b.x < p.lo) {
        b.x = p.lo;
        if (b.vx < 0) b.vx = 0;
      }
      if (b.x > p.hi) {
        b.x = p.hi;
        if (b.vx > 0) b.vx = 0;
      }
      if (b.y > o.apex) o.apex = b.y;
      if (b.y < GEO.waterY) {
        o.water = true;
        o.x = b.x;
        o.y = b.y;
        o.ticks = t + 1;
        return o;
      }
      if (!b.grounded && (fallV < HOP.minFall || diving)) {
        for (const pad of this.pads) {
          if (pad.used || Math.abs(b.x - pad.x) > pad.hw + HOP.sideGrace) continue;
          if (py >= pad.top - HOP.band && b.y <= pad.top + HOP.band) {
            if (!pad.stays) pad.used = true;
            const tall = diving || held || jumpAgo < HOP.heldWindow;
            b.y = Math.max(b.y, pad.top);
            b.vy = tall ? HOP.bounceHeld : HOP.bounce;
            cut = !tall;
            diving = false;
            if (o.pad === -2) o.pad = pad.id;
            break;
          }
        }
      }
      if (b.grounded && air) {
        o.landed = true;
        o.surf = b.on;
        o.geo = b.on >= 0 ? g.surfs[b.on].geo : -1;
        if (o.geo >= 0) o.touched.push(o.geo);
        o.x = b.x;
        o.y = b.y;
        o.ticks = t + 1;
        return o;
      }
    }
    o.landed = b.grounded;
    o.surf = b.on;
    o.geo = b.on >= 0 ? g.surfs[b.on].geo : -1;
    o.x = b.x;
    o.y = b.y;
    o.ticks = p.maxTicks;
    return o;
  }
}
