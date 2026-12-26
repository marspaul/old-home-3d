// 會動的車、機車和路人。只在騎士附近出現，看到騎士會停。
import { DynamicDrawUsage, Group, InstancedMesh, Matrix4 } from 'three';

const { hypot, random, atan2, cos, sin } = Math;
const pick = (a) => a[Math.floor(random() * a.length)];

export function create_traffic(world, net, small, folk) {
  const group = new Group(); const mat = world.near_mat;
  const names = (s) => Object.keys(world.models).filter((n) => n.startsWith(s) && /^[a-z]+\d+$/.test(n));
  const inst = (g, m, n) => { const o = new InstancedMesh(g, m, n); o.instanceMatrix.setUsage(DynamicDrawUsage); o.count = 0; o.frustumCulled = false; o.castShadow = o.receiveShadow = true; group.add(o); return o; };
  const cars = names('car').map((n) => inst(world.models[n], mat, 6)); const scoot = names('scooter').map((n) => inst(world.models[n], mat, 8));
  const fleet = Array.from({ length: small ? 16 : 34 }, (_, i) => ({ id: i, car: i % 5 < 2, alive: false, v: 0 })); const crowd = Array.from({ length: small ? 10 : 26 }, () => ({ alive: false }));
  // 汽車只走大路，小路只有機車。停車那邊（ride/pack.py 的 LANE）照同一組數字把行車線淨空，改這裡要一起改
  const BIG = ['primary', 'secondary', 'tertiary'];
  const big = (r) => BIG.includes(r.k); const main = (r) => big(r) || (['residential', 'unclassified'].includes(r.k) && r.w >= 2.6);
  const lane = (r, car) => (r.o ? 0 : !big(r) ? 0.5 : r.k === 'primary' ? (car ? 3.2 : 6) : r.w * 0.36);
  /** 從第 i 點往 dir 走，到這條路的盡頭車道都通嗎 */
  const open = (r, i, dir, car) => { const l = r[car ? 'c' : 'm']?.[dir > 0 ? 0 : 1]; return l ? !l.some((n) => (dir > 0 ? n >= i : n < i)) : false; };
  function spawn(a, x, y, far, foot) {
    const l = net.near(x, y, far, foot ? (r) => net.wide(r) || r.k === 'residential' || r.k === 'pedestrian' : (a.car ? big : main)); if (!l.length) return;
    const wide = l.filter((o) => net.wide(o.road)); const o = pick(wide.length && random() < 0.7 ? wide : l); const i = Math.floor(random() * (o.road.p.length - 1)); const p = o.road.p[i]; const d = hypot(p[0] - x, p[1] - y);
    if (d > far || d < (foot ? 22 : 75)) return;
    Object.assign(a, { alive: true, road: o.road, i, dir: foot || !o.road.o ? (random() < 0.5 ? 1 : -1) : 1, s: 0, v: foot ? 0.9 + random() * 0.5 : 5, top: foot ? 1.25 : a.car ? 8 + random() * 3.5 : 7.5 + random() * 4, model: Math.floor(random() * 99), side: random() < 0.5 ? 1 : -1, ph: random() * 6, yaw: null, wait: 0, bend: 0, x: undefined });
    if (!foot && !open(a.road, a.i, a.dir, a.car)) a.alive = false;
  }
  /** 往前走 d 公尺；到路的盡頭就接下一條 */
  function advance(a, d, foot) {
    a.s += d;
    for (let n = 0; n < 20; n++) {
      const p = a.road.p[a.i]; const j = a.i + a.dir; const q = a.road.p[j];
      if (!q) {
        const node = net.nodes.findIndex((m) => hypot(m[0] - p[0], m[1] - p[1]) < 1.3); const opts = [];
        for (const [to, , r] of net.links[node] ?? []) { if (r === a.road && !foot) continue; const t = net.nodes[to]; const at = r.p.findIndex((m) => hypot(m[0] - p[0], m[1] - p[1]) < 1.3); if (at < 0) continue; for (const dir of r.o && !foot ? [1] : [1, -1]) { const e = r.p[at + dir]; if (e && hypot(e[0] - t[0], e[1] - t[1]) < 1.3 && (foot || ((a.car ? big(r) : main(r)) && open(r, at, dir, a.car)))) opts.push([r, at, dir]); } }
        if (!opts.length) { if (foot) { a.dir *= -1; a.side *= -1; return true; } a.alive = false; return false; }
        [a.road, a.i, a.dir] = pick(opts); continue;
      }
      const len = hypot(q[0] - p[0], q[1] - p[1]) || 0.01; if (a.s < len) { a.t = a.s / len; return true; } a.s -= len; a.i = j;
    }
    return true;
  }
  function pose(a, off) {
    const p = a.road.p[a.i]; const q = a.road.p[a.i + a.dir]; if (!q) return false; const t = a.t ?? 0; const yaw = atan2(q[1] - p[1], q[0] - p[0]);
    let dy = a.yaw === null ? 0 : yaw - a.yaw; dy = atan2(sin(dy), cos(dy)); a.yaw = a.yaw === null ? yaw : a.yaw + dy * 0.12; const [tx, ty] = [p[0] + (q[0] - p[0]) * t + sin(yaw) * off, p[1] + (q[1] - p[1]) * t - cos(yaw) * off];
    if (a.x === undefined || hypot(tx - a.x, ty - a.y) > 12) { a.x = tx; a.y = ty; a.yaw = yaw; } else { a.x += (tx - a.x) * 0.2; a.y += (ty - a.y) * 0.2; }
    a.z = world.height(a.x, a.y) ?? p[2] + (q[2] - p[2]) * t + 0.12; return true;
  }
  const wrap = (d) => atan2(sin(d), cos(d));
  /** 引路點：路線上的一點，往右偏到自己的車道 */
  function guide(a) {
    const p = a.road.p[a.i]; const q = a.road.p[a.i + a.dir]; if (!q) return null; const t = a.t ?? 0; const yaw = atan2(q[1] - p[1], q[0] - p[0]); const off = lane(a.road, a.car);
    return [p[0] + (q[0] - p[0]) * t + sin(yaw) * off, p[1] + (q[1] - p[1]) * t - cos(yaw) * off, yaw, p[2] + (q[2] - p[2]) * t + 0.12];
  }
  /** 像真的車：只能沿車頭方向走，靠轉方向盤追引路點，不會橫移 */
  function drive(a, dt) {
    let g = guide(a); if (!g) return false;
    if (a.x === undefined) { [a.x, a.y, a.yaw] = g; if ([-1.6, 0, 1.6].some((u) => world.solid(a.x + cos(a.yaw) * u, a.y + sin(a.yaw) * u)) || fleet.some((b) => b !== a && b.alive && b.x !== undefined && hypot(a.x - b.x, a.y - b.y) < 9)) return false; }
    const ahead = (a.car ? 4 : 2.6) + a.v * 0.35;
    for (let n = 0; n < 40 && hypot(g[0] - a.x, g[1] - a.y) < ahead; n++) { if (!advance(a, 0.4, false)) return false; g = guide(a); if (!g) return false; }
    const far = hypot(g[0] - a.x, g[1] - a.y); if (far > 25) return false;
    const e = wrap(atan2(g[1] - a.y, g[0] - a.x) - a.yaw); a.bend = Math.abs(e); const bend = Math.max(-1, Math.min(1, 2 * sin(e) / far * (a.car ? 4.2 : 2.2))) / (a.car ? 4.2 : 2.2);
    a.yaw = wrap(a.yaw + bend * a.v * dt); a.x += cos(a.yaw) * a.v * dt; a.y += sin(a.yaw) * a.v * dt; a.z = world.height(a.x, a.y) ?? g[3]; return true;
  }
  const m4 = new Matrix4(); // 人的模型臉朝 +X，車和機車的車頭朝 +Y，要差 90 度
  const put = (o, a, turn = 0) => { if (o.count >= o.instanceMatrix.count) return -1; const [c, s] = [cos(a.yaw - turn), sin(a.yaw - turn)]; m4.set(c, 0, s, a.x, 0, 1, 0, a.z, -s, 0, c, -a.y, 0, 0, 0, 1); o.setMatrixAt(o.count, m4); return o.count++; };
  const all = [...cars, ...scoot];
  /** 同一個人每次都是同一套衣服 */
  const style = (n) => { const r = (k) => { const v = sin(n * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); }; return [r(1), r(2) < 0.35 ? 0 : 0.4 + 0.6 * r(3), r(4)]; };
  let clock = 0;
  function step(dt, me) {
    clock += dt; for (const o of all) o.count = 0; folk.begin();
    for (const p of world.people) { const d = hypot(p.x - me.x, p.y - me.y); if (d < 0.8) continue; const w = (p.id * 7) % folk.n; folk.add(w, p.x, p.y, p.z, p.yaw, d, p.id % 4 === 0 ? 'phone' : 'idle', clock / 6 + p.id * 0.37, style(p.id)); }
    for (const a of fleet) {
      if (!a.alive) { a.x = undefined; if (random() < 0.12) spawn(a, me.x, me.y, small ? 150 : 210, false); continue; }
      if (a.x !== undefined && hypot(a.x - me.x, a.y - me.y) > 270) { a.alive = false; continue; }
      let gap = 99; let slow = 99; const from = a.x === undefined ? 99 : hypot(a.x - me.x, a.y - me.y);
      if (a.x !== undefined) {
        const [c, s] = [cos(a.yaw), sin(a.yaw)]; const half = a.car ? 0.95 : 0.4;
        const look = (x, y, w) => { const [u, v] = [(x - a.x) * c + (y - a.y) * s, -(x - a.x) * s + (y - a.y) * c]; return u > 0 && u < 24 && Math.abs(v) < w ? u : 99; };
        gap = look(me.x, me.y, half + 0.55);
        for (const b of fleet) {
          if (b === a || !b.alive || b.x === undefined) continue; const w = half + (b.car ? 0.95 : 0.4) + 0.2;
          if (cos(b.yaw - a.yaw) > 0.5) gap = Math.min(gap, look(b.x, b.y, w)); else if (a.id > b.id && cos(b.yaw - a.yaw) > -0.7 && look(b.x + cos(b.yaw) * b.v, b.y + sin(b.yaw) * b.v, w + 2) < 16) slow = 2.5; // 路口有橫向來車就放慢，不停死
        }
      }
      const want = gap < 6.5 ? 0 : Math.min(a.top * Math.max(0.3, 1 - (a.bend ?? 0) * 1.1), slow, (gap - 6) * 0.9); a.v = Math.max(0, a.v + Math.max(-7 * dt, Math.min(1.8 * dt, want - a.v))); a.wait = a.v < 0.2 ? a.wait + dt : 0;
      if (a.wait > 3 && (from > 30 || (a.x - me.x) * cos(me.yaw) + (a.y - me.y) * sin(me.yaw) < -2)) { a.alive = false; continue; }
      if (!drive(a, dt)) { a.alive = false; continue; }
      if (a.car) put(cars[a.model % cars.length], a, Math.PI / 2); else { put(scoot[a.model % scoot.length], a, Math.PI / 2); folk.add(folk.RIDER, a.x, a.y, a.z, a.yaw, hypot(a.x - me.x, a.y - me.y), 'ride', 0, style(a.model + 0.5)); }
    }
    for (const a of crowd) {
      if (!a.alive) { a.x = undefined; a.dodge = 0; if (random() < 0.1) spawn(a, me.x, me.y, small ? 60 : 85, true); continue; }
      const d = a.x === undefined ? 50 : hypot(a.x - me.x, a.y - me.y); if (d > 110) { a.alive = false; continue; }
      // 騎士靠近就往旁邊讓，不會杵在車頭前面
      let way = 0; if (d < 7) { const [c, q] = [cos(me.yaw), sin(me.yaw)]; const [u, v] = [(a.x - me.x) * c + (a.y - me.y) * q, -(a.x - me.x) * q + (a.y - me.y) * c]; if (u > -1 && Math.abs(v) < 1.7) way = (v >= 0 ? 1 : -1) * cos(a.yaw - me.yaw) >= 0 ? -1.9 : 1.9; }
      a.dodge = (a.dodge ?? 0) + Math.max(-1.6 * dt, Math.min(1.6 * dt, way - (a.dodge ?? 0)));
      const v = a.v; if (!advance(a, v * dt, true) || !pose(a, a.side * (net.wide(a.road) ? a.road.w + 1.2 : a.road.w - 0.5) + a.dodge) || (world.solid(a.x, a.y) && world.height(a.x, a.y) !== null)) { a.stuck = (a.stuck ?? 0) + dt; if (a.stuck > 1.5) { a.alive = false; a.stuck = 0; } if (a.x === undefined) continue; if (world.solid(a.x, a.y)) continue; } else a.stuck = 0;
      const w = a.model % folk.n; a.ph += v * dt / folk.stride[w]; if (d > 0.8) folk.add(w, a.x, a.y, a.z, a.yaw, d, 'walk', a.ph, style(a.model + 0.25));
    }
    folk.end();
    for (const o of all) { o.visible = o.count > 0; o.instanceMatrix.needsUpdate = true; }
  }
  /** 有沒有撞到車 */
  const hit = (x, y) => fleet.some((a) => { if (!a.alive || a.x === undefined || a.wait > 2.5) return false; const [c, s] = [cos(a.yaw), sin(a.yaw)]; const [u, v] = [(x - a.x) * c + (y - a.y) * s, -(x - a.x) * s + (y - a.y) * c]; return Math.abs(u) < (a.car ? 2.3 : 1) && Math.abs(v) < (a.car ? 1 : 0.45); });
  return { group, step, hit, fleet, crowd };
}
