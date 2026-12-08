import { emptyInput, type InputFrame } from '../sim/types';

export type Device = 'touch' | 'keyboard' | 'gamepad';
export type Button = 'jump' | 'boot' | 'grenade' | 'fire';

const AUTO_KEY = 'rustwake.autofire';
const DEAD = 0.22;

const KEYS: Record<string, string> = {
  KeyA: 'left',
  ArrowLeft: 'left',
  KeyD: 'right',
  ArrowRight: 'right',
  KeyS: 'down',
  ArrowDown: 'down',
  KeyW: 'up',
  ArrowUp: 'up',
  Space: 'jump',
  KeyJ: 'fire',
  KeyZ: 'fire',
  KeyK: 'boot',
  KeyX: 'boot',
  ShiftLeft: 'boot',
  ShiftRight: 'boot',
  KeyL: 'grenade',
  KeyC: 'grenade',
  KeyP: 'pause',
  Escape: 'pause',
  Enter: 'confirm',
};

function btn(p: Gamepad, i: number): boolean {
  const b = p.buttons[i];
  return !!b && (b.pressed || b.value > 0.5);
}

export class Input {
  readonly frame: InputFrame = emptyInput();
  lastDevice: Device = 'keyboard';
  private autoChoice: boolean | null = null;
  enabled = false;

  private readonly held = new Set<string>();
  private upJump = false;
  private mouseFire = false;
  private lastTouch = -1e9;

  private jumpL = false;
  private bootL = false;
  private grenL = false;
  private fireL = false;
  private padFirePrev = false;

  private tStick = 0;
  private tDown = false;
  private readonly tHeld: Record<Button, boolean> = { jump: false, boot: false, grenade: false, fire: false };

  private padMx = 0;
  private padDown = false;
  private padUp = false;
  private padJump = false;
  private padFire = false;
  private readonly padPrev: boolean[] = [false, false, false, false, false, false];
  private readonly padNow: boolean[] = [false, false, false, false, false, false];
  private padNavPrev = 0;

  onPause: () => void = () => undefined;
  onConfirm: () => void = () => undefined;
  onNav: (dx: number) => void = () => undefined;
  onBack: () => void = () => undefined;
  onGesture: () => void = () => undefined;
  onDevice: (d: Device) => void = () => undefined;

  constructor(target: HTMLElement) {
    try {
      const v = localStorage.getItem(AUTO_KEY);
      this.autoChoice = v === 'on' ? true : v === 'off' ? false : null;
    } catch {
      this.autoChoice = null;
    }
    window.addEventListener('keydown', (e) => this.key(e, true));
    window.addEventListener('keyup', (e) => this.key(e, false));
    window.addEventListener('blur', () => this.releaseAll());
    if (typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches && !matchMedia('(any-pointer: fine)').matches) {
      this.lastDevice = 'touch';
    }
    target.addEventListener('mousedown', (e) => {
      if (e.button !== 0) return;
      if (performance.now() - this.lastTouch < 1000) return;
      this.setDevice('keyboard');
      this.onGesture();
      if (this.enabled) {
        this.mouseFire = true;
        this.fireL = true;
      }
    });
    window.addEventListener('mouseup', (e) => {
      if (e.button === 0) this.mouseFire = false;
    });
    window.addEventListener('touchstart', () => {
      this.lastTouch = performance.now();
      this.setDevice('touch');
      this.onGesture();
    }, { passive: true, capture: true });
  }

  get auto(): boolean {
    return this.autoChoice ?? this.lastDevice === 'touch';
  }

  setAuto(on: boolean): void {
    this.autoChoice = on;
    try {
      localStorage.setItem(AUTO_KEY, on ? 'on' : 'off');
    } catch {
    }
  }

  private setDevice(d: Device): void {
    if (this.lastDevice !== d) {
      this.lastDevice = d;
      this.onDevice(d);
    }
  }

  private key(e: KeyboardEvent, down: boolean): void {
    const a = KEYS[e.code];
    if (down) {
      this.setDevice('keyboard');
      this.onGesture();
    }
    if (!a) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    e.preventDefault();
    if (down) {
      if (e.repeat) return;
      if (a === 'pause') {
        this.onPause();
        return;
      }
      if (a === 'confirm') {
        this.onConfirm();
        return;
      }
      if (!this.enabled) {
        if (a === 'jump') this.onConfirm();
        else if (a === 'left' || a === 'right') this.onNav(a === 'left' ? -1 : 1);
        return;
      }
      this.held.add(a);
      if (a === 'jump') this.jumpL = true;
      else if (a === 'up') {
        if (this.fireHeld() && !this.auto) this.upJump = false;
        else {
          this.upJump = true;
          this.jumpL = true;
        }
      } else if (a === 'boot') this.bootL = true;
      else if (a === 'grenade') this.grenL = true;
      else if (a === 'fire') this.fireL = true;
    } else {
      this.held.delete(a);
      if (a === 'up') this.upJump = false;
    }
  }

  private fireHeld(): boolean {
    return this.held.has('fire') || this.mouseFire || this.tHeld.fire || this.padFire;
  }

  releaseAll(): void {
    this.held.clear();
    this.upJump = false;
    this.mouseFire = false;
    this.tStick = 0;
    this.tDown = false;
    this.tHeld.jump = this.tHeld.boot = this.tHeld.grenade = this.tHeld.fire = false;
    this.jumpL = this.bootL = this.grenL = this.fireL = false;
  }

  touchStick(mx: number, down: boolean): void {
    this.tStick = mx;
    this.tDown = down;
  }

  touchButton(b: Button, pressed: boolean): void {
    if (pressed && !this.tHeld[b]) {
      if (b === 'jump') this.jumpL = true;
      else if (b === 'boot') this.bootL = true;
      else if (b === 'grenade') this.grenL = true;
      else if (b === 'fire') this.fireL = true;
    }
    this.tHeld[b] = pressed;
  }

  pollPads(): void {
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    let any = false;
    this.padMx = 0;
    this.padDown = this.padUp = this.padJump = this.padFire = false;
    for (const p of pads) {
      if (!p || !p.connected) continue;
      const ax = p.axes[0] ?? 0;
      const ay = p.axes[1] ?? 0;
      let mx = Math.abs(ax) > DEAD ? ax : 0;
      if (btn(p, 14)) mx = -1;
      if (btn(p, 15)) mx = 1;
      this.padMx = mx;
      this.padDown = btn(p, 13) || ay > 0.6;
      this.padUp = btn(p, 12) || ay < -0.6;
      this.padJump = btn(p, 0);
      this.padFire = btn(p, 2) || btn(p, 7);
      if (this.padFire && !this.padFirePrev && this.enabled) this.fireL = true;
      const now = this.padNow;
      now[0] = btn(p, 0);
      now[1] = btn(p, 1);
      now[2] = btn(p, 3) || btn(p, 5);
      now[3] = btn(p, 9);
      now[4] = btn(p, 14);
      now[5] = btn(p, 15);
      for (let i = 0; i < 6; i++) {
        if (now[i] && !this.padPrev[i]) {
          any = true;
          if (i === 3) this.onPause();
          else if (!this.enabled) {
            if (i === 0) this.onConfirm();
            else if (i === 1) this.onBack();
            else if (i === 4 || i === 5) this.onNav(i === 4 ? -1 : 1);
          } else if (i === 0) this.jumpL = true;
          else if (i === 1) this.bootL = true;
          else if (i === 2) this.grenL = true;
        }
        this.padPrev[i] = now[i];
      }
      const sx = ax > 0.6 ? 1 : ax < -0.6 ? -1 : Math.abs(ax) < 0.3 ? 0 : this.padNavPrev;
      if (sx !== 0 && sx !== this.padNavPrev && !this.enabled) this.onNav(sx);
      this.padNavPrev = sx;
      if (mx !== 0 || this.padFire || this.padDown || this.padUp) any = true;
      break;
    }
    this.padFirePrev = this.padFire;
    if (any) {
      this.setDevice('gamepad');
      this.onGesture();
    }
  }

  build(): InputFrame {
    const f = this.frame;
    const kmx = (this.held.has('right') ? 1 : 0) - (this.held.has('left') ? 1 : 0);
    let mx = kmx + this.padMx + this.tStick;
    if (mx > 1) mx = 1;
    if (mx < -1) mx = -1;
    f.mx = this.enabled ? mx : 0;
    f.down = this.enabled && (this.held.has('down') || this.padDown || this.tDown);
    f.up = this.enabled && (this.held.has('up') || this.padUp);
    f.jump = this.enabled && (this.held.has('jump') || (this.held.has('up') && this.upJump) || this.padJump || this.tHeld.jump);
    f.jumpPressed = this.enabled && this.jumpL;
    f.rollPressed = this.enabled && this.bootL;
    f.grenadePressed = this.enabled && this.grenL;
    f.fire = this.enabled && (this.fireHeld() || this.fireL);
    f.auto = this.auto;
    return f;
  }

  carry(): void {
    const f = this.frame;
    this.jumpL ||= f.jumpPressed;
    this.bootL ||= f.rollPressed;
    this.grenL ||= f.grenadePressed;
  }

  consume(): void {
    this.jumpL = this.bootL = this.grenL = this.fireL = false;
    this.frame.jumpPressed = this.frame.rollPressed = this.frame.grenadePressed = false;
  }
}
