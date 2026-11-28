// Shared materials, geometry helpers and a static batcher (merges geometry per material).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

export const PAL = {
  ground: '#ebe7e1', paving: '#f3f0eb', asphalt: '#dcd8d2', line: '#ffffff', curb: '#d2cdc6',
  white: '#f5f3ef', concrete: '#e2ded8', grey: '#b8b3ad', steel: '#8d9094', dark: '#2c2826',
  red: '#d0142f', redDeep: '#a40f25', copper: '#b8662f', beige: '#e7d3b8', brown: '#5e3f2c',
  glass: '#2a2b30', warm: '#ffd08c', grass: '#c9d3b7', tree: '#2f8a78', tree2: '#3c9a86', tree3: '#b56a35',
};

const cache = new Map();
export function mat(name, extra = {}) {
  const key = name + JSON.stringify(extra);
  if (cache.has(key)) return cache.get(key);
  const base = {
    color: PAL[name] || name, roughness: 0.82, metalness: 0,
    ...({
      red: { roughness: 0.55 }, redDeep: { roughness: 0.55 },
      glass: { roughness: 0.12, metalness: 0.25, envMapIntensity: 1.6 },
      steel: { roughness: 0.38, metalness: 0.65 },
      copper: { roughness: 0.32, metalness: 0.85, envMapIntensity: 1.4 },
      dark: { roughness: 0.6 },
      warm: { emissive: PAL.warm, emissiveIntensity: 1.6, roughness: 0.4 },
    }[name] || {}),
    ...extra,
  };
  const m = new THREE.MeshStandardMaterial(base);
  cache.set(key, m);
  return m;
}

/* -------- geometry helpers (all return geometry positioned in world/local space) -------- */
const _o = new THREE.Object3D();
export function xf(geo, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1) {
  _o.position.set(x, y, z); _o.rotation.set(rx, ry, rz); _o.scale.set(sx, sy, sz); _o.updateMatrix();
  return geo.applyMatrix4(_o.matrix);
}
/** rounded box with its BASE at y */
export function rbox(w, h, d, x, y, z, r = 0.12, ry = 0) {
  const rr = Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001);
  return xf(new RoundedBoxGeometry(w, h, d, 2, Math.max(0.001, rr)), x, y + h / 2, z, 0, ry);
}
export function box(w, h, d, x, y, z, ry = 0) { return xf(new THREE.BoxGeometry(w, h, d), x, y + h / 2, z, 0, ry); }
export function cyl(rt, rb, h, x, y, z, seg = 16) { return xf(new THREE.CylinderGeometry(rt, rb, h, seg), x, y + h / 2, z); }

/** Static batcher: collect geometry per material, merge into one mesh per material. */
export class Batch {
  constructor() { this.map = new Map(); }
  add(matName, geo, opts) {
    const k = typeof matName === 'string' ? matName : matName.uuid;
    if (!this.map.has(k)) this.map.set(k, { name: matName, list: [], opts });
    const g = geo.index ? geo.toNonIndexed() : geo;
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
    for (const name of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(name)) g.deleteAttribute(name);
    this.map.get(k).list.push(g);
    return this;
  }
  build(parent, { cast = true, receive = true } = {}) {
    const out = [];
    for (const { name, list, opts } of this.map.values()) {
      const m = typeof name === 'string' ? mat(name) : name;
      const mesh = new THREE.Mesh(mergeGeometries(list, false), m);
      mesh.castShadow = opts?.cast ?? cast; mesh.receiveShadow = opts?.receive ?? receive;
      mesh.matrixAutoUpdate = false; mesh.updateMatrix();
      parent.add(mesh); out.push(mesh);
    }
    this.map.clear();
    return out;
  }
}

/* -------- canvas text textures (redrawn once web fonts are ready) -------- */
const texts = [];
export function textTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  t.userData.redraw = () => { const g = c.getContext('2d'); g.clearRect(0, 0, w, h); draw(g, w, h); t.needsUpdate = true; };
  t.userData.redraw(); texts.push(t); return t;
}
export function redrawTexts() { texts.forEach((t) => t.userData.redraw()); }
export function spacedText(g, s, cx, cy, sp) {
  const ch = [...s], ws = ch.map((c) => g.measureText(c).width);
  let x = cx - (ws.reduce((a, b) => a + b, 0) + sp * (ch.length - 1)) / 2;
  ch.forEach((c, i) => { g.fillText(c, x, cy); x += ws[i] + sp; });
}
export const wordmark = (color = '#fff', bg = null) => textTex(1024, 220, (g, w, h) => {
  if (bg) { g.fillStyle = bg; g.fillRect(0, 0, w, h); }
  g.fillStyle = color; g.textBaseline = 'middle';
  g.font = `500 ${h * 0.72}px Jost, "Segoe UI", Arial, sans-serif`;
  spacedText(g, 'KAIROX', w / 2, h * 0.54, h * 0.1);
});

export function rand(seed = 1) {
  return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
