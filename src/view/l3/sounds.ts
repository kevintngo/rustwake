import type { AudioPlayer } from '../../audio/audio';
import type { GameEvent } from '../../sim/core';
import type { World } from '../../sim/world';

export const L3_LOOPS = ['rain_loop', 'sea_loop', 'plane_engine'];

const ENGINE = new Set(['taxi', 'fly', 'roll', 'burn']);

export function l3Loops(w: World, near: (key: string, x: number, gain?: number) => void, want: Map<string, number>): void {
  const l3 = w.l3;
  if (!l3) return;
  const rain = 0.8 * Math.max(0, 1 - l3.dawn * 1.4);
  if (rain > 0.02) want.set('rain_loop', rain);
  want.set('sea_loop', l3.phase === 'docks' ? 0.45 : l3.phase === 'dawn' ? 0.5 : 0.8);
  const p = l3.plane;
  if (ENGINE.has(p.state)) near('plane_engine', p.x, p.state === 'taxi' ? 0.6 : 1);
  for (const j of l3.jets ?? []) if (j.active && j.state !== 'fall') near('jet_loop', j.x, 0.7);
}

export function l3Sound(e: GameEvent, a: AudioPlayer, p: number): boolean {
  switch (e.type) {
    case 'thunder': {
      const lag = Math.max(0, Math.min(2, e.a)) * 1000;
      if (lag > 0) setTimeout(() => a.play('thunder', 0.9, 1, p * 0.5, 0.4), lag);
      else a.play('thunder', 0.9, 1, p * 0.5, 0.4);
      return true;
    }
    case 'anvil_wake':
      a.music('boss', 1.6);
      return false;
    case 'turret_death':
      a.play('turret_death', 1, 1, p);
      a.music('', 2);
      return true;
  }
  return false;
}
