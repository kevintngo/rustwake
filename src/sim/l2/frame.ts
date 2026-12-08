import type { World } from '../world';
import { blastL2 } from './l2';

export const lastBlast = { on: false, x: 0, y: 0 };

export function frameV(w: World): number {
  return w.level.id !== 'l1' && w.scroll.on ? w.scroll.v : 0;
}

export function noteBlast(w: World, x: number, y: number, r: number, dmg: number, mine: boolean): void {
  lastBlast.on = true;
  lastBlast.x = x;
  lastBlast.y = y;
  if (w.l2) blastL2(w, x, y, r, dmg, mine);
}

const seen = new WeakMap<World, { s: Uint8Array; e: Uint8Array; p: Uint8Array }>();

export function frameShots(w: World): void {
  if (w.level.id === 'l1') return;
  let k = seen.get(w);
  if (!k) {
    k = { s: new Uint8Array(w.shots.length), e: new Uint8Array(w.eshots.length), p: new Uint8Array(w.pickups.length) };
    seen.set(w, k);
  }
  const v = frameV(w);
  for (let i = 0; i < w.shots.length; i++) {
    const s = w.shots[i];
    if (s.active && !k.s[i] && v !== 0) s.vx += v;
    k.s[i] = s.active ? 1 : 0;
  }
  for (let i = 0; i < w.eshots.length; i++) {
    const s = w.eshots[i];
    if (s.active && !k.e[i] && v !== 0 && s.kind !== 'mortar' && s.kind !== 'vbomb') {
      s.vx += v;
      if (s.kind === 'grenade' && !s.landed && s.gravity > 0) {
        const dy = s.y - s.ty;
        const T = (s.vy + Math.sqrt(Math.max(0, s.vy * s.vy + 2 * s.gravity * dy))) / s.gravity;
        s.tx += v * T;
      }
    }
    k.e[i] = s.active ? 1 : 0;
  }
  for (let i = 0; i < w.pickups.length; i++) {
    const p = w.pickups[i];
    if (p.active && !k.p[i] && v !== 0 && !p.grounded) p.vx += v;
    k.p[i] = p.active ? 1 : 0;
  }
}
