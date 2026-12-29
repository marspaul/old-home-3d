// 腳踏車的動作：踩、煞車、轉彎、撞牆滑開、上坡變慢。純計算，node 也能跑（測試自動騎能不能逛完整條路線）。
import { follow } from './nav.js';

const { sin, cos, atan2, abs, min, max } = Math;
const clamp = (v, a, b) => min(max(v, a), b); const wrap = (a) => atan2(sin(a), cos(a));
export const MAXV = 7.2; // 26 km/h

/** ctl：{ throttle 0..1, brake 0..1, back, turn -1..1 }；world：{ ground(x,y), blocked(x,y), hit(x,y) } */
export function step(me, ctl, dt, world) {
  const { throttle, brake, back, turn } = ctl;
  if (throttle) me.v += (MAXV - me.v) * 0.55 * dt * throttle; else me.v *= 1 - 0.25 * dt;
  if (brake) me.v = max(0, me.v - 6 * dt);
  if (back && me.v < 0.3 && !throttle) me.v = -0.8; // 倒退牽車
  me.steer += (clamp(turn, -1, 1) * 0.55 - me.steer) * min(1, dt * 6);
  const rate = me.steer * clamp(abs(me.v), 1.4, 4) / 1.05 * (me.v < -0.05 ? -1 : 1) * (abs(me.v) < 0.05 ? 0.5 : 1); // 很慢的時候當作下來牽車，也轉得動
  me.yaw = wrap(me.yaw + rate * dt);
  const nx = me.x + cos(me.yaw) * me.v * dt; const ny = me.y + sin(me.yaw) * me.v * dt;
  const r = 0.45 * Math.sign(me.v || 1);
  const stuck = (x, y) => world.blocked(x + cos(me.yaw) * r, y + sin(me.yaw) * r) || world.hit(x, y);
  me.bump = false;
  const want = Math.hypot(nx - me.x, ny - me.y); const [ox, oy] = [me.x, me.y];
  if (!stuck(nx, ny)) { me.x = nx; me.y = ny; } else if (!stuck(nx, me.y)) { me.x = nx; me.v *= 0.92; } else if (!stuck(me.x, ny)) { me.y = ny; me.v *= 0.92; }
  if (want > 1e-4 && Math.hypot(me.x - ox, me.y - oy) < want * 0.3) { me.x = ox; me.y = oy; me.v *= -0.15; me.bump = true; } // 正面撞上：彈回來一點
  me.dist += abs(me.v) * dt;
  const z = world.ground(me.x, me.y) + 0.07; const zf = world.ground(me.x + cos(me.yaw) * 1.2, me.y + sin(me.yaw) * 1.2) + 0.07;
  me.pitch = atan2(zf - z, 1.2); me.z = z;
  if (me.pitch > 0.03) me.v -= me.pitch * 5 * dt * (throttle ? 0.6 : 1); else if (me.pitch < -0.03) me.v -= me.pitch * 3 * dt;
  me.v = clamp(me.v, -1, 9);
  me.lean += (clamp(-rate * me.v * 0.11, -0.4, 0.4) - me.lean) * min(1, dt * 5);
}

/** 自動騎：看路線前方幾公尺的點，轉過去；彎太大就放慢 */
export function autopilot(me, path, hint) {
  const f = follow(path, me.x, me.y, hint, 2.5 + me.v * 0.45);
  const want = wrap(f.heading - me.yaw);
  const ctl = { turn: clamp(want * 2.4, -1, 1), throttle: abs(want) > 0.8 ? 0.35 : f.left < 12 ? 0.4 : 1, brake: abs(want) > 1.0 && me.v > 2.5 ? 1 : 0, back: false };
  return { i: f.i, ctl };
}
