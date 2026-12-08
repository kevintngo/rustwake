import { Container, Graphics, Sprite } from 'pixi.js';
import type { Anim, Atlas } from './atlas';
import { muzzleAt } from './atlas';
import type { Tex } from './textures';
import type { WaterFx } from './water';

const INK = 0x2a1630;

interface VehicleLike {
  active: boolean;
  id: number;
  kind: string;
  x: number;
  y: number;
  px: number;
  py: number;
  face: number;
  gunFace?: number;
  hp: number;
  maxHp?: number;
  state: string;
  t: number;
  gunner: number;
  gunT: number;
  driver: boolean;
  wheel: number;
  tilt: number;
  flash: number;
  vx?: number;
  owner?: string;
  ram?: number;
  armour?: number;
  armourMax?: number;
}

export interface VehicleFx {
  smoke(x: number, y: number): void;
  spray(x: number, y: number, dir: number, k: number): void;
  speedlines(x: number, y: number, dir: number): void;
}

interface VV {
  kind: string;
  c: Container;
  turn: Container;
  crewC: Container;
  crewTurn: Container;
  hull: Sprite;
  hullFlash: Sprite;
  gun: Sprite;
  wheels: Sprite[];
  g: Graphics | null;
  smokeT: number;
  sprayT: number;
  mx: number;
  my: number;
  hasMuzzle: boolean;
  wx0: number;
  wx1: number;
  vx: number;
  bowX: number;
  wakeX: number;
  wakeT: number;
}

function pts(v: unknown): number[][] {
  return Array.isArray(v) ? (v.filter((p) => Array.isArray(p) && p.every((n: unknown) => typeof n === 'number')) as number[][]) : [];
}

export class VehicleView {
  readonly back = new Container();
  readonly root = new Container();
  readonly crew = new Container();
  private readonly views: VV[] = [];
  private time = 0;
  private shotT = 9;
  riding = false;

  constructor(
    private readonly atlas: Atlas,
    private readonly tex: Tex,
  ) {}

  clear(): void {
    for (const v of this.views) {
      v?.c.destroy({ children: true });
      v?.crewC.destroy({ children: true });
    }
    this.views.length = 0;
  }

  heroShot(): void {
    this.shotT = 0;
  }

  muzzleNear(x: number, y: number): [number, number] | null {
    let best: [number, number] | null = null;
    let bd = 1.5 * 1.5;
    for (const v of this.views) {
      if (!v || !v.c.visible || !v.hasMuzzle) continue;
      const d = (v.mx - x) ** 2 + (v.my - y) ** 2;
      if (d < bd) {
        bd = d;
        best = [v.mx, v.my];
      }
    }
    return best;
  }

  update(list: VehicleLike[], rideId: number, alpha: number, dt: number, camL: number, camR: number, fx: VehicleFx): void {
    this.time += dt;
    this.shotT += dt;
    this.riding = false;
    for (let i = 0; i < Math.max(list.length, this.views.length); i++) {
      const veh = list[i];
      let v = this.views[i];
      if (!veh || !veh.active || veh.state === 'gone') {
        if (v) v.c.visible = v.crewC.visible = false;
        continue;
      }
      if (!v || v.kind !== veh.kind) {
        if (v) {
          v.c.destroy({ children: true });
          v.crewC.destroy({ children: true });
        }
        v = this.build(veh.kind);
        this.views[i] = v;
      }
      const x = veh.px + (veh.x - veh.px) * alpha;
      const y = veh.py + (veh.y - veh.py) * alpha;
      const vis = x + 4 > camL && x - 4 < camR;
      v.c.visible = vis;
      v.crewC.visible = vis;
      v.hasMuzzle = false;
      v.wx0 = v.wx1 = NaN;
      if (!vis) continue;
      if (veh.kind === 'boat') this.drawBoat(v, veh, x, y, rideId, dt, fx);
      else this.drawJeep(v, veh, x, y, rideId, dt, fx);
      v.crewC.x = v.c.x;
      v.crewC.y = v.c.y;
      v.crewTurn.rotation = v.turn.rotation;
    }
  }

  private build(kind: string): VV {
    const c = new Container();
    (kind === 'boat' ? this.back : this.root).addChild(c);
    const turn = new Container();
    c.addChild(turn);
    const hull = new Sprite();
    const hullFlash = new Sprite();
    hullFlash.blendMode = 'add';
    hullFlash.visible = false;
    const wheels: Sprite[] = [];
    let g: Graphics | null = null;
    const body = this.atlas.get(kind === 'boat' ? 'boat.hull' : 'jeep.body');
    if (!body) {
      g = new Graphics();
      if (kind === 'boat') {
        g.poly([-2.6, -0.55, 2.6, -0.55, 2.2, 0.25, -2.4, 0.25]).fill(0x5a4a3c).stroke({ width: 0.05, color: INK });
        g.rect(-2.1, -1.0, 1.1, 0.45).fill(0x6a5a48).stroke({ width: 0.05, color: INK });
      } else {
        g.roundRect(-2.1, -1.1, 4.2, 0.7, 0.15).fill(0x6a6a48).stroke({ width: 0.05, color: INK });
        g.rect(-1.0, -1.9, 0.08, 0.8).fill(0x3a3a30);
      }
      turn.addChild(g);
    } else turn.addChild(hull, hullFlash);
    if (kind === 'jeep') {
      const wa = this.atlas.get('jeep.wheel');
      const ws = pts(body?.meta.wheels);
      for (const [wx, wy, r] of ws.length ? ws : [[-1.185, 0.365, 0.35], [1.09, 0.354, 0.35]]) {
        const s = wa ? new Sprite(wa.frames[0]) : new Sprite(this.tex.disc);
        s.anchor.set(0.5);
        const k = (2 * r) / (wa ? Math.max(0.05, wa.maxW) : 1);
        if (wa) s.scale.set(wa.scale * k);
        else {
          s.width = s.height = 2 * r;
          s.tint = 0x2a2624;
        }
        s.x = wx;
        s.y = -wy;
        turn.addChild(s);
        wheels.push(s);
      }
    }
    const gun = new Sprite();
    gun.visible = false;
    const crewC = new Container();
    const crewTurn = new Container();
    crewC.addChild(crewTurn);
    crewTurn.addChild(gun);
    this.crew.addChild(crewC);
    return { kind, c, turn, crewC, crewTurn, hull, hullFlash, gun, wheels, g, smokeT: 0, sprayT: 0, mx: 0, my: 0, hasMuzzle: false, wx0: NaN, wx1: NaN, vx: 0, bowX: NaN, wakeX: NaN, wakeT: 0 };
  }

  private setSprite(s: Sprite, a: Anim, f: number, sx: number): void {
    s.texture = a.frames[f];
    s.anchor.set(a.ax[f], a.ay[f]);
    s.scale.set(a.scale * sx, a.scale);
  }

  private drawMount(v: VV, veh: VehicleLike, body: Anim | undefined, rideId: number, ox: number, oy: number, rot: number): void {
    const gun = v.gun;
    const mount = body && Array.isArray(body.meta.mount) ? (body.meta.mount as number[]) : null;
    const wreck = veh.state === 'wreck' || veh.state === 'sink';
    if (!mount || wreck) {
      gun.visible = false;
      return;
    }
    const face = veh.face < 0 ? -1 : 1;
    const gf = (veh.gunFace ?? veh.face) < 0 ? -1 : 1;
    gun.x = mount[0] * face;
    gun.y = -mount[1];
    let a: Anim | undefined;
    let f = 0;
    const mine = rideId > 0 && rideId === veh.id;
    if (mine) {
      const firing = this.shotT < 0.16;
      a = this.atlas.get(firing ? 'hero.mount.fire' : 'hero.mount.idle') ?? this.atlas.get('gun.empty');
      if (a && a.key.startsWith('hero.')) {
        f = Math.floor((firing ? this.shotT : this.time) / a.dur) % a.n;
        this.riding = true;
      } else if (a) f = Math.min(1, a.n - 1);
    } else if (veh.gunner > 0 && veh.owner !== 'hero') {
      const firing = veh.gunner === 2 && veh.gunT >= 0.5;
      a = this.atlas.get(firing ? 'gunner.fire' : 'gunner.idle');
      if (a) f = firing ? Math.floor((veh.gunT - 0.5) / a.dur) % a.n : veh.gunner === 2 ? 0 : Math.floor((this.time + veh.id * 0.37) / a.dur) % a.n;
    } else {
      a = this.atlas.get('gun.empty');
      f = 0;
    }
    if (!a) {
      gun.visible = false;
      return;
    }
    gun.visible = true;
    this.setSprite(gun, a, f, gf);
    const m = muzzleAt(a, f);
    if (m) {
      const lx = mount[0] * face + m[0] * gf;
      const ly = mount[1] + m[1];
      const c = Math.cos(rot);
      const s = Math.sin(rot);
      v.mx = ox + lx * c - ly * s;
      v.my = oy + lx * s + ly * c;
      v.hasMuzzle = true;
    }
  }

  private drawBoat(v: VV, veh: VehicleLike, x: number, y: number, rideId: number, dt: number, fx: VehicleFx): void {
    const body = this.atlas.get('boat.hull');
    const face = veh.face < 0 ? -1 : 1;
    const beached = veh.state === 'wreck' && y > -0.05 && !!body && body.n > 2;
    v.c.x = x;
    v.c.y = -y;
    const rot = beached ? 0 : veh.tilt;
    v.turn.rotation = -rot;
    {
      const bow = Array.isArray(body?.meta.bow) ? (body!.meta.bow as number[]) : [2.6, 0.5];
      const wake = Array.isArray(body?.meta.wake) ? (body!.meta.wake as number[]) : [-2.6, 0];
      if (!beached) {
        const xa = x + face * bow[0] * 0.92;
        const xb = x + face * wake[0] * 0.95;
        v.wx0 = Math.min(xa, xb);
        v.wx1 = Math.max(xa, xb);
        v.vx = veh.state === 'sink' ? 0 : veh.vx ?? 0;
        v.bowX = xa;
        v.wakeX = xb;
      }
    }
    if (body) {
      const hurt = veh.owner === 'hero' && (veh.armourMax ?? 0) > 0 ? (veh.armour ?? 0) / (veh.armourMax ?? 1) : veh.hp / Math.max(1, veh.maxHp ?? 14);
      const f = beached ? 2 : hurt <= 0.5 || veh.state === 'sink' ? Math.min(1, body.n - 1) : 0;
      this.setSprite(v.hull, body, f, face);
      this.setSprite(v.hullFlash, body, f, face);
      v.hullFlash.visible = veh.flash > 0.02;
      v.hullFlash.alpha = Math.min(1, veh.flash) * 0.7;
      if (f === 1 && veh.state !== 'sink') {
        v.smokeT -= dt;
        if (v.smokeT <= 0) {
          v.smokeT = 0.22;
          const deck = pts(body.meta.deck);
          const cab = deck[1] ?? [-2, -1, 1];
          fx.smoke(x + face * (cab[0] + cab[1]) * 0.5, y + cab[2] + 0.1);
        }
      }
      const spd = Math.abs(veh.vx ?? 0);
      if (!beached && veh.state !== 'sink' && spd > 0.3) {
        v.sprayT -= dt;
        if (v.sprayT <= 0) {
          v.sprayT = Math.max(0.05, 0.2 - spd * 0.025);
          const bow = Array.isArray(body.meta.bow) ? (body.meta.bow as number[]) : [2.6, 0.5];
          const wake = Array.isArray(body.meta.wake) ? (body.meta.wake as number[]) : [-2.6, 0];
          fx.spray(x + face * bow[0], y + 0.02, face, Math.min(1.5, spd / 3));
          v.wakeT -= 1;
          if (v.wakeT <= 0) {
            v.wakeT = 3;
            fx.spray(x + face * wake[0], y + 0.02, -face, Math.min(0.8, spd / 5));
          }
          if ((veh.ram ?? 0) > 0) fx.speedlines(x + face * bow[0], y + bow[1], face);
        }
      }
    }
    this.drawMount(v, veh, body, rideId, x, y, rot);
  }

  water(fx: WaterFx, lane: Container): void {
    for (const v of this.views) {
      if (!v || v.kind !== 'boat' || !v.c.visible || !Number.isFinite(v.wx0)) continue;
      fx.contact(v.wx0, v.wx1, v.vx, v.bowX, v.wakeX);
      fx.reflect(v.c, lane);
      fx.reflect(v.crewC, lane);
    }
  }

  private drawJeep(v: VV, veh: VehicleLike, x: number, y: number, rideId: number, dt: number, fx: VehicleFx): void {
    const body = this.atlas.get('jeep.body');
    const face = veh.face < 0 ? -1 : 1;
    v.c.x = x;
    v.c.y = -y;
    v.turn.rotation = -veh.tilt;
    v.turn.scale.x = 1;
    if (body) {
      const f = veh.state === 'wreck' ? Math.min(2, body.n - 1) : veh.driver ? 0 : Math.min(1, body.n - 1);
      this.setSprite(v.hull, body, f, face);
      this.setSprite(v.hullFlash, body, f, face);
      v.hullFlash.visible = veh.flash > 0.02;
      v.hullFlash.alpha = Math.min(1, veh.flash) * 0.7;
    } else if (v.g) v.g.scale.x = face;
    if (veh.state === 'wreck') {
      v.smokeT -= dt;
      if (v.smokeT <= 0) {
        v.smokeT = 0.3 + Math.random() * 0.15;
        fx.smoke(x + face * 1.35, y + 1.05);
      }
    }
    const ws = pts(body?.meta.wheels);
    v.wheels.forEach((s, i) => {
      const wdef = ws[i];
      if (wdef) s.x = wdef[0] * face;
      s.rotation = veh.wheel * face;
    });
    this.drawMount(v, veh, body, rideId, x, y, veh.tilt);
  }
}
