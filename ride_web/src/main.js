import { ACESFilmicToneMapping, DirectionalLight, FogExp2, HemisphereLight, MathUtils, PCFShadowMap, PerspectiveCamera, Scene, Vector3, WebGLRenderer } from 'three';
import { create_bike } from './bike.js';
import { find_detour } from './detour.js';
import { load_dogs } from './dogs.js';
import { create_glow } from './glow.js';
import { shared } from './material.js';
import { load_people } from './people.js';
import { create_post } from './post.js';
import { create_map, create_roads } from './roads.js';
import { create_sky } from './sky.js';
import { create_sound } from './sound.js';
import { TIMES } from './times.js';
import { create_traffic } from './traffic.js';
import { create_world } from './world.js';

const $ = (id) => document.getElementById(id);
const { sin, cos, atan2, hypot, abs, min, max, PI } = Math;
const clamp = MathUtils.clamp; const wrap = (a) => atan2(sin(a), cos(a));
const ask = new URLSearchParams(location.search);
const coarse = ask.has('touch') || matchMedia('(pointer: coarse)').matches; const small = ask.get('q') === 'low' || (coarse && ask.get('q') !== 'high');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
document.body.classList.toggle('coarse', coarse);

const renderer = new WebGLRenderer({ canvas: $('view'), antialias: small, powerPreference: 'high-performance' });
renderer.toneMapping = ACESFilmicToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap; renderer.info.autoReset = false;
const scene = new Scene(); scene.fog = new FogExp2('#ccd8dc', 0.0006);
const camera = new PerspectiveCamera(66, 1, 0.12, 5200);
const sun = new DirectionalLight('#fff', 3); sun.castShadow = true; const SHADOW = small ? 42 : 72;
sun.shadow.mapSize.setScalar(small ? 1536 : 4096); Object.assign(sun.shadow.camera, { left: -SHADOW, right: SHADOW, top: SHADOW, bottom: -SHADOW, near: 1, far: 420 }); sun.shadow.bias = -0.00007; sun.shadow.normalBias = 0.06;
const sky_light = new HemisphereLight('#fff', '#8a8478', 0.3); scene.add(sun, sun.target, sky_light);
const post = small ? null : create_post(renderer, scene, camera); shared.uMark.value = post ? 0.5 : 0; // 積水的記號借用透明度，只有後製讀得懂；直接畫到螢幕時不能留
const sound = create_sound(); const bike = create_bike(small); scene.add(bike.root);

const me = { x: 0, y: 0, z: 0, yaw: 0, v: 0, steer: 0, lean: 0, slope: 0, on: true, dist: 0 };
const state = { riding: false, first: ask.get('v') === '1', time: 'day', station: 1, auto: false, path: null, goal: null, seen: new Set(), look: 0, tilt: 0, look_at: -9 };
const input = { keys: new Set(), x: 0, go: false, brake: false };
let shake = 0; let cam_yaw = null; let trial = null;
let glow; let world; let net; let traffic; let draw_map; let sky; let dogs = null; let dogs_asked = false; let clock = 0; let sun_dir = new Vector3(0, 1, 0);

// ---- 時段 ----
const LABEL = { day: '白天', dusk: '黃昏', night: '夜晚' };
function set_time(name) {
  state.time = name; const p = TIMES[name]; sun_dir.set(...p.sun).normalize();
  sun.color.set(p.sunColor); sun.intensity = p.sunPower; renderer.toneMappingExposure = p.exposure;
  scene.environment = sky.set(p, sun_dir); scene.environmentIntensity = p.ambient; sky_light.intensity = { day: 0.55, dusk: 0.7, night: 1.1 }[name]; sky_light.color.set(p.mid);
  shared.uSunDir.value.copy(sun_dir); shared.uHaze.value.set(p.low); shared.uSunGlow.value.set(p.sunColor).multiplyScalar(name === 'night' ? 0.03 : 0.22);
  shared.uLamp.value = p.lamps; shared.uWindow.value = p.windows; shared.uSign.value = p.signs; shared.uWet.value = p.rain ?? 0; scene.fog.density = { day: 0.0008, dusk: 0.0011, night: 0.0021 }[name];
  dogs?.set_light(clamp(p.sunPower / 3, 0.35, 1)); $('b_time').textContent = LABEL[name];
  for (const o of ['sleeve', 'pants', 'glove']) bike.mats[o].envMapIntensity = 0.8; bike.mats.lamp.emissiveIntensity = p.lamps ? 3 : 0.4;
}
const next_time = () => set_time({ day: 'dusk', dusk: 'night', night: 'day' }[state.time]);

// ---- 站點 ----
const DOCK = 22;
const DOOR = [0.6, 3.6]; // 三原西藥房門口
function put_at(i) {
  const s = world.w.stations[i]; [me.x, me.y, me.yaw] = s.start; Object.assign(me, { v: 0, steer: 0, lean: 0, slope: 0, z: s.z, on: true }); state.station = i; state.look = state.tilt = 0; cam_at = null;
  world.update(me.x, me.y, true);
}
function set_goal(i) { const s = world.w.stations[i]; state.goal = i; state.end = i === 0 ? DOOR : s.start; state.path = net.route(me.x, me.y, state.end[0], state.end[1]); state.at = 0; }
function toast(title, note, sec = 6) { const t = $('toast'); t.children[0].textContent = title; t.children[1].textContent = note; t.classList.add('show'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('show'), sec * 1000); }
// 進到新地方時上方降下的路牌（中文＋英文）
const EN = { 老家: 'Home', 老家三原: 'Home', 八卦山牌樓: 'Baguashan Gate', 大佛迎賓牌樓: 'Buddha Welcome Gate', 八卦山大佛: 'Great Buddha', 大佛: 'Great Buddha', 九龍池: 'Nine Dragon Pool', 卦山路口: 'Guashan Rd.', 中山國小: 'Zhongshan Elementary', 陽明國中: 'Yangming Junior High', 彰化高中: 'Changhua Senior High' };
function sign(name, en = EN[name] ?? '', sec = 4.5, gold = false) { const g = $('sign'); g.children[0].textContent = name; g.children[1].textContent = en; g.classList.toggle('gold', gold); g.classList.add('show'); clearTimeout(sign.t); sign.t = setTimeout(() => g.classList.remove('show'), sec * 1000); }
// 計時賽：從選的那站騎到目的地，最佳成績存在這台裝置上
const fmt = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
const best_key = (a, b) => `ride.best.${a}.${b}`;
const best_of = (a, b) => { try { return Number(localStorage.getItem(best_key(a, b))) || 0; } catch { return 0; } };
function show_best() { const b = $('best'); const to = picked === 0 ? 1 : 0; const t = best_of(picked, to); b.textContent = world && t ? `${world.w.stations[picked].name}騎到${world.w.stations[to].name}的最佳紀錄：${fmt(t)}` : ''; }
function start_trial() { trial = { from: state.station, to: state.goal, t: 0, helped: false, done: false, count: still ? 0 : 3.2 }; if (trial.count) { const c = $('count'); c.textContent = '3'; c.classList.remove('pop'); void c.offsetWidth; c.classList.add('pop'); sound.beep(false); } }
function count_step(dt) {
  if (!trial?.count) return false; const before = Math.ceil(trial.count - 0.2); trial.count = max(0, trial.count - dt); const now = Math.ceil(trial.count - 0.2); const c = $('count');
  if (now !== before) { c.textContent = now > 0 ? String(now) : '出發！'; c.classList.remove('pop'); void c.offsetWidth; c.classList.add('pop'); sound.beep(now <= 0); }
  if (now <= 0) { trial.count = 0; setTimeout(() => { if (!trial?.count) c.textContent = ''; }, 700); }
  return trial.count > 0;
}
function finish() {
  trial.done = true; const t = trial.t; const old = best_of(trial.from, trial.to); const name = world.w.stations[trial.to].name;
  if (trial.helped) { sign(trial.to === 0 ? '到家了' : `到${name}了`, fmt(t), 6); toast('', `用了 ${fmt(t)}。有用自動騎，這趟不算紀錄。`, 7); return; }
  const record = !old || t < old; if (record) try { localStorage.setItem(best_key(trial.from, trial.to), t.toFixed(2)); } catch { /* 無痕模式存不了 */ }
  sound.fanfare(); sign(record ? '新紀錄' : (trial.to === 0 ? '到家了' : `到${name}了`), fmt(t), 7, record);
  toast('', record ? (old ? `比上次快了 ${(old - t).toFixed(1)} 秒。` : '第一次騎完，這就是要打破的紀錄。') : `最佳紀錄是 ${fmt(old)}，差 ${(t - old).toFixed(1)} 秒。`, 8);
}
function set_auto(on) {
  state.auto = on; if (on && trial) trial.helped = true; state.stopping = false; state.jam = state.back = state.careful = state.plan_at = 0; $('b_auto').classList.toggle('on', on);
  if (on) { if (state.goal === null || !state.path || hypot(me.x - world.w.stations[state.goal].x, me.y - world.w.stations[state.goal].y) < 25) set_goal(state.station === 0 ? 1 : 0); else set_goal(state.goal); toast('自動騎', `往${world.w.stations[state.goal].name}，一轉彎或煞車就換你騎。`, 4); }
}
function near_station(r) { let best = null; world.w.stations.forEach((s, i) => { const d = hypot(s.x - me.x, s.y - me.y); if (d < r && (!best || d < best.d)) best = { d, i, s }; }); return best; }
function dock() {
  if (!near_station(DOCK)) return;
  me.on = !me.on; me.v = 0; if (me.on) sound.bell(); else set_auto(false);
  toast(me.on ? '借到車了' : '還車了', me.on ? '騎吧。' : '現在用走的，走回任何一站都能再借。', 4);
}

// ---- 騎車 ----
const blocked = (x, y) => world.solid(x, y) || traffic.hit(x, y);
function autopilot(dt) {
  const p = state.path; if (!p) return null;
  // 卡住就倒退一下
  state.jam = me.v < 0.35 && !state.stopping ? (state.jam ?? 0) + dt : 0;
  if (state.jam > 1.2 && !(state.back > 0)) { state.back = 1.3; state.side = -(state.side ?? 1); state.careful = 6; state.plan_at = 0; }
  if (state.back > 0) { state.back -= dt; if (state.back <= 0) state.jam = -1.5; return { x: state.side * 0.5, go: 0, brake: 1 }; }
 let best = [1e9, 0];
  for (let i = max(0, state.at - 3); i < min(p.length, state.at + 30); i++) { const d = hypot(p[i][0] - me.x, p[i][1] - me.y); if (d < best[0]) best = [d, i]; }
  state.at = best[1]; const { end } = state; const left = hypot(end[0] - me.x, end[1] - me.y);
  if (left < (state.goal === 0 ? 2.2 : 6) || (state.at >= p.length - 1 && left < 5)) state.stopping = true;
  if (state.stopping) { if (me.v > 0.4) return { x: 0, go: 0, brake: 1 }; state.stopping = false; set_auto(false); if (state.goal === 0) toast('到家了', '停一下，小莉、喔ㄍ一和來富會走過來。', 8); return { x: 0, go: 0, brake: 1 }; }
  // 看前面一小段，靠右一點；彎越急騎越慢
  const ahead = 3.5 + me.v * 0.7; let i = state.at; let run = -best[0]; while (i < p.length - 1 && run < ahead) { run += hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]); i += 1; }
  const q = p[i]; const o = p[max(0, i - 1)]; const a = atan2(q[1] - o[1], q[0] - o[0]); const r = net.near(q[0], q[1], 3)[0]?.road; const side = r ? min(max(0, r.w - 1.3), 2.6) : 0;
  let t = [q[0] + sin(a) * side, q[1] - cos(a) * side]; if (left < 16) t = end;
  let e = wrap(atan2(t[1] - me.y, t[0] - me.x) - me.yaw);
  // 前面有東西就往空的那邊偏
  const probe = (w) => { for (let d = 1.4; d < 3 + me.v * 0.8; d += 0.5) if (blocked(me.x + cos(me.yaw + w) * d, me.y + sin(me.yaw + w) * d)) return d; return 99; };
  // 前面真的不通、或人不在路上：在附近的碰撞格上找路
  if (best[0] > (r?.w ?? 3) + 4 || probe(clamp(e, -0.4, 0.4)) < 2.2 + me.v * 0.4) state.careful = 2.5;
  if (state.careful > 0 && left > 5) {
    state.careful -= dt; state.plan_at = (state.plan_at ?? 0) - dt;
    if (state.plan_at <= 0) { let k = state.at; let l = 0; while (k < p.length - 1 && l < 16) { l += hypot(p[k + 1][0] - p[k][0], p[k + 1][1] - p[k][1]); k += 1; } state.detour = find_detour(world, blocked, me, p[k]); state.plan_at = 0.5; }
    const o = state.detour; let m = [1e9, 0]; o.forEach((z, n) => { const d = hypot(z[0] - me.x, z[1] - me.y); if (d < m[0]) m = [d, n]; });
    const z = o[min(o.length - 1, m[1] + 3 + Math.round(me.v * 1.2))]; e = wrap(atan2(z[1] - me.y, z[0] - me.x) - me.yaw);
    const top = max(0.9, 2.8 - abs(e) * 2); return { x: clamp(e * 2.6, -1, 1), go: me.v < top ? 1 : 0, brake: me.v > top + 0.7 ? 0.6 : 0 };
  }
  let slow = 1; const f = probe(clamp(e, -0.5, 0.5)); if (f < 99) { slow = 0.45; for (const w of [0.3, -0.3, 0.6, -0.6, 1, -1]) if (probe(e + w) > f + 1.5) { e += w; break; } }
  const top = max(2, min(7.2, 7.5 - abs(e) * 7, 1 + left * 0.45)) * slow;
  return { x: clamp(e * 2.4, -1, 1), go: me.v < top ? 1 : 0, brake: me.v > top + 0.8 ? 0.6 : 0 };
}
function ride(dt) {
  const k = input.keys; const has = (...a) => a.some((x) => k.has(x));
  let c = { x: (has('KeyA', 'ArrowLeft') ? 1 : 0) - (has('KeyD', 'ArrowRight') ? 1 : 0) - input.x, go: has('KeyW', 'ArrowUp') || input.go ? 1 : 0, brake: has('KeyS', 'ArrowDown') || input.brake ? 1 : 0 };
  if (state.auto) { if (c.x || c.brake) set_auto(false); else c = autopilot(dt) ?? c; }
  const fast = has('ShiftLeft', 'ShiftRight') ? 1.6 : 1; me.steer += (c.x - me.steer) * min(1, dt * 5);
  const G = 9.8; const z = (d) => world.height(me.x + cos(me.yaw) * d, me.y + sin(me.yaw) * d) ?? me.z;
  const s = clamp((z(1.1) - z(-1.1)) / 2.2, -0.4, 0.4); me.slope += (s - me.slope) * min(1, dt * 6);
  if (me.on) {
    let a = -G * sin(Math.atan(me.slope)) * (me.v > 0.05 || abs(me.slope) > 0.015 ? 1 : 0) - 0.0052 * me.v * abs(me.v) - (me.v > 0.05 ? 0.05 : 0);
    if (c.go) a += min(2.3, 3.6 * fast / max(me.v, 0.6)) * (me.v < 0 ? 2 : 1);
    if (c.go && me.v < 1 && me.slope > 0) a += G * sin(Math.atan(me.slope)); // 再陡也能用牽的速度上去
    if (c.brake) { if (me.v > 0.1) a = -5.5 * c.brake; else a = me.v > -0.9 ? -1.2 : 0; } else if (me.v <= 0.02 && !c.go) { a = 0; me.v = me.v < -0.05 ? me.v * 0.9 : 0; }
    me.v = clamp(me.v + a * dt, -1, 14.5);
    const turn = me.steer * clamp(abs(me.v) * 0.75, 0, 1.55) / (1 + max(0, me.v - 3) * 0.17); me.yaw = wrap(me.yaw + turn * dt * (me.v < 0 ? -1 : 1)); me.lean += (clamp(turn * me.v * 0.085, -0.34, 0.34) - me.lean) * min(1, dt * 6);
  } else { const top = 1.7 * (fast > 1 ? 2 : 1); me.v += ((c.go - c.brake * 0.6) * top - me.v) * min(1, dt * 8); me.yaw = wrap(me.yaw + me.steer * 1.9 * dt); me.lean = 0; }
  const d = me.v * dt; const nose = me.on ? 0.85 * (Math.sign(d) || 1) : 0.3; let ok = false; const stuck = blocked(me.x, me.y);
  for (const w of [0, 0.25, -0.25, 0.55, -0.55, 0.95, -0.95]) {
    const [nx, ny] = [me.x + cos(me.yaw + w) * d, me.y + sin(me.yaw + w) * d];
    if (blocked(nx, ny) && !stuck) continue;
    if (blocked(nx + cos(me.yaw + w * 1.2) * nose, ny + sin(me.yaw + w * 1.2) * nose)) continue;
    me.x = nx; me.y = ny; ok = true; if (w && abs(d) > 1e-4) { me.yaw = wrap(me.yaw + w * min(1, dt * 7)); me.v *= 1 - min(0.9, abs(w) * dt * 2.4); } break;
  }
  if (!ok) { me.yaw = wrap(me.yaw + me.steer * 1.1 * dt); if (abs(me.v) > 1.5) { sound.bump(min(1.6, abs(me.v) / 5)); shake = max(shake, min(1, abs(me.v) / 6)); } me.v = 0; me.bumped = (me.bumped ?? 0) + 1; }
  me.z += ((world.height(me.x, me.y) ?? me.z) - me.z) * min(1, dt * 12); me.dist += abs(d); me.go = c.go;
}

// ---- 畫面 ----
let cam_at = null; const eye = new Vector3(); const aim = new Vector3();
function show(dt) {
  const first = state.first; const r = bike.root; r.visible = me.on; r.position.set(me.x, me.z, -me.y); r.rotation.set(0, 0, 0); r.rotation.order = 'YXZ'; r.rotation.y = me.yaw - PI / 2; r.rotation.x = Math.atan(me.slope);
  bike.pose({ dist: me.v * dt, pedal_turn: me.go ? min(me.v * 1.35, 9) * dt : 0, steer: clamp(me.steer * 0.42 / (1 + max(0, me.v - 2) * 0.28), -0.45, 0.45), lean: me.lean, first });
  bike.paint(abs(me.v) * 3.6, state.time === 'night');
  if (clock - state.look_at > 1.6 && abs(me.v) > 1) { state.look *= 1 - min(1, dt * 1.8); state.tilt *= 1 - min(1, dt * 1.8); }
  const a = me.yaw + state.look; const bob = still || !me.on ? 0 : sin(me.dist * 1.9) * 0.008 * min(1, me.v / 3);
  if (first || !me.on) {
    const h = me.on ? 1.58 : 1.6 + (still ? 0 : abs(sin(me.dist * 2.1)) * 0.03); eye.set(me.x - cos(me.yaw) * (me.on ? 0.56 : 0) + sin(me.yaw) * me.lean * 0.5, me.z + h + bob, -me.y + sin(me.yaw) * (me.on ? 0.56 : 0) + cos(me.yaw) * me.lean * 0.5);
    const e = state.tilt - (me.on ? 0.2 : 0.03) + Math.atan(me.slope) * 0.75; aim.set(eye.x + cos(a) * cos(e), eye.y + sin(e), eye.z - sin(a) * cos(e)); camera.position.copy(eye); camera.up.set(0, 1, 0); camera.lookAt(aim); if (!still) camera.rotateZ(-me.lean * 0.3); cam_at = null; cam_yaw = null;
  } else {
    // 跟拍：鏡頭在騎士正後方、比肩膀低一點，看往前面的路；轉彎時鏡頭慢半拍跟上，所以看得到騎士壓車
    if (cam_yaw === null || !cam_at) cam_yaw = me.yaw; else cam_yaw = wrap(cam_yaw + wrap(me.yaw - cam_yaw) * min(1, dt * (2.6 + abs(me.v) * 0.12)));
    const b = cam_yaw + state.look; const top = 4.1 + min(1.3, abs(me.v) * 0.1); let far = top; const e = clamp(0.2 - state.tilt, 0.04, 1.2);
    for (let q = 1.2; q < top; q += 0.3) if (world.solid(me.x - cos(b) * q, me.y - sin(b) * q)) { far = max(1.6, q - 0.4); break; }
    const side = -me.lean * 0.9; const [cx, cy] = [me.x - cos(b) * far * cos(e) + sin(b) * side, me.y - sin(b) * far * cos(e) - cos(b) * side]; const g = world.height(cx, cy) ?? me.z; eye.set(cx, max(me.z + 1.2 + sin(e) * far, g + 0.5), -cy);
    if (!cam_at) cam_at = eye.clone(); else cam_at.lerp(eye, min(1, dt * 8)); camera.position.copy(cam_at);
    const ahead = 5 + min(4, abs(me.v) * 0.35); aim.set(me.x + cos(b) * ahead, me.z + 1.0 + me.slope * ahead, -me.y - sin(b) * ahead); camera.up.set(0, 1, 0); camera.lookAt(aim); if (!still) camera.rotateZ(-me.lean * 0.45);
  }
  if (shake > 0.01 && !still) { const k = shake * shake * 0.09; camera.position.x += (Math.random() - 0.5) * k; camera.position.y += (Math.random() - 0.5) * k; camera.rotateZ((Math.random() - 0.5) * k * 0.6); } shake *= 1 - min(1, dt * 5);
  const fov = (coarse && camera.aspect < 1 ? 78 : 66) + (still ? 0 : min(9, me.v * 0.65)); if (abs(fov - camera.fov) > 0.05) { camera.fov = fov; camera.updateProjectionMatrix(); }
  // 影子跟著騎士走，對齊格子才不會閃
  const t = SHADOW * 2 / sun.shadow.mapSize.x * 8; const [sx, sy] = [me.x + cos(me.yaw) * SHADOW * 0.45, me.y + sin(me.yaw) * SHADOW * 0.45]; sun.target.position.set(Math.round(sx / t) * t, Math.round(me.z / 2) * 2, -Math.round(sy / t) * t); sun.position.copy(sun.target.position).addScaledVector(sun_dir, 210);
  glow.step(traffic.fleet, camera, scene.fog.density);
  shared.uBeam.value.set(me.x + cos(me.yaw) * 0.7, me.z + 0.75, -me.y - sin(me.yaw) * 0.7, me.on ? 1 : 0); shared.uBeamDir.value.set(cos(me.yaw), -0.14, -sin(me.yaw)).normalize();
}
let hud_at = 0;
function hud() {
  if (clock - hud_at < 0.09) return; hud_at = clock;
  $('clock').textContent = trial && !trial.count ? fmt(trial.t) : '';
  if (trial && !trial.done && !trial.count && hypot(state.end[0] - me.x, state.end[1] - me.y) < (trial.to === 0 ? 4 : 7)) finish();
  $('kmh').textContent = Math.round(abs(me.v) * 3.6); const g = Math.round(me.slope * 100); $('slope').textContent = abs(g) > 2 ? (g > 0 ? `上坡 ${g}%` : `下坡 ${-g}%`) : '';
  const l = net.label(me.x, me.y); if ($('street').textContent !== l) $('street').textContent = l; draw_map({ x: me.x, y: me.y, yaw: me.yaw, path: state.path, night: state.time === 'night' });
  for (const p of world.w.places) { const d = hypot(p.x - me.x, p.y - me.y); if (d < p.r && !state.seen.has(p.name)) { state.seen.add(p.name); sign(p.name); toast('', p.note, 7); } else if (d > p.r + 90) state.seen.delete(p.name); }
  const s = near_station(DOCK); const b = $('b_dock'); b.hidden = !s || abs(me.v) > 1.5; if (s) b.textContent = `${me.on ? '還車' : '借車'}${coarse ? '' : '（E）'}：${s.s.name}`;
}
function want_dogs(dt) {
  const d = hypot(me.x, me.y);
  if (!dogs_asked && d < 130) { dogs_asked = true; load_dogs(`${import.meta.env.BASE_URL}dogs.bin`, { calm: still, density: small ? 0.45 : 0.9 }).then((x) => { dogs = x; dogs.set_era('now'); dogs.set_light(clamp(TIMES[state.time].sunPower / 3, 0.35, 1)); scene.add(dogs.group); }).catch((e) => { console.error(e); dogs_asked = false; }); }
  if (dogs) { dogs.group.visible = d < 90; if (d < 60) dogs.step(dt, { x: me.x, y: me.y, z: me.z + 1.5, yaw: me.yaw }); }
}
function step(dt) {
  clock += dt; shared.uTime.value = still ? 0 : clock;
  const waiting = state.riding && count_step(dt); if (state.riding && trial && !trial.done && !trial.count) trial.t += dt;
  if (state.riding && (waiting || !world.ready(me.x, me.y, 10))) me.v = 0; else if (state.riding) {     // 前面的地圖還沒載到就先等
    for (let left = dt; left > 1e-5; left -= 0.02) ride(min(left, 0.02)); }
  world.update(me.x, me.y); traffic.step(dt, me); want_dogs(dt); show(dt); sound.update(abs(me.v), Boolean(me.go), dt); if (state.riding) hud();
}
function draw() {
    renderer.info.reset(); const fast = still ? 0 : clamp((abs(me.v) - 2.5) / 5, 0, 1) * (state.first ? 1 : 0.55); if (post) post.render(TIMES[state.time].bloom, { wet: TIMES[state.time].wet, rain: shared.uWet.value, mist: TIMES[state.time].mist ?? 0, blur: fast * 0.08, turn: fast * clamp(me.steer, -1, 1) * -0.006 }); else { renderer.setRenderTarget(null); renderer.render(scene, camera); }
}
let ratio = min(devicePixelRatio || 1, small ? 1.35 : 1.5);
function resize() { const [w, h] = [innerWidth, innerHeight]; renderer.setPixelRatio(ratio); renderer.setSize(w, h, false); post?.resize(Math.round(w * ratio), Math.round(h * ratio)); camera.aspect = w / h; camera.updateProjectionMatrix(); }
addEventListener('resize', resize);
// 平板切到別的程式時，瀏覽器可能把畫面收掉；從最近的站重新開始
$('view').addEventListener('webglcontextlost', (e) => { e.preventDefault(); const u = new URL(location.href); if (Date.now() - Number(sessionStorage.getItem('lost') ?? 0) < 60000) { $('go').textContent = '畫面中斷了，請重新整理'; menu(true); $('go').disabled = true; return; } sessionStorage.setItem('lost', Date.now()); if (world) { let best = 0; world.w.stations.forEach((s, i) => { const o = world.w.stations[best]; if (hypot(s.x - me.x, s.y - me.y) < hypot(o.x - me.x, o.y - me.y)) best = i; }); u.searchParams.set('s', best); u.searchParams.set('t', state.time); } location.replace(u); });
// 跑不動就降解析度，寬裕再加回來
const pace = { t: 0, n: 0 };
function tune(dt) { if (document.hidden || !state.riding || ask.has('fix')) return; pace.t += dt; pace.n += 1; if (pace.t < 2.5) return; const ms = pace.t / pace.n * 1000; pace.t = pace.n = 0; const top = min(devicePixelRatio || 1, small ? 1.6 : 1.75); if (ms > 25 && ratio > 0.62) { ratio = max(0.6, ratio * 0.85); resize(); } else if (ms < 17.3 && ratio < top - 0.05 && (pace.up = (pace.up ?? 0) + 1) > 3) { pace.up = 0; ratio = min(top, ratio * 1.08); resize(); } }
let last = 0; let manual = false;
function loop(t) { requestAnimationFrame(loop); if (manual) return; const dt = min((t - last) / 1000, 0.1); tune((t - last) / 1000); last = t; if (dt > 0) { step(dt); draw(); } }

// ---- 操作 ----
const act = { KeyV: () => { state.first = !state.first; }, KeyC: () => act.KeyV(), KeyT: next_time, KeyB: () => sound.bell(), Space: () => sound.bell(), KeyE: dock, KeyR: () => set_auto(!state.auto), KeyM: () => menu(true), KeyN: () => { const on = sound.toggle(); $('b_sound').textContent = on ? '聲音開' : '聲音關'; } };
addEventListener('keydown', (e) => { if (!state.riding || e.metaKey || e.ctrlKey) return; if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault(); if (!e.repeat) act[e.code]?.(); input.keys.add(e.code); });
addEventListener('keyup', (e) => input.keys.delete(e.code)); addEventListener('blur', () => { input.keys.clear(); input.go = input.brake = false; input.x = 0; });
const tap = (id, fn) => $(id).addEventListener('click', (e) => { fn(); e.currentTarget.blur(); });
tap('b_view', act.KeyV); tap('b_time', next_time); tap('b_auto', act.KeyR); tap('b_go', () => menu(true)); tap('b_sound', act.KeyN); tap('b_dock', dock);
const hold = (id, on, off) => { const b = $(id); b.addEventListener('pointerdown', (e) => { e.preventDefault(); try { b.setPointerCapture(e.pointerId); } catch { /* 合成事件沒有指標 */ } b.classList.add('down'); on(); }); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(n, () => { b.classList.remove('down'); off(); }); };
hold('b_ride', () => { input.go = true; }, () => { input.go = false; }); hold('b_brake', () => { input.brake = true; }, () => { input.brake = false; }); hold('b_bell', () => sound.bell(), () => {});
{ const s = $('stick'); const knob = s.firstElementChild; let id = null; const move = (e) => { if (e.pointerId !== id) return; const r = s.getBoundingClientRect(); const x = clamp((e.clientX - r.left - r.width / 2) / (r.width * 0.36), -1, 1); input.x = abs(x) < 0.1 ? 0 : Math.sign(x) * (abs(x) - 0.1) / 0.9; knob.style.transform = `translateX(${x * 36}px)`; }; const end = (e) => { if (e.pointerId !== id) return; id = null; input.x = 0; knob.style.transform = ''; }; s.addEventListener('pointerdown', (e) => { e.preventDefault(); id = e.pointerId; try { s.setPointerCapture(id); } catch { /* 同上 */ } move(e); }); s.addEventListener('pointermove', move); s.addEventListener('pointerup', end); s.addEventListener('pointercancel', end); }
{ let p = null; const v = $('view'); v.addEventListener('pointerdown', (e) => { if (!p) p = { id: e.pointerId, x: e.clientX, y: e.clientY }; }); addEventListener('pointermove', (e) => { if (e.pointerId !== p?.id) return; state.look = clamp(state.look - (e.clientX - p.x) * 0.0045, -2.8, 2.8); state.tilt = clamp(state.tilt - (e.clientY - p.y) * 0.0035, -0.7, 0.9); p.x = e.clientX; p.y = e.clientY; state.look_at = clock; }); const end = (e) => { if (e.pointerId === p?.id) p = null; }; addEventListener('pointerup', end); addEventListener('pointercancel', end); }
addEventListener('contextmenu', (e) => e.preventDefault()); document.addEventListener('gesturestart', (e) => e.preventDefault());

const HINT = ['門口有三隻狗', '離老家約 870 公尺', '廣場正對大佛', '參道入口的大牌樓', '中山路上', '長順街旁', '八卦山腳'];
let picked = 1;
function menu(open) {
  if (open) { set_auto(false); input.keys.clear(); state.riding = false; $('go').textContent = '繼續騎'; show_best(); $('count').textContent = ''; if (trial?.count) trial = null; }
  $('start').hidden = !open; $('hud').hidden = open;
}
function build_menu() {
  world.w.stations.forEach((s, i) => { const b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'radio'); b.append(s.name); const m = document.createElement('small'); m.textContent = HINT[i] ?? ''; b.append(m); b.onclick = () => { picked = i; mark(); put_at(i); show_best(); trial = null; if (!$('go').disabled) $('go').textContent = '從這站出發'; }; $('stations').append(b); }); mark();
}
function mark() { [...$('stations').children].forEach((b, i) => b.setAttribute('aria-checked', String(i === picked))); }
document.querySelector('.keys').textContent = coarse ? '左邊搖桿轉彎，右邊「踩」前進。在畫面上滑可以轉頭看。' : 'W 踩、A／D 轉彎、S 煞車（停住後倒退）、Shift 用力踩、空白鍵按鈴、V 換視角、T 換時段、R 自動騎、E 借還車。拖曳滑鼠可以轉頭。';
$('go').onclick = () => { sound.start(); state.riding = true; const fresh = !trial || trial.done || state.station !== picked; if (state.station !== picked || trial?.done) put_at(picked); if (fresh) { set_goal(picked === 0 ? 1 : 0); start_trial(); } menu(false); document.activeElement?.blur(); };

(async () => {
  resize(); const go = $('go'); const bar = (k) => { go.textContent = `載入中 ${Math.round(k * 100)}%`; };
  let folk; [world, folk] = await Promise.all([create_world({ small, progress: bar }), load_people(small)]); scene.add(world.group, folk.group); bike.wear(folk.player()); sky = create_sky(renderer); scene.add(sky.mesh);
  net = create_roads(world.w); draw_map = create_map($('map'), net, world.w); traffic = create_traffic(world, net, small, folk); scene.add(traffic.group); glow = create_glow(world, renderer); scene.add(glow.group);
  set_time(ask.get('t') in TIMES ? ask.get('t') : 'day'); picked = clamp(Number(ask.get('s') ?? 1) || 0, 0, world.w.stations.length - 1); build_menu(); put_at(picked); show_best();
  window.__ride = { post, folk, bike, me, state, input, world, net, traffic, scene, camera, renderer, set_time, set_goal, set_auto, put_at, step, draw, ride, get dogs() { return dogs; }, manual(v) { manual = v; }, get ratio() { return ratio; }, set_ratio(r) { ratio = r; resize(); } };
  // 測試用：分頁在背景時動畫會停，用這個手動往前推
  window.__ride.run = async (n = 20, dt = 0.05) => { manual = true; state.riding = true; menu(false); for (let i = 0; i < n; i++) { step(dt); if (i % 8 === 7) await new Promise((r) => { setTimeout(r, 0); }); } draw(); };
  window.__ride.at = async (i, first = true, t) => { if (t) set_time(t); put_at(i); state.first = first; await window.__ride.run(4); while (!world.idle()) await new Promise((r) => { setTimeout(r, 150); }); await window.__ride.run(24); return [me.x, me.y, me.z, renderer.info.render.calls, renderer.info.render.triangles]; };
  while (!world.ready(me.x, me.y)) await new Promise((r) => { setTimeout(r, 80); });
  go.disabled = false; go.textContent = '開始騎'; requestAnimationFrame(loop);
})().catch((e) => { console.error(e); $('go').textContent = '載入失敗，請重新整理'; });

