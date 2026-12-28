import {
  ACESFilmicToneMapping, BackSide, Color, DirectionalLight, Fog, MathUtils, Mesh, PCFShadowMap, PerspectiveCamera,
  PMREMGenerator, PointLight, Raycaster, Scene, ShaderMaterial, SphereGeometry, SpotLight, Vector2, Vector3, WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { load_dogs } from './dogs.js';
import { create_post } from './post.js';
import { TIMES } from './times.js';

const $ = (s) => document.querySelector(s);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const canvas = $('#scene');
const renderer = new WebGLRenderer({ canvas, powerPreference: 'high-performance' });
renderer.toneMapping = ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = PCFShadowMap;
renderer.shadowMap.autoUpdate = false;

const scene = new Scene();
// 遠景地形是 6 公里見方，far 要拉到看得到對角
const camera = new PerspectiveCamera(32, 1, 0.3, 9000);
const controls = new OrbitControls(camera, canvas);
Object.assign(controls, { enableDamping: true, dampingFactor: 0.08, minDistance: 5, maxDistance: 3200, maxPolarAngle: 1.53, zoomToCursor: true });
// 遠處的城市和山淡進天色裡
scene.fog = new Fog('#d5e0e4', 900, 8500);

// 建模時 Z 朝上，網頁是 Y 朝上
const at = (x, y, z) => new Vector3(x, z, -y);
// 從頂樓看過去，八卦山大佛（film/landmarks.py 的 BUDDHA）和國聲電台天線（blender/region.py 的 RADIO）中間
const BUDDHA = at(-228.6, -498.8, 84);
const VIEWS = {
  overview: { pos: at(-55, 57, 54), target: at(5, -3, 2), pull: true, hint: '拖曳旋轉，滾輪或雙指縮放' },
  // 避開中正路上兩支號誌，不然會被燈桿擋住
  front: { pos: at(-2.2, 11.8, 6.6), target: at(2.7, -1, 6.1), fov: 60 },
  balcony: { pos: at(-3.5, 9.5, 9.2), target: at(2.5, -1, 7.9), fov: 42 },
  roof: { pos: at(-23, -21, 25), target: at(3, -9.2, 13.2), pull: true },
  // 跟街景原圖同一個站位
  corner: { pos: at(-18.8, 8.55, 2.5), target: at(2, -3.2, 5.6), fov: 56 },
  walk: { pos: at(-5, 9.2, 1.62), target: at(2.2, -1, 4.2), walk: true, hint: '拖曳轉頭，點地面走過去，也可以用 W A S D' },
  // 站在頂樓樓梯間上面往南看，八卦山大佛在約 580 公尺外的山頂，右邊是國聲電台的天線
  buddha: { pos: at(3.0, -11.0, 18.0), target: BUDDHA, fov: 20, tele: true, sharp: true, far: true, hint: '從頂樓往南看：八卦山大佛在約 580 公尺外，旁邊紅白的是國聲電台的天線' },
  region: { pos: at(260, 640, 420), target: at(-95, -270, 20), fov: 34, pull: true, far: true, sharp: true, hint: '老家在下方，八卦山大佛在山坡上，可以拖曳和縮放' },
};

// 天空球要比所有遠景都遠，不然景深和 AO 讀到的深度會停在天空上
const sky = new Mesh(new SphereGeometry(8600, 32, 20), new ShaderMaterial({
  side: BackSide, depthWrite: false,
  uniforms: { top: { value: new Color() }, mid: { value: new Color() }, low: { value: new Color() } },
  vertexShader: 'varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform vec3 top, mid, low; varying vec3 d;
    void main(){ float h = normalize(d).y;
      vec3 c = mix(low, mid, smoothstep(-0.05, 0.22, h)); c = mix(c, top, smoothstep(0.15, 0.85, h));
      c = mix(c, low * 0.82, smoothstep(0.0, -0.5, h)); gl_FragColor = vec4(c, 1.0); }`,
}));
scene.add(sky);

const sun = new DirectionalLight();
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
Object.assign(sun.shadow.camera, { left: -108, right: 108, top: 92, bottom: -92, near: 1, far: 400 });
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.05;
sun.target.position.set(10, 0, 44);
scene.add(sun, sun.target);

const lamps = [];
const arcade_light = new PointLight('#eaf3ff', 0, 9, 1.8);
arcade_light.position.copy(at(2.2, -2.2, 2.7));
const water_light = new PointLight('#e8f2ff', 0, 10, 1.8);
water_light.position.copy(at(-3.9, -26.0, 2.2));
// 2009 年對面的蛋糕店
const cake_light = new PointLight('#ffd08a', 0, 12, 1.8);
cake_light.position.copy(at(15.3, 15.9, 2.2));
scene.add(arcade_light, water_light, cake_light);

const post = create_post(renderer, scene, camera);
const materials = {};
// 每個年份由哪幾個檔案組成；兩個年份都有的東西放在 y09_16、y16_24
const ERAS = {
  2009: { files: ['y09', 'y09_16'], wall: '#f0e4cd' },
  2016: { files: ['y16', 'y09_16', 'y16_24'], wall: '#e6d6bd' },
  now: { files: ['y24', 'y16_24'] },
};
const files = {}; // 檔名 → 已載入的 { group, solids }
const loading = {};
let solids = [];
const state = { time: 'day', era: 'now', view: 'overview', light: null, yaw: 0, pitch: 0, dirty: 3 };
const envs = {};
let tween = null;
let light_tween = null;
let dogs = null;

const redraw = () => { state.dirty = Math.max(state.dirty, 2); };

function light_params(name) {
  const t = TIMES[name];
  const p = { ...t, sun: new Vector3(...t.sun).normalize() };
  for (const k of ['sunColor', 'top', 'mid', 'low']) p[k] = new Color(t[k]);
  return p;
}

function mix_light(a, b, t) {
  const out = {};
  for (const k of Object.keys(b)) {
    if (typeof b[k] === 'number') out[k] = MathUtils.lerp(a[k], b[k], t);
    else out[k] = a[k].clone().lerp(b[k], t);
  }
  return out;
}

const GLOW = {
  glass_lit_b: ['#ffc777', 1], glass_home: ['#ffb964', 0.62], glass_shop: ['#dff0ff', 0.42], lamp_glow: ['#ffe2ae', 2.2],
  glass_cake: ['#ffc061', 0.8], light_red: ['#ff2a1e', 2], light_green: ['#1fe06a', 2],
  // 遠景：窗和店面的夜燈貼圖在 far.glb 裡，這裡只調顏色和亮度；大佛晚上有投光
  far_shop: ['#ffe4bd', 0.7], buddha: ['#ffcf9a', 0.16], lotus: ['#ffcf7a', 0.12],
};
const FAR_WINDOW = ['#ffd8a0', 0.55];

function apply_light(p) {
  state.light = p;
  for (const k of ['top', 'mid', 'low']) sky.material.uniforms[k].value.copy(p[k]);
  scene.fog.color.copy(p.low).lerp(p.mid, 0.35);
  sun.position.copy(sun.target.position).addScaledVector(p.sun, 190);
  sun.color.copy(p.sunColor);
  sun.intensity = p.sunPower;
  scene.environmentIntensity = p.ambient;
  renderer.toneMappingExposure = p.exposure;
  for (const l of lamps) l.intensity = p.lamps * 420;
  arcade_light.intensity = p.lamps * 26;
  water_light.intensity = state.era === '2009' ? 0 : p.lamps * 22;
  cake_light.intensity = state.era === '2009' ? p.lamps * 12 : 0;
  for (const [name, m] of Object.entries(materials)) {
    const glow = GLOW[name] ?? (name.startsWith('far_wall') ? FAR_WINDOW : null);
    if (glow) {
      m.emissive.set(glow[0]);
      m.emissiveIntensity = glow[1] * (name.startsWith('light_') ? 0.8 : p.windows);
    } else if (name.startsWith('sign_')) {
      m.emissive.copy(m.color);
      // 白底、黃底燈箱本來就亮，少補一點光，字才讀得出來
      const lum = m.color.r * 0.21 + m.color.g * 0.72 + m.color.b * 0.07;
      m.emissiveIntensity = p.signs * (1 - 0.62 * lum);
    }
  }
  dogs?.set_light(MathUtils.clamp(p.sunPower / 3, 0.35, 1));
  renderer.shadowMap.needsUpdate = true;
  redraw();
}

function build_env(name) {
  const p = light_params(name);
  for (const k of ['top', 'mid', 'low']) sky.material.uniforms[k].value.copy(p[k]);
  const s = new Scene();
  s.add(sky);
  const gen = new PMREMGenerator(renderer);
  envs[name] = gen.fromScene(s, 0, 1, 9000).texture;
  gen.dispose();
  scene.add(sky);
}

function set_time(name, instant = calm) {
  state.time = name;
  document.body.dataset.time = name;
  press('button[data-time]', (b) => b.dataset.time === name);
  const to = light_params(name);
  if (instant || !state.light) {
    scene.environment = envs[name];
    light_tween = null;
    apply_light(to);
  } else {
    light_tween = { from: state.light, to, t: 0, dur: 1.4, env: envs[name] };
  }
}

function show_era(name) {
  state.era = name;
  document.body.dataset.era = name;
  const { files: wanted, wall } = ERAS[name];
  solids = [...files.base.solids];
  for (const [file, { group, solids: list }] of Object.entries(files)) {
    if (file === 'base' || file === 'far') continue;
    group.visible = wanted.includes(file);
    if (group.visible) solids.push(...list);
  }
  dogs?.set_era(name);
  // 側牆越早期越白
  const paint = materials.beige_wall;
  paint.userData.now ??= paint.color.clone();
  if (wall) paint.color.set(wall);
  else paint.color.copy(paint.userData.now);
  if (state.light) apply_light(state.light);
}

async function set_era(name) {
  state.want = name;
  press('button[data-era]', (b) => b.dataset.era === name);
  const missing = ERAS[name].files.filter((f) => !files[f]);
  if (missing.length) hint(`載入 ${name} 年的街景中`, true);
  try {
    await load_files(missing);
  } catch (err) {
    console.error(err);
    if (state.want !== name) return;
    state.want = state.era;
    press('button[data-era]', (b) => b.dataset.era === state.era);
    hint('這個年份載入失敗，請再按一次');
    return;
  }
  // 載入時又按了別的年份，就以最後按的為準
  if (state.want !== name) return;
  if (missing.length) hint();
  show_era(name);
}

function press(sel, test) {
  document.querySelectorAll(sel).forEach((b) => b.setAttribute('aria-pressed', String(test(b))));
}

let hint_timer;
function hint(text, stay = false) {
  clearTimeout(hint_timer);
  $('#hint').textContent = text ?? '';
  $('#hint').classList.toggle('on', Boolean(text));
  if (text && !stay) hint_timer = setTimeout(() => $('#hint').classList.remove('on'), 5000);
}

/** 直式螢幕看得比較窄：高處的鏡頭往後拉；街上的往後退會撞進對面房子，改用廣角 */
function fit(v) {
  if (!v.pull || camera.aspect >= 1.2) return v.pos.clone();
  return v.target.clone().add(v.pos.clone().sub(v.target).multiplyScalar(Math.min(1.9, 1.2 / camera.aspect)));
}

function fit_fov(v) {
  const fov = v.fov ?? (v.walk ? 58 : 32);
  if (v.pull) return fov;
  // 望遠的視角在直式螢幕上也要左右看得到約 18 度
  if (v.tele) return Math.max(fov, 2 * MathUtils.radToDeg(Math.atan(Math.tan(MathUtils.degToRad(9)) / camera.aspect)));
  return Math.max(fov, Math.min(74, 2 * MathUtils.radToDeg(Math.atan(0.32 / camera.aspect))));
}

function go(name, instant = calm) {
  const v = VIEWS[name];
  state.view = name;
  press('[data-view]', (b) => b.dataset.view === name);
  hint(v.far && !files.far ? '遠景還在載入，等一下就會出現' : v.hint, v.far && !files.far);
  controls.enabled = false;
  const from = { pos: camera.position.clone(), target: look_target() };
  tween = { from, to: { pos: fit(v), target: v.target.clone() }, t: 0, dur: 1.6, walk: Boolean(v.walk), fov: [camera.fov, fit_fov(v)] };
  if (instant) { tween.t = tween.dur; step_tween(0); }
}

function look_target() {
  return VIEWS[state.view]?.walk && !tween
    ? camera.position.clone().add(camera.getWorldDirection(new Vector3()).multiplyScalar(10))
    : controls.target.clone();
}

const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);

function step_tween(dt) {
  if (light_tween) {
    const l = light_tween;
    l.t = Math.min(l.t + dt, l.dur);
    if (l.t > l.dur / 2) scene.environment = l.env;
    if (l.t >= l.dur) light_tween = null;
    apply_light(mix_light(l.from, l.to, ease(l.t / l.dur)));
  }
  if (!tween) return;
  tween.t = Math.min(tween.t + dt, tween.dur);
  const k = ease(tween.t / tween.dur);
  camera.position.lerpVectors(tween.from.pos, tween.to.pos, k);
  // 中途稍微抬高，避免穿過屋子
  camera.position.y += Math.sin(Math.PI * k) * Math.min(14, tween.from.pos.distanceTo(tween.to.pos) * 0.12);
  controls.target.lerpVectors(tween.from.target, tween.to.target, k);
  camera.fov = MathUtils.lerp(...tween.fov, k);
  camera.updateProjectionMatrix();
  camera.lookAt(controls.target);
  redraw();
  if (tween.t >= tween.dur) {
    const { walk } = tween;
    tween = null;
    controls.enabled = !walk;
    if (walk) {
      const d = camera.getWorldDirection(new Vector3());
      state.yaw = Math.atan2(-d.x, -d.z);
      state.pitch = Math.asin(d.y);
    }
  }
}

// ---- 走在街上 ----
const walking = () => VIEWS[state.view].walk && !tween;
const keys = new Set();
const ray = new Raycaster();
const pointer = { down: false, x: 0, y: 0, moved: 0 };
let walk_to = null;
const BOUNDS = { x: [-42, 64], z: [-38, 126] };

function aim() {
  camera.rotation.set(state.pitch, state.yaw, 0, 'YXZ');
  redraw();
}

function blocked(dir) {
  for (const h of [0.5, 1.3]) {
    ray.set(new Vector3(camera.position.x, h, camera.position.z), dir);
    ray.far = 0.6;
    if (ray.intersectObjects(solids, false).length) return true;
  }
  return false;
}

function try_move(dx, dz) {
  for (const [x, z] of [[dx, 0], [0, dz]]) {
    const len = Math.abs(x + z);
    if (len < 1e-5 || blocked(new Vector3(x / len, 0, z / len))) continue;
    camera.position.x = MathUtils.clamp(camera.position.x + x, ...BOUNDS.x);
    camera.position.z = MathUtils.clamp(camera.position.z + z, ...BOUNDS.z);
  }
}

function step_walk(dt) {
  if (!walking()) return;
  const has = (...k) => k.some((c) => keys.has(c));
  const f = has('KeyW', 'ArrowUp') - has('KeyS', 'ArrowDown');
  const s = has('KeyD') - has('KeyA');
  const turn = has('ArrowLeft') - has('ArrowRight');
  if (turn) { state.yaw += turn * dt * 1.5; aim(); }
  if (f || s) {
    walk_to = null;
    const n = (has('ShiftLeft', 'ShiftRight') ? 6 : 2.8) * dt / Math.hypot(f, s);
    const [sn, cs] = [Math.sin(state.yaw), Math.cos(state.yaw)];
    try_move((-sn * f + cs * s) * n, (-cs * f - sn * s) * n);
    redraw();
  } else if (walk_to) {
    const dx = walk_to.x - camera.position.x;
    const dz = walk_to.z - camera.position.z;
    const d = Math.hypot(dx, dz);
    const n = Math.min(d, 5 * dt);
    const before = camera.position.clone();
    if (d > 0.05) try_move((dx / d) * n, (dz / d) * n);
    if (d <= 0.05 || before.distanceTo(camera.position) < n * 0.2) walk_to = null;
    redraw();
  }
}

canvas.addEventListener('pointerdown', (e) => Object.assign(pointer, { down: true, x: e.clientX, y: e.clientY, moved: 0 }));
addEventListener('pointerup', (e) => {
  if (pointer.down && walking() && pointer.moved < 6 && e.target === canvas) {
    ray.setFromCamera(new Vector2((e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2), camera);
    ray.far = 60;
    const hit = ray.intersectObjects(solids, false)[0];
    if (hit && hit.point.y < 0.3) walk_to = hit.point;
  }
  pointer.down = false;
});
canvas.addEventListener('pointermove', (e) => {
  if (!pointer.down) return;
  const [dx, dy] = [e.clientX - pointer.x, e.clientY - pointer.y];
  Object.assign(pointer, { x: e.clientX, y: e.clientY, moved: pointer.moved + Math.abs(dx) + Math.abs(dy) });
  if (!walking()) return;
  state.yaw += dx * 0.0032;
  state.pitch = MathUtils.clamp(state.pitch + dy * 0.0032, -1.2, 1.35);
  aim();
});
addEventListener('keydown', (e) => {
  if (!walking() || e.metaKey || e.ctrlKey || e.altKey) return;
  keys.add(e.code);
  if (e.code.startsWith('Arrow')) e.preventDefault();
});
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());

// ---- 狗狗 ----
const MIDDLE = at(1.9, 0, 0.5);
function step_dogs(dt) {
  if (!dogs) return;
  const c = camera.position;
  const d = camera.getWorldDirection(new Vector3());
  const who = walking() ? { x: c.x, y: -c.z, z: c.y, yaw: Math.atan2(-d.z, d.x) } : null;
  // 離太遠看不出牠們在呼吸，就不用一直重畫
  if (!dogs.busy && c.distanceTo(MIDDLE) > 18) return;
  if (!dogs.busy && !who && calm) return;
  dogs.step(dt, who);
  redraw();
}

// ---- 畫面 ----
function resize() {
  const [w, h] = [innerWidth, innerHeight];
  const ratio = Math.min(devicePixelRatio, w < 720 ? 1.5 : 2);
  renderer.setPixelRatio(ratio);
  renderer.setSize(w, h, false);
  post.resize(w, h, ratio);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  redraw();
}

/** 鏡頭越高，近裁切面越遠，遠處的深度才夠精確、不會閃 */
function fit_near() {
  const near = MathUtils.clamp(camera.position.y * 0.02, 0.3, 30);
  if (Math.abs(near - camera.near) > camera.near * 0.05) {
    camera.near = near;
    camera.updateProjectionMatrix();
  }
}

function draw() {
  const v = VIEWS[state.view];
  const focus = camera.position.distanceTo(controls.target);
  sky.position.copy(camera.position);
  fit_near();
  post.render({
    focus, range: 6 + focus * 0.08,
    // 景深只給街角那種微縮模型的感覺；鏡頭拉到一兩百公尺外看遠景（鳥瞰、大佛園區、市區）就慢慢關掉，不然整片都糊
    blur: v.walk || (v.sharp && !tween) ? 0 : MathUtils.clamp(focus / 16, 1.2, 5) * (1 - MathUtils.smoothstep(focus, 140, 320)),
    bloom_strength: state.light.bloom,
  });
}

let last = performance.now();
function frame(now) {
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  step_tween(dt);
  step_walk(dt);
  step_dogs(dt);
  if (controls.enabled) controls.update();
  // 畫面沒變就不重畫，放著不會一直吃電
  if (state.dirty > 0) { state.dirty -= 1; draw(); }
}

controls.addEventListener('change', redraw);
// 平板切到別的 App 時，系統可能收走顯示記憶體；拿回來後把算好的天光重做一次
canvas.addEventListener('webglcontextlost', () => renderer.setAnimationLoop(null));
canvas.addEventListener('webglcontextrestored', () => {
  if (!state.light) return;
  for (const name of Object.keys(TIMES)) build_env(name);
  light_tween = null;
  set_time(state.time, true);
  last = performance.now();
  renderer.setAnimationLoop(frame);
});
addEventListener('resize', () => { resize(); });
document.querySelectorAll('button[data-time]').forEach((b) => b.addEventListener('click', () => set_time(b.dataset.time)));
document.querySelectorAll('button[data-era]').forEach((b) => b.addEventListener('click', () => { walk_to = null; set_era(b.dataset.era); b.blur(); }));
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => { walk_to = null; go(b.dataset.view); b.blur(); }));

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);

function fetch_file(name, on_progress) {
  loading[name] ??= loader.loadAsync(`${import.meta.env.BASE_URL}model/${name}.glb`, on_progress).then((gltf) => add_file(name, gltf.scene)).catch((err) => {
    delete loading[name];
    throw err;
  });
  return loading[name];
}

/** 材質和貼圖只存在 base，其他檔案用物件名稱裡的材質名去拿，所以 base 要先到 */
async function load_files(names, on_progress) {
  if (names.includes('base')) await fetch_file('base', on_progress);
  await Promise.all(names.map((n) => fetch_file(n, on_progress)));
}

function add_file(name, group) {
  const list = [];
  group.updateMatrixWorld(true);
  if (name === 'base') {
    const palette = group.getObjectByName('palette');
    palette.traverse((o) => { if (o.isMesh) setup_material(o.material); });
    palette.removeFromParent();
  }
  group.traverse((o) => {
    if (o.name.startsWith('lamp_') && !o.isMesh) {
      const l = new SpotLight('#ffcf8f', 0, 26, 1.05, 0.7, 1.7);
      l.position.copy(o.getWorldPosition(new Vector3()));
      l.target.position.copy(l.position).setY(0);
      lamps.push(l);
      return;
    }
    if (!o.isMesh) return;
    // 遠景裡的雕像、樹是 GPU instancing，名稱裡沒有材質，就看它自己的材質
    const mat = o.name.split('__')[1] ?? (name === 'far' ? o.material?.name : undefined);
    // 遠景檔自己帶材質（地面用頂點色）；跟 base 同名的改用 base 的，其他檔案都跟 base 拿
    if (!materials[mat] && name === 'far' && o.material?.name === mat) setup_material(o.material);
    if (!materials[mat]) throw new Error(`${o.name} 找不到材質`);
    o.material = materials[mat];
    // 遠景在陰影範圍外，不投影；也不拿來算走路碰撞
    o.castShadow = name !== 'far' && !mat.startsWith('mark_');
    o.receiveShadow = true;
    if (name !== 'far' && !/wire|leaf/.test(mat)) list.push(o);
  });
  group.visible = name === 'base' || name === 'far';
  scene.add(group);
  files[name] = { group, solids: list };
}

function setup_material(m) {
  materials[m.name] = m;
  const aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  for (const t of [m.map, m.normalMap]) if (t) t.anisotropy = aniso;
  if (/^(glass|car_glass)/.test(m.name)) m.envMapIntensity = 1.6;
  // 遠景的路只比地面高十幾公分，往前推一點才不會在遠處閃
  if (/^far_(road|rail)/.test(m.name)) Object.assign(m, { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
}

async function start() {
  resize();
  const era = { '#2009': '2009', '#2016': '2016' }[location.hash] ?? 'now';
  const names = ['base', ...ERAS[era].files];
  const got = {};
  await load_files(names, (e) => {
    got[e.target?.responseURL ?? e.total] = [e.loaded, e.total];
    const all = Object.values(got);
    const [done, total] = [0, 1].map((i) => all.reduce((n, v) => n + v[i], 0));
    if (total) $('#progress').textContent = `載入模型中 ${(done / 1e6).toFixed(0)} MB`;
  });
  lamps.forEach((l) => scene.add(l, l.target));
  Object.keys(TIMES).forEach(build_env);
  press('button[data-era]', (b) => b.dataset.era === era);
  state.want = era;
  show_era(era);
  set_time('day', true);
  camera.position.copy(VIEWS.overview.pos).multiplyScalar(1.35);
  controls.target.copy(VIEWS.overview.target);
  go('overview');
  renderer.setAnimationLoop(frame);
  $('#loading').classList.add('done');
  // 遠景十來 MB，街角先開，遠景載好再出現
  fetch_file('far').then(() => {
    if (VIEWS[state.view].far) hint(VIEWS[state.view].hint);
    if (state.light) apply_light(state.light);
  }).catch((err) => {
    console.error(err);
    hint('遠景載入失敗，街角還是可以看');
  });
  // 狗狗晚一點到，不擋住街景；載不到也不影響其他東西
  const small = innerWidth < 900 || matchMedia('(pointer: coarse)').matches;
  load_dogs(`${import.meta.env.BASE_URL}model/dogs.bin`, { calm, density: small ? 0.55 : 1 }).then((d) => {
    dogs = d;
    dogs.set_era(state.era);
    scene.add(dogs.group);
    apply_light(state.light);
  }).catch(console.error);
}

start().catch((err) => {
  console.error(err);
  $('#progress').textContent = '模型載入失敗，請重新整理再試一次';
});

if (import.meta.env.DEV) {
  // 視窗在背景時動畫迴圈會停，驗證時用這個手動推進
  window.__home = {
    renderer, scene, camera, controls, state, lamps, files, loading, get solids() { return solids; },
    async show(view, time, era) { if (era) await set_era(era); if (time) set_time(time, true); if (view) go(view, true); redraw(); draw(); },
    tick(ms = 16, n = 1) { for (let i = 0; i < n; i++) { last = 0; frame(ms); } },
    keys, get dogs() { return dogs; },
  };
}
