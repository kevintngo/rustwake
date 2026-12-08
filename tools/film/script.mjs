import fs from 'node:fs';
import path from 'node:path';

const HERE = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..');
const SNAP = `${path.sep}film${path.sep}snap${path.sep}`;
export const CODE = HERE;
export const ROOT = HERE.includes(SNAP) ? HERE.slice(0, HERE.indexOf(SNAP)) : HERE;

const BIT = { up: 1, down: 2, jump: 4, jumpPressed: 8, rollPressed: 16, grenadePressed: 32, fire: 64, auto: 128 };

export function compile(script, len) {
  const held = { mx: 0, up: false, down: false, fire: false, auto: true };
  const at = new Map();
  for (const [t, a] of script) {
    if (!at.has(t)) at.set(t, []);
    at.get(t).push(a);
  }
  const end = len ?? Math.max(0, ...script.map(([t, a]) => t + (a.jump || 0) + 1));
  const out = [];
  let jumpLeft = 0;
  for (let t = 0; t < end; t++) {
    let bits = 0;
    for (const a of at.get(t) || []) {
      for (const k of ['mx', 'up', 'down', 'fire', 'auto']) if (a[k] !== undefined) held[k] = a[k];
      if (a.jump) {
        bits |= BIT.jumpPressed;
        jumpLeft = a.jump;
      }
      if (a.boot) bits |= BIT.rollPressed;
      if (a.grenade) bits |= BIT.grenadePressed;
    }
    if (jumpLeft > 0) {
      bits |= BIT.jump;
      jumpLeft--;
    }
    if (held.up) bits |= BIT.up;
    if (held.down) bits |= BIT.down;
    if (held.fire) bits |= BIT.fire;
    if (held.auto) bits |= BIT.auto;
    out.push([held.mx, bits]);
  }
  return out;
}

export function readJson(p) {
  return JSON.parse(fs.readFileSync(path.isAbsolute(p) ? p : path.join(ROOT, p), 'utf8'));
}

export function build(spec) {
  if (typeof spec === 'string') {
    const r = readJson(spec);
    return { level: r.level ?? 1, seed: r.seed, view: r.view, cp: r.cp ?? 0, ppu: r.ppu, ticks: r.ticks, check: r.check ?? null, events: r.events ?? null, engine: r.engine ?? 'node', file: spec };
  }
  if (spec.base) {
    const b = build(spec.base);
    const from = spec.from ?? b.ticks.length;
    const ticks = b.ticks.slice(0, from).concat(spec.script ? compile(spec.script, spec.len) : []);
    const check = b.check ? Object.fromEntries(Object.entries(b.check).filter(([k]) => Number(k) <= from)) : null;
    const events = b.events && !spec.script ? b.events.filter((e) => e.tick <= from) : null;
    return { ...b, ticks, check, events };
  }
  return { level: spec.level ?? 1, seed: spec.seed ?? 7, view: spec.view, cp: spec.cp ?? 0, ticks: compile(spec.script ?? [], spec.len) };
}
