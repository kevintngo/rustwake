import { findAsset } from '../view/assets';

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', parent?: HTMLElement): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (parent) parent.appendChild(e);
  return e;
}

export function uiUrl(name: string): string | null {
  return findAsset('ui/' + name, ['webp', 'png', 'jpg']);
}

export function picture(name: string, cls = '', parent?: HTMLElement, fallbackCls = ''): HTMLElement {
  const url = uiUrl(name);
  if (url) {
    const i = el('img', cls, parent);
    i.src = url;
    i.alt = '';
    i.draggable = false;
    return i;
  }
  const d = el('div', cls + ' ' + fallbackCls, parent);
  return d;
}

export function setPicture(img: HTMLElement, name: string): void {
  if (img instanceof HTMLImageElement) {
    const url = uiUrl(name);
    if (url && img.dataset.name !== name) {
      img.dataset.name = name;
      img.src = url;
    }
  }
}

export function iconButton(name: string, cls: string, parent: HTMLElement, glyph = ''): HTMLButtonElement {
  const b = el('button', 'btn ' + cls, parent);
  b.type = 'button';
  b.setAttribute('aria-label', '');
  const url = uiUrl(name);
  if (url) {
    const i = el('img', '', b);
    i.src = url;
    i.alt = '';
    i.draggable = false;
  } else {
    el('div', 'fallback', b);
    if (glyph) el('div', 'fallback-icon ' + glyph, b);
  }
  return b;
}

export function setButtonPicture(b: HTMLElement, name: string): void {
  const i = b.querySelector('img');
  if (i) setPicture(i, name);
  else b.style.opacity = name.endsWith('_off') ? '0.55' : '1';
}
