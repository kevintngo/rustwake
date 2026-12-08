import { BOSS, ENEMY_BULLET, HERO } from '../data/defs';
import { bossHeadTop, frameAt, lastFrame, muzzleAt } from './actorAtlas';
import { clamp } from './core';
import { matAt } from './materials';
import { alive, killEnemy } from './enemies';
import { hurtSandbags } from './hazards';
import { heroBox, hurtHero } from './hero';
import type { Surf } from './geom';
import type { World } from './world';
import { anvilBoxes, captainTarget, damageAnvil, startAnvil, stompCaptain } from './l3/anvil';
import { damageVulture, stompVulture, vultureBoxes, vultureCmd } from './l2/vulture';

export interface BossBox {
  on: boolean;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

const boxes: BossBox[] = [0, 1, 2, 3].map(() => ({ on: false, x0: 0, y0: 0, x1: 0, y1: 0 }));
const hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
const lim = { l: 0, r: 0 };
const OFFS = [0, -1.9, 1.9, -3.7, 3.7];
const CYCLE = ['shove', 'cannon', 'mg'] as const;

let deckSurf: Surf | null = null;
let deckWorld: World | null = null;

function live(w: World): boolean {
  const s = w.boss.state;
  return s !== 'off' && s !== 'dying' && s !== 'dead';
}

function raised(w: World): boolean {
  const b = w.boss;
  return b.state === 'raised' || b.state === 'reverse' || b.knockT > 0 || b.dazedT > 0;
}

export function bossBoxes(w: World): BossBox[] {
  if (w.l3) return anvilBoxes(w);
  if (w.l2) return vultureBoxes(w);
  const b = w.boss;
  const on = live(w);
  const front = b.x - BOSS.len / 2;
  const back = b.x + BOSS.len / 2;
  const blade = boxes[0];
  blade.on = on && !b.bladeUp;
  blade.x0 = front - 0.2;
  blade.x1 = front + 0.8;
  blade.y0 = 0;
  blade.y1 = BOSS.bladeTop;
  const hull = boxes[1];
  hull.on = on;
  hull.x0 = b.bladeUp ? front : front + 0.8;
  hull.x1 = back;
  hull.y0 = 0;
  hull.y1 = BOSS.hullTop;
  const t = boxes[2];
  t.on = on;
  t.x0 = b.x + BOSS.turret.x0;
  t.x1 = b.x + BOSS.turret.x1;
  t.y0 = BOSS.turret.y0;
  t.y1 = BOSS.turret.y1;
  const c = boxes[3];
  const hd = commanderHead(w);
  c.on = on && hd !== null;
  if (hd) {
    c.x0 = hd.x - BOSS.cmd.halfW;
    c.x1 = hd.x + BOSS.cmd.halfW;
    c.y0 = hd.y - (BOSS.commander.y1 - BOSS.commander.y0);
    c.y1 = hd.y;
  }
  return boxes;
}

function commanderHead(w: World): { x: number; y: number } | null {
  const b = w.boss;
  const key = `boss.${b.anim}`;
  const frame = b.state === 'raised' || b.knockT > 0 ? lastFrame(key) : frameAt(key, b.animT, b.windup);
  const p = bossHeadTop(b.anim, frame);
  if (p === null) return null;
  const mg = b.state === 'mg' || b.state === 'mgTele';
  headPt.x = p ? b.x - b.face * p[0] : b.x + BOSS.cmd.dx;
  headPt.y = p ? p[1] : mg ? BOSS.cmd.headTopMg : BOSS.cmd.headTop;
  return headPt;
}
const headPt = { x: 0, y: 0 };

export function startBoss(w: World): void {
  if (w.l3) return startAnvil(w);
  const b = w.boss;
  b.active = true;
  b.kind = 'boss';
  b.state = 'enter';
  b.st = 0;
  b.x = b.px = BOSS.enterFrom;
  b.y = b.py = 0;
  b.face = -1;
  b.hp = b.maxHp = BOSS.hp;
  b.phase = 1;
  b.next = 0;
  b.bladeUp = false;
  b.flash = 0;
  b.cOut = false;
  b.dyingT = 0;
  b.boomT = 0;
  b.cmdUp = false;
  b.cmdSpent = false;
  b.dazedT = 0;
  b.knockT = 0;
  b.parasAt = -1;
  b.bazookas = 0;
  b.rakeHit = false;
  b.halfDrop = false;
  b.deck.on = false;
  b.w = BOSS.len;
  b.h = BOSS.height;
  b.restartAnim('drive');
  w.events.emit('boss_enter', b.x, 0);
}

export function resetBoss(w: World): void {
  const b = w.boss;
  if (b.state === 'dead') return;
  b.state = 'off';
  b.active = false;
  b.bladeUp = false;
  b.cmdUp = false;
  b.dazedT = 0;
  b.knockT = 0;
  b.deck.on = false;
  if (deckSurf && deckWorld === w) deckSurf.on = false;
  for (const z of w.scrap) z.active = false;
}

export function damageBoss(w: World, dmg: number, x: number, y: number, part: number): 'hit' | 'block' | 'none' {
  if (w.l3) return damageAnvil(w, dmg, x, y, part);
  if (w.l2) return damageVulture(w, dmg, x, y, part);
  const b = w.boss;
  if (!live(w)) return 'none';
  if (part === 0) return 'block';
  if (part === 1 && !b.bladeUp && y < BOSS.bladeTop) return 'block';
  const mult = part === -2 ? 1 : b.bladeUp ? BOSS.raisedMul : 1;
  b.hp -= dmg * mult;
  b.flash = 1;
  w.score += 10 * mult * (part === -2 ? 5 : 1);
  w.events.emit('boss_hit', x, y, mult);
  if (b.hp <= 0) die(w);
  return 'hit';
}

export function knockBlade(w: World): void {
  const b = w.boss;
  if (!live(w)) return;
  b.knockT = BOSS.dud.knock;
  b.bladeUp = true;
  w.events.emit('boss_stop', b.x - BOSS.len / 2, 1.5);
}

export function commanderTarget(w: World): { x: number; y: number; hw: number } | null {
  if (w.l3) return captainTarget(w);
  if (w.l2) return vultureCmd(w);
  const b = w.boss;
  if (!live(w) || !b.cmdUp || b.dazedT > 0) return null;
  const p = commanderHead(w);
  if (!p) return null;
  cmdT.x = p.x;
  cmdT.y = p.y;
  cmdT.hw = BOSS.cmd.halfW;
  return cmdT;
}
const cmdT = { x: 0, y: 0, hw: 0 };

export function stompCommander(w: World): void {
  if (w.l3) return stompCaptain(w);
  if (w.l2) return stompVulture(w);
  const b = w.boss;
  if (!live(w)) return;
  const c = commanderTarget(w);
  const hx = c ? c.x : b.x + BOSS.cmd.dx;
  const hy = c ? c.y : BOSS.cmd.headTop;
  damageBoss(w, BOSS.cmd.dmg, hx, hy, -2);
  if (!live(w)) return;
  b.dazedT = BOSS.cmd.daze;
  b.cmdUp = false;
  b.cmdSpent = true;
  if (b.state === 'mg' || b.state === 'mgTele' || b.state === 'cannon' || b.state === 'cannonTele' || b.state === 'shoveTele') {
    b.state = 'idle';
    b.st = 0;
    b.count = 0;
  }
  b.restartAnim('dazed');
  w.events.emit('boss_dazed', hx, hy, BOSS.cmd.daze);
}

function die(w: World): void {
  const b = w.boss;
  b.hp = 0;
  b.state = 'dying';
  b.dyingT = 0;
  b.boomT = 0;
  b.bladeUp = false;
  b.cmdUp = false;
  b.deck.on = false;
  b.restartAnim('death');
  w.slowmo = BOSS.slowmo;
  for (const z of w.scrap) z.active = false;
  for (const s of w.eshots) s.active = false;
  for (const e of w.enemies) if (e.active && e.state !== 'dead' && e.state !== 'tumble') killEnemy(w, e, 1, 'explosion');
  w.addScore(BOSS.score, b.x, 5.4);
  w.events.emit('boss_death', b.x, 2.5);
}

function crush(w: World): void {
  const b = w.boss;
  const front = b.x - BOSS.len / 2;
  for (const e of w.enemies) {
    if (!alive(e) || e.y > 1.5 || e.state === 'air') continue;
    if (e.x + e.w / 2 > front - 0.1 && e.x - e.w / 2 < front + 0.8) killEnemy(w, e, -1, 'kick', 'crush');
  }
  for (const z of w.hazards) {
    if (!z.active || z.kind !== 'sandbags' || z.state === 'burst' || z.y > 1) continue;
    if (z.x + z.w / 2 > front - 0.1 && z.x - z.w / 2 < front + 0.8) hurtSandbags(w, z, 99);
  }
}

function contact(w: World): void {
  const b = w.boss;
  const h = w.hero;
  heroBox(w, hb);
  const front = b.x - BOSS.len / 2;
  const back = b.x + BOSS.len / 2;
  if (hb.x1 > front && hb.x0 < back && h.y < 3.0) {
    hurtHero(w, b.x, 'boss', BOSS.contactKnock);
    w.limits(lim);
    if (h.x > b.x && back + 0.45 <= Math.min(lim.r, w.cam.x + w.cam.w) - 0.35) {
      h.x = Math.max(h.x, back + 0.45);
      if (h.vx < 2) h.vx = BOSS.contactKnock;
    } else if (h.x > front - 0.45) {
      h.x = front - 0.45;
      if (h.vx > -2) h.vx = -BOSS.contactKnock;
    }
  }
}

function block(w: World): void {
  const b = w.boss;
  const h = w.hero;
  const front = b.x - BOSS.len / 2;
  const hw = HERO.w / 2;
  if (h.ride !== 0 || h.y >= 3.0 || h.x + hw <= front || h.x - hw >= b.x + BOSS.len / 2) return;
  h.x = front - hw - 0.01;
  if (h.vx > 0) h.vx = 0;
}

function startAttack(w: World): void {
  const b = w.boss;
  const kind = CYCLE[b.next % CYCLE.length];
  b.next++;
  if (kind === 'shove') {
    b.state = 'shoveTele';
    b.shovesLeft = b.phase >= 3 ? 1 : 0;
    b.st = 0;
    b.restartAnim('shove', BOSS.shove.telegraph);
    w.events.emit('boss_rev', b.x - BOSS.len / 2, 1.2);
  } else if (kind === 'cannon') {
    b.state = 'cannonTele';
    b.st = 0;
    b.count = 0;
    b.restartAnim('cannon', BOSS.cannon.windup);
    w.events.emit('glint', b.x - 2.6, 3.9, -1, BOSS.cannon.windup);
  } else {
    b.state = 'mgTele';
    b.st = 0;
    b.count = 0;
    b.cmdSpent = false;
    b.rakeHit = false;
    b.restartAnim('mg');
    mgMuzzle(w);
    w.events.emit('glint', mz.x, mz.y, -1, BOSS.mg.windup);
  }
}

function mgMuzzle(w: World): { x: number; y: number } {
  const b = w.boss;
  const m = muzzleAt('boss.mg', frameAt('boss.mg', b.animT, 0)) ?? BOSS.mg.muzzle;
  mz.x = b.x - b.face * m[0];
  mz.y = m[1];
  return mz;
}
const mz = { x: 0, y: 0 };

function mgRound(w: World, k: number): void {
  const b = w.boss;
  const M = BOSS.mg;
  const s = w.allocEShot();
  mgMuzzle(w);
  if (!s) return;
  const f = k / Math.max(1, M.rounds - 1);
  const front = b.x + b.face * (BOSS.len / 2);
  const ix = front + b.face * (M.far + (M.near - M.far) * f);
  const gy = 0;
  const dx = ix - mz.x;
  const dy = gy - mz.y;
  const d = Math.hypot(dx, dy);
  const sp = w.bulletSpeed * M.speedMul;
  s.active = true;
  s.kind = 'bullet';
  s.x = s.px = mz.x;
  s.y = s.py = mz.y;
  s.vx = (dx / d) * sp;
  s.vy = (dy / d) * sp;
  s.r = ENEMY_BULLET.r;
  s.age = 0;
  s.life = d / sp + 0.15;
  s.gravity = 0;
  s.landed = false;
  s.radius = 0;
  s.rot = Math.atan2(s.vy, s.vx);
  s.dud = false;
  s.fuse = k % M.puff === 0 ? 1 : 0;
  s.rake = true;
  s.tx = ix;
  s.ty = gy;
  w.events.emit('eshot', mz.x, mz.y, -1, 0, 'boss_mg');
}

function fireShell(w: World, n: number): void {
  const b = w.boss;
  const s = w.allocEShot();
  if (!s) return;
  const h = w.hero;
  const C = BOSS.cannon;
  const sx = b.x - 2.9;
  const sy = 4.0;
  const off = OFFS[b.count % OFFS.length] + (w.rng.next() - 0.5) * 0.6;
  const tx = clamp(h.x + off + h.vx * 0.25, w.lockX0 + 0.5, b.x - BOSS.len / 2 - 0.8);
  const ty = w.phys.supportY(tx, h.y + 0.3);
  const T = C.flight;
  const g = 20;
  const duds = b.phase >= 3 ? 2 : 1;
  s.active = true;
  s.kind = 'cannon';
  s.dud = b.count >= n - duds;
  s.x = s.px = sx;
  s.y = s.py = sy;
  s.vx = (tx - sx) / T;
  s.vy = (ty - sy + 0.5 * g * T * T) / T;
  s.gravity = g;
  s.r = 0.22;
  s.age = 0;
  s.life = T + 1 + (s.dud ? BOSS.dud.lie : 0);
  s.fuse = T;
  s.tx = tx;
  s.ty = ty;
  s.radius = s.dud ? 0.6 : C.radius;
  s.landed = false;
  w.events.emit('boss_cannon', sx, sy, tx, ty, s.dud ? 'dud' : '');
}

function updateDeck(w: World): void {
  const b = w.boss;
  if (!deckSurf || deckWorld !== w) {
    deckSurf = w.phys.addSurf('oneway', 0, 0, BOSS.deck.y, BOSS.deck.y, false, false);
    deckWorld = w;
  }
  const stopped =
    b.state === 'idle' ||
    b.state === 'shoveTele' ||
    b.state === 'raised' ||
    b.state === 'cannonTele' ||
    b.state === 'cannon' ||
    b.state === 'mgTele' ||
    b.state === 'mg';
  const front = b.x - BOSS.len / 2;
  const s = deckSurf;
  const was = s.on;
  s.x0 = front + BOSS.deck.x0;
  s.x1 = b.x + BOSS.len / 2 - 0.4;
  s.y = s.py = s.y0 = BOSS.deck.y;
  s.on = stopped && live(w);
  b.deck.on = s.on;
  b.deck.x0 = s.x0;
  b.deck.x1 = s.x1;
  b.deck.y = s.y;
  const h = w.hero;
  if (was && !s.on && h.grounded && h.on === w.phys.surfs.indexOf(s)) {
    h.grounded = false;
    h.on = -1;
    h.vy = 9;
    h.vx = -5;
    h.inv = Math.max(h.inv, 0.6);
    w.events.emit('jump', h.x, h.y);
  }
}

export function updateBoss(w: World, dt: number): void {
  const b = w.boss;
  if (b.state === 'off') return;
  b.px = b.x;
  b.py = b.y;
  b.animT += dt;
  if (b.flash > 0) b.flash = Math.max(0, b.flash - dt * 10);
  updateDeck(w);

  if (b.state === 'dead') {
    block(w);
    commander(w, dt);
    return;
  }
  if (b.state === 'dying') {
    block(w);
    b.dyingT += dt;
    b.boomT -= dt;
    if (b.boomT <= 0 && b.dyingT < BOSS.deathChain + 0.2) {
      b.boomT = 0.16 + w.rng.next() * 0.1;
      const x = b.x + w.rng.range(-BOSS.len / 2, BOSS.len / 2);
      const y = w.rng.range(0.5, 4.2);
      const ev = w.events.emit('explode', x, y, w.rng.range(1.2, 2.2), 0, 'boss');
      ev.sy = 0;
      ev.g = y < 0.75 ? 1 : 0;
      ev.cause = 'vehicle';
      ev.surf = ev.g ? matAt(w, x, 0.02, 0.2) : 'metal';
      if (Math.floor(b.dyingT * 10) % 3 === 0) w.events.emit('debris', x, y, 0, 0, 'metal');
    }
    if (!b.cOut && b.dyingT > 0.9) {
      b.cOut = true;
      b.cx = b.x - 0.4;
      b.cy = 4.6;
      b.cvx = -2.6;
      b.cvy = 10;
      w.events.emit('commander_out', b.cx, b.cy);
    }
    commander(w, dt);
    if (b.dyingT >= BOSS.deathChain) {
      b.state = 'dead';
      const ev = w.events.emit('explode', b.x, 0, 3.4, 1, 'boss_final');
      ev.g = 1;
      ev.sy = 0;
      ev.cause = 'vehicle';
      ev.surf = matAt(w, b.x, 0.02, 0.2);
      w.events.emit('debris', b.x, 1.5, 0, 0, 'metal');
      w.clearArena();
      w.win();
    }
    return;
  }

  const ratio = b.hp / b.maxHp;
  const ph = ratio < BOSS.phase3 ? 3 : ratio < BOSS.phase2 ? 2 : 1;
  if (ph !== b.phase) {
    b.phase = ph;
    w.events.emit('boss_phase', b.x, 3, ph);
  }
  if (ratio < 0.5 && b.bazookas === 0 && b.state === 'idle' && CYCLE[b.next % CYCLE.length] !== 'shove') {
    b.bazookas = 2;
    const front = BOSS.home - BOSS.len / 2;
    w.queue({ k: 'bazooka', x: front - 0.9, y: 0, drop: true, bags: true }, -1);
    w.queue({ k: 'bazooka', x: front - 4.35, y: 0, drop: true, bags: true, d: 1.6 }, -1);
  }
  if (ratio < 0.5 && !b.halfDrop) {
    b.halfDrop = true;
    w.halfDrop();
  }
  const spd = b.phase >= 3 ? BOSS.p3Speed : 1;
  const S = BOSS.shove;
  if (b.knockT > 0) b.knockT -= dt;

  if (b.dazedT > 0) {
    b.dazedT -= dt;
    b.bladeUp = true;
    b.cmdUp = false;
    b.setAnim('dazed');
    if (b.dazedT <= 0) {
      b.dazedT = 0;
      b.st = 0;
      b.setAnim('drive');
    }
    contact(w);
    return;
  }

  switch (b.state) {
    case 'enter':
      b.x -= BOSS.enterSpeed * dt;
      b.setAnim('drive');
      if (b.x <= BOSS.home) {
        b.x = BOSS.home;
        b.state = 'idle';
        b.st = 0;
        w.events.emit('boss_ready', b.x, 0);
      }
      break;
    case 'idle':
      b.st += dt;
      b.setAnim('drive');
      if (b.st >= (ratio < 0.5 ? BOSS.gap2 : BOSS.gap)) {
        if (b.phase >= 2 && b.next > 0 && b.next % CYCLE.length === 0 && b.parasAt !== b.next) {
          b.parasAt = b.next;
          let alive = 0;
          for (const e of w.enemies) if (e.active && e.state !== 'dead') alive++;
          if (alive < 3) for (let i = 0; i < BOSS.paras; i++) w.queue({ k: 'para', side: 'T', f: 0.25 + i * 0.3, d: i * 0.7 }, -1);
        }
        startAttack(w);
      }
      break;
    case 'shoveTele':
      b.st += dt * spd;
      if (b.st >= S.telegraph) {
        b.state = 'shove';
        b.st = 0;
        b.shoveFrom = b.x;
        for (const z of w.scrap) {
          if (z.active) continue;
          z.active = true;
          z.attached = true;
          z.x = z.px = b.x - BOSS.len / 2 - S.waveW / 2;
          z.y = 0;
          z.w = S.waveW;
          z.h = S.waveH;
          z.vx = -S.speed;
          z.left = S.waveDist;
          z.age = 0;
          z.hit = false;
          break;
        }
        w.events.emit('boss_shove', b.x - BOSS.len / 2, 0.5);
      }
      break;
    case 'shove': {
      b.x -= S.speed * spd * dt;
      crush(w);
      for (const z of w.scrap) if (z.active && z.attached) z.x = b.x - BOSS.len / 2 - S.waveW / 2;
      if (b.shoveFrom - b.x >= S.dist) {
        b.x = b.shoveFrom - S.dist;
        for (const z of w.scrap) {
          if (z.active && z.attached) {
            z.attached = false;
            z.vx = -S.waveSpeed;
          }
        }
        b.state = 'raised';
        b.st = 0;
        b.cmdSpent = false;
        w.events.emit('boss_stop', b.x - BOSS.len / 2, 0.5);
      }
      break;
    }
    case 'raised':
      b.st += dt * spd;
      b.setAnim('drive');
      if (b.st >= S.raised) {
        b.state = 'reverse';
        b.st = 0;
        b.shoveFrom = b.x;
      }
      break;
    case 'reverse': {
      b.st += dt * spd;
      const k = Math.min(1, b.st / S.reverse);
      b.x = b.shoveFrom + (BOSS.home - b.shoveFrom) * k * k * (3 - 2 * k);
      b.setAnim('drive');
      if (k >= 1) {
        b.x = BOSS.home;
        if (b.shovesLeft > 0) {
          b.shovesLeft--;
          b.state = 'shoveTele';
          b.st = S.telegraph * 0.35;
          b.restartAnim('shove', S.telegraph * 0.65);
          w.events.emit('boss_rev', b.x - BOSS.len / 2, 1.2);
        } else {
          b.state = 'idle';
          b.st = 0;
        }
      }
      break;
    }
    case 'cannonTele':
      b.st += dt * spd;
      if (b.st >= BOSS.cannon.windup) {
        b.state = 'cannon';
        b.st = 0;
        b.count = 0;
      }
      break;
    case 'cannon': {
      b.st -= dt * spd;
      const n = b.phase >= 3 ? BOSS.cannon.shellsP3 : BOSS.cannon.shells;
      if (b.st <= 0 && b.count < n) {
        fireShell(w, n);
        b.count++;
        b.st = BOSS.cannon.interval;
      }
      if (b.count >= n && b.st <= 0) {
        b.state = 'idle';
        b.st = -Math.max(0, BOSS.cannon.flight - BOSS.cannon.interval / spd);
        b.count = 0;
      }
      break;
    }
    case 'mgTele':
      b.st += dt;
      b.setAnim('mg');
      if (b.st >= BOSS.mg.windup) {
        b.state = 'mg';
        b.st = 0;
        b.count = 0;
      }
      break;
    case 'mg': {
      b.st += dt * spd;
      b.setAnim('mg');
      const every = BOSS.mg.dur / BOSS.mg.rounds;
      while (b.count < BOSS.mg.rounds && b.st >= b.count * every) {
        mgRound(w, b.count);
        b.count++;
      }
      if (b.count >= BOSS.mg.rounds && b.st >= BOSS.mg.dur + 0.2) {
        b.state = 'idle';
        b.st = 0;
        b.count = 0;
      }
      break;
    }
  }
  b.bladeUp = raised(w);
  b.cmdUp = !b.cmdSpent && (b.state === 'raised' || b.state === 'mgTele' || b.state === 'mg');
  contact(w);
}

function commander(w: World, dt: number): void {
  const b = w.boss;
  if (!b.cOut) return;
  if (b.cvy !== 0 || b.cy > 0) {
    b.cvy -= 30 * dt;
    b.cx += b.cvx * dt;
    b.cy += b.cvy * dt;
    const floor = w.phys.supportY(b.cx, b.cy + 0.1);
    if (b.cy <= floor && b.cvy < 0) {
      b.cy = floor;
      if (b.cvy < -5) {
        b.cvy = -b.cvy * 0.3;
        b.cvx *= 0.5;
        w.events.emit('land', b.cx, b.cy, 8);
      } else {
        b.cvy = 0;
        b.cvx = 0;
      }
    }
  }
}
