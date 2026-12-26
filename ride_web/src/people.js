// 路人：每個人一份骨架權重網格，動作存在貼圖裡，顯示晶片自己算姿勢，可以大量重複擺。
import {
  BufferAttribute, BufferGeometry, Color, DataArrayTexture, DataTexture, DynamicDrawUsage, FloatType, Group, InstancedBufferAttribute, InstancedMesh, LinearFilter, LinearMipmapLinearFilter, Matrix4,
  MeshDepthMaterial, MeshStandardMaterial, NearestFilter, NoColorSpace, Quaternion, RGBADepthPacking, RGBAFormat, Sphere, SRGBColorSpace, Vector3, DoubleSide,
} from 'three';
import { FOG, LIGHTS, shared } from './material.js';

const BASE = `${import.meta.env.BASE_URL}people/`;
export const CLIP = { walk: 0, idle: 1, phone: 2 };

async function unzip(res) {
  const raw = await res.arrayBuffer(); const b = new Uint8Array(raw);
  return b[0] === 0x1f && b[1] === 0x8b ? new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : raw;
}
async function layers(name, n, size, srgb) {
  const img = new Image(); img.src = name; await img.decode();
  const c = document.createElement('canvas'); c.width = size; c.height = size; const g = c.getContext('2d', { willReadFrequently: true });
  const out = new Uint8Array(size * size * 4 * n); const s = img.width;
  for (let i = 0; i < n; i++) { g.clearRect(0, 0, size, size); g.drawImage(img, 0, i * s, s, s, 0, 0, size, size); out.set(g.getImageData(0, 0, size, size).data, i * size * size * 4); }
  const t = new DataArrayTexture(out, size, size, n); t.format = RGBAFormat; t.colorSpace = srgb ? SRGBColorSpace : NoColorSpace;
  t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

const SKIN = `
  attribute vec4 aBone, aWeight; attribute float aKind; attribute vec4 aAnim; attribute vec4 aLook;
  uniform highp sampler2D tBones; uniform float uOwn;
  varying vec2 vU; varying vec4 vLook; flat varying int vKind; varying vec3 vHide; varying vec3 vWorld;
  mat4 bone_at(float b, int row) { int x = int(b + 0.5) * 3; vec4 r0 = texelFetch(tBones, ivec2(x, row), 0), r1 = texelFetch(tBones, ivec2(x + 1, row), 0), r2 = texelFetch(tBones, ivec2(x + 2, row), 0); return mat4(r0.x, r1.x, r2.x, 0.0, r0.y, r1.y, r2.y, 0.0, r0.z, r1.z, r2.z, 0.0, r0.w, r1.w, r2.w, 1.0); }
  mat4 pose_at(int row) { return bone_at(aBone.x, row) * aWeight.x + bone_at(aBone.y, row) * aWeight.y + bone_at(aBone.z, row) * aWeight.z + bone_at(aBone.w, row) * aWeight.w; }
  float bone_w(float lo, float hi) { vec4 m = step(vec4(lo - 0.1), aBone) * step(aBone, vec4(hi + 0.1)); return dot(m, aWeight); }`;
const POSE = 'mat4 sk = pose_at(int(aAnim.x + 0.5)); if (aAnim.z > 0.001) sk = sk * (1.0 - aAnim.z) + pose_at(int(aAnim.y + 0.5)) * aAnim.z;';

function material(u, own) {
  const m = new MeshStandardMaterial({ roughness: 0.8, metalness: 0, side: DoubleSide });
  m.customProgramCacheKey = () => `people${own}`;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${SKIN}`)
      .replace('#include <beginnormal_vertex>', `${POSE} vec3 objectNormal = mat3(sk) * normal;`)
      .replace('#include <begin_vertex>', `vec3 transformed = (sk * vec4(position, 1.0)).xyz; vU = uv; vLook = aLook; vKind = int(aKind + 0.5);
        vHide = vec3(bone_w(0.0, 6.0) + bone_w(10.0, 10.0), bone_w(9.0, 9.0) + bone_w(13.0, 13.0), bone_w(14.0, 15.0) + bone_w(18.0, 19.0)); vWorld = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      precision highp sampler2DArray; uniform sampler2DArray tPeople, tPeopleN; uniform sampler2D tNoise; uniform float uOwn, uFirst; uniform vec3 uHaze, uSunDir, uSunGlow;${LIGHTS}
      varying vec2 vU; varying vec4 vLook; flat varying int vKind; varying vec3 vHide; varying vec3 vWorld;
      vec3 hue(float h, float s, float v) { return v * mix(vec3(1.0), clamp(abs(fract(h + vec3(0.0, 0.667, 0.333)) * 6.0 - 3.0) - 1.0, 0.0, 1.0), s); }`)
      .replace('#include <map_fragment>', `
        vec4 tx = texture(tPeople, vec3(vU, vLook.x)); ${own ? 'if (uFirst > 0.5 && (vHide.x > 0.5 || (vKind == 0 && vHide.y < 0.2))) discard; if (vKind == 0 && vHide.z > 0.5) discard;' : ''}
        if (vKind == 3 && tx.a < 0.42) discard;
        vec3 base = tx.rgb; if (vKind == 0) base *= vec3(0.93, 1.0, 1.0); float lum = dot(base, vec3(0.3, 0.6, 0.1));
        if (vKind == 1 && vLook.z > 0.0) base = mix(base, hue(vLook.y, 0.55 * vLook.z, 1.0) * (lum * 1.1 + 0.015), min(vLook.z, 1.0) * 0.8);
        if (vKind == 4) base = hue(vLook.w, step(0.35, vLook.w) * 0.8, 1.0) * (vLook.w < 0.15 ? 0.05 : 0.75);
        float cloth = texture2D(tNoise, vU * 22.0).r;
        ${own ? `float glove = vKind == 0 ? smoothstep(0.42, 0.5, vHide.y) : 0.0; base = mix(base, vec3(0.035, 0.036, 0.04) * (0.7 + 0.8 * cloth), glove);
        float near_px = 1.0 - smoothstep(0.0003, 0.0008, max(fwidth(vU.x), fwidth(vU.y)));
        if (vKind == 0) { float band = smoothstep(0.50, 0.54, vHide.y) * smoothstep(0.66, 0.62, vHide.y); base = mix(base, vec3(0.16, 0.165, 0.17), band * glove * 0.8); float knit = sin(vU.x * 3200.0) * sin(vU.y * 3200.0); base *= 1.0 + 0.16 * knit * glove * near_px; }
        if (vKind == 1) { base = vec3(0.075, 0.15, 0.24) * (0.55 + 0.9 * lum * 2.0) * (0.85 + 0.3 * cloth); float twill = sin((vU.x + vU.y) * 3600.0); base *= 1.0 + 0.07 * twill * near_px; float hem = smoothstep(0.03, 0.12, vHide.y); base *= mix(1.0, 0.72, hem); }` : 'float glove = 0.0;'}
        diffuseColor.rgb = base;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vKind == 0 ? mix(0.72, 0.85, glove) : vKind == 4 ? 0.38 : vKind == 3 ? 0.6 : 0.88;')
      .replace('#include <normal_fragment_maps>', `if (vFogDepth < 25.0) {
        vec3 q0 = dFdx(-vViewPosition); vec3 q1 = dFdy(-vViewPosition); vec2 s0 = dFdx(vU); vec2 s1 = dFdy(vU); vec3 a = cross(q1, normal); vec3 b = cross(normal, q0);
        vec3 T = a * s0.x + b * s1.x; vec3 B = a * s0.y + b * s1.y; float det = max(dot(T, T), dot(B, B));
        if (det > 1e-16) { vec3 nm = texture(tPeopleN, vec3(vU, vLook.x)).xyz * 2.0 - 1.0; nm.xy *= smoothstep(25.0, 12.0, vFogDepth); float k = inversesqrt(det); normal = normalize(T * nm.x * k - B * nm.y * k + normal * max(nm.z, 0.2)); } }`)
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n material.specularColor *= vKind == 0 ? 0.55 : vKind == 4 ? 0.6 : 0.35;')
      .replace('#include <emissivemap_fragment>', `if (uLamp > 0.01) totalEmissiveRadiance += base * lamp_light(vWorld, inverseTransformDirection(normal, viewMatrix));
        if (vKind == 0 && glove < 0.5) totalEmissiveRadiance += base * vec3(0.05, 0.02, 0.012);`)
      .replace('#include <opaque_fragment>', `#include <opaque_fragment>${FOG}`).replace('#include <fog_fragment>', '');
  };
  return m;
}
function shadow(u) {
  const m = new MeshDepthMaterial({ depthPacking: RGBADepthPacking });
  m.customProgramCacheKey = () => 'people-depth';
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${SKIN}`).replace('#include <begin_vertex>', `${POSE} vec3 transformed = (sk * vec4(position, 1.0)).xyz;`); };
  return m;
}

export async function load_people(small) {
  const buf = await unzip(await fetch(`${BASE}people.bin`)); const size = new DataView(buf).getUint32(0, true); const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, size)));
  let at = 4 + size; const pad = (n) => (n + 3) & ~3; const n_people = head.people.length;
  const read = (h) => {
    const idx = new Uint16Array(buf, at, h.i); at += pad(h.i * 2); const p = new Uint16Array(buf, at, h.v * 3); at += pad(h.v * 6); const n3 = new Int8Array(buf, at, h.v * 3); at += pad(h.v * 3);
    const uv = new Uint16Array(buf, at, h.v * 2); at += pad(h.v * 4); const b = new Uint8Array(buf, at, h.v * 4); at += h.v * 4; const w = new Uint8Array(buf, at, h.v * 4); at += h.v * 4; const k = new Uint8Array(buf, at, h.v); at += pad(h.v);
    const pos = new Float32Array(h.v * 3); const nor = new Int8Array(h.v * 4); for (let i = 0; i < h.v; i++) for (let j = 0; j < 3; j++) { pos[i * 3 + j] = h.lo[j] + p[i * 3 + j] / 65535 * h.span[j]; nor[i * 4 + j] = n3[i * 3 + j]; }
    const g = new BufferGeometry(); g.setIndex(new BufferAttribute(idx, 1)); g.setAttribute('position', new BufferAttribute(pos, 3)); g.setAttribute('normal', new BufferAttribute(nor, 4, true)); g.setAttribute('uv', new BufferAttribute(uv, 2, true));
    g.setAttribute('aBone', new BufferAttribute(b, 4)); g.setAttribute('aWeight', new BufferAttribute(w, 4, true)); g.setAttribute('aKind', new BufferAttribute(k, 1)); g.boundingSphere = new Sphere(new Vector3(0, 0.9, 0), 2); return g;
  };
  const geo = head.people.map((p) => p.lods.map(read)); const B = head.bones.length;
  const moves = new Float32Array(buf.slice(at, at + n_people * head.rows * B * 48)); const tBones = new DataTexture(moves, B * 3, head.rows * n_people, RGBAFormat, FloatType); tBones.minFilter = tBones.magFilter = NearestFilter; tBones.needsUpdate = true;
  const px = small ? 512 : 1024; const [a, b] = await Promise.all([layers(`${BASE}col.webp`, n_people, px, true), layers(`${BASE}nor.webp`, n_people, small ? 256 : 1024, false)]);
  const u = { tBones: { value: tBones }, tPeople: { value: a }, tPeopleN: { value: b }, uOwn: { value: 0 }, uFirst: { value: 0 } };
  const mat = material(u, false); const depth = shadow(u); const group = new Group(); const F = head.frames;
  const make = (g, cap, m, d) => { const q = g.clone(); q.setAttribute('aAnim', new InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(DynamicDrawUsage)); q.setAttribute('aLook', new InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(DynamicDrawUsage)); const o = new InstancedMesh(q, m, cap); o.instanceMatrix.setUsage(DynamicDrawUsage); o.customDepthMaterial = d; o.count = 0; o.frustumCulled = false; o.receiveShadow = true; return o; };
  const cap = [small ? 4 : 8, small ? 14 : 24, 60]; const sets = geo.map((l) => l.map((g, i) => { const o = make(g, cap[i], mat, depth); o.castShadow = i < 2; group.add(o); return o; }));
  const m4 = new Matrix4(); const RIDER = head.people.findIndex((p) => p.name === 'rider'); const reach = small ? [5, 22] : [11, 38];
  const all = sets.flat();
  return {
    group, head, RIDER, n: n_people - 1, u, stride: head.people.map((p) => p.stride),
    begin() { for (const o of all) o.count = 0; },
    /** 臉朝 yaw（模型座標），phase 0–1，look = [布的色相, 染多重, 安全帽] */
    add(who, x, y, z, yaw, dist, clip, phase, look = [0, 0, 0], size = 1) {
      const l = sets[who]; const lod = Math.min(l.length - 1, dist < reach[0] ? 0 : dist < reach[1] ? 1 : 2); let o = l[lod]; if (o.count >= o.instanceMatrix.count) o = l[Math.min(l.length - 1, lod + 1)]; const n = o.count; if (n >= o.instanceMatrix.count) return;
      const [c, s] = [Math.cos(yaw) * size, Math.sin(yaw) * size]; m4.set(-s * -1, 0, c, x, 0, size, 0, z, c, 0, -s, -y, 0, 0, 0, 1); o.setMatrixAt(n, m4);
      const base = who * head.rows; let r0; let r1 = 0; let k = 0;
      if (clip === 'ride') r0 = base + 3 * F; else { const t = ((phase % 1) + 1) % 1 * F; const i = Math.floor(t) % F; r0 = base + CLIP[clip] * F + i; r1 = base + CLIP[clip] * F + (i + 1) % F; k = lod < 2 ? t - Math.floor(t) : 0; }
      o.geometry.attributes.aAnim.setXYZW(n, r0, r1, k, 0); o.geometry.attributes.aLook.setXYZW(n, who, look[0], look[1] * (head.people[who].tint || who === RIDER ? 1 : 0), look[2]); o.count++;
    },
    end() { for (const o of all) { o.visible = o.count > 0; if (o.count) { o.instanceMatrix.needsUpdate = o.geometry.attributes.aAnim.needsUpdate = o.geometry.attributes.aLook.needsUpdate = true; } } },
    /** 騎士本人：姿勢每一格由程式算 */
    player() {
      const rows = new Float32Array(B * 12); const tex = new DataTexture(rows, B * 3, 1, RGBAFormat, FloatType); tex.minFilter = tex.magFilter = NearestFilter;
      const own = { ...u, tBones: { value: tex }, uOwn: { value: 1 }, uFirst: { value: 1 } }; const o = make(geo[RIDER][0], 1, material(own, true), shadow(own)); o.count = 1; o.castShadow = true; o.setMatrixAt(0, new Matrix4()); o.geometry.attributes.aLook.setXYZW(0, RIDER, 0, 0, 0.2);
      return { mesh: o, rows, tex, first: own.uFirst, info: head.people[RIDER], bones: head.bones };
    },
  };
}

// ---- 騎士本人的骨架 ----
const V = (a) => new Vector3(a[0], a[1], a[2]);
const PARENT = { spine_01: 'pelvis', spine_02: 'spine_01', spine_03: 'spine_02', neck_01: 'spine_03', head: 'neck_01' };
for (const s of ['l', 'r']) Object.assign(PARENT, { [`clavicle_${s}`]: 'spine_03', [`upperarm_${s}`]: `clavicle_${s}`, [`lowerarm_${s}`]: `upperarm_${s}`, [`hand_${s}`]: `lowerarm_${s}`, [`thigh_${s}`]: 'pelvis', [`calf_${s}`]: `thigh_${s}`, [`foot_${s}`]: `calf_${s}`, [`ball_${s}`]: `foot_${s}` });
const basis = (f, d) => { const z = f.clone().normalize(); const y = d.clone().addScaledVector(z, -d.dot(z)).normalize(); return new Matrix4().makeBasis(new Vector3().crossVectors(y, z), y, z); };

export function create_rig(p) {
  const J = Object.fromEntries(Object.entries(p.info.joints).map(([k, v]) => [k, [V(v[0]), V(v[1])]])); const q = Object.fromEntries(p.bones.map((b) => [b, new Quaternion()])); const at = Object.fromEntries(p.bones.map((b) => [b, new Vector3()])); const force = {};
  const X = new Vector3(1, 0, 0); const len = (a, b) => J[a][0].distanceTo(J[b][0]);
  const rest = {}; for (const s of ['l', 'r']) { const [i, m, k] = p.info.grips[s].map(V); const fwd = m.clone().sub(J[`hand_${s}`][0]); const palm = new Vector3().crossVectors(k.clone().sub(i), fwd).multiplyScalar(s === 'l' ? 1 : -1); rest[s] = basis(fwd, palm).invert(); }
  const joint = (b) => (force[b] ?? (b === 'pelvis' ? at.pelvis : J[b][0].clone().sub(J[PARENT[b]][0]).applyQuaternion(q[PARENT[b]]).add(joint(PARENT[b]))));
  const v = new Vector3();
  /** 兩段連桿：a→m→e 搆到 target，彎向 pole */
  function reach(a, m, e, from, target, pole, stretch = 1) {
    const [l1, l2] = [len(a, m) * stretch, len(m, e) * stretch]; const d = target.clone().sub(from); const L = Math.min(d.length(), (l1 + l2) * 0.998); d.normalize(); const x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); const y = Math.sqrt(Math.max(0, l1 * l1 - x * x));
    const side = pole.clone().addScaledVector(d, -pole.dot(d)).normalize(); const mid = from.clone().addScaledVector(d, x).addScaledVector(side, y);
    q[a].setFromUnitVectors(v.copy(J[m][0]).sub(J[a][0]).normalize(), mid.clone().sub(from).normalize()); q[m].setFromUnitVectors(v.copy(J[e][0]).sub(J[m][0]).normalize(), target.clone().sub(mid).normalize()); force[a] = from; force[m] = mid; force[e] = target;
  }
  return {
    J, q, at, joint, reach, len,
    turn(b, x) { q[b].setFromAxisAngle(X, x); },
    clear() { for (const k in force) delete force[k]; },
    hand(s, fwd, down) { q[`hand_${s}`].setFromRotationMatrix(basis(fwd, down).multiply(rest[s])); },
    write() {
      const m = new Matrix4();
      p.bones.forEach((b, i) => { const h = joint(b); m.makeRotationFromQuaternion(q[b]); const e = m.elements; const r = J[b][0]; const t = [h.x - (e[0] * r.x + e[4] * r.y + e[8] * r.z), h.y - (e[1] * r.x + e[5] * r.y + e[9] * r.z), h.z - (e[2] * r.x + e[6] * r.y + e[10] * r.z)]; for (let j = 0; j < 3; j++) p.rows.set([e[j], e[4 + j], e[8 + j], t[j]], i * 12 + j * 4); });
      p.tex.needsUpdate = true;
    },
  };
}
