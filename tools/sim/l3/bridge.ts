import type { GeoDef, LevelDef } from '../../../src/sim/types';

export function withRides(level: LevelDef): LevelDef {
  const planes = level.rides.filter((r) => r.kind === 'plane');
  if (!planes.length) return level;
  const geo: GeoDef[] = level.geo.slice();
  for (const r of planes) geo.push({ id: `~plane${r.x0}`, kind: 'oneway', x0: r.x0 - 0.2, x1: r.x1 + 0.2, y: 0, art: '~', support: 'self' });
  return { ...level, geo };
}
