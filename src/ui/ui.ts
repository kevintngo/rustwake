import type { RideMode } from '../data/coach';
import type { Device } from '../input/input';
import type { World } from '../sim/world';
import { el, iconButton, picture, setButtonPicture, setPicture, uiUrl } from './dom';
import { HowTo } from './howto';
import { Legend } from './legend';
import { LevelStrip } from './levels';

export interface UILayout {
  W: number;
  H: number;
  viewX: number;
  viewY: number;
  viewW: number;
  viewH: number;
  groundY: number;
  ppu: number;
  portrait: boolean;
  compact: boolean;
  safe: { t: number; r: number; b: number; l: number };
  ui: number;
}

type Screen = 'loading' | 'title' | 'levels' | 'play' | 'pause' | 'results' | 'howto';

const TITLE_ART = {
  wide: { w: 2560, h: 1440, her: [150, 380, 850, 1250], sun: [2323, 872, 110] },
  tall: { w: 1440, h: 2560, her: [260, 1120, 860, 1870], sun: [1266, 1335, 100] },
};

const WEAPON_ICON: Record<string, string> = { carbine: 'icon_carbine', mg: 'icon_mg', shotgun: 'icon_shotgun', launcher: 'icon_launcher', arc: 'icon_arc' };

export class UI {
  readonly root: HTMLElement;
  readonly view: HTMLElement;
  private readonly hud: HTMLElement;
  private readonly left: HTMLElement;
  private readonly right: HTMLElement;
  private readonly hearts: HTMLElement[] = [];
  private armour!: HTMLElement;
  private armourFill!: HTMLElement;
  private armourK = -1;
  private readonly weapon: HTMLElement;
  private readonly rounds: HTMLElement;
  private readonly grenN: HTMLElement;
  private readonly score: HTMLElement;
  private readonly combo: HTMLElement;
  private readonly comboN: HTMLElement;
  private readonly bossBar: HTMLElement;
  private readonly bossFill: HTMLElement;
  private readonly callout: HTMLElement;
  private readonly goArrow: HTMLElement;
  private readonly fadeEl: HTMLElement;
  readonly pauseBtn: HTMLButtonElement;

  private readonly title: HTMLElement;
  private readonly titleName: HTMLElement;
  private readonly playBtn: HTMLButtonElement;
  private readonly howBtn: HTMLButtonElement;
  private readonly titleSound: HTMLButtonElement;
  private readonly pauseHow: HTMLButtonElement;
  private readonly motionBtn: HTMLButtonElement;
  private readonly titleKey: HTMLElement;
  readonly legend: Legend;
  private readonly pauseLegend: Legend;
  private readonly soundWord: HTMLElement;
  private readonly autoWord: HTMLElement;
  private device: Device = 'keyboard';
  private rideMode: RideMode = 'foot';
  private autoOn = false;
  private legendIn = false;
  readonly howto: HowTo;
  private readonly pause: HTMLElement;
  private readonly resumeBtn: HTMLButtonElement;
  private readonly restartBtn: HTMLButtonElement;
  private readonly soundBtn: HTMLButtonElement;
  private readonly autoBtn: HTMLButtonElement;
  private readonly pauseLevelsBtn: HTMLButtonElement;
  private readonly results: HTMLElement;
  private readonly medals: HTMLElement[] = [];
  private readonly stats: { row: HTMLElement; n: HTMLElement }[] = [];
  private readonly resScore: HTMLElement;
  private readonly againBtn: HTMLButtonElement;
  private readonly nextBtn: HTMLButtonElement;
  private readonly resLevelsBtn: HTMLButtonElement;
  private readonly loading: HTMLElement;
  private readonly loadFill: HTMLElement;
  private loadTimer = 0;
  readonly strip: LevelStrip;

  private screen: Screen = 'loading';
  private L: UILayout | null = null;
  private last = { hp: -1, ammo: '', rounds: -2, gren: -1, score: -1, combo: -1, boss: -1, bossOn: false };
  private goT = 0;
  private goX = 1e9;
  private resultTimers: number[] = [];

  onPlay: () => void = () => undefined;
  onResume: () => void = () => undefined;
  onRestart: () => void = () => undefined;
  onPause: () => void = () => undefined;
  onSound: () => void = () => undefined;
  onAuto: () => void = () => undefined;
  onTap: () => void = () => undefined;
  onNext: () => void = () => undefined;
  onLevels: () => void = () => undefined;
  onHowTo: () => void = () => undefined;
  onMotion: () => void = () => undefined;

  constructor(root: HTMLElement) {
    this.root = root;
    this.view = el('div', '', root);
    this.view.id = 'view';
    this.fadeEl = el('div', 'fade', this.view);
    this.hud = el('div', '', this.view);
    this.hud.id = 'hud';
    this.hud.style.display = 'none';

    this.left = el('div', 'cluster', this.hud);
    const hr = el('div', 'row', this.left);
    for (let i = 0; i < 3; i++) this.hearts.push(picture('heart_full', 'heart', hr));
    this.armour = el('div', 'armour', hr);
    this.armourFill = el('i', '', this.armour);
    const wr = el('div', 'row', this.left);
    this.weapon = picture('icon_carbine', 'weapon', wr);
    this.rounds = el('span', 'num n', wr);
    const gr = el('div', 'row', this.left);
    picture('icon_grenade', 'gren', gr);
    this.grenN = el('span', 'num n', gr);

    this.right = el('div', 'cluster', this.hud);
    this.right.style.alignItems = 'flex-end';
    this.score = el('div', 'num score', this.right);
    this.combo = el('div', 'row combo', this.right);
    picture(uiUrl('icon_chain') ? 'icon_chain' : 'icon_combo', '', this.combo);
    this.comboN = el('span', 'num n', this.combo);

    this.bossBar = el('div', 'bossbar', this.hud);
    this.bossFill = el('i', '', this.bossBar);
    this.callout = picture('icon_mg', 'callout', this.hud);
    this.goArrow = picture('go_arrow', 'go', this.hud);

    this.pauseBtn = iconButton('btn_pause', 'small pausebtn', this.view, 'pause');
    this.pauseBtn.style.display = 'none';
    this.pauseBtn.addEventListener('click', () => this.onPause());
    this.pauseBtn.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.legend = new Legend(root, 'play');

    this.title = el('div', 'screen', root);
    this.title.id = 'title';
    el('div', 'shade', this.title);
    this.titleName = el('h1', 'name stencil', this.title);
    this.titleName.textContent = 'Rustwake';
    this.playBtn = iconButton('btn_play', 'play', this.title, 'play');
    this.playBtn.setAttribute('aria-label', 'Play');
    const playLabel = el('span', 'label', this.playBtn);
    el('span', '', playLabel).textContent = 'Play';
    this.titleKey = el('span', 'glyph', playLabel);
    this.titleKey.setAttribute('aria-hidden', 'true');
    this.playBtn.addEventListener('click', () => this.onPlay());
    this.howBtn = el('button', 'pill how', this.title);
    this.howBtn.type = 'button';
    this.howBtn.textContent = 'How to play';
    this.howBtn.addEventListener('click', () => {
      this.onTap();
      this.onHowTo();
    });
    this.titleSound = iconButton('btn_sound_on', 'small', this.title, 'restart');
    this.titleSound.setAttribute('aria-label', 'Sound');
    this.titleSound.addEventListener('click', () => {
      this.onTap();
      this.onSound();
    });

    this.pause = el('div', 'screen', root);
    this.pause.id = 'pause';
    this.resumeBtn = iconButton('btn_play', 'big', this.pause, 'play');
    this.resumeBtn.setAttribute('aria-label', 'Resume');
    this.resumeBtn.addEventListener('click', () => this.onResume());
    el('span', 'word', this.resumeBtn).textContent = 'Resume';
    this.restartBtn = iconButton('btn_restart', 'small', this.pause, 'restart');
    this.restartBtn.setAttribute('aria-label', 'Start the level again');
    this.restartBtn.addEventListener('click', () => this.onRestart());
    el('span', 'word', this.restartBtn).textContent = 'Restart';
    this.soundBtn = iconButton('btn_sound_on', 'small', this.pause, 'restart');
    this.soundBtn.setAttribute('aria-label', 'Sound');
    this.soundWord = el('span', 'word', this.soundBtn);
    this.soundWord.textContent = 'Sound on';
    this.soundBtn.addEventListener('click', () => {
      this.onSound();
      this.onTap();
    });
    this.autoBtn = iconButton('btn_autofire_on', 'small', this.pause, 'restart');
    this.autoBtn.setAttribute('aria-label', 'Auto-fire');
    this.autoBtn.addEventListener('click', () => {
      this.onAuto();
      this.onTap();
    });
    this.autoWord = el('span', 'word', this.autoBtn);
    this.autoWord.textContent = 'Auto-fire off';
    this.pauseLevelsBtn = iconButton('btn_levels', 'small', this.pause, 'cards');
    this.pauseLevelsBtn.setAttribute('aria-label', 'Levels');
    this.pauseLevelsBtn.addEventListener('click', () => this.onLevels());
    el('span', 'word', this.pauseLevelsBtn).textContent = 'Levels';
    this.pauseLegend = new Legend(this.pause, 'large');
    this.pauseHow = el('button', 'pill how', this.pause);
    this.pauseHow.type = 'button';
    this.pauseHow.textContent = 'How to play';
    this.pauseHow.addEventListener('click', () => {
      this.onTap();
      this.onHowTo();
    });
    this.motionBtn = el('button', 'pill switch', this.pause);
    this.motionBtn.type = 'button';
    this.motionBtn.setAttribute('role', 'switch');
    this.motionBtn.setAttribute('aria-checked', 'false');
    el('span', 'knob', this.motionBtn);
    el('span', '', this.motionBtn).textContent = 'Reduce motion';
    this.motionBtn.addEventListener('click', () => {
      this.onTap();
      this.onMotion();
    });

    this.howto = new HowTo(root);

    this.strip = new LevelStrip(root);

    this.results = el('div', 'screen', root);
    this.results.id = 'results';
    const panel = el('div', 'panel', this.results);
    const md = el('div', 'medals', panel);
    for (let i = 0; i < 3; i++) this.medals.push(picture('medal', '', md));
    this.resScore = el('div', 'num score', panel);
    const st = el('div', 'stats', panel);
    for (const icon of ['icon_time', 'icon_captive', 'icon_hits', 'icon_combo']) {
      const row = el('div', 'stat', st);
      picture(icon, '', row);
      const n = el('span', 'num n', row);
      this.stats.push({ row, n });
    }
    const act = el('div', 'actions', panel);
    this.resLevelsBtn = iconButton('btn_levels', 'small', act, 'cards');
    this.resLevelsBtn.addEventListener('click', () => this.onLevels());
    this.againBtn = iconButton('btn_restart', 'again', act, 'restart');
    this.againBtn.addEventListener('click', () => this.onRestart());
    this.nextBtn = iconButton('btn_play', 'next', act, 'play');
    this.nextBtn.addEventListener('click', () => this.onNext());

    this.loading = el('div', 'screen on', root);
    this.loading.id = 'loading';
    const bar = el('div', 'bar', this.loading);
    this.loadFill = el('i', '', bar);
  }

  setScreen(s: Screen): void {
    this.screen = s;
    if (s === 'levels') this.strip.show();
    this.title.classList.toggle('on', s === 'title');
    this.strip.root.classList.toggle('on', s === 'levels');
    this.pause.classList.toggle('on', s === 'pause');
    this.howto.root.classList.toggle('on', s === 'howto');
    if (s === 'howto') this.howto.show();
    else this.howto.hide();
    this.results.classList.toggle('on', s === 'results');
    this.hud.style.display = s === 'play' || s === 'pause' ? 'block' : 'none';
    this.pauseBtn.style.display = s === 'play' ? 'block' : 'none';
    if (s !== 'results') for (const t of this.resultTimers) clearTimeout(t);
    if (this.L) this.layout(this.L);
  }

  progress(f: number): void {
    this.loadFill.style.transform = `scaleX(${Math.max(0, Math.min(1, f))})`;
  }

  doneLoading(): void {
    this.loading.classList.add('done');
    clearTimeout(this.loadTimer);
    this.loadTimer = window.setTimeout(() => (this.loading.style.display = 'none'), 450);
  }

  showLoading(): void {
    clearTimeout(this.loadTimer);
    this.loading.style.display = '';
    this.loading.classList.remove('done');
    this.loadFill.style.transition = 'none';
    this.progress(0);
    void this.loadFill.offsetWidth;
    this.loadFill.style.transition = '';
  }

  setToggles(sound: boolean, auto: boolean): void {
    setButtonPicture(this.soundBtn, sound ? 'btn_sound_on' : 'btn_sound_off');
    setButtonPicture(this.titleSound, sound ? 'btn_sound_on' : 'btn_sound_off');
    setButtonPicture(this.autoBtn, auto ? 'btn_autofire_on' : 'btn_autofire_off');
    for (const b of [this.soundBtn, this.titleSound]) b.setAttribute('aria-pressed', String(sound));
    this.autoBtn.setAttribute('aria-pressed', String(auto));
    this.soundWord.textContent = sound ? 'Sound on' : 'Sound off';
    this.autoWord.textContent = auto ? 'Auto-fire on' : 'Auto-fire off';
    this.autoOn = auto;
    this.fillPauseLegend();
  }

  setDevice(d: Device): void {
    this.device = d;
    this.strip.setDevice(d);
    const k = this.titleKey;
    k.textContent = '';
    k.style.display = d === 'touch' ? 'none' : '';
    if (d === 'keyboard') el('span', 'kc wide', k).textContent = 'Enter';
    else if (d === 'gamepad') el('span', 'pb', k).textContent = 'A';
    this.fillPauseLegend();
  }

  pauseControls(mode: RideMode): void {
    this.rideMode = mode;
    this.fillPauseLegend();
  }

  private fillPauseLegend(): void {
    const lg = this.pauseLegend;
    lg.show(this.device !== 'touch');
    lg.set(this.device, this.autoOn, this.rideMode);
    if (this.L && this.screen === 'pause') this.layoutPause(this.L);
  }

  playLegend(on: boolean, device: Device, auto: boolean, mode: RideMode, dt: number): void {
    const lg = this.legend;
    lg.show(on);
    if (!on) return;
    const before = lg.root.offsetHeight;
    lg.set(device, auto, mode);
    lg.update(dt);
    if (lg.root.offsetHeight !== before && this.L) this.placeLegend(this.L);
  }

  private placeLegend(L: UILayout): void {
    const lg = this.legend;
    const h = lg.root.offsetHeight || 44;
    const matte = L.H - (L.viewY + L.viewH);
    this.legendIn = matte < h + 16;
    lg.root.classList.toggle('inview', this.legendIn);
    if (this.legendIn) lg.place(L.viewX + L.viewW / 2, L.viewY + L.viewH - 10 - h / 2, L.viewW - L.safe.l - L.safe.r - 24);
    else lg.place(L.W / 2, L.viewY + L.viewH + Math.min(matte / 2, h / 2 + 18), L.W - 32);
  }

  setMotion(reduced: boolean): void {
    this.motionBtn.setAttribute('aria-checked', String(reduced));
    this.motionBtn.classList.toggle('checked', reduced);
    this.howto.setReduce(reduced);
  }

  menu(): HTMLButtonElement[] {
    if (this.screen === 'title') return [this.playBtn, this.howBtn, this.titleSound];
    if (this.screen === 'pause') return [this.resumeBtn, this.pauseLevelsBtn, this.restartBtn, this.soundBtn, this.autoBtn, this.pauseHow, this.motionBtn];
    if (this.screen === 'howto') return [this.howto.closeBtn];
    return [];
  }

  step(dx: number): void {
    const list = this.menu();
    if (!list.length) return;
    const i = list.indexOf(document.activeElement as HTMLButtonElement);
    const n = i < 0 ? 0 : (i + dx + list.length) % list.length;
    const b = list[n];
    b.focus({ preventScroll: true });
    b.classList.add('kbd');
    b.addEventListener('blur', () => b.classList.remove('kbd'), { once: true });
  }

  focused(): HTMLButtonElement | null {
    const a = document.activeElement as HTMLButtonElement | null;
    return a && this.menu().includes(a) ? a : null;
  }

  hudBoxes(): { x0: number; y0: number; x1: number; y1: number }[] {
    const o = this.view.getBoundingClientRect();
    const out = [];
    for (const e of [this.left, this.right, this.pauseBtn, this.bossBar, this.goArrow]) {
      if (e.offsetParent === null || ((e === this.bossBar || e === this.goArrow) && !e.classList.contains('on'))) continue;
      const r = e.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) continue;
      out.push({ x0: r.left - o.left - 4, y0: r.top - o.top - 4, x1: r.right - o.left + 4, y1: r.bottom - o.top + 4 });
    }
    const lb = this.legendIn ? this.legend.box() : null;
    if (lb) out.push({ x0: lb.x0 - o.left - 4, y0: lb.y0 - o.top - 4, x1: lb.x1 - o.left + 4, y1: lb.y1 - o.top + 4 });
    return out;
  }

  focusFirst(): void {
    const list = this.menu();
    if (list.length) list[0].focus({ preventScroll: true });
  }

  layout(L: UILayout): void {
    this.L = L;
    this.root.style.setProperty('--ui', String(L.ui));
    const v = this.view;
    v.style.left = `${L.viewX}px`;
    v.style.top = `${L.viewY}px`;
    v.style.width = `${L.viewW}px`;
    v.style.height = `${L.viewH}px`;
    const sf = L.safe;
    const topIn = L.portrait ? 8 : Math.max(8, sf.t + 4);
    const pad = 12 * Math.min(1.4, L.ui);
    const pauseS = 52 * L.ui;
    this.left.style.left = `${sf.l + pad}px`;
    this.left.style.top = `${topIn}px`;
    this.right.style.right = `${sf.r + pad + pauseS + pad * 0.6}px`;
    this.right.style.top = `${topIn}px`;
    const pb = this.pauseBtn;
    pb.style.width = pb.style.height = `${pauseS}px`;
    pb.style.left = `${L.viewW - sf.r - pad - pauseS / 2}px`;
    pb.style.top = `${topIn + pauseS / 2}px`;
    const rowL = sf.l + pad + 122 * L.ui + 8;
    const rowR = L.viewW - (sf.r + pad + pauseS + pad * 0.6) - 132 * L.ui - 8;
    let bw = Math.min(L.viewW * 0.36, 380 * L.ui);
    let bTop = topIn + 10 * L.ui;
    if ((L.viewW - bw) / 2 < rowL || (L.viewW + bw) / 2 > rowR) {
      bw = Math.min(L.viewW * 0.44, 380 * L.ui);
      bTop = topIn + 80 * L.ui;
    }
    this.bossBar.style.width = `${bw}px`;
    this.bossBar.style.left = `${(L.viewW - bw) / 2}px`;
    this.bossBar.style.top = `${bTop}px`;
    const laneTop = L.groundY - 2.6 * L.ppu;
    const hudBottom = topIn + 100 * L.ui;
    const gw = 84 * L.ui;
    const gh = gw * 0.85;
    this.goArrow.style.width = `${gw}px`;
    this.goArrow.style.left = `${L.viewW - sf.r - pad - gw - 8}px`;
    this.goArrow.style.top = `${Math.max(topIn + pauseS + 8, Math.min(laneTop - gh - 4, (hudBottom + laneTop) / 2 - gh / 2))}px`;

    this.layoutTitle(L, pad);
    this.layoutPause(L);
    this.placeLegend(L);
    this.strip.layout(L);
    this.howto.layout(L);
  }

  private layoutPause(L: UILayout): void {
    const sf = L.safe;
    const k = Math.min(1.25, L.ui);
    const big = 104 * L.ui;
    const small = 60 * L.ui;
    const word = 17 * k * 1.1 + 6;
    const pillH = 48 * Math.min(1.35, L.ui);
    const g = 20 * k;
    const lg = this.pauseLegend;
    const on = this.device !== 'touch';
    const maxW = Math.min(L.W - sf.l - sf.r - 32, 1100);
    lg.root.style.width = '';
    lg.root.classList.remove('wrap');
    let lh = 0;
    if (on) {
      const nat = lg.root.offsetWidth;
      if (nat > maxW) {
        lg.root.classList.add('wrap');
        lg.root.style.width = `${Math.min(maxW, Math.ceil(nat / 2) + 72)}px`;
      }
      lh = lg.root.offsetHeight;
    }
    const total = big + word + g + small + word + g + (on ? lh + g : 0) + pillH;
    const top = Math.max(sf.t + 10, (L.H - sf.b - sf.t - total) / 2 + sf.t);
    const cy = top + big / 2;
    this.resumeBtn.style.left = `${L.W / 2}px`;
    this.resumeBtn.style.top = `${cy}px`;
    const gap = Math.min(Math.max(84 * L.ui, 104 * k), (L.W - sf.l - sf.r - 100) / 3);
    const row = cy + big / 2 + word + g + small / 2;
    [this.pauseLevelsBtn, this.restartBtn, this.soundBtn, this.autoBtn].forEach((b, i) => {
      b.style.left = `${L.W / 2 + (i - 1.5) * gap}px`;
      b.style.top = `${row}px`;
    });
    let y = row + small / 2 + word + g;
    if (on) {
      lg.place(L.W / 2, y + lh / 2, 1e6);
      y += lh + g;
    }
    const pr = Math.min(L.H - sf.b - pillH / 2 - 8, y + pillH / 2);
    const pw = this.pauseHow.offsetWidth || 150;
    const mw = this.motionBtn.offsetWidth || 190;
    const g2 = 14;
    const x0 = L.W / 2 - (pw + g2 + mw) / 2;
    this.pauseHow.style.left = `${x0 + pw / 2}px`;
    this.motionBtn.style.left = `${x0 + pw + g2 + mw / 2}px`;
    for (const b of [this.pauseHow, this.motionBtn]) b.style.top = `${pr}px`;
  }

  private layoutTitle(L: UILayout, pad: number): void {
    const sf = L.safe;
    const tallUrl = uiUrl('title_tall');
    const useTall = L.portrait && !!tallUrl;
    const art = useTall ? tallUrl : uiUrl('title_wide');
    this.title.style.backgroundImage = art ? `url("${art}")` : '';
    const A = useTall ? TITLE_ART.tall : TITLE_ART.wide;
    const k = Math.max(L.W / A.w, L.H / A.h);
    const ox = (L.W - A.w * k) / 2;
    const oy = (L.H - A.h * k) / 2;
    const her = { x0: ox + A.her[0] * k, y0: oy + A.her[1] * k, x1: ox + A.her[2] * k, y1: oy + A.her[3] * k };
    const ui = Math.min(1.35, L.ui);
    const ss = 60 * L.ui;
    const ts = this.titleSound;
    ts.style.left = `${L.W - sf.r - pad - ss / 2}px`;
    ts.style.top = `${sf.t + pad + ss / 2}px`;
    const top = sf.t + 10;
    const bottom = L.H - sf.b - 10;
    const pillH = 48 * ui;
    const labelH = 28 * ui;
    const name = this.titleName;
    const fit = (fs: number, maxW: number): number => {
      name.style.fontSize = `${fs}px`;
      const w = name.offsetWidth;
      return w > maxW && w > 0 ? Math.floor((fs * maxW) / w) : fs;
    };
    let cx: number;
    let nameTop: number;
    let fs: number;
    let P: number;
    let playY: number;
    let howY: number;
    if (!useTall) {
      const colL = Math.max(her.x1 + 20, sf.l + 16);
      const colR = L.W - sf.r - 16;
      cx = (colL + colR) / 2;
      const colW = colR - colL;
      fs = fit(Math.max(38, Math.min(L.H * 0.17, colW * 0.2, 124)), Math.min(colW, L.W - 2 * (ss + pad + 8)));
      name.style.fontSize = `${fs}px`;
      const nameH = fs * 1.05;
      P = Math.max(76, Math.min(L.H * 0.27, 150));
      const total = nameH + P + labelH + pillH;
      const free = bottom - top - total;
      const g = Math.max(6, Math.min(free / 5, 40 * ui));
      const rest = Math.max(0, free - 2 * g);
      nameTop = top + rest * 0.42;
      playY = nameTop + nameH + g + P / 2;
      howY = playY + P / 2 + labelH + g * 0.8 + pillH / 2;
    } else {
      cx = L.W / 2;
      fs = fit(Math.max(40, Math.min(L.W * 0.2, 104)), L.W - 2 * (ss + pad + 6));
      name.style.fontSize = `${fs}px`;
      nameTop = Math.max(top + ss * 0.15, top + (her.y0 - top) * 0.08);
      const below = bottom - (her.y1 + 8);
      const above = her.y0 - 10 - (nameTop + fs * 1.1);
      const stack = (p: number): number => p + labelH + 12 + pillH;
      const useBelow = below >= stack(84) || below >= above;
      const band = useBelow ? below : above;
      P = Math.max(70, Math.min(130 * ui, band - (labelH + 12 + pillH + 8)));
      const start = useBelow ? her.y1 + 8 + Math.max(0, (band - stack(P)) * 0.4) : nameTop + fs * 1.1 + 10 + Math.max(0, (band - stack(P)) * 0.5);
      playY = start + P / 2;
      howY = playY + P / 2 + labelH + 12 + pillH / 2;
    }
    name.style.left = `${cx}px`;
    name.style.top = `${nameTop}px`;
    const play = this.playBtn;
    play.style.width = play.style.height = `${P}px`;
    play.style.left = `${cx}px`;
    play.style.top = `${playY}px`;
    play.style.setProperty('--label', `${Math.round(20 * ui)}px`);
    this.howBtn.style.left = `${cx}px`;
    this.howBtn.style.top = `${howY}px`;
  }

  update(w: World, dt: number): void {
    const h = w.hero;
    const ride = (h as { ride?: number }).ride ?? 0;
    const veh = ride > 0 ? ((w as { vehicles?: { id: number; armour: number; armourMax: number }[] }).vehicles ?? []).find((v) => v.id === ride) : undefined;
    const ak = veh && veh.armourMax > 0 ? Math.max(0, Math.min(1, veh.armour / veh.armourMax)) : -1;
    if (ak !== this.armourK) {
      this.armour.classList.toggle('on', ak >= 0);
      if (ak >= 0) {
        this.armourFill.style.transform = `scaleX(${ak})`;
        this.armour.classList.toggle('low', ak <= 0.3);
      }
      this.armourK = ak;
    }
    const L = this.last;
    if (h.hp !== L.hp) {
      for (let i = 0; i < 3; i++) {
        const full = i < h.hp;
        setPicture(this.hearts[i], full ? 'heart_full' : 'heart_empty');
        if (!full && i < L.hp) {
          this.hearts[i].classList.remove('lost');
          void this.hearts[i].offsetWidth;
          this.hearts[i].classList.add('lost');
        }
        if (!(this.hearts[i] instanceof HTMLImageElement)) this.hearts[i].style.opacity = full ? '1' : '0.3';
      }
      L.hp = h.hp;
    }
    if (h.ammo !== L.ammo) {
      const icon = WEAPON_ICON[h.ammo];
      const has = !!icon && !!uiUrl(icon);
      this.weapon.style.visibility = has ? '' : 'hidden';
      if (has) setPicture(this.weapon, icon);
      L.ammo = h.ammo;
    }
    if (h.rounds !== L.rounds) {
      this.rounds.textContent = h.rounds >= 0 ? String(h.rounds) : '';
      L.rounds = h.rounds;
    }
    if (h.grenades !== L.gren) {
      this.grenN.textContent = String(h.grenades);
      L.gren = h.grenades;
    }
    if (w.score !== L.score) {
      this.score.textContent = String(w.score);
      L.score = w.score;
    }
    const chain = (w as { chain?: { n: number } }).chain;
    const n = chain ? chain.n : w.combo;
    const c = n >= 2 ? n : 0;
    if (c !== L.combo) {
      this.combo.classList.toggle('on', c > 0);
      if (c > 0) {
        this.comboN.textContent = String(c);
        if (!chain) this.punch('bump');
      }
      L.combo = c;
    }
    const bossOn = w.meter.on;
    if (bossOn !== L.bossOn) {
      this.bossBar.classList.toggle('on', bossOn);
      L.bossOn = bossOn;
    }
    const hp = w.meter.frac;
    if (bossOn && Math.abs(hp - L.boss) > 0.002) {
      this.bossFill.style.transform = `scaleX(${hp})`;
      L.boss = hp;
    }
    if (this.goT > 0) {
      this.goT -= dt;
      if (this.goT <= 0 || h.x > this.goX + 2) {
        this.goT = 0;
        this.goArrow.classList.remove('on');
      }
    }
  }

  chainStep(n: number): void {
    if (n < 2) return;
    this.comboN.textContent = String(n);
    this.combo.classList.add('on');
    this.punch('punch');
  }

  chainEnd(): void {
    this.combo.classList.remove('on', 'punch', 'bump');
  }

  private punch(cls: string): void {
    this.combo.classList.remove('bump', 'punch');
    void this.combo.offsetWidth;
    this.combo.classList.add(cls);
  }

  resetHud(): void {
    this.last = { hp: -1, ammo: '', rounds: -2, gren: -1, score: -1, combo: -1, boss: -1, bossOn: false };
    this.go(false);
    this.fade(false);
    this.stopCallout();
    this.bossBar.classList.remove('on');
  }

  private calloutAnims: Animation[] = [];

  private stopCallout(): void {
    for (const a of this.calloutAnims) a.cancel();
    this.calloutAnims = [];
    this.callout.style.opacity = '0';
  }

  showCallout(ammo: string): void {
    const icon = WEAPON_ICON[ammo] ?? 'icon_carbine';
    if (!uiUrl(icon)) return;
    this.stopCallout();
    setPicture(this.callout, icon);
    const slot = this.weapon.getBoundingClientRect();
    const hud = this.hud.getBoundingClientRect();
    const ui = this.L?.ui ?? 1;
    const sh = slot.height || 30 * ui;
    const sw = slot.width || sh * 1.7;
    const sx = slot.left - hud.left;
    const sy = slot.top - hud.top;
    const c = this.callout;
    c.style.left = `${sx}px`;
    c.style.top = `${sy}px`;
    c.style.width = `${sw}px`;
    c.style.height = `${sh}px`;
    c.style.opacity = '';
    const K = 2;
    const dx = sw + 8 * ui;
    const dy = -sh * (K - 1) * 0.5;
    const at = (x: number, y: number, k: number, r = 0): string => `translate(${x}px, ${y}px) scale(${k}) rotate(${r}deg)`;
    const hold = 0.35;
    const fly = 0.6;
    const total = 0.12 + hold + fly;
    const o = (t: number): number => t / total;
    this.calloutAnims.push(
      c.animate(
        [
          { transform: at(dx, dy + sh * 0.3, K * 0.55, -8), opacity: 0, offset: 0 },
          { transform: at(dx, dy, K * 1.08, 3), opacity: 1, offset: o(0.09) },
          { transform: at(dx, dy, K, 0), opacity: 1, offset: o(0.12) },
          { transform: at(dx, dy, K, 0), opacity: 1, offset: o(0.12 + hold), easing: 'cubic-bezier(0.5, 0, 0.75, 0.4)' },
          { transform: at(0, 0, 1, 0), opacity: 1, offset: o(total - 0.04) },
          { transform: at(0, 0, 1, 0), opacity: 0, offset: 1 },
        ],
        { duration: total * 1000, fill: 'forwards' },
      ),
    );
    this.calloutAnims.push(
      this.weapon.animate(
        [
          { opacity: 0, offset: 0 },
          { opacity: 0, offset: o(total - 0.06) },
          { opacity: 1, offset: o(total - 0.04) },
          { opacity: 1, offset: 1 },
        ],
        { duration: total * 1000 },
      ),
      this.weapon.animate(
        [
          { transform: 'scale(1)' },
          { transform: 'scale(1.3)', offset: 0.35 },
          { transform: 'scale(1)' },
        ],
        { duration: 280, delay: (total - 0.04) * 1000, easing: 'ease-out' },
      ),
    );
  }

  go(on: boolean, x = 1e9): void {
    this.goArrow.classList.toggle('on', on);
    this.goT = on ? 6 : 0;
    this.goX = x;
  }

  fade(on: boolean): void {
    this.fadeEl.classList.toggle('on', on);
  }

  showResults(w: World, next = false): void {
    this.nextBtn.style.display = next ? '' : 'none';
    const t = Math.round(w.elapsed);
    const vals = [`${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`, String(w.captivesFreed), String(w.hitsTaken), String(w.bestCombo)];
    this.stats.forEach((s, i) => {
      s.n.textContent = vals[i];
      s.row.classList.remove('on');
    });
    const medals = w.medals();
    for (const m of this.medals) m.classList.remove('won');
    this.resScore.textContent = '0';
    this.setScreen('results');
    for (const id of this.resultTimers) clearTimeout(id);
    this.resultTimers = [];
    this.stats.forEach((s, i) => this.resultTimers.push(window.setTimeout(() => s.row.classList.add('on'), 250 + i * 220)));
    const target = w.score;
    const t0 = performance.now() + 300;
    const tick = (): void => {
      if (this.screen !== 'results') return;
      const k = Math.min(1, Math.max(0, (performance.now() - t0) / 900));
      this.resScore.textContent = String(Math.round(target * k * (2 - k)));
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    for (let i = 0; i < medals; i++) this.resultTimers.push(window.setTimeout(() => this.medals[i].classList.add('won'), 1300 + i * 350));
  }
}
