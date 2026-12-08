import { Container, Sprite } from 'pixi.js';
import type { Beam, Cable, Load } from '../../sim/l3/types';
import type { Frame, L3Host } from './host';
import { clamp, pt, sprite } from './util';

interface LoadSprites {
  c: Container;
  chain: Sprite[];
  hook: Sprite;
  load: Sprite;
  shadow: Sprite;
}

const BEAM_SLOTS = [0, 2, 3];
const CABLE_BASE = 100;

export class RiggingView {
  private readonly layer = new Container();
  private readonly loads: LoadSprites[] = [];
  private readonly tile: number;
  private readonly eye: [number, number];
  private readonly hang: [number, number];
  private cablesOn = 0;
  private beamsOn = 0;

  constructor(private readonly h: L3Host) {
    this.layer.label = 'l3view';
    h.back.addChild(this.layer);
    const chain = h.atlas.get('l3.chain');
    this.tile = typeof chain?.meta.tile === 'number' ? chain.meta.tile : 0.269;
    this.eye = pt(h.atlas.get('l3.hook')?.meta.eye, [0, 1.15]);
    this.hang = pt(h.atlas.get('l3.load')?.meta.hang, [0, 2.159]);
  }

  private load(i: number): LoadSprites {
    let v = this.loads[i];
    if (v) return v;
    const c = new Container();
    this.layer.addChild(c);
    const load = sprite(this.h.atlas.get('l3.load'), 0, c);
    const hook = sprite(this.h.atlas.get('l3.hook'), 0, c);
    const shadow = new Sprite(this.h.tex.shadow);
    shadow.anchor.set(0.5);
    this.h.shadows.addChild(shadow);
    v = { c, chain: [], hook, load, shadow };
    this.loads[i] = v;
    return v;
  }

  update(loads: readonly Load[], cables: readonly Cable[], beams: readonly Beam[], f: Frame): void {
    this.drawLoads(loads, f);
    let n = 0;
    for (const c of cables) {
      if (n >= 64) break;
      this.h.storm.cable(CABLE_BASE + n++, c);
    }
    for (let i = n; i < this.cablesOn; i++) this.h.storm.cable(CABLE_BASE + i, null);
    this.cablesOn = n;
    let b = 0;
    for (const m of beams) {
      if (!m.active || b >= BEAM_SLOTS.length) continue;
      this.h.storm.searchlight(BEAM_SLOTS[b++], m.x, m.y, m.ang, true, m.len > 0 ? m.len : 15);
    }
    for (let i = b; i < Math.max(this.beamsOn, 0); i++) this.h.storm.searchlight(BEAM_SLOTS[i], 0, 0, 0, false);
    this.beamsOn = b;
  }

  private drawLoads(list: readonly Load[], f: Frame): void {
    const chainA = this.h.atlas.get('l3.chain');
    for (let i = 0; i < Math.max(list.length, this.loads.length); i++) {
      const l = list[i];
      if (!l || !l.active) {
        const v = this.loads[i];
        if (v) v.c.visible = v.shadow.visible = false;
        continue;
      }
      const v = this.load(i);
      const x = l.px + (l.x - l.px) * f.alpha;
      const y = l.py + (l.y - l.py) * f.alpha;
      const vis = Math.max(x, l.pivotX) + 3 > f.camL && Math.min(x, l.pivotX) - 3 < f.camL + f.viewU;
      v.c.visible = vis;
      if (!vis) {
        v.shadow.visible = false;
        continue;
      }
      const dx = x - l.pivotX;
      const dy = y - l.pivotY;
      const L = Math.hypot(dx, dy);
      v.c.x = l.pivotX;
      v.c.y = -l.pivotY;
      v.c.rotation = Math.atan2(-dx, -dy);
      const hookBottom = L - (this.hang[1] - 0.18);
      const chainLen = Math.max(0, hookBottom - this.eye[1]);
      const n = Math.max(0, Math.round(chainLen / this.tile));
      while (v.chain.length < n) {
        const s = sprite(chainA, 0);
        v.c.addChildAt(s, 0);
        v.chain.push(s);
      }
      for (let k = 0; k < v.chain.length; k++) {
        const s = v.chain[k];
        s.visible = k < n;
        s.y = Math.min(chainLen, (k + 1) * this.tile);
      }
      v.hook.x = -this.eye[0];
      v.hook.y = hookBottom;
      v.load.x = -this.hang[0];
      v.load.y = L;
      v.load.rotation = 0;
      const g = this.h.surface(x, y - 0.5);
      const sh = v.shadow;
      if (Number.isFinite(g) && g > -2 && g < y) {
        const k = clamp(1 - (y - 0.81 - g) / 6, 0, 1);
        sh.visible = k > 0.05;
        sh.x = x;
        sh.y = -g - 0.02;
        sh.width = 2.6 * (0.5 + 0.5 * k);
        sh.height = 0.22 * (0.5 + 0.5 * k);
        sh.alpha = 0.85 * k;
      } else sh.visible = false;
    }
  }

  destroy(): void {
    for (let i = 0; i < this.cablesOn; i++) this.h.storm.cable(CABLE_BASE + i, null);
    for (let i = 0; i < this.beamsOn; i++) this.h.storm.searchlight(BEAM_SLOTS[i], 0, 0, 0, false);
    for (const v of this.loads) v.shadow.destroy();
    this.layer.destroy({ children: true });
  }
}
