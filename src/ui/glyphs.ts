import type { CoachControl } from '../data/coach';
import type { Device } from '../input/input';
import { el, uiUrl } from './dom';

type KeyFamily = 'arrows' | 'wasd';

let family: KeyFamily = 'arrows';
const WASD = new Set(['KeyA', 'KeyD', 'KeyW', 'KeyS', 'KeyJ', 'KeyK', 'KeyL']);
const ARROWS = new Set(['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'KeyZ', 'KeyX', 'KeyC']);
const listeners = new Set<() => void>();

if (typeof window !== 'undefined') {
  window.addEventListener('keydown', (e) => {
    const f: KeyFamily | null = WASD.has(e.code) ? 'wasd' : ARROWS.has(e.code) ? 'arrows' : null;
    if (f && f !== family) {
      family = f;
      for (const l of listeners) l();
    }
  });
}

export function keyFamily(): KeyFamily {
  return family;
}

export function onFamily(f: () => void): void {
  listeners.add(f);
}

interface GlyphCtx {
  device: Device;
  riding: boolean;
}

const SVG = 'http://www.w3.org/2000/svg';

function arrow(dir: 'left' | 'right' | 'up' | 'down', parent: HTMLElement): void {
  const s = document.createElementNS(SVG, 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('aria-hidden', 'true');
  s.classList.add('arw');
  const rot = { right: 0, down: 90, left: 180, up: 270 }[dir];
  const p = document.createElementNS(SVG, 'path');
  p.setAttribute('d', 'M4 12h13M12 5l7 7-7 7');
  p.setAttribute('transform', `rotate(${rot} 12 12)`);
  s.appendChild(p);
  parent.appendChild(s);
}

function keycap(parent: HTMLElement, label: string | null, dir?: 'left' | 'right' | 'up' | 'down', wide = false): void {
  const k = el('span', 'kc' + (wide ? ' wide' : ''), parent);
  if (dir) arrow(dir, k);
  else k.textContent = label;
}

function padBtn(parent: HTMLElement, label: string): void {
  el('span', 'pb', parent).textContent = label;
}

function stick(parent: HTMLElement, dirs: ('left' | 'right' | 'up' | 'down')[], touch: boolean): void {
  const s = el('span', touch ? 'st touch' : 'st', parent);
  const base = touch ? uiUrl('stick_base') : null;
  if (base) {
    const i = el('img', '', s);
    i.src = base;
    i.alt = '';
  }
  const a = el('span', 'sa' + (dirs.length > 1 ? ' two' : ''), s);
  for (const d of dirs) arrow(d, a);
}

function touchBtn(parent: HTMLElement, name: string): void {
  const url = uiUrl(name);
  const b = el('span', 'tb', parent);
  if (url) {
    const i = el('img', '', b);
    i.src = url;
    i.alt = '';
  } else b.classList.add('fb');
}

const SPOKEN: Record<CoachControl, Record<Device, string>> = {
  jump: { keyboard: 'Space', gamepad: 'A button', touch: 'jump button' },
  boot: { keyboard: 'kick key', gamepad: 'B button', touch: 'kick button' },
  ram: { keyboard: 'kick key', gamepad: 'B button', touch: 'ram button' },
  down: { keyboard: 'down', gamepad: 'stick down', touch: 'stick down' },
  grenade: { keyboard: 'grenade key', gamepad: 'Y button', touch: 'grenade button' },
  fire: { keyboard: 'fire key', gamepad: 'X button', touch: 'fire button' },
  right: { keyboard: 'right', gamepad: 'stick right', touch: 'stick right' },
  left: { keyboard: 'left', gamepad: 'stick left', touch: 'stick left' },
  steer: { keyboard: 'left and right', gamepad: 'stick left and right', touch: 'stick left and right' },
  up: { keyboard: 'up', gamepad: 'stick up', touch: 'stick up' },
  stick: { keyboard: 'left and right', gamepad: 'stick', touch: 'stick' },
  pause: { keyboard: 'Escape', gamepad: 'Start button', touch: 'pause button' },
};

export function spoken(c: CoachControl, device: Device): string {
  return SPOKEN[c][device];
}

export function glyph(c: CoachControl, ctx: GlyphCtx, parent: HTMLElement): HTMLElement {
  const g = el('span', 'glyph', parent);
  g.setAttribute('aria-hidden', 'true');
  const w = family === 'wasd';
  if (ctx.device === 'keyboard') {
    switch (c) {
      case 'jump':
        keycap(g, 'Space', undefined, true);
        break;
      case 'boot':
      case 'ram':
        keycap(g, w ? 'K' : 'X');
        break;
      case 'grenade':
        keycap(g, w ? 'L' : 'C');
        break;
      case 'fire':
        keycap(g, w ? 'J' : 'Z');
        break;
      case 'down':
        if (w) keycap(g, 'S');
        else keycap(g, null, 'down');
        break;
      case 'up':
        if (w) keycap(g, 'W');
        else keycap(g, null, 'up');
        break;
      case 'right':
        if (w) keycap(g, 'D');
        else keycap(g, null, 'right');
        break;
      case 'left':
        if (w) keycap(g, 'A');
        else keycap(g, null, 'left');
        break;
      case 'steer':
      case 'stick':
        if (w) {
          keycap(g, 'A');
          keycap(g, 'D');
        } else {
          keycap(g, null, 'left');
          keycap(g, null, 'right');
        }
        break;
      case 'pause':
        keycap(g, 'Esc');
        break;
    }
    return g;
  }
  if (ctx.device === 'gamepad') {
    switch (c) {
      case 'jump':
        padBtn(g, 'A');
        break;
      case 'boot':
      case 'ram':
        padBtn(g, 'B');
        break;
      case 'grenade':
        padBtn(g, 'Y');
        break;
      case 'fire':
        padBtn(g, 'X');
        break;
      case 'down':
      case 'up':
      case 'right':
      case 'left':
        stick(g, [c], false);
        break;
      case 'steer':
      case 'stick':
        stick(g, ['left', 'right'], false);
        break;
      case 'pause':
        el('span', 'pb start', g).textContent = 'Start';
        break;
    }
    return g;
  }
  switch (c) {
    case 'jump':
      touchBtn(g, 'btn_jump');
      break;
    case 'boot':
      touchBtn(g, uiUrl('btn_boot') ? 'btn_boot' : 'btn_roll');
      break;
    case 'ram':
      touchBtn(g, ctx.riding && uiUrl('btn_ram') ? 'btn_ram' : uiUrl('btn_boot') ? 'btn_boot' : 'btn_roll');
      break;
    case 'grenade':
      touchBtn(g, 'btn_grenade');
      break;
    case 'fire':
      touchBtn(g, 'btn_fire');
      break;
    case 'down':
    case 'up':
    case 'right':
    case 'left':
      stick(g, [c], true);
      break;
    case 'steer':
    case 'stick':
      stick(g, ['left', 'right'], true);
      break;
    case 'pause':
      touchBtn(g, 'btn_pause');
      break;
  }
  return g;
}
