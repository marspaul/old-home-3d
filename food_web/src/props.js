// 樹、路邊停的機車、電線桿：用 InstancedMesh，機車和電線桿只擺騎士附近的。
import {
  BoxGeometry, Color, CylinderGeometry, DynamicDrawUsage, IcosahedronGeometry, InstancedMesh, Matrix4, MeshStandardMaterial, Object3D, TorusGeometry,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const paint = (g, c) => { const n = g.attributes.position.count; const a = new Float32Array(n * 3); const k = new Color(c); for (let i = 0; i < n; i++) k.toArray(a, i * 3); g.setAttribute('color', new (g.attributes.position.constructor)(a, 3)); return g; };
const put = (g, x, y, z, rx = 0, ry = 0, rz = 0) => { g.rotateX(rx); g.rotateY(ry); g.rotateZ(rz); g.translate(x, y, z); return g; };
const clean = (g) => { const o = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(o.attributes)) if (!['position', 'normal', 'color'].includes(k)) o.deleteAttribute(k); return o; };

/** 機車：車頭朝 +X，原點在地上兩輪中間。車身是白色（給 instanceColor 上漆），輪子、座墊是黑的。 */
function scooter() {
  const W = 0xffffff; const K = 0x1c1c1e; const G = 0x9a9ea2;
  const parts = [
    paint(put(new BoxGeometry(1.15, 0.32, 0.42), -0.05, 0.42, 0), W),          // 腳踏板和車身
    paint(put(new BoxGeometry(0.62, 0.34, 0.44), -0.36, 0.7, 0), W),            // 後車殼
    paint(put(new BoxGeometry(0.66, 0.12, 0.32), -0.33, 0.92, 0), K),           // 座墊
    paint(put(new BoxGeometry(0.16, 0.66, 0.46), 0.5, 0.72, 0, 0, 0, -0.32), W), // 前面的擋風板
    paint(put(new BoxGeometry(0.08, 0.06, 0.62), 0.62, 1.08, 0), K),            // 把手
    paint(put(new BoxGeometry(0.1, 0.16, 0.22), 0.7, 0.92, 0), G),              // 大燈
    paint(put(new TorusGeometry(0.2, 0.075, 6, 12), 0.5, 0.25, 0), K),
    paint(put(new TorusGeometry(0.2, 0.075, 6, 12), -0.52, 0.25, 0), K),
  ];
  return mergeGeometries(parts.map(clean));
}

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
