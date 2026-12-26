// 十幾萬棵樹：近處一叢一叢的葉片，遠處只剩一團。位置固定，離得多近決定用哪一種。
import {
  BufferAttribute, CanvasTexture, DynamicDrawUsage, Group, IcosahedronGeometry, InstancedBufferAttribute, InstancedBufferGeometry,
  Mesh, MeshDepthMaterial, MeshStandardMaterial, RGBADepthPacking, SRGBColorSpace,
} from 'three';
import { FOG, LIGHTS, shared } from './material.js';

const SHAPE = [[10, 4.2], [12, 4.9], [8.5, 3.6], [11.5, 3], [7, 3.2], [9, 4.6], [13, 4]];
const BUSH = [[1.5, 1.1], [1, 1.3], [2.2, 1.2]];

function rng(seed) { let s = seed; return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; }

function leaf_texture() {
  const n = 256; const c = document.createElement('canvas'); c.width = c.height = n;
  const g = c.getContext('2d'); const r = rng(11);
  g.fillStyle = 'rgba(70,95,40,0)'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 230; i++) {
    const a = r() * 6.283; const d = Math.sqrt(r()) * n * 0.43;
    g.save(); g.translate(n / 2 + Math.cos(a) * d, n / 2 + Math.sin(a) * d); g.rotate(a + (r() - 0.5) * 2.2);
    const l = 60 + r() * 95; g.fillStyle = `rgb(${l * 1.02 | 0},${l * 1.12 | 0},${l * 0.72 | 0})`;
    const s = 11 + r() * 9;
    g.beginPath(); g.moveTo(-s, 0); g.quadraticCurveTo(0, -s * 0.55, s, 0); g.quadraticCurveTo(0, s * 0.55, -s, 0); g.fill(); g.restore();
  }
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 4;
  return t;
}

/** 單位樹：高 1、半徑 1。part：0 樹幹、1 葉。lobes 是幾團樹冠，樹枝會伸到每一團裡；bush 沒有樹幹、葉子長到地面 */
function tree_geometry(seed, cards, size, lobes, bush = false) {
  const r = rng(seed); const [p, n, u, a, idx] = [[], [], [], [], []];
  const blobs = Array.from({ length: lobes }, (_, i) => {
    const t = i * 2.399 + r() * 0.9; const out = lobes === 1 ? 0 : i === 0 ? 0.08 : 0.36 + r() * 0.2; const y = bush ? 0.42 + r() * 0.12 : i === 0 ? 0.8 : 0.56 + r() * 0.2;
    return { c: [Math.cos(t) * out, y, Math.sin(t) * out], r: (lobes === 1 ? 0.8 : 0.42 + r() * 0.16), h: bush ? 0.42 : lobes === 1 ? 0.27 : 0.15 + r() * 0.05 };
  });
  const limb = (pts, k = 6) => { // 一節一節變細的枝幹
    const o = p.length / 3;
    for (const [x, y, z, w] of pts) for (let i = 0; i < k; i++) { const t = i / k * 6.283; const f = w * (1 + 0.16 * Math.sin(t * 3 + x * 20)); p.push(x + Math.cos(t) * f, y, z + Math.sin(t) * f); n.push(Math.cos(t), 0, Math.sin(t)); u.push(0, 0); a.push(0); }
    for (let j = 0; j < pts.length - 1; j++) for (let i = 0; i < k; i++) { const [b, c] = [o + j * k + i, o + j * k + (i + 1) % k]; idx.push(b, b + k, c, c, b + k, c + k); }
  };
  if (!bush) {
    limb([[0, -0.06, 0, 0.088], [0.004, 0.02, 0, 0.06], [0.02, 0.18, -0.012, 0.047], [0.005, 0.34, 0.015, 0.042], [blobs[0].c[0] * 0.6, 0.72, blobs[0].c[2] * 0.6, 0.014]], 8);
    for (const b of blobs.slice(1)) { const y = 0.24 + r() * 0.12; const [x, , z] = b.c; limb([[0.01, y, 0, 0.026], [x * 0.35, y + (b.c[1] - y) * 0.5, z * 0.35, 0.019], [x * 0.95, b.c[1], z * 0.95, 0.008]], 5); }
  }
  for (let i = 0; i < cards; i++) {
    const b = blobs[i % lobes]; const m = Math.floor(i / lobes); const all = Math.ceil(cards / lobes);
    const t = m * 2.399 + r() * 0.5; const e = 1 - 2 * (m + 0.5) / all; const q = Math.sqrt(1 - e * e); const d = b.r * (0.62 + r() * 0.42);
    const [cx, cy, cz] = [b.c[0] + Math.cos(t) * q * d, b.c[1] + e * b.h * (0.8 + r() * 0.4), b.c[2] + Math.sin(t) * q * d];
    // 葉片大致朝外，歪一點才不會像球
    const nx = Math.cos(t) * q + (r() - 0.5) * 0.9; const ny = e + 0.35 + (r() - 0.5) * 0.7; const nz = Math.sin(t) * q + (r() - 0.5) * 0.9;
    const L = Math.hypot(nx, ny, nz); const N = [nx / L, ny / L, nz / L];
    let T = [N[2], 0, -N[0]]; const tl = Math.hypot(...T) || 1; T = T.map((x) => x / tl);
    const B = [N[1] * T[2] - N[2] * T[1], N[2] * T[0] - N[0] * T[2], N[0] * T[1] - N[1] * T[0]];
    const s = size * (0.75 + r() * 0.55); const o = p.length / 3; const w = r() * 6.283;
    for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      const [xx, yy] = [(x * Math.cos(w) - y * Math.sin(w)) * s, (x * Math.sin(w) + y * Math.cos(w)) * s];
      p.push(cx + T[0] * xx + B[0] * yy, cy + (T[1] * xx + B[1] * yy) * (bush ? 0.7 : 0.36), cz + T[2] * xx + B[2] * yy);
      // 法線一半朝那一團的外面、一半朝整棵樹的外面，團和團之間才有明暗
      const v = [cx - b.c[0] * 0.6 + T[0] * xx * 0.4, (cy - b.c[1] + 0.1) * 2.4, cz - b.c[2] * 0.6 + T[2] * xx * 0.4]; const ml = Math.hypot(...v) || 1;
      n.push(v[0] / ml, v[1] / ml, v[2] / ml); u.push((x + 1) / 2, (y + 1) / 2); a.push(1);
    }
    idx.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  return finish(p, n, u, a, idx);
}

function blob_geometry() {
  const s = new IcosahedronGeometry(1, 1); const q = s.attributes.position; const [p, n, u, a, idx] = [[], [], [], [], []];
  for (let i = 0; i < q.count; i++) {
    const [x, y, z] = [q.getX(i), q.getY(i), q.getZ(i)]; const k = 0.86 + 0.16 * Math.sin(x * 9 + z * 5) * Math.cos(y * 7);
    p.push(x * k, 0.6 + y * 0.42 * k, z * k); n.push(x, y, z); u.push(0.5, 0.5); a.push(2); idx.push(i);
  }
  return finish(p, n, u, a, idx);
}

function finish(p, n, u, a, idx) {
  const g = new InstancedBufferGeometry();
  g.setIndex(idx);
  g.setAttribute('position', new BufferAttribute(new Float32Array(p), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(n), 3));
  g.setAttribute('uv', new BufferAttribute(new Float32Array(u), 2)); g.setAttribute('part', new BufferAttribute(new Float32Array(a), 1));
  return g;
}

const VERT_HEAD = `#include <common>
  attribute float part; attribute vec4 iPos; attribute vec4 iTree; uniform float uTime; varying float vPart; varying vec3 vTint; varying vec3 vWorld;`;
const VERT = `vec3 transformed; {
    float c = cos(iTree.x), s = sin(iTree.x); vec3 q = position * vec3(iTree.z, iTree.y, iTree.z);
    q.xz = mat2(c, s, -s, c) * q.xz; transformed = q + iPos.xyz;
    float sway = position.y * position.y * iTree.y * 0.012; float ph = iPos.x * 0.13 + iPos.z * 0.09;
    transformed.x += sin(uTime * 1.3 + ph) * sway; transformed.z += cos(uTime * 1.05 + ph) * sway;
    if (part == 1.0) transformed.y += sin(uTime * 3.1 + ph * 7.0 + position.x * 9.0) * 0.012 * iTree.y * 0.3;
    vPart = part; vWorld = transformed; float h = fract(iTree.w * 7.13);
    vTint = mix(vec3(0.55, 0.78, 0.36), vec3(1.0, 1.12, 0.52), iTree.w) * (0.78 + 0.4 * h) * mix(0.55, 1.1, smoothstep(0.35, 0.95, position.y)); }`;

export function create_trees(file, w, small) {
  const { n, cut, kinds } = file.head;
  const q = new Uint16Array(file.buf.slice(file.at, file.at + n * 6)); const b = new Uint8Array(file.buf, file.at + n * 6, n * 3);
  const f = new Float32Array(n * 5); const kind = b.subarray(2 * n);
  for (let i = 0; i < n; i++) { f[i] = w.x0 + q[i] / 20; f[i + n] = w.y0 + q[i + n] / 18; f[i + 2 * n] = q[i + 2 * n] / 200 - 40; f[i + 3 * n] = b[i] / 64; f[i + 4 * n] = b[i + n] / 40; }
  const shape = kinds.map((k) => { const i = Number(k.slice(-1)); return k.startsWith('bush') ? [...BUSH[i], true] : [...SHAPE[i], false]; });
  const group = new Group(); const map = leaf_texture();
  const make = (blob) => {
    const m = new MeshStandardMaterial({ roughness: 0.85, map: blob ? null : map, alphaTest: blob ? 0 : 0.42, side: blob ? 0 : 2 });
    m.customProgramCacheKey = () => `tree${blob}`;
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, shared);
      s.vertexShader = s.vertexShader.replace('#include <common>', VERT_HEAD).replace('#include <begin_vertex>', VERT)
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal; { float c = cos(iTree.x), s = sin(iTree.x); objectNormal = normal; objectNormal.xz = mat2(c, s, -s, c) * normal.xz; }');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vPart; varying vec3 vTint; varying vec3 vWorld; uniform vec3 uHaze, uSunDir, uSunGlow; uniform sampler2D tNoise;' + LIGHTS)
        .replace('#include <map_fragment>', blob ? `float nz = texture2D(tNoise, vWorld.xz * 0.03 + vWorld.y * 0.05).r; diffuseColor.rgb = vec3(0.075, 0.105, 0.045) * vTint * mix(0.6, 1.5, nz);` : `
          if (vPart < 0.5) diffuseColor = vec4(vec3(0.13, 0.105, 0.08) * mix(0.45, 1.5, texture2D(tNoise, vec2((vWorld.x + vWorld.z) * 1.9, vWorld.y * 0.35)).r), 1.0);
          else { vec4 t = texture2D(map, vMapUv); diffuseColor = vec4(t.rgb * vTint, t.a * 1.25); }`)
        .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;')
        .replace('#include <emissivemap_fragment>', 'if (uLamp > 0.01) totalEmissiveRadiance += diffuseColor.rgb * SODIUM * uLamp * glow_at(glow_map(vWorld).zw, vWorld.y) * 0.8; totalEmissiveRadiance += vPart < 0.5 ? vec3(0.0) : diffuseColor.rgb * uSunGlow * 0.35 * pow(max(dot(normalize(vWorld - cameraPosition), uSunDir), 0.0), 3.0);')
        .replace('#include <opaque_fragment>', `#include <opaque_fragment>${FOG}`).replace('#include <fog_fragment>', '');
    };
    return m;
  };
  const depth = new MeshDepthMaterial({ depthPacking: RGBADepthPacking, map, alphaTest: 0.42 });
  depth.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared);
    s.vertexShader = s.vertexShader.replace('#include <common>', VERT_HEAD).replace('#include <begin_vertex>', VERT);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vPart;').replace('#include <map_fragment>', 'diffuseColor.a = vPart < 0.5 ? 1.0 : texture2D(map, vMapUv).a * 1.25;');
  };
  const caps = small ? [90, 1100, 9000, 260] : [240, 3400, 30000, 700];
  const sets = [tree_geometry(5, small ? 170 : 300, 0.2, 6), tree_geometry(9, 30, 0.42, 5), blob_geometry(), tree_geometry(21, small ? 40 : 80, 0.3, 3, true)].map((g, i) => {
    const pos = new InstancedBufferAttribute(new Float32Array(caps[i] * 4), 4).setUsage(DynamicDrawUsage); const tree = new InstancedBufferAttribute(new Float32Array(caps[i] * 4), 4).setUsage(DynamicDrawUsage);
    g.setAttribute('iPos', pos); g.setAttribute('iTree', tree); g.instanceCount = 0;
    const m = new Mesh(g, make(i === 2)); m.frustumCulled = false; m.castShadow = m.receiveShadow = i !== 2;
    if (i !== 2) m.customDepthMaterial = depth;
    group.add(m);
    return { g, pos, tree, cap: caps[i], count: 0 };
  });
  const lim = small ? [22, 120, 1500] : [40, 240, 2600];
  const T = w.tile;
  function push(s, i, grow = 1) {
    if (s.count >= s.cap) return;
    const [h, r] = shape[kind[i]]; const k = f[i + 3 * n] * grow; const o = s.count++ * 4;
    s.pos.array.set([f[i], f[i + 2 * n], -f[i + n], 0], o);
    s.tree.array.set([f[i + 4 * n], h * k, r * k, (i * 0.618034) % 1], o);
  }
  let far_at = [1e9, 1e9];
  function place(x, y) {
    sets[0].count = sets[1].count = sets[3].count = 0;
    const near = [];
    for (let j = 0; j < w.ny; j++) for (let i = 0; i < w.nx; i++) {
      const d = Math.hypot(Math.max(w.x0 + i * T - x, 0, x - w.x0 - (i + 1) * T), Math.max(w.y0 + j * T - y, 0, y - w.y0 - (j + 1) * T));
      if (d < lim[1]) near.push([d, j * w.nx + i]);
    }
    near.sort((a, b) => a[0] - b[0]);
    for (const [, t] of near) for (let i = cut[t]; i < cut[t + 1]; i++) {
      const d = Math.hypot(f[i] - x, f[i + n] - y); const bush = shape[kind[i]][2];
      if (bush) { if (d < lim[1] * 0.35) push(sets[3], i); } else if (d < lim[1]) push(sets[d < lim[0] ? 0 : 1], i);
    }
    // 遠處的樹每幾棵併成一大團，走遠一點才重排
    if (Math.hypot(x - far_at[0], y - far_at[1]) > 25) {
      far_at = [x, y]; sets[2].count = 0;
      const skip = small ? 9 : 4; const grow = small ? 1.9 : 1.45;
      for (let i = 0; i < n; i += 1) {
        if (shape[kind[i]][2] || (i * 7) % skip) continue;
        const d = Math.hypot(f[i] - x, f[i + n] - y);
        if (d > lim[1] - 12 && d < lim[2]) push(sets[2], i, grow);
      }
      sets[2].pos.needsUpdate = sets[2].tree.needsUpdate = true; sets[2].g.instanceCount = sets[2].count;
    }
    for (const s of [sets[0], sets[1], sets[3]]) { s.pos.needsUpdate = s.tree.needsUpdate = true; s.g.instanceCount = s.count; }
  }
  return { group, place, sets };
}
