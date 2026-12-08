import hazardsJson from '../data/atlas/hazards.json';
import vehiclesJson from '../data/atlas/vehicles.json';

type Anim = Record<string, unknown>;
const H = (hazardsJson as unknown as { anims: Record<string, Anim> }).anims;
const V = (vehiclesJson as unknown as { anims: Record<string, Anim> }).anims;

function num(a: Anim | undefined, k: string, d: number): number {
  const v = a?.[k];
  return typeof v === 'number' ? v : d;
}
function pt(a: Anim | undefined, k: string, d: [number, number]): [number, number] {
  const v = a?.[k];
  return Array.isArray(v) && typeof v[0] === 'number' ? [v[0] as number, v[1] as number] : d;
}
function size(a: Anim | undefined, d: [number, number]): [number, number] {
  return pt(a, 'size', d);
}

const log = H['haz.log'];
const rings = (log?.rings as [number, number][] | undefined) ?? [[-0.8, 1.0], [0.8, 1.0]];
const hull = V['boat.hull'];
const decks = (hull?.deck as [number, number, number][] | undefined) ?? [[-0.62, 2.6, 0.55], [-2.0, -0.64, 1.15]];
const beach = (hull?.beach as { tilt?: number; deck?: number[]; size?: number[] } | undefined) ?? {};
const gate = H['haz.gate'];
const gateDeck = (gate?.deck as [number, number, number][] | undefined)?.[0] ?? [-0.88, 0.89, 2.919];
const jeepBody = V['jeep.body'];
const gunIdle = V['gunner.idle'];
const gunFire = V['gunner.fire'];

export const KIT = {
  log: {
    size: size(log, [3.2, 0.9]),
    rings,
    ringY: rings[0][1],
    top: num(log, 'top', 0.36),
  },
  peg: { h: size(H['haz.peg'], [0.18, 0.5])[1], wire: pt(H['haz.peg'], 'wire', [0.07, 0.19]) },
  spikes: size(H['haz.spikes'], [1.8, 1.0]),
  mine: size(H['haz.mine'], [0.7, 0.17]),
  wire: size(H['haz.wire'], [2.0, 0.8]),
  crack: size(H['haz.crack'], [2.2, 1.0]),
  chunk: size(H['haz.chunk'], [2.0, 1.4]),
  rubble: size(H['haz.rubble'], [2.2, 1.0]),
  boulderR: num(H['haz.boulder'], 'r', 0.95),
  marker: size(H['haz.marker'], [2.8, 0.7]),
  sandbags: size(H['haz.sandbags'], [2.0, 1.1]),
  driftTop: -num(H['haz.drift_log'], 'waterline', -0.3),
  driftHang: num(H['haz.drift_log'], 'hang', 0.59),
  boom: { top: num(H['haz.boom'], 'surfaceY', 1.2), below: num(H['haz.boom'], 'below', 0.5), tile: size(H['haz.boom'], [3.0, 1.2])[0] },
  gate: {
    w: size(gate, [3.2, 3.4])[0],
    deck: gateDeck,
    top: num(gate, 'top', 2.919),
    above: num(gate, 'above', 3.4),
    below: num(gate, 'below', 0.744),
  },
  floatMine: { r: num(H['haz.float_mine'], 'r', 0.4), above: -num(H['haz.float_mine'], 'waterline', -0.08), ring: pt(H['haz.float_mine'], 'ring', [0, -0.53]) },
  boat: {
    size: size(hull, [5.2, 1.5]),
    decks,
    mount: pt(hull, 'mount', [1.7, 0.55]),
    bow: pt(hull, 'bow', [2.6, 0.5]),
    wake: pt(hull, 'wake', [-2.6, 0]),
    draft: num(hull, 'draft', 0.25),
    beachTilt: (beach.tilt ?? 6) * (Math.PI / 180),
    beachDeck: (beach.deck as [number, number, number, number] | undefined) ?? [-2.4, 0.9, 1.2, 1.3],
  },
  jeep: {
    size: size(jeepBody, [4.3, 1.718]),
    decks: (jeepBody?.deck as [number, number, number][] | undefined) ?? [[-0.881, 0.388, 1.712], [0.444, 1.169, 1.237], [1.188, 2.025, 1.125]],
    mount: pt(jeepBody, 'mount', [-1.05, 1.093]),
    wheelR: num(V['jeep.wheel'], 'r', 0.35),
  },
  gunner: {
    head: pt(gunIdle, 'head', [-0.45, 0.95]),
    headW: (gunIdle?.head as number[] | undefined)?.[2] ?? 0.45,
    muzzleIdle: pt(gunIdle, 'muzzle', [0.39, 0.42]),
    muzzleFire: pt(gunFire, 'muzzle', [0.35, 0.55]),
    fireFrames: (gunFire?.fireFrames as number[] | undefined) ?? [1, 3, 5],
    fireDur: num(gunFire, 'dur', 0.07),
  },
};
