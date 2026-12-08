import '@fontsource/saira-stencil-one/400.css';
import '@fontsource/barlow-condensed/700.css';
import './ui/styles.css';

import { Application, type Container } from 'pixi.js';
import { AudioPlayer } from './audio/audio';
import { rideMode } from './data/coach';
import { DT, FRAME } from './data/defs';
import { LEVEL1 } from './data/level1';
import { LEVELS } from './data/levels';
import { Input } from './input/input';
import type { GameEvent } from './sim/core';
import type { InputFrame, LevelDef } from './sim/types';
import { World } from './sim/world';
import { Coach } from './ui/coach';
import { LEVEL_COUNT, Progress } from './ui/progress';
import { Touch } from './ui/touch';
import { UI, type UILayout } from './ui/ui';
import { wantHalf } from './view/assets';
import { Atlas } from './view/atlas';
import { reduceMotion } from './view/comfort';
import { useLevelBg } from './view/dressing';
import { fitFrame } from './view/frame';
import { fxSound } from './view/fxTable';
import { loadLevelData } from './view/levelData';
import { useLevelLook } from './view/look';
import { Parallax } from './view/parallax';
import { makeTextures, type Tex } from './view/textures';
import { GameView } from './view/view';
import { L3_LOOPS, l3Loops, l3Sound } from './view/l3/sounds';
import { L2_LOOPS, l2Loops, l2Sound } from './view/l2/sounds';

const V3_LOOPS = ['flame_loop', 'jet_loop', 'heavy_fire', 'boat_engine', 'jeep_engine', 'boulder_rumble', 'fire_crackle', ...L2_LOOPS, ...L3_LOOPS];

type State = 'loading' | 'title' | 'levels' | 'play' | 'pause' | 'results' | 'howto';

const params = new URLSearchParams(location.search);
const UNLOCK_ALL = import.meta.env.DEV && (params.get('unlock') === 'all' || params.has('play'));
const PLAY_LEVEL = import.meta.env.DEV ? Math.max(0, Math.floor(Number(params.get('play')) || 0)) : 0;
const FILM_VIEW = import.meta.env.DEV && params.has('film') ? (params.get('film') ?? '').split(',').map(Number) : null;
const COACH_OFF = params.get('coach') === '0';

function maxTextureSize(app: Application): number {
  const r = app.renderer as unknown as { gl?: WebGLRenderingContext; gpu?: { device?: { limits?: { maxTextureDimension2D?: number } } } };
  const n = r.gl ? Number(r.gl.getParameter(r.gl.MAX_TEXTURE_SIZE)) : Number(r.gpu?.device?.limits?.maxTextureDimension2D);
  return n > 0 ? n : 4096;
}
const STEP_SOUND: Record<string, string> = { path: 'step_sand', bank: 'step_sand', grass: 'step_sand', sand: 'step_sand', bridge: 'step_wood', flagstone: 'step_steel', deck: 'step_steel', dock: 'step_wood' };
const VO: Record<string, string> = { mg: 'vo_machine_gun', shotgun: 'vo_shotgun', launcher: 'vo_launcher' };

class Game {
  private readonly root = document.getElementById('game')!;
  private readonly ui = new UI(this.root);
  private readonly input = new Input(this.root);
  private readonly touch: Touch;
  private readonly audio = new AudioPlayer();
  private readonly app = new Application();
  view!: GameView;
  parallax!: Parallax;
  world!: World;
  level: LevelDef = LEVEL1;
  levelN = 1;
  readonly progress = new Progress(UNLOCK_ALL);
  state: State = 'loading';
  private atlas!: Atlas;
  private tex!: Tex;
  private half = false;
  private lazy = false;
  private switching = false;
  private worldFresh = true;
  bot: { think(w: World, inp: InputFrame): void } | null = null;
  private L!: UILayout & { res: number; phone: boolean };
  private acc = 0;
  private readonly between = { mx: 0, down: false, up: false };
  private owed = 0;
  private maxRes = 2;
  private res = 2;
  private slowT = 0;
  private fastT = 0;
  private layoutQueued = false;
  private engineOn = false;
  private chainSeen = false;
  private readonly coach: Coach;
  private howFrom: State = 'title';
  private howBack: HTMLElement | null = null;
  private readonly gp = { x: 0, y: 0 };
  private readonly edge = document.createElement('div');
  private inset = false;
  private matteCol = -1;
  private matteT = 0;

  constructor() {
    this.touch = new Touch(this.root, this.input);
    for (const id of ['title', 'levels', 'pause', 'results', 'howto', 'loading']) this.root.appendChild(document.getElementById(id)!);
    this.coach = new Coach(this.ui.view, { seen: (id) => this.progress.coachSeen(id), done: (id) => this.progress.coachDone(id) });
    this.maxRes = Math.min(window.devicePixelRatio || 1, 2);
    this.res = this.maxRes;
    this.computeLayout();
    this.ui.layout(this.L);
    this.touch.layout(this.L);
    this.ui.setScreen('loading');
    this.wire();
    this.applyMotion(reduceMotion.get());
    reduceMotion.subscribe((on) => this.applyMotion(on));
    reduceMotion.subscribe(() => {
      if (this.view) this.applyLayout();
    });
  }

  async boot(): Promise<void> {
    const half = wantHalf();
    const lazy = half || params.get('lazy') === '1';
    this.half = half;
    this.lazy = lazy;
    const fonts = Promise.all([document.fonts.load('700 32px "Barlow Condensed"'), document.fonts.load('40px "Saira Stencil One"')]).catch(() => undefined);
    await this.app.init({
      width: this.L.viewW,
      height: this.L.viewH,
      resolution: this.res,
      autoDensity: true,
      antialias: false,
      background: 0x1d1430,
      preference: params.get('gpu') === 'webgpu' ? 'webgpu' : 'webgl',
      powerPreference: 'high-performance',
      hello: false,
    });
    this.ui.view.insertBefore(this.app.canvas, this.ui.view.firstChild);
    this.edge.style.cssText = 'position:absolute;inset:0;pointer-events:none;display:none';
    this.app.canvas.after(this.edge);
    this.root.style.transition = 'background-color 0.4s linear';
    this.audio.preload();
    const tex = makeTextures();
    const atlas = new Atlas();
    this.tex = tex;
    this.atlas = atlas;
    this.ui.howto.setSprites((k) => atlas.get(k));
    Parallax.maxTexture = maxTextureSize(this.app);
    const level = this.level;
    this.parallax = new Parallax(level, tex);
    let pa = 0;
    let pb = 0;
    const prog = (): void => this.ui.progress(pa * 0.55 + pb * 0.45);
    await Promise.all([
      atlas.load(half, (f) => {
        pa = f;
        prog();
      }),
      this.parallax.load(half, lazy, level.start, (f) => {
        pb = f;
        prog();
      }),
      fonts,
    ]);
    this.view = new GameView(level, atlas, tex, this.parallax);
    if (params.get('post') === '0') this.view.setPost(false);
    this.app.stage.addChild(this.view.root);
    this.newWorld();
    this.applyLayout();
    this.app.ticker.add((t) => this.frame(t.deltaMS / 1000));
    this.ui.doneLoading();
    this.setState('title');
    this.audio.music('title');
    if (PLAY_LEVEL > 0) {
      if (PLAY_LEVEL === 1) this.start();
      else void this.playLevel(PLAY_LEVEL);
    }
    setTimeout(() => this.ui.strip.preload(), 1500);
  }

  private playable(n: number): boolean {
    return !!LEVELS[n - 1];
  }

  private openToPlay(n: number): boolean {
    return n >= 1 && n <= LEVEL_COUNT && this.progress.isUnlocked(n) && this.playable(n);
  }

  private nextCard(): number {
    let last = 1;
    for (let n = 1; n <= LEVEL_COUNT; n++) {
      if (!this.openToPlay(n)) continue;
      if (!this.progress.finished(n)) return n;
      last = n;
    }
    return last;
  }

  private openLevels(focus?: number): void {
    const states = [];
    for (let n = 1; n <= LEVEL_COUNT; n++) {
      const b = this.progress.best(n);
      states.push({ open: this.openToPlay(n), medals: b ? b.medals : -1 });
    }
    const next = this.nextCard();
    this.ui.strip.set(states, next, focus ?? next);
    if (this.state === 'play' || this.state === 'pause' || this.state === 'results') {
      this.audio.stopLoops();
      this.audio.loop('tank_engine', false);
      this.engineOn = false;
      this.audio.duck(1);
      this.audio.music('title', 1);
      this.worldFresh = false;
    }
    this.setState('levels');
  }

  private lockedCard(n: number): void {
    this.ui.strip.shake(n);
    this.audio.play('ui_tap', 0.9, 0.55, 0, 0.05);
  }

  private async playLevel(n: number): Promise<void> {
    if (this.switching || !this.openToPlay(n)) return;
    this.audio.unlock();
    if (n === this.levelN) {
      await this.restart();
      return;
    }
    this.switching = true;
    this.audio.play('ui_start');
    try {
      await this.switchLevel(n);
    } catch (err) {
      console.error(err);
      location.href = location.pathname;
      return;
    }
    this.switching = false;
    this.audio.duck(1);
    this.audio.play('vo_mission_start', 1, 1, 0, 0);
    this.audio.music('level');
    this.setState('play');
  }

  private async switchLevel(n: number): Promise<void> {
    this.audio.stopLoops();
    this.audio.loop('tank_engine', false);
    this.engineOn = false;
    this.audio.music('', 0.6);
    this.ui.showLoading();
    this.setState('loading');
    await new Promise((r) => requestAnimationFrame(() => r(undefined)));
    this.app.stage.removeChild(this.view.root);
    this.parallax.destroy();
    this.view.destroy();
    this.atlas.unloadLevel();
    const lv = n > 1 ? await loadLevelData(n) : null;
    useLevelBg(n, lv?.bg, lv?.layout);
    useLevelLook(n, lv?.look);
    const def = LEVELS[n - 1];
    if (!def) throw new Error(`level ${n} has no definition`);
    this.level = def;
    this.levelN = n;
    this.parallax = new Parallax(def, this.tex);
    let pa = lv ? 0 : 1;
    let pb = 0;
    const prog = (): void => this.ui.progress(pa * 0.4 + pb * 0.6);
    await Promise.all([
      lv
        ? this.atlas.loadLevel(lv.level, lv.atlas, this.half, (f) => {
            pa = f;
            prog();
          })
        : undefined,
      this.parallax.load(this.half, this.lazy, def.start, (f) => {
        pb = f;
        prog();
      }),
    ]);
    this.view = new GameView(def, this.atlas, this.tex, this.parallax);
    if (params.get('post') === '0') this.view.setPost(false);
    this.app.stage.addChild(this.view.root);
    this.newWorld();
    this.applyLayout();
    this.ui.doneLoading();
  }

  private newWorld(): void {
    this.world = new World(this.level, (Math.random() * 1e9) | 0);
    this.world.calm = reduceMotion.get();
    this.world.setView(this.L.viewW / this.L.ppu, this.L.groundY / this.L.ppu, this.L.portrait);
    this.world.snapCamera();
    const cp = import.meta.env.DEV ? Number(params.get('cp')) || 0 : 0;
    if (cp > 0) {
      const w = this.world;
      w.checkpoint = cp;
      this.level.triggers.forEach((t, i) => (w.triggerDone[i] = t.at <= cp + 0.5));
      w.respawn();
      w.events.clear();
    }
    this.view.setWorld(this.world);
    this.coach.setLevel(this.level.id);
    this.ui.resetHud();
    this.input.releaseAll();
    this.touch.releaseAll();
    this.acc = 0;
    this.audio.stopLoops();
    this.engineOn = false;
    this.chainSeen = false;
  }

  private wire(): void {
    const ui = this.ui;
    const input = this.input;
    input.onGesture = () => this.audio.unlock();
    input.onPause = () => {
      if (this.state === 'play') this.pause();
      else if (this.state === 'pause') this.resume();
      else if (this.state === 'howto') this.closeHowTo();
      else if (this.state === 'levels') this.toTitle();
      else if (this.state === 'results') this.openLevels(this.levelN);
    };
    input.onConfirm = () => {
      const fb = this.state === 'title' || this.state === 'pause' || this.state === 'howto' ? this.ui.focused() : null;
      if (fb) fb.click();
      else if (this.state === 'howto') this.closeHowTo();
      else if (this.state === 'title') this.titlePlay();
      else if (this.state === 'levels') this.ui.strip.confirm();
      else if (this.state === 'pause') this.resume();
      else if (this.state === 'results') this.resultsDefault();
    };
    input.onNav = (dx) => {
      if (this.state === 'levels') this.ui.strip.nav(dx);
      else if (this.state === 'title' || this.state === 'pause' || this.state === 'howto') this.ui.step(dx);
    };
    input.onBack = () => {
      if (this.state === 'levels') this.toTitle();
      else if (this.state === 'howto') this.closeHowTo();
      else if (this.state === 'pause') this.resume();
      else if (this.state === 'results') this.openLevels(this.levelN);
    };
    input.onDevice = () => {
      this.syncToggles();
      this.ui.howto.setDevice(input.lastDevice);
      this.ui.setDevice(input.lastDevice);
    };
    ui.onPlay = () => this.titlePlay();
    ui.onPause = () => this.pause();
    ui.onHowTo = () => this.openHowTo();
    ui.howto.onClose = () => this.closeHowTo();
    ui.onMotion = () => reduceMotion.set(!reduceMotion.get());
    this.coach.onShow = () => this.audio.play('ui_tap', 0.45, 1.25, 0, 0.2);
    ui.onResume = () => this.resume();
    ui.onRestart = () => void this.restart();
    ui.onNext = () => void this.playLevel(this.levelN + 1);
    ui.onLevels = () => {
      this.audio.play('ui_tap');
      this.openLevels(this.levelN);
    };
    const strip = ui.strip;
    strip.onPick = (n) => void this.playLevel(n);
    strip.onLocked = (n) => this.lockedCard(n);
    strip.onBack = () => this.toTitle();
    strip.onMove = () => this.audio.play('ui_tap', 0.5, 1.15, 0, 0.05);
    ui.onTap = () => this.audio.play('ui_tap');
    ui.onSound = () => {
      this.audio.setMuted(!this.audio.muted);
      this.syncToggles();
    };
    ui.onAuto = () => {
      input.setAuto(!input.auto);
      this.syncToggles();
    };
    this.ui.setDevice(input.lastDevice);
    this.syncToggles();

    const relayout = (): void => {
      if (this.layoutQueued) return;
      this.layoutQueued = true;
      requestAnimationFrame(() => {
        this.layoutQueued = false;
        this.applyLayout();
      });
    };
    window.addEventListener('resize', relayout);
    window.addEventListener('orientationchange', () => setTimeout(relayout, 120));
    window.visualViewport?.addEventListener('resize', relayout);
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        if (this.state === 'play') this.pause();
        this.audio.suspend(true);
      } else this.audio.suspend(false);
    });
    const stop = (e: Event): void => e.preventDefault();
    document.addEventListener('contextmenu', stop);
    document.addEventListener('gesturestart', stop);
    document.addEventListener('dblclick', stop);
    document.addEventListener('selectstart', stop);
    document.addEventListener('touchmove', stop, { passive: false });
  }

  private syncToggles(): void {
    this.ui.setToggles(!this.audio.muted, this.input.auto);
  }

  private setState(s: State): void {
    this.state = s;
    this.input.enabled = s === 'play';
    this.ui.setScreen(s);
    if (s === 'play') this.worldFresh = false;
    if (s !== 'play') {
      this.input.releaseAll();
      this.touch.releaseAll();
    }
  }

  private titlePlay(): void {
    if (this.state !== 'title' || this.switching) return;
    if (this.progress.firstRun) {
      if (this.levelN === 1 && this.worldFresh) this.start();
      else void this.playLevel(1);
      return;
    }
    this.audio.unlock();
    this.audio.play('ui_tap');
    this.openLevels();
  }

  private toTitle(): void {
    if (this.state !== 'levels') return;
    this.audio.play('ui_tap');
    this.setState('title');
  }

  private openHowTo(): void {
    if (this.state !== 'title' && this.state !== 'pause') return;
    this.howFrom = this.state;
    this.howBack = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    this.progress.coachReset();
    this.coach.reset();
    this.ui.howto.setDevice(this.input.lastDevice);
    this.setState('howto');
    this.ui.focusFirst();
  }

  private closeHowTo(): void {
    if (this.state !== 'howto') return;
    this.audio.play('ui_tap');
    this.setState(this.howFrom);
    const b = this.howBack;
    this.howBack = null;
    if (b && this.ui.menu().includes(b as HTMLButtonElement)) b.focus({ preventScroll: true });
  }

  private applyMotion(on: boolean): void {
    document.documentElement.classList.toggle('reduce-motion', on);
    this.ui.setMotion(on);
  }

  private readonly toScreen = (x: number, y: number): { x: number; y: number } => {
    const lane = (this.view as unknown as { lane: Container }).lane;
    this.gp.x = x;
    this.gp.y = -y;
    const p = lane.toGlobal(this.gp);
    return { x: p.x, y: p.y };
  };

  private readonly keepOut = (): { x0: number; y0: number; x1: number; y1: number }[] => {
    const out = this.ui.hudBoxes();
    const L = this.L;
    if (this.input.lastDevice === 'touch' && !L.portrait) {
      for (const z of this.touch.zones) out.push({ x0: z.x - z.r - L.viewX - 6, y0: z.y - z.r - L.viewY - 6, x1: z.x + z.r - L.viewX + 6, y1: z.y + z.r - L.viewY + 6 });
    }
    return out;
  };

  private resultsNext = false;

  private resultsDefault(): void {
    if (this.resultsNext) void this.playLevel(this.levelN + 1);
    else void this.restart();
  }

  private start(): void {
    if (this.state !== 'title') return;
    this.audio.unlock();
    this.audio.play('ui_start');
    this.audio.play('vo_mission_start', 1, 1, 0, 0);
    this.audio.music('level');
    this.setState('play');
  }

  private pause(): void {
    if (this.state !== 'play') return;
    this.audio.play('ui_tap');
    this.audio.duck(0.35);
    this.audio.loop('tank_engine', false);
    this.engineOn = false;
    this.ui.legend.use('pause');
    this.ui.pauseControls(rideMode(this.world));
    this.setState('pause');
  }

  private resume(): void {
    if (this.state !== 'pause') return;
    this.audio.play('ui_tap');
    this.audio.duck(1);
    this.acc = 0;
    this.ui.legend.wake(4);
    this.setState('play');
  }

  private async restart(): Promise<void> {
    if (this.switching) return;
    this.audio.play('ui_start');
    this.audio.duck(1);
    await this.parallax.ensure(this.level.start);
    this.newWorld();
    this.audio.music('level');
    this.setState('play');
  }

  private readSafe(): { t: number; r: number; b: number; l: number } {
    const p = document.getElementById('safe-probe');
    if (!p) return { t: 0, r: 0, b: 0, l: 0 };
    const cs = getComputedStyle(p);
    return { t: parseFloat(cs.paddingTop) || 0, r: parseFloat(cs.paddingRight) || 0, b: parseFloat(cs.paddingBottom) || 0, l: parseFloat(cs.paddingLeft) || 0 };
  }

  private computeLayout(): void {
    const W = Math.round(window.innerWidth);
    const H = Math.round(window.innerHeight);
    const safe = this.readSafe();
    const portrait = H > W;
    const compact = Math.min(W, H) < FRAME.compactShortSide;
    const fr = fitFrame(W, H, safe.t, portrait, compact);
    const ui = Math.max(0.8, Math.min(1.5, Math.min(W, H) / 400));
    this.L = { W, H, viewX: fr.x, viewY: fr.y, viewW: fr.w, viewH: fr.h, groundY: fr.groundY, ppu: fr.ppu, portrait, compact, safe, ui, res: this.res, phone: compact };
    this.inset = fr.inset && !FILM_VIEW;
    if (FILM_VIEW) Object.assign(this.L, { viewX: 0, viewY: 0, viewW: W, viewH: H, ppu: W / FILM_VIEW[0], groundY: Math.round((W / FILM_VIEW[0]) * FILM_VIEW[1]), portrait: false });
  }

  private applyLayout(): void {
    this.computeLayout();
    const L = this.L;
    this.app.renderer.resolution = this.res;
    this.app.renderer.resize(L.viewW, L.viewH);
    this.ui.layout(L);
    this.touch.layout(L);
    if (this.view) {
      this.view.setLayout({ w: L.viewW, h: L.viewH, ppu: L.ppu, groundY: L.groundY, portrait: L.portrait, res: this.res, ui: L.ui, phone: L.phone });
    }
    if (this.world) {
      this.world.calm = reduceMotion.get();
      this.world.setView(L.viewW / L.ppu, L.groundY / L.ppu, L.portrait);
    }
    this.edge.style.display = this.inset ? 'block' : 'none';
    if (!this.inset) this.root.style.backgroundColor = '';
    this.matteCol = -1;
    this.paintMatte();
  }

  private paintMatte(): void {
    if (!this.inset || !this.parallax) return;
    const c = this.parallax.backdropTint;
    if (c === this.matteCol) return;
    this.matteCol = c;
    const rgb = `${(c >> 16) & 255}, ${(c >> 8) & 255}, ${c & 255}`;
    this.root.style.backgroundColor = `rgb(${rgb})`;
    const L = this.L;
    const f = Math.round(Math.min(L.viewW, L.viewH) * 0.05);
    const ramp = (dir: string): string => `linear-gradient(${dir}, rgba(${rgb}, 1), rgba(${rgb}, 0.5) 35%, rgba(${rgb}, 0))`;
    const layers: string[] = [];
    if (L.viewX > 0) layers.push(`${ramp('to right')} left / ${f}px 100% no-repeat`, `${ramp('to left')} right / ${f}px 100% no-repeat`);
    if (L.viewY > 0) layers.push(`${ramp('to bottom')} top / 100% ${f}px no-repeat`, `${ramp('to top')} bottom / 100% ${f}px no-repeat`);
    this.edge.style.background = layers.join(', ');
  }

  private frame(rawDt: number): void {
    if (this.state === 'loading') return;
    if (!Number.isFinite(rawDt)) rawDt = 0;
    const dt = Math.min(0.1, Math.max(0, rawDt));
    this.input.pollPads();
    const w = this.world;
    this.coach.enabled = !this.bot && !COACH_OFF && !FILM_VIEW;
    const slow = this.state === 'play' ? this.coach.scale : 1;
    if (this.state === 'play' || this.state === 'results') {
      if (slow < 1) this.sample(dt, slow);
      this.acc += dt * slow;
      let n = 0;
      while (this.acc >= DT && n < 8) {
        this.step();
        this.acc -= DT;
        n++;
      }
      if (n >= 8) this.acc = 0;
    }
    const alpha = this.state === 'play' || this.state === 'results' ? Math.min(1, this.acc / DT) : 1;
    this.view.hintsOn = !this.coach.enabled;
    this.view.render(alpha, this.state === 'pause' || this.state === 'howto' ? 0 : dt * slow);
    this.coach.update(w, dt, { play: this.state === 'play', device: this.input.lastDevice, auto: this.input.auto, alpha, w: this.L.viewW, h: this.L.viewH, ppu: this.L.ppu, toScreen: this.toScreen, keepOut: this.keepOut });
    if (this.state === 'play' || this.state === 'pause') this.ui.update(w, dt);
    this.ui.playLegend(this.state === 'play' && this.coach.enabled && this.input.lastDevice !== 'touch', this.input.lastDevice, this.input.auto, rideMode(w), dt);
    this.touch.show(this.input.lastDevice === 'touch' && this.state === 'play', !this.input.auto);
    this.touch.setRiding(this.state === 'play' && ((w.hero as { ride?: number }).ride ?? 0) > 0);

    const b = w.boss;
    const on = this.state === 'play' && b.state !== 'off' && b.state !== 'dead' && b.state !== 'dying';
    if (on !== this.engineOn || on) {
      this.audio.loop('tank_engine', on, b.state === 'shove' || b.state === 'enter' ? 1.3 : 1);
      this.engineOn = on;
    }
    this.v3Loops(w);
    this.adaptResolution(rawDt);
    this.matteT -= dt;
    if (this.matteT <= 0) {
      this.matteT = 0.25;
      this.paintMatte();
    }
  }

  private readonly loopsOn = new Set<string>();

  private v3Loops(w: World): void {
    const want = new Map<string, number>();
    if (this.state === 'play') {
      const c = w.cam;
      const L = c.x - 4;
      const R = c.x + c.w + 4;
      const mid = c.x + c.w / 2;
      const near = (key: string, x: number, gain = 1): void => {
        if (!(x >= L && x <= R)) return;
        const v = (1 - Math.min(0.65, Math.abs(x - mid) / Math.max(1, c.w))) * gain;
        want.set(key, Math.max(want.get(key) ?? 0, v));
      };
      for (const e of w.enemies) {
        if (!e.active || e.state === 'dead') continue;
        const ek = e.ek as string;
        const spray = (e as { spray?: number }).spray ?? 0;
        if (ek === 'flamer' && spray > 0) near('flame_loop', e.x, e.state === 'swing' ? 1 : 0.4);
        else if (ek === 'jetpack' && e.state === 'air') near('jet_loop', e.x);
        else if (ek === 'heavy' && e.anim === 'fire') near('heavy_fire', e.x);
      }
      for (const v of (w as { vehicles?: { active: boolean; kind: string; state: string; x: number }[] }).vehicles ?? []) {
        if (!v.active || v.state === 'gone' || v.state === 'wreck' || v.state === 'sink') continue;
        if (v.kind === 'boat') near('boat_engine', v.x);
        else if (v.kind === 'jeep' && (v.state === 'in' || v.state === 'out')) near('jeep_engine', v.x);
      }
      for (const z of (w as { hazards?: { active: boolean; kind: string; state: string; x: number; w: number }[] }).hazards ?? []) {
        if (!z.active) continue;
        if (z.kind === 'boulder' && z.state === 'roll') near('boulder_rumble', z.x);
        else if (z.kind === 'firepatch' && z.state === 'burn') near('fire_crackle', z.x);
      }
      if (w.l2) l2Loops(w, near);
      if (w.l3) l3Loops(w, near, want);
    }
    for (const k of V3_LOOPS) {
      const vol = want.get(k);
      if (vol !== undefined) {
        this.audio.loop(k, true, vol, 0.035);
        this.loopsOn.add(k);
      } else if (this.loopsOn.has(k)) {
        this.audio.loop(k, false, 1, 0.035);
        this.loopsOn.delete(k);
      }
    }
  }

  private sample(dt: number, slow: number): void {
    const f = this.input.build();
    const b = this.between;
    if (f.mx) b.mx = f.mx;
    b.down ||= f.down;
    b.up ||= f.up;
    if (f.jump) this.owed = Math.min(0.3, this.owed + dt * (1 - slow));
  }

  private hold(f: InputFrame, w: World): void {
    const b = this.between;
    if (!f.mx && b.mx) f.mx = b.mx;
    f.down ||= b.down;
    f.up ||= b.up;
    b.mx = 0;
    b.down = b.up = false;
    if (f.jump || f.jumpPressed) return;
    const h = w.hero;
    if (this.owed > 0 && !h.grounded && h.vy > 0 && rideMode(w) === 'foot') {
      f.jump = true;
      this.owed -= DT;
    } else this.owed = 0;
  }

  private learn(f: InputFrame): void {
    const lg = this.ui.legend;
    if (f.mx) lg.use('move');
    if (f.jumpPressed) lg.use('jump');
    if (f.down) lg.use('crouch');
    if (f.up) lg.use('up');
    if (f.fire) lg.use('fire');
    if (f.rollPressed) lg.use('boot');
    if (f.grenadePressed) lg.use('grenade');
  }

  private step(): void {
    const w = this.world;
    const f = this.input.build();
    this.hold(f, w);
    if (this.coach.holdFire) f.auto = false;
    if (f.jumpPressed || f.rollPressed || f.grenadePressed || f.down) this.coach.act();
    this.learn(f);
    if (this.bot && this.state === 'play') this.bot.think(w, f);
    const frozen = w.hitstop > 0;
    w.step(f);
    if (frozen) this.input.carry();
    else this.input.consume();
    const q = w.events;
    for (let i = 0; i < q.n; i++) this.event(q.items[i]);
    q.clear();
  }

  private adaptResolution(dt: number): void {
    if (this.state !== 'play') return;
    if (dt > 0.25) return;
    if (dt > 0.021) {
      this.slowT += dt;
      this.fastT = 0;
    } else {
      this.slowT = Math.max(0, this.slowT - dt * 0.5);
      if (dt < 0.0175) this.fastT += dt;
    }
    if (this.slowT > 2 && this.res > 1) {
      this.res = this.res > 1.5 ? 1.5 : 1;
      this.slowT = 0;
      this.applyLayout();
    } else if (this.fastT > 20 && this.res < this.maxRes) {
      this.res = Math.min(this.maxRes, this.res + 0.5);
      this.fastT = 0;
      this.applyLayout();
    }
  }

  private pan(x: number): number {
    const c = this.world.cam;
    return Math.max(-0.7, Math.min(0.7, ((x - (c.x + c.w / 2)) / (c.w / 2)) * 0.6));
  }

  private boing(p: number): void {
    if (this.audio.has('boing')) this.audio.play('boing', 1, 1, p, 0.06);
    else this.audio.play('jump', 1, 1.3, p, 0.06);
  }

  private groundKind(x: number): string {
    for (const g of this.level.ground) if (x >= g.x0 && x < g.x1) return g.kind;
    return 'path';
  }

  private event(e: GameEvent): void {
    this.view.handle(e);
    const a = this.audio;
    const p = this.pan(e.x);
    if (this.world.l2 && l2Sound(e, a, p)) return;
    if (this.world.l3 && l3Sound(e, a, p)) return;
    switch (e.type) {
      case 'shot':
        a.play('shot_' + e.s, 1, 1, p * 0.5, e.s === 'mg' ? 0.05 : 0.04);
        break;
      case 'eshot':
        if (e.s === 'pistol') a.play('enemy_pistol', 1, 1, p);
        else if (e.s === 'nest' || e.s === 'boss_mg') a.play('nest_burst', 1, 1, p, 0.11);
        else a.play('enemy_shot', 1, e.s === 'smg' ? 1.1 : 1, p);
        break;
      case 'hit':
        if (e.b === 1) a.play('hit_steel', 0.8, 1, p);
        else a.play('hit_body', e.b === 2 ? 0.5 : 0.8, 1, p, 0.05);
        break;
      case 'spark':
        a.play('ricochet', 0.6, 1.08, p, 0.09);
        break;
      case 'ricochet':
      case 'stagger':
        a.play('ricochet', 1, 1, p);
        break;
      case 'explode':
        if (e.b > 0) a.play('explosion_big', 1, 1, p, 0.08);
        else a.play('explosion', e.s === 'boss' ? 0.8 : 1, 1, p, 0.06);
        break;
      case 'throw':
      case 'enemy_throw':
        a.play('grenade_throw', e.type === 'throw' ? 1 : 0.7, 1, p);
        break;
      case 'bounce':
        if (this.view.isBouncer(e.x, e.y)) this.boing(p);
        else a.play('grenade_bounce', 1, 1, p);
        break;
      case 'grenade_bounce':
        a.play('grenade_bounce', 1, 1, p);
        break;
      case 'hop':
        a.playAlt(['bonk', 'hit_body'], 1, 1, p, 0.05);
        break;
      case 'bonk':
        a.playAlt(['bonk', 'hit_body'], 0.8, 0.9, p, 0.08);
        break;
      case 'dive':
      case 'punt':
      case 'return':
        a.playAlt(['kick', 'hit_body'], 1, e.type === 'return' ? 1.1 : 1, p, 0.05);
        break;
      case 'dive_land':
        a.play('land', 1, 0.9, p);
        break;
      case 'tumble_hit':
        a.play('hit_body', 0.9, 0.9, p, 0.05);
        break;
      case 'crumble':
        a.play('crumble', e.a > 0 ? 1 : 0.5, e.a > 0 ? 0.9 : 1.15, p, 0.1);
        break;
      case 'splash':
        a.play('splash', 1, 1, p, 0.08);
        break;
      case 'pop':
        a.playAlt(['pop', 'canopy'], 1, 1, p);
        break;
      case 'dud':
        a.play('dud_thunk', 1, 1, p);
        break;
      case 'chain':
        this.chainSeen = true;
        a.play('combo', 1, Math.pow(2, Math.min(12, Math.max(0, e.a - 1)) / 12), 0, 0.05);
        this.ui.chainStep(e.a);
        break;
      case 'chain_end':
        this.ui.chainEnd();
        break;
      case 'chain_reward':
        a.play(e.s === 'heart' ? 'heart' : 'pickup_item', 1, 1.1, p);
        break;
      case 'jump':
        a.play('jump');
        break;
      case 'land':
        if (e.a < -1 || e.a > 4) a.play('land', Math.min(1, Math.abs(e.a) / 14 + 0.3), 1, p);
        break;
      case 'roll':
      case 'boot':
        a.play('roll');
        break;
      case 'step':
        a.play(STEP_SOUND[this.groundKind(e.x)] ?? 'step_sand', 0.7, 1, 0, 0.08);
        break;
      case 'hurt':
        a.play('hurt');
        break;
      case 'herodown':
        a.play('hero_down');
        this.ui.fade(true);
        break;
      case 'respawn':
        this.ui.fade(false);
        break;
      case 'pickup':
        a.play(e.s === 'heart' ? 'heart' : 'pickup_item');
        break;
      case 'pickup_weapon':
        a.play('pickup_weapon');
        if (VO[e.s]) setTimeout(() => a.play(VO[e.s], 1, 1, 0, 0), 180);
        this.ui.showCallout(e.s);
        break;
      case 'captive_free':
        a.play('captive_free', 1, 1, p);
        break;
      case 'captive_thanks':
        a.play('captive_thanks', 1, 1, p);
        break;
      case 'kill':
        a.play('enemy_yelp', 0.9, 0.95 + Math.random() * 0.15, p, 0.08);
        break;
      case 'rusher_yell':
        a.play('rusher_yell', 1, 1, p);
        break;
      case 'canopy':
        a.play('canopy', 1, 1, p);
        break;
      case 'crate_break':
        a.play('crate_break', 1, 1, p);
        break;
      case 'drum_hit':
        a.play('drum_hit', 1, 1, p);
        break;
      case 'boss_enter':
        a.music('boss', 1.6);
        break;
      case 'boss_shove':
        a.play('tank_shove', 1, 1, p);
        break;
      case 'boss_cannon':
        a.play('tank_cannon', 1, 1, p);
        setTimeout(() => a.play('shell_whistle', 1, 1, 0), 250);
        break;
      case 'boss_hit':
        a.play('tank_hurt', 0.8, 1, p, 0.25);
        break;
      case 'boss_phase':
        a.play('tank_hurt', 1, 0.9, p, 0);
        break;
      case 'boss_death':
        a.play('tank_death', 1, 1, p);
        a.music('', 2);
        break;
      case 'commander_out':
        a.play('enemy_yelp', 1, 0.8, p, 0);
        break;
      case 'go':
        a.play('go');
        this.ui.go(true, e.x);
        break;
      case 'arena_lock':
        this.ui.go(false);
        break;
      case 'combo':
        if (!this.chainSeen) a.play('combo', 1, 1 + Math.min(0.3, e.b * 0.06), 0, 0.1);
        break;
      case 'checkpoint':
        a.play('checkpoint');
        break;
      case 'victory':
        a.play('mission_complete');
        setTimeout(() => a.play('vo_mission_complete', 1, 1, 0, 0), 900);
        break;
      case 'finish': {
        const w = this.world;
        this.progress.finish(this.levelN, w.medals(), w.score, w.elapsed);
        this.resultsNext = this.openToPlay(this.levelN + 1);
        this.setState('results');
        this.ui.showResults(w, this.resultsNext);
        a.music('title', 2);
        break;
      }
      default: {
        const snd = fxSound(e.type);
        if (snd === 'arc_zap') a.solo(snd, 1, p);
        else if (snd && a.has(snd)) a.play(snd, 1, 1, p);
      }
    }
  }
}

if (import.meta.hot && params.get('hold') === '1') import.meta.hot.on('vite:beforeFullReload', () => new Promise<void>(() => undefined));

const game = new Game();
if (import.meta.env.DEV) (window as unknown as { rustwake: Game }).rustwake = game;
game.boot().catch((err) => {
  console.error(err);
});
