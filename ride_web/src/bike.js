// 黃白色的公共自行車（沒有商標）和騎士。車頭朝 -Z，原點在兩輪中間的地面。
import {
  BoxGeometry, CapsuleGeometry, CatmullRomCurve3, CylinderGeometry, ExtrudeGeometry, Group, Mesh, MeshStandardMaterial, SphereGeometry, TubeGeometry, Vector3,
} from 'three';

import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

import { bake, build_cockpit, fender, ring, rounded, saddle } from './cockpit.js';
import { lit } from './material.js';
import { create_rig } from './people.js';

const V = (x, y, z) => new Vector3(x, y, z);
const mat = (color, roughness = 0.45, metalness = 0) => lit(new MeshStandardMaterial({ color, roughness, metalness }));
const M = {
  white: mat('#ecebe5', 0.35), yellow: mat('#f0a00c', 0.32), black: mat('#17181a', 0.7), rubber: mat('#1b1b1c', 0.92), metal: mat('#c3c6c8', 0.34, 0.8), basket: mat('#5f6469', 0.62), cable: mat('#8d9296', 0.5, 0.4),
  grey: mat('#6a6f74', 0.55, 0.3), glove: mat('#2b2d31', 0.85), skin: mat('#c89672', 0.6), sleeve: mat('#3d6b8f', 0.85), pants: mat('#2f3745', 0.9), shoe: mat('#e7e4dc', 0.7), helmet: mat('#f0efe9', 0.35), red: new MeshStandardMaterial({ color: '#6a0f0c', emissive: '#ff2a18', emissiveIntensity: 0.6 }),
  lamp: new MeshStandardMaterial({ color: '#ffffff', emissive: '#fff3d8', emissiveIntensity: 0.4 }),
};
const tube = (pts, r, m, seg = 20, k = 10) => new Mesh(new TubeGeometry(new CatmullRomCurve3(pts), seg, r, k), m);
const ball = (r, m, at) => { const o = new Mesh(new SphereGeometry(r, 16, 12), m); o.position.copy(at); return o; };
const box = (w, h, d, m, at) => { const o = new Mesh(new BoxGeometry(w, h, d), m); o.position.copy(at); return o; };
/** 兩點之間的膠囊，之後可以再擺 */
function limb(r, m, len) { const o = new Mesh(new CapsuleGeometry(r, len, 5, 12), m); o.userData.len = len; return o; }
const UP = V(0, 1, 0);
function span(o, a, b) { o.position.addVectors(a, b).multiplyScalar(0.5); o.quaternion.setFromUnitVectors(UP, b.clone().sub(a).normalize()); }

function wheel(small) {
  const g = new Group(); const R = 0.31;
  const hub = new Mesh(new CylinderGeometry(0.02, 0.02, 0.1, 16), M.metal); hub.rotation.x = Math.PI / 2; g.add(ring(R, 0.026, M.rubber), ring(R - 0.026, 0.012, M.metal, 8), hub);
  for (const z of [-0.036, 0.036]) { const f = new Mesh(new CylinderGeometry(0.036, 0.036, 0.004, 20), M.metal); f.rotation.x = Math.PI / 2; f.position.z = z; g.add(f); }
  const n = small ? 18 : 32; const up = V(0, 1, 0); // 鋼絲交叉編，從花鼓邊緣切出去
  for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; const b = a + (i % 4 < 2 ? 1 : -1) * 0.95; const z = (i % 2 - 0.5) * 0.072; const [p, q] = [V(Math.cos(b) * 0.033, Math.sin(b) * 0.033, z), V(Math.cos(a) * (R - 0.034), Math.sin(a) * (R - 0.034), z * 0.12)]; const s = new Mesh(new CylinderGeometry(0.0012, 0.0012, p.distanceTo(q), 4), M.metal); s.position.copy(p).add(q).multiplyScalar(0.5); s.quaternion.setFromUnitVectors(up, q.sub(p).normalize()); g.add(s); }
  bake(g); const turn = new Group(); turn.add(g); turn.rotation.y = Math.PI / 2; turn.userData.spin = g; turn.userData.keep = true;
  return turn;
}

function hand(side) {
  const g = new Group();
  const palm = new Mesh(new SphereGeometry(0.05, 16, 12), M.glove); palm.scale.set(1.0, 0.55, 0.82); palm.position.set(0, 0.026, 0.012); g.add(palm);
  for (let i = 0; i < 4; i++) {
    const x = (i - 1.5) * 0.0215;
    g.add(tube([V(x, 0.036, -0.018), V(x, 0.03, -0.045), V(x, 0.0, -0.053), V(x, -0.02, -0.032)], 0.0112 - Math.abs(i - 1.4) * 0.0006, M.glove, 10, 8), ball(0.0112, M.glove, V(x, -0.02, -0.032)), ball(0.0118, M.glove, V(x, 0.036, -0.018)));
  }
  g.add(tube([V(-side * 0.036, 0.022, 0.012), V(-side * 0.056, 0.012, -0.012), V(-side * 0.052, -0.012, -0.03)], 0.0125, M.glove, 8, 8));
  return g;
}

export function create_bike(small = false) {
  const root = new Group(); const lean = new Group(); root.add(lean);
  const frame = new Group(); const front = new Group(); const steer = new Group();
  lean.add(frame, front);
  // 車架
  const head = V(0, 0.72, -0.4); const crank = V(0, 0.29, 0.02); const rear = V(0, 0.335, 0.5);
  frame.add(tube([V(0, 0.76, -0.4), V(0, 0.52, -0.27), V(0, 0.33, -0.06), crank], 0.029, M.white), tube([crank, V(0, 0.58, 0.12), V(0, 0.86, 0.22)], 0.022, M.white),
    tube([V(0, 0.86, 0.22), V(0, 0.98, 0.255)], 0.015, M.metal));
  for (const s of [-1, 1]) frame.add(tube([crank.clone().setX(s * 0.03), rear.clone().setX(s * 0.062)], 0.013, M.white, 6), tube([V(s * 0.02, 0.6, 0.13), rear.clone().setX(s * 0.062)], 0.01, M.white, 6));
  const seat = saddle(M.black); seat.position.set(0, 1.0, 0.27); seat.rotation.x = 0.04; frame.add(seat, tube([V(0, 0.965, 0.235), V(0, 0.985, 0.3)], 0.012, M.metal, 4));
  for (const y of [0.852, 0.872]) { const o = new Mesh(new CylinderGeometry(0.0255, 0.0255, 0.012, 18), M.metal); o.position.set(0, y, 0.217 + (y - 0.852) * 0.3); o.rotation.x = 0.28; frame.add(o); }
  const back = wheel(small); back.position.copy(rear);
  // 後輪的黃色側蓋，尾巴往後翹，中間讓輪子露出來
  const skirt = rounded([[0.13, 0.36], [0.2, 0.66], [0.42, 0.745], [0.72, 0.715], [0.93, 0.715], [0.915, 0.63], [0.78, 0.6], [0.7, 0.5], [0.56, 0.53], [0.4, 0.49], [0.32, 0.36]], [0.03, 0.12, 0.14, 0.12, 0.015, 0.03, 0.08, 0.06, 0.08, 0.08, 0.03]);
  for (const s of [-1, 1]) { const o = new Mesh(new ExtrudeGeometry(skirt, { depth: 0.006, bevelEnabled: true, bevelSize: 0.004, bevelThickness: 0.004, bevelSegments: 3, curveSegments: 12 }), M.yellow); o.rotation.y = -Math.PI / 2; o.position.x = s * 0.047 + 0.003; frame.add(o); }
  const back_fender = fender(0.372, 0.75, 2.2, 0.05, M.yellow); back_fender.position.copy(rear); frame.add(back, back_fender, box(0.07, 0.034, 0.014, M.red, V(0, 0.678, 0.915)), box(0.088, 0.05, 0.012, M.black, V(0, 0.678, 0.906)));
  const cranks = new Group(); cranks.userData.keep = true; cranks.position.copy(crank); const pedals = [];
  for (const s of [-1, 1]) {
    cranks.add(tube([V(s * 0.075, 0, 0), V(s * 0.08, -s * 0.16, 0)], 0.01, M.grey, 4));
    const p = box(0.09, 0.02, 0.07, M.black, V(s * 0.13, -s * 0.165, 0)); pedals.push(p); cranks.add(p);
  }
  frame.add(cranks);
  // 前叉、龍頭、籃子
  front.position.copy(head); front.rotation.x = 0.0; front.add(steer);
  const L = (x, y, z) => V(x, y - head.y, z - head.z);
  const wheel_f = wheel(small); wheel_f.position.copy(L(0, 0.335, -0.56)); const ff = fender(0.352, 0.45, 2.75, 0.036, M.yellow); ff.position.copy(wheel_f.position); steer.add(wheel_f, ff);
  for (const s of [-1, 1]) steer.add(tube([L(0, 0.725, -0.415), L(s * 0.05, 0.69, -0.425), L(s * 0.058, 0.6, -0.455), L(s * 0.06, 0.335, -0.56)], 0.0135, M.white, 20, 12));
  const { paint } = build_cockpit({ steer, L, M, tube, ball, box, lit, small });

  // 手：第一人稱和背後視角共用
  const hands = [-1, 1].map((s) => { const h = hand(s); h.userData.keep = true; h.position.copy(L(s * 0.258, 1.081, -0.168)); h.rotation.set(0.18, -s * 0.55, 0); steer.add(h); return h; });
  const arms = [-1, 1].map(() => { const a = [limb(0.036, M.sleeve, 0.24), limb(0.046, M.sleeve, 0.24), limb(0.031, M.skin, 0.09)]; lean.add(...a); return a; });
  const legs = [-1, 1].map(() => { const a = [limb(0.068, M.pants, 0.34), limb(0.05, M.pants, 0.32), box(0.085, 0.07, 0.25, M.shoe, V(0, 0, 0))]; lean.add(...a); return a; });
  const body = new Group(); lean.add(body);
  const torso = new Mesh(new CapsuleGeometry(0.145, 0.3, 8, 18), M.sleeve); torso.scale.set(1.12, 1, 0.78); torso.position.set(0, 1.28, 0.2); torso.rotation.x = -0.24;
  const hip = new Mesh(new SphereGeometry(0.16, 18, 12), M.pants); hip.scale.set(1, 0.72, 0.95); hip.position.set(0, 1.07, 0.27);
  const neck = new Mesh(new CylinderGeometry(0.05, 0.055, 0.1, 12), M.skin); neck.position.set(0, 1.57, 0.12);
  const face = new Mesh(new SphereGeometry(0.105, 20, 16), M.skin); face.scale.set(0.88, 1.08, 1); face.position.set(0, 1.69, 0.09);
  const helmet = new Mesh(new SphereGeometry(0.135, 22, 12, 0, 6.3, 0, 1.85), M.helmet); helmet.scale.set(0.92, 0.95, 1.15); helmet.position.set(0, 1.725, 0.1); helmet.rotation.x = 0.1;
  body.add(torso, hip, neck, face, helmet);
  bake(frame); bake(steer);
  root.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = false; } });

  function knee(a, b, l1, l2, bend) { // 兩段肢體的關節位置
    const d = b.clone().sub(a); const len = Math.min(d.length(), l1 + l2 - 0.002); d.normalize();
    const t = (l1 * l1 - l2 * l2 + len * len) / (2 * len); const h = Math.sqrt(Math.max(0, l1 * l1 - t * t));
    const side = bend.clone().addScaledVector(d, -bend.dot(d)).normalize();
    return a.clone().addScaledVector(d, t).addScaledVector(side, h);
  }
  const w = V(0, 0, 0);
  // 真人模型：臉朝 +Z，車頭朝 -Z，所以轉半圈
  let rig = null; let man = null; const flip = (p) => V(-p.x, p.y, -p.z);
  function wear(player) {
    man = player; rig = create_rig(player); man.mesh.rotation.y = Math.PI; lean.add(man.mesh);
    for (const o of [...hands, ...arms.flat(), ...legs.flat(), body]) o.visible = false;
  }
  function pose_man(first) {
    rig.clear(); const { q, turn } = rig; man.first.value = first ? 1 : 0; rig.at.pelvis.set(0, 1.075, -0.27);
    turn('pelvis', 0.1); turn('spine_01', 0.2); turn('spine_02', 0.27); turn('spine_03', 0.3); turn('neck_01', 0.18); turn('head', 0.02);
    // 第一人稱：身體往後挪到鏡頭下方，手臂才會從畫面邊緣伸進來
    const hips = ['l', 'r'].map((s) => rig.joint(`thigh_${s}`).clone());
    if (first) {
      // 上下坡時鏡頭是平的、車是斜的，肩膀跟著鏡頭走，但不超過手臂長度
      const a = root.rotation.x; const [c, n] = [Math.cos(a), Math.sin(a)]; let [y, z] = [1.2 * c + 0.4 * n, -0.4 * c + 1.2 * n];
      const d = Math.hypot(y - 1.1, z - 0.08); if (d > 0.5) { y = 1.1 + (y - 1.1) * 0.5 / d; z = 0.08 + (z - 0.08) * 0.5 / d; }
      const s = rig.joint('upperarm_l').clone(); rig.at.pelvis.y += y - s.y; rig.at.pelvis.z += z - s.z;
    }
    ['l', 'r'].forEach((s, i) => {
      const k = i ? 1 : -1; const g = i ? -1 : 1; q[`clavicle_${s}`].copy(q.spine_03);
      const grip = flip(lean.worldToLocal(steer.localToWorld(L(k * 0.262, 1.078, -0.164)))); const fwd = V(-g * 0.22, -0.12, 1).normalize(); fwd.applyAxisAngle(UP, steer.rotation.y);
      const wrist = grip.clone().addScaledVector(fwd, -0.088); wrist.y += 0.03; const from = rig.joint(`upperarm_${s}`).clone();
      rig.reach(`upperarm_${s}`, `lowerarm_${s}`, `hand_${s}`, from, wrist, V(g * 0.4, -1, -0.15)); rig.hand(s, fwd, V(0, -1, 0.05));
      const foot = flip(lean.worldToLocal(pedals[i].localToWorld(V(0, 0.1, 0.075)))); const hip = hips[i]; rig.reach(`thigh_${s}`, `calf_${s}`, `foot_${s}`, hip, foot, V(g * 0.3, 0.4, 1)); turn(`foot_${s}`, 0.12); turn(`ball_${s}`, 0.05);
    });
    rig.write();
  }
  let roll = 0; let pedal = 0;
  function pose({ dist, pedal_turn, steer: turn, lean: tilt, first }) {
    roll -= dist / 0.336; pedal -= pedal_turn;
    back.userData.spin.rotation.z = roll; wheel_f.userData.spin.rotation.z = roll;
    cranks.rotation.x = pedal; pedals.forEach((p) => { p.rotation.x = -pedal; });
    steer.rotation.y = turn; lean.rotation.z = tilt;
    root.updateMatrixWorld(true); if (rig) { pose_man(first); return; }
    body.visible = !first;
    [-1, 1].forEach((s, i) => {
      const wrist = lean.worldToLocal(hands[i].localToWorld(w.set(0, 0.02, 0.055).clone()));
      const shoulder = first ? V(s * 0.31, 1.0, 0.62) : V(s * 0.17, 1.48, 0.13);
      const elbow = knee(shoulder, wrist, 0.32, first ? 0.42 : 0.3, V(s * 0.6, -0.8, 0.2)); const cuff = wrist.clone().lerp(elbow, 0.36);
      span(arms[i][0], cuff.clone().lerp(elbow, 0.05), elbow); span(arms[i][1], elbow, shoulder); span(arms[i][2], wrist, cuff.clone().lerp(elbow, 0.1)); arms[i][1].visible = !first;
      const foot = lean.worldToLocal(pedals[i].localToWorld(V(0, 0.05, 0.03))); const from = V(s * 0.09, 1.04, 0.25); const k = knee(from, foot.clone().add(V(0, 0.06, 0.05)), 0.46, 0.44, V(s * 0.12, 0.3, -1));
      span(legs[i][0], from, k); span(legs[i][1], k, foot.clone().add(V(0, 0.05, 0.05))); legs[i][2].position.copy(foot).add(V(0, 0, -0.02)); legs[i].forEach((o) => { o.visible = true; });
    });
  }
  return { root, pose, paint, wear, mats: M, parts: { frame, front, hands, paint } };
}

/** 停在車柱上的車：跟騎的那台同一個模型，拿掉騎士、燈不亮，依材質併好給 InstancedMesh 用。車頭朝 +X。 */
export function parked_bike() {
  const { frame, front, hands, paint } = create_bike(true).parts; paint(0, false);
  const by = new Map();
  for (const top of [frame, front]) {
    top.updateWorldMatrix(true, true);
    (function walk(o) {
      if (hands.includes(o)) return;
      if (o.isMesh) {
        const g = (o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone()).applyMatrix4(o.matrixWorld).rotateY(-Math.PI / 2);
        for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
        by.set(o.material, [...(by.get(o.material) ?? []), g]);
      }
      o.children.forEach(walk);
    })(top);
  }
  return [...by].map(([m, l]) => { const c = m.clone(); if (c.emissive) c.emissiveIntensity = 0; return [mergeGeometries(l), lit(c)]; });
}
