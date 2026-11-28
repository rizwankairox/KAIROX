// Renderer, lighting, post-processing (N8AO + bloom + AgX + SMAA), camera rig, quality tiers.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { EffectComposer, RenderPass, EffectPass, BloomEffect, SMAAEffect, FXAAEffect, ToneMappingEffect, ToneMappingMode, VignetteEffect } from 'postprocessing';
import { N8AOPostPass } from 'n8ao';
import gsap from 'gsap';

export const QUALITY = {
  high: { dpr: 1.75, shadow: 4096, ao: 'Medium', aoHalf: false, aa: 'smaa', bloom: true },
  medium: { dpr: 1.5, shadow: 2048, ao: 'Low', aoHalf: true, aa: 'fxaa', bloom: true },
  low: { dpr: 1, shadow: 1024, ao: null, aoHalf: true, aa: 'fxaa', bloom: false },
};

export function detectQuality() {
  const q = new URLSearchParams(location.search).get('q');
  if (q && QUALITY[q]) return q;
  const coarse = matchMedia('(pointer: coarse)').matches;
  const cores = navigator.hardwareConcurrency || 8, mem = navigator.deviceMemory || 8;
  if (cores <= 4 || mem <= 3) return 'low';
  if (coarse || innerWidth < 900) return 'medium';
  return 'high';
}

export class Engine {
  constructor(canvas, quality) {
    this.qName = quality; this.q = QUALITY[quality];
    const r = new THREE.WebGLRenderer({ canvas, antialias: false, stencil: false, depth: true, powerPreference: 'high-performance' });
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFShadowMap;
    r.toneMapping = THREE.NoToneMapping; // handled by the AgX effect
    this.renderer = r;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#eee9e2');
    scene.fog = new THREE.Fog('#eee9e2', 260, 520);
    this.scene = scene;
    const pm = new THREE.PMREMGenerator(r);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.45;

    this.camera = new THREE.PerspectiveCamera(22, 1, 2, 900);

    scene.add(new THREE.HemisphereLight('#ffffff', '#d6cdc2', 0.95));
    const sun = new THREE.DirectionalLight('#fff4e6', 2.7);
    sun.castShadow = true;
    sun.shadow.mapSize.set(this.q.shadow, this.q.shadow);
    const sc = sun.shadow.camera; sc.left = -95; sc.right = 95; sc.top = 95; sc.bottom = -95; sc.near = 20; sc.far = 400; sc.updateProjectionMatrix();
    sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.35;
    sun.shadow.radius = quality === 'high' ? 4 : 2;
    scene.add(sun, sun.target);
    this.sun = sun;

    this.buildComposer();
    // camera rig (target + spherical offset), tweened by gsap
    this.rig = { tx: 0, ty: 0, tz: 0, az: 0, el: 0.6, dist: 150, lift: 0 };
    this.pointer = { x: 0, y: 0, sx: 0, sy: 0 };
    this.viewShift = { x: 0, y: 0 };
    this.tmp = new THREE.Vector3();
    this.resize();
  }

  buildComposer() {
    const { renderer, scene, camera, q } = this;
    const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: 0 });
    composer.addPass(new RenderPass(scene, camera));
    if (q.ao) {
      const ao = new N8AOPostPass(scene, camera, 1, 1);
      ao.configuration.aoRadius = 2.6; ao.configuration.distanceFalloff = 1.2; ao.configuration.intensity = 3.2;
      ao.configuration.color = new THREE.Color('#2b1d15'); ao.configuration.gammaCorrection = false;
      ao.configuration.halfRes = q.aoHalf; ao.setQualityMode(q.ao);
      composer.addPass(ao); this.ao = ao;
    }
    const fx = [];
    if (q.bloom) fx.push(new BloomEffect({ luminanceThreshold: 1.25, luminanceSmoothing: 0.15, intensity: 0.4, mipmapBlur: true, radius: 0.55 }));
    fx.push(new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }));
    fx.push(new VignetteEffect({ offset: 0.3, darkness: 0.28 }));
    composer.addPass(new EffectPass(camera, ...fx));
    composer.addPass(new EffectPass(camera, q.aa === 'smaa' ? new SMAAEffect() : new FXAAEffect()));
    this.composer = composer;
  }

  setViewShift(x, y) { this.viewShift.x = x; this.viewShift.y = y; this.applyView(); }
  applyView() {
    const { w, h } = this, c = this.camera;
    c.aspect = w / h;
    // shift the scene's centre away from the content card (fraction of the viewport)
    c.setViewOffset(w, h, -this.viewShift.x * w, -this.viewShift.y * h, w, h);
    c.updateProjectionMatrix();
  }

  resize() {
    const w = innerWidth, h = innerHeight; this.w = w; this.h = h;
    const dpr = Math.min(devicePixelRatio || 1, this.q.dpr);
    this.renderer.setPixelRatio(dpr);
    this.renderer.setSize(w, h, false);
    this.composer.setSize(w, h);
    this.camera.fov = w / h < 0.8 ? 34 : 22;
    this.applyView();
  }

  degrade() {
    if (this.qName === 'low') return;
    this.qName = this.qName === 'high' ? 'medium' : 'low'; this.q = QUALITY[this.qName];
    this.sun.shadow.map?.dispose(); this.sun.shadow.map = null; this.sun.shadow.mapSize.set(this.q.shadow, this.q.shadow);
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.composer.dispose(); this.ao = null; this.buildComposer(); this.resize();
  }

  setPointer(x, y) { this.pointer.x = x; this.pointer.y = y; }

  /** fly to a view: { tx,ty,tz, az, el, dist } */
  flyTo(v, { duration = 2.4, arc = 0.35, onComplete } = {}) {
    gsap.killTweensOf(this.rig);
    const tl = gsap.timeline({ onComplete });
    tl.to(this.rig, { ...v, duration, ease: 'power3.inOut' }, 0);
    tl.to(this.rig, { lift: arc, duration: duration / 2, ease: 'sine.out' }, 0);
    tl.to(this.rig, { lift: 0, duration: duration / 2, ease: 'sine.in' }, duration / 2);
    return tl;
  }
  setView(v) { Object.assign(this.rig, v); }

  render(dt, t) {
    const r = this.rig, p = this.pointer;
    const k = 1 - Math.exp(-dt * 2.5);
    p.sx += (p.x - p.sx) * k; p.sy += (p.y - p.sy) * k;
    const az = r.az + Math.sin(t * 0.07) * 0.035 + p.sx * 0.05;
    const el = r.el + r.lift * 0.25 - p.sy * 0.025;
    const d = r.dist * (1 + r.lift * 0.45);
    const ce = Math.cos(el);
    this.camera.position.set(r.tx + Math.sin(az) * ce * d, r.ty + Math.sin(el) * d, r.tz + Math.cos(az) * ce * d);
    this.tmp.set(r.tx, r.ty, r.tz);
    this.camera.lookAt(this.tmp);
    // keep the shadow frustum centred on what we look at; light from the left so shadows fall toward the viewer's right
    this.sun.position.set(r.tx - 85, r.ty + 115, r.tz + 30);
    this.sun.target.position.set(r.tx, 0, r.tz); this.sun.target.updateMatrixWorld();
    this.composer.render(dt);
  }
}
