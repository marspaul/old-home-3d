// 車頭：黃色車機、鋁把手、握把、煞車、鈴鐺、灰色塑膠籃。形狀照實車照片做，不放商標。
import {
  BoxGeometry, BufferGeometry, CanvasTexture, CylinderGeometry, ExtrudeGeometry, Float32BufferAttribute, Group, LatheGeometry, Mesh, MeshStandardMaterial, Shape, ShapeGeometry,
  SphereGeometry, SRGBColorSpace, TorusGeometry, Vector2, Vector3,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const V = (x, y, z) => new Vector3(x, y, z);
const UP = V(0, 1, 0);
const { sin, cos, PI, hypot } = Math;

/** 把一群不會各自動的零件依材質併起來，一種材質只畫一次 */
export function bake(group) {
  group.updateMatrixWorld(true); const inv = group.matrixWorld.clone().invert(); const by = new Map(); const gone = [];
  const walk = (o) => { if (o !== group && o.userData.keep) return; if (o.isMesh) { const g = (o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone()).applyMatrix4(inv.clone().multiply(o.matrixWorld)); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k); by.set(o.material, [...(by.get(o.material) ?? []), g]); gone.push(o); } o.children.forEach(walk); };
  walk(group); gone.forEach((o) => o.removeFromParent());
  for (const [m, l] of by) group.add(new Mesh(mergeGeometries(l), m));
  return group;
}

/** 圓角多邊形 */
export function rounded(pts, r) {
  const s = new Shape(); const n = pts.length;
  pts.forEach((p, i) => { const a = pts[(i + n - 1) % n]; const b = pts[(i + 1) % n]; const q = (t) => { const d = hypot(t[0] - p[0], t[1] - p[1]); const k = Math.min(r[i] ?? r, d / 2) / d; return [p[0] + (t[0] - p[0]) * k, p[1] + (t[1] - p[1]) * k]; }; const [u, v] = [q(a), q(b)]; if (i) s.lineTo(...u); else s.moveTo(...u); s.quadraticCurveTo(p[0], p[1], ...v); });
  s.closePath(); return s;
}
/** 沿 a→b 的車床件，profile = [[離 a 多遠, 半徑], …] */
function turned(a, b, profile, m, seg = 28) { const o = new Mesh(new LatheGeometry(profile.map(([y, r]) => new Vector2(r, y)), seg), m); o.position.copy(a); o.quaternion.setFromUnitVectors(UP, b.clone().sub(a).normalize()); return o; }

/** 籃子的一圈橫條：圓角矩形的帶子 */
function band(w, d, r, y, h, t) {
  const loop = []; const c = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
  c.forEach(([x, z], i) => { for (let k = 0; k <= 7; k++) { const a = i * PI / 2 + k / 7 * PI / 2; loop.push([x * (w / 2 - r) + cos(a) * r, z * (d / 2 - r) + sin(a) * r, cos(a), sin(a)]); } });
  const p = []; const n = []; const idx = []; const N = loop.length;
  const face = (f) => { const o = p.length / 3; loop.forEach((q) => { for (const e of [0, 1]) { const [pos, nor] = f(q, e); p.push(...pos); n.push(...nor); } }); for (let i = 0; i < N; i++) { const [a, b] = [o + i * 2, o + ((i + 1) % N) * 2]; idx.push(a, a + 1, b, b, a + 1, b + 1); } };
  face(([x, z, u, v], e) => [[x, y + (e ? h : 0), z], [u, 0, v]]); face(([x, z, u, v], e) => [[x - u * t, y + (e ? 0 : h), z - v * t], [-u, 0, -v]]);
  face(([x, z, u, v], e) => [[x - (e ? u * t : 0), y + h, z - (e ? v * t : 0)], [0, 1, 0]]); face(([x, z, u, v], e) => [[x - (e ? 0 : u * t), y, z - (e ? 0 : v * t)], [0, -1, 0]]);
  const g = new BufferGeometry(); g.setAttribute('position', new Float32BufferAttribute(p, 3)); g.setAttribute('normal', new Float32BufferAttribute(n, 3)); g.setAttribute('uv', new Float32BufferAttribute(new Float32Array(p.length / 3 * 2), 2)); g.setIndex(idx); return g;
}
function basket(m, small) {
  const g = new Group(); const H = 0.215; const size = (k) => [0.29 + 0.09 * k, 0.2 + 0.075 * k]; const add = (geo) => g.add(new Mesh(geo, m)); const n = small ? 7 : 9;
  for (let i = 0; i < n; i++) { const k = 0.08 + i / n * 0.86; add(band(...size(k), 0.055, H * k, 0.0125, 0.0035)); }
  add(band(...size(1).map((v) => v + 0.014), 0.062, H - 0.012, 0.02, 0.012)); add(band(...size(0.04), 0.055, 0, 0.022, 0.005));
  // 直的肋條：貼在橫條內側
  const rib = (x, z, u, v) => { const [a, b] = [size(0), size(1)]; const lo = V(x * a[0] / 2 - u * 0.005, 0.004, z * a[1] / 2 - v * 0.005); const hi = V(x * b[0] / 2 - u * 0.005, H, z * b[1] / 2 - v * 0.005); const o = new Mesh(new BoxGeometry(u ? 0.004 : 0.009, lo.distanceTo(hi), u ? 0.009 : 0.004), m); o.position.copy(lo).add(hi).multiplyScalar(0.5); o.quaternion.setFromUnitVectors(UP, hi.sub(lo).normalize()); g.add(o); };
  for (const s of [-1, 1]) { for (const x of [-0.62, -0.21, 0.21, 0.62]) rib(x, s, 0, s); for (const z of [-0.42, 0, 0.42]) rib(s, z, s, 0); }
  const [w, d] = size(0); for (let i = 0; i < 9; i++) { const o = new Mesh(new BoxGeometry(0.014, 0.005, d - 0.03), m); o.position.set((i - 4) * (w - 0.04) / 9, 0.004, 0); g.add(o); }
  for (const z of [-0.06, 0, 0.06]) { const o = new Mesh(new BoxGeometry(w - 0.03, 0.005, 0.014), m); o.position.set(0, 0.002, z); g.add(o); }
  return g;
}

const FACE = [512, 420]; // 車機面板貼圖
function panel_texture() {
  const c = document.createElement('canvas'); [c.width, c.height] = FACE; const g = c.getContext('2d');
  const rr = (x, y, w, h, r, f) => { g.fillStyle = f; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
  g.fillStyle = '#f0a00c'; g.fillRect(0, 0, ...FACE);
  // 太陽能板
  rr(98, 34, 316, 112, 10, '#14171b'); const s = g.createLinearGradient(100, 36, 412, 146); s.addColorStop(0, '#2f3d50'); s.addColorStop(0.5, '#4c5d74'); s.addColorStop(1, '#27323f'); g.fillStyle = s; g.fillRect(106, 42, 300, 96);
  g.strokeStyle = 'rgba(190,205,220,.38)'; g.lineWidth = 1.5; for (let i = 1; i < 10; i++) { g.beginPath(); g.moveTo(106 + i * 30, 42); g.lineTo(106 + i * 30, 138); g.stroke(); } g.lineWidth = 3; for (const y of [74, 106]) { g.beginPath(); g.moveTo(106, y); g.lineTo(406, y); g.stroke(); }
  // 黑色操作面
  g.fillStyle = '#131416'; g.beginPath(); g.moveTo(92, 172); g.quadraticCurveTo(92, 162, 104, 162); g.lineTo(408, 162); g.quadraticCurveTo(420, 162, 420, 172); g.lineTo(404, 340); g.quadraticCurveTo(396, 398, 330, 398); g.lineTo(182, 398); g.quadraticCurveTo(116, 398, 108, 340); g.closePath(); g.fill();
  rr(146, 262, 220, 46, 12, '#7d838a'); g.fillStyle = '#16181a'; g.font = '700 25px "PingFang TC","Noto Sans TC",sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('感應區', 224, 286);
  g.strokeStyle = '#16181a'; g.lineWidth = 4; g.lineCap = 'round'; for (const r of [7, 14, 21]) { g.beginPath(); g.arc(300, 286, r, -0.9, 0.9); g.stroke(); }
  for (const [x, col, t] of [[190, '#e2492b', '還車'], [322, '#1fa04b', '借車']]) {
    g.fillStyle = '#050506'; g.beginPath(); g.arc(x, 345, 29, 0, 7); g.fill(); const q = g.createRadialGradient(x - 7, 337, 3, x, 345, 26); q.addColorStop(0, '#fff8'); q.addColorStop(0.35, col); q.addColorStop(1, col); g.fillStyle = col; g.beginPath(); g.arc(x, 345, 25, 0, 7); g.fill(); g.fillStyle = q; g.fill();
    g.strokeStyle = '#fff'; g.lineWidth = 3.5; g.beginPath(); g.arc(x, 346, 10, -1.0, 4.15); g.stroke(); g.beginPath(); g.moveTo(x, 333); g.lineTo(x, 345); g.stroke(); g.fillStyle = '#cfd3d6'; g.font = '600 15px "PingFang TC","Noto Sans TC",sans-serif'; g.fillText(t, x, 384);
  }
  // 用久了的細刮痕
  for (let i = 0; i < 70; i++) { const [x, y] = [(i * 173.3) % 512, (i * 97.7) % 420]; g.strokeStyle = `rgba(255,255,255,${0.03 + (i % 5) * 0.012})`; g.lineWidth = 0.8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + ((i * 37) % 40) - 20, y + ((i * 53) % 26) - 13); g.stroke(); }
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8; return t;
}

export function build_cockpit({ steer, L, M, tube, ball, box, lit, small }) {
  const flat = new Group(); steer.add(flat); const add = (...o) => flat.add(...o);
  // 立管、束環、把手
  add(turned(L(0, 0.735, -0.405), L(0, 1.05, -0.325), [[0, 0], [0, 0.031], [0.012, 0.031], [0.014, 0.027], [0.02, 0.027], [0.022, 0.03], [0.034, 0.03], [0.038, 0.0215], [0.25, 0.0215], [0.252, 0.026], [0.3, 0.026], [0.303, 0.022], [0.32, 0]], M.metal));
  add(tube([L(-0.31, 1.069, -0.133), L(-0.2, 1.085, -0.21), L(-0.115, 1.076, -0.3), L(-0.05, 1.07, -0.325), L(0.05, 1.07, -0.325), L(0.115, 1.076, -0.3), L(0.2, 1.085, -0.21), L(0.31, 1.069, -0.133)], 0.0128, M.metal, small ? 40 : 72, 16));
  for (const s of [-1, 1]) {
    const a = L(s * 0.206, 1.0843, -0.2045); const b = L(s * 0.308, 1.0692, -0.1345); const len = a.distanceTo(b); const dir = b.clone().sub(a).normalize();
    // 握把：一圈一圈的膠紋，兩頭有凸緣
    const p = [[0, 0.0128], [0, 0.0225], [0.005, 0.0235], [0.009, 0.0222], [0.011, 0.0175]]; const n = small ? 9 : 17; for (let i = 0; i < n; i++) { const y = 0.013 + i / n * (len - 0.026); const h = (len - 0.026) / n; p.push([y, 0.0169], [y + h * 0.25, 0.0184], [y + h * 0.7, 0.0184], [y + h * 0.95, 0.0169]); } p.push([len - 0.01, 0.0178], [len - 0.008, 0.0215], [len - 0.002, 0.0212], [len, 0.018], [len, 0]);
    add(turned(a, b, p, M.black));
    // 煞車座、拉桿、調整螺絲
    const inn = (d) => a.clone().addScaledVector(dir, -d);
    add(turned(inn(0.031), inn(0.013), [[0, 0.0128], [0, 0.0185], [0.002, 0.0195], [0.016, 0.0195], [0.018, 0.0185], [0.018, 0.0128]], M.black));
    const seat = inn(0.022).add(V(0, -0.008, -0.022)); const hold = new Mesh(new ExtrudeGeometry(rounded([[-0.016, -0.011], [0.018, -0.009], [0.014, 0.01], [-0.013, 0.011]], 0.005), { depth: 0.026, bevelEnabled: true, bevelSize: 0.003, bevelThickness: 0.003, bevelSegments: 3 }), M.black); hold.position.copy(seat).add(V(0, 0, -0.004)); hold.rotation.set(-0.1, s * 0.55, 0); add(hold);
    const pin = new Mesh(new CylinderGeometry(0.0042, 0.0042, 0.027, 12), M.metal); pin.position.copy(seat).add(V(s * 0.006, 0, -0.002)); add(pin);
    const blade = tube([seat.clone().add(V(s * 0.004, 0, -0.004)), L(s * 0.218, 1.066, -0.247), L(s * 0.258, 1.055, -0.222), L(s * 0.297, 1.045, -0.192), L(s * 0.318, 1.045, -0.182)], 0.0058, M.black, 26, 12); add(blade, ball(0.0082, M.black, L(s * 0.319, 1.045, -0.1815)));
    const from = L(s * 0.166, 1.079, -0.262); add(turned(L(s * 0.178, 1.078, -0.249), from, [[0, 0], [0, 0.0055], [0.004, 0.0055], [0.005, 0.0072], [0.011, 0.0072], [0.012, 0.0045], [0.02, 0.0042], [0.022, 0]], M.metal, 14));
    add(tube([from, L(s * 0.128, 1.105, -0.352), L(s * 0.05, 1.128, -0.425), L(-s * 0.02, 1.075, -0.448), L(-s * 0.032, 0.93, -0.43), L(-s * 0.02, 0.76, -0.43)], 0.0036, M.cable, 40, 8));
  }
  // 右手變速轉把：刻度環
  { const [a, b] = [L(0.156, 1.0835, -0.2505), L(0.1805, 1.0855, -0.227)]; const len = a.distanceTo(b); add(turned(a, b, [[0, 0.0128], [0, 0.021], [0.003, 0.0225], [len * 0.45, 0.0225], [len * 0.5, 0.0205], [len, 0.0205], [len, 0.0128]], M.black)); add(turned(a.clone().lerp(b, 0.18), b, [[0, 0.0228], [0.0045, 0.0228]], M.yellow)); }
  // 左手鈴鐺：底座、鈴蓋、撥片
  { const at = L(-0.158, 1.103, -0.252); add(turned(at.clone().add(V(0, -0.02, 0)), at.clone().add(V(0, 0.03, 0)), [[0, 0.009], [0.008, 0.009], [0.01, 0.019], [0.015, 0.0205], [0.016, 0]], M.black)); add(turned(at.clone().add(V(0, -0.004, 0)), at.clone().add(V(0, 0.03, 0)), [[0, 0.0262], [0.001, 0.0272], [0.003, 0.0266], [0.006, 0.0255], [0.011, 0.0226], [0.0155, 0.0172], [0.0185, 0.0105], [0.0195, 0.0052], [0.0212, 0.005], [0.0225, 0.0032], [0.0228, 0]], M.metal, 36)); const o = new Mesh(new BoxGeometry(0.007, 0.004, 0.024), M.black); o.position.copy(at).add(V(0.004, -0.004, 0.034)); add(o); add(ball(0.0052, M.black, at.clone().add(V(0.004, -0.004, 0.047)))); }

  // 車機
  const dash = new Group(); dash.position.copy(L(0, 1.088, -0.33)); dash.rotation.x = -0.86; flat.add(dash);
  const [W, H] = [0.2, 0.164]; const outline = [[-W / 2, H / 2], [W / 2, H / 2], [W * 0.475, -H * 0.12], [W * 0.27, -H / 2], [-W * 0.27, -H / 2], [-W * 0.475, -H * 0.12]]; const bend = [0.02, 0.02, 0.05, 0.05, 0.05, 0.05];
  const shell = new Mesh(new ExtrudeGeometry(rounded(outline, bend), { depth: 0.026, bevelEnabled: true, bevelSize: 0.007, bevelThickness: 0.009, bevelSegments: small ? 3 : 6, curveSegments: 10 }), M.yellow); shell.position.z = -0.01; dash.add(shell);
  const under = new Mesh(new ExtrudeGeometry(rounded(outline.map(([x, y]) => [x * 0.8, y * 0.8]), bend), { depth: 0.022, bevelEnabled: false, curveSegments: 6 }), M.black); under.position.z = -0.038; dash.add(under);
  const face_geo = new ShapeGeometry(rounded(outline.map(([x, y]) => [x * 0.985, y * 0.985]), bend), 12); { const q = face_geo.attributes; for (let i = 0; i < q.position.count; i++) q.uv.setXY(i, q.position.getX(i) / W + 0.5, q.position.getY(i) / H + 0.5); }
  const face_mat = lit(new MeshStandardMaterial({ map: panel_texture(), roughness: 0.28 })); const face = new Mesh(face_geo, face_mat); face.position.z = 0.0254; dash.add(face);
  const c = document.createElement('canvas'); c.width = 256; c.height = 96; const tex = new CanvasTexture(c); tex.colorSpace = SRGBColorSpace; tex.anisotropy = 8;
  const px = (x, y) => [(x / FACE[0] - 0.5) * W, (0.5 - y / FACE[1]) * H]; const [x0, y0] = px(150, 176); const [x1, y1] = px(362, 254);
  const lcd_mat = new MeshStandardMaterial({ map: tex, emissiveMap: tex, emissive: '#ffffff', emissiveIntensity: 0.25, roughness: 0.18 }); const lcd = new Mesh(new BoxGeometry(x1 - x0, y0 - y1, 0.0016), lcd_mat); lcd.position.set((x0 + x1) / 2, (y0 + y1) / 2, 0.0258); dash.add(lcd);
  for (const x of [-1, 1]) for (const [y, k] of [[0.42, 0.44]]) { const o = new Mesh(new CylinderGeometry(0.0034, 0.0034, 0.002, 12), M.metal); o.rotation.x = PI / 2; o.position.set(x * W * k, y * H, 0.026); dash.add(o); }

  // 籃子和支架
  const b = basket(M.basket, small); b.position.copy(L(0, 0.775, -0.6)); b.rotation.x = 0.03; flat.add(b);
  add(tube([L(0, 0.79, -0.4), L(0, 0.785, -0.46), L(0, 0.77, -0.52), L(0, 0.77, -0.66)], 0.009, M.metal, 14, 10)); for (const s of [-1, 1]) add(tube([L(s * 0.07, 0.77, -0.63), L(s * 0.075, 0.6, -0.6), L(s * 0.062, 0.345, -0.563)], 0.0042, M.metal, 14, 8));
  // 頭燈：圓筒燈殼、鏡片、燈圈
  { const [a, z] = [L(0, 0.715, -0.585), L(0, 0.705, -0.69)]; add(turned(a, z, [[0, 0], [0.002, 0.018], [0.02, 0.03], [0.07, 0.036], [0.092, 0.037], [0.094, 0.034], [0.09, 0.031]], M.metal, 26)); const g = turned(a, z, [[0.09, 0.031], [0.094, 0.02], [0.096, 0]], M.lamp, 26); add(g); add(tube([L(0, 0.72, -0.43), L(0, 0.735, -0.52), L(0, 0.72, -0.59)], 0.007, M.black, 8, 8)); }
  bake(flat);

  const g = c.getContext('2d'); let shown = '';
  function paint(kmh, night) {
    const text = String(Math.round(kmh)); if (text + night === shown) return; shown = text + night; lcd_mat.emissiveIntensity = night ? 0.75 : 0.12;
    g.fillStyle = night ? '#9fc8a4' : '#a9b5a2'; g.fillRect(0, 0, 256, 96); g.fillStyle = 'rgba(20,30,22,.07)'; g.textAlign = 'right'; g.textBaseline = 'middle'; g.font = '700 86px "Helvetica Neue",Arial,sans-serif'; g.fillText('88', 124, 52);
    g.fillStyle = '#18211a'; g.fillText(text, 124, 52); g.textAlign = 'left'; g.font = '600 27px "Helvetica Neue",Arial,sans-serif'; g.fillText('km/h', 140, 70);
    g.strokeStyle = g.fillStyle; g.lineWidth = 3; g.strokeRect(142, 18, 46, 22); g.fillRect(188, 24, 5, 10); for (let i = 0; i < 3; i++) g.fillRect(147 + i * 13, 23, 10, 12); tex.needsUpdate = true;
  }
  return { paint };
}

/** 弧面擋泥板 */
export function fender(R, from, to, half, m, seg = 36) {
  const p = []; const n = []; const idx = []; const K = 8;
  for (let i = 0; i <= seg; i++) for (let j = 0; j <= K; j++) { const a = from + (to - from) * i / seg; const b = (j / K - 0.5) * 2.5; const r = R + half * 0.62 * (cos(b) - 1); const x = sin(b) / sin(1.25) * half; p.push(x, sin(a) * r, -cos(a) * r); n.push(sin(b), sin(a) * cos(b), -cos(a) * cos(b)); if (i < seg && j < K) { const q = i * (K + 1) + j; idx.push(q, q + K + 1, q + 1, q + 1, q + K + 1, q + K + 2); } }
  const g = new BufferGeometry(); g.setAttribute('position', new Float32BufferAttribute(p, 3)); g.setAttribute('normal', new Float32BufferAttribute(n, 3)); g.setAttribute('uv', new Float32BufferAttribute(new Float32Array(p.length / 3 * 2), 2)); g.setIndex(idx); return new Mesh(g, m);
}

/** 坐墊：前窄後寬 */
export function saddle(m) {
  const g = new SphereGeometry(1, 32, 20); const q = g.attributes.position;
  for (let i = 0; i < q.count; i++) { const [x, y, z] = [q.getX(i), q.getY(i), q.getZ(i)]; const t = (z + 1) / 2; const w = 0.026 + 0.068 * Math.min(1, Math.max(0, (t - 0.32) / 0.4)) ** 1.4; q.setXYZ(i, x * w * (1.15 - 0.15 * y), y * (y > 0 ? 0.026 + 0.012 * t : 0.042) - (1 - Math.abs(x)) * 0.004 * (y > 0 ? 1 : 0), z * 0.135); }
  g.computeVertexNormals(); return new Mesh(g, m);
}
export const ring = (R, r, m, k = 14, n = 56) => new Mesh(new TorusGeometry(R, r, k, n), m);
