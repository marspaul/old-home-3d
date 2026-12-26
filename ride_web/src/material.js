// 整座城共用一個材質：顏色、粗糙度、貼圖層、類別都存在頂點上，一塊只要畫一次。
import {
  CanvasTexture, Color, DataArrayTexture, DataTexture, LinearFilter, LinearMipmapLinearFilter, MeshStandardMaterial,
  NearestFilter, NoColorSpace, RedFormat, RepeatWrapping, RGBAFormat, SRGBColorSpace, Vector3, Vector4,
} from 'three';
import { url } from './data.js';
import { room_texture } from './rooms.js';

export const LAMPS = 8;
export const shared = {
  tGlow: { value: null }, uGlowAt: { value: new Vector3(0, 0, 0) },
  tColor: { value: null }, tNormal: { value: null }, tSign: { value: null }, tNoise: { value: null }, tMask: { value: null }, tRoom: { value: null },
  uWindow: { value: 0 }, uSign: { value: 0 }, uLamp: { value: 0 }, uTime: { value: 0 }, uWet: { value: 0 }, uMark: { value: 0 },
  uLamps: { value: Array.from({ length: LAMPS }, () => new Vector4(0, -999, 0, 0)) },
  uBeam: { value: new Vector4(0, -999, 0, 0) }, uBeamDir: { value: new Vector3(0, 0, -1) },
  uHaze: { value: new Color() }, uSunDir: { value: new Vector3(0, 1, 0) }, uSunGlow: { value: new Color() },
};

export const GLOW_N = 256; export const GLOW_CELL = 1.75;
/** 路燈：最近 8 盞逐一算（方向正確），其他的畫在一張跟著走的光斑圖裡 */
export const LIGHTS = `
  uniform float uLamp, uWet; uniform vec4 uLamps[${LAMPS}]; uniform sampler2D tGlow; uniform vec3 uGlowAt; uniform vec4 uBeam; uniform vec3 uBeamDir;
  const vec3 SODIUM = vec3(1.0, 0.60, 0.27);
  vec4 glow_map(vec3 p) { vec2 q = (p.xz - uGlowAt.xy) / ${(GLOW_N * GLOW_CELL).toFixed(1)} + 0.5; if (any(lessThan(q, vec2(0.01))) || any(greaterThan(q, vec2(0.99)))) return vec4(0.0); return texture2D(tGlow, q); }
  float glow_at(vec2 g, float y) { if (g.x < 0.002) return 0.0; float up = y - (g.y / g.x + uGlowAt.z); return g.x * smoothstep(9.5, 4.5, up) * smoothstep(-9.0, -3.0, up); }
  vec3 lamp_light(vec3 p, vec3 n) {
    if (uLamp < 0.01) return vec3(0.0); float e = 0.0;
    for (int i = 0; i < ${LAMPS}; i++) { vec3 d = uLamps[i].xyz - p; float r2 = dot(d, d); if (r2 < 900.0) { d /= sqrt(r2); e += uLamps[i].w * (0.18 + 0.82 * max(dot(n, d), 0.0)) * smoothstep(-0.05, 0.4, d.y) * smoothstep(900.0, 250.0, r2) * 82.0 / (14.0 + r2); } }
    e += glow_at(glow_map(p).xy, p.y) * (0.45 + 0.55 * max(n.y, 0.0));
    vec3 c = SODIUM * e; vec3 d = p - uBeam.xyz; float r = length(d) + 1e-4; float k = dot(d / r, uBeamDir);
    c += vec3(1.0, 0.93, 0.80) * uBeam.w * (smoothstep(0.90, 0.985, k) * 15.0 + smoothstep(0.72, 0.95, k) * 1.4) / (9.0 + r * r * 0.32) * smoothstep(0.1, 0.9, r) * (0.3 + 0.7 * max(dot(n, -d / r), 0.0));
    return c * uLamp; }
  /** 燈在表面上的反光；路面上會拉成一長條 */
  vec3 lamp_shine(vec3 p, vec3 n, vec3 v, vec2 size, float f0) {
    if (uLamp < 0.01) return vec3(0.0); float e = 0.0; vec3 a = normalize(cross(n, v) + 1e-5), b = cross(a, n);
    for (int i = 0; i < ${LAMPS}; i++) { vec3 d = uLamps[i].xyz - p; float r2 = dot(d, d); vec3 l = d / sqrt(r2); vec3 h = normalize(l - v); vec2 q = vec2(dot(h, a), dot(h, b)) / size; float s = exp(-dot(q, q)) * step(0.0, dot(n, l));
      e += uLamps[i].w * s * (f0 + (1.0 - f0) * pow(1.0 - max(dot(-v, h), 0.0), 5.0)) * smoothstep(-0.05, 0.12, l.y) * 40.0 / (40.0 + r2) / (size.x + 0.02); }
    return SODIUM * e * uLamp; }`;

/** 讓一般材質（腳踏車）也吃得到路燈，加一點手摸過的霧面不均 */
export function lit(m) {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWorld, vLocal;').replace('#include <project_vertex>', '#include <project_vertex>\n\n#ifdef USE_INSTANCING\nvWorld = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;\n#else\nvWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;\n#endif\nvLocal = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vWorld, vLocal; uniform sampler2D tNoise;${LIGHTS}`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nfloat smudge = texture2D(tNoise, vLocal.xz * 1.7 + vLocal.y * 1.3).r; roughnessFactor = clamp(roughnessFactor * (0.75 + 0.5 * smudge), 0.08, 1.0); diffuseColor.rgb *= 0.92 + 0.14 * smudge;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        { vec3 wn = inverseTransformDirection(normal, viewMatrix); vec3 v = normalize(vWorld - cameraPosition); float g = 0.04 + roughnessFactor * 0.35;
          totalEmissiveRadiance += lamp_light(vWorld, wn) * diffuseColor.rgb * (1.0 - 0.65 * metalnessFactor) * 0.75 + lamp_shine(vWorld, wn, v, vec2(g), mix(0.04, 0.6, metalnessFactor)) * mix(vec3(1.0), diffuseColor.rgb, metalnessFactor) * 0.25; }`);
  };
  m.customProgramCacheKey = () => 'lit'; return m;
}

/** 每層一張 1024（平板 512）；顏色層的透明度給補丁、人孔蓋用，法向層的藍色是粗糙度 */
async function stack(kind, layers, size, tag) {
  const all = new Uint8Array(size * size * 4 * layers); let next = 0;
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d', { willReadFrequently: true });
  const work = async () => {
    while (next < layers) {
      const i = next++; const img = new Image(); img.src = url(`tex/${i}${kind}${tag}.webp`); await img.decode();
      g.clearRect(0, 0, size, size); g.drawImage(img, 0, 0, size, size); all.set(g.getImageData(0, 0, size, size).data, i * size * size * 4);
    }
  };
  await Promise.all([work(), work(), work(), work(), work(), work()]);
  const t = new DataArrayTexture(all, size, size, layers);
  t.format = RGBAFormat; t.colorSpace = kind === 'c' ? SRGBColorSpace : NoColorSpace; t.wrapS = t.wrapT = RepeatWrapping;
  t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true; t.anisotropy = tag ? 6 : 12; t.needsUpdate = true;
  return t;
}

const LINES = ['歡迎光臨', '服務親切', '專業技術', '老字號', '品質保證', '現場服務'];
const WORDS = ['早餐店', '機車行', '五金百貨', '眼鏡行', '飲料', '自助餐', '文具行', '理髮', '水電行', '牙醫', '麵店', '小吃部',
  '便當', '藥局', '電器行', '服飾', '鐘錶', '水果行', '麵包', '咖啡', '洗衣店', '汽車美容', '肉圓', '爌肉飯',
  '中藥行', '書局', '影印', '手機維修', '檳榔', '香舖', '輪胎行', '滷味', '豆花', '鎖印', '花店', '寵物',
  '補習班', '美髮', '家具行', '涼麵', '茶行', '佛具', '傳統小吃', '碗粿', '旅社', '診所', '運動用品', '彩券'];

/** 招牌文字：左半橫式 4 欄 24 列（只用前 12 列），右下半直式 24 欄 2 列。只寫行業，不是真的店名 */
function sign_texture(size) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, size, size);
  g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
  WORDS.forEach((w, n) => {
    const face = n % 3 === 0 ? '"BiauKai","DFKai-SB","Kaiti TC",serif' : '"PingFang TC","Noto Sans TC","Microsoft JhengHei",sans-serif';
    const cw = size / 4; const ch = size / 24;
    const px = Math.min(ch * 0.62, (cw * 0.9) / w.length);
    g.font = `800 ${px}px ${face}`;
    [...w].forEach((s, i) => g.fillText(s, (n % 4 + 0.5) * cw + (i - (w.length - 1) / 2) * Math.min(cw * 0.92 / w.length, px * 1.45), (Math.floor(n / 4) + 0.41) * ch));
    // 底下一行小字
    g.font = `600 ${ch * 0.17}px "PingFang TC","Noto Sans TC",sans-serif`; const y = (Math.floor(n / 4) + 0.85) * ch; const x = (n % 4 + 0.5) * cw;
    [...LINES[(n * 5) % LINES.length]].forEach((s, i, a) => g.fillText(s, x + (i - (a.length - 1) / 2) * ch * 0.3, y)); for (const e of [-1, 1]) g.fillRect(x + e * ch * 1.15 - ch * 0.35, y - ch * 0.012, ch * 0.7, ch * 0.024);
    const vw = size / 24; const vh = size / 8;
    const vp = Math.min(vw * 0.8, (vh * 0.94) / w.length);
    g.font = `800 ${vp}px ${face}`;
    [...w].forEach((s, i) => g.fillText(s, (n % 24 + 0.5) * vw, size / 2 + (Math.floor(n / 24)) * size / 4 + size / 8 + (i - (w.length - 1) / 2) * Math.min(size / 4 * 0.94 / w.length, vp * 1.3)));
  });
  const t = new CanvasTexture(c);
  t.colorSpace = NoColorSpace; t.anisotropy = 8;
  return t;
}

function noise_texture() {
  const n = 256; const a = new Float32Array(n * n); let amp = 1;
  let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let f = 4; f <= 128; f *= 2, amp *= 0.62) {
    const g = Float32Array.from({ length: f * f }, rnd);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const [u, v] = [x * f / n, y * f / n]; const [i, j] = [Math.floor(u), Math.floor(v)];
      const s = (t) => t * t * (3 - 2 * t); const [p, q] = [s(u - i), s(v - j)];
      const at = (a1, b1) => g[((j + b1) % f) * f + (i + a1) % f];
      a[y * n + x] += amp * ((at(0, 0) * (1 - p) + at(1, 0) * p) * (1 - q) + (at(0, 1) * (1 - p) + at(1, 1) * p) * q - 0.5);
    }
  }
  const t = new DataTexture(Uint8Array.from(a, (v) => Math.max(0, Math.min(255, 128 + v * 110))), n, n, RedFormat);
  t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

export async function prepare(world, small) {
  const [size, tag] = small ? [512, 's'] : [1024, '']; const n = world.layers.length;
  [shared.tColor.value, shared.tNormal.value] = await Promise.all([stack('c', n, size, tag), stack('n', n, size, tag)]);
  shared.tSign.value = sign_texture(small ? 2048 : 4096);
  shared.tNoise.value = noise_texture(); shared.tRoom.value = room_texture(small ? 1024 : 2048);
  const m = new DataTexture(new Uint8Array(world.nx * world.ny), world.nx, world.ny, RedFormat);
  m.minFilter = m.magFilter = NearestFilter; m.unpackAlignment = 1; m.needsUpdate = true;
  shared.tMask.value = m;
}

/** 霧：越遠越像天邊的顏色，朝太陽的方向暖一點 */
export const FOG = `
  #ifdef USE_FOG
    float hz = 1.0 - exp(-pow(max(vFogDepth * fogDensity, 0.0), 1.25));
    vec3 vd = normalize(vWorld - cameraPosition);
    vec3 hc = uHaze + uSunGlow * pow(max(dot(vd, uSunDir), 0.0), 6.0);
    gl_FragColor.rgb = mix(gl_FragColor.rgb, hc, hz);
  #endif`;

export function city_material({ far = false, walk = false } = {}) {
  const m = new MeshStandardMaterial({ roughness: 1, metalness: 0 });
  m.customProgramCacheKey = () => `city${far}${walk}`;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      attribute vec4 acol; attribute vec4 apar;
      varying vec4 vCol; varying vec2 vTex; varying vec3 vWorld; varying vec3 vNor; flat varying ivec2 vPar;
      uniform float uTime; uniform sampler2D tMask;
      ${walk ? 'attribute vec2 aStep;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
      vCol = acol; vPar = ivec2(apar.xy + 0.5); vTex = uv / 1024.0;
      ${walk ? `{ float ph = sin(aStep.x); float side = sign(position.z);
        float leg = max(0.0, 0.92 - position.y) * smoothstep(0.0, 0.05, abs(position.z));
        transformed.x += leg * ph * side * 0.62 * aStep.y; transformed.y += leg * leg * 0.10 * aStep.y * max(0.0, -ph * side);
        float arm = smoothstep(0.17, 0.22, abs(position.z)) * smoothstep(0.75, 0.85, position.y) * max(0.0, 1.38 - position.y);
        transformed.x -= arm * ph * side * 0.5 * aStep.y; }` : ''}
      vec4 wp = vec4(transformed, 1.0); vec3 wn = objectNormal;
      #ifdef USE_INSTANCING
        wp = instanceMatrix * wp; wn = mat3(instanceMatrix) * wn;
      #endif
      vWorld = (modelMatrix * wp).xyz; vNor = wn;
      ${far ? 'if (texelFetch(tMask, ivec2(uv + 0.5), 0).r > 0.5) transformed = vec3(0.0, -9e4, 0.0);' : ''}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      precision highp sampler2DArray;
      varying vec4 vCol; varying vec2 vTex; varying vec3 vWorld; varying vec3 vNor; flat varying ivec2 vPar;
      uniform sampler2DArray tColor, tNormal; uniform sampler2D tSign, tNoise, tRoom;
      uniform float uWindow, uSign, uMark; uniform vec3 uHaze, uSunDir, uSunGlow;${LIGHTS}
      const float GAIN = 2.2; const vec3 TAR = vec3(0.2);
      vec3 tar(vec2 p, out vec2 uv, out float crack) { // 柏油：兩種大小疊起來，看不出重複；有些路段有裂縫
        uv = vec2(p.x, -p.y) / 3.0; vec2 far_uv = mat2(0.8, 0.6, -0.6, 0.8) * uv * 0.31;
        crack = smoothstep(0.52, 0.6, texture2D(tNoise, p * 0.011 + 0.3).r);
        vec3 a = texture(tColor, vec3(uv, 1.0)).rgb * GAIN; vec3 b = texture(tColor, vec3(far_uv, 1.0)).rgb * GAIN; vec3 c = texture(tColor, vec3(uv * 0.75, 2.0)).rgb * GAIN;
        return mix(a, c, crack) * mix(vec3(1.0), b, 0.3) * mix(0.72, 0.98, texture2D(tNoise, p * 0.027).r); }
      float h31(vec3 p);
      // 玻璃後面的房間：不是真的模型，是照視線算打到哪面牆，所以走動時會有深度
      vec3 room(vec2 uv, bool shop, float id, float lit, out float mirror) {
        vec3 n = normalize(vNor), v = normalize(vWorld - cameraPosition); vec3 right = normalize(cross(-n, vec3(0.0, 1.0, 0.0)));
        vec3 R = shop ? vec3(2.2, 2.9, 4.0) : vec3(1.7, 2.7, 3.0); vec3 p = shop ? vec3((uv.x - 0.5) * 4.3, uv.y * 2.72 + 0.05, 0.0) : vec3((uv.x - 0.5) * 1.75, 0.85 + uv.y * 1.45, 0.0);
        vec3 d = vec3(dot(v, right), v.y, max(-dot(v, n), 0.02)); d.xy += step(abs(d.xy), vec2(1e-4)) * 1e-4;
        vec3 far = vec3(sign(d.x) * R.x, d.y > 0.0 ? R.y : 0.0, R.z); vec3 k = (far - p) / d; float m = min(k.x, min(k.y, k.z)); vec3 q = p + d * m;
        vec2 cell = vec2(mod(id, 4.0), floor(id / 4.0)); vec2 grid = vec2(4.0, 12.0); float row = shop ? 0.0 : 6.0;
        vec3 paint = shop ? mix(vec3(0.78, 0.77, 0.72), vec3(0.62, 0.72, 0.74), step(0.5, fract(id * 0.37))) : mix(vec3(0.72, 0.68, 0.58), vec3(0.6, 0.66, 0.68), step(0.6, fract(id * 0.61)));
        vec3 c; vec2 in_uv = clamp(vec2(q.x / R.x * 0.5 + 0.5, q.y / R.y), 0.012, 0.988);
        if (m == k.z) c = textureLod(tRoom, (vec2(cell.x, row + cell.y) + in_uv) / grid, 1.0).rgb;
        else if (m == k.y) { if (d.y > 0.0) { vec2 g = abs(fract(vec2(q.x * 0.6 + 0.5, q.z * 0.55)) - 0.5); c = paint * 0.85 + (shop ? 2.2 : 0.6) * lit * step(max(g.x * 0.45, g.y), 0.13); } else c = vec3(0.42, 0.38, 0.33) * (0.85 + 0.15 * step(0.5, fract((floor(q.x * 2.0) + floor(q.z * 2.0)) * 0.5))); }
        else { c = paint * 0.8; if (shop) c = mix(c, textureLod(tRoom, (vec2(mod(cell.x + 1.0, 4.0), cell.y) + clamp(vec2(q.z / R.z, q.y / R.y), 0.012, 0.988)) / grid, 1.0).rgb, 0.85); }
        c *= mix(1.0, 0.45, q.z / R.z * (1.0 - lit)) * (0.65 + 0.35 * smoothstep(0.0, 0.5, min(q.y, R.y - q.y)));
        float z1 = shop ? 1.1 + fract(id * 0.71) * 0.7 : 0.1; vec3 f = p + d * (z1 / d.z);
        if (abs(f.x) < R.x && f.y > 0.0 && f.y < R.y) { vec4 g = textureLod(tRoom, (vec2(cell.x, row + 3.0 + cell.y) + clamp(vec2(f.x / R.x * 0.5 + 0.5, f.y / R.y), 0.01, 0.99)) / grid, 1.0); c = mix(c, g.rgb * (shop ? 0.9 : 1.0), g.a); }
        mirror = 0.04 + 0.96 * pow(1.0 - clamp(d.z, 0.0, 1.0), 5.0); return c; }
      float h31(vec3 p) { return fract(sin(dot(p, vec3(12.99, 78.23, 37.72))) * 43758.55); }`)
      .replace('#include <map_fragment>', `
      int layer = vPar.x; int kind = vPar.y;
      vec3 base = vCol.rgb * vCol.rgb; vec3 wn = normalize(vNor);
      ${far ? '' : `vec2 uvs = kind == 7 ? vec2(0.0) : vTex; int bump = layer; float bumpy = 1.0;
      vec4 tx = texture(tColor, vec3(uvs, float(max(layer - 1, 0))));
      if (layer == 2) { vec2 road_uv; float crack; vec3 road = tar(vWorld.xz, road_uv, crack);
        if (kind == 11) { base = mix(base * road, tx.rgb * GAIN, tx.a); if (tx.a < 0.5) { uvs = road_uv; bump = 2; } }
        else if (kind == 12) { float wear = texture2D(tNoise, vWorld.xz * 0.35).r * 0.55 + texture2D(tNoise, vWorld.xz * 2.7).r * 0.45; float worn = smoothstep(0.53, 0.72, wear + (0.55 - road.g * 0.5) * 0.25); base = mix(base * mix(vec3(1.0), road, 0.35), TAR * road, worn * 0.85); uvs = road_uv; bumpy = 0.6; }
        else { base *= road; uvs = road_uv; if (crack > 0.5) { uvs *= 0.75; bump = 3; } }
      } else if (kind == 11) { vec2 road_uv; float crack; vec3 road = tar(vWorld.xz, road_uv, crack); base = mix(base * road, tx.rgb * GAIN, tx.a); }
      else if (layer > 0) base *= tx.rgb * GAIN;`}
      vec2 grime = abs(wn.y) > 0.7 ? vWorld.xz * 0.045 : vec2((vWorld.x + vWorld.z) * 0.12, vWorld.y * 0.035);
      float dirt = texture2D(tNoise, grime).r; float spot = texture2D(tNoise, vWorld.xz * 0.21 + vWorld.y * 0.13).r;
      if (kind == 0) base *= mix(0.84, 1.1, smoothstep(0.25, 0.75, dirt)) * mix(0.93, 1.05, spot);
      ${far ? '' : `if (kind == 0 && layer > 0 && abs(wn.y) < 0.3) { vec2 along = normalize(vec2(-wn.z, wn.x) + 1e-5); vec2 su = vec2(dot(vWorld.xz, along) / 3.7, vWorld.y / 5.3);
        float run = texture(tColor, vec3(su, 4.0)).g * texture(tColor, vec3(su * vec2(0.43, 0.37) + 0.37, 4.0)).g; base *= mix(vec3(1.0), vec3(run) * vec3(1.0, 0.985, 0.95) + vec3(0.02, 0.015, 0.0), smoothstep(0.3, 0.65, dirt) * 0.85); }`}
      float grass = wn.y > 0.5 && (kind == 0 || kind == 10) ? smoothstep(0.004, 0.03, base.g - max(base.r, base.b)) : 0.0;
      if (grass > 0.0) { float g1 = texture2D(tNoise, vWorld.xz * 0.9).r, g2 = texture2D(tNoise, vWorld.xz * 0.08).r; base = mix(base, max(base, vec3(0.075, 0.105, 0.04)), grass); ${far ? '' : 'if (kind == 0) { vec3 blade = texture(tColor, vec3(vec2(vWorld.x, -vWorld.z) / 2.6, 3.0)).rgb * GAIN; base = mix(base, dot(vCol.rgb * vCol.rgb, vec3(0.33)) * vec3(0.95, 1.25, 0.5) * blade * 0.9, grass); }'} base *= mix(vec3(1.0), vec3(1.5, 1.6, 1.1) * mix(0.5, 1.5, smoothstep(0.2, 0.8, g1)) * mix(0.75, 1.3, g2), grass); }
      float pud = 0.0; // 剛下過雨：整片路面變深、低窪處積水
      if (uWet > 0.0 && wn.y > 0.9 && (layer == 2 || kind == 11 || kind == 12)) { float w1 = texture2D(tNoise, vWorld.xz * 0.021 + 0.17).r * 0.6 + texture2D(tNoise, vWorld.xz * 0.11).r * 0.4; pud = smoothstep(0.49, 0.57, w1) * uWet; base *= mix(1.0, 0.62, uWet) * mix(1.0, 0.45, pud); }
      vec3 glow = vec3(0.0);
      ${far ? 'if (kind == 1) glow = vec3(0.0);' : `if (kind == 7) {
        float ink = texture2D(tSign, vTex).r; float lum = dot(vCol.rgb, vec3(0.3, 0.6, 0.1));
        vec3 dark = vCol.g > 0.7 && vCol.b < 0.5 ? vec3(0.42, 0.02, 0.01) : (h31(floor(vCol.rgb * 40.0)) > 0.5 ? vec3(0.02, 0.05, 0.25) : vec3(0.45, 0.02, 0.02));
        base = mix(base, lum > 0.62 ? dark : vec3(0.95, 0.92, 0.82), ink);
      }
      float cell = h31(floor(vWorld / vec3(3.1, 3.2, 3.1)));
      if (kind == 1) glow = vec3(1.0, 0.68, 0.34) * uWindow * step(0.52, cell) * (0.35 + 0.65 * fract(cell * 17.0));
      else if (kind == 2) glow = vec3(0.92, 0.95, 1.0) * uWindow * 0.75 * step(0.3, cell);
      else if (kind == 3 || kind == 7) glow = base * uSign * step(0.25, cell);
      else if (kind == 4) glow = vec3(1.0, 0.82, 0.55) * uLamp * 5.0;
      else if (kind == 5) glow = vec3(1.0, 0.09, 0.05) * 2.2;
      else if (kind == 6) glow = vec3(0.05, 1.0, 0.45) * 1.8;
      if (kind == 1 || kind == 2 || kind == 8) base *= 0.45;
      if (kind == 8) { vec3 v = normalize(vWorld - cameraPosition); vec3 r = reflect(v, wn); float f = pow(1.0 - clamp(-dot(v, wn), 0.0, 1.0), 2.0); // 玻璃映著天空和對街
        float street = smoothstep(0.02, 0.16, r.y + (texture2D(tNoise, r.xz * 0.35).r - 0.5) * 0.35); glow = uHaze * vec3(0.7, 0.9, 1.08) * (0.012 + 0.26 * f + 0.05 * smoothstep(0.1, 0.7, r.y)) * mix(0.2, 1.0, street); }
      if (kind == 13 || kind == 14) { bool shop = kind == 13; float id = floor(vCol.r * 16.0); float on = step(shop ? 0.12 : 0.45, fract(id * 0.618 + cell * 0.6)); float mirror; vec3 c = room(vTex, shop, id, on, mirror);
        vec3 warm = shop ? vec3(1.0, 0.95, 0.86) : mix(vec3(1.0, 0.72, 0.42), vec3(0.92, 0.96, 1.0), step(0.55, fract(cell * 9.0)));
        base = vec3(0.012, 0.016, 0.017); glow = c * (1.0 - mirror) * (vec3(shop ? 0.30 + 0.3 * on : 0.17) * max(1.0 - uWindow * 0.75, 0.05) + warm * on * uWindow * (shop ? 0.95 : 0.6)); }`}
      if (uLamp > 0.01) { glow += base * lamp_light(vWorld, wn); if (uWet > 0.0 && wn.y > 0.9 && (layer == 2 || kind == 11 || kind == 12)) glow += lamp_shine(vWorld, vec3(0.0, 1.0, 0.0), normalize(vWorld - cameraPosition), mix(vec2(0.07, 0.24), vec2(0.022, 0.075), pud), 0.03) * uWet * mix(0.35, 1.0, pud) * (0.55 + 0.9 * texture2D(tNoise, vWorld.xz * 1.3).r); }
      diffuseColor.rgb = base;`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor = clamp(vCol.a, 0.06, 1.0); ${far ? '' : 'if (layer > 0 && kind != 7) roughnessFactor = clamp(roughnessFactor * mix(1.0, texture(tNormal, vec3(uvs, float(bump - 1))).b * 2.0, 0.8), 0.12, 1.0);'} roughnessFactor = mix(roughnessFactor, 0.07, pud);`)
      .replace('#include <normal_fragment_maps>', far ? '' : `if (layer > 0 && kind != 7 && vFogDepth < 70.0) {
        vec3 q0 = dFdx(-vViewPosition); vec3 q1 = dFdy(-vViewPosition); vec2 s0 = dFdx(uvs); vec2 s1 = dFdy(uvs);
        vec3 a = cross(q1, normal); vec3 b = cross(normal, q0);
        vec3 T = a * s0.x + b * s1.x; vec3 B = a * s0.y + b * s1.y; float det = max(dot(T, T), dot(B, B));
        if (det > 1e-16) { vec3 nm = vec3(texture(tNormal, vec3(uvs, float(bump - 1))).xy * 2.0 - 1.0, 1.0);
          nm.xy *= (1.0 - 0.93 * pud) * bumpy * 1.1 * smoothstep(70.0, 25.0, vFogDepth); float k = inversesqrt(det); normal = normalize(T * nm.x * k + B * nm.y * k + normal * nm.z); }
      }`)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += glow;')
      .replace('#include <opaque_fragment>', `#include <opaque_fragment>${FOG}\n gl_FragColor.a = 1.0 - uMark * pud;`).replace('#include <fog_fragment>', '');
    // 騎樓裡和地面附近少一點天光，看起來才有重量
    s.fragmentShader = s.fragmentShader.replace('#include <aomap_fragment>', `
      float shade = wn.y < -0.5 ? 0.42 : 1.0; reflectedLight.indirectDiffuse *= shade; reflectedLight.indirectSpecular *= kind == 8 || kind == 1 || kind == 2 ? 1.25 : shade * 0.6;`);
  };
  return m;
}

