import { GEO } from '../data/defs';
import type { ExplodeCause, SurfMat } from './core';
import { KIT } from './kitAtlas';
import type { World } from './world';

function artMat(art: string): SurfMat {
  if (art === 'plat.gantry' || art === 'plat.mast') return 'metal';
  if (art === 'plat.slab' || art === 'plat.ledge' || art === 'plat.stair') return 'stone';
  if (art.startsWith('block.')) {
    if (art === 'block.log' || art === 'block.pier') return 'wood';
    if (art === 'block.stub' || art === 'block.terrace') return 'dirt';
    return 'stone';
  }
  return 'wood';
}

function groundMat(w: World, x: number): SurfMat {
  for (const g of w.level.ground) {
    if (x < g.x0 || x > g.x1) continue;
    if (g.kind === 'flagstone') return 'stone';
    if (g.kind === 'sand') return 'sand';
    if (g.kind === 'bridge') return 'wood';
    return 'dirt';
  }
  return 'dirt';
}

export function matAt(w: World, x: number, y: number, air = 0.75): SurfMat {
  const P = w.phys;
  const b = w.boss;
  if (b.state !== 'off' && b.state !== 'dead' && Math.abs(x - b.x) < 4 && y < 5.5 && y > -0.1) return 'metal';
  for (const v of w.vehicles) {
    if (!v.active) continue;
    for (const d of v.decks) if (x >= d.x0 - 0.2 && x <= d.x1 + 0.2 && y <= d.y + 0.1 && y >= d.y - 1.2) return v.kind === 'jeep' ? 'metal' : 'wood';
  }
  for (const z of w.hazards) {
    if (!z.active) continue;
    if (z.kind === 'sandbags' && Math.abs(x - z.x) < z.w / 2 + 0.1 && y < z.y + z.h + 0.1 && y > z.y - 0.1) return 'sand';
    if (z.kind === 'rockfall' && z.state === 'rubble' && Math.abs(x - z.x) < z.w / 2 + 0.1 && y < z.y + 0.1 && y > z.y - z.h - 0.1) return 'stone';
    if (z.kind === 'gate' && Math.abs(x - z.x) < z.w / 2 + 0.1 && y > z.y - 0.8 && y < z.y + KIT.gate.top + 0.3) return 'wood';
    if ((z.kind === 'boom' || z.kind === 'drift_log' || z.kind === 'spikes' || z.kind === 'log_swing') &&Math.abs(x - (z.kind === 'boom' || z.kind === 'drift_log' ? z.x + z.w / 2 : z.x)) < z.w / 2 + 0.1 && Math.abs(y - z.y) < 1.2) return 'wood';
  }
  let best = -1e9;
  let mat: SurfMat = 'air';
  for (let i = 0; i < w.level.geo.length; i++) {
    const s = P.surfs[i];
    if (!s.on || x < s.x0 - 0.05 || x > s.x1 + 0.05) continue;
    const d = w.level.geo[i];
    if (s.kind === 'solid' && y <= s.y + 0.05 && y >= s.y0 - 0.05) return artMat(d.art);
    if (s.y <= y + 0.05 && s.y > best) {
      best = s.y;
      mat = artMat(d.art);
    }
  }
  const ground = P.groundAt(x, 0) ? 0 : GEO.waterY;
  if (ground >= best) {
    best = ground;
    mat = ground === 0 ? groundMat(w, x) : 'water';
  }
  if (y - best > air) return 'air';
  return mat;
}

export function causeOf(src: string): ExplodeCause {
  switch (src) {
    case 'drum':
      return 'drum';
    case 'launcher':
      return 'launcher';
    case 'cannon':
    case 'dud_return':
    case 'shell':
      return 'shell';
    case 'mine':
      return 'mine';
    case 'fuel':
      return 'fuel';
    case 'vehicle':
      return 'vehicle';
    default:
      return 'grenade';
  }
}

export function heroSource(src: string): boolean {
  return src === 'grenade' || src === 'returned' || src === 'launcher' || src === 'dud_return' || src === 'drum' || src === 'test' || src === 'deckgun' || src === 'ram' || src === 'rocket_back' || src === 'popped' || src === 'arc' || src === 'fuel' || src === 'air';
}
