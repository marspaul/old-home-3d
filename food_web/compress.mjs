// 壓縮 food/build.py 產生的 w_*.glb：幾何用 meshopt（three.js 的 MeshoptDecoder 讀得懂），
// 貼圖從 glb 裡拿掉，網頁照材質名字自己去載 tex/ 底下共用的那一份。node compress.mjs
// 加 --plain 只做量化、不用 meshopt：給不能跑 WebAssembly 的頁面用，檔案大一些。
import fs from 'fs'; import path from 'path'; import url from 'url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune, quantize, reorder } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';

const at = process.argv.indexOf('--dir');
const dir = at > 0 ? path.resolve(process.argv[at + 1]) : path.join(path.dirname(url.fileURLToPath(import.meta.url)), 'public', 'world');
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
let total = 0;
for (const f of fs.readdirSync(dir).filter((f) => /^w_.*\.glb$/.test(f))) {
  const p = path.join(dir, f); const before = fs.statSync(p).size;
  const doc = await io.read(p);
  for (const m of doc.getRoot().listMaterials()) {
    for (const [get, set] of [['getBaseColorTexture', 'setBaseColorTexture'], ['getEmissiveTexture', 'setEmissiveTexture']]) {
      const t = m[get](); if (!t) continue;
      m.setExtras({ ...m.getExtras(), tex: t.getURI() }); m[set](null);
    }
  }
  // prune 要保留貼圖座標：貼圖已經拿掉了，不留的話會被當成沒用到刪掉（之前就是這樣變白模的）
  // 貼圖座標也不量化：量化會把座標縮到 0..1、再靠貼圖的 KHR_texture_transform 還原，可是貼圖已經拿掉了（之前就是這樣變白模的）
  const pattern = /^(POSITION|NORMAL|COLOR_0)$/;
  await doc.transform(prune({ keepAttributes: true }), reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ pattern, patternTargets: pattern }));
  if (!process.argv.includes('--plain')) doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  fs.writeFileSync(p, await io.writeBinary(doc));
  const after = fs.statSync(p).size; total += after;
  console.log(f, (before / 1e6).toFixed(1), '→', (after / 1e6).toFixed(1), 'MB');
}
console.log('合計', (total / 1e6).toFixed(1), 'MB（不含 tex/）');
