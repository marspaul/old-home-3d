// 用自動騎從彰化車站照導覽順序逛完 20 家再回老家，檢查每一站都騎得到、不會卡住。node test/tour.mjs
import fs from 'fs'; import zlib from 'zlib'; import path from 'path'; import url from 'url';
import { create_blocked, create_ground, create_nav, follow } from '../src/nav.js';
import { autopilot, step } from '../src/ride.js';

const dir = path.join(path.dirname(url.fileURLToPath(import.meta.url)), '..', 'public', 'world');
const w = JSON.parse(fs.readFileSync(path.join(dir, 'world.json')));
const nav = create_nav(w); const ground = create_ground(w.ground);
const blocked = create_blocked(w.blocked, zlib.gunzipSync(fs.readFileSync(path.join(dir, 'blocked.bin'))));
const poles = w.props.filter((p) => p[0] === 10);
const hit = (x, y) => poles.some((p) => Math.abs(p[1] - x) < 0.5 && Math.abs(p[2] - y) < 0.5);
const st = w.landmarks.find((m) => m.name === '臺鐵彰化車站');
const near = nav.nearest(st.x, st.y, 200, (e) => !['footway', 'path', 'steps'].includes(e.k)); const e = nav.edges[near.edge];
const me = { x: e.pts[near.i][0], y: e.pts[near.i][1], z: 0, yaw: 0, v: 0, steer: 0, lean: 0, pitch: 0, dist: 0 };
const goals = [...w.tour.map((i) => w.shops[i]), w.landmarks.find((m) => m.name === '老家')];
let t = 0; let fails = 0;
for (const g of goals) {
  let p = nav.route(me.x, me.y, g.x, g.y, g.node, (x, y) => !blocked(x, y)); let hint = 0; me.yaw = follow(p, me.x, me.y).heading;
  const t0 = t; let bumps = 0; let ok = false; let lastmove = [me.x, me.y, t];
  while (t - t0 < 900) {
    const f = autopilot(me, p, hint); hint = f.i; step(me, f.ctl, 1 / 30, { ground, blocked, hit }); t += 1 / 30;
    if (me.bump) bumps++;
    if (Math.hypot(g.x - me.x, g.y - me.y) < 8) { ok = true; break; }
    if (t - lastmove[2] > 8) { if (Math.hypot(me.x - lastmove[0], me.y - lastmove[1]) < 3) break; lastmove = [me.x, me.y, t]; }
    const fo = follow(p, me.x, me.y, hint); if (fo.off > 22) { p = nav.route(me.x, me.y, g.x, g.y, g.node, (x, y) => !blocked(x, y)); hint = 0; }
  }
  if (!ok) fails++;
  console.log(ok ? '到了' : '卡住', g.name, `${Math.round(t - t0)} 秒`, `撞牆 ${bumps} 次`, ok ? '' : `在 (${me.x.toFixed(1)}, ${me.y.toFixed(1)})，離店 ${Math.hypot(g.x - me.x, g.y - me.y).toFixed(0)} 公尺`);
  if (!ok) { me.x = g.x; me.y = g.y; }
}
console.log(`共 ${(me.dist / 1000).toFixed(2)} 公里、${Math.round(t / 60)} 分鐘，卡住 ${fails} 站`);
process.exit(fails ? 1 : 0);
