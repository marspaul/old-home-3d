// 夜裡的光點：路燈頭的光暈、車燈。用點畫，遠遠一排燈也看得到。
import { BufferAttribute, BufferGeometry, CustomBlending, DynamicDrawUsage, Group, OneFactor, Points, ShaderMaterial, Vector2, ZeroFactor } from 'three';
import { shared } from './material.js';

export function create_glow(world, renderer) {
  const u = { uLamp: shared.uLamp, scale: { value: 700 }, density: { value: 0.002 } };
  const mat = new ShaderMaterial({
    uniforms: u, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneFactor,
    vertexShader: `attribute vec4 aColor; attribute vec3 aFace; uniform float scale, density, uLamp; varying vec3 vC;
      void main() { vec4 p = viewMatrix * vec4(position, 1.0); float d = max(-p.z, 0.1); vec3 to = normalize(cameraPosition - position); float face = dot(aFace, aFace) > 0.01 ? pow(max(dot(to, aFace), 0.0), 1.6) : 1.0;
        p.z += min(0.5, d * 0.2); gl_Position = projectionMatrix * p; float s = aColor.a * scale / d; float s1 = clamp(s, 3.0, 420.0); gl_PointSize = s1;
        vC = aColor.rgb * uLamp * face * exp(-d * density) * min(1.0, s * s / (s1 * s1) * 3.0 + 0.12) * smoothstep(1500.0, 700.0, d) * smoothstep(0.4, 2.5, d); }`,
    fragmentShader: `varying vec3 vC; void main() { vec2 q = gl_PointCoord * 2.0 - 1.0; float r = length(q); if (r > 1.0) discard; float a = exp(-r * r * 60.0) * 2.2 + pow(1.0 - r, 3.0) * 0.16; gl_FragColor = vec4(vC * a, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
  });
  const make = (n, dynamic) => { const g = new BufferGeometry(); for (const [k, w] of [['position', 3], ['aColor', 4], ['aFace', 3]]) { const a = new BufferAttribute(new Float32Array(n * w), w); if (dynamic) a.setUsage(DynamicDrawUsage); g.setAttribute(k, a); } const o = new Points(g, mat); o.frustumCulled = false; o.renderOrder = 20; return o; };
  const posts = world.lamp_heads; const still = make(posts.length, false); posts.forEach((p, i) => { still.geometry.attributes.position.setXYZ(i, p[0], p[1], p[2]); const k = p[3]; still.geometry.attributes.aColor.setXYZW(i, 3.2 * k ** 0.4, 1.9 * k ** 0.4, 0.9 * k ** 0.4, 4.2 * k ** 0.5); });
  const CAP = 160; const moving = make(CAP, true); const group = new Group(); group.add(still, moving); let n = 0; const size = new Vector2();
  const add = (x, y, z, c, s, face) => { if (n >= CAP) return; const a = moving.geometry.attributes; a.position.setXYZ(n, x, z, -y); a.aColor.setXYZW(n, c[0], c[1], c[2], s); a.aFace.setXYZ(n, face[0], 0, -face[1]); n++; };
  return {
    group,
    step(fleet, camera, fog) {
      group.visible = shared.uLamp.value > 0.01; if (!group.visible) return; renderer.getDrawingBufferSize(size); u.scale.value = size.y / (2 * Math.tan(camera.fov * Math.PI / 360)); u.density.value = fog * 0.8; n = 0;
      for (const a of fleet) {
        if (!a.alive || a.x === undefined) continue; const [c, s] = [Math.cos(a.yaw), Math.sin(a.yaw)]; const [L, W] = a.car ? [2.25, 0.68] : [0.78, 0];
        for (const w of a.car ? [-W, W] : [0]) { add(a.x + c * L - s * w, a.y + s * L + c * w, a.z + (a.car ? 0.68 : 0.8), [3.2, 3.0, 2.6], a.car ? 1.7 : 1.4, [c, s]); add(a.x - c * L - s * w, a.y - s * L + c * w, a.z + (a.car ? 0.82 : 0.68), a.v < a.last - 0.02 ? [3.4, 0.22, 0.1] : [1.5, 0.08, 0.04], 1.0, [-c, -s]); } a.last = a.v;
      }
      moving.geometry.setDrawRange(0, n); for (const k of ['position', 'aColor', 'aFace']) moving.geometry.attributes[k].needsUpdate = true;
    },
  };
}
