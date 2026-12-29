// 檢查壓縮後的 glb 用 three.js 讀得進來：網格數、三角形數、材質記的貼圖。node test/glb.mjs
import fs from 'fs'; import path from 'path'; import url from 'url';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const dir = path.join(path.dirname(url.fileURLToPath(import.meta.url)), '..', 'public', 'world');
const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
let tris = 0; let meshes = 0; const mats = new Map(); let bad = 0;
for (const f of fs.readdirSync(dir).filter((f) => f.endsWith('.glb'))) {
  const b = fs.readFileSync(path.join(dir, f));
  const g = await new Promise((ok, no) => loader.parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), '', ok, no));
  g.scene.traverse((o) => {
    if (!o.isMesh) return; meshes++; tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3;
    o.geometry.computeBoundingBox(); const bb = o.geometry.boundingBox; if (![bb.min.x, bb.max.x, bb.min.y, bb.max.y].every(Number.isFinite) || Math.abs(bb.min.x) > 5000) bad++;
    mats.set(o.material.name, o.material.userData.tex ?? '');
  });
}
const missing = [...mats].filter(([, t]) => t && !fs.existsSync(path.join(dir, t)));
console.log(`網格 ${meshes}、三角形 ${(tris / 1e6).toFixed(2)} 百萬、材質 ${mats.size}、範圍怪的 ${bad}、找不到的貼圖 ${missing.length}`);
process.exit(bad || missing.length ? 1 : 0);
