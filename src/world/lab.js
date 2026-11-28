// Kairox AI Lab front + the "living" tech layer of the HQ campus:
// glass lab with blinking server racks, delivery drones, autonomous shuttles,
// delivery robots, solar EV carport, floating AI core, data pulses.
import * as THREE from 'three';
import { Batch, PAL, mat, rbox, box, cyl, xf, wordmark, textTex, spacedText } from './kit.js';
import { makeCar } from './models/vehicles.js';
import { Crowd, loopPath } from './models/life.js';

export function buildLab(root, { TX, TZ, TOP, quality }) {
  const b = new Batch(), anims = [], hotspots = [];
  const X0 = -32, X1 = -4, XC = (X0 + X1) / 2, W = X1 - X0, Z0 = -11, Z1 = -6;

  /* ---------------- glazed lab front (2 floors) ---------------- */
  b.add('concrete', box(W, 0.3, Z1 - Z0, XC, 0, (Z0 + Z1) / 2));
  b.add('white', box(W, 0.55, Z1 - Z0 + 0.2, XC, 5.35, (Z0 + Z1) / 2));
  b.add('white', box(0.5, 12, Z1 - Z0, X0 + 0.25, 0, (Z0 + Z1) / 2));
  b.add('white', box(0.5, 12, Z1 - Z0, X1 - 0.25, 0, (Z0 + Z1) / 2));
  for (let x = X0 + 0.5; x <= X1 - 0.4; x += W / 12) b.add('white', box(0.2, 11.6, 0.25, x, 0.3, Z1));
  b.add('white', box(W, 0.35, 0.3, XC, 5.4, Z1));
  b.add('red', rbox(W + 0.4, 1.4, 0.7, XC, 10.6, Z1 + 0.1, 0.08));
  const labSign = new THREE.Mesh(new THREE.PlaneGeometry(13, 1.1), new THREE.MeshStandardMaterial({ transparent: true, roughness: 0.5, map: textTex(1400, 120, (g, w, h) => { g.fillStyle = '#fff'; g.textBaseline = 'middle'; g.font = `500 ${h * 0.62}px Jost, Arial`; spacedText(g, 'KAIROX  AI  LAB', w / 2, h * 0.54, h * 0.22); }) }));
  labSign.position.set(XC - 5, 11.3, Z1 + 0.47); root.add(labSign);
  // warm ceiling light strips (glow through the glass)
  for (const y of [5.15, 10.15]) for (let x = X0 + 2; x < X1 - 1; x += 4) b.add('warm', box(2.6, 0.08, 0.5, x, y, -8.2));
  // ground floor: server racks along the back wall
  const racks = [];
  for (let x = X0 + 1.4; x < X1 - 1; x += 1.05) { b.add('dark', rbox(0.9, 2.7, 1.0, x, 0.3, -10.2, 0.05)); racks.push(x); }
  for (let x = X0 + 2.4; x < X1 - 2; x += 5.2) { b.add('white', rbox(2.4, 0.9, 1.1, x, 0.3, -7.6, 0.08)); b.add('dark', box(1.0, 0.65, 0.06, x, 1.25, -7.85)); }
  // upper floor: desks with screens
  for (let x = X0 + 2.5; x < X1 - 2; x += 3.6) { b.add('white', box(2.6, 0.08, 1.1, x, 6.6, -8.8)); b.add('dark', box(0.05, 0.85, 0.05, x, 5.7, -8.8)); b.add('dark', box(0.9, 0.55, 0.05, x - 0.5, 6.7, -9.25)); b.add('dark', box(0.9, 0.55, 0.05, x + 0.6, 6.7, -9.25)); }
  // LEDs on the racks (blink)
  const LED_N = racks.length * 8;
  const leds = new THREE.InstancedMesh(new THREE.BoxGeometry(0.16, 0.06, 0.04), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), LED_N);
  const o = new THREE.Object3D(), c = new THREE.Color();
  let li = 0;
  racks.forEach((x) => { for (let r = 0; r < 4; r++) for (let k = 0; k < 2; k++) { o.position.set(x - 0.2 + k * 0.4, 0.9 + r * 0.55, -9.68); o.updateMatrix(); leds.setMatrixAt(li, o.matrix); leds.setColorAt(li++, c.set(PAL.red)); } });
  root.add(leds);
  const ledCols = [new THREE.Color('#ff2a3d').multiplyScalar(1.6), new THREE.Color('#ffffff').multiplyScalar(1.2), new THREE.Color('#ffb35c').multiplyScalar(1.3), new THREE.Color('#3a2a26')];
  // glass skin
  const glass = new THREE.Mesh(new THREE.BoxGeometry(W - 0.6, 11.4, 0.06), new THREE.MeshPhysicalMaterial({ color: '#cfe0e4', roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.22, envMapIntensity: 1.5, depthWrite: false }));
  glass.position.set(XC, 0.3 + 5.7, Z1 + 0.05); root.add(glass);
  // people inside (own small crowd so they can stand on the upper floor)
  const inside = new Crowd(root, 10);
  for (let k = 0; k < 10; k++) {
    const up = k % 2 === 0, y = up ? 5.62 : 0.3, xa = X0 + 2 + Math.random() * 10, xb = xa + 6 + Math.random() * 8, sp = 0.9 + Math.random() * 0.4, off = Math.random() * 20;
    inside.add((t, s) => { const L = xb - xa, T = L / sp, k2 = (t + off) % (2 * T + 4); let f, dir = 1; s.moving = true; if (k2 < T) f = k2 / T; else if (k2 < T + 2) { f = 1; s.moving = false; } else if (k2 < 2 * T + 2) { f = 1 - (k2 - T - 2) / T; dir = -1; } else { f = 0; s.moving = false; dir = -1; } s.x = xa + L * f; s.z = up ? -7.6 : -8.6; s.y = y; s.heading = dir > 0 ? Math.PI / 2 : -Math.PI / 2; },
      { shirt: [PAL.white, PAL.red, PAL.dark, PAL.beige][k % 4] });
  }
  inside.finalize();

  /* ---------------- solar EV carport in the forecourt ---------------- */
  b.add('glass', box(24, 0.25, 8.4, -18, 4.2, 6.2).rotateX(0).applyMatrix4(new THREE.Matrix4()));
  for (let x = -29.6; x <= -6.4; x += 2.4) b.add('steel', box(0.06, 0.06, 8.4, x, 4.46, 6.2));
  b.add('white', box(24.4, 0.35, 0.4, -18, 3.9, 2.0)); b.add('white', box(24.4, 0.35, 0.4, -18, 3.9, 10.4));
  for (const x of [-29.8, -18, -6.2]) for (const z of [2.0, 10.4]) b.add('white', box(0.35, 3.9, 0.35, x, 0, z));
  const chargerLights = [];
  for (let k = 0; k < 7; k++) {
    const x = -27.4 + k * 3.15;
    b.add('white', rbox(0.5, 1.5, 0.35, x, 0.1, 1.2, 0.08));
    const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.1, 0.04), new THREE.MeshBasicMaterial({ color: k % 3 ? '#ff3346' : '#ffffff', toneMapped: false })); lamp.position.set(x, 1.35, 1.4); root.add(lamp); chargerLights.push(lamp);
    if (k !== 4) { const car = makeCar(['white', 'grey', 'red', 'dark', 'white', 'beige', 'white'][k]); car.position.set(x, 0, 5.6); car.rotation.y = Math.PI; root.add(car); }
    b.add('line', box(0.12, 0.02, 5.2, x + 1.57, 0.12, 5.8));
  }

  /* ---------------- autonomous shuttle lane ---------------- */
  b.add('red', box(76, 0.02, 0.12, 6, 0.13, -1.3)); b.add('red', box(76, 0.02, 0.12, 6, 0.13, -3.9));
  for (const x of [-18, 19]) b.add('red', box(6, 0.03, 2.6, x, 0.12, -2.6));
  const shuttle = () => {
    const g = new THREE.Group(), sb = new Batch();
    sb.add('white', rbox(2.3, 2.5, 4.8, 0, 0.35, 0, 0.7));
    sb.add('glass', rbox(2.36, 1.0, 4.2, 0, 1.55, 0, 0.35));
    sb.add('red', box(2.34, 0.32, 4.5, 0, 0.95, 0));
    sb.add('warm', box(1.2, 0.12, 0.05, 0, 1.0, 2.41)); sb.add('warm', box(1.2, 0.12, 0.05, 0, 1.0, -2.41));
    for (const z of [-1.5, 1.5]) for (const s of [-1, 1]) sb.add('dark', xf(new THREE.CylinderGeometry(0.4, 0.4, 0.3, 14), s * 1.05, 0.4, z, 0, 0, Math.PI / 2));
    sb.build(g); root.add(g); return g;
  };
  const shuttles = [shuttle(), shuttle()];
  const lane = { x0: -29, x1: 44, stops: [-18, 19] };
  const shuttleAt = (t, off, g) => {
    // travel x0→x1 and back with a 4s dwell at each stop and 2s at each end
    const seg = [], push = (a, b2) => seg.push({ a, b: b2, d: Math.abs(b2 - a) / 6 });
    const pts = [lane.x0, ...lane.stops, lane.x1];
    for (let i = 0; i < pts.length - 1; i++) push(pts[i], pts[i + 1]);
    const back = pts.slice().reverse(); for (let i = 0; i < back.length - 1; i++) push(back[i], back[i + 1]);
    const dwell = 3.5, total = seg.reduce((s, q) => s + q.d + dwell, 0);
    let k = (t + off) % total;
    for (const q of seg) {
      if (k < dwell) { g.position.set(q.a, 0, -2.6); g.rotation.y = q.b > q.a ? Math.PI / 2 : -Math.PI / 2; return; }
      k -= dwell;
      if (k < q.d) { let f = k / q.d; f = f * f * (3 - 2 * f); g.position.set(q.a + (q.b - q.a) * f, 0, -2.6); g.rotation.y = q.b > q.a ? Math.PI / 2 : -Math.PI / 2; return; }
      k -= q.d;
    }
  };

  /* ---------------- floating AI core pavilion ---------------- */
  const CX = 14.5, CZ = 3.2;
  b.add('concrete', cyl(3.4, 3.6, 0.35, CX, 0, CZ, 36));
  b.add('red', cyl(3.45, 3.45, 0.12, CX, 0.35, CZ, 36));
  const dome = new THREE.Mesh(new THREE.CylinderGeometry(2.8, 2.8, 3.4, 32, 1, true), new THREE.MeshPhysicalMaterial({ color: '#dfeef0', transparent: true, opacity: 0.18, roughness: 0.05, side: THREE.DoubleSide, depthWrite: false }));
  dome.position.set(CX, 2.05, CZ); root.add(dome);
  b.add('white', cyl(2.95, 2.95, 0.3, CX, 3.75, CZ, 32));
  const core = new THREE.Group(); core.position.set(CX, 6.8, CZ); root.add(core);
  const coreMat = new THREE.MeshStandardMaterial({ color: PAL.red, emissive: PAL.red, emissiveIntensity: 0.6, roughness: 0.35, flatShading: true });
  const ico = new THREE.Mesh(new THREE.IcosahedronGeometry(1.25, 0), coreMat); ico.castShadow = true; core.add(ico);
  const ringA = new THREE.Mesh(new THREE.TorusGeometry(2.1, 0.07, 8, 64), mat('copper')); core.add(ringA);
  const ringB = new THREE.Mesh(new THREE.TorusGeometry(2.6, 0.05, 8, 64), mat('copper')); core.add(ringB);
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.5, 2.6, 16, 1, true), new THREE.MeshBasicMaterial({ color: '#ff4458', transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
  beam.position.set(CX, 5.25, CZ); root.add(beam);

  /* ---------------- data pulses along the ground: lab → core → tower ---------------- */
  const route = [[X1 + 0.5, -4.8], [8, -4.8], [CX - 3.6, CZ], [CX + 3.6, CZ - 1], [TX - 2, -4.4]].map(([x, z]) => new THREE.Vector3(x, 0.14, z));
  const dataCurve = new THREE.CatmullRomCurve3(route, false, 'catmullrom', 0.2);
  b.add('#e9c9c4', new THREE.TubeGeometry(dataCurve, 80, 0.06, 4, false));
  const PULSES = 14;
  const pulses = new THREE.InstancedMesh(new THREE.BoxGeometry(0.22, 0.08, 0.9), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff2a3d').multiplyScalar(2), toneMapped: false }), PULSES);
  root.add(pulses);

  /* ---------------- drones: lab roof ⇄ tower roof ⇄ plaza ---------------- */
  const PAD0 = new THREE.Vector3(-6.5, 12.8, -15), PAD1 = new THREE.Vector3(TX + 5, TOP + 3.2, TZ + 2), PAD2 = new THREE.Vector3(36, 0.15, -3.5);
  for (const p of [PAD0, PAD1, PAD2]) { b.add('red', cyl(2.2, 2.2, 0.08, p.x, p.y, p.z, 32)); b.add('white', box(0.35, 0.03, 2.2, p.x - 0.6, p.y + 0.08, p.z)); b.add('white', box(0.35, 0.03, 2.2, p.x + 0.6, p.y + 0.08, p.z)); b.add('white', box(0.9, 0.03, 0.35, p.x, p.y + 0.08, p.z)); }
  const makeDrone = (parcel) => {
    const g = new THREE.Group(), db = new Batch();
    db.add('white', rbox(1.1, 0.38, 1.1, 0, 0, 0, 0.14)); db.add('red', rbox(0.7, 0.16, 0.7, 0, 0.36, 0, 0.06));
    db.add('dark', xf(new THREE.BoxGeometry(2.4, 0.09, 0.14), 0, 0.2, 0, 0, Math.PI / 4)); db.add('dark', xf(new THREE.BoxGeometry(2.4, 0.09, 0.14), 0, 0.2, 0, 0, -Math.PI / 4));
    for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) db.add('dark', cyl(0.1, 0.1, 0.22, x * 0.85, 0.12, z * 0.85, 8));
    db.add('dark', box(0.06, 0.4, 0.06, -0.35, -0.38, 0)); db.add('dark', box(0.06, 0.4, 0.06, 0.35, -0.38, 0));
    if (parcel) db.add('beige', rbox(0.65, 0.5, 0.65, 0, -0.72, 0, 0.05));
    db.build(g, { cast: true });
    const rotors = [];
    for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      const r = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.02, 20), new THREE.MeshStandardMaterial({ color: '#2c2826', transparent: true, opacity: 0.35, depthWrite: false }));
      r.position.set(x * 0.85, 0.36, z * 0.85); g.add(r); rotors.push(r);
      const blade = new THREE.Mesh(new THREE.BoxGeometry(1.05, 0.02, 0.09), mat('dark')); r.add(blade);
    }
    const led = new THREE.Mesh(new THREE.SphereGeometry(0.07, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff2a3d').multiplyScalar(2.5), toneMapped: false })); led.position.set(0, 0.05, 0.58); g.add(led);
    g.scale.setScalar(1.15); root.add(g);
    return { g, rotors, led };
  };
  const flights = [
    { d: makeDrone(true), a: PAD0, b: PAD1, off: 0, alt: 6 },
    { d: makeDrone(true), a: PAD1, b: PAD2, off: 5.5, alt: 4 },
    { d: makeDrone(false), a: PAD2, b: PAD0, off: 11, alt: 10 },
  ];
  const patrol = makeDrone(false);
  const va = new THREE.Vector3(), vb = new THREE.Vector3(), mid = new THREE.Vector3(), pos = new THREE.Vector3(), prev = new THREE.Vector3();
  const ease = (x) => x * x * (3 - 2 * x);
  function flyPos(F, t, out) {
    // up 1.6s → cruise 5s → down 1.6s → wait 3s → (mirror back)
    const up = 1.6, cr = 5.2, dn = 1.6, wt = 3.2, leg = up + cr + dn + wt, k0 = (t + F.off) % (2 * leg);
    const fwd = k0 < leg, k = fwd ? k0 : k0 - leg;
    const A = fwd ? F.a : F.b, B = fwd ? F.b : F.a, top = Math.max(A.y, B.y) + F.alt;
    if (k < up) out.set(A.x, A.y + 0.5 + (top - A.y) * ease(k / up), A.z);
    else if (k < up + cr) {
      const f = ease((k - up) / cr);
      va.set(A.x, top, A.z); vb.set(B.x, top, B.z); mid.copy(va).lerp(vb, 0.5); mid.y += 6;
      out.copy(va).multiplyScalar((1 - f) * (1 - f)).addScaledVector(mid, 2 * f * (1 - f)).addScaledVector(vb, f * f);
    } else if (k < up + cr + dn) out.set(B.x, top - (top - B.y - 0.5) * ease((k - up - cr) / dn), B.z);
    else out.set(B.x, B.y + 0.5, B.z);
    return k < up + cr + dn; // flying?
  }

  /* ---------------- delivery robots on the plaza ---------------- */
  const robots = [];
  for (let k = 0; k < 3; k++) {
    const g = new THREE.Group(), rb = new Batch();
    rb.add('white', rbox(0.9, 0.75, 1.15, 0, 0.25, 0, 0.18)); rb.add('red', rbox(0.92, 0.12, 1.17, 0, 0.62, 0, 0.05));
    for (const z of [-0.4, 0, 0.4]) for (const s of [-1, 1]) rb.add('dark', xf(new THREE.CylinderGeometry(0.17, 0.17, 0.12, 10), s * 0.47, 0.17, z, 0, 0, Math.PI / 2));
    rb.add('steel', box(0.03, 1.2, 0.03, 0.3, 1.0, -0.45));
    rb.build(g);
    const flag = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.22, 0.3), mat('red')); flag.position.set(0.3, 2.05, -0.3); g.add(flag);
    root.add(g);
    const r = 11 + k * 1.3, cx = 28, cz = 5, pts = [];
    for (let a = 0; a < 10; a++) pts.push([cx + Math.cos((a / 10) * Math.PI * 2 + k) * r, cz + Math.sin((a / 10) * Math.PI * 2 + k) * r * 0.72]);
    robots.push({ g, path: loopPath(k % 2 ? pts : pts.reverse(), 1.4), st: {} });
  }

  b.build(root);

  /* ---------------- animation ---------------- */
  const tmpQ = new THREE.Vector3();
  let blinkT = 0;
  anims.push((t, dt) => {
    // racks
    blinkT += dt;
    if (blinkT > 0.09) {
      blinkT = 0;
      for (let n = 0; n < 18; n++) { const i = (Math.random() * LED_N) | 0; leds.setColorAt(i, ledCols[(Math.random() * ledCols.length) | 0]); }
      leds.instanceColor.needsUpdate = true;
    }
    inside.update(t);
    chargerLights.forEach((l, k) => { l.visible = k % 3 !== 0 || Math.sin(t * 3 + k) > -0.3; });
    shuttleAt(t, 0, shuttles[0]); shuttleAt(t, 26, shuttles[1]);
    // AI core
    ico.rotation.set(t * 0.35, t * 0.5, 0);
    core.position.y = 6.8 + Math.sin(t * 1.2) * 0.25;
    ringA.rotation.set(Math.PI / 2 + Math.sin(t * 0.6) * 0.35, 0, t * 0.8);
    ringB.rotation.set(Math.PI / 2.6, t * -0.5, Math.cos(t * 0.4) * 0.3);
    coreMat.emissiveIntensity = 0.55 + Math.sin(t * 2.4) * 0.25;
    beam.material.opacity = 0.25 + Math.sin(t * 2.4) * 0.1;
    // data pulses
    for (let i = 0; i < PULSES; i++) {
      const u = (i / PULSES + t * 0.07) % 1;
      dataCurve.getPointAt(u, pos); dataCurve.getTangentAt(u, tmpQ);
      o.position.copy(pos); o.position.y = 0.2; o.rotation.set(0, Math.atan2(tmpQ.x, tmpQ.z), 0); o.updateMatrix(); pulses.setMatrixAt(i, o.matrix);
    }
    pulses.instanceMatrix.needsUpdate = true;
    // drones
    for (const F of flights) {
      prev.copy(F.d.g.position);
      const flying = flyPos(F, t, pos);
      F.d.g.position.copy(pos);
      const dx = pos.x - prev.x, dz = pos.z - prev.z;
      if (Math.abs(dx) + Math.abs(dz) > 0.002) F.d.g.rotation.y = Math.atan2(dx, dz);
      F.d.g.rotation.x = flying ? Math.min(0.25, Math.hypot(dx, dz) * 2) : 0;
      F.d.rotors.forEach((r) => { r.rotation.y += flying ? 1.6 : 0.15; });
      F.d.led.visible = (t * 2) % 1 < 0.6;
    }
    const pa = t * 0.22;
    patrol.g.position.set(4 + Math.cos(pa) * 34, 24 + Math.sin(t * 0.7) * 1.5, -6 + Math.sin(pa) * 22);
    patrol.g.rotation.y = -pa; patrol.g.rotation.z = 0.12;
    patrol.rotors.forEach((r) => { r.rotation.y += 1.6; });
    // robots
    robots.forEach((rb) => { rb.path(t, rb.st); rb.g.position.set(rb.st.x, 0.1, rb.st.z); rb.g.rotation.y = rb.st.heading; });
  });

  hotspots.push({ pos: new THREE.Vector3(CX, 10, CZ), title: 'The AI core', text: 'One intelligence observes, understands, decides and acts — then learns from what happened.' });
  return { anims, hotspots };
}
