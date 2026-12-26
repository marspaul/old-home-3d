// 前面不通時，在騎士附近的碰撞格上找一條真的過得去的路（每格 0.5 公尺）。
const HALF = 52; const N = HALF * 2 + 1; const S = 0.5;

export function find_detour(world, blocked, me, goal) {
  const state = new Uint8Array(N * N); // 0 沒查過、1 空、2 擋住
  const at = (i, j) => { const k = j * N + i; if (!state[k]) state[k] = blocked(me.x + (i - HALF) * S, me.y + (j - HALF) * S) ? 2 : 1; return state[k]; };
  const wall = (i, j, r) => { for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) { const [x, y] = [i + a, j + b]; if (x >= 0 && y >= 0 && x < N && y < N && at(x, y) === 2) return true; } return false; };
  const cost = new Float32Array(N * N).fill(Infinity); const from = new Int32Array(N * N).fill(-1); const done = new Uint8Array(N * N);
  const heap = []; const push = (c, k) => { heap.push([c, k]); let i = heap.length - 1; while (i && heap[(i - 1) >> 1][0] > heap[i][0]) { const p = (i - 1) >> 1; [heap[i], heap[p]] = [heap[p], heap[i]]; i = p; } };
  const pop = () => { const o = heap[0]; const l = heap.pop(); if (heap.length) { heap[0] = l; for (let i = 0; ;) { let m = i; for (const c of [2 * i + 1, 2 * i + 2]) if (c < heap.length && heap[c][0] < heap[m][0]) m = c; if (m === i) break; [heap[i], heap[m]] = [heap[m], heap[i]]; i = m; } } return o; };
  const start = HALF * N + HALF; cost[start] = 0; push(0, start);
  const far = (k) => Math.hypot(me.x + (k % N - HALF) * S - goal[0], me.y + (Math.floor(k / N) - HALF) * S - goal[1]);
  let best = [far(start), start];
  while (heap.length) {
    const [, k] = pop(); if (done[k]) continue; done[k] = 1;
    const d = far(k); if (d < best[0]) best = [d, k]; if (d < 0.8) break;
    const [i, j] = [k % N, Math.floor(k / N)]; const h = world.height(me.x + (i - HALF) * S, me.y + (j - HALF) * S);
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const [x, y] = [i + a, j + b]; if (x < 0 || y < 0 || x >= N || y >= N) continue; const q = y * N + x; if (done[q] || at(x, y) === 2) continue;
      const near = Math.hypot(x - HALF, y - HALF) < 3; if (!near && wall(x, y, 1)) continue;
      const l = Math.hypot(a, b); const z = world.height(me.x + (x - HALF) * S, me.y + (y - HALF) * S); const steep = h === null || z === null ? 1 : Math.abs(z - h) / (l * S);
      const c = cost[k] + l * (1 + (wall(x, y, 2) ? 1.2 : 0) + (steep > 0.2 ? steep * 12 : 0)); if (c < cost[q]) { cost[q] = c; from[q] = k; push(c, q); }
    }
  }
  const out = []; for (let k = best[1]; k >= 0; k = from[k]) out.push([me.x + (k % N - HALF) * S, me.y + (Math.floor(k / N) - HALF) * S]);
  return out.reverse();
}
