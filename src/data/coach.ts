import { commanderTarget } from '../sim/boss';
import { gunnerHead, mountAt } from '../sim/vehicles';
import type { Captive, Enemy, EShot, Hazard, Prop, Vehicle } from '../sim/types';
import type { World } from '../sim/world';

export type CoachControl = 'jump' | 'boot' | 'ram' | 'down' | 'grenade' | 'fire' | 'right' | 'left' | 'steer' | 'up' | 'stick' | 'pause';

type CoachMark = 'down' | 'up' | 'right' | 'left' | '';

export interface CoachSpot {
  x: number;
  y: number;
  r: number;
}

export interface CoachSnap {
  hop: number;
  boot: number;
  punt: number;
  freed: number;
  x: number;
  y: number;
  tx: number;
  ty: number;
  t: number;
}

export interface CoachEntry {
  id: string;
  words: string;
  control: CoachControl | null;
  mark?: CoachMark;
  her?: boolean;
  auto?: boolean;
  stay?: boolean;
  slow?: number;
  calm?: boolean;
  brave?: boolean;
  manual?: boolean;
  tries?: number;
  hold?(w: World): boolean;
  when(w: World): unknown;
  where(w: World, ref: unknown, a: number): CoachSpot | null;
  done(w: World, ref: unknown, s: CoachSnap): boolean;
}

const HOPPABLE = new Set(['rifleman', 'rusher', 'grenadier']);

const lerp = (p: number | undefined, c: number, a: number): number => (typeof p === 'number' && Number.isFinite(p) ? p + (c - p) * a : c);

function onFoot(w: World): boolean {
  const h = w.hero;
  return !(h.ride > 0) && !h.down;
}

function dx(w: World, x: number): number {
  return x - w.hero.x;
}

function ahead(w: World, x: number, lo: number, hi: number): boolean {
  const d = dx(w, x);
  return d >= lo && d <= hi;
}

function level(w: World, y: number, tol: number): boolean {
  return Math.abs(y - w.hero.y) <= tol;
}

function seen(w: World, x: number, y: number, m = 0.9): boolean {
  const c = w.cam;
  if (!c) return false;
  const y0 = typeof c.y === 'number' ? c.y : -2;
  const h = typeof c.h === 'number' ? c.h : 8;
  return x > c.x + m && x < c.x + c.w - m && y > y0 + m * 0.5 && y < y0 + h - m * 0.5;
}

function liveEnemy(e: Enemy): boolean {
  return e.active && e.state !== 'dead' && e.state !== 'tumble' && e.state !== 'fall';
}

function enemies(w: World, f: (e: Enemy) => boolean): Enemy | null {
  let best: Enemy | null = null;
  for (const e of w.enemies ?? []) if (liveEnemy(e) && f(e) && (!best || Math.abs(dx(w, e.x)) < Math.abs(dx(w, best.x)))) best = e;
  return best;
}

function props(w: World, f: (p: Prop) => boolean): Prop | null {
  let best: Prop | null = null;
  for (const p of w.props ?? []) if (p.active && !p.dead && f(p) && (!best || Math.abs(dx(w, p.x)) < Math.abs(dx(w, best.x)))) best = p;
  return best;
}

function hazards(w: World, f: (z: Hazard) => boolean): Hazard | null {
  let best: Hazard | null = null;
  for (const z of w.hazards ?? []) if (z.active && f(z) && (!best || Math.abs(dx(w, z.x)) < Math.abs(dx(w, best.x)))) best = z;
  return best;
}

function eshots(w: World, f: (s: EShot) => boolean): EShot | null {
  let best: EShot | null = null;
  for (const s of w.eshots ?? []) if (s.active && f(s) && (!best || Math.abs(dx(w, s.x)) < Math.abs(dx(w, best.x)))) best = s;
  return best;
}

function vehicles(w: World, f: (v: Vehicle) => boolean): Vehicle | null {
  for (const v of w.vehicles ?? []) if (v.active && f(v)) return v;
  return null;
}

function riding(w: World, kind: string): Vehicle | null {
  const id = w.hero.ride;
  if (!(id > 0)) return null;
  return vehicles(w, (v) => v.id === id && v.kind === kind);
}

export type RideMode = 'foot' | 'boat' | 'jeep' | 'plane';

export function rideMode(w: World | null | undefined): RideMode {
  if (!w || !w.hero) return 'foot';
  try {
    if (flying(w)) return 'plane';
    if (riding(w, 'boat')) return 'boat';
    if (riding(w, 'jeep')) return 'jeep';
  } catch {
    return 'foot';
  }
  return 'foot';
}

interface Practice {
  x0: number;
  moved: boolean;
  jumped: boolean;
  fired: boolean;
}

const practiced = new WeakMap<World, Practice>();

function practice(w: World): Practice {
  let d = practiced.get(w);
  if (!d) {
    d = { x0: w.hero.x, moved: false, jumped: false, fired: false };
    practiced.set(w, d);
  }
  return d;
}

export function herX(w: World): number {
  const p = flying(w) ? plane(w) : null;
  return p ? (p.x as number) : w.hero.x;
}

export function watch(w: World): void {
  const h = w.hero;
  if (!h) return;
  const d = practice(w);
  if (Math.abs(h.x - d.x0) > 0.5) d.moved = true;
  if (!h.grounded && h.vy > 1 && h.jumpAgo < 0.4) d.jumped = true;
  if (h.shotT < 0.25) d.fired = true;
}

function herSpot(w: World, a: number): CoachSpot {
  const h = w.hero;
  return { x: lerp(h.px, h.x, a), y: lerp(h.py, h.y, a) + (h.crouch ? 1.15 : 1.8), r: 0 };
}

function lessonAhead(w: World): boolean {
  return !!enemies(w, (e) => HOPPABLE.has(e.ek) && e.state !== 'stun' && ahead(w, e.x, -0.5, 16) && level(w, e.y, 1.25) && seen(w, e.x, e.y + e.h, 0));
}

const firstRun: CoachEntry = {
  id: 'run',
  words: 'Run',
  control: 'right',
  her: true,
  slow: 0,
  when: (w) => (onFoot(w) && w.hero.grounded && !practice(w).moved ? w.hero : null),
  where: (w, _r, a) => herSpot(w, a),
  done: (w, _r, s) => practice(w).moved || Math.abs(w.hero.x - s.x) > 0.5,
};

const firstJump: CoachEntry = {
  id: 'jump',
  words: 'Jump',
  control: 'jump',
  her: true,
  slow: 0,
  when: (w) => (onFoot(w) && w.hero.grounded && practice(w).moved && !practice(w).jumped ? w.hero : null),
  where: (w, _r, a) => herSpot(w, a),
  done: (w) => practice(w).jumped,
};

const firstFire: CoachEntry = {
  id: 'fire',
  words: 'Fire',
  control: 'fire',
  her: true,
  manual: true,
  slow: 0,
  when: (w) => (onFoot(w) && practice(w).moved && !practice(w).fired && !lessonAhead(w) ? w.hero : null),
  where: (w, _r, a) => herSpot(w, a),
  done: (w) => practice(w).fired,
};

const autoFire: CoachEntry = {
  id: 'autofire',
  words: 'She fires on her own',
  control: null,
  her: true,
  auto: true,
  slow: 0,
  when: (w) => (onFoot(w) && practice(w).moved && !lessonAhead(w) && enemies(w, (e) => seen(w, e.x, e.y + e.h, 0) && dx(w, e.x) > 0) ? w.hero : null),
  where: (w, _r, a) => herSpot(w, a),
  done: (w, _r, s) => w.time - s.t > 3,
};

const mp = { x: 0, y: 0 };

const soldierHop: CoachEntry = {
  id: 'hop',
  words: 'Jump on his head',
  control: 'jump',
  mark: 'down',
  calm: true,
  slow: 2.4,
  tries: 3,
  hold: (w) => onFoot(w) && !!enemies(w, (e) => HOPPABLE.has(e.ek) && e.state !== 'stun' && ahead(w, e.x, 0.5, 15) && level(w, e.y, 1.25) && seen(w, e.x, e.y + e.h, 0)),
  when: (w) =>
    onFoot(w)
      ? enemies(w, (e) => HOPPABLE.has(e.ek) && e.state !== 'stun' && e.grounded && ahead(w, e.x, 1.2, 7.5) && level(w, e.y, 1.25) && seen(w, e.x, e.y + e.h))
      : null,
  where: (w, r, a) => {
    const e = r as Enemy;
    if (!liveEnemy(e)) return null;
    return { x: lerp(e.px, e.x, a), y: lerp(e.py, e.y, a) + e.h + 0.42, r: 0.46 };
  },
  done: (w, _r, s) => w.hopCount > s.hop,
};

const drumBoot: CoachEntry = {
  id: 'boot',
  words: 'Kick it',
  control: 'boot',
  mark: 'right',
  tries: 3,
  when: (w) => (onFoot(w) && w.hero.grounded ? props(w, (p) => p.kind === 'drum' && !p.flying && p.grounded && ahead(w, p.x, 1.0, 5.5) && level(w, p.y, 0.45) && seen(w, p.x, p.y + 0.5)) : null),
  where: (_w, r, a) => {
    const p = r as Prop;
    if (!p.active || p.dead || p.flying) return null;
    return { x: lerp(p.px, p.x, a), y: lerp(p.py, p.y, a) + p.h * 0.5, r: 0.62 };
  },
  done: (w, r, s) => w.puntCount > s.punt || (r as Prop).flying,
};

const crateOpen: CoachEntry = {
  id: 'crate',
  words: 'Kick it open',
  control: 'boot',
  tries: 2,
  when: (w) => (onFoot(w) && w.hero.grounded ? props(w, (p) => p.kind === 'crate' && p.grounded && ahead(w, p.x, 1.0, 5.0) && level(w, p.y, 0.45) && seen(w, p.x, p.y + 0.4)) : null),
  where: (_w, r) => {
    const p = r as Prop;
    if (!p.active || p.dead) return null;
    return { x: p.x, y: p.y + p.h * 0.5, r: 0.62 };
  },
  done: (_w, r) => (r as Prop).dead,
};

const spikesOver: CoachEntry = {
  id: 'spikes',
  words: 'Jump over it',
  control: 'jump',
  mark: 'up',
  tries: 2,
  when: (w) => (onFoot(w) ? hazards(w, (z) => z.kind === 'spikes' && z.state === 'whole' && ahead(w, z.x, 1.0, 4.5) && level(w, z.y, 0.45) && seen(w, z.x, z.y + 0.5)) : null),
  where: (_w, r) => {
    const z = r as Hazard;
    if (!z.active || z.state !== 'whole') return null;
    return { x: z.x, y: z.y + z.h * 0.5, r: Math.max(z.w, z.h) * 0.5 + 0.12 };
  },
  done: (w, r) => w.hero.x > (r as Hazard).x + (r as Hazard).w * 0.5 + 0.2,
};

function trigX(w: World, z: Hazard): number {
  const d = w.level.hazards?.[z.def];
  return d?.trig ?? z.pivotX - z.dir * 1.5;
}

const logTrap: CoachEntry = {
  id: 'logtrap',
  words: 'Step on the wire',
  control: 'right',
  mark: 'down',
  tries: 1,
  slow: 1.1,
  when: (w) => {
    if (!onFoot(w)) return null;
    return hazards(w, (z) => {
      if (z.kind !== 'log_swing' || z.state !== 'set') return false;
      const tx = trigX(w, z);
      return ahead(w, tx, 0.9, 4.5) && seen(w, tx, 0.4);
    });
  },
  where: (w, r) => {
    const z = r as Hazard;
    if (!z.active || z.state !== 'set') return null;
    const tx = trigX(w, z);
    return { x: tx, y: w.supportY(tx, 3) + 0.32, r: 0.42 };
  },
  done: (_w, r) => (r as Hazard).state !== 'set',
};

function tiedAhead(w: World, up: boolean): Captive | null {
  if (!onFoot(w)) return null;
  let best: Captive | null = null;
  for (const c of w.captives ?? []) {
    if (!c.active || c.state !== 'tied') continue;
    if (!ahead(w, c.x, 0.9, 6.5) || Math.abs(c.y - w.hero.y) > 3.6 || !seen(w, c.x, c.y + 0.8)) continue;
    if (!best || c.x < best.x) best = c;
  }
  if (!best) return null;
  return best.y > w.hero.y + 0.9 === up ? best : null;
}

const captiveTouch: CoachEntry = {
  id: 'captive',
  words: 'Run to him',
  control: 'right',
  tries: 2,
  when: (w) => tiedAhead(w, false),
  where: (_w, r) => {
    const c = r as Captive;
    if (!c.active || c.state !== 'tied') return null;
    return { x: c.x, y: c.y + 0.78, r: 0.72 };
  },
  done: (_w, r) => (r as Captive).state !== 'tied',
};

const captiveUp: CoachEntry = { ...captiveTouch, words: 'Jump up to him', control: 'jump', when: (w) => tiedAhead(w, true) };

function rocketAt(w: World, near: number): EShot | null {
  const h = w.hero;
  return eshots(w, (s) => s.kind === 'rocket' && !s.dud && Math.sign(s.vx || 0) === Math.sign(h.x - s.x) && Math.abs(dx(w, s.x)) >= near && Math.abs(dx(w, s.x)) <= 8.5 && Math.abs(s.y - (h.y + 0.8)) < 1.6 && seen(w, s.x, s.y));
}

function shooter(w: World): Enemy | null {
  const h = w.hero;
  return enemies(w, (e) => e.ek === 'bazooka' && e.state === 'aim' && Math.sign((e as { face?: number }).face ?? h.x - e.x) === Math.sign(h.x - e.x) && Math.abs(e.x - h.x) >= 1.5 && Math.abs(e.x - h.x) <= 8.5 && Math.abs(e.y - h.y) < 1.6 && seen(w, e.x, e.y + 1));
}

const shellBack: CoachEntry = {
  id: 'shell',
  words: 'Kick the shell back',
  control: 'boot',
  slow: 4,
  tries: 3,
  when: (w) => (onFoot(w) ? rocketAt(w, 0.9) ?? shooter(w) : null),
  where: (w, r, a) => {
    const s = (r as EShot).kind === 'rocket' ? (r as EShot) : rocketAt(w, 0.3);
    if (s && s.active && s.kind === 'rocket' && !s.dud) return { x: lerp(s.px, s.x, a), y: lerp(s.py, s.y, a), r: 0.5 };
    const e = r as Enemy;
    if ((r as EShot).kind === 'rocket' || !liveEnemy(e) || (e.state !== 'aim' && e.state !== 'recover')) return null;
    const side = Math.sign(w.hero.x - e.x) || -1;
    return { x: e.x + side * 0.7, y: e.y + 1.0, r: 0.5 };
  },
  done: (w, _r, s) => w.puntCount > s.punt || w.hopCount > s.hop,
};

const dudKick: CoachEntry = {
  id: 'dud',
  words: 'Kick it',
  control: 'boot',
  tries: 2,
  when: (w) => (onFoot(w) ? eshots(w, (s) => s.kind === 'dud' && s.landed && s.hp > 0 && ahead(w, s.x, -1.2, 5) && level(w, s.y, 0.6) && seen(w, s.x, s.y + 0.2)) : null),
  where: (_w, r) => {
    const s = r as EShot;
    if (!s.active || s.kind !== 'dud') return null;
    return { x: s.x, y: s.y + 0.22, r: 0.5 };
  },
  done: (w, _r, s) => w.puntCount > s.punt,
};

const gunnerHop: CoachEntry = {
  id: 'gunner',
  words: 'Jump on his head',
  control: 'jump',
  mark: 'down',
  calm: true,
  tries: 2,
  when: (w) => {
    if (!onFoot(w)) return null;
    return vehicles(w, (v) => {
      if (v.kind !== 'boat' || v.owner !== 'enemy' || !v.moored) return false;
      const g = gunnerHead(v);
      return !!g && Math.abs(dx(w, g.x)) < 7 && seen(w, g.x, g.y);
    });
  },
  where: (_w, r) => {
    const g = gunnerHead(r as Vehicle);
    return g ? { x: g.x, y: g.y + 0.4, r: 0.45 } : null;
  },
  done: (_w, r) => (r as Vehicle).gunner === 0,
};

function freeGun(kind: string) {
  return (w: World): Vehicle | null => {
    if (!onFoot(w)) return null;
    return vehicles(w, (v) => {
      if (v.kind !== kind || v.owner === 'enemy' || v.gunner !== 0 || v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') return false;
      mountAt(v, mp);
      return ahead(w, mp.x, -2.5, 8) && seen(w, mp.x, mp.y + 0.8);
    });
  };
}

function gunSpot(_w: World, r: unknown): CoachSpot | null {
  const v = r as Vehicle;
  if (!v.active || v.gunner !== 0 || v.state === 'sink' || v.state === 'gone' || v.state === 'wreck') return null;
  mountAt(v, mp);
  return { x: mp.x, y: mp.y + 0.95, r: 0.62 };
}

const takeBoat: CoachEntry = {
  id: 'takegun',
  words: 'Walk into the gun',
  control: 'right',
  tries: 2,
  when: freeGun('boat'),
  where: gunSpot,
  done: (w) => w.hero.ride > 0,
};

function rideSpot(kind: string) {
  return (w: World, r: unknown): CoachSpot | null => {
    const v = r as Vehicle;
    if (!v.active || w.hero.ride !== v.id || v.kind !== kind) return null;
    mountAt(v, mp);
    return { x: mp.x, y: mp.y + 1.2, r: 0 };
  };
}

const steerBoat: CoachEntry = {
  id: 'steer',
  words: 'Steer the boat',
  control: 'steer',
  slow: 0.8,
  tries: 1,
  when: (w) => {
    const v = riding(w, 'boat');
    return v && w.scroll?.on && v.t > 0.8 ? v : null;
  },
  where: rideSpot('boat'),
  done: (_w, r) => (r as Vehicle).steer !== 0,
};

const fireBoat: CoachEntry = {
  id: 'deckgun',
  words: 'Fire the gun',
  control: 'fire',
  manual: true,
  slow: 0.8,
  tries: 1,
  when: (w) => {
    const v = riding(w, 'boat');
    return v && w.scroll?.on && v.t > 0.8 ? v : null;
  },
  where: rideSpot('boat'),
  done: (w) => w.hero.shotT < 0.2,
};

const ramBoom: CoachEntry = {
  id: 'ram',
  words: 'Ram it',
  control: 'ram',
  slow: 1.2,
  tries: 2,
  when: (w) => {
    if (!riding(w, 'boat')) return null;
    return hazards(w, (z) => (z.kind === 'boom' || z.kind === 'gate') && z.state === 'whole' && ahead(w, z.x + z.w * 0.5, 2.5, 9) && seen(w, z.x + z.w * 0.5, z.y + 0.5));
  },
  where: (_w, r) => {
    const z = r as Hazard;
    if (!z.active || z.state !== 'whole') return null;
    return z.kind === 'gate' ? { x: z.x, y: z.y + 1.2, r: 1.1 } : { x: z.x + z.w * 0.5, y: z.y + 0.6, r: 1.0 };
  },
  done: (w, r) => {
    const v = riding(w, 'boat');
    return (r as Hazard).state !== 'whole' || (!!v && v.ram > 0);
  },
};

const floatMine: CoachEntry = {
  id: 'floatmine',
  words: 'Steer round it',
  control: 'steer',
  slow: 1.0,
  tries: 1,
  when: (w) => (riding(w, 'boat') ? hazards(w, (z) => z.kind === 'float_mine' && z.state === 'float' && ahead(w, z.x, 2.5, 8) && seen(w, z.x, z.y)) : null),
  where: (_w, r) => {
    const z = r as Hazard;
    if (!z.active || z.state !== 'float') return null;
    return { x: z.x, y: z.y, r: 0.6 };
  },
  done: (w, r) => (r as Hazard).state !== 'float' || w.hero.x > (r as Hazard).x + 0.8,
};

const nestDuck: CoachEntry = {
  id: 'duck',
  words: 'Duck',
  control: 'down',
  brave: true,
  slow: 1.2,
  tries: 3,
  when: (w) =>
    onFoot(w) && w.hero.grounded
      ? enemies(w, (e) => e.ek === 'nest' && (e.state === 'aim' || (e.state === 'recover' && e.burst > 0)) && ahead(w, e.x, 1.5, 10) && level(w, e.y, 0.6) && seen(w, e.x, e.y + 0.8))
      : null,
  where: (_w, r) => {
    const e = r as Enemy;
    if (!liveEnemy(e)) return null;
    return { x: e.x, y: e.y + 0.85, r: 1.05 };
  },
  done: (w) => w.hero.crouch,
};

const aimNest: CoachEntry = {
  id: 'aimup',
  words: 'Fire and aim up',
  control: 'up',
  manual: true,
  brave: true,
  slow: 1.0,
  tries: 2,
  when: (w) =>
    onFoot(w) && w.hero.grounded && !w.hero.crouch
      ? enemies(w, (e) => e.ek === 'nest' && e.y > w.hero.y + 1.2 && ahead(w, e.x, 0.5, 7) && seen(w, e.x, e.y + 0.8))
      : null,
  where: (_w, r) => {
    const e = r as Enemy;
    if (!liveEnemy(e)) return null;
    return { x: e.x, y: e.y + 0.85, r: 1.05 };
  },
  done: (w, r) => !liveEnemy(r as Enemy) || (w.hero.aimUp && w.hero.torso === 'fire'),
};

const boulderPush: CoachEntry = {
  id: 'boulder',
  words: 'Push it',
  control: 'right',
  slow: 1.1,
  tries: 1,
  when: (w) => (onFoot(w) ? hazards(w, (z) => z.kind === 'boulder' && z.state === 'idle' && ahead(w, z.x, 1.4, 7) && level(w, z.y - z.h * 0.5, 1.0) && seen(w, z.x + z.w * 0.5, z.y + z.h * 0.5)) : null),
  where: (_w, r) => {
    const z = r as Hazard;
    if (!z.active || z.state === 'gone') return null;
    return { x: z.x, y: z.y, r: z.w * 0.5 + 0.16 };
  },
  done: (_w, r) => (r as Hazard).state !== 'idle',
};

const mineKick: CoachEntry = {
  id: 'mine',
  words: 'Kick it',
  control: 'boot',
  tries: 2,
  when: (w) => (onFoot(w) && w.hero.grounded ? hazards(w, (z) => z.kind === 'mine' && z.state === 'idle' && ahead(w, z.x, 0.9, 5) && level(w, z.y, 0.4) && seen(w, z.x, z.y + 0.2)) : null),
  where: (_w, r) => {
    const z = r as Hazard;
    if (!z.active || (z.state !== 'idle' && z.state !== 'armed')) return null;
    return { x: z.x, y: z.y + 0.18, r: 0.5 };
  },
  done: (w, _r, s) => w.puntCount > s.punt,
};

function bossUp(w: World): boolean {
  const b = w.boss;
  return !!b && b.state !== 'off' && b.state !== 'dead' && b.state !== 'dying';
}

const bossDud: CoachEntry = {
  stay: true,
  id: 'bossdud',
  words: 'Kick it back',
  control: 'boot',
  brave: true,
  slow: 1.4,
  tries: 3,
  when: (w) => (onFoot(w) && bossUp(w) ? eshots(w, (s) => s.kind === 'dud' && s.landed && !(s.hp > 0) && ahead(w, s.x, -1.5, 7) && level(w, s.y, 0.9) && seen(w, s.x, s.y + 0.2)) : null),
  where: (_w, r) => {
    const s = r as EShot;
    if (!s.active || s.kind !== 'dud') return null;
    return { x: s.x, y: s.y + 0.22, r: 0.55 };
  },
  done: (w, _r, s) => w.puntCount > s.punt,
};

const commander: CoachEntry = {
  stay: true,
  id: 'commander',
  words: 'Jump on his head',
  control: 'jump',
  mark: 'down',
  brave: true,
  slow: 1.4,
  tries: 3,
  when: (w) => {
    if (!onFoot(w) || !bossUp(w)) return null;
    const c = commanderTarget(w);
    return c && Math.abs(dx(w, c.x)) < 8.5 && seen(w, c.x, c.y) ? w.boss : null;
  },
  where: (w) => {
    const c = commanderTarget(w);
    return c ? { x: c.x, y: c.y + 0.42, r: 0.5 } : null;
  },
  done: (w, _r, s) => w.hopCount > s.hop || w.boss.dazedT > 0,
};

interface L2Thing {
  active?: boolean;
  kind?: string;
  x?: number;
  px?: number;
  y?: number;
  w?: number;
  h?: number;
  state?: string;
  warn?: number;
}

function road(w: World, f: (t: L2Thing) => boolean): L2Thing | null {
  const list = (w.l2 as { road?: L2Thing[] } | null)?.road;
  if (!Array.isArray(list)) return null;
  let best: L2Thing | null = null;
  for (const t of list) if (t && t.active && typeof t.x === 'number' && f(t) && (!best || (t.x as number) < (best.x as number))) best = t;
  return best;
}

function inView(w: World, t: L2Thing, lead = false): boolean {
  const x = t.x as number;
  const hw = typeof t.w === 'number' ? t.w / 2 : 0.5;
  const h = typeof t.h === 'number' ? t.h : 1;
  return seen(w, lead ? x - hw + 0.6 : x, (t.y ?? 0) + h * 0.5, 0.3);
}

function l2phase(w: World): string {
  const p = (w.l2 as { phase?: unknown } | null)?.phase;
  return typeof p === 'string' ? p : '';
}

function thingSpot(r: unknown, a: number, ry = 0.5): CoachSpot | null {
  const t = r as L2Thing;
  if (!t || !t.active || t.state === 'gone' || typeof t.x !== 'number') return null;
  const w = typeof t.w === 'number' ? t.w : 1;
  const h = typeof t.h === 'number' ? t.h : 1;
  return { x: lerp(t.px, t.x, a), y: (t.y ?? 0) + h * ry, r: Math.max(0.5, Math.min(1.4, Math.max(w, h) * 0.5)) };
}

const takeJeep: CoachEntry = { ...takeBoat, id: 'takejeep', when: (w) => (l2phase(w) === 'quarry' ? freeGun('jeep')(w) : null) };

const jeepGunner: CoachEntry = {
  ...gunnerHop,
  id: 'jeepgunner',
  when: (w) => {
    if (!onFoot(w)) return null;
    return vehicles(w, (v) => {
      if (v.kind !== 'jeep' || v.owner !== 'enemy') return false;
      const g = gunnerHead(v);
      return !!g && Math.abs(dx(w, g.x)) < 7 && seen(w, g.x, g.y);
    });
  },
};

const jeepHop: CoachEntry = {
  id: 'jeephop',
  words: 'Jump it',
  control: 'jump',
  mark: 'up',
  slow: 1.1,
  tries: 2,
  when: (w) => (riding(w, 'jeep') ? road(w, (t) => (t.kind === 'rock' || t.kind === 'crack') && t.state !== 'gone' && ahead(w, t.x as number, 2.5, 9) && inView(w, t)) : null),
  where: (_w, r, a) => thingSpot(r, a),
  done: (w, r) => {
    const v = riding(w, 'jeep');
    const t = r as L2Thing;
    return (!!v && v.vy > 1) || (typeof t.x === 'number' && w.hero.x > t.x + 1);
  },
};

const jeepNitro: CoachEntry = {
  id: 'nitro',
  words: 'Ram it',
  control: 'ram',
  slow: 1.1,
  tries: 2,
  when: (w) => (riding(w, 'jeep') ? road(w, (t) => t.kind === 'barricade' && t.state === 'whole' && ahead(w, t.x as number, 2.5, 9) && inView(w, t)) : null),
  where: (_w, r, a) => thingSpot(r, a),
  done: (w, r) => {
    const v = riding(w, 'jeep');
    return (r as L2Thing).state !== 'whole' || (!!v && v.ram > 0);
  },
};

const jeepLeap: CoachEntry = {
  id: 'leap',
  words: 'Ram the ramp',
  control: 'ram',
  slow: 1.4,
  tries: 1,
  when: (w) => (riding(w, 'jeep') ? road(w, (t) => (t.kind === 'ramp' || t.kind === 'ramp_stone') && ahead(w, t.x as number, 3, 10) && inView(w, t)) : null),
  where: (_w, r, a) => thingSpot(r, a, 0.4),
  done: (w) => {
    const v = riding(w, 'jeep');
    return !v || v.ram > 0;
  },
};

const archDuck: CoachEntry = {
  id: 'arch',
  words: 'Duck',
  control: 'down',
  brave: true,
  slow: 1.1,
  tries: 2,
  when: (w) => (onFoot(w) ? road(w, (t) => t.kind === 'arch' && t.state !== 'gone' && (t.x as number) - (t.w ?? 1) / 2 > w.hero.x + 0.4 && ahead(w, t.x as number, 1.5, 14) && inView(w, t, true)) : null),
  where: (_w, r, a) => {
    const t = r as L2Thing;
    const s = thingSpot(r, a, 0.5);
    if (!s || typeof t.w !== 'number') return s;
    return { x: s.x - t.w / 2 + 0.8, y: (t.y ?? 0) + 0.2, r: 0.8 };
  },
  done: (w) => w.hero.crouch,
};

function vulture(w: World): { state?: string; x?: number; y?: number; px?: number; py?: number } | null {
  const v = (w.l2 as { vulture?: { state?: string; x?: number; y?: number } } | null)?.vulture;
  return v && typeof v.x === 'number' && typeof v.y === 'number' ? v : null;
}

const vultureDud: CoachEntry = {
  ...bossDud,
  stay: true,
  id: 'vulturedud',
  words: 'Kick it up at him',
  when: (w) => {
    const v = vulture(w);
    if (!onFoot(w) || !v || v.state === 'off' || v.state === 'dead' || v.state === 'dying') return null;
    return eshots(w, (s) => s.kind === 'dud' && s.landed && ahead(w, s.x, -1.5, 7) && level(w, s.y, 0.9) && seen(w, s.x, s.y + 0.2));
  },
};

const vultureHop: CoachEntry = {
  stay: true,
  id: 'vulturehop',
  words: 'Jump on him',
  control: 'jump',
  mark: 'down',
  brave: true,
  slow: 1.3,
  tries: 2,
  when: (w) => {
    const v = vulture(w);
    return onFoot(w) && v && v.state === 'dazed' && seen(w, v.x as number, v.y as number) ? v : null;
  },
  where: (w, _r, a) => {
    const v = vulture(w);
    if (!v || v.state !== 'dazed') return null;
    return { x: lerp(v.px, v.x as number, a), y: lerp(v.py, v.y as number, a), r: 0.8 };
  },
  done: (w, _r, s) => w.hopCount > s.hop,
};

interface L3Thing {
  active?: boolean;
  x?: number;
  y?: number;
  px?: number;
  py?: number;
  warn?: number;
  t?: number;
  standing?: boolean;
  state?: string;
}

function l3list(w: World, key: string): L3Thing[] {
  const l = (w.l3 as Record<string, unknown> | null)?.[key];
  return Array.isArray(l) ? (l as L3Thing[]) : [];
}

function plane(w: World): { state?: string; x?: number; y?: number; px?: number; py?: number; roll?: number; rollCd?: number; bombCd?: number } | null {
  const p = (w.l3 as { plane?: { state?: string; x?: number; y?: number } } | null)?.plane;
  return p && typeof p.x === 'number' && typeof p.y === 'number' ? p : null;
}

function flying(w: World): boolean {
  const p = plane(w);
  return !!p && (p.state === 'fly' || p.state === 'roll');
}

const strikeRing: CoachEntry = {
  stay: true,
  id: 'strike',
  words: 'Stand on wood',
  control: 'stick',
  brave: true,
  slow: 1.0,
  tries: 2,
  when: (w) => {
    if (!onFoot(w)) return null;
    for (const s of l3list(w, 'strikes')) if (s && s.active && (s.warn ?? 0) > 0 && typeof s.x === 'number' && Math.abs(dx(w, s.x)) < 4 && seen(w, s.x, s.y ?? 0)) return s;
    return null;
  },
  where: (_w, r) => {
    const s = r as L3Thing;
    if (!s.active || !((s.warn ?? 0) > 0) || typeof s.x !== 'number') return null;
    return { x: s.x, y: (s.y ?? 0) + 0.4, r: 0.9 };
  },
  done: (_w, r) => !((r as L3Thing).warn! > 0),
};

const rodKick: CoachEntry = {
  id: 'rod',
  words: 'Kick it',
  control: 'boot',
  tries: 2,
  when: (w) => {
    if (!onFoot(w) || !w.hero.grounded) return null;
    for (const r of l3list(w, 'rods')) if (r && r.active && typeof r.x === 'number' && ahead(w, r.x, 1.5, 5.5) && level(w, r.y ?? 0, 0.6) && seen(w, r.x, (r.y ?? 0) + 0.6)) return r;
    return null;
  },
  where: (_w, r, a) => {
    const t = r as L3Thing;
    if (!t.active || typeof t.x !== 'number') return null;
    return { x: lerp(t.px, t.x, a), y: lerp(t.py, t.y ?? 0, a) + (t.standing ? 1.2 : 0.3), r: t.standing ? 0.85 : 0.6 };
  },
  done: (_w, r, s) => typeof (r as L3Thing).x === 'number' && Math.abs((r as L3Thing).x! - s.tx) > 0.4,
};

const boardPlane: CoachEntry = {
  id: 'board',
  words: 'Climb in',
  control: 'right',
  tries: 1,
  when: (w) => {
    const p = plane(w);
    return onFoot(w) && p && p.state === 'moored' && ahead(w, p.x as number, -1, 9) && seen(w, p.x as number, p.y as number) ? p : null;
  },
  where: (w) => {
    const p = plane(w);
    return p && p.state === 'moored' ? { x: p.x as number, y: (p.y as number) + 1.4, r: 0.9 } : null;
  },
  done: (w) => {
    const p = plane(w);
    return !p || p.state !== 'moored';
  },
};

function threatNear(w: World): L3Thing | null {
  const p = plane(w);
  if (!p) return null;
  for (const key of ['flak', 'strikes']) {
    for (const f of l3list(w, key)) {
      if (!f || !f.active || !((f.warn ?? 0) > 0) || typeof f.x !== 'number') continue;
      if (Math.abs(f.x - (p.x as number)) < 5 && seen(w, f.x, f.y ?? 0)) return f;
    }
  }
  return null;
}

const planeRoll: CoachEntry = {
  id: 'roll',
  words: 'Roll through it',
  control: 'jump',
  brave: true,
  slow: 1.1,
  tries: 2,
  when: (w) => (flying(w) ? threatNear(w) : null),
  where: (_w, r) => {
    const f = r as L3Thing;
    if (!f.active || !((f.warn ?? 0) > 0) || typeof f.x !== 'number') return null;
    return { x: f.x, y: f.y ?? 0, r: 0.9 };
  },
  done: (w) => {
    const p = plane(w);
    return !p || p.state === 'roll' || (p.roll ?? 0) > 0;
  },
};

const planeBomb: CoachEntry = {
  id: 'bomb',
  words: 'Drop a bomb',
  control: 'boot',
  slow: 1.4,
  tries: 2,
  when: (w) => {
    if (!flying(w)) return null;
    for (const b of l3list(w, 'barges')) if (b && b.active && b.state === 'float' && typeof b.x === 'number' && ahead(w, b.x, 2, 10) && seen(w, b.x, 0.5)) return b;
    return null;
  },
  where: (_w, r, a) => {
    const b = r as L3Thing;
    if (!b.active || b.state !== 'float' || typeof b.x !== 'number') return null;
    return { x: lerp(b.px, b.x, a), y: 0.9, r: 1.3 };
  },
  done: (w) => (plane(w)?.bombCd ?? 0) > 0,
};

const waveClimb: CoachEntry = {
  stay: true,
  id: 'wave',
  words: 'Get up high',
  control: 'jump',
  brave: true,
  slow: 1.1,
  tries: 2,
  when: (w) => {
    if (!onFoot(w)) return null;
    for (const v of l3list(w, 'waves')) if (v && v.active && (v.warn ?? 0) > 0 && typeof v.x === 'number' && seen(w, v.x, 0.8, 0.2)) return v;
    return null;
  },
  where: (_w, r) => {
    const v = r as L3Thing;
    if (!v.active || !((v.warn ?? 0) > 0) || typeof v.x !== 'number') return null;
    return { x: v.x, y: 0.9, r: 1.2 };
  },
  done: (w) => w.hero.y > 0.9,
};

export const COACH: Record<string, CoachEntry[]> = {
  l1: [firstRun, soldierHop, firstJump, firstFire, autoFire, gunnerHop, takeBoat, steerBoat, fireBoat, ramBoom, floatMine, shellBack, dudKick, drumBoot, crateOpen, spikesOver, logTrap, captiveUp, captiveTouch, aimNest, nestDuck, boulderPush, mineKick, bossDud, commander],
  l2: [soldierHop, jeepGunner, takeJeep, jeepHop, jeepNitro, jeepLeap, archDuck, vultureDud, vultureHop, shellBack, dudKick, drumBoot, crateOpen, captiveUp, captiveTouch, mineKick],
  l3: [soldierHop, boardPlane, planeRoll, planeBomb, strikeRing, rodKick, waveClimb, shellBack, dudKick, drumBoot, crateOpen, captiveUp, captiveTouch],
};

const near = { x0: 0, y0: 0, x1: 0, y1: 0 };

export function danger(w: World, ref: unknown): boolean {
  const h = w.hero;
  if (h.down || h.hurtT > 0) return true;
  const re = ref instanceof Object && 'ek' in ref ? (ref as Enemy) : null;
  for (const s of w.eshots ?? []) {
    if (!s.active || s === ref || s.kind === 'dud') continue;
    if (re && Math.abs(s.y - (re.y + 1)) < 1.3 && (s.x - h.x) * (re.x - h.x) > 0 && Math.abs(s.x - h.x) <= Math.abs(re.x - h.x) + 0.5 && s.vx * (h.x - s.x) > 0) continue;
    const d = Math.hypot(s.x - h.x, s.y - (h.y + 0.8));
    if (d < 3.2) return true;
  }
  near.x0 = h.x - 2.4;
  near.x1 = h.x + 2.4;
  near.y0 = h.y - 1.2;
  near.y1 = h.y + 2;
  for (const e of w.enemies ?? []) {
    if (e === ref || !liveEnemy(e) || e.state === 'stun') continue;
    if (e.x > near.x0 && e.x < near.x1 && e.y > near.y0 && e.y < near.y1) return true;
  }
  for (const z of w.hazards ?? []) {
    if (!z.active || z === ref) continue;
    if (z.kind === 'boulder' && (z.state === 'roll' || z.state === 'warn') && Math.abs(z.x - h.x) < 4 && Math.sign(z.vx || z.dir) === Math.sign(h.x - z.x)) return true;
    if (z.kind === 'log_swing' && (z.state === 'creak' || z.state === 'swing') && Math.abs(z.x - h.x) < 3) return true;
    if (z.kind === 'barrage' && z.marks?.some((m) => m.t > 0 && Math.abs(m.x - h.x) < m.r + 0.8)) return true;
  }
  const b = w.boss;
  if (ref !== b && b && (b.state === 'shove' || b.state === 'shoveTele') && Math.abs(b.x - h.x) < 9) return true;
  return false;
}

export function snap(w: World, ref: unknown): CoachSnap {
  const r = ref as { x?: unknown; y?: unknown } | null;
  return {
    hop: w.hopCount,
    boot: w.bootCount,
    punt: w.puntCount,
    freed: w.captivesFreed,
    x: w.hero.x,
    y: w.hero.y,
    tx: r && typeof r.x === 'number' ? r.x : 0,
    ty: r && typeof r.y === 'number' ? r.y : 0,
    t: w.time,
  };
}
