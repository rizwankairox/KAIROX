// People (articulated, instanced: 5 draw calls for the whole crowd), trees, bushes, flags.
import * as THREE from 'three';
import { mat, PAL, rand } from '../kit.js';

/* ---------------- Crowd ---------------- */
export class Crowd {
  constructor(parent, max = 80) {
    this.max = max; this.list = [];
    const torsoG = new THREE.CapsuleGeometry(0.23, 0.5, 3, 8); // centre at origin
    const headG = new THREE.SphereGeometry(0.16, 10, 8);
    const legG = new THREE.BoxGeometry(0.15, 0.8, 0.17); legG.translate(0, -0.4, 0);   // pivot at hip
    const armG = new THREE.BoxGeometry(0.11, 0.62, 0.13); armG.translate(0, -0.31, 0); // pivot at shoulder
    const white = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.8 });
    const mk = (g, n) => { const m = new THREE.InstancedMesh(g, white, n); m.castShadow = true; m.receiveShadow = true; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; parent.add(m); return m; };
    this.torso = mk(torsoG, max); this.head = mk(headG, max); this.legs = mk(legG, max * 2); this.arms = mk(armG, max * 2);
    this.m = new THREE.Matrix4(); this.l = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.e = new THREE.Euler(); this.v = new THREE.Vector3(); this.s = new THREE.Vector3(1, 1, 1);
    this.c = new THREE.Color();
    [this.torso, this.head, this.legs, this.arms].forEach((m) => { m.count = 0; });
  }
  /** path(t, out:{x,z,heading,moving}) */
  add(path, { shirt = PAL.dark, pants = '#3a3532', skin = '#c99b7a', speed = 1 } = {}) {
    const i = this.list.length; if (i >= this.max) return;
    this.list.push({ path, speed, ph: Math.random() * 6, st: { x: 0, z: 0, heading: 0, moving: true } });
    this.torso.setColorAt(i, this.c.set(shirt)); this.head.setColorAt(i, this.c.set(skin));
    this.legs.setColorAt(i * 2, this.c.set(pants)); this.legs.setColorAt(i * 2 + 1, this.c);
    this.arms.setColorAt(i * 2, this.c.set(shirt)); this.arms.setColorAt(i * 2 + 1, this.c);
    const n = this.list.length;
    this.torso.count = n; this.head.count = n; this.legs.count = n * 2; this.arms.count = n * 2;
  }
  update(t) {
    const { m, l, q, e, v, s } = this;
    this.list.forEach((p, i) => {
      p.path(t * p.speed, p.st);
      const st = p.st, sw = st.moving ? Math.sin(t * 7.5 * p.speed + p.ph) : 0;
      const bob = st.moving ? Math.abs(Math.cos(t * 7.5 * p.speed + p.ph)) * 0.05 : 0;
      e.set(0, st.heading, 0); q.setFromEuler(e); v.set(st.x, (st.y || 0) + bob, st.z); m.compose(v, q, s);
      l.makeTranslation(0, 1.18, 0); this.torso.setMatrixAt(i, l.premultiply(m));
      l.makeTranslation(0, 1.66, 0); this.head.setMatrixAt(i, l.premultiply(m));
      for (let k = 0; k < 2; k++) {
        const side = k ? 1 : -1;
        l.makeRotationX(sw * 0.55 * side); l.setPosition(side * 0.1, 0.86, 0); this.legs.setMatrixAt(i * 2 + k, l.premultiply(m));
        l.makeRotationX(-sw * 0.5 * side); l.setPosition(side * 0.3, 1.45, 0); this.arms.setMatrixAt(i * 2 + k, l.premultiply(m));
      }
    });
    [this.torso, this.head, this.legs, this.arms].forEach((x) => { x.instanceMatrix.needsUpdate = true; });
  }
  finalize() { [this.torso, this.head, this.legs, this.arms].forEach((x) => { if (x.instanceColor) x.instanceColor.needsUpdate = true; }); }
}

/** helpers for crowd paths */
export const loopPath = (pts, speed = 1.2) => {
  const curve = new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, 0, z)), true);
  const L = curve.getLength(), a = new THREE.Vector3(), b = new THREE.Vector3(), off = Math.random();
  return (t, o) => {
    const u = (((off + (t * speed) / L) % 1) + 1) % 1;
    curve.getPointAt(u, a); curve.getPointAt((u + 0.002) % 1, b);
    o.x = a.x; o.z = a.z; o.heading = Math.atan2(b.x - a.x, b.z - a.z); o.moving = true;
  };
};
export const pingPath = (x0, z0, x1, z1, speed = 1.2, pause = 2) => {
  const L = Math.hypot(x1 - x0, z1 - z0), T = L / speed, cyc = 2 * (T + pause), off = Math.random() * cyc;
  return (t, o) => {
    const k = (t + off) % cyc;
    let f, dir;
    if (k < T) { f = k / T; dir = 1; o.moving = true; } else if (k < T + pause) { f = 1; dir = 1; o.moving = false; }
    else if (k < 2 * T + pause) { f = 1 - (k - T - pause) / T; dir = -1; o.moving = true; } else { f = 0; dir = -1; o.moving = false; }
    o.x = x0 + (x1 - x0) * f; o.z = z0 + (z1 - z0) * f;
    o.heading = Math.atan2((x1 - x0) * dir, (z1 - z0) * dir);
  };
};
export const standPath = (x, z, heading) => (t, o) => { o.x = x; o.z = z; o.heading = heading + Math.sin(t * 0.3 + x) * 0.3; o.moving = false; };

/* ---------------- Trees (instanced, faceted) ---------------- */
export class Forest {
  constructor() { this.items = []; }
  add(x, z, s = 1, kind = 0) { this.items.push([x, z, s, kind]); }
  build(parent, seed = 3) {
    const R = rand(seed), n = this.items.length; if (!n) return;
    const trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.16, 0.26, 2.4, 6), mat('brown'), n);
    const crownGeo = new THREE.IcosahedronGeometry(1, 0);
    const crownMat = new THREE.MeshStandardMaterial({ color: 0xffffff, flatShading: true, roughness: 0.85 });
    const crowns = new THREE.InstancedMesh(crownGeo, crownMat, n * 3);
    const o = new THREE.Object3D(), c = new THREE.Color();
    const greens = [PAL.tree, PAL.tree2, '#28786a', '#45a08d'];
    let ci = 0;
    this.items.forEach(([x, z, s, kind], i) => {
      o.position.set(x, 1.2 * s, z); o.rotation.set(0, R() * 6, 0); o.scale.setScalar(s); o.updateMatrix(); trunk.setMatrixAt(i, o.matrix);
      const col = kind === 1 ? [PAL.tree3, '#c98149', '#9c5428'][Math.floor(R() * 3)] : greens[Math.floor(R() * greens.length)];
      const lobes = [[0, 3.1, 0, 1.55, 1.9], [0.55, 2.5, 0.3, 1.15, 1.2], [-0.5, 2.7, -0.35, 1.05, 1.2]];
      lobes.forEach(([dx, dy, dz, r, sy]) => {
        o.position.set(x + dx * s, dy * s, z + dz * s); o.rotation.set(R() * 3, R() * 3, R() * 3);
        o.scale.set(r * s, r * s * sy * 0.9, r * s); o.updateMatrix(); crowns.setMatrixAt(ci, o.matrix);
        crowns.setColorAt(ci, c.set(col).offsetHSL(0, 0, (R() - 0.5) * 0.06)); ci++;
      });
    });
    [trunk, crowns].forEach((m) => { m.castShadow = true; m.receiveShadow = true; parent.add(m); });
  }
}

/* ---------------- Flag that waves (CPU, tiny) ---------------- */
export function makeFlag(color, parent, x, z, h = 9) {
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, h, 8), mat('steel'));
  pole.position.set(x, h / 2, z); pole.castShadow = true; parent.add(pole);
  const geo = new THREE.PlaneGeometry(2.4, 1.5, 12, 4); geo.translate(1.2, 0, 0);
  const flag = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, side: THREE.DoubleSide, roughness: 0.7 }));
  flag.position.set(x + 0.05, h - 0.85, z); flag.castShadow = true; parent.add(flag);
  const base = Float32Array.from(geo.attributes.position.array);
  return (t) => {
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const bx = base[i * 3];
      p.array[i * 3 + 2] = Math.sin(bx * 2.2 - t * 5 + x) * 0.18 * (bx / 2.4);
    }
    p.needsUpdate = true; geo.computeVertexNormals();
  };
}
