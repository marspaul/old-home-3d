import { BackSide, Color, Mesh, PMREMGenerator, Scene, ShaderMaterial, SphereGeometry, Vector3 } from 'three';
import { shared } from './material.js';

export function create_sky(renderer) {
  const u = { top: { value: new Color() }, mid: { value: new Color() }, low: { value: new Color() }, sun: { value: new Vector3() }, glow: { value: new Color() }, disc: { value: 1 }, stars: { value: 0 }, around: { value: 0 }, uTime: shared.uTime, tNoise: shared.tNoise };
  const mat = new ShaderMaterial({
    uniforms: u, side: BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform vec3 top, mid, low, sun, glow; uniform float disc, stars, uTime, around; uniform sampler2D tNoise;
      float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main() {
        vec3 v = normalize(d); float e = max(v.y, 0.0);
        vec3 c = mix(low, mid, smoothstep(0.0, 0.22, e)); c = mix(c, top, smoothstep(0.12, 0.75, e));
        float s = max(dot(v, sun), 0.0);
        vec2 q = v.xz / (e + 0.16) * 0.055 + uTime * 0.00025;
        float n = texture2D(tNoise, q).r * 0.62 + texture2D(tNoise, q * 3.1 + 0.3).r * 0.38;
        float k = smoothstep(0.50, 0.70, n) * smoothstep(0.02, 0.2, e);
        vec3 cloud = mix(mid * 1.02, (stars > 0.0 ? low * 0.95 : vec3(dot(low, vec3(0.34)) * 1.35)) + glow * 0.6, smoothstep(0.52, 0.82, n));
        if (stars > 0.0) { vec2 w = v.xz / (e + 0.6) * 150.0; vec2 g = floor(w); vec2 o = fract(w) - 0.5; c += stars * step(0.9975, h(g)) * h(g + 3.0) * exp(-dot(o, o) * 40.0) * smoothstep(0.12, 0.45, e); }
        c = mix(c, cloud, k * 0.72);
        c += glow * pow(s, 6.0) + glow * pow(s, 180.0) * 1.5 + disc * glow * smoothstep(0.99965, 0.9998, s) * 30.0;
        if (around > 0.5) { // 只給反光用：地平線一圈房子的影子和地面，玻璃和烤漆才不會只反射天空
          float a = atan(v.z, v.x) * 9.0; float roof = 0.10 + 0.16 * h(vec2(floor(a), 3.0)) + 0.05 * h(vec2(floor(a * 3.1), 7.0)); vec3 wall = mix(low, mid, 0.4) * (0.22 + 0.3 * h(vec2(floor(a), 9.0)));
          float win = step(0.45, fract(a * 4.0)) * step(0.5, fract(v.y * 32.0)); c = mix(c, wall * (1.0 - 0.45 * win), smoothstep(roof + 0.01, roof - 0.01, v.y)); c = mix(c, low * 0.16, smoothstep(0.0, -0.05, v.y)); }
        gl_FragColor = vec4(c, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new Mesh(new SphereGeometry(1, 32, 20), mat); mesh.frustumCulled = false; mesh.renderOrder = 10;
  const pm = new PMREMGenerator(renderer); let last = null;
  return {
    mesh,
    set(p, sun) {
      u.top.value.set(p.top); u.mid.value.set(p.mid); u.low.value.set(p.low); u.sun.value.copy(sun); u.glow.value.set(p.sunColor).multiplyScalar(p.lamps === 1 ? 0.08 : 0.3); u.stars.value = p.lamps === 1 ? 0.5 : 0;
      const s = new Scene(); const m = mesh.clone(); m.material = mat; u.disc.value = 0; u.around.value = 1; s.add(m);
      const rt = pm.fromScene(s, 0.01, 0.1, 10); u.disc.value = 1; u.around.value = 0; last?.dispose(); last = rt;
      return rt.texture;
    },
  };
}
