// 小莉、喔ㄍ一、來富。姿勢都用「身體位置＋四隻腳踩在哪」描述，再反推關節，所以腳不會打滑。
// 狗的座標：臉朝 +X、左邊 +Y、Z 朝上，1 = 肩高。
import {
  Bone, BufferAttribute, BufferGeometry, CanvasTexture, Color, DoubleSide, Group, Matrix4, Mesh, MeshBasicMaterial,
  MeshStandardMaterial, PlaneGeometry, Quaternion, Skeleton, SkinnedMesh, SphereGeometry, Vector3,
} from 'three';

const { PI, sin, cos, abs, min, max, hypot, atan2 } = Math;
const clamp = (v, a, b) => min(b, max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => t * t * (3 - 2 * t);
const wrap = (a) => atan2(sin(a), cos(a));
const X = new Vector3(1, 0, 0);
const UP = new Vector3(0, 0, 1);
const PITCH = new Vector3(0, -1, 0); // 正的角度＝頭往上抬
const pitch = (a) => new Quaternion().setFromAxisAngle(PITCH, a);
const turn = (a) => new Quaternion().setFromAxisAngle(UP, a);

// 每隻狗在哪裡休息、怎麼休息、站在客人哪一邊。來富是另外兩隻的媽媽，age 讓牠慢一點、頭低一點
const LIVES = {
  lily: { home: [0.95, 0.3, 1.25], rest: 'lie', side: -0.42, wake: 6.5, delay: 0.15, wag: 5.2 },
  ookii: { home: [2.75, 0.45, 1.75], rest: 'sit', side: 0.02, wake: 7.5, delay: 0, wag: 3.9 },
  laifu: { home: [1.9, -0.55, 0.5], rest: 'sleep', side: 0.46, wake: 5, delay: 0.7, wag: 3.6, age: 1 },
};

const pose = (o = {}) => ({
  px: 0, pz: 0, pitch: 0, bend: 0, neck: 0, head: 0, yaw: 0, tail: 0, uncurl: 0, wag: 0, roll: 0, drop: 0, lid: 0, ear: 0, sway: 0,
  fx: 0, fy: 0, fz: 0, fa: 0, hx: 0, hy: 0, hz: 0, ha: 0, tuck: 0, side: 0, ...o,
});
export const POSES = {
  stand: pose(),
  sit: pose({ px: 0.1, pz: -0.578, pitch: 0.845, neck: 0.12, tail: 0.66, uncurl: 0.12, fx: -0.05, hx: 0.6, hy: 0.06, ha: 1.4 }),
  lie: pose({ pz: -0.585, pitch: 0.27, neck: -0.1, head: -0.05, tail: 0.75, uncurl: 0.12, fx: 0.4, fa: 1.42, hx: 0.6, hy: 0.09, ha: 1.42 }),
  sleep: pose({ pitch: 0.02, neck: -0.35, head: -0.1, yaw: -0.12, tail: 0.75, uncurl: 0.2, roll: 1.5, drop: -0.545, lid: 1, fx: 0.16, fz: 0.15, fa: 0.5, hx: 0.2, hz: 0.13, ha: 0.25, side: 1 }),
};

const shade_tex = () => {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 2, 32, 32, 32);
  r.addColorStop(0, 'rgba(0,0,0,.62)'); r.addColorStop(0.55, 'rgba(0,0,0,.3)'); r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  return new CanvasTexture(c);
};

/** 毛片背面也用正面的光，不然會一閃一閃的黑 */
function one_side(m) {
  m.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
      if (!gl_FrontFacing) { normal = -normal; nonPerturbedNormal = -nonPerturbedNormal; }`);
  };
  return m;
}

/** 眼皮是半顆球殼，a 越大越往上掀 */
const lid_turn = (frame, a) => frame.clone().multiply(new Quaternion().setFromAxisAngle(X, PI / 2)).multiply(new Quaternion().setFromAxisAngle(UP, a));

class Dog {
  constructor(name, info, read, parts, density) {
    Object.assign(this, { name, info, life: LIVES[name] });
    this.root = new Group(); this.root.name = `dog_${name}`; this.root.scale.setScalar(info.size);
    this.inner = new Group(); this.root.add(this.inner);
    this.rest = {}; this.bone = {}; this.dir = {};
    const list = info.bones.map(({ name: n, at, to }) => {
      const b = new Bone();
      b.name = n;
      this.rest[n] = new Vector3(...at);
      this.dir[n] = new Vector3(...to).sub(this.rest[n]);
      this.bone[n] = b;
      this.inner.add(b);
      return b;
    });
    const skeleton = new Skeleton(list, info.bones.map(({ at }) => new Matrix4().makeTranslation(-at[0], -at[1], -at[2])));
    this.tails = info.bones.filter((b) => b.name.startsWith('tail')).map((b) => b.name);
    const add = (geo, mat) => {
      const m = new SkinnedMesh(geo, mat);
      m.frustumCulled = false; m.receiveShadow = true;
      m.bind(skeleton, new Matrix4());
      this.inner.add(m);
      return m;
    };
    this.skin = add(skin_geometry(info.skin, read), parts.skin);
    this.fur = add(fur_geometry(info.fur, read, density), parts.fur);
    const [ex, ey, ez, er] = info.eye;
    const { almond } = info;
    const matte = (c, roughness) => new MeshStandardMaterial({ color: new Color(...c), roughness });
    // 眼皮是一片片半顆球殼；喔ㄍ一的眼睛細長，黑邊和毛色各一片，上下都有
    const shells = almond ? almond.shells.map((q) => ({ ...q, mat: matte(q.col, 0.8) })) : [{ up: 1, a: 0.35, r: 1.13, mat: matte(info.lid.map((v) => v * 0.62), 0.9) }];
    const iris = almond && matte(info.iris, 0.12);
    this.lids = [];
    for (const g of [1, -1]) {
      const spot = new Vector3(ex, g * ey, ez).sub(this.rest.head);
      const put = (geo, mat, r) => {
        const m = new Mesh(geo, mat);
        m.scale.setScalar(er * r); m.position.copy(spot);
        this.bone.head.add(m);
        return m;
      };
      put(parts.eye_geo, parts.eye, 1);
      const frame = almond ? turn(g * 0.5).multiply(new Quaternion().setFromAxisAngle(X, g * almond.slant)) : new Quaternion();
      if (almond) {
        const look = frame.clone().multiply(pitch(0.1)).multiply(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), X));
        put(parts.iris_geo, iris, 1.012).quaternion.copy(look);
        put(parts.pupil_geo, parts.eye, 1.022).quaternion.copy(look);
      }
      for (const { up, a, r, mat } of shells) {
        const m = put(parts.lid_geo, mat, r);
        m.quaternion.copy(lid_turn(frame, up > 0 ? a : PI - a));
        if (up > 0) this.lids.push({ m, frame, a, shut: almond ? a - (shells[0].a + shells[2].a) * 1.06 : -1.45 });
      }
    }
    this.shadow = new Mesh(parts.shade_geo, parts.shade);
    this.shadow.renderOrder = 1;
    this.t = Math.random() * 9; this.phase = 0; this.speed = 0; this.path = []; this.aim = null; this.best = 0; this.stuck = 0; this.mood = 0; this.blink = 2; this.closed = 0;
    this.look = { yaw: 0, pitch: 0 };
    this.at = new Vector3(); this.face = 0; this.state = 'rest'; this.wait = 0;
    this.now = { ...POSES[this.life.rest] }; this.from = null; this.queue = [];
    this.go_home(true);
  }

  go_home(instant) {
    const [x, y, a] = this.life.home;
    if (instant) { this.at.set(x, y, 0.12); this.face = a; }
  }

  /** 排一串姿勢，一個接一個過去 */
  act(...steps) {
    this.queue = steps.map(([to, dur]) => ({ to, dur: dur * (this.life.age ? 1.6 : 1) }));
    this.from = null;
    this.posture = steps.at(-1)[0];
  }

  step_pose(dt) {
    const q = this.queue[0];
    if (!q) return;
    this.from ??= { ...this.now };
    q.t = min(1, (q.t ?? 0) + dt / q.dur);
    const k = smooth(q.t);
    for (const key of Object.keys(this.now)) this.now[key] = lerp(this.from[key], POSES[q.to][key], k);
    if (q.t >= 1) { this.queue.shift(); this.from = null; }
  }

  animate(dt, calm) {
    this.t += dt;
    this.step_pose(dt);
    const { bone, rest, dir, now, t } = this;
    const p = { ...now };
    const awake = 1 - p.roll / 1.5;
    if (!calm) {
      const breath = sin(t * (awake > 0.5 ? 2.1 : 1.35));
      p.pz += breath * 0.004; p.bend += breath * 0.012;
      this.blink -= dt;
      if (this.blink < 0) this.blink = 2 + Math.random() * 4;
    }
    const wink = this.blink < 0.16 && !calm ? sin((this.blink / 0.16) * PI) : 0;
    const go = clamp(this.speed / 0.5, 0, 1);
    const trot = smooth(clamp((this.speed - 1.2) / 0.8, 0, 1));
    if (this.life.age) {
      const calm_down = awake * (1 - 0.6 * this.mood);
      p.neck -= 0.2 * calm_down; p.tail += 0.35 * calm_down * clamp(1 + p.pz / 0.3, 0, 1);
      p.drop += 0.03 * (1 - awake); // 身體比較厚，側躺時墊高
    }
    p.pz += go * (lerp(0.008, 0.018, trot) * cos(this.phase * 4 * PI) - lerp(0.03, 0.055, trot));
    p.pitch += go * 0.012 * sin(this.phase * 4 * PI);
    const wag = sin(t * 2 * PI * this.life.wag) * this.mood;
    p.sway = wag * 0.05;

    const set = (n, pos, rot) => { bone[n].position.copy(pos); bone[n].quaternion.copy(rot); };
    const carry = (from, n, rot) => { // n 跟著 from 走，再套自己的角度
      const pos = rest[n].clone().sub(rest[from]).applyQuaternion(bone[from].quaternion).add(bone[from].position);
      set(n, pos, rot);
      return pos;
    };
    const body = turn(p.sway).multiply(pitch(p.pitch));
    set('pelvis', rest.pelvis.clone().add(new Vector3(p.px, 0, p.pz)), body);
    let r = body.clone();
    for (const [i, n] of ['loin', 'ribs', 'chest'].entries()) {
      const prev = ['pelvis', 'loin', 'ribs'][i];
      r = turn(-p.sway * 0.6 + this.look.yaw * 0.05).multiply(r).multiply(pitch(p.bend / 3));
      carry(prev, n, r);
    }
    const yaw = p.yaw + this.look.yaw;
    const up = p.neck + this.look.pitch;
    carry('chest', 'neck', turn(yaw * 0.45).multiply(pitch(up * 0.55 + p.pitch * 0.12)));
    const tilt = new Quaternion().setFromAxisAngle(X, this.look.tilt ?? 0);
    carry('neck', 'head', turn(yaw).multiply(pitch(up + p.head)).multiply(tilt));
    for (const [n, g] of [['earL', 1], ['earR', -1]]) {
      const flick = this.flick && this.flick.n === n ? sin(this.flick.t * 40) * 0.25 * this.flick.t : 0;
      carry('head', n, bone.head.quaternion.clone().multiply(new Quaternion().setFromAxisAngle(X, g * (flick - 0.1 * this.mood))));
    }
    if (this.flick) { this.flick.t -= dt; if (this.flick.t < 0) this.flick = null; } else if (!calm && Math.random() < dt * 0.12) this.flick = { n: Math.random() < 0.5 ? 'earL' : 'earR', t: 0.4 };
    let tr = turn(p.sway).multiply(pitch(p.tail + p.pitch * 0.35 - 0.12 * this.mood));
    this.tails.forEach((n, i) => {
      const lag = sin(t * 2 * PI * this.life.wag - i * 0.5) * this.mood * (i ? 0.2 : 0.42);
      tr = turn(lag).multiply(tr).multiply(pitch(i ? p.uncurl : 0));
      carry(i ? this.tails[i - 1] : 'pelvis', n, tr.clone());
    });
    for (const [s, g] of [['L', 1], ['R', -1]]) {
      this.leg(p, s, g, go, trot, true);
      this.leg(p, s, g, go, trot, false);
    }
    const roll = new Quaternion().setFromAxisAngle(X, -p.roll);
    this.inner.quaternion.copy(roll);
    this.inner.position.set(0, 0, 0.72 + p.drop).sub(new Vector3(0, 0, 0.72).applyQuaternion(roll));
    const shut = max(p.lid, wink);
    for (const { m, frame, a, shut: end } of this.lids) m.quaternion.copy(lid_turn(frame, lerp(a, end, shut)));
    // 影子
    const flat = smooth(clamp((0.6 - (rest.pelvis.z + p.pz + p.drop)) / 0.3, 0, 1));
    const s = this.info.size;
    this.shadow.scale.set(s * 1.75, s * lerp(0.62, 0.95, max(flat, p.roll / 1.5)), 1);
    this.shadow.rotation.z = this.face;
    this.shadow.position.set(this.at.x, this.at.y, this.at.z + 0.012);
    this.root.position.copy(this.at);
    this.root.rotation.z = this.face;
  }

  leg(p, s, g, go, trot, front) {
    const { bone, rest, dir } = this;
    const [a, b, c, d, host] = front ? ['arm', 'fore', 'wrist', 'paw', 'chest'] : ['thigh', 'shank', 'hock', 'toe', 'pelvis'];
    const [A, B, C, D] = [a, b, c, d].map((n) => n + s);
    const foot = rest[D].clone();
    foot.x += front ? p.fx : p.hx; foot.y += g * (front ? p.fy : p.hy); foot.z += front ? p.fz : p.hz;
    let ankle = front ? p.fa : p.ha;
    let flex = 0;
    if (p.side && g > 0) { foot.y -= p.side * 0.1; foot.x += p.side * 0.07; }
    if (go > 0) {
      const base = front ? (s === 'L' ? lerp(0.25, 0.5, trot) : lerp(0.75, 1, trot)) : (s === 'L' ? 0 : 0.5);
      const ph = (this.phase + base) % 1;
      const duty = lerp(0.64, 0.46, trot);
      const L = this.stride * go;
      const before = foot.x;
      if (ph < duty) foot.x += L * (0.5 - ph / duty);
      else {
        const k = (ph - duty) / (1 - duty);
        foot.x += L * (smooth(k) - 0.5); foot.z += go * lerp(0.085, 0.13, trot) * sin(PI * k);
        flex = go * sin(PI * k) * (front ? 1.1 : 0.7);
      }
      ankle += flex * 0.8 + clamp((foot.x - before) * 1.9, -0.75, 0.45);
    }
    const joint = rest[C].clone().sub(rest[D]).applyQuaternion(pitch(ankle)).add(foot);
    const hip = rest[A].clone().sub(rest[host]).applyQuaternion(bone[host].quaternion).add(bone[host].position);
    const [la, lb] = [dir[A].length(), dir[B].length()];
    const line = joint.clone().sub(hip);
    const far = line.length();
    const len = clamp(far, abs(la - lb) + 0.004, la + lb - 0.002);
    this.gap = max(this.gap ?? 0, far - (la + lb - 0.002)); // 腳搆不到地多少，檢查用
    line.divideScalar(far || 1);
    const low = clamp((0.45 - hip.z) / 0.25, 0, 1);
    const pole = front ? new Vector3(-1, g * 0.15, -0.35 * low) : new Vector3(1, g * (0.12 + 0.95 * low), 0.25 + 0.45 * low);
    pole.addScaledVector(line, -pole.dot(line)).normalize();
    const ca = clamp((la * la + len * len - lb * lb) / (2 * la * len), -1, 1);
    const knee = hip.clone().addScaledVector(line, la * ca).addScaledVector(pole, la * Math.sqrt(1 - ca * ca));
    const end = hip.clone().addScaledVector(line, len);
    const aim = (n, from, to) => { bone[n].position.copy(from); bone[n].quaternion.setFromUnitVectors(dir[n].clone().normalize(), to.clone().sub(from).normalize()); };
    aim(A, hip, knee); aim(B, knee, end);
    bone[C].position.copy(end); bone[C].quaternion.copy(pitch(ankle));
    bone[D].position.copy(rest[D]).sub(rest[C]).applyQuaternion(bone[C].quaternion).add(end); bone[D].quaternion.copy(pitch(-flex));
  }

  get stride() { return lerp(0.48, 0.6, smooth(clamp((this.speed - 1.2) / 0.8, 0, 1))); }

  /** 沿著路線走；回傳還有沒有在走 */
  walk(dt, top, ok = () => true, see = () => true) {
    const goal = this.path[0];
    let want = 0;
    if (goal) {
      const [dx, dy] = [goal[0] - this.at.x, goal[1] - this.at.y];
      const d = hypot(dx, dy);
      const off = wrap(atan2(dy, dx) - this.face);
      this.face += clamp(off, -1, 1) * min(1, dt * 7);
      const left = d + this.path.slice(1).reduce((n, q, i) => n + hypot(q[0] - this.path[i][0], q[1] - this.path[i][1]), 0);
      want = min(top, 0.35 + left * 1.6) * max(0.12, cos(clamp(off, -1.5, 1.5)));
      const next = this.path[1];
      if (d < 0.07 || (next && d < 0.22 && see([this.at.x, this.at.y], next))) this.path.shift();
    }
    this.speed = lerp(this.speed, want, min(1, dt * 6));
    if (!goal && this.speed < 0.05) this.speed = 0;
    const [mx, my] = [cos(this.face) * this.speed * dt, sin(this.face) * this.speed * dt];
    const { x, y } = this.at;
    const step = [[mx, my], [mx, 0], [0, my]].find(([a, b]) => ok(x + a, y + b));
    if (step) { this.at.x += step[0]; this.at.y += step[1]; }
    // 半秒內沒有更靠近下一個點，就算卡住（牆角，或那個點上趴著別隻狗）
    const left = goal ? hypot(goal[0] - this.at.x, goal[1] - this.at.y) : 0;
    if (goal !== this.aim || left < this.best - 0.03) { this.aim = goal; this.best = left; this.stuck = 0; } else this.stuck += dt;
    const duty = lerp(0.64, 0.46, smooth(clamp((this.speed - 1.2) / 0.8, 0, 1)));
    this.phase = (this.phase + (this.speed * duty * dt) / (this.stride * max(0.2, min(1, this.speed / 0.5)) * this.info.size)) % 1;
    return Boolean(goal) || this.speed > 0;
  }

  turn_to(x, y, dt) {
    const off = wrap(atan2(y - this.at.y, x - this.at.x) - this.face);
    this.face += clamp(off, -1, 1) * min(1, dt * 3.2);
    return abs(off);
  }

  watch(who, dt) {
    let [yaw, up, tilt] = [0, 0, 0];
    if (who) {
      const s = this.info.size;
      const [dx, dy] = [who.x - this.at.x, who.y - this.at.y];
      yaw = clamp(wrap(atan2(dy, dx) - this.face), -1.15, 1.15);
      up = clamp(atan2(who.z - this.at.z - s, max(0.4, hypot(dx, dy) - 0.6 * s)), -0.2, 0.62);
      tilt = this.mood > 0.6 ? 0.16 * sin(this.t * 0.7) : 0;
    }
    const k = min(1, dt * 5);
    this.look.yaw = lerp(this.look.yaw, yaw, k); this.look.pitch = lerp(this.look.pitch, up, k); this.look.tilt = lerp(this.look.tilt ?? 0, tilt, k);
  }
}

function skin_geometry(s, read) {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(unpack(read(s.pos)), 3));
  g.setAttribute('normal', new BufferAttribute(read(s.nrm), 3, true));
  g.setAttribute('color', new BufferAttribute(square(read(s.col)), 3, true));
  g.setAttribute('skinIndex', new BufferAttribute(read(s.bone), 4));
  g.setAttribute('skinWeight', new BufferAttribute(read(s.weight), 4, true));
  g.setIndex(new BufferAttribute(read(s.index), 1));
  return g;
}

/** 每根毛一片三角形：根部暗、尖端亮 */
function fur_geometry(s, read, density) {
  const [a, b, tip, nrm, col, bone, weight] = ['a', 'b', 'tip', 'nrm', 'col', 'bone', 'weight'].map((k) => read(s[k]));
  const n = Math.floor((a.length / 3) * density);
  const wide = 2.1 / Math.sqrt(density);
  const pos = new Float32Array(n * 9); const nn = new Int8Array(n * 9); const cc = new Uint16Array(n * 9);
  const bi = new Uint8Array(n * 12); const bw = new Uint8Array(n * 12);
  const k = 1.6 / 32767;
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < 3; j++) {
      const [p, q] = [a[i * 3 + j] * k, b[i * 3 + j] * k];
      const [m, h] = [(p + q) / 2, ((q - p) / 2) * wide];
      pos[i * 9 + j] = m - h; pos[i * 9 + 3 + j] = m + h; pos[i * 9 + 6 + j] = tip[i * 3 + j] * k;
      const c = (col[i * 3 + j] / 255) ** 2 * 65535;
      for (let v = 0; v < 3; v++) { nn[i * 9 + v * 3 + j] = nrm[i * 3 + j]; cc[i * 9 + v * 3 + j] = min(65535, c * (v < 2 ? 0.62 : 1.2)); }
    }
    for (let v = 0; v < 3; v++) for (let j = 0; j < 4; j++) { bi[i * 12 + v * 4 + j] = bone[i * 4 + j]; bw[i * 12 + v * 4 + j] = weight[i * 4 + j]; }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(pos, 3));
  g.setAttribute('normal', new BufferAttribute(nn, 3, true));
  g.setAttribute('color', new BufferAttribute(cc, 3, true));
  g.setAttribute('skinIndex', new BufferAttribute(bi, 4));
  g.setAttribute('skinWeight', new BufferAttribute(bw, 4, true));
  return g;
}
const unpack = (a) => Float32Array.from(a, (v) => (v * 1.6) / 32767);
const square = (a) => Uint16Array.from(a, (v) => (v / 255) ** 2 * 65535);

/** 家門口的路況格子：找路、查地面高度 */
class Ground {
  constructor(info, read) {
    Object.assign(this, info);
    this.maps = Object.fromEntries(Object.entries(info.eras).map(([k, v]) => [k, read(v)]));
    this.map = this.maps.now;
  }

  cell(x, y) { return [Math.floor((x - this.x) / this.cell_size), Math.floor((y - this.y) / this.cell_size)]; }
  get cell_size() { return this.info_cell; }
  free(i, j) { return i >= 0 && j >= 0 && i < this.nx && j < this.ny && this.map[j * this.nx + i] > 0; }
  center(i, j) { return [this.x + (i + 0.5) * this.cell_size, this.y + (j + 0.5) * this.cell_size]; }
  height(x, y) {
    const [i, j] = this.cell(x, y);
    return this.free(i, j) ? (this.map[j * this.nx + i] - 1) / 200 : null;
  }

  near(x, y) {
    const [i, j] = this.cell(x, y);
    let best = null;
    for (let r = 0; r < 14 && !best; r++) {
      for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) {
        if (max(abs(a), abs(b)) !== r || !this.free(i + a, j + b)) continue;
        const d = hypot(a, b);
        if (!best || d < best[2]) best = [i + a, j + b, d];
      }
    }
    return best;
  }

  /** 兩點之間走不走得過去；side 是兩側要留的空間，免得擦到牆角 */
  clear(p, q, side = 0.1) {
    const [dx, dy] = [q[0] - p[0], q[1] - p[1]];
    const far = hypot(dx, dy) || 1;
    const n = Math.ceil(far / 0.04) || 1;
    for (let k = 0; k <= n; k++) for (const o of side ? [-side, 0, side] : [0]) {
      if (!this.free(...this.cell(p[0] + (dx * k) / n - (dy / far) * o, p[1] + (dy * k) / n + (dx / far) * o))) return false;
    }
    return true;
  }

  route(from, to) {
    const s = this.near(...from); const e = this.near(...to);
    if (!s || !e) return [];
    const id = (i, j) => j * this.nx + i;
    const cost = new Map([[id(s[0], s[1]), 0]]); const back = new Map();
    const open = [[0, s[0], s[1]]];
    const goal = id(e[0], e[1]);
    let found = false;
    while (open.length) {
      let m = 0;
      for (let k = 1; k < open.length; k++) if (open[k][0] < open[m][0]) m = k;
      const [, i, j] = open.splice(m, 1)[0];
      const here = id(i, j);
      if (here === goal) { found = true; break; }
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
        if ((!a && !b) || !this.free(i + a, j + b) || (a && b && (!this.free(i + a, j) || !this.free(i, j + b)))) continue;
        const c = cost.get(here) + hypot(a, b); const n = id(i + a, j + b);
        if (c < (cost.get(n) ?? Infinity) - 1e-9) { cost.set(n, c); back.set(n, here); open.push([c + hypot(e[0] - i - a, e[1] - j - b), i + a, j + b]); }
      }
    }
    if (!found) return [];
    const pts = [];
    for (let n = goal; n !== undefined; n = back.get(n)) pts.unshift(this.center(n % this.nx, Math.floor(n / this.nx)));
    const out = [];
    let k = 0;
    while (k < pts.length - 1) {
      let far = pts.length - 1;
      while (far > k + 1 && !this.clear(pts[k], pts[far])) far--;
      out.push(pts[far]); k = far;
    }
    return out;
  }
}

export async function load_dogs(url, { calm = false, density = 1 } = {}) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`狗狗檔案載入失敗 ${res.status}`);
  const buf = await res.arrayBuffer();
  const size = new Uint32Array(buf, 0, 1)[0];
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, size)));
  const kinds = { int16: Int16Array, int8: Int8Array, uint8: Uint8Array, uint32: Uint32Array };
  const read = ([at, kind, n]) => new kinds[kind](buf, 4 + size + at, n);
  const parts = {
    skin: new MeshStandardMaterial({ vertexColors: true, roughness: 0.62 }),
    fur: one_side(new MeshStandardMaterial({ vertexColors: true, roughness: 0.78, side: DoubleSide })),
    eye: new MeshStandardMaterial({ color: new Color(0.012, 0.006, 0.004), roughness: 0.12 }),
    eye_geo: new SphereGeometry(1, 20, 14), lid_geo: new SphereGeometry(1, 20, 10, 0, PI * 2, 0, PI / 2),
    iris_geo: new SphereGeometry(1, 20, 6, 0, PI * 2, 0, 0.92), pupil_geo: new SphereGeometry(1, 20, 4, 0, PI * 2, 0, 0.5),
    shade_geo: new PlaneGeometry(1, 1), shade: new MeshBasicMaterial({ map: shade_tex(), transparent: true, depthWrite: false }),
  };
  const { cell, ...grid } = head.grid;
  const ground = new Ground({ ...grid, info_cell: cell }, read);
  const group = new Group();
  group.name = 'dogs'; group.rotation.x = -PI / 2;
  const dogs = Object.entries(head.dogs).map(([name, info]) => new Dog(name, info, read, parts, density));
  for (const d of dogs) { group.add(d.root, d.shadow); d.animate(0, true); }

  /** who：客人眼睛的位置（建模座標）；yaw：客人看的方向。沒有人在街上走就傳 null */
  function think(d, who, dt) {
    const { life } = d;
    const home_far = who ? hypot(who.x - 1.9, who.y) : Infinity;
    const near = who ? hypot(who.x - d.at.x, who.y - d.at.y) : Infinity;
    const slot = () => {
      const a = who.yaw + life.side;
      return [who.x + cos(a) * 1.75, who.y + sin(a) * 1.75];
    };
    let mood = 0; let eyes = null;
    d.wait -= dt;
    switch (d.state) {
      case 'rest':
        if (near < life.wake) { d.state = 'notice'; d.wait = 0.55 + life.delay; }
        break;
      case 'notice':
        eyes = who; mood = 0.35;
        if (!who) d.state = 'rest';
        else if (d.wait < 0) { d.act(...(life.rest === 'sleep' ? [['lie', 0.7], ['stand', 0.75]] : [['stand', life.rest === 'lie' ? 0.8 : 0.6]])); d.state = 'rise'; }
        break;
      case 'rise':
        eyes = who; mood = 0.8;
        if (!d.queue.length) { d.state = 'come'; d.wait = 0; }
        break;
      case 'come':
        eyes = who; mood = 1;
        if (home_far > 15) { d.state = 'leave'; d.path = []; break; }
        if (d.wait < 0) { d.path = ground.route([d.at.x, d.at.y], slot()); d.wait = 0.5; d.goal = d.path.at(-1); }
        if (!d.path.length || (d.goal && hypot(d.goal[0] - d.at.x, d.goal[1] - d.at.y) < 0.12)) { d.path = []; if (d.speed === 0) { d.state = 'greet'; d.wait = 0.9; d.sat = false; } }
        break;
      case 'greet':
        eyes = who; mood = 1;
        if (home_far > 15) { d.sat ? d.act(['stand', 0.6]) : 0; d.state = 'leave'; break; }
        if (near > 3 || near < 0.55) { if (d.sat) d.act(['stand', 0.55]); d.state = 'rise'; break; }
        if (!d.sat) { const off = d.turn_to(who.x, who.y, dt); if (off < 0.25 && d.wait < 0) { d.act(['sit', 0.75]); d.sat = true; } } else if (abs(wrap(atan2(who.y - d.at.y, who.x - d.at.x) - d.face)) > 1.25) { d.act(['stand', 0.5]); d.sat = false; d.wait = 0.6; }
        break;
      case 'leave':
        if (d.queue.length) break;
        if (near < 5 && home_far < 13) { d.state = 'come'; d.wait = 0; break; }
        if (d.goal !== life.home) { d.path = [...ground.route([d.at.x, d.at.y], life.home), [life.home[0], life.home[1]]]; d.goal = life.home; }
        if (!d.path.length && d.speed === 0) {
          const [x, y, a] = life.home;
          if (d.turn_to(x + cos(a), y + sin(a), dt) < 0.08) { d.act(...(life.rest === 'sleep' ? [['lie', 1], ['sleep', 1]] : [[life.rest, 1]])); d.state = 'rest'; }
        }
        break;
    }
    const top = (d.state === 'come' ? (near > 2.8 ? 2.2 : 1.3) : 1.05) * (life.age ? 0.65 : 1);
    // 卡住了：看得到再下一個點就直接去，不然退回格子中央重新找路
    if (d.stuck > 0.5 && d.goal) {
      const here = [d.at.x, d.at.y];
      if (d.path[1] && ground.clear(here, d.path[1])) d.path.shift();
      else d.path = [ground.center(...ground.cell(...here)), ...ground.route(here, d.goal), [d.goal[0], d.goal[1]]];
      d.stuck = 0;
    }
    if (d.state === 'come' || d.state === 'leave' || d.speed) d.walk(dt, top, (x, y) => ground.height(x, y) !== null, (p, q) => ground.clear(p, q));
    d.mood = lerp(d.mood, mood, min(1, dt * 4));
    if (d.mood < 0.004) d.mood = 0;
    d.watch(eyes, dt);
    const h = ground.height(d.at.x, d.at.y);
    if (h !== null) d.at.z = lerp(d.at.z, h, min(1, dt * 9));
  }

  /** 狗跟狗不要疊在一起 */
  function spread(dt) {
    for (const [i, a] of dogs.entries()) for (const b of dogs.slice(i + 1)) {
      const [dx, dy] = [b.at.x - a.at.x, b.at.y - a.at.y];
      const d = hypot(dx, dy) || 0.01;
      const push = max(0, 0.62 - d) * min(1, dt * 5);
      for (const [q, s] of [[a, -1], [b, 1]]) {
        if (!push || !q.speed) continue;
        const [x, y] = [q.at.x + (dx / d) * push * s, q.at.y + (dy / d) * push * s];
        if (ground.height(x, y) !== null) { q.at.x = x; q.at.y = y; }
      }
    }
  }

  return {
    group, dogs, ground,
    set_era(name) {
      ground.map = ground.maps[name];
      for (const d of dogs) { d.state = 'rest'; d.path = []; d.queue = []; d.goal = null; d.speed = 0; d.mood = 0; d.now = { ...POSES[d.life.rest] }; d.go_home(true); d.animate(0, true); }
    },
    /** 天黑時影子要淡 */
    set_light(k) { parts.shade.opacity = k; },
    step(dt, who) {
      for (const d of dogs) think(d, who, dt);
      spread(dt);
      for (const d of dogs) d.animate(dt, calm);
    },
    get busy() { return dogs.some((d) => d.state !== 'rest' || d.queue.length); },
  };
}
