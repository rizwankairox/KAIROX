// Detailed low-poly vehicles. Geometry is built once per type and shared by every instance.
import * as THREE from 'three';
import { Batch, rbox, box, cyl, xf, mat, wordmark } from '../kit.js';

let truckProto = null;
/** Semi truck. Local origin = centre of the trailer's REAR edge on the ground, facing +Z. Length ≈ 16.5 */
export function makeTruck({ trailer = 'red' } = {}) {
  if (!truckProto) truckProto = buildTruckParts();
  const g = new THREE.Group();
  for (const [key, geo] of truckProto.parts) {
    const m = key === 'trailerBody' ? mat(trailer) : key === 'sign' ? truckProto.signMat : mat(key);
    const mesh = new THREE.Mesh(geo, m);
    mesh.castShadow = key !== 'sign'; mesh.receiveShadow = true;
    g.add(mesh);
  }
  return g;
}

function buildTruckParts() {
  const b = new Batch();
  const W = 2.5;
  // trailer (z 0.3 .. 12.6)
  b.add('trailerBody', rbox(W, 2.9, 12.3, 0, 1.25, 6.45, 0.12));
  for (let z = 0.6; z < 12.6; z += 0.9) { b.add('white', box(W + 0.06, 0.08, 0.08, 0, 1.25, z)); b.add('white', box(W + 0.06, 0.08, 0.08, 0, 4.1, z)); }
  b.add('dark', box(W - 0.2, 0.35, 12.0, 0, 0.9, 6.4));           // chassis
  b.add('steel', box(W - 0.3, 2.6, 0.1, 0, 1.38, 0.24));           // rear doors
  b.add('dark', box(0.06, 2.6, 0.14, 0, 1.38, 0.2));
  b.add('red', box(0.5, 0.18, 0.1, -0.95, 1.05, 0.2)); b.add('red', box(0.5, 0.18, 0.1, 0.95, 1.05, 0.2)); // tail lights
  b.add('grey', box(W - 0.1, 0.5, 1.6, 0, 0.75, 9.5));             // landing gear area
  // cab (z 12.9 .. 16.4)
  b.add('red', rbox(W, 2.5, 2.7, 0, 1.15, 15.0, 0.22));             // cabin
  b.add('red', rbox(W - 0.1, 0.7, 1.0, 0, 3.6, 14.4, 0.18));        // roof fairing
  b.add('glass', box(W - 0.3, 1.0, 0.06, 0, 2.55, 16.37));          // windscreen
  b.add('glass', box(0.06, 0.8, 1.1, W / 2 + 0.005, 2.6, 15.6));     // side windows
  b.add('glass', box(0.06, 0.8, 1.1, -W / 2 - 0.005, 2.6, 15.6));
  b.add('dark', box(W - 0.4, 0.7, 0.08, 0, 1.35, 16.37));           // grille
  b.add('grey', rbox(W + 0.06, 0.38, 0.35, 0, 0.75, 16.3, 0.08));   // bumper
  b.add('warm', box(0.35, 0.18, 0.06, -0.85, 1.2, 16.43)); b.add('warm', box(0.35, 0.18, 0.06, 0.85, 1.2, 16.43));
  b.add('dark', box(0.08, 0.5, 0.25, W / 2 + 0.2, 2.6, 16.0)); b.add('dark', box(0.08, 0.5, 0.25, -W / 2 - 0.2, 2.6, 16.0)); // mirrors
  b.add('steel', cyl(0.3, 0.3, 1.2, 0, 0, 0).rotateZ(Math.PI / 2).translate(W / 2 - 0.25, 1.0, 13.4)); // tank
  b.add('dark', box(W - 0.2, 0.4, 3.8, 0, 0.65, 14.4));             // cab chassis
  // wheels
  const wheel = (z) => { for (const s of [-1, 1]) { b.add('dark', xf(new THREE.CylinderGeometry(0.55, 0.55, 0.45, 14), s * (W / 2 - 0.2), 0.55, z, 0, 0, Math.PI / 2)); b.add('grey', xf(new THREE.CylinderGeometry(0.26, 0.26, 0.47, 10), s * (W / 2 - 0.2), 0.55, z, 0, 0, Math.PI / 2)); } };
  [1.6, 2.8, 4.0, 13.4, 15.7].forEach(wheel);
  const parts = [...b.map.entries()].map(([k, v]) => [k, mergeList(v.list)]);
  // brand panels on trailer sides
  const signMat = new THREE.MeshStandardMaterial({ map: wordmark('#ffffff'), transparent: true, roughness: 0.6 });
  const s1 = xf(new THREE.PlaneGeometry(8.4, 1.8), W / 2 + 0.03, 2.75, 6.6, 0, Math.PI / 2, 0);
  const s2 = xf(new THREE.PlaneGeometry(8.4, 1.8), -W / 2 - 0.03, 2.75, 6.6, 0, -Math.PI / 2, 0);
  parts.push(['sign', mergeList([s1, s2])]);
  return { parts, signMat };
}

import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
function mergeList(list) {
  return mergeGeometries(list.map((g) => { const n = g.index ? g.toNonIndexed() : g; if (!n.attributes.uv) n.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(n.attributes.position.count * 2), 2)); return n; }));
}

let carProto = null;
/** Car. Origin = centre on ground, facing +Z. Length ≈ 4.4 */
export function makeCar(color = 'white') {
  if (!carProto) {
    const b = new Batch();
    b.add('body', rbox(1.9, 0.75, 4.4, 0, 0.32, 0, 0.3));
    b.add('body', rbox(1.7, 0.62, 2.3, 0, 1.0, -0.25, 0.28));
    b.add('glass', rbox(1.74, 0.48, 2.1, 0, 1.06, -0.25, 0.2));
    b.add('warm', box(0.4, 0.12, 0.05, -0.62, 0.78, 2.21)); b.add('warm', box(0.4, 0.12, 0.05, 0.62, 0.78, 2.21));
    b.add('red', box(0.4, 0.12, 0.05, -0.62, 0.8, -2.21)); b.add('red', box(0.4, 0.12, 0.05, 0.62, 0.8, -2.21));
    for (const z of [-1.35, 1.35]) for (const s of [-1, 1]) b.add('dark', xf(new THREE.CylinderGeometry(0.36, 0.36, 0.3, 12), s * 0.88, 0.36, z, 0, 0, Math.PI / 2));
    carProto = [...b.map.entries()].map(([k, v]) => [k, mergeList(v.list)]);
  }
  const g = new THREE.Group();
  for (const [k, geo] of carProto) {
    const m = new THREE.Mesh(geo, k === 'body' ? mat(color, { roughness: 0.35, metalness: 0.15 }) : mat(k));
    m.castShadow = true; m.receiveShadow = true; g.add(m);
  }
  return g;
}

/** Forklift with a pallet load. Origin centre on ground facing +Z */
export function makeForklift() {
  const b = new Batch();
  b.add('red', rbox(1.3, 0.9, 2.0, 0, 0.3, 0, 0.12));
  b.add('dark', box(1.2, 0.06, 1.1, 0, 2.2, -0.2));
  for (const [x, z] of [[-0.55, 0.3], [0.55, 0.3], [-0.55, -0.7], [0.55, -0.7]]) b.add('dark', box(0.07, 1.0, 0.07, x, 1.2, z));
  b.add('dark', box(0.8, 0.9, 0.6, 0, 1.2, -0.7));
  b.add('steel', box(0.12, 2.4, 0.12, -0.45, 0.2, 1.08)); b.add('steel', box(0.12, 2.4, 0.12, 0.45, 0.2, 1.08));
  for (const z of [-0.65, 0.65]) for (const s of [-1, 1]) b.add('dark', xf(new THREE.CylinderGeometry(0.32, 0.32, 0.25, 12), s * 0.6, 0.32, z, 0, 0, Math.PI / 2));
  const g = new THREE.Group(); b.build(g);
  const lift = new THREE.Group(); g.add(lift);
  const lb = new Batch();
  lb.add('steel', box(0.15, 0.06, 1.2, -0.3, 0.2, 1.75)); lb.add('steel', box(0.15, 0.06, 1.2, 0.3, 0.2, 1.75));
  lb.add('beige', box(1.2, 0.14, 1.2, 0, 0.26, 1.75));
  lb.add('beige', rbox(1.1, 0.95, 1.1, 0, 0.4, 1.75, 0.04));
  lb.build(lift);
  g.userData.lift = lift;
  return g;
}
