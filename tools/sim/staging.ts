import { ARENA_HOLD, BOSS, HERO, JETPACK } from '../../src/data/defs';
import { bossBoxes } from '../../src/sim/boss';
import { deckCross, sniperMuzzle } from '../../src/sim/cast2';
import { KIT } from '../../src/sim/kitAtlas';
import { jeepBody } from '../../src/sim/vehicles';
import type { World } from '../../src/sim/world';

const DT = 1 / 60;
const f2 = (n: number): string => n.toFixed(2);

interface Walk {
  n: number;
  acc: number;
  xs: number[];
}
interface Stand {
  t: number;
  x: number;
}

export class Staging {
  readonly fails: string[] = [];
  readonly counts: Record<string, number> = {};
  private readonly firsts = new Map<string, number>();
  private readonly walk = new Map<number, Walk>();
  private readonly stand = new Map<number, Stand>();
  private readonly seen = new Map<number, number>();
  private readonly bailed = new Map<number, number>();
  private readonly gunners = new Map<number, number>();
  private readonly offRun = new Map<number, number>();
  private jetCap = 0;
  jetCapMax = 0;
  cmdMin = 99;
  cmdNear = 0;
  cmdTime = 0;
  bodyFrames = 0;
  tankFrames = 0;
  camFrames = 0;
  camWorst = 0;
  private started = false;

  constructor(
    readonly tag: string,
    readonly landscape: boolean,
  ) {}

  private bad(kind: string, msg: string): void {
    this.counts[kind] = (this.counts[kind] ?? 0) + 1;
    const n = this.firsts.get(kind) ?? 0;
    if (n < 3) this.fails.push(`${this.tag} ${kind}: ${msg}`);
    this.firsts.set(kind, n + 1);
  }

  tick(w: World): void {
    const t = w.elapsed;
    const at = `t ${t.toFixed(2)}`;
    if (!this.started) {
      this.started = true;
      this.staticJeep(w);
    }
    this.walkCheck(w, at);
    this.hintCheck(w, at);
    this.sniperCheck(w, at);
    if (this.landscape) this.jetCheck(w, at);
    this.eventCheck(w, at);
    this.jeepCheck(w, at);
    if (this.landscape) this.arenaCheck(w, at);
    if (this.landscape) this.cmdCheck(w, at);
    this.bodyCheck(w, at);
    this.camCheck(w, at);
  }

  private walkCheck(w: World, at: string): void {
    for (const e of w.enemies) {
      if (!e.active || (e.state as string) === 'dead' || (e.anim !== 'walk' && e.anim !== 'run')) {
        this.walk.delete(e.id);
        continue;
      }
      let k = this.walk.get(e.id);
      if (!k) {
        k = { n: 0, acc: 0, xs: [] };
        this.walk.set(e.id, k);
      }
      k.n++;
      k.acc += e.x - e.px;
      k.xs.push(k.acc);
      if (k.xs.length > 31) k.xs.shift();
      const moved = Math.abs(k.acc - k.xs[0]);
      if (k.n >= 31 && moved < 0.1) {
        this.bad('walk', `${e.ek} #${e.id} shows his ${e.anim} at x ${f2(e.x)} (state ${e.state}) and moved ${f2(moved)} in 0.5 s (${at})`);
        k.n = 0;
        k.acc = 0;
        k.xs.length = 0;
      }
    }
  }

  private hintCheck(w: World, at: string): void {
    const c = w.cam;
    const nLevel = w.level.hints.length;
    for (let i = 0; i < w.hints.length; i++) {
      const hn = w.hints[i];
      if (!hn.on || w.hintsDone[hn.icon]) continue;
      const what = `hint ${hn.icon} at x ${f2(hn.x)}`;
      if (hn.x < c.x - 0.5) this.bad('hint', `${what} drawn left behind (view from ${f2(c.x)}, ${at})`);
      if (i < nLevel) {
        if (hn.prop !== undefined && hn.prop >= 0) {
          const p = w.props.find((q) => q.idx === hn.prop);
          const d = w.level.props[hn.prop];
          if (!p || !p.active || p.dead) this.bad('hint', `${what} drawn with its prop gone (${at})`);
          else if (p.flying || Math.abs(p.x - d.x) > 0.3) this.bad('hint', `${what} drawn with its prop kicked away (now at ${f2(p.x)}) (${at})`);
        }
        if (hn.trig !== undefined && hn.trig >= 0 && w.triggerDone[hn.trig] && !w.trigLive(hn.trig)) this.bad('hint', `${what} drawn with its trigger's soldiers all down (${at})`);
      } else if (hn.icon === 'ride') {
        const ok = w.vehicles.some((v) => v.active && v.kind === 'boat' && v.owner === 'none' && v.gunner === 0 && v.state !== 'sink' && v.state !== 'gone' && v.state !== 'wreck');
        if (!ok) this.bad('hint', `${what} drawn with no free gun to take (${at})`);
      } else if (hn === w.dudHint) {
        if (!w.eshots.some((s) => s.active && s.kind === 'dud')) this.bad('hint', `${what} drawn with no dud lying (${at})`);
      }
    }
  }

  private readonly mz = { x: 0, y: 0 };
  private sniperCheck(w: World, at: string): void {
    for (const e of w.enemies) {
      if (!e.active || e.ek !== 'sniper' || (e.state as string) === 'dead') continue;
      for (const p of w.pickups) {
        if (!p.active || p.kind !== 'medal') continue;
        if (Math.abs(p.x - e.x) < e.w / 2 + 0.15 && p.y > e.y - 0.15 && p.y < e.y + e.h) this.bad('sniper', `sniper #${e.id} at (${f2(e.x)}, ${f2(e.y)}) stands on a medal at (${f2(p.x)}, ${f2(p.y)}) (${at})`);
      }
      if (e.sight > 0) {
        sniperMuzzle(e, this.mz);
        this.lineCheck(w, this.mz.x, this.mz.y, e.sightX, e.sightY, `sniper #${e.id}'s sight line`, at);
        const c = w.cam;
        if (this.mz.x < c.x || this.mz.x > c.x + c.w || this.mz.y < c.y || this.mz.y > w.camTop) {
          const n = (this.offRun.get(e.id) ?? 0) + 1;
          this.offRun.set(e.id, n);
          this.counts.sniperOff = (this.counts.sniperOff ?? 0) + 1;
          if (n >= 2) this.bad('sniper', `sniper #${e.id}'s sight line starts off screen at (${f2(this.mz.x)}, ${f2(this.mz.y)}) (view ${f2(c.x)}-${f2(c.x + c.w)} x ${f2(c.y)}-${f2(w.camTop)}, ${at})`);
        } else this.offRun.delete(e.id);
      } else this.offRun.delete(e.id);
    }
  }

  private camCheck(w: World, at: string): void {
    const h = w.hero;
    if (!h.active || h.down || w.phase !== 'play') return;
    const c = w.cam;
    const top = h.y + HERO.spriteH - w.camTop;
    const low = c.y - h.y;
    const left = c.x - (h.x - HERO.w / 2);
    const right = h.x + HERO.w / 2 - (c.x + c.w);
    const pit = low > 0 && c.y <= w.camBase() + 1e-6;
    const over = Math.max(top, pit ? 0 : low, left, right);
    if (over > 0.02) {
      this.camFrames++;
      this.camWorst = Math.max(this.camWorst, over);
      const side = over === top ? 'head over the top' : over === left ? 'past the left edge' : over === right ? 'past the right edge' : 'feet under the bottom';
      this.bad('camera', `her ${side} of the view by ${f2(over)} at (${f2(h.x)}, ${f2(h.y)}) (view ${f2(c.x)}-${f2(c.x + c.w)} x ${f2(c.y)}-${f2(w.camTop)}, ${at})`);
    }
  }

  private lineCheck(w: World, x0: number, y0: number, x1: number, y1: number, what: string, at: string): void {
    const ax = x0 + (x1 - x0) * 0.03;
    const ay = y0 + (y1 - y0) * 0.03;
    const bx = x0 + (x1 - x0) * 0.97;
    const by = y0 + (y1 - y0) * 0.97;
    if (Math.hypot(bx - ax, by - ay) < 0.1) return;
    const ts = w.phys.shotBlocked(ax, ay, bx, by);
    const td = deckCross(w, ax, ay, bx, by);
    if (ts >= 0 || td >= 0) this.bad('sniper', `${what} (${f2(x0)}, ${f2(y0)}) to (${f2(x1)}, ${f2(y1)}) crosses a ${ts >= 0 ? 'solid' : 'deck'} (${at})`);
  }

  private jetCheck(w: World, at: string): void {
    let capNow = false;
    for (const e of w.enemies) {
      if (!e.active || e.ek !== 'jetpack' || e.state !== 'air') continue;
      const s0 = this.seen.get(e.id) ?? w.elapsed;
      this.seen.set(e.id, s0);
      if (w.elapsed - s0 < 2.5) continue;
      const top = e.y + e.h;
      const over = top - (w.camTop - 0.8);
      if (over > 0.05) {
        capNow = true;
        this.jetCapMax = Math.max(this.jetCapMax, over);
      }
      const x0 = e.x + JETPACK.dx - JETPACK.w / 2;
      const x1 = e.x + JETPACK.dx + JETPACK.w / 2;
      for (const s of w.phys.surfs) {
        if (!s.on || s.heroOnly || s.kind === 'bouncer' || s.x1 < x0 || s.x0 > x1) continue;
        const under = s.kind === 'solid' ? s.y0 : s.y - 0.25;
        if (s.y <= e.y + e.h / 2) {
          if (e.y - s.y < 0.45) this.bad('jetpack', `jetpack #${e.id} at (${f2(e.x)}, ${f2(e.y)}) hovers ${f2(e.y - s.y)} over a deck at y ${f2(s.y)} (${f2(s.x0)}-${f2(s.x1)}) (${at})`);
        } else if (under - top < 0.45) this.bad('jetpack', `jetpack #${e.id} at (${f2(e.x)}, ${f2(e.y)}) hovers ${f2(under - top)} under a deck at y ${f2(s.y)} (${f2(s.x0)}-${f2(s.x1)}) (${at})`);
      }
    }
    if (capNow) {
      this.jetCap += DT;
      if (this.jetCap > 0.5) {
        this.bad('jetpack', `a jetpack's head over the cap (0.8 under the view's top ${f2(w.camTop)}) for over 0.5 s (${at})`);
        this.jetCap = -1e9;
      }
    } else this.jetCap = 0;
  }

  private eventCheck(w: World, at: string): void {
    for (let i = 0; i < w.events.n; i++) {
      const ev = w.events.items[i];
      if (ev.type === 'sniper_fire') {
        const x1 = ev.x + Math.cos(ev.a) * ev.b;
        const y1 = ev.y + Math.sin(ev.a) * ev.b;
        this.lineCheck(w, ev.x, ev.y, x1, y1, 'a sniper_fire streak', at);
      } else if (ev.type === 'explode' && ev.s === 'bomblet' && ev.g === 1) {
        this.counts.bomblets = (this.counts.bomblets ?? 0) + 1;
        let spikeTop = false;
        let real = Math.abs(ev.sy) < 0.02 && w.phys.groundAt(ev.x, 0.1);
        for (const z of w.hazards) {
          if (!z.active || z.surf < 0) continue;
          const s = w.phys.surfs[z.surf];
          if (z.kind === 'spikes' && ev.x >= s.x0 - 0.05 && ev.x <= s.x1 + 0.05 && Math.abs(ev.sy - s.y) < 0.02 && ev.sy > 0.05) spikeTop = true;
        }
        for (const s of w.phys.surfs) {
          if (s.on && !s.heroOnly && ev.x >= s.x0 - 0.3 && ev.x <= s.x1 + 0.3 && Math.abs(ev.sy - s.y) < 0.03) real = true;
        }
        for (const z of w.hazards) {
          if (!z.active || z.kind !== 'sandbags' || z.surf < 0) continue;
          const s = w.phys.surfs[z.surf];
          if (ev.x >= s.x0 - 0.3 && ev.x <= s.x1 + 0.3 && ev.sy >= s.y - 0.03 && ev.sy <= s.y + 0.4) real = true;
        }
        if (spikeTop) this.bad('bomblet', `a bomblet bursts on a spike fence's top at (${f2(ev.x)}, ${f2(ev.sy)}) (${at})`);
        else if (!real) this.bad('bomblet', `a bomblet's burst at (${f2(ev.x)}, ${f2(ev.sy)}) is on no surface (${at})`);
      } else if (ev.type === 'bail') {
        let best: { id: number; d: number; live: boolean } | null = null;
        for (const e of w.enemies) {
          if (!e.active || this.bailed.has(e.id)) continue;
          const d = Math.hypot(e.x - ev.x, e.y - ev.y);
          if (d < 0.6 && (!best || d < best.d)) best = { id: e.id, d, live: e.dropIn && e.state !== 'dead' && e.state !== 'tumble' };
        }
        if (best?.live) this.bailed.set(best.id, w.elapsed);
        else this.counts.bailsDown = (this.counts.bailsDown ?? 0) + 1;
      }
    }
  }

  private staticJeep(w: World): void {
    const half = KIT.jeep.size[0] / 2;
    for (const d of w.level.vehicles ?? []) {
      if (d.kind !== 'jeep' || d.x === undefined) continue;
      const fromR = d.from !== 'L';
      for (const p of w.level.props) {
        if ((p.y ?? 0) > 0.05) continue;
        const pw = p.k === 'drum' ? 0.7 : 0.9;
        const inPath = fromR ? p.x + pw / 2 > d.x - half - 0.05 && p.x < (d.at ?? d.x) + 20 : p.x - pw / 2 < d.x + half + 0.05 && p.x > (d.at ?? d.x) - 20;
        if (inPath) this.bad('jeep', `prop ${p.k} at x ${f2(p.x)} on the ground in the jeep's drive-in path (it stops at ${f2(d.x)}, its body ${f2(d.x - half)}-${f2(d.x + half)})`);
      }
    }
  }

  private readonly hb = { x0: 0, y0: 0, x1: 0, y1: 0 };
  private jeepCheck(w: World, at: string): void {
    const h = w.hero;
    for (const [id, t0] of this.bailed) {
      const e = w.enemies.find((q) => q.active && q.id === id);
      if (!e || (e.state as string) === 'dead' || e.state === 'tumble') {
        this.bailed.delete(id);
        continue;
      }
      if (!e.grounded) {
        if (w.elapsed - t0 > 3) {
          this.bad('jeep', `the bailing driver #${id} has not landed after 3 s (${at})`);
          this.bailed.delete(id);
        }
        continue;
      }
      this.bailed.delete(id);
      this.counts.bails = (this.counts.bails ?? 0) + 1;
      for (const v of w.vehicles) {
        if (!v.active || v.kind !== 'jeep') continue;
        jeepBody(v, this.hb);
        const ov = Math.min(e.x + e.w / 2, this.hb.x1) - Math.max(e.x - e.w / 2, this.hb.x0);
        if (ov > 0.05 || e.y > v.y + 0.3) this.bad('jeep', `the bailing driver landed at (${f2(e.x)}, ${f2(e.y)}) on or in the jeep (body ${f2(this.hb.x0)}-${f2(this.hb.x1)}) (${at})`);
      }
      if (Math.abs(h.x - e.x) > 0.3 && e.face !== (h.x >= e.x ? 1 : -1)) this.bad('jeep', `the bailing driver landed at x ${f2(e.x)} facing away from her (at ${f2(h.x)}) (${at})`);
    }
    for (const v of w.vehicles) {
      if (!v.active || v.kind !== 'jeep') continue;
      const was = this.gunners.get(v.id) ?? v.gunner;
      if (was > 0 && v.gunner === 0 && v.bursts === 0 && v.state !== 'wreck') this.bad('jeep', `the jeep's gunner went out before his first burst (jeep ${v.state} at x ${f2(v.x)}) (${at})`);
      this.gunners.set(v.id, v.gunner);
    }
  }

  private arenaCheck(w: World, at: string): void {
    if (w.arena < 0) {
      this.stand.clear();
      return;
    }
    const c = w.cam;
    const h = w.hero;
    for (const e of w.enemies) {
      if (!e.active || (e.state as string) === 'dead' || e.state === 'tumble' || e.state === 'fall' || !e.grounded || e.ek === 'nest' || e.ek === 'rusher') {
        this.stand.delete(e.id);
        continue;
      }
      let s = this.stand.get(e.id);
      if (!s || Math.abs(e.x - s.x) > 0.1) {
        s = { t: 0, x: e.x };
        this.stand.set(e.id, s);
      }
      s.t += DT;
      if (s.t < 1 || Math.abs(c.v) > 0.3 || Math.abs(e.x - h.x) < 2) continue;
      const l = e.x - c.x;
      const r = c.x + c.w - e.x;
      if (l < ARENA_HOLD.l - 0.05 || r < ARENA_HOLD.r - 0.05) {
        this.bad('arena', `${e.ek} #${e.id} stands at x ${f2(e.x)}, ${f2(l)} in from the view's left edge and ${f2(r)} from its right (view ${f2(c.x)}-${f2(c.x + c.w)}, arena ${w.arena}) (${at})`);
        s.t = -1e9;
      }
    }
  }

  private cmdCheck(w: World, at: string): void {
    const b = w.boss;
    if (b.state === 'off' || b.state === 'dead' || b.state === 'dying' || b.state === 'enter' || Math.abs(b.x - BOSS.home) > 0.01) return;
    const h = w.hero;
    const ed = w.level.geo.findIndex((g) => g.id === 'e_deck');
    if (ed < 0 || !h.grounded || h.on < 0 || w.phys.surfs[h.on].geo !== ed || Math.abs(w.cam.v) > 0.3) return;
    const bx = bossBoxes(w)[3];
    if (!bx.on) return;
    const room = w.cam.x + w.cam.w - bx.x1;
    this.cmdTime += DT;
    if (room < 1.5) this.cmdNear += DT;
    this.cmdMin = Math.min(this.cmdMin, room);
    if (room < 0) this.bad('commander', `the commander's head (${f2(bx.x0)}-${f2(bx.x1)}) is past the view's right edge ${f2(w.cam.x + w.cam.w)} with her on her deck at ${f2(h.x)} (tank ${b.state} at home) (${at})`);
  }

  private bodyCheck(w: World, at: string): void {
    const h = w.hero;
    if (!h.active || h.down || h.ride !== 0) return;
    for (const v of w.vehicles) {
      if (!v.active || v.kind !== 'jeep') continue;
      jeepBody(v, this.hb);
      const ov = Math.min(h.x + HERO.w / 2, this.hb.x1) - Math.max(h.x - HERO.w / 2, this.hb.x0);
      if (ov > 0.1 && h.y < this.hb.y1 - 0.02 && h.y + HERO.h > v.y) {
        this.bodyFrames++;
        this.bad('body', `her collider (${f2(h.x - HERO.w / 2)}-${f2(h.x + HERO.w / 2)}, feet ${f2(h.y)}) overlaps the jeep's body (${f2(this.hb.x0)}-${f2(this.hb.x1)}, top ${f2(this.hb.y1)}, ${v.state}) by ${f2(ov)} (${at})`);
      }
    }
    const b = w.boss;
    if (b.state !== 'off') {
      const x0 = b.x - BOSS.len / 2;
      const x1 = b.x + BOSS.len / 2;
      const ov = Math.min(h.x + HERO.w / 2, x1) - Math.max(h.x - HERO.w / 2, x0);
      if (ov > 0.1 && h.y < 3.0) {
        this.bodyFrames++;
        this.tankFrames++;
        this.bad('body', `her collider (${f2(h.x - HERO.w / 2)}-${f2(h.x + HERO.w / 2)}, feet ${f2(h.y)}) overlaps the tank's hull (${f2(x0)}-${f2(x1)}, ${b.state}) by ${f2(ov)} (${at})`);
      }
    }
  }

  summary(): string {
    const c = (k: string): number => this.counts[k] ?? 0;
    return (
      `walk ${c('walk')}, hint ${c('hint')}, sniper ${c('sniper')}, jetpack ${c('jetpack')} (worst head over the cap ${f2(this.jetCapMax)}), ` +
      `bomblet ${c('bomblet')} of ${c('bomblets')} bursts, jeep ${c('jeep')} (bails ${c('bails')}, put down as they bail ${c('bailsDown')}), arena ${c('arena')}, ` +
      `commander ${c('commander')} (on her deck with the tank at home ${this.cmdTime.toFixed(1)} s, head room min ${this.cmdTime ? f2(this.cmdMin) : '-'}, under 1.5 for ${this.cmdNear.toFixed(1)} s), ` +
      `body ${this.bodyFrames} frames (the tank ${this.tankFrames}), sniper line off screen ${c('sniperOff')} frames, ` +
      `camera ${this.camFrames} frames out (worst ${f2(this.camWorst)})`
    );
  }
}
