export const DT = 1 / 60;

export const WORLD = {
  length: 286,
  minX: -8,
  maxX: 700,
  minY: -3,
  maxY: 30,
};

export const FLOAT = {
  bob: 0.04,
  period: 2.5,
  dip: 0.07,
  dipRate: 0.45,
};

export const HAZ = {
  log: {
    setAng: 1.2,
    creak: 0.6,
    damp: 0.08,
    hangDamp: 4.6,
    sway: 0.02,
    swayPer: 3.4,
    hitSpeed: 4,
    heroKnock: 6.5,
    heroVy: 8,
  },
  mine: { arm: 0.35, r: 1.5, dmg: 8, hp: 2, step: 0.4, kickV: 8.5, kickLife: 1.6, friction: 3 },
  wire: { slow: 0.4, every: 1.2, first: 0.25, knock: 1.2, enemyDmg: 1 },
  rock: { warn: 0.7, gravity: 30, back: 1.4, ahead: 1.4 },
  boulder: { speed: 6, warn: 0.8, len: 20, stepUp: 0.35, gravity: 30, heroKnock: 6 },
  barrage: { w: 12, every: 0.75, lead: 1.4, r: 1.4, dmg: 6, fall: 0.5, fallH: 8 },
  fire: { t: 2.5, h: 0.8 },
  drift: { w: 3.0, v: 1.4, every: 2.5, sinkAfter: 1.5, sinkV: 0.45, dip: 0.08 },
  sandbags: { hp: 10, slumpAt: 5, slumpH: 0.75, rounds: 14, roundsSlumped: 10 },
  floatMine: { blast: 1.6, dmg: 8, hp: 2, skidV: 5, life: 1.6 },
  boom: { w: 3.0, hp: 6 },
  gate: { hp: 30 },
};

export const RIDE = {
  boatHp: 14,
  gunnerHp: 3,
  tele: 0.5,
  rounds: 6,
  gap: 0.12,
  rest: 1.8,
  reach: 12,
  tracerSpeedMul: 1.15,
  bob: 0.03,
  bobPer: 2.7,
  dip: 0.06,
  steer: 2,
  margin: 2.8,
  ramT: 0.6,
  ramV: 6,
  ramCd: 2,
  ramMin: 4,
  gateMin: 6,
  armour: 32,
  gunDmg: 3,
  gunRate: 8,
  gunCone: 50,
  gunUp: 45,
  gunSpeed: 20,
  gunRange: 12,
  mineArmour: 4,
  sinkT: 3,
  sinkDepth: 1.3,
  current: 0.9,
  enemyV: 5,
  beachT: 0.8,
  beachVx: 7,
  beachVy: 10,
  remount: 0.8,
  wreckInv: 1.2,
  awayT: 2.0,
};

export const GEO = {
  ledge: 0.15,
  corner: 0.2,
  pierDepth: 1.5,
  waterY: -0.3,
  moveSpeed: 1.6,
  movePause: 0.8,
  crumbleShake: 0.5,
  crumbleReturn: 4,
  crumbleFall: 20,
  bounce: 17.5,
  bounceHeld: 19.5,
  squashTime: 0.18,
  ceiling: 13,
  waterInv: 1.6,
};

export const HOP = {
  minFall: -1,
  band: 0.35,
  sideGrace: 0.35,
  bounce: 11.5,
  bounceHeld: 15.5,
  heldWindow: 0.15,
  inv: 0.2,
  hitstop: 0.05,
  shieldDmg: 3,
  shieldStun: 2.5,
  nestDmg: 6,
  nestDaze: 4,
  canopyTop: 3.0,
  canopyHalfW: 0.8,
  bonkTime: 1.0,
};

export const BOOT = {
  reach: 0.8,
  kickH: 1.1,
  drumVx: 11,
  drumVy: 6,
  gravity: 30,
  bodyVx: 12,
  bodyVy: 5,
  bodyHits: 3,
  bodyDmg: 3,
  bodyStun: 1,
  shieldStagger: 0.6,
  grenadeReach: 0.9,
  returnRange: 9,
  returnSpeed: 13,
  diveDeg: 40,
  diveSpeed: 13,
  diveLand: 0.12,
  diveDmg: 4,
  diveMax: 1.2,
};

export const CHAIN = {
  lapse: 2.5,
  maxMult: 8,
  grenadesAt: 3,
  heartAt: 6,
  ammoAt: 9,
  rewardGrenades: 2,
};

export const FRAME = {
  groundFrac: 0.8,
  landscape: { minW: 14, minAbove: 6.6, rest: 0.38 },
  landscapeCompact: { minW: 12, minAbove: 5.6, rest: 0.38 },
  portrait: { minW: 9.6, minAbove: 5.6, rest: 0.3, viewFrac: 0.66 },
  heroMinPx: 60,
  compactShortSide: 500,
  big: { ppu: 80, ppuMax: 104, fill: 0.62, maxW: 15.2, maxAbove: 7.4, thin: 0.08 },
};

export const CAMERA = {
  omega: 5.2,
  dead: 0.4,
  turnRun: 1.2,
  turnFace: 0.4,
  leadOmega: 3.2,
  pan: 4,
  settle: 1.0,
  fallFollow: 1.6,
  calm: { dead: 0.8, turnRun: 2, turnFace: 0.7, leadOmega: 2.4, pan: 3, settle: 0.5, omega: 4.2, omegaY: 3.4 },
  backtrack: 4,
  bossShow: 1.8,
  bossShowFrac: 0.46,
  bossShowMax: 7.8,
  bossHeroMin: 0.1,
  bossHeroMax: 0.45,
  followAbove: 2.5,
  low: 0.3,
  high: 0.62,
  leadY: 1,
  leadV: 8,
  omegaY: 4.2,
  topZone: 0.2,
  sidePad: 0.1,
  hotMul: 2.2,
  headLead: 0.12,
  headPad: 0.12,
  footPad: 0.05,
};

export const HERO = {
  w: 0.7,
  h: 1.45,
  hLow: 0.85,
  spriteH: 1.55,
  run: 5.2,
  accGround: 60,
  accAir: 40,
  stopGround: 120,
  gravity: 41.7,
  launch: 15.0,
  fallMul: 1.5,
  cut: 0.45,
  coyote: 0.09,
  buffer: 0.12,
  maxFall: 22,
  dropThrough: 0.22,
  rollDist: 4.4,
  rollTime: 0.34,
  rollInv: 0.28,
  rollCd: 0.7,
  squash: 0.14,
  hearts: 3,
  hurtInv: 1.2,
  hurtTime: 0.26,
  knockX: 3.6,
  knockY: 5.5,
  downTime: 1.8,
  respawnInv: 2.0,
  respawnGrenades: 8,
  faceThreat: 9,
  turnHold: 0.22,
  throwTime: 0.34,
  throwRelease: 0.12,
  throwHand: [0.25, 1.35] as const,
  throwEnemyMax: 7,
  throwEnemyFrac: 0.5,
  throwPlainMax: 4.5,
  throwPlainFrac: 0.4,
  fireCycle: 0.3,
  hurtHalfW: 0.26,
  hurtTopInset: 0.12,
  muzzleFwd: [0.66, 0.95] as const,
  muzzleUp: [0.56, 1.5] as const,
  muzzleLow: [0.69, 0.42] as const,
  upDefaultDeg: 55,
  aimHold: 0.28,
};

export const AIM = {
  fwdMin: -15,
  fwdMax: 22,
  upMax: 75,
  propRange: 8,
};

export type AmmoKind = 'carbine' | 'mg' | 'shotgun' | 'launcher' | 'arc';

interface AmmoDef {
  rounds: number;
  rate: number;
  dmg: number;
  speed: number;
  range: number;
  spread: number;
  pellets: number;
  knock: number;
  radius: number;
  gravity: number;
  shake: number;
}

export const AMMO: Record<AmmoKind, AmmoDef> = {
  carbine: { rounds: -1, rate: 7, dmg: 1, speed: 24, range: 14, spread: 0, pellets: 1, knock: 0, radius: 0, gravity: 0, shake: 0.03 },
  mg: { rounds: 150, rate: 15, dmg: 1, speed: 26, range: 15, spread: 3, pellets: 1, knock: 0.6, radius: 0, gravity: 0, shake: 0.07 },
  shotgun: { rounds: 24, rate: 1.8, dmg: 1.5, speed: 22, range: 6.5, spread: 14, pellets: 7, knock: 6, radius: 0, gravity: 0, shake: 0.22 },
  launcher: { rounds: 14, rate: 1.3, dmg: 7, speed: 15, range: 14, spread: 0, pellets: 1, knock: 0, radius: 1.9, gravity: 16, shake: 0.16 },
  arc: { rounds: 40, rate: 4, dmg: 2, speed: 0, range: 7, spread: 0, pellets: 0, knock: 0, radius: 0, gravity: 0, shake: 0.05 },
};

export const GRENADE = {
  start: 8,
  max: 12,
  cooldown: 0.5,
  vx: 7.5,
  vy: 9.5,
  gravity: 24,
  fuse: 1.1,
  dmg: 8,
  radius: 2.2,
  bounceY: 0.42,
  bounceX: 0.55,
  r: 0.14,
};

export function enemyBulletSpeed(viewW: number): number {
  return 7.5 * Math.min(1, Math.max(0.75, viewW / 15));
}

export const ENGAGE_FRAC = 0.55;

export const ENEMY_BULLET = {
  r: 0.16,
  maxAlive: 6,
  life: 4,
};

export const RIFLEMAN = {
  hp: 3, w: 0.74, h: 1.45, speed: 1.6, rangeMin: 5, rangeMax: 8, windup: 0.45, cdMin: 2.2, cdMax: 3.0,
  shotY: 0.98, muzzleDx: 0.78, recover: 0.42, score: 100, firstDelay: 0.6,
};
export const RUSHER = {
  hp: 2, w: 0.74, h: 1.4, speed: 5.5, reach: 0.9, windup: 0.3, swing: 0.12, recover: 0.6, score: 150, turnDelay: 0.35,
};
export const SHIELD = {
  hp: 8, w: 1.0, h: 1.75, speed: 1.1, hold: 4.5, cycle: 3.0, lowered: 0.9, fireAt: 0.42, stagger: 0.6, score: 300,
  pistolY: 1.05,
};
export const GRENADIER = {
  hp: 3, w: 0.74, h: 1.45, cycle: 3.2, windup: 0.36, fuse: 0.7, radius: 1.5, range: 11, flight: 1.0, score: 200,
  firstDelay: 1.0, r: 0.16,
};
export const PARA = {
  hp: 2, w: 0.74, h: 1.45, fall: 1.6, sway: 0.55, swayHz: 0.45, burst: 2, burstGap: 0.2, windup: 0.4, score: 250,
};
export const NEST = {
  hp: 22, w: 2.0, h: 1.5, burst: 5, gap: 0.13, cycle: 2.4, windup: 0.6, shotY: 0.95, score: 500, explosiveMul: 2,
  aimDx: 0.45, aimY: 1.05, muzzleDx: -0.86,
};

export const BAZOOKA = {
  hp: 5, w: 0.84, h: 1.4, speed: 1.3, rangeMin: 6, rangeMax: 8.5, windup: 0.7, recover: 0.6, cycle: 3.5, firstDelay: 0.25,
  range: 11, tilt: 30, score: 300,
  near: 2.0,
  bagsDx: 1.45,
};
export const ROCKET = {
  speed: 5, hp: 1, len: 0.9, r: 0.17, blast: 1.6, life: 5, skim: 0.2, ownBags: 2.6, bagDmg: 10,
  dudLie: 1.2, dudGravity: 24,
  backSpeed: 9, backDmg: 6, bossDmg: 8, bossDaze: 1.2, backLife: 3,
};
export const SNIPER = {
  hp: 3, w: 0.8, h: 1.3, track: 1.2, lock: 0.4, rest: 1.8, firstDelay: 0.8, range: 15, score: 400,
  guard: 1.5,
  turn: 2.6,
};
export const FLAMER = {
  hp: 6, w: 0.92, h: 1.42, speed: 1.4, reach: 3.2, flare: 0.5, spray: 1.2, len: 3, rest: 1.4, score: 300,
  pilot: 0.4, coneY0: 0.12, coneY1: 0.55,
  tankHp: 2, blast: 2.4, blastDmg: 8, hopDmg: 3, hopStun: 1.5,
  front: 0.35,
  arcFront: 0,
  close: 2.0,
};
export const JETPACK = {
  hp: 3, w: 0.9, h: 1.25, dx: -0.14, hoverMin: 3.2, hoverMax: 4.6, bob: 0.25, bobHz: 0.7, speed: 2.4, strafe: 2.2,
  cycle: 2.5, firstDelay: 1.2, score: 300,
  dropWindup: 0.3,
  spinT: 0.8, burst: 1.6, burstDmg: 6,
  dip: 0.7, dipPad: 0.15, dipV: 9,
  look: 0.1,
};
export const BOMBLET = { r: 0.14, gravity: 9, radius: 1.2, life: 4 };
export const HEAVY = {
  hp: 26, w: 1.6, h: 2.15, speed: 0.8, rangeMin: 4.5, rangeMax: 6.5, spinup: 0.8, stream: 2.0, vent: 1.6, rest: 1.4,
  firstDelay: 1.0, rate: 8, sweep: 12, score: 800,
  hopDmg: 4, stagger: 0.4, drumDmg: 10, ventMul: 2,
  armour: 0.25,
  duckPad: 0.14,
};
export const SPECIALS = { room: 1.5, ask: 0.1 };
export const ARENA_HOLD = { l: 3, r: 4, pad: 0.3 };
export const JEEP = {
  hp: 18, speed: 6, brake: 9, stay: 6, gunnerHp: 3, tele: 0.5, rounds: 5, gap: 0.12, rest: 1.6, reach: 10, score: 600,
};
export const ARC = { reach: 7, links: 3, hop: 3.5, dmg: 2, stun: 0.3, life: 0.12, zapW: 3, zapT: 1, zapDmg: 2, zapEvery: 0.25 };

export const DRUM = { hp: 2, w: 0.7, h: 1.0, radius: 2.2, dmg: 6, chainDelay: 0.14 };
export const CRATE = { hp: 2, w: 0.9, h: 0.85 };
export const SANDBAGS = { w: 2.2, h: 0.9 };
export const CAPTIVE = { score: 1000, salute: 1.0, tossAt: 0.55, runSpeed: 4.6, ropeW: 0.6, ropeH: 1.2, touch: 0.7 };

export const PICKUP = {
  gravity: 30,
  w: 0.7,
  h: 0.6,
  grenades: 4,
  captiveGrenades: 5,
  medalScore: 500,
};

export const BOSS = {
  hp: 300,
  len: 7.5,
  height: 5,
  home: 274.5,
  enterFrom: 292,
  enterSpeed: 3.2,
  gap: 1.0,
  gap2: 0.7,
  bladeTop: 2.3,
  hullTop: 2.6,
  turret: { x0: -1.6, x1: 1.5, y0: 2.6, y1: 4.2 },
  commander: { x0: -0.9, x1: 0.0, y0: 4.2, y1: 5.0 },
  turretAim: [-0.4, 3.6] as const,
  shove: { telegraph: 0.9, dist: 4.5, speed: 7, waveH: 0.9, waveW: 1.1, waveDist: 10, waveSpeed: 9, raised: 2.5, reverse: 1.1 },
  dud: { lie: 2.5, dmg: 25, knock: 2, speed: 14, radius: 1.6 },
  cmd: { headTop: 4.9, headTopMg: 5.3, halfW: 0.45, dx: -0.45, dmg: 20, daze: 3 },
  deck: { y: 3.2, x0: 0.35, x1: -0.9 },
  cannon: { shells: 3, shellsP3: 5, interval: 0.38, flight: 1.0, radius: 1.6, spread: 1.9, windup: 0.5 },
  mg: { windup: 0.75, dur: 2.0, rounds: 14, far: 9, near: 2, speedMul: 2.2, puff: 3, muzzle: [-1.614, 2.58] as const },
  phase2: 0.66,
  phase3: 0.33,
  p3Speed: 1.35,
  paras: 2,
  raisedMul: 2,
  contactKnock: 6,
  slowmo: 0.8,
  slowmoScale: 0.25,
  deathChain: 2.2,
  score: 10000,
};

export const SCORE = {
  comboWindow: 2.6,
  mult(n: number): number {
    return n >= 15 ? 4 : n >= 9 ? 3 : n >= 4 ? 2 : 1;
  },
  timeBonusPar: 270,
};

export const FEEL = {
  hitstopKill: 0.07,
  hitstopBig: 0.1,
  hitstopHurt: 0.08,
  shakeExplosion: 0.42,
  shakeBig: 0.7,
  shakeHurt: 0.35,
  shakeBossStep: 0.18,
  shakeMax: 0.32,
  shakeDecay: 1.5,
  flash: 0.1,
};
