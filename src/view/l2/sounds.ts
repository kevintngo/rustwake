import type { AudioPlayer } from '../../audio/audio';
import type { GameEvent } from '../../sim/core';
import type { World } from '../../sim/world';

export const L2_LOOPS = ['bike_engine', 'truck_rumble', 'rotor_loop'];

const RIDING = new Set(['in', 'ride', 'fire', 'swerve', 'wobble']);
const FLYING = new Set(['enter', 'hover', 'rakeTele', 'rake', 'bombTele', 'bombs', 'rope', 'dazed', 'sweepTele', 'sweep']);

export function l2Loops(w: World, near: (key: string, x: number, gain?: number) => void): void {
  const l2 = w.l2;
  if (!l2) return;
  for (const b of l2.bikers) if (b.active && RIDING.has(b.state)) near('bike_engine', b.x, b.state === 'wobble' ? 0.6 : 0.85);
  const rolling = w.stream.on || w.scroll.on;
  if (rolling) for (const t of l2.trucks) if (t.active && t.state !== 'hidden') near('truck_rumble', t.x, 0.7);
  const v = l2.vulture;
  if (FLYING.has(v.state)) near('rotor_loop', v.x, v.state === 'dazed' ? 0.7 : 1);
  else if (v.state === 'dying') near('rotor_loop', v.x, 0.5);
  for (const j of w.vehicles) {
    if (!j.active || j.kind !== 'jeep' || j.owner !== 'hero' || j.state === 'wreck' || j.state === 'gone') continue;
    near('jeep_engine', j.x, j.ram > 0 ? 1.25 : 0.9);
  }
}

export function l2Sound(e: GameEvent, a: AudioPlayer, p: number): boolean {
  switch (e.type) {
    case 'vulture_enter':
      a.music('boss', 1.6);
      return false;
    case 'vulture_death':
      a.music('', 2);
      return false;
    case 'ride_hit':
      a.play('hit_steel', 1, 1, p);
      return true;
    case 'shell_whistle':
      a.play('shell_whistle', 1, 1, p);
      return true;
    case 'ride_on':
      if (e.s !== 'jeep') return false;
      a.play('ride_on', 1, 1, p);
      return true;
  }
  return false;
}
