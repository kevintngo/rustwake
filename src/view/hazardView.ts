import { Container, Graphics, Sprite, type Texture } from 'pixi.js';
import type { Anim, Atlas } from './atlas';
import { sliceSprites, stripSprites, WATER_Y } from './geo';
import type { Tex } from './textures';
import type { WaterFx } from './water';

const INK = 0x2a1630;

interface HazardLike {
  active: boolean;
  id: number;
  kind: string;
  x: number;
  y: number;
  px: number;
  py: number;
  w: number;
  h: number;
  state: string;
  t: number;
  ang: number;
  pivotX: number;
  pivotY: number;
  len: number;
  marks: { x: number; y?: number; t: number; r: number }[];
  def: number;
  dir: number;
  dip?: number;
}

interface WorldLike {
  hazards: HazardLike[];
  level: { hazards?: { trig?: number; dir?: number }[] };
}

interface HV {
  key: string;
  c: Container;
  frames: Container[];
  frame: number;
  rig: Container | null;
  extra: Sprite[];
  g: Graphics | null;
  shadow: Sprite | null;
  back: boolean;
  wx0: number;
  wx1: number;
  heavy: number;
  str: number;
  shade: number;
  id: number;
  pd: number;
  ring: boolean;
  t0: number;
}

const BOOM_SINK = 0.8;

function pt(v: unknown, d: [number, number]): [number, number] {
  return Array.isArray(v) && typeof v[0] === 'number' && typeof v[1] === 'number' ? [v[0], v[1]] : d;
}

function num(v: unknown, d: number): number {
  return typeof v === 'number' && Number.isFinite(v) ? v : d;
}

const FRAME: Record<string, Record<string, number>> = {
  spikes: { broken: 1 },
  mine: { armed: 1 },
  wire: { flat: 1 },
  sandbags: { slumped: 1, burst: 2 },
  boom: { smashed: 1 },
  gate: { burst: 1 },
};

export class HazardView {
  readonly back = new Container();
  readonly root = new Container();
  private readonly views: HV[] = [];
  private readonly markers: Sprite[] = [];
  private readonly markerG = new Graphics();
  private time = 0;

  constructor(
    private readonly atlas: Atlas,
    private readonly tex: Tex,
  ) {
    this.root.addChild(this.markerG);
  }

  clear(): void {
    for (const v of this.views) v?.c.destroy({ children: true });
    this.views.length = 0;
    for (const m of this.markers) m.visible = false;
    this.markerG.clear();
  }

  update(w: WorldLike, alpha: number, dt: number, camL: number, camR: number, surface: (x: number, y: number) => number): void {
    this.time += dt;
    const list = w.hazards ?? [];
    let nm = 0;
    this.markerG.clear();
    for (let i = 0; i < Math.max(list.length, this.views.length); i++) {
      const z = list[i];
      let v = this.views[i];
      const live = !!z && z.active && z.kind !== 'firepatch' && z.state !== 'gone';
      if (!live) {
        if (v) v.c.visible = false;
        continue;
      }
      const key = z.kind + ':' + z.w.toFixed(2);
      if (!v || v.key !== key) {
        if (v) v.c.destroy({ children: true });
        v = this.build(z, key);
        this.views[i] = v;
      }
      if (v.id !== z.id) {
        v.id = z.id;
        v.frame = -1;
        v.c.rotation = 0;
        for (const f of v.frames) f.rotation = 0;
        if (v.rig && z.kind !== 'log_swing') v.rig.rotation = 0;
        v.pd = z.dip ?? 0;
        v.ring = false;
        v.t0 = z.kind === 'boom' && z.state !== 'whole' ? -1e9 : NaN;
      }
      if (z.kind === 'boom') {
        if (z.state === 'whole') v.t0 = NaN;
        else if (Number.isNaN(v.t0)) {
          v.t0 = this.time;
          v.ring = true;
        }
      }
      const x = z.px + (z.x - z.px) * alpha;
      const y = z.py + (z.y - z.py) * alpha;
      const reach = z.kind === 'log_swing' ? z.len + 3 : Math.max(2, z.w + 1);
      const vis = x + reach > camL - 1 && x - reach < camR + 1;
      v.c.visible = vis;
      v.wx0 = v.wx1 = NaN;
      if (z.kind === 'barrage') {
        for (const m of z.marks) nm = this.marker(nm, m, surface);
        continue;
      }
      if (!vis) continue;
      this.draw(v, z, x, y, w, surface);
    }
    for (let i = nm; i < this.markers.length; i++) this.markers[i].visible = false;
  }

  private sprite(a: Anim, i: number): Sprite {
    const s = new Sprite(a.frames[i]);
    s.anchor.set(a.ax[i], a.ay[i]);
    s.scale.set(a.scale, a.scale);
    return s;
  }

  private build(z: HazardLike, key: string): HV {
    const back = z.kind === 'drift_log' || z.kind === 'boom' || z.kind === 'gate' || z.kind === 'float_mine';
    const c = new Container();
    (back ? this.back : this.root).addChild(c);
    const v: HV = { key, c, frames: [], frame: -1, rig: null, extra: [], g: null, shadow: null, back, wx0: NaN, wx1: NaN, heavy: 0, str: 1, shade: 1, id: -1, pd: 0, ring: false, t0: NaN };
    if (z.kind === 'barrage') return v;
    const artKey: Record<string, string> = {
      log_swing: 'haz.log',
      spikes: 'haz.spikes',
      mine: 'haz.mine',
      wire: 'haz.wire',
      rockfall: 'haz.crack',
      boulder: 'haz.boulder',
      sandbags: 'haz.sandbags',
      drift_log: 'haz.drift_log',
      boom: 'haz.boom',
      gate: 'haz.gate',
      float_mine: 'haz.float_mine',
    };
    const a = this.atlas.get(artKey[z.kind] ?? '');
    const sliced = z.kind === 'wire' || z.kind === 'drift_log' || z.kind === 'boom';
    if (z.kind === 'log_swing') {
      const rig = new Container();
      c.addChild(rig);
      v.rig = rig;
      const rope = this.atlas.get('sup.rope');
      const rings: [number, number][] = Array.isArray(a?.meta.rings) ? (a!.meta.rings as [number, number][]) : [[-0.8, 0.5], [0.8, 0.5]];
      const ringY = rings.length ? rings[0][1] : 0.5;
      const down = z.len + ringY;
      for (const [rx, ry] of rings) {
        const len = Math.max(0.3, down - ry);
        if (rope) {
          const box = new Container();
          stripSprites(rope, len, (s) => box.addChild(s));
          box.x = rx;
          rig.addChild(box);
        } else {
          const g = new Graphics();
          g.moveTo(rx, 0).lineTo(rx, len).stroke({ width: 0.07, color: 0x9a7a50 });
          rig.addChild(g);
        }
      }
      const body = new Container();
      body.y = down;
      if (a) body.addChild(this.sprite(a, 0));
      else body.addChild(new Graphics().roundRect(-1.6, -0.45, 3.2, 0.9, 0.4).fill(0x6a4a30).stroke({ width: 0.04, color: INK }));
      rig.addChild(body);
      const peg = this.atlas.get('haz.peg');
      for (let k = 0; k < 2; k++) {
        const s = peg ? this.sprite(peg, 0) : new Sprite(this.tex.white);
        if (!peg) {
          s.anchor.set(0.5, 1);
          s.width = 0.12;
          s.height = 0.5;
          s.tint = 0x5a4030;
        }
        c.addChild(s);
        v.extra.push(s);
      }
      v.g = new Graphics();
      c.addChild(v.g);
      return v;
    }
    if (a && sliced) {
      for (let f = 0; f < a.n; f++) {
        const fc = new Container();
        for (const s of sliceSprites(a, f, Math.max(0.3, z.w), 0, false)) fc.addChild(s);
        if (a.top < 0) fc.y = -(a.rects[f][5] ?? a.rects[f][3]) * a.scale;
        fc.visible = false;
        c.addChild(fc);
        v.frames.push(fc);
      }
      return v;
    }
    if (z.kind === 'rockfall') {
      v.shadow = this.shadow(c);
      for (const k of ['haz.crack', 'haz.chunk']) {
        const fc = new Container();
        const ak = this.atlas.get(k);
        if (ak) fc.addChild(this.sprite(ak, 0));
        else fc.addChild(new Graphics().rect(-1, k === 'haz.crack' ? 0 : -0.6, 2, 1.2).fill(0x8a8070).stroke({ width: 0.04, color: INK }));
        fc.visible = false;
        c.addChild(fc);
        v.frames.push(fc);
      }
      const rub = this.atlas.get('haz.rubble');
      const fc = new Container();
      if (rub) for (const s of sliceSprites(rub, 0, Math.max(0.5, z.w), 0, false)) fc.addChild(s);
      else fc.addChild(new Graphics().roundRect(0, 0, z.w, 1, 0.2).fill(0x8a8070).stroke({ width: 0.04, color: INK }));
      fc.visible = false;
      c.addChild(fc);
      v.frames.push(fc);
      return v;
    }
    if (z.kind === 'boulder') v.shadow = this.shadow(c);
    if (z.kind === 'float_mine') {
      const ch = this.atlas.get('sup.chain');
      const box = new Container();
      const len = 2.2;
      if (ch) stripSprites(ch, len, (s) => {
        s.y -= len;
        box.addChild(s);
      });
      else box.addChild(new Graphics().moveTo(0, -len).lineTo(0, 0).stroke({ width: 0.06, color: 0x4a4440 }));
      box.scale.y = -1;
      c.addChild(box);
      v.rig = box;
    }
    if (a) {
      for (let f = 0; f < a.n; f++) {
        const fc = new Container();
        fc.addChild(this.sprite(a, f));
        fc.visible = false;
        c.addChild(fc);
        v.frames.push(fc);
      }
    } else {
      const fc = new Container();
      fc.addChild(fallback(z));
      c.addChild(fc);
      v.frames.push(fc);
    }
    if (z.kind === 'mine') {
      const glow = new Sprite(this.tex.orb);
      glow.anchor.set(0.5);
      glow.blendMode = 'add';
      glow.tint = 0xff5030;
      glow.visible = false;
      c.addChild(glow);
      v.extra.push(glow);
    }
    return v;
  }

  private shadow(c: Container): Sprite {
    const s = new Sprite(this.tex.shadow);
    s.anchor.set(0.5);
    s.tint = 0x1e1428;
    s.width = 2;
    s.height = 0.3;
    s.visible = false;
    c.addChild(s);
    return s;
  }

  setShadow(tint: number, alpha: number): void {
    this.shadowTint = tint;
    this.shadowA = alpha;
  }

  private shadowTint = 0x1e1428;
  private shadowA = 1;

  private sunk(v: HV): number {
    return Number.isNaN(v.t0) ? 0 : Math.max(0, Math.min(1, (this.time - v.t0) / BOOM_SINK));
  }

  private show(v: HV, f: number): void {
    const n = v.frames.length;
    if (!n) return;
    const k = Math.max(0, Math.min(n - 1, f));
    if (k === v.frame) return;
    for (let i = 0; i < n; i++) v.frames[i].visible = i === k;
    v.frame = k;
  }

  private draw(v: HV, z: HazardLike, x: number, y: number, w: WorldLike, surface: (x: number, y: number) => number): void {
    const c = v.c;
    c.rotation = 0;
    c.alpha = 1;
    c.x = x;
    c.y = -y;
    v.heavy = 0;
    v.str = 1;
    v.shade = 1;
    if (z.kind === 'drift_log') {
      const top = -num(this.atlas.get('haz.drift_log')?.meta.waterline, -0.272);
      const dip = z.dip ?? 0;
      const up = top - dip;
      if (up > -0.2) {
        v.wx0 = x + 0.05;
        v.wx1 = x + Math.max(0.3, z.w) - 0.05;
        v.heavy = Math.max(0, Math.min(1, up / 0.12));
        v.str = up > 0 ? 1 : 0.45 * (1 + up / 0.2);
        v.shade = 0.35;
      }
      if (v.pd >= top && dip < top && z.state === 'float') v.ring = true;
      v.pd = dip;
    } else if (z.kind === 'boom') {
      const k = this.sunk(v);
      if (k < 1) {
        v.wx0 = x + 0.05;
        v.wx1 = x + Math.max(0.3, z.w) - 0.05;
        v.str = 1 - k;
      }
    } else if (z.kind === 'gate') {
      v.wx0 = x - 1.5;
      v.wx1 = x + 1.5;
    } else if (z.kind === 'float_mine') {
      const d = Math.abs(y - 0.08 - WATER_Y);
      if (d < 0.3) {
        v.wx0 = x - 0.32;
        v.wx1 = x + 0.32;
        v.str = 1 - d / 0.3;
      }
    }
    switch (z.kind) {
      case 'log_swing': {
        const rig = v.rig!;
        c.x = 0;
        c.y = 0;
        rig.x = z.pivotX;
        rig.y = -z.pivotY;
        rig.rotation = -z.ang;
        const d = w.level.hazards?.[z.def];
        const dir = z.dir || 1;
        const tx = d?.trig ?? z.pivotX - dir * 1.5;
        const gy = surface(tx, z.pivotY);
        const peg = this.atlas.get('haz.peg');
        const set = z.state === 'set';
        const wire = pt(peg?.meta.wire, [0.07, 0.19]);
        const [a, b] = v.extra;
        a.x = tx - 0.55;
        a.y = -gy;
        b.x = tx + 0.55;
        b.y = -gy;
        if (peg) {
          a.texture = peg.frames[set ? 0 : Math.min(1, peg.n - 1)];
          a.scale.set(peg.scale, peg.scale);
          b.texture = peg.frames[0];
          b.scale.set(-peg.scale, peg.scale);
        }
        const g = v.g!;
        g.clear();
        const ax = a.x + wire[0];
        const bx = b.x - wire[0];
        const wy = -(gy + wire[1]);
        if (set) g.moveTo(ax, wy).lineTo(bx, wy).stroke({ width: 0.025, color: 0xe8dcc0, alpha: 0.9 });
        else g.moveTo(bx, wy).quadraticCurveTo(bx - 0.3, -gy, bx - 0.7, -gy - 0.01).stroke({ width: 0.025, color: 0xd8ccb0, alpha: 0.8 });
        if (z.state === 'creak') rig.rotation += Math.sin(this.time * 60) * 0.006;
        break;
      }
      case 'rockfall': {
        const sh = v.shadow!;
        const ground = surface(z.x, z.y - 0.3);
        if (z.state === 'idle' || z.state === 'warn') {
          this.show(v, 0);
          const warn = z.state === 'warn';
          c.x = x + (warn ? Math.sin(this.time * 55) * 0.03 : 0);
          sh.visible = warn;
          sh.x = 0;
          sh.y = -(ground - y) + 0.02;
          const k = warn ? Math.min(1, z.t / 0.7) : 0;
          sh.width = 2.2 * (0.6 + 0.4 * k);
          sh.height = 0.35;
          sh.alpha = (0.25 + 0.35 * k) * this.shadowA;
          sh.tint = this.shadowTint;
        } else if (z.state === 'fall') {
          this.show(v, 1);
          v.frames[1].rotation = Math.min(0.25, z.t * 0.6) * (z.dir || 1);
          sh.visible = true;
          sh.x = 0;
          sh.y = -(ground - y) + 0.02;
          const hgt = Math.max(0, y - ground);
          sh.width = 2.2 * Math.max(0.6, 1 - hgt * 0.05);
          sh.height = 0.35;
          sh.alpha = Math.max(0.2, 0.6 - hgt * 0.05) * this.shadowA;
          sh.tint = this.shadowTint;
        } else {
          this.show(v, 2);
          sh.visible = false;
          c.x = x - z.w / 2;
        }
        break;
      }
      case 'boulder': {
        this.show(v, 0);
        for (const f of v.frames) f.rotation = z.ang;
        const sh = v.shadow!;
        const ground = surface(x, y);
        const hgt = Math.max(0, y - z.h / 2 - ground);
        sh.x = 0;
        sh.y = -(ground - y) + 0.02;
        sh.width = z.w * Math.max(0.5, 1 - hgt * 0.15);
        sh.height = 0.3;
        sh.visible = true;
        sh.alpha = Math.max(0.15, 0.5 - hgt * 0.1) * this.shadowA;
        sh.tint = this.shadowTint;
        if (z.state === 'warn') for (const f of v.frames) f.rotation = Math.sin(this.time * 30) * 0.05;
        break;
      }
      case 'mine': {
        this.show(v, z.state === 'armed' ? 1 : 0);
        const glow = v.extra[0];
        if (glow) {
          const a = this.atlas.get('haz.mine');
          const dot = pt(a?.meta.dot, [0, 0.17]);
          glow.visible = z.state === 'armed' || (z.state === 'idle' && Math.sin(this.time * 3) > 0.6);
          glow.x = dot[0];
          glow.y = -dot[1];
          const p = z.state === 'armed' ? 0.6 + 0.4 * Math.sin(this.time * 24) : 0.35;
          glow.width = glow.height = 0.32 * (0.8 + 0.4 * p);
          glow.alpha = p;
        }
        break;
      }
      case 'drift_log':
      case 'boom': {
        this.show(v, FRAME[z.kind]?.[z.state] ?? 0);
        if (z.kind === 'boom') {
          c.y = -(y + num(this.atlas.get('haz.boom')?.meta.surfaceY, 1.12));
          const k = this.sunk(v);
          if (k > 0) {
            const e = 1 - (1 - k) * (1 - k);
            c.y += e * 1.3;
            c.rotation = e * 0.06;
            c.alpha = 1 - e;
            c.visible = k < 1;
          }
        }
        break;
      }
      case 'float_mine': {
        this.show(v, 0);
        const a = this.atlas.get('haz.float_mine');
        const ring = pt(a?.meta.ring, [0, -0.53]);
        const rig = v.rig!;
        rig.x = ring[0];
        rig.y = -ring[1];
        rig.visible = y + ring[1] > WATER_Y - 0.6;
        c.rotation = Math.sin(this.time * 1.7 + z.id) * 0.06;
        break;
      }
      default:
        this.show(v, FRAME[z.kind]?.[z.state] ?? 0);
    }
  }

  water(fx: WaterFx, lane: Container): void {
    for (const v of this.views) {
      if (!v || !v.back || !v.c.visible) continue;
      if (v.ring) {
        v.ring = false;
        if (Number.isFinite(v.wx0)) fx.ring(v.wx0, v.wx1);
      }
      if (!Number.isFinite(v.wx0)) continue;
      fx.contact(v.wx0, v.wx1, 0, NaN, NaN, v.heavy, v.str);
      if (v.str > 0.6) fx.reflect(v.c, lane, v.shade);
    }
  }

  private marker(n: number, m: { x: number; y?: number; t: number; r: number }, surface: (x: number, y: number) => number): number {
    const a = this.atlas.get('haz.marker');
    const gy = typeof m.y === 'number' && Number.isFinite(m.y) ? m.y : surface(m.x, 30);
    const lead = 1.4;
    const k = Math.max(0, Math.min(1, m.t / lead));
    if (!a) {
      const p = 1 + Math.sin(this.time * (10 + (1 - k) * 14)) * 0.08;
      this.markerG.ellipse(m.x, -gy - 0.03, m.r * p, m.r * 0.25 * p).stroke({ width: 0.05, color: 0xfff0d0, alpha: 0.8 });
      return n;
    }
    let s = this.markers[n];
    if (!s) {
      s = new Sprite(a.frames[0]);
      this.root.addChild(s);
      this.markers.push(s);
    }
    s.visible = true;
    const bold = m.t < 0.6;
    const f = bold ? Math.min(1, a.n - 1) : 0;
    s.texture = a.frames[f] as Texture;
    s.anchor.set(a.ax[f], a.ay[f]);
    const size = (2 * m.r) / Math.max(0.1, a.maxW);
    const shrink = 0.82 + 0.18 * k;
    s.scale.set(a.scale * size * shrink, a.scale * size * shrink);
    s.x = m.x;
    s.y = -gy - 0.02;
    s.alpha = bold ? 0.75 + 0.25 * Math.sin(this.time * 30) : 0.85;
    return n + 1;
  }
}

function fallback(z: HazardLike): Graphics {
  const g = new Graphics();
  const ink = { width: 0.04, color: INK } as const;
  switch (z.kind) {
    case 'spikes':
      for (let i = 0; i < 5; i++) g.poly([-0.9 + i * 0.36, 0, -0.72 + i * 0.36, -1, -0.54 + i * 0.36, 0]).fill(0x7a5838).stroke(ink);
      break;
    case 'mine':
      g.ellipse(0, -0.06, 0.35, 0.1).fill(0x4a4844).stroke(ink);
      break;
    case 'boulder':
      g.circle(0, 0, z.w / 2).fill(0x8a8070).stroke(ink);
      g.moveTo(-0.3, -0.2).lineTo(0.2, 0.3).stroke({ width: 0.05, color: 0x5a5248 });
      break;
    case 'sandbags':
      for (let r = 0; r < 3; r++) for (let i = 0; i < 3 - r; i++) g.roundRect(-0.95 + r * 0.32 + i * 0.64, -0.36 * (r + 1), 0.62, 0.36, 0.12).fill(0xb89a6a).stroke(ink);
      break;
    case 'gate':
      g.rect(-1.6, -3.4, 3.2, 3.4 + 0.7).fill(0x6a4a30).stroke(ink);
      break;
    case 'float_mine':
      g.circle(0, 0, 0.4).fill(0x4a4440).stroke(ink);
      break;
    default:
      g.rect(0, -Math.max(0.3, z.h), Math.max(0.5, z.w), Math.max(0.3, z.h)).fill(0x6a5a48).stroke(ink);
  }
  return g;
}
