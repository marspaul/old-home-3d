// 路網：找路、查路名、沿路線算距離。座標都是 x 東、y 北（公尺），跟 food/build.py 一樣。純計算，不碰 three，node 也能跑。
const { hypot, min, max, floor, atan2 } = Math;
const CELL = 40;
const SLOW = { footway: 1.6, path: 2, pedestrian: 1.2, service: 1.3, primary: 1.05, track: 1.5 };

export function create_nav(w) {
  const nodes = w.nodes;
  const edges = w.edges.map((e) => { const p = []; for (let i = 0; i < e.p.length; i += 2) p.push([e.p[i], e.p[i + 1]]); return { ...e, pts: p }; });
  const adj = nodes.map(() => []); // 穿過房子的路不走、太窄的巷子盡量不走
  edges.forEach((e, i) => { if (e.shut) return; const c = e.len * (SLOW[e.k] ?? 1) * (e.w < 2.6 ? 3 : 1); adj[e.a].push([e.b, c, i]); adj[e.b].push([e.a, c, i]); });
  // 路段放進 40 公尺的格子，查最近的路用
  const grid = new Map(); const key = (i, j) => i * 65536 + j;
  edges.forEach((e, n) => {
    let [a, b, c, d] = [1e9, 1e9, -1e9, -1e9];
    for (const [x, y] of e.pts) { a = min(a, x); b = min(b, y); c = max(c, x); d = max(d, y); }
    for (let i = floor(a / CELL); i <= floor(c / CELL); i++) for (let j = floor(b / CELL); j <= floor(d / CELL); j++) { const k = key(i, j); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(n); }
  });
  function seg(x, y, p, q) { const dx = q[0] - p[0]; const dy = q[1] - p[1]; const t = max(0, min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy || 1))); return [hypot(x - p[0] - dx * t, y - p[1] - dy * t), t]; }
  /** 最近的路段：{ d, edge, i, t } */
  function nearest(x, y, r = 60, ok = () => true) {
    let best = null; const R = Math.ceil(r / CELL);
    const seen = new Set();
    for (let i = floor(x / CELL) - R; i <= floor(x / CELL) + R; i++) for (let j = floor(y / CELL) - R; j <= floor(y / CELL) + R; j++) {
      for (const n of grid.get(key(i, j)) ?? []) {
        if (seen.has(n)) continue; seen.add(n); const e = edges[n]; if (!ok(e)) continue;
        for (let k = 0; k + 1 < e.pts.length; k++) { const [d, t] = seg(x, y, e.pts[k], e.pts[k + 1]); if (d < r && (!best || d < best.d)) best = { d, edge: n, i: k, t }; }
      }
    }
    return best;
  }
  /** 路名：在路口時顯示「中正路一段 × 成功路」 */
  function street(x, y) {
    const a = nearest(x, y, 25, (e) => e.n); if (!a) return '';
    const e = edges[a.edge];
    if (a.d > e.w / 2 + 6) return '';
    const b = nearest(x, y, e.w / 2 + 8, (o) => o.n && o.n !== e.n);
    return b && b.d < edges[b.edge].w / 2 + 3 ? `${e.n} × ${edges[b.edge].n}` : e.n;
  }
  function dijkstra(src, dst) {
    const n = nodes.length; const cost = new Float64Array(n).fill(Infinity); const prev = new Int32Array(n).fill(-1); const via = new Int32Array(n).fill(-1);
    const heap = [[0, src]]; cost[src] = 0;
    const push = (c, v) => { heap.push([c, v]); let i = heap.length - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
    const pop = () => { const top = heap[0]; const last = heap.pop(); if (heap.length) { heap[0] = last; let i = 0; for (;;) { let m = i; for (const c of [2 * i + 1, 2 * i + 2]) if (c < heap.length && heap[c][0] < heap[m][0]) m = c; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top; };
    while (heap.length) {
      const [c, v] = pop(); if (c > cost[v]) continue; if (v === dst) break;
      for (const [u, d, e] of adj[v]) if (c + d < cost[u]) { cost[u] = c + d; prev[u] = v; via[u] = e; push(c + d, u); }
    }
    if (!Number.isFinite(cost[dst])) return null;
    const steps = []; for (let v = dst; v !== src; v = prev[v]) steps.push([prev[v], v, via[v]]);
    const out = [];
    for (const [u, , e] of steps.reverse()) { let p = edges[e].pts; if (edges[e].a !== u) p = [...p].reverse(); out.push(...(out.length ? p.slice(1) : p)); }
    return out;
  }
  /** 點投影到路段上最近的位置 */
  function project(e, x, y) { let best = null; for (let k = 0; k + 1 < e.pts.length; k++) { const [d, t] = seg(x, y, e.pts[k], e.pts[k + 1]); if (!best || d < best[0]) best = [d, k, t]; } const [, k, t] = best; return [e.pts[k][0] + (e.pts[k + 1][0] - e.pts[k][0]) * t, e.pts[k][1] + (e.pts[k + 1][1] - e.pts[k][1]) * t]; }
  /** 從 (x, y) 沿路到 (tx, ty)：先接到最近的路段，走路網，最後接到目的地 */
  function route(x, y, tx, ty, goal_node, free = () => true) {
    // 起點、終點各自接到最近、中間沒隔著房子的路段上
    const clear = (p, q) => { const n = Math.ceil(hypot(q[0] - p[0], q[1] - p[1]) / 0.5); for (let i = 1; i < n; i++) if (!free(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)) return false; return true; };
    function attach(px, py) {
      for (const r of [15, 40, 90, 200]) { const a = nearest(px, py, r, (e) => !e.shut && clear([px, py], project(e, px, py))); if (a) return a; }
      return nearest(px, py, 300, (e) => !e.shut);
    }
    const a = attach(x, y); const b = attach(tx, ty); if (!a || !b) return [[x, y], [tx, ty]];
    const pt = (o) => { const e = edges[o.edge]; const p = e.pts[o.i]; const q = e.pts[o.i + 1]; return [p[0] + (q[0] - p[0]) * o.t, p[1] + (q[1] - p[1]) * o.t]; };
    const pa = pt(a); const pb = pt(b); const ea = edges[a.edge]; const eb = edges[b.edge];
    if (a.edge === b.edge) {   // 同一條路段：直接沿著走
      const fwd = a.i < b.i || (a.i === b.i && a.t <= b.t);
      const mid = fwd ? ea.pts.slice(a.i + 1, b.i + 1) : ea.pts.slice(b.i + 1, a.i + 1).reverse();
      return [[x, y], pa, ...mid, pb, [tx, ty]];
    }
    let best = null;
    for (const [va, lead] of [[ea.a, ea.pts.slice(0, a.i + 1).reverse()], [ea.b, ea.pts.slice(a.i + 1)]]) {
      for (const [vb, tail] of [[eb.a, eb.pts.slice(0, b.i + 1)], [eb.b, eb.pts.slice(b.i + 1).reverse()]]) {
        const mid = va === vb ? [nodes[va]] : dijkstra(va, vb); if (!mid) continue;
        const path = [[x, y], pa, ...lead, ...mid, ...tail, pb, [tx, ty]];
        const len = length(path); if (!best || len < best.len) best = { path, len };
      }
    }
    void goal_node;
    return best ? best.path : [[x, y], [tx, ty]];
  }
  return { nodes, edges, nearest, street, route, dijkstra };
}

export function length(p) { let s = 0; for (let i = 1; i < p.length; i++) s += hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return s; }

/** 騎士在路線上的位置：回傳 { along, left, ahead:[x,y], off } —— along 已騎的長度、left 剩下的長度、ahead 前方 dist 公尺的點、off 偏離路線多遠 */
export function follow(path, x, y, hint = 0, dist = 18) {
  let best = [1e18, 0, 0]; let acc = 0; const cum = [0];
  for (let i = 1; i < path.length; i++) cum.push(cum[i - 1] + hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]));
  const from = Math.max(0, hint - 6);
  for (let i = from; i + 1 < path.length; i++) {
    const p = path[i]; const q = path[i + 1]; const dx = q[0] - p[0]; const dy = q[1] - p[1]; const L = dx * dx + dy * dy || 1;
    const t = Math.max(0, Math.min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / L)); const d = hypot(x - p[0] - dx * t, y - p[1] - dy * t);
    if (d < best[0] - 0.01) best = [d, i, t];
    if (cum[i] - cum[best[1]] > 120 && best[0] < 15) break;
  }
  const [off, i, t] = best; acc = cum[i] + (cum[i + 1] - cum[i]) * t; const total = cum[cum.length - 1];
  const want = Math.min(total, acc + dist); let k = i; while (k + 1 < cum.length - 1 && cum[k + 1] < want) k++;
  const s = (want - cum[k]) / ((cum[k + 1] - cum[k]) || 1); const ahead = [path[k][0] + (path[k + 1][0] - path[k][0]) * s, path[k][1] + (path[k + 1][1] - path[k][1]) * s];
  return { along: acc, left: total - acc, ahead, off, i, heading: atan2(ahead[1] - y, ahead[0] - x) };
}

/** 地面高度：跟 build.py 的三角網同一個切法 */
export function create_ground(g) {
  const h = Float32Array.from(g.dm, (v) => v / 10);
  return function z(x, y) {
    const fx = Math.min(Math.max((x - g.x0) / g.step, 0), g.nx - 1.001); const fy = Math.min(Math.max((y - g.y0) / g.step, 0), g.ny - 1.001);
    const i = floor(fx); const j = floor(fy); const u = fx - i; const v = fy - j;
    const a = h[j * g.nx + i]; const b = h[j * g.nx + i + 1]; const c = h[(j + 1) * g.nx + i]; const d = h[(j + 1) * g.nx + i + 1];
    return u >= v ? a + (b - a) * u + (d - b) * v : a + (d - c) * u + (c - a) * v;
  };
}

/** 碰撞格：1 公尺一格，1 是房子或水 */
export function create_blocked(meta, bits) {
  const { x0, y0, w, h, row } = meta;
  return function blocked(x, y) {
    const i = floor(x - x0); const j = floor(y - y0); if (i < 0 || j < 0 || i >= w || j >= h) return true;
    return (bits[j * row + (i >> 3)] >> (7 - (i & 7))) & 1;   // 第 j 列就是 y0 + j 公尺
  };
}
