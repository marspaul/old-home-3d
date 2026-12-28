// 景深 shader 取自 nuclear-war-2026/src/render3d/post.ts，用來做出微縮模型的感覺。
import { HalfFloatType, ShaderMaterial, Vector2, WebGLRenderTarget } from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';

const VERT = `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

const DOF_FRAG = `
#include <packing>
uniform sampler2D tDiffuse;
uniform sampler2D tDepth;
uniform float cameraNear;
uniform float cameraFar;
uniform float focus;
uniform float range;
uniform float spread;
uniform float maxBlur;
uniform vec2 resolution;
varying vec2 vUv;
const int TAPS = 28;
float viewDist(vec2 uv) { return -perspectiveDepthToViewZ(texture2D(tDepth, uv).x, cameraNear, cameraFar); }
float coc(float z) { return clamp((abs(z - focus) - range) / (focus * spread), 0.0, 1.0) * maxBlur; }
void main() {
  vec4 center = texture2D(tDiffuse, vUv);
  if (maxBlur < 0.5) { gl_FragColor = center; return; }
  float zc = viewDist(vUv);
  float cc = coc(zc);
  vec3 acc = center.rgb;
  float wsum = 1.0;
  for (int i = 1; i < TAPS; i++) {
    float r = sqrt(float(i) / float(TAPS)) * maxBlur;
    float a = float(i) * 2.39996323;
    vec2 uv = vUv + vec2(cos(a), sin(a)) * r / resolution;
    float zs = viewDist(uv);
    float cs = coc(zs);
    float reach = zs < zc ? cs : min(cs, cc);
    float w = clamp(reach - r + 1.0, 0.0, 1.0);
    acc += min(texture2D(tDiffuse, uv).rgb, vec3(6.0)) * w;
    wsum += w;
  }
  gl_FragColor = vec4(acc / wsum, 1.0);
}`;

export function create_post(renderer, scene, camera) {
  const target = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  const ao = new GTAOPass(scene, camera, 1, 1);
  ao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.2, thickness: 1.2, scale: 1.15, samples: 16 });
  ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 16 });
  const dof = new ShaderPass(new ShaderMaterial({
    uniforms: {
      tDiffuse: { value: null }, tDepth: { value: null },
      cameraNear: { value: camera.near }, cameraFar: { value: camera.far },
      focus: { value: 60 }, range: { value: 8 }, spread: { value: 0.9 }, maxBlur: { value: 0 },
      resolution: { value: new Vector2(1, 1) },
    },
    vertexShader: VERT, fragmentShader: DOF_FRAG,
  }));
  const bloom = new UnrealBloomPass(new Vector2(1, 1), 0.3, 0.5, 0.9);
  [new RenderPass(scene, camera), ao, dof, bloom, new OutputPass()].forEach((p) => composer.addPass(p));
  let ratio = 1;
  return {
    resize(w, h, r) {
      ratio = r;
      composer.setPixelRatio(r);
      composer.setSize(w, h);
      dof.uniforms.resolution.value.set(w * r, h * r);
    },
    render({ focus, range, blur, bloom_strength }) {
      const u = dof.uniforms;
      // GTAO 已經畫過一次深度，直接拿來用
      u.tDepth.value = ao.normalRenderTarget.depthTexture;
      u.focus.value = focus;
      u.range.value = range;
      u.maxBlur.value = blur * ratio;
      // 近裁切面會跟著鏡頭高度變
      u.cameraNear.value = camera.near;
      u.cameraFar.value = camera.far;
      bloom.strength = bloom_strength;
      composer.render();
    },
  };
}
