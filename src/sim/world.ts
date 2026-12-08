import { ARENA_HOLD, BAZOOKA, BOSS, CAMERA, CHAIN, CRATE, DT, FEEL, FRAME, GEO, GRENADE, HERO, WORLD, ENEMY_BULLET, enemyBulletSpeed, ENGAGE_FRAC, AMMO, SCORE, SPECIALS } from '../data/defs';
import { EventQueue, Rng, clamp } from './core';
import { Geometry, type Surf } from './geom';
import {
  Boss,
  Captive,
  EShot,
  Enemy,
  Hazard,
  Hero,
  Pickup,
  Prop,
  ScrapWave,
  Shot,
  Vehicle,
  type ScrollState,
  type StreamState,
  type BossMeter,
  type GeoRuntime,
  type HintIcon,
  type HintRuntime,
  type InputFrame,
  type LevelDef,
  type SpawnDef,
} from './types';
import { updateHero } from './hero';
import { initEnemy, releaseEnemy, updateEnemies } from './enemies';
import { updateShots, updateEShots } from './shots';
import { clearArcs, updateArcs } from './arc';
import { initProps, spawnPickup, updateCaptives, updateScrap, updatePickups, updateProps } from './props';
import { resetBoss, startBoss, updateBoss } from './boss';
import { hazardMotion, initHazards, nearestLog, placeSandbags, resetHazards, updateHazards, type DriftLane } from './hazards';
import { initVehicles, rescueBoat, updateVehicles, vehicleMotion } from './vehicles';
import type { L2State } from './l2/types';
import { initL2, l2CamY, respawnL2 } from './l2/l2';
import type { L3State } from './l3/types';
import { anvilCamera, initL3, l3Hero, l3Motion, l3Respawn, lateL3, updateL3 } from './l3';

const CALM = { ...CAMERA, ...CAMERA.calm };
const JUMP_APEX = (HERO.launch * HERO.launch) / (2 * HERO.gravity);

interface Camera {
  x: number;
  px: number;
  v: number;
  y: number;
  py: number;
  vy: number;
  w: number;
  top: number;
  h: number;
  lead: number;
  rest: number;
  maxX: number;
  portrait: boolean;
}

interface Pending {
  def: SpawnDef;
  t: number;
  wave: number;
  active: boolean;
}

type Phase = 'play' | 'victory' | 'done';

type GeoList = GeoRuntime[] & {
  supportY(x: number, y: number, withPlatforms?: boolean): number;
};

export class World {
  readonly level: LevelDef;
  readonly phys: Geometry;
  readonly geo: GeoList;
  readonly rng: Rng;
  readonly events = new EventQueue();
  readonly hero = new Hero();
  readonly enemies: Enemy[] = [];
  readonly shots: Shot[] = [];
  readonly eshots: EShot[] = [];
  readonly props: Prop[] = [];
  readonly captives: Captive[] = [];
  readonly pickups: Pickup[] = [];
  readonly hazards: Hazard[] = [];
  readonly driftLanes: DriftLane[] = [];
  readonly scrap: ScrapWave[] = [];
  readonly vehicles: Vehicle[] = [];
  readonly arcs: { pts: [number, number][]; t: number; seed: number }[] = [];
  readonly zaps: { x0: number; x1: number; y: number; t: number }[] = [];
  readonly scroll: ScrollState = { on: false, v: 0, x0: 0, x1: 0 };
  scrollDx = 0;
  readonly stream: StreamState = { on: false, v: 0, s: 0, left: Infinity };
  gateOpen = false;
  l2: L2State | null = null;
  l3: L3State | null = null;
  readonly meter: BossMeter = { on: false, frac: 0 };
  readonly vehicleDone: boolean[] = [];
  rideHint: HintRuntime | null = null;
  rideAway = 0;
  readonly boss = new Boss();
  readonly cam: Camera = { x: 0, px: 0, v: 0, y: 0, py: 0, vy: 0, w: 15, top: 6, h: 7.5, lead: 0.38, rest: 0.38, maxX: 0, portrait: false };
  readonly nestSolids: Surf[] = [];
  readonly hintsDone = { hop: false, boot: false, ride: false };
  readonly hints: HintRuntime[];
  hopCount = 0;
  bootCount = 0;
  puntCount = 0;
  readonly chain = { n: 0, t: 0 };
  bestChain = 0;

  ticks = 0;
  time = 0;
  elapsed = 0;
  hitstop = 0;
  slowmo = 0;
  phase: Phase = 'play';
  phaseT = 0;

  readonly triggerDone: boolean[];
  private readonly pending: Pending[] = [];
  arena = -1;
  arenaWave = -1;
  arenaT = 0;
  readonly arenaCleared: boolean[];
  checkpoint: number;
  lockX0 = 0;
  lockX1 = 0;

  score = 0;
  combo = 0;
  comboT = 0;
  bestCombo = 0;
  kills = 0;
  hitsTaken = 0;
  captivesFreed = 0;
  deaths = 0;
  waterFalls = 0;
  private nextId = 1;

  bulletSpeed = 7.5;
  engage = 8;

  constructor(level: LevelDef, seed = 7) {
    this.level = level;
    this.phys = new Geometry(level);
    const list = this.phys.geo as GeoList;
    list.supportY = (x: number, y: number, withPlatforms = true): number => this.phys.supportY(x, y, withPlatforms);
    this.geo = list;
    this.hints = level.hints.map((h) => ({
      x: h.x,
      y: h.y,
      icon: h.icon,
      on: true,
      prop: h.target?.prop === undefined ? -1 : level.props.findIndex((d) => Math.abs(d.x - h.target!.prop!) < 0.01),
      trig: h.target?.trigger === undefined ? -1 : level.triggers.findIndex((t) => Math.abs(t.at - h.target!.trigger!) < 0.01),
      used: false,
    }));
    this.rng = new Rng(seed);
    this.triggerDone = level.triggers.map(() => false);
    this.arenaCleared = level.arenas.map(() => false);
    this.checkpoint = level.start;
    for (let i = 0; i < 48; i++) this.enemies.push(new Enemy());
    for (let i = 0; i < 120; i++) this.shots.push(new Shot());
    for (let i = 0; i < 64; i++) this.eshots.push(new EShot());
    for (let i = 0; i < 64; i++) this.pickups.push(new Pickup());
    for (let i = 0; i < 6; i++) this.scrap.push(new ScrapWave());
    for (let i = 0; i < 40; i++) this.pending.push({ def: { k: 'rifleman' }, t: 0, wave: -1, active: false });
    initProps(this);
    initHazards(this);
    initVehicles(this);
    if (level.id === 'l3') this.l3 = initL3(this);
    if (level.id === 'l2') this.l2 = initL2(this);
    for (const m of level.medals ?? []) {
      spawnPickup(this, 'medal', m[0], m[1], 0, 0);
      const p = this.pickups.find((q) => q.active && q.x === m[0] && q.y === m[1]);
      if (p) {
        p.grounded = true;
        p.age = 1;
      }
    }
    const h = this.hero;
    h.kind = 'hero';
    h.active = true;
    h.w = HERO.w;
    h.h = HERO.h;
    h.hp = HERO.hearts;
    h.grenades = GRENADE.start;
    h.x = h.px = level.start;
    h.y = h.py = this.phys.staticSupportY(level.start, GEO.ceiling);
    h.grounded = true;
    h.safeX = h.x;
    h.safeY = h.y;
    h.anim = 'idle';
    this.boss.kind = 'boss';
    this.setView(15, 6, false);
    this.cam.x = this.cam.px = this.cam.maxX = this.camT = clamp(level.start - this.cam.rest * this.cam.w, 0, level.length - this.cam.w);
    this.cam.y = this.cam.py = this.camBase();
    this.camHX = h.x;
  }

  setView(w: number, top: number, portrait: boolean): void {
    const c = this.cam;
    c.w = w;
    c.top = top;
    c.h = top / FRAME.groundFrac;
    c.portrait = portrait;
    c.rest = portrait ? 0.3 : 0.38;
    this.bulletSpeed = enemyBulletSpeed(w);
    this.engage = ENGAGE_FRAC * w;
    c.x = clamp(c.x, 0, Math.max(0, this.level.length - w));
    c.y = clamp(c.y, this.camBase(), this.camMaxY());
  }

  camBase(): number {
    return this.cam.top - this.cam.h;
  }

  private camMaxY(): number {
    return Math.max(this.camBase(), GEO.ceiling - this.cam.h);
  }

  get camRight(): number {
    return this.cam.x + this.cam.w;
  }

  get camTop(): number {
    return this.cam.y + this.cam.h;
  }

  inView(x: number, margin = 1): boolean {
    return x > this.cam.x + margin && x < this.cam.x + this.cam.w - margin;
  }

  holdArena(): boolean {
    return this.arena >= 0 && !this.cam.portrait;
  }

  holdLo(m: number): number {
    return this.cam.x + (this.holdArena() ? Math.max(m, ARENA_HOLD.l + ARENA_HOLD.pad) : m);
  }

  holdHi(m: number): number {
    return this.cam.x + this.cam.w - (this.holdArena() ? Math.max(m, ARENA_HOLD.r + ARENA_HOLD.pad) : m);
  }

  holdOk(e: Enemy): boolean {
    if (e.hold || !this.holdArena()) return true;
    return e.x >= this.cam.x + ARENA_HOLD.l && e.x <= this.cam.x + this.cam.w - ARENA_HOLD.r;
  }

  inViewY(y: number, h = 1.4): boolean {
    return y + h * 0.6 > this.cam.y && y + 0.3 < this.cam.y + this.cam.h;
  }

  newId(): number {
    return this.nextId++;
  }

  get roadV(): number {
    return this.stream.on ? -this.stream.v : 0;
  }

  supportY(x: number, y: number, withPlatforms = true): number {
    return this.phys.supportY(x, y, withPlatforms);
  }

  step(inp: InputFrame): void {
    this.ticks++;
    if (this.hitstop > 0) {
      this.hitstop -= DT;
      this.updateCamera(DT, true);
      return;
    }
    let scale = 1;
    if (this.slowmo > 0) {
      this.slowmo -= DT;
      scale = BOSS.slowmoScale;
    }
    const dt = DT * scale;
    this.time += dt;
    if (this.phase === 'play') this.elapsed += DT;
    else this.phaseT += DT;

    this.updateGeo(dt);
    if (!(this.l3 && l3Hero(this, inp, dt))) updateHero(this, inp, dt);
    this.director(dt);
    this.specialWatch();
    updateEnemies(this, dt);
    updateBoss(this, dt);
    if (this.l3) updateL3(this, dt);
    if (this.level.id === 'l1') {
      this.meter.on = this.boss.state !== 'off' && this.boss.state !== 'dead';
      this.meter.frac = Math.max(0, this.boss.hp / this.boss.maxHp);
    }
    updateHazards(this, dt);
    updateVehicles(this, dt);
    updateShots(this, dt);
    updateEShots(this, dt);
    if (this.l3) lateL3(this, dt);
    updateArcs(this, dt);
    updateScrap(this, dt);
    updateProps(this, dt);
    updateCaptives(this, dt);
    updatePickups(this, dt);
    if (this.chain.t > 0) {
      this.chain.t -= dt;
      if (this.chain.t <= 0) this.chainEnd();
    }
    this.updateCamera(dt);
    this.updateHints();
    if (this.phase === 'victory' && this.phaseT > 3.2) {
      this.phase = 'done';
      this.events.emit('finish');
    }
  }

  private updateGeo(dt: number): void {
    const P = this.phys;
    const h0 = this.hero;
    if (h0.grounded && !h0.down) P.mark(h0.on);
    for (const e of this.enemies) if (e.active && e.grounded) P.mark(e.on);
    for (const p of this.props) if (p.active && !p.dead && p.grounded) P.mark(p.on);
    for (const c of this.captives) if (c.active && c.grounded) P.mark(c.on);
    P.update(dt);
    hazardMotion(this, dt);
    vehicleMotion(this, dt);
    if (this.l3) l3Motion(this, dt);
    for (const i of P.fell) {
      const g = this.geo[i];
      this.events.emit('crumble', (g.x0 + g.x1) / 2, g.y, 1);
    }
    P.fell.length = 0;
    const h = this.hero;
    P.carry(h);
    for (const e of this.enemies) if (e.active) P.carry(e);
    for (const p of this.props) if (p.active && !p.dead) P.carry(p);
    for (const p of this.pickups) if (p.active) P.carry(p);
    for (const c of this.captives) if (c.active) P.carry(c);
    P.load.length = 0;
  }

  private updateHints(): void {
    this.hintsDone.hop = this.hopCount >= 2;
    this.hintsDone.boot = this.bootCount >= 2;
    const left = this.cam.x - 0.5;
    for (let i = 0; i < this.level.hints.length; i++) {
      const hn = this.hints[i];
      let live = hn.x >= left;
      if (hn.prop !== undefined && hn.prop >= 0) {
        const p = this.props[hn.prop];
        const d = this.level.props[hn.prop];
        if (p.flying || Math.abs(p.x - d.x) > 0.3) hn.used = true;
        if (!p.active || p.dead || hn.used) live = false;
      }
      if (hn.trig !== undefined && hn.trig >= 0 && this.triggerDone[hn.trig] && !this.trigLive(hn.trig)) live = false;
      hn.on = live;
    }
  }

  trigLive(i: number): boolean {
    const sp = this.level.triggers[i].spawns;
    for (const e of this.enemies) if (e.active && e.state !== 'dead' && e.state !== 'fall' && e.src && sp.includes(e.src)) return true;
    for (const p of this.pending) if (p.active && sp.includes(p.def)) return true;
    return false;
  }

  hintAt(x: number, y: number, icon: HintIcon): HintRuntime {
    const s = { x, y, icon, on: true };
    this.hints.push(s);
    return s;
  }
  dudHinted = false;
  dudHint: HintRuntime | null = null;

  limits(out: { l: number; r: number }): { l: number; r: number } {
    if (this.scroll.on) {
      out.l = this.cam.x;
      out.r = this.cam.x + this.cam.w;
    } else if (this.arena >= 0) {
      out.l = this.lockX0;
      out.r = this.lockX1;
    } else {
      out.l = Math.max(0, this.cam.maxX - this.backtrack());
      out.r = this.level.length;
    }
    return out;
  }
  private readonly lim = { l: 0, r: 0 };

  backtrack(): number {
    const m = this.cam.maxX + this.cam.w * 0.5;
    for (const b of this.level.backtrack ?? []) if (m >= b[0] && m <= b[1]) return b[2];
    return CAMERA.backtrack;
  }

  private standY = 0;
  calm = false;
  private camT = 0;
  private camDir = 1;
  private camRun = 0;
  private camFace = 0;
  private leadV = 0;
  private camHX = 0;

  private updateCamera(dt: number, frozen = false): void {
    const c = this.cam;
    const h = this.hero;
    c.px = c.x;
    c.py = c.y;
    const moved = Math.abs(h.x - this.camHX);
    this.camHX = h.x;
    if (frozen && this.scroll.on) return;
    const K = this.calm ? CALM : CAMERA;
    if (!frozen) {
      const own = h.down ? 0 : h.vx * dt;
      const away = !h.down && h.face !== this.camDir;
      this.camRun = away && own * h.face > 0 ? this.camRun + Math.abs(own) : 0;
      this.camFace = away ? this.camFace + dt : 0;
      if (this.camRun >= K.turnRun || this.camFace >= K.turnFace) {
        this.camDir = -this.camDir;
        this.camRun = 0;
        this.camFace = 0;
      }
      const want = this.camDir > 0 ? c.rest : 1 - c.rest;
      const lw = K.leadOmega;
      this.leadV += (lw * lw * (want - c.lead) - 2 * lw * this.leadV) * dt;
      c.lead += this.leadV * dt;
    }
    let desired = h.x - c.lead * c.w;
    let dead = K.dead;
    let slew = Infinity;
    const b = this.boss;
    if (b.state !== 'off' && b.state !== 'dead' && this.arena >= 0) {
      const front = b.x - BOSS.len / 2;
      const show = clamp(c.w * CAMERA.bossShowFrac, CAMERA.bossShow, CAMERA.bossShowMax);
      desired = clamp(front + show - c.w, h.x - CAMERA.bossHeroMax * c.w, h.x - CAMERA.bossHeroMin * c.w);
      dead = 0;
      slew = Math.max(moved, Math.abs(h.vx) * dt) + K.pan * dt;
    }
    const anvil = this.l3 ? anvilCamera(this) : null;
    if (anvil !== null) {
      desired = anvil;
      dead = 0;
      slew = Math.max(moved, Math.abs(h.vx) * dt) + K.pan * dt;
    }
    const lim = this.limits(this.lim);
    let lo = lim.l;
    let hi = lim.r - c.w;
    if (hi < lo) lo = hi = (lim.l + lim.r) / 2 - c.w / 2;
    const om = K.omega;
    if (this.scroll.on) {
      c.v = this.scrollDx / Math.max(1e-6, dt);
      c.x = Math.min(c.x + this.scrollDx, this.level.length - c.w);
      this.camT = c.x;
    } else {
      const held = clamp(this.camT, desired - dead, desired + dead);
      const settle = h.grounded && moved < 1e-4 ? K.settle * dt : 0;
      const goal = clamp(held + clamp(desired - held, -settle, settle), lo, hi);
      this.camT = clamp(goal, this.camT - slew, this.camT + slew);
      c.v += (om * om * (this.camT - c.x) - 2 * om * c.v) * dt;
      c.x += c.v * dt;
    }
    const hardLo = this.arena >= 0 ? -1e9 : Math.max(0, c.maxX - this.backtrack());
    const hardHi = this.level.length - c.w;
    if (c.x < hardLo) {
      c.x = c.px >= hardLo ? hardLo : Math.max(c.x, c.px);
      c.v = Math.max(0, c.v);
    }
    if (c.x > hardHi) {
      c.x = Math.max(0, hardHi);
      c.v = Math.min(0, c.v);
    }
    if (c.x < 0 && hardHi >= 0) c.x = 0;
    if (!h.down && !this.scroll.on) {
      const l = h.x - HERO.w / 2 - CAMERA.sidePad;
      const r = h.x + HERO.w / 2 + CAMERA.sidePad;
      if (c.x > l && l >= hardLo) {
        c.x = l;
        c.v = Math.min(c.v, h.vx);
      } else if (c.x + c.w < r && r - c.w <= hardHi) {
        c.x = r - c.w;
        c.v = Math.max(c.v, h.vx);
      }
    }
    if (c.x > c.maxX) c.maxX = c.x;

    if (h.grounded && !h.down) this.standY = h.y;
    const base = this.camBase();
    const top = this.camMaxY();
    let ty = c.y;
    const falling = !h.grounded && h.y < this.standY - CAMERA.fallFollow;
    const ref = h.grounded || falling ? h.y : this.standY;
    const roomy = falling ? base : this.standY + JUMP_APEX + HERO.spriteH + CAMERA.headPad - c.h;
    if (h.down) ty = base;
    else if (this.standY < CAMERA.followAbove && ref < CAMERA.followAbove + 1.2) ty = Math.max(base, roomy);
    else {
      const p = falling ? ref + clamp(h.vy / CAMERA.leadV, -1, 1) * CAMERA.leadY : ref;
      if (p > c.y + CAMERA.high * c.h) ty = p - CAMERA.high * c.h;
      else if (p < c.y + CAMERA.low * c.h) ty = p - CAMERA.low * c.h;
      ty = Math.max(ty, roomy);
    }
    const head = h.y + HERO.spriteH;
    const zone = (1 - CAMERA.topZone) * c.h;
    const hopping = !falling && !h.grounded && h.y <= this.standY + JUMP_APEX + 0.05;
    const hot = !h.down && !hopping && head > c.y + zone;
    if (hot) ty = Math.max(ty, head + Math.max(0, h.vy) * CAMERA.headLead - zone);
    if (!h.grounded && !falling && !h.down) ty = Math.max(ty, c.y);
    if (this.l2) ty = l2CamY(this, ty);
    ty = clamp(ty, base, top);
    const oy = K.omegaY * (hot ? CAMERA.hotMul : 1);
    c.vy += (oy * oy * (ty - c.y) - 2 * oy * c.vy) * dt;
    c.y += c.vy * dt;
    if (!h.down) {
      const lo = head + CAMERA.headPad - c.h;
      if (c.y < lo) {
        c.y = lo;
        c.vy = Math.max(c.vy, h.vy);
      }
      const hi = h.y - CAMERA.footPad;
      if (c.y > hi) {
        c.y = hi;
        c.vy = Math.min(c.vy, h.vy);
      }
    }
    if (c.y < base) {
      c.y = base;
      if (c.vy < 0) c.vy = 0;
    }
    const roof = h.down ? top : Math.max(top, Math.min(head + CAMERA.headPad, GEO.ceiling + HERO.spriteH - HERO.h) - c.h);
    if (c.y > roof) {
      c.y = roof;
      if (c.vy > 0) c.vy = 0;
    }
  }

  snapCamera(): void {
    const c = this.cam;
    c.lead = c.rest;
    c.x = clamp(this.hero.x - c.rest * c.w, 0, Math.max(0, this.level.length - c.w));
    c.px = c.x;
    c.v = 0;
    c.maxX = c.x;
    this.camT = c.x;
    this.camDir = 1;
    this.camRun = 0;
    this.camFace = 0;
    this.leadV = 0;
    this.camHX = this.hero.x;
    this.standY = this.hero.y;
    const base = this.camBase();
    c.y = this.hero.y < CAMERA.followAbove ? base : clamp(this.hero.y - 0.45 * c.h, base, this.camMaxY());
    c.py = c.y;
    c.vy = 0;
  }

  private director(dt: number): void {
    const L = this.level;
    const right = this.camRight;
    const h = this.hero;
    for (let i = 0; i < L.triggers.length; i++) {
      if (this.triggerDone[i]) continue;
      const t = L.triggers[i];
      if (t.hero ? h.x >= t.at && !h.down : right >= t.at) {
        this.triggerDone[i] = true;
        for (const s of t.spawns) this.queue(s, -1);
      }
    }
    if (this.arena < 0 && !h.down) {
      for (let i = 0; i < L.arenas.length; i++) {
        const a = L.arenas[i];
        if (this.arenaCleared[i]) continue;
        if (h.x >= a.enter && h.x <= a.x1) {
          this.arena = i;
          this.arenaWave = -1;
          this.arenaT = 0.5;
          this.lockX0 = a.x0;
          this.lockX1 = a.x1;
          this.events.emit('arena_lock', a.x0, 0, a.x1);
          if (a.boss) startBoss(this);
          break;
        }
      }
    } else if (this.arena >= 0) {
      const a = L.arenas[this.arena];
      if (!a.boss) {
        if (this.arenaWave < 0 || this.waveDone(this.arenaWave)) {
          this.arenaT -= dt;
          if (this.arenaT <= 0) {
            this.arenaWave++;
            if (this.arenaWave >= a.waves.length) this.clearArena();
            else {
              for (const s of a.waves[this.arenaWave]) this.queue(s, this.arenaWave);
              this.arenaT = 1.1;
              this.events.emit('wave', 0, 0, this.arenaWave);
            }
          }
        }
      }
    }
    for (const p of this.pending) {
      if (!p.active) continue;
      p.t -= dt;
      if (p.t <= 0) {
        p.active = false;
        this.spawn(p.def, p.wave);
      }
    }
    for (const cp of L.checkpoints) {
      if (cp > this.checkpoint && h.x >= cp && !h.down) {
        this.checkpoint = cp;
        this.events.emit('checkpoint', cp, this.phys.staticSupportY(cp, GEO.ceiling));
        if (h.hp === 1) this.lowDrop(cp);
      }
    }
  }

  specialId = -1;
  specialEnd = -99;

  private specialWatch(): void {
    for (const e of this.enemies) {
      if (!e.active || e.state === 'dead' || e.state === 'tumble' || e.state === 'fall') continue;
      const on =
        e.ek === 'flamer' || e.ek === 'heavy'
          ? e.state === 'aim' || e.state === 'swing'
          : e.ek === 'sniper'
            ? e.state === 'aim'
            : e.ek === 'jetpack' && e.burstT > 0;
      if (on) {
        this.specialId = e.id;
        this.specialEnd = this.time;
      }
    }
    for (const s of this.eshots) {
      if (s.active && s.kind === 'bomblet' && s.owner >= 0) {
        this.specialId = s.owner;
        this.specialEnd = this.time;
      }
    }
  }

  specialFree(e: Enemy): boolean {
    return this.specialId === e.id || this.time - this.specialEnd >= SPECIALS.room;
  }

  specialAskId = -1;
  specialAskT = -99;

  specialNext(e: Enemy): boolean {
    const queued = this.specialAskId !== e.id && this.specialAskId !== this.specialId && this.time - this.specialAskT < SPECIALS.ask;
    return !queued && this.specialFree(e);
  }

  askSpecial(e: Enemy): void {
    if (this.specialAskId !== e.id && this.time - this.specialAskT < SPECIALS.ask) return;
    this.specialAskId = e.id;
    this.specialAskT = this.time;
  }

  claimSpecial(e: Enemy): boolean {
    if (!this.specialNext(e)) {
      this.askSpecial(e);
      return false;
    }
    this.specialId = e.id;
    this.specialEnd = this.time;
    if (this.specialAskId === e.id) this.specialAskT = -99;
    return true;
  }

  private lowDrop(cp: number): void {
    const next = this.level.checkpoints.find((c) => c > cp) ?? Infinity;
    for (const p of this.props) {
      if (!p.low || p.active || p.x <= cp || p.x >= next) continue;
      p.low = false;
      this.dropIn(p);
    }
  }

  halfDrop(): void {
    for (const p of this.props) {
      if (!p.half || (p.active && !p.dead)) continue;
      const d = this.level.props[p.idx];
      p.hp = CRATE.hp;
      p.y = d.y ?? 0;
      p.fuse = -1;
      p.flying = false;
      p.rot = 0;
      this.dropIn(p);
    }
  }

  private dropIn(p: Prop): void {
    p.active = true;
    p.dead = false;
    p.grounded = false;
    p.on = -1;
    p.vx = 0;
    p.vy = 0;
    p.y = p.py = Math.max(p.y, this.camTop + 0.3);
    this.events.emit('supply_drop', p.x, p.y);
  }

  clearArena(): void {
    if (this.arena < 0) return;
    this.arenaCleared[this.arena] = true;
    const a = this.level.arenas[this.arena];
    this.arena = -1;
    this.cam.maxX = Math.max(this.cam.maxX, this.cam.x);
    if (!a.boss) this.events.emit('go', a.x1, 0);
  }

  private waveDone(wave: number): boolean {
    for (const p of this.pending) if (p.active && p.wave === wave) return false;
    for (const e of this.enemies) if (e.active && e.wave === wave && e.state !== 'dead' && e.state !== 'tumble') return false;
    return true;
  }

  queue(def: SpawnDef, wave: number): void {
    for (const p of this.pending) {
      if (p.active) continue;
      p.active = true;
      p.def = def;
      p.t = def.d ?? 0;
      p.wave = wave;
      return;
    }
    this.spawn(def, wave);
  }

  spawn(def: SpawnDef, wave: number): Enemy | null {
    const c = this.cam;
    let x = def.x ?? 0;
    let y = def.y ?? 0;
    if (def.side === 'L') x = c.x - 1.2;
    else if (def.side === 'R') x = c.x + c.w + 1.2;
    else if (def.side === 'T') {
      x = def.x ?? c.x + (def.f ?? 0.5) * c.w;
      y = def.y ?? this.camTop + 0.4;
    }
    if (def.drop) y = Math.max(y, this.camTop + 0.8);
    if (def.side === 'L' || def.side === 'R') y = Math.max(def.y ?? 0, this.phys.staticSupportY(x, Math.max(def.y ?? 0, 0.05)));
    x = clamp(x, WORLD.minX + 1, WORLD.maxX - 1);
    const e = this.allocEnemy();
    if (!e) return null;
    if (def.bags) {
      const bx = x + (this.hero.x < x ? -1 : 1) * BAZOOKA.bagsDx;
      placeSandbags(this, bx, this.phys.staticSupportY(bx, (def.y ?? 0) + 0.05));
    }
    initEnemy(this, e, def.k, x, y, (def.hold ?? false) || !!def.bags, wave);
    e.src = def;
    if (def.wait) e.cd = Math.max(e.cd, def.wait);
    if (def.drop) e.dropIn = true;
    if (def.perch && def.k === 'para') {
      e.perch = true;
      e.hover = def.y ?? 3;
      e.y = e.py = Math.max(this.camTop + 0.4, e.hover + 1);
    }
    return e;
  }

  allocEnemy(): Enemy | null {
    for (const e of this.enemies) if (!e.active) return e;
    return null;
  }

  allocShot(): Shot | null {
    for (const s of this.shots) if (!s.active) return s;
    return null;
  }

  allocEShot(): EShot | null {
    for (const s of this.eshots) {
      if (s.active) continue;
      s.hp = 0;
      s.mark = 0;
      s.ang = 0;
      s.dud = false;
      s.landed = false;
      s.rake = false;
      s.owner = -1;
      return s;
    }
    return null;
  }

  enemyBulletsLive(): number {
    let n = 0;
    for (const s of this.eshots) if (s.active && s.kind === 'bullet') n++;
    return n;
  }

  canAttack(x: number, y = 0, h = 1.4): boolean {
    if (this.hero.down || this.phase !== 'play') return false;
    if (!this.inView(x, 1) || !this.inViewY(y, h)) return false;
    if (this.boss.state === 'off' && this.enemyBulletsLive() >= ENEMY_BULLET.maxAlive) return false;
    return true;
  }

  canAttackAt(x: number, y: number): boolean {
    if (this.hero.down || this.phase !== 'play') return false;
    if (!this.inView(x, 0.2) || y < this.cam.y + 0.1 || y > this.camTop - 0.1) return false;
    if (this.boss.state === 'off' && this.enemyBulletsLive() >= ENEMY_BULLET.maxAlive) return false;
    return true;
  }

  mult(): number {
    return Math.min(CHAIN.maxMult, 1 + this.chain.n);
  }

  addKill(base: number, x: number, y: number, dbl = false): void {
    this.kills++;
    const mult = this.mult() * (dbl ? 2 : 1);
    const pts = base * mult;
    this.score += pts;
    this.events.emit('popup', x, y, pts, mult);
    this.hitstop = Math.max(this.hitstop, FEEL.hitstopKill);
  }

  addScore(pts: number, x: number, y: number): void {
    this.score += pts;
    this.events.emit('popup', x, y, pts, 1);
  }

  addChain(x: number, y: number): void {
    const c = this.chain;
    c.n++;
    c.t = CHAIN.lapse;
    if (c.n > this.bestChain) this.bestChain = c.n;
    this.combo = c.n;
    this.comboT = c.t;
    this.bestCombo = this.bestChain;
    this.events.emit('chain', x, y, c.n, this.mult());
    const h = this.hero;
    if (c.n === CHAIN.grenadesAt) {
      spawnPickup(this, 'grenades', x, y + 0.6, 0, 6, CHAIN.rewardGrenades);
      this.events.emit('chain_reward', x, y, c.n, 0, 'grenades');
    } else if (c.n === CHAIN.heartAt) {
      if (h.hp < HERO.hearts) spawnPickup(this, 'heart', x, y + 0.6, 0, 6);
      else spawnPickup(this, 'grenades', x, y + 0.6, 0, 6, CHAIN.rewardGrenades);
      this.events.emit('chain_reward', x, y, c.n, 0, 'heart');
    } else if (c.n === CHAIN.ammoAt) {
      if (h.ammo !== 'carbine') {
        h.rounds = AMMO[h.ammo].rounds;
        this.events.emit('pickup_weapon', h.x, h.y + 1, 0, 0, h.ammo);
      } else h.grenades = Math.min(GRENADE.max, h.grenades + CHAIN.rewardGrenades);
      this.events.emit('chain_reward', x, y, c.n, 0, 'ammo');
    }
  }

  chainEnd(): void {
    const c = this.chain;
    if (c.n > 0) this.events.emit('chain_end', this.hero.x, this.hero.y + 1.6, c.n);
    c.n = 0;
    c.t = 0;
    this.combo = 0;
    this.comboT = 0;
  }

  heroDown(): void {
    const h = this.hero;
    h.down = true;
    h.downT = HERO.downTime;
    h.rolling = false;
    h.diving = false;
    this.deaths++;
    this.chainEnd();
    this.events.emit('herodown', h.x, h.y);
  }

  waterRespawn(): void {
    const h = this.hero;
    const wet = this.phys.waterAt(h.x);
    this.events.emit('splash', h.x, GEO.waterY, wet ? 1 : 0);
    this.waterFalls++;
    if (h.hp > 1) {
      h.hp--;
      this.hitsTaken++;
    }
    this.chainEnd();
    const raft = this.rescueAt(h.x);
    if (raft) {
      h.x = h.px = raft.x;
      h.y = h.py = raft.y;
      h.on = raft.surf;
    } else {
      const span = this.phys.walkSpan(h.safeX, h.safeY, { x0: 0, x1: 0 });
      let x = h.safeX;
      if (span.x1 - span.x0 > 1.2) x = clamp(x, span.x0 + 0.55, span.x1 - 0.55);
      h.x = h.px = x;
      h.y = h.py = h.safeY;
      h.on = this.phys.surfAt(x, h.safeY);
    }
    h.vx = 0;
    h.vy = 0;
    h.grounded = true;
    h.inv = Math.max(h.inv, GEO.waterInv);
    h.rolling = false;
    h.diving = false;
    h.diveLand = 0;
    h.hurtT = 0;
    h.throwT = 0;
    h.airBoot = true;
    const c = this.cam;
    if (h.x < c.x + 1.5) {
      c.maxX = Math.min(c.maxX, Math.max(0, h.x - 1.5));
      c.x = Math.max(0, Math.min(c.x, h.x - 1.5));
    }
    this.events.emit('water_respawn', h.x, h.y, h.hp);
  }

  rescueAt(x: number): { x: number; y: number; surf: number } | null {
    const boat = rescueBoat(this, x);
    if (boat) return boat;
    const log = nearestLog(this, x);
    if (log && log.surf >= 0) return { x: log.x + log.w * 0.5, y: this.phys.surfs[log.surf].y, surf: log.surf };
    return null;
  }

  respawn(): void {
    const cp = this.checkpoint;
    for (const e of this.enemies) {
      if (!e.active) continue;
      if (e.state !== 'dead' && this.inView(e.x, -1)) this.events.emit('poof', e.x, e.y + e.h * 0.5);
      releaseEnemy(this, e);
    }
    for (const s of this.eshots) s.active = false;
    for (const s of this.shots) s.active = false;
    this.specialId = -1;
    this.specialEnd = -99;
    this.specialAskT = -99;
    clearArcs(this);
    for (const z of this.scrap) z.active = false;
    for (const p of this.pending) p.active = false;
    const L = this.level;
    for (let i = 0; i < L.triggers.length; i++) if (L.triggers[i].at > cp + 0.5) this.triggerDone[i] = false;
    this.scroll.on = false;
    this.hero.ride = 0;
    const ride = L.rides.find((r) => r.kind === 'boat');
    if (ride && cp < ride.x1) {
      for (const v of this.vehicles) {
        if (!v.active || v.state === 'wreck') continue;
        v.active = false;
        for (const i of v.surfs) this.phys.surfs[i].on = false;
        if (v.body >= 0) this.phys.surfs[v.body].on = false;
      }
      if (!this.vehicles.some((v) => v.active && v.state === 'wreck')) initVehicles(this);
      (L.vehicles ?? []).forEach((d, i) => {
        if ((d.at ?? 0) > cp + 0.5) this.vehicleDone[i] = false;
      });
    }
    (L.vehicles ?? []).forEach((d, i) => {
      if (d.kind !== 'jeep' || (d.at ?? 0) <= cp + 0.5) return;
      this.vehicleDone[i] = false;
      for (const v of this.vehicles) {
        if (!v.active || v.kind !== 'jeep' || v.def !== i) continue;
        v.active = false;
        for (const k of v.surfs) this.phys.surfs[k].on = false;
        if (v.body >= 0) this.phys.surfs[v.body].on = false;
      }
    });
    if (this.arena >= 0) {
      this.arena = -1;
      this.arenaWave = -1;
    }
    resetBoss(this);
    const h = this.hero;
    h.x = h.px = cp;
    h.y = h.py = Math.max(0, this.phys.staticSupportY(cp, GEO.ceiling));
    h.vx = 0;
    h.vy = 0;
    h.grounded = true;
    h.on = this.phys.surfAt(cp, h.y);
    h.safeX = h.x;
    h.safeY = h.y;
    h.hp = HERO.hearts;
    h.ammo = 'carbine';
    h.rounds = -1;
    h.grenades = Math.max(h.grenades, HERO.respawnGrenades);
    h.inv = HERO.respawnInv;
    h.down = false;
    h.hurtT = 0;
    h.rolling = false;
    h.diving = false;
    h.diveLand = 0;
    h.airBoot = true;
    h.throwT = 0;
    h.face = 1;
    h.restartAnim('idle');
    resetHazards(this, cp);
    this.rideAway = 0;
    if (this.l2) respawnL2(this);
    this.snapCamera();
    this.events.emit('respawn', h.x, h.y);
    if (this.l3) l3Respawn(this);
  }

  win(): void {
    if (this.phase !== 'play') return;
    this.phase = 'victory';
    this.phaseT = 0;
    const h = this.hero;
    h.victory = true;
    h.vx = 0;
    this.events.emit('victory', h.x, h.y);
  }

  medals(): number {
    let pts = 0;
    pts += this.elapsed < SCORE.timeBonusPar ? 2 : this.elapsed < SCORE.timeBonusPar + 90 ? 1 : 0;
    pts += this.hitsTaken === 0 ? 3 : this.hitsTaken <= 3 ? 2 : this.hitsTaken <= 7 ? 1 : 0;
    pts += this.captivesFreed;
    pts += this.bestChain >= 6 ? 1 : 0;
    return pts >= 7 ? 3 : pts >= 4 ? 2 : 1;
  }

  check(): string {
    const bad = (x: number, y: number): boolean =>
      !Number.isFinite(x) || !Number.isFinite(y) || x < WORLD.minX || x > WORLD.maxX || y < WORLD.minY || y > WORLD.maxY;
    const h = this.hero;
    if (bad(h.x, h.y) || !Number.isFinite(h.vx) || !Number.isFinite(h.vy)) return `hero at ${h.x},${h.y}`;
    if (!Number.isFinite(h.airPhase) || !Number.isFinite(h.aimAng) || !Number.isFinite(h.legsT)) return 'hero anim NaN';
    for (const e of this.enemies) if (e.active && (bad(e.x, e.y) || !Number.isFinite(e.vx) || !Number.isFinite(e.vy))) return `${e.ek} at ${e.x},${e.y} (${e.state})`;
    for (const s of this.shots) if (s.active && bad(s.x, s.y)) return `shot ${s.kind} at ${s.x},${s.y}`;
    for (const s of this.eshots) if (s.active && bad(s.x, s.y)) return `enemy shot ${s.kind} at ${s.x},${s.y}`;
    for (const p of this.pickups) if (p.active && bad(p.x, p.y)) return `pickup ${p.kind} at ${p.x},${p.y}`;
    for (const p of this.props) if (p.active && !p.dead && bad(p.x, p.y)) return `prop ${p.kind} at ${p.x},${p.y}`;
    for (const c of this.captives) if (c.active && bad(c.x, c.y)) return `captive at ${c.x},${c.y}`;
    for (const g of this.geo) if (!Number.isFinite(g.x0) || !Number.isFinite(g.y)) return `geo ${g.id} NaN`;
    const b = this.boss;
    if (b.state !== 'off' && bad(b.x, b.y)) return `boss at ${b.x},${b.y}`;
    if (!Number.isFinite(this.cam.x) || !Number.isFinite(this.cam.y)) return 'camera NaN';
    if (!Number.isFinite(this.score)) return 'score NaN';
    return '';
  }
}
