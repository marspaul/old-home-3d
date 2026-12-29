// 彰化美食地圖騎車版：載入 food/build.py 產生的場景，騎腳踏車照導覽逛 20 家店。
import {
  ACESFilmicToneMapping, CanvasTexture, Color, DirectionalLight, Fog, HemisphereLight, MathUtils, Mesh, MeshBasicMaterial, PCFShadowMap, LineBasicMaterial, LineSegments,
  PerspectiveCamera, RepeatWrapping, Scene, Texture, ClampToEdgeWrapping, DataTexture, RedFormat, LinearFilter, LinearMipmapLinearFilter, SRGBColorSpace, Sprite, SpriteMaterial, Vector3, WebGLRenderer, BufferGeometry, BufferAttribute,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { create_bike } from '../../ride_web/src/bike.js';
import { create_post } from '../../ride_web/src/post.js';
import { create_sky } from '../../ride_web/src/sky.js';
import { lit, shared } from '../../ride_web/src/material.js';
import { create_blocked, create_ground, create_nav, follow } from './nav.js';
import { create_props } from './props.js';
import { autopilot, step } from './ride.js';

const $ = (id) => document.getElementById(id);
const { sin, cos, atan2, hypot, abs, min, max, PI } = Math;
const clamp = MathUtils.clamp; const wrap = (a) => atan2(sin(a), cos(a));
const ask = new URLSearchParams(location.search);
const coarse = ask.has('touch') || matchMedia('(pointer: coarse)').matches; const small = ask.get('q') === 'low' || (coarse && ask.get('q') !== 'high');
document.body.classList.toggle('coarse', coarse);
const BASE = `${import.meta.env.BASE_URL}world/`;

// ---- 畫面 ----
const renderer = new WebGLRenderer({ canvas: $('view'), antialias: !small, powerPreference: 'high-performance' });
renderer.toneMapping = ACESFilmicToneMapping; renderer.outputColorSpace = SRGBColorSpace; renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
renderer.setPixelRatio(min(devicePixelRatio || 1, small ? 1.5 : 2));
const scene = new Scene(); const camera = new PerspectiveCamera(64, 1, 0.15, 1600);
const sun = new DirectionalLight('#fff3e2', 2.6); sun.castShadow = true; const SH = small ? 45 : 80;
sun.shadow.mapSize.setScalar(small ? 2048 : 4096); Object.assign(sun.shadow.camera, { left: -SH, right: SH, top: SH, bottom: -SH, near: 1, far: 500 }); sun.shadow.bias = -0.00012; sun.shadow.normalBias = 0.06;
const hemi = new HemisphereLight('#dfeaf2', '#8a8274', 0.45); scene.add(sun, sun.target, hemi);
// 天空、環境光、接觸陰影和光暈都借用騎車版（ride_web）的寫法，看起來一致
const sky = create_sky(renderer); scene.add(sky.mesh); shared.tNoise.value = noise_texture();
const post = small ? null : create_post(renderer, scene, camera); shared.uMark.value = 0;
const TIMES = {
  day: { label: '白天', sun: [-0.55, 0.72, 0.42], sunColor: '#fff0d8', sunPower: 3.6, top: '#3f7fc0', mid: '#9cc4e2', low: '#d9e6ea', ambient: 1.0, hemi: 0.45, exposure: 1.0, signs: 0.35, bloom: 0.08, lamps: 0 },
  dusk: { label: '黃昏', sun: [-0.9, 0.21, 0.42], sunColor: '#ffa05c', sunPower: 3.8, top: '#5877ab', mid: '#dcae93', low: '#ffcf96', ambient: 1.1, hemi: 0.5, exposure: 1.25, signs: 1.0, bloom: 0.24, lamps: 0.35 },
  night: { label: '夜晚', sun: [-0.5, 0.75, 0.62], sunColor: '#9aa8cc', sunPower: 0.35, top: '#070a12', mid: '#14151f', low: '#46342b', ambient: 3.0, hemi: 0.4, exposure: 1.25, signs: 2.4, bloom: 0.5, lamps: 1 },
};
let time = 'day'; const sun_dir = new Vector3();
const sign_mats = [];
function set_time(name) {
  time = name; const t = TIMES[name]; scene.fog = new Fog(t.low, 140, name === 'night' ? 600 : 1300);
  sun_dir.set(...t.sun).normalize(); sun.color.set(t.sunColor); sun.intensity = t.sunPower; hemi.intensity = t.hemi; hemi.color.set(t.mid); renderer.toneMappingExposure = t.exposure;
  scene.environment = sky.set(t, sun_dir); scene.environmentIntensity = t.ambient;
  for (const m of sign_mats) m.emissiveIntensity = t.signs; $('b_time').textContent = t.label;
}
function noise_texture() {   // 跟 ride_web/src/material.js 同一個做法：幾層平滑雜訊疊起來
  const n = 256; const a = new Float32Array(n * n); let amp = 1; let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let f = 4; f <= 128; f *= 2, amp *= 0.62) {
    const g = Float32Array.from({ length: f * f }, rnd);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const u = x * f / n; const v = y * f / n; const i = Math.floor(u); const j = Math.floor(v); const sm = (t) => t * t * (3 - 2 * t); const p = sm(u - i); const q = sm(v - j);
      const at = (a1, b1) => g[((j + b1) % f) * f + (i + a1) % f];
      a[y * n + x] += amp * ((at(0, 0) * (1 - p) + at(1, 0) * p) * (1 - q) + (at(0, 1) * (1 - p) + at(1, 1) * p) * q - 0.5);
    }
  }
  const t = new DataTexture(Uint8Array.from(a, (v) => Math.max(0, Math.min(255, 128 + v * 110))), n, n, RedFormat);
  t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
/** 牆面、路面加一層照世界座標的髒污：深淺不一、牆腳比較黑，同一張貼圖重複才不明顯 */
function grime(m) {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.tNoise = shared.tNoise;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform sampler2D tNoise;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        { float n1 = texture2D(tNoise, vW.xz * 0.013 + vW.y * 0.004).r, n2 = texture2D(tNoise, vW.xz * 0.11 + vW.y * 0.05).r;
          float dirt = mix(0.78, 1.06, n1) * mix(0.9, 1.04, n2);
          vec3 nw = normalize(cross(dFdx(vW), dFdy(vW)));
          if (abs(nw.y) < 0.5) dirt *= mix(0.74, 1.0, smoothstep(-0.2, 1.6, fract(vW.y / 3.2) * 3.2));
          diffuseColor.rgb *= dirt; }`);
  };
  m.customProgramCacheKey = () => 'grime';
}

// ---- 狀態 ----
const me = { x: 0, y: 0, z: 0, yaw: 0, v: 0, steer: 0, lean: 0, pitch: 0, dist: 0 };
const state = { riding: false, first: ask.get('v') === '1', auto: false, target: null, path: null, hint: 0, reroute: 0, cam: null, landmark: null };
const input = { keys: new Set(), x: 0, go: false, brake: false };
let w; let nav; let ground; let blocked; let props; let bike; let route_mesh; let pins = [];
const visited = new Set(JSON.parse(localStorage.getItem('food.visited') || '[]'));
const save = () => { try { localStorage.setItem('food.visited', JSON.stringify([...visited])); } catch { /* 無痕模式 */ } };

// ---- 載入 ----
async function load() {
  const go = $('go');
  const progress = (k) => { go.textContent = `載入中 ${Math.round(k * 100)}%`; };
  w = await (await fetch(`${BASE}world.json`, { cache: 'no-cache' })).json();
  const v = `?v=${w.version}`;
  const raw = await (await fetch(`${BASE}blocked.bin${v}`)).arrayBuffer(); const b = new Uint8Array(raw);
  const bits = b[0] === 0x1f && b[1] === 0x8b ? new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()) : b;
  nav = create_nav(w); ground = create_ground(w.ground); blocked = create_blocked(w.blocked, bits);
  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  // 場景分成 800 公尺見方的幾個檔：車站附近的先載，載完那幾塊就可以出發，其他的在背景接著載
  const st = w.landmarks.find((m) => m.name === '臺鐵彰化車站');
  const dist = (c) => hypot(max(c.box[0] - st.x, 0, st.x - c.box[2]), max(c.box[1] - st.y, 0, st.y - c.box[3]));
  const chunks = [...w.chunks].sort((a, b) => dist(a) - dist(b)); const total = chunks.reduce((s, c) => s + c.mb, 0); let got = 0;
  const one = (c) => new Promise((ok, bad) => loader.load(`${BASE}${c.file}${v}`, (g) => { got += c.mb; progress(got / total); add(g.scene); ok(); }, undefined, bad));
  const first = chunks.filter((c) => dist(c) < 300);
  await Promise.all(first.map(one));
  later = Promise.all(chunks.filter((c) => !first.includes(c)).map(one));
  props = create_props(scene, w, lit);
  bike = create_bike(small); scene.add(bike.root);
  make_pins(); make_lists();
  set_time('day');
  go.disabled = false; go.textContent = '出發！';
  later.then(() => { go.textContent = go.disabled ? go.textContent : '出發！'; });
}
let later = null;
const shared_mats = new Map();
const FLAT = new Set(['ground', 'asphalt', 'white', 'yellow', 'red', 'pavers', 'concrete', 'stamp', 'ballast', 'water', 'floor_tile']);   // 貼在地上的，不投影子
const tex_cache = new Map();
function texture(uri) {
  if (!tex_cache.has(uri)) {
    // 用 fetch 讀成 ImageBitmap：有些頁面不讓 <img> 載檔案，fetch 可以
    const t = new Texture(); t.flipY = false; t.colorSpace = SRGBColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    fetch(`${BASE}${uri}?v=${w.version}`).then((r) => r.blob()).then((b) => createImageBitmap(b)).then((img) => { t.image = img; t.needsUpdate = true; }).catch((e) => console.warn(uri, e));
    if (/signs|stamp/.test(uri)) t.wrapS = t.wrapT = ClampToEdgeWrapping; else t.wrapS = t.wrapT = RepeatWrapping;
    tex_cache.set(uri, t);
  }
  return tex_cache.get(uri);
}
function prepare(m) {
  const kind = m.userData?.kind; const name = m.name;
  // 貼圖不在 glb 裡（壓縮時拿掉了，好讓各塊共用），照材質記的檔名載
  if (m.userData?.tex && !m.map) { m.map = texture(m.userData.tex); if (m.emissive && m.emissive.getHex() !== 0) m.emissiveMap = m.map; m.needsUpdate = true; }
  if (kind === 'sign') { sign_mats.push(m); if (name === 'signs') { m.emissive = new Color('#ffffff'); m.emissiveMap = m.map; } m.emissiveIntensity = TIMES[time].signs; }
  if (['white', 'yellow', 'red', 'stamp'].includes(name)) { m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2; }
  if (m.map) m.map.anisotropy = renderer.capabilities.getMaxAnisotropy();
  if (kind === 'ground') m.vertexColors = true;
  if (m.map && kind !== 'sign' && !['stamp', 'water'].includes(name)) grime(m);
}
function add(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    // 每個檔都有自己一份材質和貼圖：同名的只留第一份
    const same = shared_mats.get(o.material.name);
    if (same && same !== o.material) { o.material.map?.dispose(); o.material.dispose(); o.material = same; }
    if (!same) { shared_mats.set(o.material.name, o.material); prepare(o.material); }
    o.receiveShadow = true; o.castShadow = !FLAT.has(o.material.name);
  });
  scene.add(root);
}

// ---- 店家圖釘：遠遠看得到，騎近了就收起來 ----
function pin_texture(n, name, done) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 300; const g = c.getContext('2d');
  g.fillStyle = done ? '#1f7f6d' : '#b3221c'; g.beginPath(); g.arc(128, 96, 80, 0, 7); g.fill(); g.beginPath(); g.moveTo(70, 150); g.lineTo(186, 150); g.lineTo(128, 236); g.fill();
  g.lineWidth = 10; g.strokeStyle = '#fff'; g.beginPath(); g.arc(128, 96, 80, 0, 7); g.stroke();
  g.fillStyle = '#fff'; g.font = 'bold 84px "PingFang TC","Noto Sans TC",sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(done ? '✓' : String(n), 128, 100);
  g.font = 'bold 34px "PingFang TC","Noto Sans TC",sans-serif'; g.lineWidth = 8; g.strokeStyle = 'rgba(0,0,0,.55)'; const label = name.length > 7 ? name.replace('彰化', '') : name;
  g.strokeText(label, 128, 274); g.fillText(label, 128, 274);
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; return t;
}
const order_of = (i) => w.tour.indexOf(i) + 1;
function make_pins() {
  for (const p of pins) scene.remove(p);
  pins = w.shops.map((s, i) => {
    const sp = new Sprite(new SpriteMaterial({ map: pin_texture(order_of(i), s.name, visited.has(s.id)), depthTest: true, fog: false }));
    sp.center.set(0.5, 0); sp.position.set(s.x, s.z + 9, -s.y); sp.scale.set(7.2, 8.4, 1); sp.userData.i = i; scene.add(sp); return sp;
  });
}

// ---- 清單、出發點 ----
const FROM = [{ id: 'station', name: '彰化車站', note: '照導覽順序逛 20 家，最後騎回老家' }, { id: 'home', name: '老家', note: '從中正路的老家出發，先去最近的一家' }];
let picked = 'station';
function make_lists() {
  const f = $('from'); f.innerHTML = '';
  for (const o of FROM) { const b = document.createElement('button'); b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', String(o.id === picked)); b.innerHTML = `${o.name}<small>${o.note}</small>`; b.onclick = () => { picked = o.id; make_lists(); }; f.append(b); }
  const ol = $('shops'); ol.innerHTML = '';
  w.tour.forEach((i, k) => {
    const s = w.shops[i]; const li = document.createElement('li'); const b = document.createElement('button'); if (visited.has(s.id)) b.className = 'done';
    b.innerHTML = `<i>${k + 1}</i><span><b>${s.name}</b><small>${s.dish}｜${s.address.replace('彰化市', '')}</small></span><em>${visited.has(s.id) ? '吃過了' : ''}</em>`;
    b.onclick = () => { aim(i); $('list').hidden = true; }; li.append(b); ol.append(li);
  });
  const src = $('sources'); src.innerHTML = '';
  const urls = [...new Set(w.shops.flatMap((s) => s.sources))];
  for (const u of urls) { const li = document.createElement('li'); const a = document.createElement('a'); a.href = u; a.target = '_blank'; a.rel = 'noopener'; a.textContent = u; li.append(a); src.append(li); }
  $('done').textContent = `已吃 ${w.shops.filter((s) => visited.has(s.id)).length}／${w.shops.length} 家`;
  $('done').textContent = `已吃 ${[...visited].filter((id) => w.shops.some((s) => s.id === id)).length}／${w.shops.length} 家`;
}
function next_target() { const k = w.tour.find((i) => !visited.has(w.shops[i].id)); return k ?? null; }

// ---- 導航 ----
function aim(i) {
  state.target = i; state.hint = 0;
  const goal = i === 'home' ? w.landmarks.find((m) => m.name === '老家') : w.shops[i];
  const node = goal.node; state.path = nav.route(me.x, me.y, goal.x, goal.y, node, (x, y) => !blocked(x, y)); state.goal = goal;
  draw_route(); show_next();
}
function draw_route() {
  if (route_mesh) { scene.remove(route_mesh); route_mesh.geometry.dispose(); }
  const p = state.path; if (!p || p.length < 2) return;
  const pos = []; const uv = []; let acc = 0;
  for (let i = 0; i < p.length; i++) {
    const a = p[max(i - 1, 0)]; const c = p[min(i + 1, p.length - 1)]; const dx = c[0] - a[0]; const dy = c[1] - a[1]; const l = hypot(dx, dy) || 1;
    const nx = -dy / l * 0.85; const ny = dx / l * 0.85; if (i) acc += hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
    for (const s of [1, -1]) { const x = p[i][0] + nx * s; const y = p[i][1] + ny * s; pos.push(x, ground(x, y) + 0.17, -y); uv.push(s > 0 ? 0 : 1, acc / 3); }
  }
  const idx = []; for (let i = 0; i + 1 < p.length; i++) { const k = i * 2; idx.push(k, k + 1, k + 3, k, k + 3, k + 2); }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2)); g.setIndex(idx);
  route_mesh = new Mesh(g, route_mat); route_mesh.frustumCulled = false; route_mesh.renderOrder = 2; scene.add(route_mesh);
}
const route_mat = (() => {
  const c = document.createElement('canvas'); c.width = 64; c.height = 64; const g = c.getContext('2d');
  g.fillStyle = 'rgba(31,170,130,.55)'; g.fillRect(0, 0, 64, 64); g.fillStyle = 'rgba(255,255,255,.95)'; g.beginPath(); g.moveTo(14, 18); g.lineTo(32, 40); g.lineTo(50, 18); g.lineTo(50, 30); g.lineTo(32, 52); g.lineTo(14, 30); g.closePath(); g.fill();
  const t = new CanvasTexture(c); t.wrapS = t.wrapT = RepeatWrapping; t.colorSpace = SRGBColorSpace;
  return new MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, fog: false });
})();
function show_next() {
  const g = state.goal; if (!g) return;
  if (state.target === 'home') { $('next_label').textContent = '20 家都吃完了'; $('next_name').textContent = '騎回老家'; $('next_note').textContent = ''; return; }
  const k = order_of(state.target);
  $('next_label').textContent = `下一站 ${k}／${w.shops.length}`; $('next_name').textContent = g.name; $('next_note').textContent = `${g.dish}｜${g.address.replace('彰化市', '')}`;
}

// ---- 到店 ----
function arrive(i) {
  const s = w.shops[i]; const first = !visited.has(s.id); visited.add(s.id); save();
  $('stamp_no').innerHTML = `第 ${order_of(i)} 站<br>吃過了`; $('a_name').textContent = s.name; $('a_dish').textContent = `招牌：${s.dish}`; $('a_addr').textContent = s.address;
  $('a_src').textContent = s.coord.startsWith('推估') ? '店家位置是照門牌推估的，可能差幾間。' : '位置照 Overture 地點資料。';
  $('arrive').hidden = false; me.v = 0; state.auto = false; $('b_auto').classList.remove('on');
  if (first) { pins[i].material.map = pin_texture(order_of(i), s.name, true); pins[i].material.needsUpdate = true; }
  make_lists();
}
$('a_next').onclick = () => { $('arrive').hidden = true; const n = next_target(); aim(n ?? 'home'); };

// ---- 路牌：經過地標時降下 ----
function sign(name, en) { const g = $('sign'); g.children[0].textContent = name; g.children[1].textContent = en; g.classList.add('show'); clearTimeout(sign.t); sign.t = setTimeout(() => g.classList.remove('show'), 4500); }

// ---- 出發 ----
function start() {
  let at;
  if (picked === 'home') { const h = w.landmarks.find((m) => m.name === '老家'); at = [h.x, h.y]; } else { const s = w.landmarks.find((m) => m.name === '臺鐵彰化車站'); at = [s.x, s.y]; }
  const near = nav.nearest(at[0], at[1], 200, (e) => !['footway', 'path', 'steps'].includes(e.k)); const e = nav.edges[near.edge]; const p = e.pts[near.i]; const q = e.pts[near.i + 1];
  me.x = p[0] + (q[0] - p[0]) * near.t; me.y = p[1] + (q[1] - p[1]) * near.t; me.yaw = atan2(q[1] - p[1], q[0] - p[0]); me.v = 0;
  let target = next_target();
  if (picked === 'home' && target !== null) { let best = 1e9; w.shops.forEach((s, i) => { if (!visited.has(s.id)) { const d = hypot(s.x - me.x, s.y - me.y); if (d < best) { best = d; target = i; } } }); }
  aim(target ?? 'home');
  if (state.path && state.path.length > 2) { const f = follow(state.path, me.x, me.y); me.yaw = f.heading; }
  $('start').hidden = true; $('hud').hidden = false; state.riding = true; state.cam = null;
  sign(picked === 'home' ? '老家' : '彰化車站', picked === 'home' ? 'Home' : 'Changhua Station');
}
$('go').onclick = start;

// ---- 操作 ----
const KEYS = { ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', Space: 'brake' };
addEventListener('keydown', (e) => {
  if (KEYS[e.code]) { input.keys.add(KEYS[e.code]); e.preventDefault(); }
  if (e.code === 'KeyV') toggle_view(); if (e.code === 'KeyT') next_time(); if (e.code === 'KeyR') toggle_auto(); if (e.code === 'KeyL') $('list').hidden = !$('list').hidden;
  if (e.code === 'Enter' && !$('arrive').hidden) $('a_next').click();
});
addEventListener('keyup', (e) => { if (KEYS[e.code]) input.keys.delete(KEYS[e.code]); });
addEventListener('blur', () => input.keys.clear());
const toggle_view = () => { state.first = !state.first; state.cam = null; };
const next_time = () => set_time({ day: 'dusk', dusk: 'night', night: 'day' }[time]);
const toggle_auto = () => { state.auto = !state.auto; $('b_auto').classList.toggle('on', state.auto); };
$('b_view').onclick = toggle_view; $('b_time').onclick = next_time; $('b_auto').onclick = toggle_auto;
$('b_list').onclick = () => { $('list').hidden = false; }; $('l_close').onclick = () => { $('list').hidden = true; };
const hold = (el, on, off) => { el.addEventListener('pointerdown', (e) => { el.setPointerCapture(e.pointerId); el.classList.add('down'); on(); }); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(t, () => { el.classList.remove('down'); off(); }); };
hold($('b_ride'), () => { input.go = true; }, () => { input.go = false; });
hold($('b_brake'), () => { input.brake = true; }, () => { input.brake = false; });
{
  const s = $('stick'); const knob = s.firstElementChild; let id = null;
  const move = (e) => { const r = s.getBoundingClientRect(); const dx = clamp((e.clientX - r.left - r.width / 2) / (r.width / 2), -1, 1); input.x = dx; knob.style.transform = `translateX(${dx * 38}px)`; };
  s.addEventListener('pointerdown', (e) => { id = e.pointerId; s.setPointerCapture(id); move(e); });
  s.addEventListener('pointermove', (e) => { if (e.pointerId === id) move(e); });
  for (const t of ['pointerup', 'pointercancel']) s.addEventListener(t, () => { id = null; input.x = 0; knob.style.transform = ''; });
}
$('done').parentElement.title = '吃過的店記在這台裝置的瀏覽器裡';
$('view').addEventListener('dblclick', () => { if (!state.riding) return; toggle_view(); });
document.querySelector('.keys').textContent = coarse ? '左邊搖桿轉彎，右邊「踩」前進。' : '方向鍵或 WASD 騎車、空白鍵煞車，L 店家清單、V 切換視角、R 自動騎、T 換時段。';

// ---- 物理 ----
function ride(dt) {
  const k = input.keys;
  const ctl = { throttle: k.has('up') || input.go ? 1 : 0, brake: k.has('down') || k.has('brake') || input.brake ? 1 : 0, back: k.has('down'), turn: (k.has('left') ? 1 : 0) - (k.has('right') ? 1 : 0) - input.x };
  if (state.auto && state.path) { const f = autopilot(me, state.path, state.hint); state.hint = f.i; Object.assign(ctl, f.ctl); }
  step(me, ctl, dt, { ground, blocked, hit: props.hit });
}

// ---- 鏡頭 ----
const eye = new Vector3(); const look = new Vector3();
function place_camera(dt) {
  const f = [cos(me.yaw), sin(me.yaw)];
  if (state.first) { eye.set(me.x + f[0] * 0.25, me.z + 1.62, -(me.y + f[1] * 0.25)); look.set(me.x + f[0] * 10, me.z + 1.3 + me.pitch * 10, -(me.y + f[1] * 10)); camera.position.copy(eye); camera.lookAt(look); return; }
  if (state.cam == null) state.cam = me.yaw;
  state.cam += wrap(me.yaw - state.cam) * min(1, dt * 2.6);
  const back = 4.6; const c = [cos(state.cam), sin(state.cam)];
  let ex = me.x - c[0] * back; let ey = me.y - c[1] * back;
  // 鏡頭別鑽進房子：往騎士拉近
  for (let k = 0; k < 6 && blocked(ex, ey); k++) { ex = me.x - c[0] * back * (1 - (k + 1) * 0.15); ey = me.y - c[1] * back * (1 - (k + 1) * 0.15); }
  const ez = max(min(ground(ex, ey), me.z + 1.2) + 0.6, me.z + 2.25);   // 地面格子在高架、路堤旁邊會突然變高，鏡頭別跟著跳上去
  eye.set(ex, ez, -ey); look.set(me.x + c[0] * 5, me.z + 1.25, -(me.y + c[1] * 5));
  camera.position.lerp(eye, state.riding && !state.snap ? min(1, dt * 8) : 1); camera.lookAt(look);
}

// ---- 小地圖 ----
const map = $('map'); const mg = map.getContext('2d'); const MS = coarse ? 112 : 176; const MR = min(2, devicePixelRatio || 1); map.width = map.height = MS * MR;
function draw_map() {
  const reach = 210; const k = MS / 2 / reach; mg.setTransform(MR, 0, 0, MR, 0, 0); mg.clearRect(0, 0, MS, MS);
  mg.save(); mg.beginPath(); mg.arc(MS / 2, MS / 2, MS / 2 - 1, 0, 7); mg.clip(); mg.fillStyle = time === 'night' ? '#22303a' : '#e8e5da'; mg.fillRect(0, 0, MS, MS);
  mg.translate(MS / 2, MS / 2 + 16); mg.rotate(me.yaw - PI / 2); mg.scale(k, -k); mg.translate(-me.x, -me.y); mg.lineCap = mg.lineJoin = 'round';
  const seen = nav.edges.filter((e) => e.pts.some(([x, y]) => abs(x - me.x) < 300 && abs(y - me.y) < 300));
  const line = (p) => { mg.beginPath(); p.forEach((q, i) => (i ? mg.lineTo(q[0], q[1]) : mg.moveTo(q[0], q[1]))); mg.stroke(); };
  mg.strokeStyle = time === 'night' ? '#4d6470' : '#b9b5aa'; for (const e of seen) { mg.lineWidth = e.w + 3; line(e.pts); }
  for (const e of seen) { mg.strokeStyle = ['primary', 'secondary'].includes(e.k) ? '#ffd88a' : time === 'night' ? '#70858f' : '#ffffff'; mg.lineWidth = e.w; line(e.pts); }
  if (state.path) { mg.strokeStyle = '#1f9f7d'; mg.lineWidth = 6; line(state.path); }
  w.shops.forEach((s, i) => { mg.beginPath(); mg.arc(s.x, s.y, (i === state.target ? 9 : 6) / k, 0, 7); mg.fillStyle = visited.has(s.id) ? '#1f7f6d' : '#b3221c'; mg.fill(); mg.lineWidth = 1.5 / k; mg.strokeStyle = '#fff'; mg.stroke(); });
  mg.restore(); mg.fillStyle = '#1f1a17'; mg.strokeStyle = '#fff'; mg.lineWidth = 2; mg.beginPath(); mg.moveTo(MS / 2, MS / 2 + 5); mg.lineTo(MS / 2 + 7, MS / 2 + 24); mg.lineTo(MS / 2, MS / 2 + 19); mg.lineTo(MS / 2 - 7, MS / 2 + 24); mg.closePath(); mg.stroke(); mg.fill();
}

// ---- 每一格 ----
let last = performance.now(); let tick = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = min(0.05, (now - last) / 1000); last = now; if (!w || !bike) return;
  const busy = !$('arrive').hidden || !$('list').hidden;
  if (state.riding && !busy) ride(dt);
  bike.root.position.set(me.x, me.z, -me.y); bike.root.rotation.set(0, me.yaw - PI / 2, 0); bike.root.rotateX(me.pitch);
  bike.pose({ dist: me.v * dt, pedal_turn: (input.go || input.keys.has('up') || state.auto ? me.v * dt * 0.9 : 0), steer: me.steer * 0.6, lean: me.lean, first: state.first });
  if (bike.paint) bike.paint(abs(me.v) * 3.6, time === 'night');
  if (state.riding) place_camera(dt); else idle_camera(now);
  sun.position.set(me.x + sun_dir.x * 150, me.z + sun_dir.y * 150, -me.y + sun_dir.z * 150); sun.target.position.set(me.x, me.z, -me.y);
  if (state.riding) {
    props.update(me.x, me.y);
    // 路線：偏離太遠就重找；離店 8 公尺就算到了
    if (state.path) {
      const f = follow(state.path, me.x, me.y, state.hint); state.hint = f.i;
      const g = state.goal; const d = hypot(g.x - me.x, g.y - me.y);
      const rel = wrap(atan2(g.y - me.y, g.x - me.x) - me.yaw); const turnto = wrap(f.heading - me.yaw);
      $('arrow').style.transform = `rotate(${-turnto}rad)`;
      $('next_note').textContent = state.target === 'home' ? `還有 ${Math.round(f.left)} 公尺` : `${g.dish}｜還有 ${f.left > 1000 ? (f.left / 1000).toFixed(1) + ' 公里' : Math.round(f.left / 10) * 10 + ' 公尺'}`;
      if (f.off > 22 && now - state.reroute > 2500) { state.reroute = now; aim(state.target); }
      if (d < 8 && state.target !== 'home') arrive(state.target);
      else if (d < 10 && state.target === 'home') { sign('到家了', `${(me.dist / 1000).toFixed(1)} km`); state.path = null; draw_route(); $('next_name').textContent = '到家了'; $('next_note').textContent = '20 家都逛完了'; }
      void rel;
    }
    for (const p of pins) { const s = w.shops[p.userData.i]; const d = hypot(s.x - me.x, s.y - me.y); p.visible = d > 14; const sc = clamp(d / 60, 1, 5); p.scale.set(7.2 * sc, 8.4 * sc, 1); }
    if (route_mesh) route_mat.map.offset.y = -now / 900;
    if ((tick++ & 7) === 0) {
      $('street').textContent = nav.street(me.x, me.y); $('kmh').textContent = Math.round(abs(me.v) * 3.6); draw_map();
      for (const m of w.landmarks) { const d = hypot(m.x - me.x, m.y - me.y); if (d < 70 && state.landmark !== m.name) { state.landmark = m.name; sign(m.name, m.en); } }
    }
  }
  if (post) post.render(TIMES[time].bloom); else renderer.render(scene, camera);
}
function resize() { const W = innerWidth; const H = innerHeight; renderer.setSize(W, H, false); camera.aspect = W / H; camera.updateProjectionMatrix(); const r = renderer.getPixelRatio(); post?.resize(Math.round(W * r), Math.round(H * r)); }
addEventListener('resize', resize); resize();
requestAnimationFrame(frame);
window.__food = { scene, me, state, input, get bike() { return bike; }, get ground() { return ground; }, aim: (i) => aim(i), camera, shared_mats, tex_cache, renderer, get w() { return w; }, set_time: (n) => set_time(n) }; // 測試用（test/ 的截圖程式）
load().catch((e) => { console.error(e); $('go').textContent = `載入失敗：${e.message}`; });
// 起始畫面：慢慢繞著彰化車站轉
function idle_camera(now) {
  const s = w.landmarks.find((m) => m.name === '臺鐵彰化車站'); const t = now / 16000; const z = ground(s.x, s.y);
  camera.position.set(s.x + 300 * cos(t), z + 180, -(s.y + 300 * sin(t))); camera.lookAt(s.x + 250, z, -(s.y - 200));
  sun_dir.length() || sun_dir.set(0, 1, 0); me.x = s.x; me.y = s.y; me.z = z;
}
