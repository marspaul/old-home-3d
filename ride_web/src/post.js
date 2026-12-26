// 桌機才用：接觸陰影（只靠深度圖）＋光暈。手機平板直接畫到螢幕。
import { DepthTexture, HalfFloatType, Mesh, OrthographicCamera, PlaneGeometry, ShaderMaterial, UnsignedIntType, Vector2, Vector3, WebGLRenderTarget } from 'three';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { LAMPS, shared } from './material.js';

const VERT = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
// 壞點（NaN／無限大）只要漏一個進光暈，就會被糊成一大塊。直接看位元，避免被顯示晶片的最佳化略過
const SAFE = `bool broken(float v) { return (floatBitsToUint(v) & 0x7f800000u) == 0x7f800000u; }
  bool broken(vec3 v) { return broken(v.r) || broken(v.g) || broken(v.b); }`;
const DEPTH = `uniform sampler2D tDepth; uniform float near, far; uniform vec2 tan_fov;
  float dist(vec2 uv) { float z = texture2D(tDepth, uv).x * 2.0 - 1.0; return 2.0 * near * far / (far + near - z * (far - near)); }
  vec3 at(vec2 uv) { float z = dist(uv); return vec3((uv * 2.0 - 1.0) * tan_fov * z, -z); }`;

export function create_post(renderer, scene, camera) {
  const main = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4 }); main.depthTexture = new DepthTexture(1, 1, UnsignedIntType);
  const ao_rt = new WebGLRenderTarget(1, 1, { depthBuffer: false }); const mix_rt = new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthBuffer: false });
  const cam = new OrthographicCamera(-1, 1, 1, -1, 0, 1); const quad = new Mesh(new PlaneGeometry(2, 2)); quad.frustumCulled = false;
  const u = { tDepth: { value: main.depthTexture }, near: { value: camera.near }, far: { value: camera.far }, tan_fov: { value: new Vector2() }, res: { value: new Vector2() }, tAo: { value: ao_rt.texture }, tColor: { value: main.texture }, up: { value: new Vector3() }, wet: { value: 0 }, blur: { value: 0 }, turn: { value: 0 }, rain: { value: 0 }, mist: { value: 0 }, view: { value: camera.matrixWorldInverse }, uLamps: shared.uLamps, haze: shared.uHaze };
  const ao = new ShaderMaterial({
    uniforms: u, vertexShader: VERT, depthTest: false, depthWrite: false,
    fragmentShader: `varying vec2 vUv; uniform vec2 res; ${DEPTH}
      void main() {
        vec3 p = at(vUv); if (-p.z > 160.0) { gl_FragColor = vec4(1.0); return; }
        vec2 e = 1.0 / res; vec3 l = p - at(vUv - vec2(e.x, 0.0)), r = at(vUv + vec2(e.x, 0.0)) - p, d = p - at(vUv - vec2(0.0, e.y)), t = at(vUv + vec2(0.0, e.y)) - p;
        vec3 n = normalize(cross(abs(l.z) < abs(r.z) ? l : r, abs(d.z) < abs(t.z) ? d : t));
        float R = 1.1, rad = clamp(R / (-p.z * tan_fov.y) * 0.5, 0.004, 0.22); vec2 g = mod(gl_FragCoord.xy, 4.0); float turn = (g.x * 4.0 + g.y) / 16.0 * 6.2832; float occ = 0.0;
        for (int i = 0; i < 14; i++) { float k = (float(i) + 0.5) / 14.0; float a = float(i) * 2.39996 + turn; vec2 o = vec2(cos(a) * tan_fov.y / tan_fov.x, sin(a)) * rad * k;
          vec3 v = at(vUv + o) - p; float q = dot(v, v); occ += max(dot(v, n) / sqrt(q + 1e-5) - 0.12, 0.0) * smoothstep(R * R * 2.0, 0.0, q); }
        gl_FragColor = vec4(vec3(1.0 - min(occ / 14.0 * 2.1, 0.8) * smoothstep(160.0, 60.0, -p.z)), 1.0); }`,
  });
  const mix = new ShaderMaterial({
    uniforms: u, vertexShader: VERT, depthTest: false, depthWrite: false,
    fragmentShader: `varying vec2 vUv; uniform vec2 res; uniform sampler2D tAo, tColor; uniform vec3 up; uniform float wet, blur, turn, rain, mist; uniform vec3 haze; uniform mat4 view; uniform vec4 uLamps[${LAMPS}]; ${SAFE} ${DEPTH}
      vec2 to_uv(vec3 p) { return p.xy / (-p.z * tan_fov) * 0.5 + 0.5; }
      // 路面反光：從路面沿反射方向往前找，打到什麼就把它的顏色淡淡疊上去
      vec3 mirror(vec3 p, vec3 c, float pud) {
        vec2 e = 1.0 / res; vec3 dx = at(vUv + vec2(e.x, 0.0)) - p, dy = at(vUv + vec2(0.0, e.y)) - p; vec3 n = normalize(cross(dx, dy)); if (dot(n, up) < 0.985) return c;
        vec3 v = normalize(p); float cosv = max(-dot(v, up), 0.0); float f = mix(pow(1.0 - cosv, 4.0) * wet, 0.10 + 0.90 * pow(1.0 - cosv, 2.6), pud * rain); if (f < 0.01) return c;
        vec3 d = reflect(v, up); float len = 0.3, old = 0.0; vec3 hit = vec3(0.0); float got = 0.0;
        for (int i = 0; i < 30; i++) { vec3 q = p + d * len; if (q.z > -0.2) break; vec2 uv = to_uv(q); if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) break; float z = dist(uv);
          if (-q.z > z + 0.02 && -q.z < z + 0.6 + len * 0.22) {
            float a = old, b = len; for (int k = 0; k < 5; k++) { float m = (a + b) * 0.5; vec3 t = p + d * m; if (-t.z > dist(to_uv(t))) b = m; else a = m; } uv = to_uv(p + d * b);
            // 柏油是粗的：倒影上下拉長、糊開，越遠的東西越糊
            float n = 0.0; vec2 r = vec2(0.0035, 0.014) * clamp(b * 0.35, 0.4, 3.0) / (1.0 + -p.z * 0.03) * mix(1.0, 0.22, pud);
            for (int x = -1; x < 2; x++) for (int y = -2; y < 3; y++) { vec3 t = texture2D(tColor, uv + vec2(x, y) * r).rgb; if (!broken(t)) { hit += min(t, vec3(4.0)); n += 1.0; } } hit /= max(n, 1.0);
            got = smoothstep(0.0, 0.12, min(uv.x, min(1.0 - uv.x, 1.0 - uv.y))); break; } old = len; len *= 1.2; }
        if (pud * rain > 0.0) { vec3 sky = haze * 0.55; hit = mix(sky, hit, got); got = max(got, pud * rain); } // 沒打到東西就映天色，倒影邊緣才不會缺一塊
        if (got <= 0.0) return c; return c + (hit - c * 0.35) * f * got * smoothstep(90.0, 30.0, -p.z); }
      // 薄霧裡的燈：沿視線把每盞燈照亮的水氣加起來
      vec3 airlight(vec3 v, float z) { float e = 0.0; for (int i = 0; i < ${LAMPS}; i++) { if (uLamps[i].w < 0.1) continue; vec3 l = (view * vec4(uLamps[i].xyz, 1.0)).xyz; float a = dot(l, v), h = sqrt(max(dot(l, l) - a * a, 0.0) + 0.6); e += max((atan((z - a) / h) + atan(a / h)) / h - 0.16, 0.0) * uLamps[i].w; } return vec3(1.0, 0.60, 0.27) * min(e, 4.0) * 0.045 * mist; }
      void main() { float z = dist(vUv), s = 0.0, w = 0.0;
        for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) { vec2 q = vUv + (vec2(i, j) - 1.5) / res; float k = 1.0 / (0.02 + abs(dist(q) - z) / z * 12.0); float o = texture2D(tAo, q).r; if (broken(o) || broken(k)) continue; s += o * k; w += k; }
        vec3 c = texture2D(tColor, vUv).rgb;
        if (broken(c)) { c = vec3(0.0); float n = 0.0; for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) { vec3 b = texture2D(tColor, vUv + vec2(i, j) * 0.5 / res).rgb; if (!broken(b)) { c += b; n += 1.0; } } c /= max(n, 1.0); }
        if (blur > 0.0 && z > 1.9) { // 騎快時兩側往後拉一點，車頭和手不糊
          vec2 o = (vUv - vec2(0.5, 0.56)); vec2 go = o * dot(o, o) * blur * smoothstep(1.9, 4.0, z) + vec2(turn, 0.0); float n = 1.0; for (int i = 1; i < 7; i++) { vec2 q = vUv - go * float(i) / 6.0; vec3 b = texture2D(tColor, q).rgb; if (dist(q) > 1.9 && !broken(b)) { c += b; n += 1.0; } } c /= n; }
        if (wet > 0.0 && z < 90.0) c = mirror(at(vUv), c, clamp((1.0 - texture2D(tColor, vUv).a) * 2.0, 0.0, 1.0));
        if (mist > 0.0) { vec3 q = at(vUv); float len = length(q); c += airlight(q / len, min(len, 400.0)); }
        gl_FragColor = vec4(clamp(c * (w > 0.0 ? s / w : 1.0), 0.0, 24.0), 1.0); }`,
  });
  const bloom = new UnrealBloomPass(new Vector2(1, 1), 0.3, 0.5, 0.95); const out = new OutputPass(); out.renderToScreen = true;
  const draw = (m, to) => { quad.material = m; renderer.setRenderTarget(to); renderer.render(quad, cam); };
  return {
    main, mix_rt,
    resize(w, h) { main.setSize(w, h); mix_rt.setSize(w, h); ao_rt.setSize(w >> 1, h >> 1); u.res.value.set(w >> 1, h >> 1); bloom.setSize(w, h); out.setSize(w, h); },
    render(strength, { rain = 0, mist = 0, wet = 0, blur = 0, turn = 0 } = {}) {
      u.up.value.set(0, 1, 0).transformDirection(camera.matrixWorldInverse); u.wet.value = wet; u.rain.value = rain; u.mist.value = mist; u.blur.value = blur; u.turn.value = turn;
      const t = Math.tan(camera.fov * Math.PI / 360); u.tan_fov.value.set(t * camera.aspect, t);
      renderer.setRenderTarget(main); renderer.render(scene, camera);
      const auto = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false;
      draw(ao, ao_rt); draw(mix, mix_rt); bloom.strength = strength; bloom.render(renderer, null, mix_rt, 0, false); renderer.setRenderTarget(null); out.render(renderer, null, mix_rt, 0, false);
      renderer.shadowMap.autoUpdate = auto;
    },
  };
}
