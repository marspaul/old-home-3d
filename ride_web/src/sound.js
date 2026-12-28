// 輪胎、風、棘輪、鏈條和車鈴用程式合成；配樂是真鋼琴錄音（Salamander Grand Piano，CC-BY 3.0）。
export function create_sound() {
  let ctx = null; let out; let wind; let tyre; let music; let click_at = 0; let on = true; let steps = 0;
  const noise = (sec) => { const b = ctx.createBuffer(1, ctx.sampleRate * sec, ctx.sampleRate); const d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b; };
  function layer(buf, type, freq, q) { const s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q; const g = ctx.createGain(); g.gain.value = 0; s.connect(f).connect(g).connect(out); s.start(); return { f, g }; }
  function start() {
    if (ctx) { ctx.resume(); return; }
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    out = ctx.createGain(); out.gain.value = on ? 1 : 0; out.connect(ctx.destination);
    const n = noise(3); wind = layer(n, 'lowpass', 300, 0.4); tyre = layer(n, 'bandpass', 520, 0.6);
    music = new Audio(`${import.meta.env.BASE_URL}piano.mp3`); music.loop = true; music.volume = 0.3; if (on) music.play().catch(() => {});
  }
  function tick(freq, vol, len = 0.012) { const t = ctx.currentTime; const o = ctx.createOscillator(); const g = ctx.createGain(); o.type = 'square'; o.frequency.value = freq; g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(1e-4, t + len); o.connect(g).connect(out); o.start(t); o.stop(t + len + 0.01); }
  return {
    start,
    get on() { return on; },
    toggle() { on = !on; if (ctx) { out.gain.setTargetAtTime(on ? 1 : 0, ctx.currentTime, 0.05); if (on) music.play().catch(() => {}); else music.pause(); } return on; },
    bell() {
      if (!ctx || !on) return;
      for (const d of [0, 0.13]) for (const [f, v, len] of [[2210, 0.11, 0.9], [2236, 0.08, 0.8], [5480, 0.05, 0.35], [8120, 0.02, 0.16]]) { const t = ctx.currentTime + d; const o = ctx.createOscillator(); const g = ctx.createGain(); o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.002); g.gain.exponentialRampToValueAtTime(1e-4, t + len); o.connect(g).connect(out); o.start(t); o.stop(t + len + 0.02); }
    },
    bump(k = 1) { if (ctx && on) { tick(90, 0.25 * k, 0.09); tick(55, 0.2 * k, 0.16); } },
    // 起跑倒數：三聲短的、一聲長的
    beep(go) { if (!ctx || !on) return; const t = ctx.currentTime; const o = ctx.createOscillator(); const g = ctx.createGain(); o.type = 'triangle'; o.frequency.value = go ? 1320 : 880; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.16, t + 0.01); g.gain.exponentialRampToValueAtTime(1e-4, t + (go ? 0.7 : 0.22)); o.connect(g).connect(out); o.start(t); o.stop(t + 0.75); },
    // 到終點：往上爬的琶音
    fanfare() { if (!ctx || !on) return; [523.3, 659.3, 784, 1046.5, 1318.5].forEach((f, i) => { const t = ctx.currentTime + i * 0.09; const o = ctx.createOscillator(); const g = ctx.createGain(); o.type = 'triangle'; o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.12, t + 0.01); g.gain.exponentialRampToValueAtTime(1e-4, t + (i === 4 ? 1.2 : 0.35)); o.connect(g).connect(out); o.start(t); o.stop(t + 1.3); }); },
    update(v, pedalling, dt) {
      if (!ctx || !on) return;
      const t = ctx.currentTime; const k = Math.min(v / 12, 1);
      wind.g.gain.setTargetAtTime(0.02 + 0.16 * k * k, t, 0.15); wind.f.frequency.setTargetAtTime(240 + 900 * k, t, 0.2);
      tyre.g.gain.setTargetAtTime(v > 0.2 ? 0.02 + 0.05 * k : 0, t, 0.08); tyre.f.frequency.setTargetAtTime(380 + 700 * k, t, 0.1);
      click_at -= dt * (pedalling ? 1 : v * 2.6);
      if (v > 0.5 && click_at < 0) { steps += 1; if (pedalling) { tick(1300 + 300 * (steps % 2), 0.004, 0.02); click_at = 0.16; } else { tick(2600, 0.012, 0.007); click_at = 1; } }
    },
  };
}
