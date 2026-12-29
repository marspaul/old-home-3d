// 樹、路邊停的機車、電線桿：用 InstancedMesh，機車和電線桿只擺騎士附近的。
import {
  BoxGeometry, BufferGeometry, CapsuleGeometry, Color, CylinderGeometry, Float32BufferAttribute, LineBasicMaterial, LineSegments, DynamicDrawUsage, IcosahedronGeometry, InstancedMesh, Matrix4, MeshStandardMaterial, Object3D, TorusGeometry,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const paint = (g, c) => { const n = g.attributes.position.count; const a = new Float32Array(n * 3); const k = new Color(c); for (let i = 0; i < n; i++) k.toArray(a, i * 3); g.setAttribute('color', new (g.attributes.position.constructor)(a, 3)); return g; };
const put = (g, x, y, z, rx = 0, ry = 0, rz = 0) => { g.rotateX(rx); g.rotateY(ry); g.rotateZ(rz); g.translate(x, y, z); return g; };
const clean = (g) => { const o = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(o.attributes)) if (!['position', 'normal', 'color'].includes(k)) o.deleteAttribute(k); return o; };

/** 機車：車頭朝 +X，原點在地上兩輪中間。車身是白色（給 instanceColor 上漆），輪子、座墊是黑的。
 *  照台灣常見的速克達：低踏板、圓弧的後車殼、前面有擋板和置物籃，後面有牌照和尾燈。 */
function scooter() {
  const W = 0xffffff; const K = 0x1c1c1e; const G = 0x9a9ea2; const R = 0xb3161b; const P = 0xe8e6dc;
  const cap = (r, l, x, y, z, rz = 0, sy = 1, sz = 1) => new CapsuleGeometry(r, l, 4, 10).rotateZ(rz).scale(1, sy, sz).translate(x, y, z);
  const parts = [
    paint(put(new BoxGeometry(0.62, 0.08, 0.36), 0.02, 0.36, 0), K),                 // 踏板
    paint(put(new BoxGeometry(0.62, 0.16, 0.3), 0.02, 0.27, 0), W),                  // 踏板下的車身
    paint(cap(0.2, 0.46, -0.42, 0.6, 0, PI2, 0.85, 1.05), W),                                   // 圓圓的後車殼
    paint(put(new BoxGeometry(0.7, 0.24, 0.4), -0.42, 0.52, 0), W),
    paint(cap(0.14, 0.42, -0.38, 0.84, 0, PI2, 0.45, 1.1), K),                                     // 座墊
    paint(put(new BoxGeometry(0.14, 0.72, 0.42), 0.43, 0.66, 0, 0, 0, -0.28), W),     // 前擋板
    paint(cap(0.05, 0.42, 0.58, 0.86, 0, -0.32), G),                                   // 龍頭管
    paint(put(new BoxGeometry(0.16, 0.12, 0.5), 0.66, 1.12, 0), W),                   // 車頭
    paint(put(new CapsuleGeometry(0.022, 0.66, 4, 8), 0.62, 1.12, 0, Math.PI / 2), K), // 把手
    paint(put(new BoxGeometry(0.06, 0.12, 0.2), 0.75, 1.1, 0), P),                    // 大燈
    paint(put(new BoxGeometry(0.015, 0.2, 0.015), 0.6, 1.22, 0.3, 0.3), K), paint(put(new BoxGeometry(0.015, 0.2, 0.015), 0.6, 1.22, -0.3, -0.3), K), // 後照鏡
    paint(put(new BoxGeometry(0.025, 0.07, 0.12), 0.6, 1.32, 0.34), G), paint(put(new BoxGeometry(0.025, 0.07, 0.12), 0.6, 1.32, -0.34), G),
    paint(put(new BoxGeometry(0.03, 0.16, 0.3), -0.86, 0.5, 0), P),                    // 牌照
    paint(put(new BoxGeometry(0.05, 0.07, 0.24), -0.8, 0.72, 0), R),                   // 尾燈
    paint(put(new BoxGeometry(0.36, 0.06, 0.06), -0.3, 0.26, 0.2), G),                 // 排氣管
    paint(put(new CylinderGeometry(0.21, 0.21, 0.1, 14), 0.62, 0.21, 0, Math.PI / 2), K),  // 前輪
    paint(put(new CylinderGeometry(0.21, 0.21, 0.12, 14), -0.55, 0.21, 0, Math.PI / 2), K), // 後輪
    paint(put(new CylinderGeometry(0.1, 0.1, 0.12, 8), 0.62, 0.21, 0, Math.PI / 2), G),
    paint(put(new CylinderGeometry(0.1, 0.1, 0.14, 8), -0.55, 0.21, 0, Math.PI / 2), G),
    paint(put(new BoxGeometry(0.26, 0.05, 0.3), 0.6, 0.47, 0, 0, 0, -0.28), W),       // 前土除
  ];
  return mergeGeometries(parts.map(clean));
}
const PI2 = Math.PI / 2;

function pole() {
  return mergeGeometries([
    paint(put(new CylinderGeometry(0.12, 0.17, 10.5, 8), 0, 5.25, 0), 0xa8a6a0),
    paint(put(new BoxGeometry(0.1, 0.1, 1.6), 0, 9.4, 0), 0x4a4b4d),
    paint(put(new BoxGeometry(0.1, 0.1, 1.2), 0, 10.1, 0), 0x4a4b4d),
    paint(put(new CylinderGeometry(0.22, 0.22, 0.7, 8), 0.25, 8.3, 0), 0x6c6f72),   // 變壓器
  ].map(clean));
}

function tree(r, h, crown) {
  return mergeGeometries([
    paint(put(new CylinderGeometry(0.12 + r * 0.03, 0.18 + r * 0.04, h, 6), 0, h / 2, 0), 0x4a3726),
    paint(put(new IcosahedronGeometry(r, 1), 0, h, 0), crown),
    paint(put(new IcosahedronGeometry(r * 0.7, 1), r * 0.45, h - r * 0.3, r * 0.2), crown),
  ].map(clean));
}

const PAINT = ['#d9d9d4', '#2c2d30', '#9e1b1b', '#2a4f86', '#c9c3b3', '#6f7478'];

export function create_props(scene, w, lit) {
  const mat = lit(new MeshStandardMaterial({ vertexColors: true, roughness: 0.7 }));
  const m4 = new Matrix4(); const o = new Object3D();
  const at = (x, y, z, deg, s = 1) => { o.position.set(x, z, -y); o.rotation.set(0, (deg * Math.PI) / 180, 0); o.scale.setScalar(s); o.updateMatrix(); return o.matrix; };
  // 樹：全部擺
  const kinds = [tree(3, 5.5, 0x2f5a22), tree(2.2, 4.2, 0x3b6a28), tree(4, 7, 0x284d1f), tree(2, 4.6, 0x447a2e)];
  for (let k = 0; k < 4; k++) {
    const list = w.trees.filter((t) => t[3] === k); if (!list.length) continue;
    const im = new InstancedMesh(kinds[k], mat, list.length); im.castShadow = true; im.receiveShadow = true;
    list.forEach(([x, y, z], i) => im.setMatrixAt(i, at(x, y, z, (x * 37) % 360, 0.8 + ((y * 3.7) % 0.5))));
    im.computeBoundingSphere(); scene.add(im);
  }
  // 電線：兩根電線桿之間三條，中間往下垂，全部一次畫
  if (w.wires?.length) {
    const v = []; const N = 8;
    for (const [x0, y0, z0, x1, y1, z1] of w.wires) {
      const L = Math.hypot(x1 - x0, y1 - y0); const sag = Math.min(1.2, 0.012 * L * L / 10);
      const dx = -(y1 - y0) / (L || 1); const dy = (x1 - x0) / (L || 1);
      for (const [h, off] of [[9.4, 0.7], [9.4, -0.7], [10.1, 0]]) {
        for (let i = 0; i < N; i++) for (const t of [i / N, (i + 1) / N]) {
          const x = x0 + (x1 - x0) * t + dx * off; const y = y0 + (y1 - y0) * t + dy * off; const z = z0 + (z1 - z0) * t + h - sag * 4 * t * (1 - t);
          v.push(x, z, -y);
        }
      }
    }
    const g = new BufferGeometry(); g.setAttribute('position', new Float32BufferAttribute(v, 3));
    const lines = new LineSegments(g, new LineBasicMaterial({ color: 0x23262a, transparent: true, opacity: 0.85, fog: true })); scene.add(lines);
  }
  // 機車、電線桿：附近 230 公尺內的
  const bikes = w.props.filter((p) => p[0] < 10); const poles = w.props.filter((p) => p[0] === 10);
  const NB = 2600; const NP = 400;
  const bike_mesh = new InstancedMesh(scooter(), mat, NB); bike_mesh.instanceMatrix.setUsage(DynamicDrawUsage); bike_mesh.castShadow = true; bike_mesh.frustumCulled = false;
  const pole_mesh = new InstancedMesh(pole(), mat, NP); pole_mesh.instanceMatrix.setUsage(DynamicDrawUsage); pole_mesh.castShadow = true; pole_mesh.frustumCulled = false;
  const tint = new Color();
  for (let i = 0; i < NB; i++) bike_mesh.setColorAt(i, tint.set(PAINT[i % PAINT.length]));
  scene.add(bike_mesh, pole_mesh);
  let last = [1e9, 1e9];
  function update(x, y, force = false) {
    if (!force && Math.hypot(x - last[0], y - last[1]) < 40) return; last = [x, y];
    const near = (list, r) => list.filter((p) => Math.abs(p[1] - x) < r && Math.abs(p[2] - y) < r).sort((a, b) => Math.hypot(a[1] - x, a[2] - y) - Math.hypot(b[1] - x, b[2] - y));
    const nb = near(bikes, 230).slice(0, NB); nb.forEach((p, i) => { bike_mesh.setMatrixAt(i, at(p[1], p[2], p[3], p[4])); bike_mesh.setColorAt(i, tint.set(PAINT[p[0] % PAINT.length])); });
    bike_mesh.count = nb.length; bike_mesh.instanceMatrix.needsUpdate = true; if (bike_mesh.instanceColor) bike_mesh.instanceColor.needsUpdate = true;
    const np = near(poles, 260).slice(0, NP); np.forEach((p, i) => pole_mesh.setMatrixAt(i, at(p[1], p[2], p[3], p[4])));
    pole_mesh.count = np.length; pole_mesh.instanceMatrix.needsUpdate = true;
  }
  // 碰得到的東西：電線桿、機車（騎士用）
  function hit(x, y) {
    for (const p of poles) if (Math.abs(p[1] - x) < 0.5 && Math.abs(p[2] - y) < 0.5) return true;
    return false;
  }
  void m4;
  return { update, hit };
}
