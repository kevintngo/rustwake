import soundsData from '../data/sounds.json';
import { ASSET_BASE, hasAsset, listAssets } from '../view/assets';

interface SfxDef {
  files: string[];
  gain?: number;
  loop?: boolean;
}
interface MusicDef {
  file: string;
  gain?: number;
  loop?: boolean;
}
interface SoundsFile {
  sfx?: Record<string, SfxDef>;
  music?: Record<string, MusicDef>;
}

const SOUNDS = soundsData as unknown as SoundsFile;
const NEW_SFX_GAIN = 0.28;

function sfxTable(): Record<string, SfxDef> {
  const out: Record<string, SfxDef> = { ...(SOUNDS.sfx ?? {}) };
  const known = new Set<string>();
  for (const d of Object.values(out)) for (const f of d.files) known.add(f);
  for (const path of listAssets('audio/sfx/')) {
    const file = path.slice('audio/'.length);
    if (known.has(file)) continue;
    const base = file.slice('sfx/'.length).replace(/(_\d+)?\.[a-z0-9]+$/i, '');
    if (!base) continue;
    const d = out[base];
    if (d && SOUNDS.sfx?.[base]) continue;
    if (d) d.files.push(file);
    else out[base] = { files: [file], gain: NEW_SFX_GAIN };
  }
  return out;
}
const SFX = sfxTable();
const MUTE_KEY = 'rustwake.sound';

interface Voice {
  src: AudioBufferSourceNode;
  gain: GainNode;
}

export class AudioPlayer {
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private sfxBus: GainNode | null = null;
  private musicBus: GainNode | null = null;
  private readonly buffers = new Map<string, AudioBuffer[]>();
  private readonly gains = new Map<string, number>();
  private readonly lastPlay = new Map<string, number>();
  private readonly loading = new Map<string, Promise<AudioBuffer | null>>();
  private musicName = '';
  private musicVoice: Voice | null = null;
  private loops = new Map<string, Voice>();
  muted = false;
  private unlocked = false;

  constructor() {
    try {
      this.muted = localStorage.getItem(MUTE_KEY) === 'off';
    } catch {
      this.muted = false;
    }
    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AC) return;
    try {
      this.ctx = new AC({ latencyHint: 'interactive' });
    } catch {
      this.ctx = null;
      return;
    }
    const c = this.ctx;
    this.master = c.createGain();
    this.master.gain.value = this.muted ? 0 : 1;
    this.master.connect(c.destination);
    this.sfxBus = c.createGain();
    this.sfxBus.gain.value = 0.9;
    this.sfxBus.connect(this.master);
    this.musicBus = c.createGain();
    this.musicBus.gain.value = 0.8;
    this.musicBus.connect(this.master);
    for (const [k, d] of Object.entries(SFX)) this.gains.set(k, d.gain ?? 1);
  }

  preload(): void {
    if (!this.ctx) return;
    for (const [name, d] of Object.entries(SFX)) {
      d.files.forEach((f) => void this.fetch(f).then((b) => b && this.add(name, b)));
    }
  }

  private add(name: string, b: AudioBuffer): void {
    let list = this.buffers.get(name);
    if (!list) {
      list = [];
      this.buffers.set(name, list);
    }
    list.push(b);
  }

  private fetch(file: string): Promise<AudioBuffer | null> {
    let p = this.loading.get(file);
    if (p) return p;
    const ctx = this.ctx;
    p = (async (): Promise<AudioBuffer | null> => {
      if (!ctx || !hasAsset('audio/' + file)) return null;
      try {
        const r = await fetch(ASSET_BASE + 'audio/' + file);
        if (!r.ok) return null;
        const data = await r.arrayBuffer();
        return await ctx.decodeAudioData(data);
      } catch {
        return null;
      }
    })();
    this.loading.set(file, p);
    return p;
  }

  unlock(): void {
    const c = this.ctx;
    if (!c) return;
    if (c.state !== 'running') void c.resume().catch(() => undefined);
    if (!this.unlocked) {
      this.unlocked = true;
      const b = c.createBuffer(1, 1, 22050);
      const s = c.createBufferSource();
      s.buffer = b;
      s.connect(c.destination);
      s.start(0);
    }
  }

  suspend(on: boolean): void {
    const c = this.ctx;
    if (!c) return;
    if (on) void c.suspend().catch(() => undefined);
    else if (this.unlocked) void c.resume().catch(() => undefined);
  }

  setMuted(m: boolean): void {
    this.muted = m;
    try {
      localStorage.setItem(MUTE_KEY, m ? 'off' : 'on');
    } catch {
    }
    const c = this.ctx;
    if (c && this.master) this.master.gain.setTargetAtTime(m ? 0 : 1, c.currentTime, 0.03);
  }

  play(name: string, vol = 1, rate = 1, pan = 0, minGap = 0.035): void {
    const c = this.ctx;
    if (!c || c.state !== 'running' || this.muted) return;
    const list = this.buffers.get(name);
    if (!list || !list.length) return;
    const now = c.currentTime;
    const last = this.lastPlay.get(name) ?? -1;
    if (now - last < minGap) return;
    this.lastPlay.set(name, now);
    const buf = list[(Math.random() * list.length) | 0];
    const src = c.createBufferSource();
    src.buffer = buf;
    src.playbackRate.value = rate * (0.96 + Math.random() * 0.08);
    const g = c.createGain();
    g.gain.value = (this.gains.get(name) ?? 1) * vol;
    let node: AudioNode = g;
    if (pan !== 0 && c.createStereoPanner) {
      const p = c.createStereoPanner();
      p.pan.value = Math.max(-1, Math.min(1, pan));
      g.connect(p);
      node = p;
    }
    src.connect(g);
    node.connect(this.sfxBus!);
    src.start();
  }

  has(name: string): boolean {
    const l = this.buffers.get(name);
    return !!l && l.length > 0;
  }

  playAlt(names: string[], vol = 1, rate = 1, pan = 0, minGap = 0.035): void {
    for (const n of names) if (this.has(n)) {
      this.play(n, vol, rate, pan, minGap);
      return;
    }
  }

  loop(name: string, on: boolean, vol = 1, fade = 0.15): void {
    const c = this.ctx;
    if (!c) return;
    const cur = this.loops.get(name);
    if (!on) {
      if (cur) {
        cur.gain.gain.setTargetAtTime(0, c.currentTime, fade);
        const s = cur.src;
        setTimeout(() => {
          try {
            s.stop();
          } catch {
          }
        }, 900);
        this.loops.delete(name);
      }
      return;
    }
    const target = (this.gains.get(name) ?? 1) * vol;
    if (cur) {
      cur.gain.gain.setTargetAtTime(target, c.currentTime, 0.1);
      return;
    }
    const list = this.buffers.get(name);
    if (!list || !list.length || c.state !== 'running') return;
    const src = c.createBufferSource();
    src.buffer = list[0];
    src.loop = true;
    const g = c.createGain();
    g.gain.value = 0;
    g.gain.setTargetAtTime(target, c.currentTime, Math.max(0.03, fade + 0.05));
    src.connect(g);
    g.connect(this.sfxBus!);
    src.start();
    this.loops.set(name, { src, gain: g });
  }

  private readonly solos = new Map<string, { src: AudioBufferSourceNode; gain: GainNode; take: number }>();

  solo(name: string, vol = 1, pan = 0): void {
    const c = this.ctx;
    if (!c || c.state !== 'running' || this.muted) return;
    const list = this.buffers.get(name);
    if (!list || !list.length) return;
    const last = this.solos.get(name);
    if (last) {
      last.gain.gain.setTargetAtTime(0, c.currentTime, 0.015);
      const s = last.src;
      setTimeout(() => {
        try {
          s.stop();
        } catch {
        }
      }, 120);
    }
    const take = last ? (last.take + 1) % list.length : 0;
    const src = c.createBufferSource();
    src.buffer = list[take];
    src.playbackRate.value = 0.97 + Math.random() * 0.06;
    const g = c.createGain();
    g.gain.value = (this.gains.get(name) ?? 1) * vol;
    let node: AudioNode = g;
    if (pan !== 0 && c.createStereoPanner) {
      const p = c.createStereoPanner();
      p.pan.value = Math.max(-1, Math.min(1, pan));
      g.connect(p);
      node = p;
    }
    src.connect(g);
    node.connect(this.sfxBus!);
    src.start();
    this.solos.set(name, { src, gain: g, take });
  }

  stopLoops(): void {
    for (const k of [...this.loops.keys()]) this.loop(k, false);
  }

  music(name: string, fade = 1.2): void {
    const c = this.ctx;
    if (!c || name === this.musicName) return;
    this.musicName = name;
    const old = this.musicVoice;
    this.musicVoice = null;
    if (old) {
      old.gain.gain.cancelScheduledValues(c.currentTime);
      old.gain.gain.setValueAtTime(old.gain.gain.value, c.currentTime);
      old.gain.gain.linearRampToValueAtTime(0, c.currentTime + fade);
      const s = old.src;
      setTimeout(() => {
        try {
          s.stop();
        } catch {
        }
      }, fade * 1000 + 100);
    }
    const d = name ? SOUNDS.music?.[name] : undefined;
    if (!d) return;
    void this.fetch(d.file).then((buf) => {
      if (!buf || this.musicName !== name || !this.ctx || !this.musicBus) return;
      const src = c.createBufferSource();
      src.buffer = buf;
      src.loop = d.loop !== false;
      const g = c.createGain();
      g.gain.value = 0;
      const t = c.currentTime;
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(d.gain ?? 0.5, t + fade);
      src.connect(g);
      g.connect(this.musicBus);
      src.start();
      this.musicVoice = { src, gain: g };
    });
  }

  duck(level: number, time = 0.3): void {
    const c = this.ctx;
    if (!c || !this.musicBus) return;
    this.musicBus.gain.setTargetAtTime(0.8 * level, c.currentTime, time);
  }
}
