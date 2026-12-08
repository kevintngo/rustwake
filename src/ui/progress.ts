export const LEVEL_COUNT = 3;
const KEY = 'rustwake.progress';

interface LevelBest {
  medals: number;
  score: number;
  time: number;
}

interface Saved {
  v: 1;
  unlocked: number;
  levels: Record<string, LevelBest>;
  coach: string[];
}

const fresh = (): Saved => ({ v: 1, unlocked: 1, levels: {}, coach: [] });

function num(v: unknown, lo: number, hi: number): number | null {
  return typeof v === 'number' && Number.isFinite(v) ? Math.max(lo, Math.min(hi, v)) : null;
}

function sanitize(raw: unknown): Saved {
  const out = fresh();
  if (!raw || typeof raw !== 'object') return out;
  const r = raw as { unlocked?: unknown; levels?: unknown };
  out.unlocked = Math.round(num(r.unlocked, 1, LEVEL_COUNT) ?? 1);
  if (r.levels && typeof r.levels === 'object') {
    for (const [k, v] of Object.entries(r.levels as Record<string, unknown>)) {
      const n = Number(k);
      if (!(Number.isInteger(n) && n >= 1 && n <= LEVEL_COUNT) || !v || typeof v !== 'object') continue;
      const b = v as Record<string, unknown>;
      const medals = num(b.medals, 0, 3);
      const score = num(b.score, 0, 1e9);
      const time = num(b.time, 0, 1e6);
      if (medals === null || score === null || time === null) continue;
      out.levels[String(n)] = { medals: Math.round(medals), score: Math.round(score), time };
      out.unlocked = Math.max(out.unlocked, Math.min(LEVEL_COUNT, n + 1));
    }
  }
  const c = (raw as { coach?: unknown }).coach;
  if (Array.isArray(c)) out.coach = c.filter((s): s is string => typeof s === 'string' && s.length > 0 && s.length < 48).slice(0, 200);
  return out;
}

export class Progress {
  private data: Saved;
  private stored = true;
  private readonly all: boolean;

  constructor(unlockAll = false) {
    this.all = unlockAll;
    let raw: string | null = null;
    try {
      raw = localStorage.getItem(KEY);
    } catch {
      this.stored = false;
    }
    let parsed: unknown = null;
    if (raw) {
      try {
        parsed = JSON.parse(raw);
      } catch {
        parsed = null;
      }
    }
    this.data = sanitize(parsed);
  }

  get unlocked(): number {
    return this.all ? LEVEL_COUNT : this.data.unlocked;
  }

  isUnlocked(n: number): boolean {
    return n >= 1 && n <= this.unlocked;
  }

  best(n: number): LevelBest | null {
    return this.data.levels[String(n)] ?? null;
  }

  finished(n: number): boolean {
    return !!this.best(n);
  }

  get firstRun(): boolean {
    return this.unlocked <= 1 && !this.finished(1);
  }

  finish(n: number, medals: number, score: number, time: number): boolean {
    const k = String(n);
    const old = this.data.levels[k];
    const m = Math.max(0, Math.min(3, Math.round(medals) || 0));
    const s = Math.max(0, Math.round(score) || 0);
    const t = Number.isFinite(time) && time > 0 ? Math.round(time * 10) / 10 : 0;
    this.data.levels[k] = old ? { medals: Math.max(old.medals, m), score: Math.max(old.score, s), time: old.time > 0 && t > 0 ? Math.min(old.time, t) : Math.max(old.time, t) } : { medals: m, score: s, time: t };
    const before = this.data.unlocked;
    this.data.unlocked = Math.max(before, Math.min(LEVEL_COUNT, n + 1));
    this.save();
    return this.data.unlocked > before;
  }

  coachSeen(id: string): boolean {
    return this.data.coach.includes(id);
  }

  coachDone(id: string): void {
    if (this.data.coach.includes(id)) return;
    this.data.coach.push(id);
    this.save();
  }

  coachReset(): void {
    if (!this.data.coach.length) return;
    this.data.coach = [];
    this.save();
  }

  private save(): void {
    if (!this.stored) return;
    try {
      localStorage.setItem(KEY, JSON.stringify(this.data));
    } catch {
      this.stored = false;
    }
  }
}
