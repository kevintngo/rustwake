import { Texture } from 'pixi.js';

function canvas(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void): Texture {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d')!;
  draw(g);
  return Texture.from(c);
}

export function gradient(stops: [number, string][], h = 256): Texture {
  return canvas(4, h, (g) => {
    const r = g.createLinearGradient(0, 0, 0, h);
    for (const [o, c] of stops) r.addColorStop(o, c);
    g.fillStyle = r;
    g.fillRect(0, 0, 4, h);
  });
}

export interface Tex {
  white: Texture;
  dot: Texture;
  puff: Texture;
  streak: Texture;
  spark: Texture;
  orb: Texture;
  ring: Texture;
  disc: Texture;
  shadow: Texture;
  haze: Texture;
  fade: Texture;
  shaft: Texture;
  star: Texture;
  canopy: Texture;
  skyGrad: Texture;
  seaGrad: Texture;
  bulb: Texture;
}

export function makeTextures(): Tex {
  const white = canvas(8, 8, (g) => {
    g.fillStyle = '#fff';
    g.fillRect(0, 0, 8, 8);
  });
  const dot = canvas(64, 64, (g) => {
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,1)');
    r.addColorStop(0.35, 'rgba(255,255,255,0.6)');
    r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, 64, 64);
  });
  const puff = canvas(64, 64, (g) => {
    g.fillStyle = '#fff';
    const blobs = [
      [32, 34, 18],
      [20, 38, 12],
      [44, 38, 13],
      [28, 24, 12],
      [40, 26, 11],
    ];
    for (const [x, y, r] of blobs) {
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }
    g.globalCompositeOperation = 'destination-in';
    const r = g.createRadialGradient(32, 32, 10, 32, 32, 32);
    r.addColorStop(0, 'rgba(0,0,0,1)');
    r.addColorStop(0.8, 'rgba(0,0,0,0.85)');
    r.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, 64, 64);
  });
  const streak = canvas(64, 8, (g) => {
    const r = g.createLinearGradient(0, 0, 64, 0);
    r.addColorStop(0, 'rgba(255,255,255,0)');
    r.addColorStop(0.7, 'rgba(255,255,255,0.9)');
    r.addColorStop(1, 'rgba(255,255,255,1)');
    g.fillStyle = r;
    g.beginPath();
    g.moveTo(0, 4);
    g.lineTo(60, 1);
    g.arc(60, 4, 3, -Math.PI / 2, Math.PI / 2);
    g.lineTo(0, 4);
    g.fill();
  });
  const spark = canvas(32, 6, (g) => {
    const r = g.createLinearGradient(0, 0, 32, 0);
    r.addColorStop(0, 'rgba(255,255,255,0)');
    r.addColorStop(1, 'rgba(255,255,255,1)');
    g.fillStyle = r;
    g.fillRect(0, 1, 32, 4);
  });
  const orb = canvas(64, 64, (g) => {
    g.fillStyle = '#2a1030';
    g.beginPath();
    g.arc(32, 32, 31, 0, Math.PI * 2);
    g.fill();
    const r = g.createRadialGradient(28, 28, 2, 32, 32, 27);
    r.addColorStop(0, '#ffffff');
    r.addColorStop(0.3, '#fff2ea');
    r.addColorStop(0.55, '#ff6f8a');
    r.addColorStop(1, '#e8344f');
    g.fillStyle = r;
    g.beginPath();
    g.arc(32, 32, 26, 0, Math.PI * 2);
    g.fill();
  });
  const ring = canvas(128, 128, (g) => {
    g.strokeStyle = '#fff';
    g.lineWidth = 9;
    g.beginPath();
    g.arc(64, 64, 58, 0, Math.PI * 2);
    g.stroke();
    g.setLineDash([16, 12]);
    g.lineWidth = 5;
    g.beginPath();
    g.arc(64, 64, 42, 0, Math.PI * 2);
    g.stroke();
  });
  const disc = canvas(64, 64, (g) => {
    g.fillStyle = '#fff';
    g.beginPath();
    g.arc(32, 32, 31, 0, Math.PI * 2);
    g.fill();
  });
  const shadow = canvas(64, 32, (g) => {
    const r = g.createRadialGradient(32, 16, 0, 32, 16, 32);
    r.addColorStop(0, 'rgba(255,255,255,0.95)');
    r.addColorStop(0.55, 'rgba(255,255,255,0.6)');
    r.addColorStop(1, 'rgba(255,255,255,0)');
    g.setTransform(1, 0, 0, 0.5, 0, 8);
    g.fillStyle = r;
    g.fillRect(0, -16, 64, 64);
  });
  const haze = canvas(4, 128, (g) => {
    const r = g.createLinearGradient(0, 128, 0, 0);
    r.addColorStop(0, 'rgba(255,255,255,1)');
    r.addColorStop(0.35, 'rgba(255,255,255,0.55)');
    r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, 4, 128);
  });
  const fade = canvas(4, 64, (g) => {
    const r = g.createLinearGradient(0, 0, 0, 64);
    r.addColorStop(0, 'rgba(255,255,255,0)');
    r.addColorStop(1, 'rgba(255,255,255,1)');
    g.fillStyle = r;
    g.fillRect(0, 0, 4, 64);
  });
  const shaft = canvas(64, 256, (g) => {
    const r = g.createLinearGradient(0, 0, 64, 0);
    r.addColorStop(0, 'rgba(255,255,255,0)');
    r.addColorStop(0.5, 'rgba(255,255,255,1)');
    r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, 64, 256);
    g.globalCompositeOperation = 'destination-in';
    const v = g.createLinearGradient(0, 0, 0, 256);
    v.addColorStop(0, 'rgba(0,0,0,0)');
    v.addColorStop(0.3, 'rgba(0,0,0,1)');
    v.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = v;
    g.fillRect(0, 0, 64, 256);
  });
  const star = canvas(32, 32, (g) => {
    g.fillStyle = '#fff';
    g.beginPath();
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
      const r = i % 2 === 0 ? 15 : 5;
      g.lineTo(16 + Math.cos(a) * r, 16 + Math.sin(a) * r);
    }
    g.closePath();
    g.fill();
  });
  const canopy = canvas(128, 72, (g) => {
    g.fillStyle = '#c8452e';
    g.strokeStyle = '#3a1a24';
    g.lineWidth = 4;
    g.beginPath();
    g.ellipse(64, 60, 60, 54, 0, Math.PI, 0);
    g.closePath();
    g.fill();
    g.fillStyle = '#efe0c8';
    for (let i = 0; i < 3; i++) {
      g.beginPath();
      g.moveTo(64, 8);
      g.lineTo(26 + i * 38, 60);
      g.lineTo(40 + i * 38, 60);
      g.closePath();
      g.fill();
    }
    g.beginPath();
    g.ellipse(64, 60, 60, 54, 0, Math.PI, 0);
    g.stroke();
  });
  const skyGrad = canvas(4, 256, (g) => {
    const r = g.createLinearGradient(0, 0, 0, 256);
    r.addColorStop(0, '#6b5a9c');
    r.addColorStop(0.35, '#d9748a');
    r.addColorStop(0.7, '#f6a883');
    r.addColorStop(1, '#ffd8a0');
    g.fillStyle = r;
    g.fillRect(0, 0, 4, 256);
  });
  const seaGrad = canvas(4, 64, (g) => {
    const r = g.createLinearGradient(0, 0, 0, 64);
    r.addColorStop(0, '#f2a48a');
    r.addColorStop(0.2, '#c7838f');
    r.addColorStop(1, '#5c6f8e');
    g.fillStyle = r;
    g.fillRect(0, 0, 4, 64);
  });
  const bulb = canvas(32, 48, (g) => {
    g.fillStyle = '#3a2a30';
    g.fillRect(14, 0, 4, 18);
    g.fillStyle = '#fff';
    g.beginPath();
    g.arc(16, 30, 11, 0, Math.PI * 2);
    g.fill();
  });
  return { white, dot, puff, streak, spark, orb, ring, disc, shadow, haze, fade, shaft, star, canopy, skyGrad, seaGrad, bulb };
}
