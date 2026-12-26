// 店面和住家的室內圖集：上半是店面（後牆 12 種＋前景 12 種），下半是住家（後牆 12 種＋窗簾 12 種）。全部用程式畫的。
import { CanvasTexture, LinearFilter, LinearMipmapLinearFilter, SRGBColorSpace } from 'three';

let seed = 11; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const range = (a, b) => a + rnd() * (b - a); const pick = (a) => a[Math.floor(rnd() * a.length)];
const GOODS = ['#c8372d', '#e0a326', '#2f7d4f', '#2b5d9b', '#e9e2cf', '#d46a2a', '#8c5a3a', '#7fb4c9', '#f0d25a', '#b9446b', '#4a4a4a', '#9bbf5a'];

function shelves(g, x, y, w, h, rows) {
  g.fillStyle = pick(['#d9d4c7', '#8d7a63', '#b8bcbd']); g.fillRect(x, y, w, h);
  for (let r = 0; r < rows; r++) {
    const top = y + h * r / rows; const sh = h / rows; g.fillStyle = 'rgba(25,20,16,.55)'; g.fillRect(x + 2, top + 2, w - 4, sh - 4);
    for (let px = x + 3; px < x + w - 4;) { const c = pick(GOODS); const pw = range(4, 11); const n = 1 + Math.floor(rnd() * 5); const ph = sh * range(0.45, 0.85); for (let i = 0; i < n && px + pw < x + w - 2; i++) { g.fillStyle = c; g.fillRect(px, top + sh - 3 - ph, pw - 1, ph); g.fillStyle = 'rgba(255,255,255,.35)'; g.fillRect(px + 1, top + sh - 3 - ph * 0.7, pw - 3, ph * 0.22); px += pw; } px += 1.5; }
  }
}
function fridge(g, x, y, w, h) { g.fillStyle = '#d7dfe2'; g.fillRect(x, y, w, h); const l = g.createLinearGradient(0, y, 0, y + h); l.addColorStop(0, '#f4fbff'); l.addColorStop(1, '#a9c0c9'); g.fillStyle = l; g.fillRect(x + 4, y + 10, w - 8, h - 18); for (let r = 0; r < 5; r++) for (let px = x + 6; px < x + w - 10; px += 7) { g.fillStyle = pick(GOODS); g.fillRect(px, y + 14 + r * (h - 24) / 5, 5, (h - 24) / 5 - 5); } }
function shop_back(g, W, H, n) {
  g.fillStyle = pick(['#d8d2c2', '#cfd8d6', '#dcc9a6', '#c9cdd2']); g.fillRect(0, 0, W, H);
  if (n % 3 === 0) { for (let i = 0; i < 3; i++) shelves(g, 8 + i * (W - 16) / 3, H * 0.2, (W - 28) / 3, H * 0.75, 6); }
  else if (n % 3 === 1) { fridge(g, W * 0.06, H * 0.22, W * 0.2, H * 0.74); shelves(g, W * 0.3, H * 0.28, W * 0.38, H * 0.45, 4); g.fillStyle = '#6b4a33'; g.fillRect(W * 0.3, H * 0.74, W * 0.62, H * 0.24); g.fillStyle = '#c62f25'; g.fillRect(W * 0.72, H * 0.24, W * 0.2, H * 0.26); g.fillStyle = '#ffe9b0'; for (let i = 0; i < 5; i++) g.fillRect(W * 0.74, H * (0.27 + i * 0.043), W * range(0.08, 0.16), H * 0.014); }
  else { g.fillStyle = '#5c4636'; g.fillRect(W * 0.62, H * 0.24, W * 0.2, H * 0.74); g.fillStyle = '#e8e4da'; for (let i = 0; i < 3; i++) g.fillRect(W * (0.08 + i * 0.17), H * 0.22, W * 0.14, H * 0.24); for (let i = 0; i < 3; i++) { g.fillStyle = pick(GOODS); g.fillRect(W * (0.095 + i * 0.17), H * 0.24, W * 0.11, H * 0.2); } g.fillStyle = '#9b8a72'; g.fillRect(0, H * 0.62, W * 0.58, H * 0.36); }
}
function shop_front(g, W, H, n) {
  if (n % 3 === 0) { shelves(g, W * 0.12, H * 0.56, W * 0.26, H * 0.43, 3); shelves(g, W * 0.6, H * 0.5, W * 0.3, H * 0.49, 4); }
  else if (n % 3 === 1) { g.fillStyle = pick(['#7a5236', '#d9d3c5', '#8f1f1c']); g.fillRect(W * 0.38, H * 0.64, W * 0.52, H * 0.36); g.fillStyle = '#efe9da'; g.fillRect(W * 0.36, H * 0.62, W * 0.56, H * 0.03); for (let i = 0; i < 7; i++) { g.fillStyle = pick(GOODS); g.fillRect(W * (0.42 + i * 0.065), H * 0.55, W * 0.04, H * 0.07); } }
  else for (let i = 0; i < 3; i++) { const x = W * (0.12 + i * 0.29); g.fillStyle = '#e5ded0'; g.fillRect(x, H * 0.72, W * 0.2, H * 0.025); g.fillStyle = '#4c4a47'; g.fillRect(x + W * 0.095, H * 0.74, W * 0.014, H * 0.25); g.fillStyle = pick(['#b5342b', '#2f6aa8', '#3b3b3b']); g.fillRect(x - W * 0.035, H * 0.82, W * 0.05, H * 0.17); g.fillRect(x + W * 0.185, H * 0.82, W * 0.05, H * 0.17); }
}
function home_back(g, W, H) {
  g.fillStyle = pick(['#d9cfb8', '#c7cfcc', '#d6bfa3', '#cfcac0', '#b9c4b4']); g.fillRect(0, 0, W, H);
  g.fillStyle = pick(['#6d4a30', '#8c6a48', '#e0dbd0']); g.fillRect(W * range(0.05, 0.5), H * 0.3, W * 0.3, H * 0.7);
  g.fillStyle = pick(GOODS); g.fillRect(W * range(0.5, 0.65), H * 0.32, W * 0.2, H * 0.16); g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(0, H * 0.93, W, H * 0.07);
}
function curtain(g, W, H, n) {
  if (n % 4 === 3) return; const c = pick(['#d8cfbd', '#b9a68a', '#8fa3ad', '#c7a19a', '#dfe0db', '#a9b59b']); const open = [0.36, 0.12, 0.24][n % 4];
  for (const s of [0, 1]) { const x0 = s ? 0.5 + open : 0.24; const x1 = s ? 0.76 : 0.5 - open; if (x1 - x0 < 0.02) continue; g.fillStyle = c; g.fillRect(x0 * W, 0, (x1 - x0) * W, H); for (let x = x0 * W; x < x1 * W; x += 5) { g.fillStyle = `rgba(20,14,8,${range(0.05, 0.35)})`; g.fillRect(x, 0, 2.5, H); } }
}

export function room_texture(size) {
  const c = document.createElement('canvas'); c.width = size; c.height = size * 3 / 2; const g = c.getContext('2d'); const w = size / 4; const h = c.height / 12; const S = [256, 170];
  [shop_back, shop_front, home_back, curtain].forEach((draw, part) => {
    for (let n = 0; n < 12; n++) {
      // 圖集的列從下往上數
      const row = part * 3 + Math.floor(n / 4); g.save(); g.translate((n % 4) * w, c.height - (row + 1) * h); g.beginPath(); g.rect(0, 0, w, h); g.clip(); g.scale(w / S[0], h / S[1]); draw(g, S[0], S[1], n); g.restore();
    }
  });
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.anisotropy = 4; return t;
}
