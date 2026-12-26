// 分塊檔：gzip 過的「JSON 標頭＋各欄位分開放的陣列」。建模是 Z 朝上，這裡轉成 Y 朝上。
import { BufferAttribute, BufferGeometry, Sphere, Vector3 } from 'three';

const BASE = `${import.meta.env.BASE_URL}world/`;
let version = '';

export async function load(name) {
  const res = await fetch(url(name));
  if (!res.ok) throw new Error(`${name} 載入失敗 ${res.status}`);
  const raw = await res.arrayBuffer();
  const b = new Uint8Array(raw);
  // 有些伺服器會自己先解壓
  const buf = b[0] === 0x1f && b[1] === 0x8b
    ? await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    : raw;
  const size = new DataView(buf).getUint32(0, true);
  return { head: JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, size))), buf, at: 4 + size };
}

/** 總表每次都重抓，其他檔案跟著它的版本號走，更新後才不會新舊混在一起 */
export async function load_index() { const w = await (await fetch(`${BASE}world.json`, { cache: 'no-cache' })).json(); version = w.version ?? ''; return w; }
export const url = (name) => `${BASE}${name}?v=${version}`;

const take = (Type, buf, at, n) => new Type(buf.slice(at, at + n * Type.BYTES_PER_ELEMENT));

/** 回傳 [幾何, 讀到哪] */
export function mesh(buf, at, h) {
  const { v, i, lo, span } = h;
  if (!i) return [null, at];
  const zb = new Uint8Array(buf, at, i * 4);
  const index = v < 65536 ? new Uint16Array(i) : new Uint32Array(i);
  let last = 0;
  for (let k = 0; k < i; k++) {
    const z = (zb[k] | (zb[k + i] << 8) | (zb[k + 2 * i] << 16) | (zb[k + 3 * i] << 24)) >>> 0;
    last += (z >>> 1) ^ -(z & 1);
    index[k] = last;
  }
  at += i * 4;
  const p = take(Uint16Array, buf, at, v * 3); at += v * 6;
  const t = take(Int16Array, buf, at, v * 2); at += v * 4;
  const n = new Int8Array(buf, at, v * 3); at += v * 3;
  const c = new Uint8Array(buf, at, v * 3); at += v * 3;
  const q = new Uint8Array(buf, at, v * 3); at += v * 3;
  const pos = new Float32Array(v * 3); const nor = new Int8Array(v * 4); const uv = new Int16Array(v * 2);
  const col = new Uint8Array(v * 4); const par = new Uint8Array(v * 4);
  const s = span.map((x) => x / 65535);
  for (let k = 0; k < v; k++) {
    pos[k * 3] = lo[0] + p[k] * s[0];
    pos[k * 3 + 1] = lo[2] + p[k + 2 * v] * s[2];
    pos[k * 3 + 2] = -(lo[1] + p[k + v] * s[1]);
    nor[k * 4] = n[k]; nor[k * 4 + 1] = n[k + 2 * v]; nor[k * 4 + 2] = -n[k + v];
    uv[k * 2] = t[k]; uv[k * 2 + 1] = t[k + v];
    col[k * 4] = c[k]; col[k * 4 + 1] = c[k + v]; col[k * 4 + 2] = c[k + 2 * v]; col[k * 4 + 3] = q[k];
    par[k * 4] = q[k + v]; par[k * 4 + 1] = q[k + 2 * v];
  }
  const g = new BufferGeometry();
  g.setIndex(new BufferAttribute(index, 1));
  g.setAttribute('position', new BufferAttribute(pos, 3));
  g.setAttribute('normal', new BufferAttribute(nor, 4, true));
  g.setAttribute('uv', new BufferAttribute(uv, 2));
  g.setAttribute('acol', new BufferAttribute(col, 4, true));
  g.setAttribute('apar', new BufferAttribute(par, 4));
  const mid = new Vector3(lo[0] + span[0] / 2, lo[2] + span[2] / 2, -lo[1] - span[1] / 2);
  g.boundingSphere = new Sphere(mid, Math.hypot(...span) / 2);
  return [g, at];
}
