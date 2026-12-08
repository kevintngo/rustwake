import type { World } from '../../src/sim/world';
import { LEVEL1 } from '../../src/data/level1';

export type SpecialKind = 'bazooka' | 'sniper' | 'flamer' | 'jetpack' | 'heavy' | 'jeep gunner' | 'nest' | 'boat gunner';
export const SPECIAL_KINDS: SpecialKind[] = ['bazooka', 'sniper', 'flamer', 'jetpack', 'heavy', 'jeep gunner', 'nest', 'boat gunner'];

export const SPECIAL_COUNTERS: Record<SpecialKind, string[]> = {
  bazooka: ['shells shot down', 'shells booted back', 'shells hopped to duds', 'hops on bazooka'],
  sniper: ['sniper shots missed', 'hops on sniper'],
  flamer: ['tanks burst', 'hops on flamer'],
  jetpack: ['hops on jetpack', 'bomblets missed'],
  heavy: ['spin-ups interrupted', 'vents punished', 'hops on heavy'],
  'jeep gunner': ['jeep gunners put out', 'jeeps wrecked'],
  nest: ['hops on nest', 'nests wrecked'],
  'boat gunner': ['boat gunners put out', 'boats sunk'],
};

export interface SpecialSite {
  kind: SpecialKind;
  id: number;
  x: number;
  y: number;
  zone: string;
  attacks: number;
  begun: number;
  cones: number;
  seen: number;
  out: boolean;
}

export interface SpecialRun {
  sites: SpecialSite[];
  counters: Record<string, number>;
}

function zoneOf(x: number): string {
  for (const z of LEVEL1.zones) if (x >= z.x0 && x < z.x1) return z.id;
  return '?';
}

const ENEMY_KINDS = new Set<string>(['bazooka', 'sniper', 'flamer', 'jetpack', 'heavy', 'nest']);

export class SpecialTracker {
  readonly sites = new Map<number, SpecialSite & { inAt: number; last: string; hp: number; vent: boolean; punished: boolean; bursts: number; sunk: boolean }>();
  readonly counters = new Map<string, number>();

  private bump(k: string, n = 1): void {
    this.counters.set(k, (this.counters.get(k) ?? 0) + n);
  }

  private nearest(w: World, kind: string, x: number, y: number): SpecialSite | null {
    let best: SpecialSite | null = null;
    let bd = 1e9;
    for (const e of w.enemies) {
      if (!e.active || e.ek !== kind) continue;
      const s = this.sites.get(e.id);
      if (!s) continue;
      const d = Math.hypot(e.x - x, e.y + 0.8 - y);
      if (d < bd) {
        bd = d;
        best = s;
      }
    }
    return bd < 4 ? best : null;
  }

  private nearestVehicle(w: World, x: number): { kind: string; id: number } | null {
    let best: { kind: string; id: number } | null = null;
    let bd = 1e9;
    for (const v of w.vehicles) {
      if (!v.active) continue;
      const d = Math.abs(v.x - x);
      if (d < bd) {
        bd = d;
        best = { kind: v.kind, id: v.id };
      }
    }
    return bd < 5 ? best : null;
  }

  tick(w: World): void {
    const now = w.elapsed;
    for (const e of w.enemies) {
      if (!e.active || !ENEMY_KINDS.has(e.ek)) continue;
      let s = this.sites.get(e.id);
      if (!s) {
        s = { kind: e.ek as SpecialKind, id: e.id, x: e.x, y: e.y, zone: zoneOf(e.x), attacks: 0, begun: 0, cones: 0, seen: -1, out: false, inAt: -1, last: e.state, hp: e.hp, vent: false, punished: false, bursts: 0, sunk: false };
        this.sites.set(e.id, s);
      }
      const live = e.state !== 'dead' && e.state !== 'tumble' && e.hp > 0;
      if (s.inAt < 0 && live && w.inView(e.x, 0)) s.inAt = now;
      if (!live && !s.out) {
        s.out = true;
        if (s.inAt >= 0) s.seen = now - s.inAt;
      }
      const was = s.last;
      if (e.ek !== 'jetpack' && e.state === 'aim' && was !== 'aim') s.begun++;
      if (e.ek === 'jetpack' && e.burstT > 0 && s.bursts === 0) s.begun++;
      if (e.ek === 'jetpack') s.bursts = e.burstT > 0 ? 1 : 0;
      if (e.ek === 'nest' && was === 'aim' && e.state === 'recover') s.attacks++;
      if (e.ek === 'heavy') {
        if (e.vent && !s.vent) s.punished = false;
        if ((e.vent || s.vent) && e.hp < s.hp && !s.punished) {
          this.bump('vents punished');
          s.punished = true;
        }
        s.vent = e.vent;
      }
      s.hp = e.hp;
      s.last = e.state;
    }
    for (const v of w.vehicles) {
      if (!v.active) continue;
      let s = this.sites.get(v.id);
      if (!s) {
        if (v.owner !== 'enemy' || v.gunner === 0) continue;
        const kind: SpecialKind = v.kind === 'jeep' ? 'jeep gunner' : 'boat gunner';
        s = { kind, id: v.id, x: v.x, y: v.y, zone: zoneOf(v.x), attacks: 0, begun: 0, cones: 0, seen: -1, out: false, inAt: -1, last: String(v.gunner), hp: 0, vent: false, punished: false, bursts: v.bursts, sunk: false };
        this.sites.set(v.id, s);
      }
      if (s.inAt < 0 && v.gunner > 0 && w.inView(v.x, 0)) s.inAt = now;
      if (v.bursts > s.bursts) s.attacks += v.bursts - s.bursts;
      s.bursts = v.bursts;
      if (v.gunner === 2 && s.last !== '2') s.begun++;
      if ((v.gunner === 0 || v.owner !== 'enemy') && !s.out) {
        s.out = true;
        if (s.inAt >= 0) s.seen = now - s.inAt;
      }
      s.last = String(v.gunner);
      if (v.kind === 'boat' && v.owner === 'enemy' && v.state === 'sink' && !s.sunk) {
        s.sunk = true;
        this.bump('boats sunk');
      }
    }
    let hurtBy = '';
    for (let i = 0; i < w.events.n; i++) {
      const ev = w.events.items[i];
      if (ev.type === 'hurt') hurtBy += ` ${ev.s}`;
    }
    const h = w.hero;
    for (let i = 0; i < w.events.n; i++) {
      const ev = w.events.items[i];
      switch (ev.type) {
        case 'rocket_fire': {
          const s = this.nearest(w, 'bazooka', ev.x, ev.y);
          if (s) s.attacks++;
          break;
        }
        case 'sniper_fire': {
          const s = this.nearest(w, 'sniper', ev.x, ev.y);
          if (s) s.attacks++;
          if (!hurtBy.includes('sniper')) this.bump('sniper shots missed');
          break;
        }
        case 'flame_on': {
          const s = this.nearest(w, 'flamer', ev.x, ev.y);
          if (s) s.cones++;
          break;
        }
        case 'flame_off': {
          const s = this.nearest(w, 'flamer', ev.x, ev.y);
          if (s) s.attacks++;
          break;
        }
        case 'enemy_throw':
          if (ev.s === 'bomblet') {
            const s = this.nearest(w, 'jetpack', ev.x, ev.y);
            if (s) s.attacks++;
          }
          break;
        case 'heavy_fire': {
          const s = this.nearest(w, 'heavy', ev.x, ev.y);
          if (s) s.attacks++;
          break;
        }
        case 'rocket_back':
          this.bump('shells booted back');
          break;
        case 'rocket_dud':
          this.bump('shells hopped to duds');
          break;
        case 'explode':
          if (ev.s === 'popped') this.bump('shells shot down');
          else if (ev.s === 'bomblet' && Math.abs(ev.x - h.x) < 3 && !hurtBy.includes('bomblet')) this.bump('bomblets missed');
          break;
        case 'tank_burst':
          this.bump('tanks burst');
          break;
        case 'interrupt':
          this.bump('spin-ups interrupted');
          break;
        case 'hop':
          if (ev.s === 'gunner') {
            const v = this.nearestVehicle(w, ev.x);
            this.bump(`hops on ${v && v.kind === 'jeep' ? 'jeep' : 'boat'} gunner`);
          } else if (ENEMY_KINDS.has(ev.s)) this.bump(`hops on ${ev.s}`);
          break;
        case 'gunner_out': {
          const v = this.nearestVehicle(w, ev.x);
          this.bump(`${v && v.kind === 'jeep' ? 'jeep' : 'boat'} gunners put out`);
          break;
        }
        case 'veh_wreck':
          if (ev.s === 'jeep') this.bump('jeeps wrecked');
          break;
        case 'kill':
          if (ev.s === 'nest') this.bump('nests wrecked');
          break;
      }
    }
  }

  result(w: World): SpecialRun {
    const sites: SpecialSite[] = [];
    for (const s of this.sites.values()) {
      if (!s.out && s.inAt >= 0) s.seen = w.elapsed - s.inAt;
      sites.push({ kind: s.kind, id: s.id, x: s.x, y: s.y, zone: s.zone, attacks: s.attacks, begun: s.begun, cones: s.cones, seen: s.seen, out: s.out });
    }
    return { sites, counters: Object.fromEntries(this.counters) };
  }
}

export function specialsTable(runs: SpecialRun[], detail = false): { lines: string[]; low: string[] } {
  const n = Math.max(1, runs.length);
  const f = (x: number): string => (x / n).toFixed(2);
  const lines: string[] = [];
  const low: string[] = [];
  lines.push(`specials over ${runs.length} runs, per run: met, attacks completed (per one met; share that acted), counters used`);
  for (const k of SPECIAL_KINDS) {
    let met = 0;
    let attacks = 0;
    let acted = 0;
    let begun = 0;
    let cones = 0;
    for (const r of runs)
      for (const s of r.sites) {
        if (s.kind !== k) continue;
        met++;
        attacks += s.attacks;
        begun += s.begun;
        cones += s.cones;
        if (s.attacks > 0) acted++;
      }
    const cs = SPECIAL_COUNTERS[k];
    let used = 0;
    const parts: string[] = [];
    for (const c of cs) {
      let t = 0;
      for (const r of runs) t += r.counters[c] ?? 0;
      used += t;
      parts.push(`${c} ${f(t)}`);
    }
    const per = met ? (attacks / met).toFixed(2) : '-';
    const share = met ? `${Math.round((acted / met) * 100)}%` : '-';
    const extra = k === 'flamer' ? `; cones begun ${f(cones)}` : '';
    lines.push(
      `  ${k.padEnd(12)} met ${f(met).padStart(5)}  attacks ${f(attacks).padStart(5)} (${per} each; ${share} acted; telegraphs begun ${f(begun)}${extra})  counters ${f(used)}: ${parts.join(', ')}`,
    );
    if (attacks / n < 1) low.push(`${k} ${f(attacks)} attacks per run`);
  }
  if (detail) {
    const by = new Map<string, { met: number; attacks: number; acted: number; seen: number; seenN: number }>();
    for (const r of runs)
      for (const s of r.sites) {
        const key = `${s.kind} ${s.zone}@${s.kind === "flamer" || s.kind === "sniper" ? s.x.toFixed(1) : Math.round(s.x)}`;
        const q = by.get(key) ?? { met: 0, attacks: 0, acted: 0, seen: 0, seenN: 0 };
        q.met++;
        q.attacks += s.attacks;
        if (s.attacks > 0) q.acted++;
        if (s.seen >= 0) {
          q.seen += s.seen;
          q.seenN++;
        }
        by.set(key, q);
      }
    const keys = [...by.keys()].sort((a, b) => SPECIAL_KINDS.findIndex((k) => a.startsWith(k)) - SPECIAL_KINDS.findIndex((k) => b.startsWith(k)) || a.localeCompare(b));
    for (const key of keys) {
      const q = by.get(key)!;
      lines.push(`    ${key.padEnd(22)} met ${String(q.met).padStart(3)}  attacks ${String(q.attacks).padStart(3)} (${(q.attacks / q.met).toFixed(2)} each, ${q.acted} acted)  in view ${q.seenN ? (q.seen / q.seenN).toFixed(1) : '-'} s`);
    }
  }
  return { lines, low };
}
