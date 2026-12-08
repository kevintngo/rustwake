import type { L2Phase, L2State } from '../../sim/l2/types';

export function emptyL2(phase: L2Phase = 'quarry'): L2State {
  return {
    phase,
    trucks: [],
    bikers: [],
    road: [],
    vulture: {
      state: 'off',
      t: 0,
      x: 0,
      y: 0,
      px: 0,
      py: 0,
      tilt: 0,
      hp: 60,
      maxHp: 60,
      half: 1,
      spin: 0,
      rotorT: 0,
      bayT: 0,
      rope: 0,
      cmdr: 'idle',
      cmdrT: 0,
      sight: { on: false, x0: 0, x1: 0, y: 0 },
      flash: 0,
      smoke: 0,
      deathT: 0,
    },
    conveyor: { x0: 0, x1: 0, y: 0, v: 0, s: 0 },
  } as unknown as L2State;
}
