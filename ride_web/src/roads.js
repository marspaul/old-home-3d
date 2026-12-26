// 路網：查路名、算路線、小地圖。座標都是建模座標（x 東、y 北）。
const { hypot } = Math;
const WIDE = ['primary', 'secondary', 'tertiary'];

export function create_roads(w) {
  const roads = w.roads.filter((r) => r.p.length > 1).map((r) => {
    let [a, b, c, d] = [1e9, 1e9, -1e9, -1e9];
    for (const [x, y] of r.p) { a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y); }
    return { ...r, box: [a, b, c, d] };
  });
  const seg = (x, y, p, q) => { const [dx, dy] = [q[0] - p[0], q[1] - p[1]]; const t = Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy || 1))); return [hypot(x - p[0] - dx * t, y - p[1] - dy * t), t]; };
  function near(x, y, r, ok = () => true) {
    const out = [];
    roads.forEach((o, n) => {
      const [a, b, c, d] = o.box; if (x < a - r || x > c + r || y < b - r || y > d + r || !ok(o)) return;
      let best = [r, -1, 0]; for (let i = 0; i + 1 < o.p.length; i++) { const [k, t] = seg(x, y, o.p[i], o.p[i + 1]); if (k < best[0]) best = [k, i, t]; }
      if (best[1] >= 0) out.push({ d: best[0], n, i: best[1], t: best[2], road: o });
    });
    return out.sort((p, q) => p.d - q.d);
  }
  function label(x, y) {
    const l = near(x, y, 26, (o) => o.n); if (!l.length) return '';
    const cross = l.find((o) => o.road.n !== l[0].road.n && o.d < o.road.w + 7); return cross && l[0].d < l[0].road.w + 7 ? `${l[0].road.n} × ${cross.road.n}` : l[0].road.n;
  }
  // 節點：同一個點、或差不到 1.2 公尺的點算同一個路口
  const nodes = []; const grid = new Map(); const links = [];
  const key = (i, j) => i * 100003 + j;
  const node = (x, y, z) => { const [i, j] = [Math.floor(x / 2), Math.floor(y / 2)]; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const n of grid.get(key(i + a, j + b)) ?? []) if (hypot(nodes[n][0] - x, nodes[n][1] - y) < 1.2) return n; nodes.push([x, y, z]); links.push([]); const k = key(i, j); grid.set(k, [...(grid.get(k) ?? []), nodes.length - 1]); return nodes.length - 1; };
  const slow = { service: 1.6, footway: 2.2, pedestrian: 1.25, path: 3, primary: 1.05 };
  for (const r of roads) { const shut = new Set(r.b); let a = node(...r.p[0]); for (const [n, p] of r.p.slice(1).entries()) { const b = node(...p); if (a !== b) { const d = hypot(nodes[a][0] - nodes[b][0], nodes[a][1] - nodes[b][1]); const c = d * (slow[r.k] ?? 1) * (shut.has(n) ? 40 : 1); links[a].push([b, c, r]); links[b].push([a, c, r]); } a = b; } }
  // 只在最大的那片相連路網裡找，免得起點落在孤立的小路上
  const part = new Int32Array(nodes.length).fill(-1); const sizes = [];
  nodes.forEach((_, s) => { if (part[s] >= 0) return; const id = sizes.length; const todo = [s]; part[s] = id; let n = 0; while (todo.length) { const a = todo.pop(); n += 1; for (const [b] of links[a]) if (part[b] < 0) { part[b] = id; todo.push(b); } } sizes.push(n); });
  const big = sizes.indexOf(Math.max(...sizes));
  const closest = (x, y) => { let best = [1e9, -1]; nodes.forEach((p, i) => { const d = hypot(p[0] - x, p[1] - y); if (d < best[0] && part[i] === big) best = [d, i]; }); return best[1]; };
  function route(x0, y0, x1, y1) {
    const [s, e] = [closest(x0, y0), closest(x1, y1)]; const cost = new Float64Array(nodes.length).fill(Infinity); const from = new Int32Array(nodes.length).fill(-1); const heap = [[0, s]]; cost[s] = 0;
    const up = () => { let i = heap.length - 1; while (i && heap[(i - 1) >> 1][0] > heap[i][0]) { const j = (i - 1) >> 1; [heap[i], heap[j]] = [heap[j], heap[i]]; i = j; } };
    const pop = () => { const o = heap[0]; const l = heap.pop(); if (heap.length) { heap[0] = l; let i = 0; for (;;) { let m = i; for (const j of [2 * i + 1, 2 * i + 2]) if (j < heap.length && heap[j][0] < heap[m][0]) m = j; if (m === i) break; [heap[i], heap[m]] = [heap[m], heap[i]]; i = m; } } return o; };
    while (heap.length) { const [c, n] = pop(); if (n === e) break; if (c > cost[n]) continue; for (const [m, d] of links[n]) if (c + d < cost[m]) { cost[m] = c + d; from[m] = n; heap.push([c + d, m]); up(); } }
    if (!Number.isFinite(cost[e])) return null;
    const out = []; for (let n = e; n >= 0; n = from[n]) out.push(nodes[n]); return out.reverse();
  }
  return { roads, near, label, route, nodes, links, wide: (r) => WIDE.includes(r.k) };
}

export function create_map(canvas, net, w) {
  const g = canvas.getContext('2d'); const S = 184; const R = Math.min(2, devicePixelRatio || 1); canvas.width = canvas.height = S * R; const reach = 190;
  return function draw({ x, y, yaw, path, night }) {
    const k = S / 2 / reach; g.setTransform(R, 0, 0, R, 0, 0); g.clearRect(0, 0, S, S); g.save(); g.beginPath(); g.arc(S / 2, S / 2, S / 2 - 1, 0, 7); g.clip(); g.fillStyle = night ? '#20303a' : '#e9ebe2'; g.fillRect(0, 0, S, S);
    // 車頭永遠朝上
    g.translate(S / 2, S / 2 + 22); g.rotate(yaw - Math.PI / 2); g.scale(k, -k); g.translate(-x, -y); g.lineCap = g.lineJoin = 'round';
    const seen = net.roads.filter((r) => r.box[0] < x + 280 && r.box[2] > x - 280 && r.box[1] < y + 280 && r.box[3] > y - 280);
    const line = (p) => { g.beginPath(); p.forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]))); g.stroke(); };
    g.strokeStyle = night ? '#4d6470' : '#b9bfb4'; for (const r of seen) { g.lineWidth = r.w * 2 + 5; line(r.p); }
    for (const r of seen) { g.strokeStyle = net.wide(r) ? (night ? '#a88f4c' : '#ffe08a') : (night ? '#70858f' : '#ffffff'); g.lineWidth = r.w * 2 + 1; line(r.p); }
    if (path) { g.strokeStyle = '#1f7f6d'; g.lineWidth = 7; line(path); }
    const dot = (px, py, c, r) => { g.beginPath(); g.arc(px, py, r / k, 0, 7); g.fillStyle = c; g.fill(); g.lineWidth = 1.5 / k; g.strokeStyle = '#fff'; g.stroke(); };
    for (const p of w.places) dot(p.x, p.y, p.name === '老家' ? '#c0392b' : '#59636b', p.name === '老家' ? 6 : 4); for (const s of w.stations) dot(s.x, s.y, '#f2b30a', 5);
    g.restore(); g.fillStyle = '#c0392b'; g.strokeStyle = '#fff'; g.lineWidth = 2; g.beginPath(); g.moveTo(S / 2, S / 2 + 11); g.lineTo(S / 2 + 8, S / 2 + 31); g.lineTo(S / 2, S / 2 + 26); g.lineTo(S / 2 - 8, S / 2 + 31); g.closePath(); g.stroke(); g.fill();
  };
}
