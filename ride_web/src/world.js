// 依騎士位置決定哪一塊用細版、中版，其他由最遠的整片補上；也負責查地面高度和會不會撞到。
import { DataTexture, DataUtils, DynamicDrawUsage, Group, HalfFloatType, InstancedMesh, LinearFilter, Matrix4, Mesh, RGBAFormat } from 'three';
import { parked_bike } from './bike.js';
import { load, load_index, mesh } from './data.js';
import { city_material, GLOW_CELL, GLOW_N, LAMPS, prepare, shared } from './material.js';
import { create_trees } from './trees.js';

export async function create_world({ small, progress }) {
  const w = await load_index();
  await prepare(w, small);
  const group = new Group();
  const near_mat = city_material(); const far_mat = city_material({ far: true });
  const T = w.tile; const N = w.nx * w.ny;
  const tiles = new Map(); // 塊號 → { 0: 細版, 1: 中版 }
  const reach = small ? [70, 230] : [120, 420];
  let done = 0;
  const far_files = ['far.bin', ...w.far.map((b) => `2_${b}.bin`)];
  const step = () => { done += 1; progress?.(done / (far_files.length + 13)); };
  await Promise.all(far_files.map(async (name) => {
    const f = await load(name);
    const [g] = mesh(f.buf, f.at, f.head);
    step();
    if (!g) return;
    const m = new Mesh(g, name === 'far.bin' ? near_mat : far_mat);
    m.matrixAutoUpdate = false; m.receiveShadow = false;
    group.add(m);
  }));
  const [tr, pf, mf] = await Promise.all(['trees.bin', 'puts.bin', 'models.bin'].map((n) => load(n)));
  step(); step(); step();

  // ---- 路燈、電線桿、停著的車、路人 ----
  const models = {};
  { let { at } = mf; for (const [n, h] of Object.entries(mf.head)) { const [g, to] = mesh(mf.buf, at, h); at = to; models[n] = g; } }
  const P = { n: pf.head.n, cut: pf.head.cut, kinds: pf.head.kinds };
  P.f = new Float32Array(pf.buf.slice(pf.at, pf.at + P.n * 28)); P.k = new Uint8Array(pf.buf, pf.at + P.n * 28, P.n);
  const far_of = (n) => (n.startsWith('car') ? [32, 170] : n.startsWith('scooter') ? [16, 85] : n.startsWith('person') ? [18, 110] : n === 'dock_bike' ? [26, 90] : n.startsWith('prop') ? [22, 75] : [40, 210]).map((d) => d * (small ? 0.62 : 1));
  const people = []; const sets = P.kinds.map((name) => {
    if (name.startsWith('person')) return null;
    const lim = far_of(name);
    const parked = name === 'dock_bike' ? parked_bike() : null;
    const pair = [models[name], models[`${name}~`]].map((g, i) => {
      const cap = i ? 700 : 90;
      const m = new InstancedMesh(parked && !i ? parked[0][0] : g, parked && !i ? parked[0][1] : near_mat, cap);
      m.instanceMatrix.setUsage(DynamicDrawUsage); m.count = 0; m.castShadow = i === 0; m.receiveShadow = true; m.frustumCulled = false;
      group.add(m);
      // 一台車有好幾種材質：共用同一份擺放位置
      if (parked && !i) m.userData.more = parked.slice(1).map(([geo, mat]) => { const o = new InstancedMesh(geo, mat, cap); o.instanceMatrix = m.instanceMatrix; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; group.add(o); return o; });
      return m;
    });
    return { name, lim, pair };
  });
  const mat4 = new Matrix4();
  const lamps = [];
  // 燈頭離桿多遠、多高、多亮。每盞：[x, 高, z, 亮度, 地面高]
  const LAMP = { lamp: [2.97, 8.1, 1], lamp_pole: [1.34, 6.25, 0.6], lamp_park: [0, 3.75, 0.22] };
  const lamp_heads = (w.lights ?? []).map((h) => [h[0], h[2], -h[1], 1, 0]); const lamp_id = new Map();
  for (let i = 0; i < P.n; i++) { const l = LAMP[sets[P.k[i]]?.name]; if (!l) continue; const a = P.f[i + 3 * P.n] * Math.PI / 180; const z = P.f[i + 2 * P.n]; lamp_id.set(i, lamp_heads.length); lamp_heads.push([P.f[i] + Math.cos(a) * l[0], z + l[1], -P.f[i + P.n] - Math.sin(a) * l[0], l[2], z]); }
  // 光斑圖：前兩格＝最近 8 盞以外的燈，後兩格＝全部的燈（給樹用）；各存 亮度、亮度×地面高
  const glow = new Uint16Array(GLOW_N * GLOW_N * 4); const sum = new Float32Array(GLOW_N * GLOW_N * 4); const tGlow = new DataTexture(glow, GLOW_N, GLOW_N, RGBAFormat, HalfFloatType); tGlow.minFilter = tGlow.magFilter = LinearFilter; shared.tGlow.value = tGlow;
  function paint_glow(x, y) {
    sum.fill(0); const [gx, gz] = [Math.round(x / GLOW_CELL) * GLOW_CELL, Math.round(-y / GLOW_CELL) * GLOW_CELL]; const half = GLOW_N / 2 * GLOW_CELL; const near = new Set(lamps.slice(0, LAMPS).map((l) => l[1])); const z0 = lamp_heads[lamps[0]?.[1]]?.[4] ?? 0; const R = 24;
    lamp_heads.forEach((h, id) => {
      const [u, v] = [h[0] - gx + half, h[2] - gz + half]; if (u < -R || v < -R || u > 2 * half + R || v > 2 * half + R) return; const g = h[4] - z0; const tall = h[1] - h[4];
      for (let j = Math.max(0, Math.floor((v - R) / GLOW_CELL)); j < Math.min(GLOW_N, (v + R) / GLOW_CELL); j++) for (let i = Math.max(0, Math.floor((u - R) / GLOW_CELL)); i < Math.min(GLOW_N, (u + R) / GLOW_CELL); i++) {
        const r2 = ((i + 0.5) * GLOW_CELL - u) ** 2 + ((j + 0.5) * GLOW_CELL - v) ** 2 + tall * tall; const c = tall / Math.sqrt(r2); const s = (a, b, t) => { const k = Math.min(1, Math.max(0, (t - a) / (b - a))); return k * k * (3 - 2 * k); }; const e = (0.18 + 0.82 * c) * s(-0.05, 0.4, c) * (1 - s(200, 600, r2)) * 82 / (14 + r2) * h[3]; if (e <= 0) continue;
        const o = (j * GLOW_N + i) * 4; if (!near.has(id)) { sum[o] += e; sum[o + 1] += e * g; } sum[o + 2] += e; sum[o + 3] += e * g;
      }
    });
    for (let i = 0; i < sum.length; i++) glow[i] = sum[i] ? DataUtils.toHalfFloat(sum[i]) : 0; tGlow.needsUpdate = true; shared.uGlowAt.value.set(gx, gz, z0);
  }
  function place(x, y) {
    for (const s of sets) if (s) for (const m of s.pair) m.count = 0;
    lamps.length = people.length = 0;
    const R = 215;
    each(x, y, R, (n) => {
      for (let i = P.cut[n]; i < P.cut[n + 1]; i++) {
        const [px, py] = [P.f[i], P.f[i + P.n]];
        const d = Math.hypot(px - x, py - y); const s = sets[P.k[i]];
        if (!s) { if (d < 130) people.push({ x: px, y: py, z: P.f[i + 2 * P.n], yaw: P.f[i + 3 * P.n] * Math.PI / 180, id: i }); continue; }
        if (d > s.lim[1]) continue;
        const m = s.pair[d < s.lim[0] ? 0 : 1];
        if (m.count >= m.instanceMatrix.count) continue;
        const a = P.f[i + 3 * P.n] * Math.PI / 180; const k = P.f[i + 4 * P.n];
        const [c, q] = [Math.cos(a) * k, Math.sin(a) * k];
        const [gx, gy] = [P.f[i + 5 * P.n], P.f[i + 6 * P.n]];   // 斜坡上的車跟著路面傾斜
        mat4.set(c, 0, q, px, gx * c + gy * q, k, gx * q - gy * c, P.f[i + 2 * P.n], -q, 0, c, -py, 0, 0, 0, 1);
        m.setMatrixAt(m.count++, mat4);
      }
    });
    for (const s of sets) if (s) for (const m of s.pair) { m.instanceMatrix.needsUpdate = true; m.visible = m.count > 0; for (const o of m.userData.more ?? []) { o.count = m.count; o.visible = m.visible; } }
    lamp_heads.forEach((h, id) => { const d = Math.hypot(h[0] - x, -h[2] - y); if (d < 90) lamps.push([d / Math.sqrt(h[3]), id]); }); lamps.sort((a, b) => a[0] - b[0]);
    paint_glow(x, y);
    shared.uLamps.value.forEach((v, i) => {
      const h = lamp_heads[lamps[i]?.[1]]; if (h) v.set(h[0], h[1], h[2], h[3]); else v.set(0, -999, 0, 0);
    });
  }

  const trees = create_trees(tr, w, small);
  group.add(trees.group);

  function each(x, y, r, fn) {
    const i0 = Math.max(0, Math.floor((x - r - w.x0) / T)); const i1 = Math.min(w.nx - 1, Math.floor((x + r - w.x0) / T));
    const j0 = Math.max(0, Math.floor((y - r - w.y0) / T)); const j1 = Math.min(w.ny - 1, Math.floor((y + r - w.y0) / T));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const dx = Math.max(w.x0 + i * T - x, 0, x - w.x0 - (i + 1) * T); const dy = Math.max(w.y0 + j * T - y, 0, y - w.y0 - (j + 1) * T);
      const d = Math.hypot(dx, dy);
      if (d <= r) fn(j * w.nx + i, d);
    }
  }

  // ---- 分塊載入 ----
  const queue = []; let busy = 0;
  function want(n, level, d) {
    const t = tiles.get(n) ?? tiles.set(n, {}).get(n);
    t.d = d;
    if (t[level] === undefined) { t[level] = null; queue.push({ n, level, t }); }
  }
  async function pump() {
    while (busy < 5 && queue.length) {
      queue.sort((a, b) => (a.t.d + (a.level ? 60 : 0)) - (b.t.d + (b.level ? 60 : 0)));
      const q = queue.shift(); busy += 1;
      (async () => {
        try {
          const f = await load(`${q.level}_${q.n % w.nx}_${Math.floor(q.n / w.nx)}.bin`);
          const [g, at] = mesh(f.buf, f.at, f.head);
          const out = { mesh: null };
          if (g) {
            out.mesh = new Mesh(g, near_mat);
            Object.assign(out.mesh, { matrixAutoUpdate: false, castShadow: q.level === 0, receiveShadow: true, visible: false });
            group.add(out.mesh);
          }
          if (q.level === 0) {
            out.z0 = f.head.z0;
            out.h = new Uint16Array(f.buf.slice(at, at + (T + 1) ** 2 * 2));
            out.solid = new Uint8Array(f.buf, at + (T + 1) ** 2 * 2, (2 * T) ** 2 / 8);
          }
          q.t[q.level] = out;
        } catch (e) { console.error(e); setTimeout(() => { delete q.t[q.level]; }, 3000); }
        busy -= 1; show(); pump();
      })();
    }
  }
  const mask = shared.tMask.value;
  function show() {
    mask.image.data.fill(0);
    for (const [n, t] of tiles) {
      const fine = t[0]?.mesh && t.d <= reach[0]; const use = fine ? 0 : t[1]?.mesh ? 1 : t[0]?.mesh ? 0 : -1;
      if (t[0]?.mesh) t[0].mesh.visible = use === 0;
      if (t[1]?.mesh) t[1].mesh.visible = use === 1;
      if (use >= 0) mask.image.data[n] = 255;
    }
    mask.needsUpdate = true;
  }
  let last = [1e9, 1e9]; let last_put = [1e9, 1e9];
  function update(x, y, force) {
    if (force || Math.hypot(x - last_put[0], y - last_put[1]) > 6) { last_put = [x, y]; place(x, y); trees.place(x, y); }
    if (!force && Math.hypot(x - last[0], y - last[1]) < 12) return;
    last = [x, y];
    for (const t of tiles.values()) t.d = 1e9;
    each(x, y, reach[1], (n, d) => { want(n, 1, d); if (d <= reach[0]) want(n, 0, d); });
    for (let i = queue.length - 1; i >= 0; i--) if (queue[i].t.d > reach[1]) { delete queue[i].t[queue[i].level]; queue.splice(i, 1); }
    for (const [n, t] of tiles) {
      const drop = (l) => { if (t[l]) { if (t[l].mesh) { group.remove(t[l].mesh); t[l].mesh.geometry.dispose(); } delete t[l]; } };
      if (t.d > reach[1] + 120) { drop(1); drop(0); if (t[0] === undefined && t[1] === undefined) tiles.delete(n); }
      else if (t.d > reach[0] + 120) drop(0);
    }
    show(); pump();
  }

  // ---- 地面和碰撞 ----
  const cell = (x, y) => {
    const i = Math.floor((x - w.x0) / T); const j = Math.floor((y - w.y0) / T);
    if (i < 0 || j < 0 || i >= w.nx || j >= w.ny) return null;
    const t = tiles.get(j * w.nx + i)?.[0];
    return t?.h ? [t, x - w.x0 - i * T, y - w.y0 - j * T] : null;
  };
  function height(x, y) {
    const c = cell(x, y);
    if (!c) return null;
    const [t, u, v] = c; const [i, j] = [Math.floor(u), Math.floor(v)]; const [p, q] = [u - i, v - j]; const W = T + 1;
    const g = (a, b) => t.h[b * W + a];
    return t.z0 + ((g(i, j) * (1 - p) + g(i + 1, j) * p) * (1 - q) + (g(i, j + 1) * (1 - p) + g(i + 1, j + 1) * p) * q) / 100;
  }
  function solid(x, y) {
    const c = cell(x, y);
    if (!c) return true;
    const k = Math.floor(c[2] * 2) * T * 2 + Math.floor(c[1] * 2);
    return Boolean(c[0].solid[k >> 3] & (1 << (k & 7)));
  }
  const ready = (x, y, r = 40) => { let ok = true; each(x, y, r, (n) => { if (!tiles.get(n)?.[0]) ok = false; }); return ok; };
  const idle = () => !busy && !queue.length;

  return { w, group, update, height, solid, ready, idle, models, near_mat, tiles, trees, each, step, sets, people, lamp_heads };
}
