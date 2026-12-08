import { Container, ImageSource, Rectangle, Sprite, Texture } from 'pixi.js';
import type { RoadThing } from '../../sim/l2/types';
import { loadImage, resolveAsset } from '../assets';
import { BG } from '../dressing';
import type { L2Frame, L2Host } from './ctx';
import { mk, num, rand, setFrame, type Shadows } from './parts';

interface RV {
  id: number;
  kind: string;
  key: string;
  c: Container;
  s: Sprite;
  ups: Sprite[];
  state: string;
}

interface Plank {
  s: Sprite;
  x: number;
  y: number;
  vx: number;
  vy: number;
  rot: number;
  vr: number;
  half: number;
  rest: boolean;
  bounced: boolean;
  t: number;
}

interface Pic {
  t: Texture | null;
  band: Texture | null;
  units: number;
  aspect: number;
  under: number;
  vrep: number;
  half: number;
}

const ARCH_A = 'l2_play_overhang_a';
const ARCH_B = 'l2_play_overhang_b';

export class RoadLayer {
  readonly root = new Container();
  readonly front = new Container();
  readonly arches = new Container();
  readonly marks = new Container();
  private readonly views: (RV | null)[] = [];
  private readonly planks: Plank[] = [];
  private readonly pics = new Map<string, Pic>();
  private readonly sources: ImageSource[] = [];
  private readonly warnS: Sprite;
  private readonly warnBar: Sprite;
  private dead = false;
  warnOn = false;

  constructor(private readonly host: L2Host, half: boolean) {
    for (const name of [ARCH_A, ARCH_B]) this.loadPic(name, half);
    this.warnBar = new Sprite(host.tex.white);
    this.warnBar.anchor.set(1, 0.5);
    this.warnBar.visible = false;
    this.warnS = new Sprite();
    this.warnS.anchor.set(0.5);
    this.warnS.visible = false;
    this.marks.addChild(this.warnBar, this.warnS);
  }

  private loadPic(name: string, half: boolean): void {
    const d = BG[name];
    const u = d?.underside;
    const pic: Pic = { t: null, band: null, units: d?.units ?? 6, aspect: d ? d.w / d.h : 1.27, under: u?.y ?? 0, vrep: num((d as { vrep?: number } | undefined)?.vrep, 1.6), half: u && u.x0 !== undefined && u.x1 !== undefined ? (u.x1 - u.x0) / 2 : 3.2 };
    this.pics.set(name, pic);
    const r = d ? resolveAsset(d.file, half) : null;
    if (!r) return;
    void loadImage(r.url).then((img) => {
      if (!img || this.dead) return;
      const src = new ImageSource({ resource: img, autoGenerateMipmaps: true, scaleMode: 'linear' });
      this.sources.push(src);
      pic.t = new Texture({ source: src });
      const bandPx = Math.max(2, Math.round((pic.vrep / pic.units) * src.height));
      pic.band = new Texture({ source: src, frame: new Rectangle(0, 0, src.width, Math.min(src.height, bandPx)) });
    });
  }

  private build(r: RoadThing): RV {
    const c = new Container();
    const arch = r.kind === 'arch';
    (arch ? this.arches : this.root).addChild(c);
    const s = mk(c);
    return { id: r.id, kind: r.kind, key: r.key, c, s, ups: [], state: '' };
  }

  private artKey(r: RoadThing): string {
    if (r.kind === 'barricade') return r.state === 'whole' ? 'l2.barricade' : 'l2.barricade.broken';
    if (r.kind === 'ramp' || r.kind === 'ramp_stone') return 'l2.ramp';
    if (r.kind === 'rock') return r.key && r.key.startsWith('l2.rock') ? r.key : r.id % 2 ? 'l2.rock.b' : 'l2.rock.a';
    return r.key;
  }

  update(f: L2Frame, shadows: Shadows, heroX: number, roofY: number): void {
    const list = f.l2.road;
    this.warnOn = false;
    let warnK = 0;
    let warnY = 0;
    for (let i = 0; i < Math.max(list.length, this.views.length); i++) {
      const r = list[i];
      let v = this.views[i] ?? null;
      if (!r || !r.active || r.state === 'gone') {
        if (v) v.c.visible = false;
        continue;
      }
      if (!v || v.kind !== r.kind || v.id !== r.id) {
        v?.c.destroy({ children: true });
        v = this.build(r);
        this.views[i] = v;
      }
      const x = r.px + (r.x - r.px) * f.alpha;
      if (r.kind === 'arch') {
        const moving = r.vx < -0.1 || f.roadV < -0.5;
        if (!moving) {
          v.c.visible = false;
          continue;
        }
        const w = this.drawArch(v, r, x, f);
        const lead = r.warn > 0 ? 1 : 0;
        if (lead > 0 || (x - w > f.camR && (x - w - heroX) / Math.max(0.5, -f.roadV) < 1.2)) {
          this.warnOn = true;
          warnK = Math.max(warnK, 1);
          warnY = r.y > 0.5 ? r.y : roofY + 1.1;
        }
        continue;
      }
      if (r.kind === 'barricade' && v.state === 'whole' && r.state === 'broken') this.smash(x, r.y, f);
      v.state = r.state;
      if (r.kind === 'crack') {
        v.c.visible = false;
        continue;
      }
      if (r.kind === 'boulder') {
        this.drawBoulder(v, r, x, f, shadows);
        continue;
      }
      if (r.kind === 'rockfall') {
        this.drawRockfall(v, r, x, f, shadows);
        continue;
      }
      const a = this.host.atlas.get(this.artKey(r));
      const reach = (a?.maxW ?? 4) / 2 + 1;
      const vis = !!a && x + reach > f.camL && x - reach < f.camR;
      v.c.visible = vis;
      if (!vis || !a) continue;
      setFrame(v.s, a, 0);
      v.c.x = x;
      v.c.y = -r.y;
      const sw = r.kind === 'ramp' || r.kind === 'ramp_stone' ? 4.6 : r.kind === 'barricade' ? 3.0 : (a.maxW ?? 1.2) * 1.05;
      shadows.add(x, r.y, sw, 1);
    }
    this.drawWarn(f, warnK, warnY);
    this.updatePlanks(f);
  }

  private drawArch(v: RV, r: RoadThing, x: number, f: L2Frame): number {
    const name = r.key === ARCH_A || r.key === ARCH_B ? r.key : r.id % 2 ? ARCH_B : ARCH_A;
    const p = this.pics.get(name);
    const wU = p ? p.units * p.aspect : 7.6;
    const vis = !!p?.t && x + wU / 2 > f.camL - 1 && x - wU / 2 < f.camR + 1;
    v.c.visible = vis;
    if (!vis || !p || !p.t) return p?.half ?? 3.2;
    const under = r.y > 0.5 ? r.y : 4.1;
    const top = under - p.under + p.units;
    const s = v.s;
    if (s.texture !== p.t) s.texture = p.t;
    s.anchor.set(0.5, 0);
    s.x = 0;
    s.y = -top;
    s.width = wU;
    s.height = p.units;
    v.c.x = x;
    v.c.y = 0;
    let n = 0;
    if (p.band) {
      for (let y = top; y < f.camT + 0.5 && n < 12; y += p.vrep - 0.02, n++) {
        let u = v.ups[n];
        if (!u) {
          u = new Sprite(p.band);
          u.anchor.set(0.5, 1);
          v.c.addChild(u);
          v.ups.push(u);
        }
        u.visible = true;
        u.texture = p.band;
        u.x = 0;
        u.y = -y + 0.01;
        u.width = wU;
        u.height = p.vrep;
      }
    }
    for (let k = n; k < v.ups.length; k++) v.ups[k].visible = false;
    return p.half;
  }

  private drawBoulder(v: RV, r: RoadThing, x: number, f: L2Frame, shadows: Shadows): void {
    const a = this.host.atlas.get('l2.boulder') ?? this.host.atlas.get('haz.boulder');
    const rad = r.r > 0.1 ? r.r : 0.95;
    const vis = !!a && x + 2 > f.camL && x - 2 < f.camR;
    v.c.visible = vis;
    if (!vis || !a) return;
    const y = r.py + (r.y - r.py) * f.alpha;
    const cy = y + rad;
    setFrame(v.s, a, 0);
    v.c.x = x;
    v.c.y = -cy;
    v.s.rotation = r.ang;
    const hgt = Math.max(0, cy - rad);
    shadows.add(x, 0, 1.9 * Math.max(0.5, 1 - hgt * 0.15), Math.max(0.3, 1 - hgt * 0.12), 0.3);
    if (hgt < 0.1 && Math.abs(r.vx - f.roadV) > 1) this.host.chase.wheel(x, 0, rad);
  }

  private drawRockfall(v: RV, r: RoadThing, x: number, f: L2Frame, shadows: Shadows): void {
    const vis = x + 2.5 > f.camL && x - 2.5 < f.camR;
    v.c.visible = vis;
    if (!vis) return;
    v.c.x = x;
    v.c.y = 0;
    const y = r.py + (r.y - r.py) * f.alpha;
    const warn = r.warn > 0;
    const k = warn ? 1 - Math.min(1, r.warn) : 1;
    if (warn || y > f.camT + 0.5) {
      v.s.visible = false;
      shadows.add(x, 0, 1.0 + 0.9 * k, 0.2 + 0.55 * k, 0.32);
      if (rand(f.time * 37 + r.id) < 0.3) {
        const p = this.host.fx.particles.get(this.host.tex.puff, false, false);
        p.x = x + (rand(f.time * 11 + r.id) - 0.5) * 1.4;
        p.y = f.camT - 0.1;
        p.vx = f.roadV;
        p.vy = -5;
        p.g = 20;
        p.life = 0.7;
        p.s0 = p.s1 = 0.1 + rand(f.time * 5 + r.id) * 0.08;
        p.a0 = 0.95;
        p.a1 = 0.7;
        p.s.tint = 0x8a7a64;
      }
      return;
    }
    const a = this.host.atlas.get(r.key && r.key.startsWith('l2.rock') ? r.key : 'l2.rock.a');
    v.s.visible = !!a;
    if (a) {
      setFrame(v.s, a, 0);
      v.s.x = 0;
      v.s.y = -y;
      v.s.rotation = r.ang || Math.sin(y * 1.3) * 0.25;
    }
    shadows.add(x, 0, 1.6 * Math.max(0.55, 1 - y * 0.05), Math.max(0.3, 0.8 - y * 0.06), 0.3);
  }

  private drawWarn(f: L2Frame, k: number, y: number): void {
    const on = k > 0;
    this.warnS.visible = on;
    this.warnBar.visible = on;
    if (!on) return;
    const blink = 0.65 + 0.35 * Math.sin(f.time * 16);
    const badge = this.host.atlas.get('ui.hint_duck');
    const bx = f.camR - 0.95;
    if (badge) {
      setFrame(this.warnS, badge, 0);
      this.warnS.anchor.set(0.5);
      this.warnS.scale.set(badge.scale * (0.92 + 0.08 * blink));
      this.warnS.tint = 0xffffff;
    } else {
      this.warnS.texture = this.host.tex.ring;
      this.warnS.width = this.warnS.height = 0.8;
      this.warnS.tint = 0xff5040;
    }
    this.warnS.x = bx;
    this.warnS.y = -(y - 0.7);
    this.warnS.alpha = 0.75 + 0.25 * blink;
    this.warnBar.texture = this.host.tex.white;
    this.warnBar.anchor.set(1, 0.5);
    this.warnBar.x = f.camR;
    this.warnBar.y = -y;
    this.warnBar.width = 2.6;
    this.warnBar.height = 0.1;
    this.warnBar.tint = 0xff5a3c;
    this.warnBar.alpha = blink;
  }

  private smash(x: number, y: number, f: L2Frame): void {
    const keys = ['l2.plank.a', 'l2.plank.b', 'l2.plank.c', 'l2.plank.b', 'l2.plank.a'];
    for (let i = 0; i < keys.length; i++) {
      const a = this.host.atlas.get(keys[i]);
      if (!a) continue;
      let p = this.planks.find((q) => !q.s.visible);
      if (!p) {
        if (this.planks.length >= 24) continue;
        const s = new Sprite();
        this.front.addChild(s);
        p = { s, x: 0, y: 0, vx: 0, vy: 0, rot: 0, vr: 0, half: 0.15, rest: false, bounced: false, t: 0 };
        this.planks.push(p);
      }
      const r1 = rand(x * 3.1 + i * 7.7 + f.time);
      const r2 = rand(x * 1.7 + i * 3.3 + f.time * 2);
      setFrame(p.s, a, 0);
      p.s.visible = true;
      p.s.alpha = 1;
      p.x = x - 1.1 + i * 0.55;
      p.y = y + 0.4 + r1 * 0.8;
      p.vx = 6 + r2 * 7 + (f.w.scroll.on ? f.w.scroll.v : 0) * 0.5;
      p.vy = 3.5 + r1 * 4.5;
      p.rot = r2 * 6;
      p.vr = (r1 - 0.5) * 22;
      p.half = (a.maxH ?? 0.3) * 0.45;
      p.rest = false;
      p.bounced = false;
      p.t = 0;
      if (p.s.parent !== this.front) this.front.addChild(p.s);
    }
  }

  private updatePlanks(f: L2Frame): void {
    for (const p of this.planks) {
      if (!p.s.visible) continue;
      p.t += f.dt;
      if (p.rest) {
        p.x += f.roadV * f.dt;
        if (p.x < f.camL - 3 || p.t > 14) {
          p.s.alpha -= f.dt * 2;
          if (p.s.alpha <= 0) p.s.visible = false;
        }
      } else {
        p.vy -= 24 * f.dt;
        p.x += p.vx * f.dt;
        p.y += p.vy * f.dt;
        p.rot += p.vr * f.dt;
        if (p.y <= p.half && p.vy < 0) {
          p.y = p.half;
          if (!p.bounced && p.vy < -4) {
            p.bounced = true;
            p.vy = -p.vy * 0.3;
            p.vx *= 0.5;
            p.vr *= 0.4;
          } else {
            p.rest = true;
            p.rot = Math.round(p.rot / Math.PI) * Math.PI;
            if (p.s.parent !== this.root) this.root.addChild(p.s);
          }
        }
      }
      p.s.x = p.x;
      p.s.y = -p.y;
      p.s.rotation = p.rot;
    }
  }

  destroy(): void {
    this.dead = true;
    this.root.destroy({ children: true });
    this.front.destroy({ children: true });
    this.arches.destroy({ children: true });
    this.marks.destroy({ children: true });
    for (const p of this.pics.values()) {
      p.band?.destroy(false);
      p.t?.destroy(false);
    }
    for (const s of this.sources) s.destroy();
  }
}
