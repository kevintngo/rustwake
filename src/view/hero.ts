import { Container, Sprite } from 'pixi.js';
import type { Anim, Atlas } from './atlas';

interface HeroPose {
  x: number;
  y: number;
  face: number;
  pose: string;
  full: string;
  fullT: number;
  legs: string;
  legsT: number;
  airPhase: number;
  torso: string;
  torsoT: number;
  weapon: string;
  aimUp: boolean;
  aimAng: number;
  squash: number;
  anim: string;
  animT: number;
  vy: number;
}

export function emptyPose(): HeroPose {
  return {
    x: 0, y: 0, face: 1, pose: 'layered', full: 'hurt', fullT: 0, legs: 'idle', legsT: 0, airPhase: 0, torso: 'hold', torsoT: 0,
    weapon: 'carbine', aimUp: false, aimAng: 0, squash: 0, anim: 'idle', animT: 0, vy: 0,
  };
}

const MAX_ROT = 25;
const MAX_ROT_UP = 35;
const SET_HYST = 4;
const DEG = Math.PI / 180;
const HIP_DEFAULT: [number, number] = [0, 0.78];
const SHOULDER_DEFAULT: [number, number] = [0.08, 0.42];

const FLASH: Record<string, { key: string; alt: string; len: number; life: number }> = {
  carbine: { key: 'fx.muzzle_carbine', alt: 'fx.muzzle', len: 0.45, life: 0.09 },
  mg: { key: 'fx.muzzle_mg', alt: 'fx.muzzle', len: 0.6, life: 0.06 },
  shotgun: { key: 'fx.muzzle_shotgun', alt: 'fx.muzzle_big', len: 0.8, life: 0.12 },
  launcher: { key: 'fx.muzzle_launcher', alt: 'fx.muzzle_big', len: 0.6, life: 0.16 },
};
const OLD_FLASH_FRAMES = 4;

const FULL_ALT: Record<string, string> = { slide: 'roll', dive: 'jump', hurt: 'hurt', death: 'death', victory: 'victory' };

interface Pt2 {
  x: number;
  y: number;
}

export class HeroView {
  readonly root = new Container();
  readonly flashSpr = new Sprite();
  readonly kickSpr = new Sprite();

  private readonly body = new Container();
  private readonly legsSpr = new Sprite();
  private readonly pivot = new Container();
  private readonly torsoSpr = new Sprite();
  private readonly fullSpr = new Sprite();
  private readonly legsFl = new Sprite();
  private readonly torsoFl = new Sprite();
  private readonly fullFl = new Sprite();

  private readonly cache = new Map<string, Anim | null>();
  mode: 'layered' | 'fallback' | 'full' = 'fallback';
  readonly hip: Pt2 = { x: 0, y: 0 };
  readonly shoulder: Pt2 = { x: 0, y: 0 };
  readonly muzzle: Pt2 = { x: 0, y: 0 };
  readonly breech: Pt2 = { x: 0, y: 0 };
  readonly hand: Pt2 = { x: 0, y: 0 };
  barrel = 0;
  hasMuzzle = false;
  legsKey = '';
  torsoKey = '';
  fullKey = '';
  legsFrame = 0;
  torsoFrame = 0;
  fullFrame = 0;
  rot = 0;
  readonly foot: Pt2 = { x: 0, y: 0 };
  hasFoot = false;

  private upSet = false;
  private runDist = 0;
  private lastX = NaN;

  private rotNow = 0;
  private flashT = 9;
  private flashWeapon = 'carbine';
  private mgT = 0;
  private mgLast = 9;
  private squash0 = 0;
  private recoilT = 9;
  private recoilAmt = 0;
  private kickT = 9;
  private lastFull = '';

  constructor(private readonly atlas: Atlas) {
    for (const s of [this.legsFl, this.torsoFl, this.fullFl]) {
      s.blendMode = 'add';
      s.visible = false;
    }
    this.pivot.addChild(this.torsoSpr, this.torsoFl);
    this.body.addChild(this.fullSpr, this.fullFl, this.legsSpr, this.legsFl, this.pivot);
    this.root.addChild(this.body);
    this.flashSpr.visible = false;
    this.flashSpr.blendMode = 'add';
    this.kickSpr.visible = false;
  }

  private get(key: string): Anim | null {
    let a = this.cache.get(key);
    if (a === undefined) {
      a = this.atlas.get(key) ?? null;
      this.cache.set(key, a);
    }
    return a;
  }

  shot(weapon: string): void {
    this.flashT = weapon === 'arc' ? 9 : 0;
    this.flashWeapon = weapon;
    this.recoilT = 0;
    this.recoilAmt = weapon === 'shotgun' ? 0.07 : weapon === 'launcher' ? 0.06 : weapon === 'mg' ? 0.03 : 0.025;
    if (weapon === 'mg') this.mgLast = 0;
  }

  reset(): void {
    this.flashT = 9;
    this.mgT = 0;
    this.mgLast = 9;
    this.recoilT = 9;
    this.kickT = 9;
    this.squash0 = 0;
    this.flashSpr.visible = false;
    this.kickSpr.visible = false;
  }

  private torsoAnim(p: HeroPose, crouch: boolean): Anim | null {
    if (p.torso === 'throw') return this.get('hero.torso.throw');
    const fwd = this.get(`hero.torso.${p.weapon}.fwd`) ?? this.get('hero.torso.carbine.fwd');
    const up = crouch ? null : this.get(`hero.torso.${p.weapon}.up`) ?? this.get('hero.torso.carbine.up');
    if (!up || !fwd) {
      this.upSet = !fwd && !!up;
      return fwd ?? up;
    }
    if (typeof fwd.meta.angle !== 'number' || typeof up.meta.angle !== 'number') this.upSet = p.aimUp;
    else {
      const dF = Math.abs(p.aimAng - fwd.angle);
      const dU = Math.abs(p.aimAng - up.angle);
      if (this.upSet ? dF + SET_HYST < dU : dU + SET_HYST < dF) this.upSet = !this.upSet;
    }
    return this.upSet ? up : fwd;
  }

  private legsAnim(name: string): Anim | null {
    return this.get('hero.legs.' + name) ?? (name === 'crouch' ? null : name === 'air' ? null : this.get('hero.legs.idle'));
  }

  update(p: HeroPose, dt: number, flash: number, alpha: number): void {
    this.flashT += dt;
    this.recoilT += dt;
    this.mgLast += dt;
    this.kickT += dt;
    const dx = Number.isFinite(this.lastX) ? Math.abs(p.x - this.lastX) : 0;
    this.lastX = p.x;
    if (p.legs === 'run' && dx < 1) this.runDist = (this.runDist + dx) % 1e4;
    const root = this.root;
    root.visible = true;
    root.alpha = alpha;
    root.x = p.x;
    root.y = -p.y;
    if (p.squash > this.squash0 + 1e-4 || p.squash <= 0) this.squash0 = Math.max(0, p.squash);
    const sk = this.squash0 > 0 ? Math.max(0, Math.min(1, p.squash / this.squash0)) : 0;
    const se = sk * sk * (3 - 2 * sk);
    root.scale.set(1 + 0.08 * se, 1 - 0.14 * se);
    const face = p.face < 0 ? -1 : 1;
    this.body.scale.x = face;

    let mode: 'layered' | 'fallback' | 'full' = 'fallback';
    let legs: Anim | null = null;
    let torso: Anim | null = null;
    let full: Anim | null = null;
    let crouchFull = false;
    if (p.pose === 'full') {
      full = this.get('hero.' + p.full);
      if (full) mode = 'full';
    } else if (p.pose === 'layered') {
      const crouch = p.legs === 'crouch' && p.torso !== 'throw';
      const cr = crouch ? this.get(`hero.crouch.${p.weapon}`) : null;
      if (cr) {
        full = cr;
        mode = 'full';
        crouchFull = true;
      } else {
        legs = this.legsAnim(p.legs === 'crouch' && p.torso === 'throw' ? 'idle' : p.legs);
        torso = this.torsoAnim(p, crouch);
        if (legs && torso) mode = 'layered';
      }
    }
    this.mode = mode;
    this.hasMuzzle = false;

    const kicking = p.pose === 'full' && (p.full === 'slide' || p.full === 'dive');
    this.hasFoot = false;
    if (kicking && full && Array.isArray(full.meta.foot) && (full.meta.foot as unknown[]).length) {
      const ft = full.meta.foot as number[][];
      const t = Math.max(0, p.fullT);
      const fi = full.loop ? Math.floor(t / full.dur) % full.n : Math.min(full.n - 1, Math.floor(t / full.dur));
      const f = ft[Math.min(fi, ft.length - 1)];
      if (Array.isArray(f) && typeof f[0] === 'number' && typeof f[1] === 'number') {
        this.foot.x = p.x + f[0] * face;
        this.foot.y = p.y + f[1];
        this.hasFoot = true;
      }
    }
    if (kicking && this.lastFull !== p.full) this.kickT = 0;
    this.lastFull = p.pose === 'full' ? p.full : '';
    this.placeKick(p, kicking, face);

    if (mode === 'layered') {
      this.fullSpr.visible = this.fullFl.visible = false;
      this.legsSpr.visible = true;
      this.pivot.visible = true;
      const lg = legs!;
      let li: number;
      const stride = typeof lg.meta.stride === 'number' ? (lg.meta.stride as number) : 0;
      if (p.legs === 'air') li = Math.max(0, Math.min(lg.n - 1, Math.floor(p.airPhase * lg.n)));
      else if (p.legs === 'run' && stride > 0) li = Math.floor((this.runDist / stride) * lg.n) % lg.n;
      else li = Math.floor(Math.max(0, p.legsT) / lg.dur) % lg.n;
      this.legsKey = lg.key;
      this.legsFrame = li;
      this.setSprite(this.legsSpr, lg, li);
      const hx = lg.hip ? lg.hip[li * 2] : HIP_DEFAULT[0];
      const hy = lg.hip ? lg.hip[li * 2 + 1] : HIP_DEFAULT[1];
      const to = torso!;
      let ti = 0;
      if (p.torso === 'throw') ti = Math.min(to.n - 1, Math.floor(Math.max(0, p.torsoT) / to.dur));
      else if (p.torso === 'fire') {
        if (p.weapon === 'mg' && to.n >= 5) {
          if (this.mgLast < 0.12) {
            this.mgT += dt;
            ti = 1 + (Math.floor(this.mgT / to.dur) % 4);
          } else {
            const k = Math.floor((this.mgLast - 0.12) / to.dur);
            ti = 5 + k < to.n ? 5 + k : 0;
            this.mgT = 0;
          }
        } else {
          const k = 1 + Math.floor(Math.max(0, p.torsoT) / to.dur);
          ti = k < to.n ? k : 0;
        }
      } else this.mgT = 0;
      this.torsoKey = to.key;
      this.torsoFrame = ti;
      const sh = to.shoulder ?? SHOULDER_DEFAULT;
      const lim = to.key.endsWith('.up') ? MAX_ROT_UP : MAX_ROT;
      const want = p.torso === 'throw' ? 0 : Math.max(-lim, Math.min(lim, p.aimAng - to.angle));
      this.rotNow = dt > 0 ? this.rotNow + (want - this.rotNow) * Math.min(1, dt * 40) : want;
      if (Math.abs(this.rotNow - want) > 40) this.rotNow = want;
      this.rot = this.rotNow;
      this.pivot.x = hx + sh[0];
      this.pivot.y = -(hy + sh[1]);
      this.pivot.rotation = -this.rotNow * DEG;
      this.setSprite(this.torsoSpr, to, ti);
      this.torsoSpr.x = -sh[0];
      this.torsoSpr.y = sh[1];
      const sx = root.scale.x * face;
      const sy = root.scale.y;
      this.hip.x = p.x + hx * sx;
      this.hip.y = p.y + hy * sy;
      this.shoulder.x = p.x + (hx + sh[0]) * sx;
      this.shoulder.y = p.y + (hy + sh[1]) * sy;
      const c = Math.cos(this.rotNow * DEG);
      const s = Math.sin(this.rotNow * DEG);
      const toWorld = (lx: number, ly: number, out: Pt2): void => {
        const dx = lx - sh[0];
        const dy = ly - sh[1];
        const rx = dx * c - dy * s;
        const ry = dx * s + dy * c;
        out.x = p.x + (hx + sh[0] + rx) * sx;
        out.y = p.y + (hy + sh[1] + ry) * sy;
      };
      if (to.muzzles) {
        const mx = to.muzzles[ti * 2];
        const my = to.muzzles[ti * 2 + 1];
        toWorld(mx, my, this.muzzle);
        toWorld(sh[0] + (mx - sh[0]) * 0.38, sh[1] + (my - sh[1]) * 0.38, this.breech);
        this.hasMuzzle = p.torso !== 'throw';
      } else {
        toWorld(sh[0] + 0.55, sh[1] + 0.05, this.muzzle);
        toWorld(sh[0] + 0.15, sh[1] + 0.05, this.breech);
      }
      if (to.hand) toWorld(to.hand[0], to.hand[1], this.hand);
      else toWorld(sh[0] + 0.1, sh[1] + 0.6, this.hand);
      const barrelLocal = (to.angle + this.rotNow) * DEG;
      this.barrel = face > 0 ? barrelLocal : Math.PI - barrelLocal;
      this.legsFl.visible = this.torsoFl.visible = flash > 0.02;
      if (flash > 0.02) {
        this.copyFlash(this.legsFl, this.legsSpr, flash);
        this.copyFlash(this.torsoFl, this.torsoSpr, flash);
      }
      this.fullKey = '';
    } else {
      this.legsSpr.visible = this.legsFl.visible = false;
      this.pivot.visible = false;
      this.legsKey = this.torsoKey = '';
      let an = full;
      let fi = 0;
      let spin = 0;
      if (an && crouchFull) {
        if (p.torso === 'fire') {
          const f0 = typeof an.meta.fire === 'number' ? Math.max(1, an.meta.fire as number) : 1;
          const k = f0 + Math.floor(Math.max(0, p.torsoT) / an.dur);
          fi = k < an.n ? k : 0;
        }
      } else if (an) {
        const t = Math.max(0, p.fullT);
        fi = an.loop ? Math.floor(t / an.dur) % an.n : Math.min(an.n - 1, Math.floor(t / an.dur));
      } else {
        const r = this.fallback(p);
        an = r.anim;
        fi = r.frame;
        spin = r.spin;
      }
      this.fullKey = an ? an.key : '';
      this.fullFrame = fi;
      if (an) {
        this.fullSpr.visible = true;
        this.setSprite(this.fullSpr, an, fi);
        this.fullSpr.rotation = spin;
        const rk = this.recoilT < 0.09 && mode === 'fallback' ? this.recoilAmt * (1 - this.recoilT / 0.09) : 0;
        this.fullSpr.x = -rk;
        this.fullFl.visible = flash > 0.02;
        if (flash > 0.02) this.copyFlash(this.fullFl, this.fullSpr, flash);
        this.fullFl.rotation = spin;
        this.fullFl.x = this.fullSpr.x;
        const m = crouchFull && an.muzzles ? ([an.muzzles[fi * 2], an.muzzles[fi * 2 + 1]] as [number, number]) : an.muzzle;
        if (m && (mode === 'fallback' || crouchFull)) {
          this.muzzle.x = p.x + face * m[0];
          this.muzzle.y = p.y + m[1];
          this.hasMuzzle = true;
        } else {
          this.muzzle.x = p.x + face * 0.66;
          this.muzzle.y = p.y + 0.95;
        }
        this.breech.x = p.x + face * 0.12;
        this.breech.y = p.y + 0.95;
        this.hand.x = p.x + face * 0.25;
        this.hand.y = p.y + 1.35;
        this.hip.x = p.x;
        this.hip.y = p.y + 0.78;
        this.shoulder.x = p.x + face * 0.08;
        this.shoulder.y = p.y + 1.2;
        const bAng = crouchFull ? an.angle : p.aimAng;
        this.barrel = face > 0 ? bAng * DEG : Math.PI - bAng * DEG;
      } else {
        this.fullSpr.visible = this.fullFl.visible = false;
      }
      this.rot = 0;
    }
    this.placeFlash();
  }

  private fallback(p: HeroPose): { anim: Anim | null; frame: number; spin: number } {
    const R = this.fb;
    R.spin = 0;
    let name: string;
    let t = 0;
    if (p.pose === 'full') {
      name = FULL_ALT[p.full] ?? 'idle';
      t = p.fullT;
    } else if (p.pose === 'layered') {
      if (p.torso === 'throw') {
        name = 'throw';
        t = p.torsoT;
      } else if (p.legs === 'air') name = 'jump';
      else if (p.legs === 'crouch') name = 'crouch';
      else if (p.legs === 'run') name = p.aimUp ? 'run_up' : 'run';
      else name = p.aimUp ? 'idle_up' : 'idle';
      if (name !== 'throw') t = p.legsT;
    } else {
      name = p.anim;
      t = p.animT;
    }
    let a = this.get('hero.' + name);
    if (!a && (name === 'run_up' || name === 'idle_up')) a = this.get('hero.' + name.replace('_up', ''));
    if (!a) a = this.get('hero.idle');
    R.anim = a;
    if (!a) {
      R.frame = 0;
      return R;
    }
    if (name === 'jump') {
      if (p.pose === 'full' && p.full === 'dive') {
        R.frame = Math.min(a.n - 1, 5);
        R.spin = 0.55;
      } else if (p.pose === 'layered') R.frame = Math.max(0, Math.min(a.n - 1, Math.floor(p.airPhase * a.n)));
      else R.frame = Math.max(0, Math.min(a.n - 1, Math.floor(((10 - p.vy) / 22) * a.n)));
    } else {
      const f = Math.floor(Math.max(0, t) / a.dur);
      R.frame = a.loop ? f % a.n : Math.min(a.n - 1, f);
    }
    return R;
  }
  private readonly fb: { anim: Anim | null; frame: number; spin: number } = { anim: null, frame: 0, spin: 0 };

  private setSprite(s: Sprite, a: Anim, i: number): void {
    s.texture = a.frames[i];
    s.anchor.set(a.ax[i], a.ay[i]);
    s.scale.set(a.scale);
  }

  private copyFlash(dst: Sprite, src: Sprite, amt: number): void {
    dst.texture = src.texture;
    dst.anchor.copyFrom(src.anchor);
    dst.scale.copyFrom(src.scale);
    dst.position.copyFrom(src.position);
    dst.alpha = Math.min(1, amt) * 0.85;
  }

  private placeFlash(): void {
    const f = this.flashSpr;
    const def = FLASH[this.flashWeapon] ?? FLASH.carbine;
    const fresh = this.get(def.key);
    const a = fresh ?? this.get(def.alt);
    const life = fresh ? Math.max(def.life, fresh.n * fresh.dur * 0.6) : def.life;
    if (!a || this.flashT >= life || !this.hasMuzzle) {
      f.visible = false;
      return;
    }
    const nShow = fresh ? a.n : Math.min(a.n, OLD_FLASH_FRAMES);
    const fr = Math.min(nShow - 1, Math.floor((this.flashT / life) * nShow));
    f.visible = true;
    f.texture = a.frames[fr];
    const leftOrigin = !a.origin || a.origin === 'left';
    f.anchor.set(leftOrigin ? a.ax[fr] : 0, a.ay[fr]);
    const artLen = Math.max(0.05, leftOrigin ? a.right : a.maxW);
    f.scale.set((def.len / artLen) * a.scale);
    f.rotation = -this.barrel;
    f.x = this.muzzle.x;
    f.y = -this.muzzle.y;
  }

  private placeKick(p: HeroPose, on: boolean, face: number): void {
    const k = this.kickSpr;
    const a = this.get('fx.kick');
    if (!on || !a) {
      k.visible = false;
      return;
    }
    const life = Math.max(0.2, a.n * a.dur);
    if (this.kickT >= life) {
      k.visible = false;
      return;
    }
    const fr = Math.min(a.n - 1, Math.floor(this.kickT / a.dur));
    k.visible = true;
    k.texture = a.frames[fr];
    k.anchor.set(a.ax[fr], a.ay[fr]);
    const len = Math.max(0.05, a.origin === 'left' || !a.origin ? a.right : a.maxW);
    const sc = (1.2 / len) * a.scale;
    const dive = p.full === 'dive';
    k.scale.set(sc * face, sc);
    k.rotation = dive ? face * 40 * DEG : 0;
    const fx = this.hasFoot ? (this.foot.x - p.x) * face : dive ? 0.3 : 0.5;
    const fy = this.hasFoot ? this.foot.y - p.y : dive ? 0.15 : 0.22;
    k.x = p.x + face * fx;
    k.y = -(p.y + fy);
  }
}
