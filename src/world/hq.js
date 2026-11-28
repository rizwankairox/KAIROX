// HERO — Kairox HQ campus: AI lab with glass front + server racks, drones, shuttles, HQ tower, plaza,
// AI core, copper logo sculpture, road traffic and people. Everything static is merged per material.
import * as THREE from 'three';
import { Batch, PAL, mat, rbox, box, cyl, xf, wordmark, textTex, spacedText, rand } from './kit.js';
import { makeCar } from './models/vehicles.js';
import { buildLab } from './lab.js';
import { Crowd, Forest, loopPath, pingPath, standPath, makeFlag } from './models/life.js';


export function buildHQ(scene, quality) {
  const root = new THREE.Group(); scene.add(root);
  const b = new Batch(), R = rand(11);
  const anims = [];
  const hotspots = [];

  /* ---------------- ground ---------------- */
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), mat('ground'));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; root.add(ground);
  const slab = (m, w, d, x, z, h = 0.06) => b.add(m, box(w, h, d, x, 0, z));
  slab('paving', 42, 21, -13, 4.5, 0.1);       // lab forecourt
  slab('asphalt', 26, 40, -49, -7);             // parking
  slab('paving', 36, 22, 24, 3, 0.1);           // plaza
  slab('grass', 34, 46, 60, -9, 0.08);          // lawn east
  slab('grass', 40, 18, -10, -38, 0.08);        // lawn north
  slab('paving', 400, 3.2, 0, 16.6, 0.14);      // sidewalk
  slab('asphalt', 400, 10, 0, 24);              // road
  slab('paving', 400, 3.2, 0, 30.6, 0.14);      // far sidewalk
  slab('grass', 400, 40, 0, 52, 0.08);          // across the road
  for (let x = -198; x < 200; x += 6) b.add('line', box(2.6, 0.02, 0.18, x, 0.07, 24));
  // dock bay lines + parking lines + plaza grid
  for (let k = 0; k < 9; k++) { b.add('line', box(0.14, 0.02, 5.5, -60 + k * 2.8, 0.07, -21)); b.add('line', box(0.14, 0.02, 5.5, -60 + k * 2.8, 0.07, -4)); b.add('line', box(0.14, 0.02, 5.5, -60 + k * 2.8, 0.07, 7)); }
  for (let x = -32; x <= 41; x += 3) b.add('curb', box(0.05, 0.015, 21, x, 0.1, 4.5));
  for (let z = -7; z <= 13; z += 3) b.add('curb', box(74, 0.015, 0.05, 5, 0.1, z));

  /* ---------------- operations hall (x -32..10, z -28..-6) ---------------- */
  b.add('white', rbox(42, 12, 17, -11, 0, -19.5, 0.25));                      // solid hall (rear)
  b.add('white', box(14, 12, 5.2, 3, 0, -8.6));                                // block behind brand wall
  b.add('concrete', box(42.4, 0.8, 22.4, -11, 12, -17));                       // roof parapet
  for (let z = -27.4; z < -6; z += 1.1) b.add('concrete', box(0.16, 11.8, 0.14, -32.07, 0.1, z));
  // red brand wall (front right) + giant wordmark
  b.add('red', rbox(13.6, 12.4, 0.8, 3.4, 0, -5.8, 0.1));
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(11.6, 2.5), new THREE.MeshStandardMaterial({ map: wordmark('#ffffff'), transparent: true, roughness: 0.5 }));
  sign.position.set(3.4, 8.6, -5.38); root.add(sign);
  const tag = new THREE.Mesh(new THREE.PlaneGeometry(9, 0.9), new THREE.MeshStandardMaterial({ transparent: true, roughness: 0.6, map: textTex(1024, 100, (g, w, h) => { g.fillStyle = '#fff'; g.textBaseline = 'middle'; g.font = `400 ${h * 0.55}px Jost, Arial`; spacedText(g, 'DEEP TECH BEYOND AI', w / 2, h / 2, h * 0.32); }) }));
  tag.position.set(3.4, 6.7, -5.38); root.add(tag);
  // skylights + solar array on hall roof
  for (let z = -25; z <= -9; z += 4) b.add('glass', rbox(11, 0.5, 1.6, 3, 12.8, z, 0.1));
  const solarN = 40;
  const solar = new THREE.InstancedMesh(new THREE.BoxGeometry(2.6, 0.08, 1.6), mat('glass'), solarN);
  const sf = new THREE.InstancedMesh(new THREE.BoxGeometry(0.08, 0.7, 0.08), mat('steel'), solarN);
  const o = new THREE.Object3D();
  for (let k = 0; k < solarN; k++) {
    const x = -0 + (k % 8) * 3 - 2.6 - 0, z = -25 + Math.floor(k / 8) * 3.6;
    o.position.set(x + 0.5, 13.15, z); o.rotation.set(-0.45, 0, 0); o.scale.set(1, 1, 1); o.updateMatrix(); solar.setMatrixAt(k, o.matrix);
    o.position.set(x + 0.5, 12.55, z + 0.5); o.rotation.set(0, 0, 0); o.updateMatrix(); sf.setMatrixAt(k, o.matrix);
  }
  // keep panels on the hall roof (x -6..10 ⇢ clamp)
  for (let k = 0; k < solarN; k++) { solar.getMatrixAt(k, o.matrix); o.matrix.decompose(o.position, o.quaternion, o.scale); o.position.x -= 30; o.matrix.compose(o.position, o.quaternion, o.scale); solar.setMatrixAt(k, o.matrix); sf.getMatrixAt(k, o.matrix); o.matrix.decompose(o.position, o.quaternion, o.scale); o.position.x -= 30; o.matrix.compose(o.position, o.quaternion, o.scale); sf.setMatrixAt(k, o.matrix); }
  [solar, sf].forEach((m) => { m.castShadow = true; m.receiveShadow = true; root.add(m); });
  // the skylights sit east, panels west — move skylights east
  // (skylights already at x -20; nudge for variety)

  /* ---------------- HQ tower (x 12..30, z -26..-8) ---------------- */
  const TX = 21, TZ = -17, TW = 18, FH = 3.6, FLOORS = 8, BASE = 5.2, TOP = BASE + FH * FLOORS;
  b.add('glass', box(TW - 1.2, BASE, TW - 1.2, TX, 0, TZ));                        // glass lobby
  for (const [cx, cz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) b.add('white', rbox(1.3, BASE, 1.3, TX + cx * (TW / 2 - 0.65), 0, TZ + cz * (TW / 2 - 0.65), 0.1));
  for (let f = 0; f <= FLOORS; f++) b.add('white', rbox(TW + 0.3, 0.9, TW + 0.3, TX, BASE + f * FH - 0.45, TZ, 0.12)); // floor slabs
  const faces = [ // [axis, fixed, normalSign]
    ['z', TZ + TW / 2, 1], ['z', TZ - TW / 2, -1], ['x', TX - TW / 2, -1], ['x', TX + TW / 2, 1],
  ];
  for (let f = 0; f < FLOORS; f++) {
    const y = BASE + f * FH + 0.45, h = FH - 0.9;
    for (const [axis, fixed, sgn] of faces) {
      const bays = 8, bw = TW / bays;
      for (let k = 0; k < bays; k++) {
        const a = -TW / 2 + bw * (k + 0.5);
        const lit = R() < 0.6;
        const px = axis === 'z' ? TX + a : fixed - sgn * 0.12;
        const pz = axis === 'z' ? fixed - sgn * 0.12 : TZ + a;
        const w = axis === 'z' ? bw - 0.16 : 0.1, d = axis === 'z' ? 0.1 : bw - 0.16;
        b.add(lit ? 'warm' : 'glass', box(w, h, d, px, y, pz));
        const mx = axis === 'z' ? TX + a - bw / 2 : fixed, mz = axis === 'z' ? fixed : TZ + a - bw / 2;
        b.add('white', box(axis === 'z' ? 0.16 : 0.3, h, axis === 'z' ? 0.3 : 0.16, mx, y, mz));
      }
    }
  }
  // red vertical fin + red crown with wordmark
  b.add('red', rbox(2.4, TOP + 2, 2.4, TX + TW / 2 - 0.4, 0, TZ + TW / 2 - 0.4, 0.15));
  b.add('red', rbox(TW + 0.6, 3.2, TW + 0.6, TX, TOP, TZ, 0.15));
  for (const [x, z, ry] of [[TX - 1.4, TZ + TW / 2 + 0.32, 0], [TX - TW / 2 - 0.32, TZ, -Math.PI / 2]]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(12, 2.6), new THREE.MeshStandardMaterial({ map: wordmark('#ffffff'), transparent: true, roughness: 0.5 }));
    m.position.set(x, TOP + 1.6, z); m.rotation.y = ry; root.add(m);
  }
  // rising sun from the logo on the roof, with katakana
  const sunGeo = new THREE.CylinderGeometry(5.2, 5.2, 0.7, 48, 1, false, -Math.PI / 2, Math.PI); sunGeo.rotateX(-Math.PI / 2);
  const sun = new THREE.Mesh(sunGeo, mat('red')); sun.position.set(TX - 2, TOP + 3.2, TZ + 3); sun.castShadow = true; root.add(sun);
  const kata = new THREE.Mesh(new THREE.PlaneGeometry(6.4, 1.6), new THREE.MeshBasicMaterial({ transparent: true, map: textTex(800, 200, (g, w, h) => { g.fillStyle = '#fff'; g.textBaseline = 'middle'; g.font = `500 ${h * 0.6}px "Noto Sans JP", "Yu Gothic", sans-serif`; spacedText(g, 'カイロクス', w / 2, h / 2, h * 0.08); }) }));
  kata.position.set(TX - 2, TOP + 5.4, TZ + 3.4); root.add(kata);
  b.add('dark', box(TW - 6, 0.08, 1.2, TX, TOP + 3.2, TZ + 3)); // sun base line
  // rooftop plant: HVAC units with spinning fans, dish, mast
  const fans = [];
  for (let k = 0; k < 3; k++) {
    const x = TX - 5 + k * 5, z = TZ - 4.5;
    b.add('concrete', rbox(3.6, 1.6, 3.6, x, TOP + 3.2, z, 0.15));
    b.add('dark', cyl(1.3, 1.3, 0.1, x, TOP + 4.8, z, 20));
    const fan = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.06, 0.35), mat('steel'));
    const fan2 = fan.clone(); fan2.rotation.y = Math.PI / 2; fan.add(fan2);
    fan.position.set(x, TOP + 4.95, z); root.add(fan); fans.push(fan);
  }
  const dishG = new THREE.Group(); dishG.position.set(TX + 5, TOP + 3.2, TZ - 5); root.add(dishG);
  b.add('steel', cyl(0.25, 0.35, 2.4, TX + 5, TOP + 3.2, TZ - 5, 10));
  const dish = new THREE.Mesh(new THREE.SphereGeometry(1.9, 24, 10, 0, Math.PI * 2, 0, Math.PI / 2.6), mat('white', { side: THREE.DoubleSide }));
  dish.rotation.x = -Math.PI / 2.4; dish.position.y = 2.8; dish.castShadow = true; dishG.add(dish);
  b.add('steel', box(0.3, 9, 0.3, TX + 7, TOP + 3.2, TZ + 6));
  const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.35, 12, 8), new THREE.MeshStandardMaterial({ color: PAL.red, emissive: PAL.red, emissiveIntensity: 3 }));
  beacon.position.set(TX + 7, TOP + 12.4, TZ + 6); root.add(beacon);
  for (let x = TX - 8.6; x <= TX + 8.6; x += 1.2) b.add('steel', box(0.06, 1, 0.06, x, TOP + 3.2, TZ - 8.6));

  // red entrance portal (like a branded gateway)
  b.add('red', rbox(7, 5.6, 4.2, TX - 2, 0, TZ + TW / 2 + 1.6, 0.18));
  b.add('glass', box(4.6, 3.6, 0.12, TX - 2, 0.1, TZ + TW / 2 + 3.72));
  b.add('warm', box(4.2, 0.12, 0.6, TX - 2, 3.9, TZ + TW / 2 + 3.4));

  /* ---------------- plaza: copper logo sculpture, planters, benches, flags ---------------- */
  const arcPts = [];
  for (let k = 0; k <= 40; k++) { const u = k / 40; arcPts.push(new THREE.Vector3(-5.5 + 11 * u, 7.5 * Math.sin(Math.PI * Math.pow(u, 0.85)) * (1 - 0.25 * u), (u - 0.5) * 1.5)); }
  const arcCurve = new THREE.CatmullRomCurve3(arcPts);
  const arc = new THREE.Mesh(new THREE.TubeGeometry(arcCurve, 80, 0.55, 12, false), mat('copper'));
  arc.position.set(28, 0, 5); arc.rotation.y = 0.5; arc.castShadow = true; root.add(arc);
  const kGroup = new THREE.Group(); kGroup.position.set(28, 0, 5); kGroup.rotation.y = 0.5; root.add(kGroup);
  const k1 = new THREE.Mesh(xf(new THREE.BoxGeometry(1.0, 9, 0.8), 0, 0, 0, 0, 0, 0.55), mat('dark')); k1.position.set(-1.4, 4, -0.6); k1.castShadow = true; kGroup.add(k1);
  const k2 = new THREE.Mesh(xf(new THREE.BoxGeometry(5.5, 0.7, 0.8), 0, 0, 0), mat('dark')); k2.position.set(-4.2, 7.8, -0.6); k2.castShadow = true; kGroup.add(k2);
  b.add('concrete', cyl(6.4, 6.6, 0.4, 28, 0, 5, 40));
  const forest = new Forest();
  for (const [x, z] of [[9, -7], [9, 10], [41, -6.5], [40, 11], [17, 12], [33, -7]]) { b.add('concrete', rbox(3.4, 0.8, 3.4, x, 0, z, 0.2)); forest.add(x, z, 0.95); }
  for (const [x, z, ry] of [[38, 6, 0.6], [22, 11, Math.PI / 2]]) { b.add('brown', rbox(2.6, 0.12, 0.7, x, 0.55, z, 0.04, ry)); b.add('dark', box(0.1, 0.55, 0.6, x, 0, z, ry)); }
  const flags = [makeFlag(PAL.red, root, 12, 13.6), makeFlag(PAL.white, root, 14.5, 13.6), makeFlag(PAL.red, root, 17, 13.6)];

  /* ---------------- fence, lamps, street furniture ---------------- */
  for (let x = -62; x < 44; x += 2.5) {
    if ((x > -16 && x < -6) || (x > 9 && x < 41)) continue;
    b.add('steel', box(0.1, 2, 0.1, x, 0, 15)); b.add('grey', box(2.5, 1.6, 0.04, x + 1.25, 0.2, 15));
  }
  for (let x = -60; x <= 60; x += 15) { b.add('steel', box(0.15, 6, 0.15, x, 0, 18)); b.add('steel', box(0.15, 0.15, 1.6, x, 6, 18.7)); b.add('warm', box(0.5, 0.12, 0.7, x, 5.88, 19.3)); }
  for (let x = -100; x <= 100; x += 25) { b.add('steel', box(0.15, 6, 0.15, x + 12, 0, 30)); }

  /* ---------------- surroundings: other buildings, trees, mounds ---------------- */
  const blocks = [[-80, -30, 22, 9, 26], [-95, 55, 30, 8, 18], [-30, 60, 26, 12, 18], [30, 62, 34, 7, 20], [85, 58, 22, 14, 22], [90, -30, 26, 10, 30], [-20, -70, 50, 14, 20], [45, -70, 30, 10, 24]];
  blocks.forEach(([x, z, w, h, d], i) => {
    b.add(i % 3 === 1 ? 'concrete' : 'white', rbox(w, h, d, x, 0, z, 0.3));
    b.add(i % 2 ? 'red' : 'concrete', box(w + 0.2, 0.6, d + 0.2, x, h, z));
    for (let f = 1.5; f < h - 1; f += 3) b.add('#a9b0b4', box(w - 2, 1.1, d + 0.1, x, f, z));
  });
  const trees = [];
  for (let k = 0; k < 220; k++) {
    const x = -140 + R() * 280, z = -110 + R() * 200;
    const inSite = x > -66 && x < 46 && z > -34 && z < 34;
    const onRoad = z > 14 && z < 34;
    const inBlock = blocks.some(([bx, bz, w, , d]) => Math.abs(x - bx) < w / 2 + 3 && Math.abs(z - bz) < d / 2 + 3);
    if (inSite || onRoad || inBlock) continue;
    trees.push([x, z]);
  }
  trees.forEach(([x, z]) => forest.add(x, z, 0.9 + R() * 0.7, R() < 0.18 ? 1 : 0));
  for (let x = -60; x < 44; x += 7) if (!(x > -16 && x < 44)) forest.add(x + R() * 2, 12.5, 0.8 + R() * 0.3);
  for (let z = -30; z < 10; z += 6) forest.add(50 + R() * 16, z, 1 + R() * 0.4, R() < 0.3 ? 1 : 0);
  for (let x = -26; x < 6; x += 6) forest.add(x, -36 - R() * 4, 1.1);
  // low-poly mounds on the horizon
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * Math.PI * 2, d = 230 + R() * 60;
    b.add('grass', xf(new THREE.IcosahedronGeometry(40 + R() * 30, 1), Math.cos(a) * d, -14, Math.sin(a) * d - 20, 0, R() * 3, 0, 1.5, 0.5, 1.2));
  }
  forest.build(root);
  b.build(root);

  /* ---------------- vehicles ---------------- */
  // parked cars
  const carCols = ['white', 'grey', 'red', 'white', 'dark', 'white', 'beige', 'grey'];
  for (let k = 0; k < 8; k++) { if (k === 3) continue; const c = makeCar(carCols[k]); c.position.set(-58.6 + k * 2.8, 0, -21); root.add(c); }
  for (let k = 0; k < 8; k++) { if (k % 3 === 2) continue; const c = makeCar(carCols[(k + 3) % 8]); c.position.set(-58.6 + k * 2.8, 0, -4); c.rotation.y = Math.PI; root.add(c); }
  for (let k = 0; k < 6; k++) { const c = makeCar(carCols[(k + 5) % 8]); c.position.set(-58.6 + k * 2.8, 0, 7); root.add(c); }

  const lab = buildLab(root, { TX, TZ, TOP, quality, crowd: null });
  anims.push(...lab.anims); hotspots.push(...lab.hotspots);
  // road traffic (cars + a passing truck), both directions
  const traffic = [];
  for (let k = 0; k < 9; k++) {
    const east = k % 2 === 0;
    const v = makeCar(['white', 'red', 'grey', 'dark', 'white', 'beige'][k % 6]);
    root.add(v); traffic.push({ v, east, off: k * 47, speed: 11 + (k % 3) * 2.5 });
  }
  anims.push((t) => {
    for (const c of traffic) {
      const span = 380, x = ((c.off + t * c.speed) % span) - span / 2;
      c.v.position.set(c.east ? x : -x, 0, c.east ? 21.5 : 26.5);
      c.v.rotation.y = c.east ? Math.PI / 2 : -Math.PI / 2;
    }
  });

  /* ---------------- people ---------------- */
  const crowd = new Crowd(root, quality === 'low' ? 30 : 56);
  const shirts = [PAL.white, PAL.red, PAL.dark, '#6b5a4e', PAL.beige, '#2f4858'];
  const pick = () => ({ shirt: shirts[Math.floor(R() * shirts.length)], pants: R() < 0.5 ? '#2c2826' : '#4a4540', skin: ['#c99b7a', '#8d5f45', '#e0b593', '#6e4a35'][Math.floor(R() * 4)] });
  // plaza loops around the sculpture
  for (let k = 0; k < 9; k++) { const r = 8.2 + (k % 3) * 0.9; const pts = []; for (let a = 0; a < 12; a++) pts.push([28 + Math.cos((a / 12) * 6.283) * r, 5 + Math.sin((a / 12) * 6.283) * r * 0.75]); crowd.add(loopPath(k % 2 ? pts : pts.reverse(), 1.1 + R() * 0.3), pick()); }
  // entrance traffic
  for (let k = 0; k < 6; k++) crowd.add(pingPath(19 + R() * 3, -2.5, 14 + R() * 20, 13 + R() * 1.5, 1.3, 1 + R() * 3), pick());
  // sidewalk walkers
  for (let k = 0; k < 10; k++) { const e = k % 2 === 0; crowd.add(pingPath(e ? -70 : 60, 16 + (e ? 0.4 : 1.4), e ? 60 : -70, 16 + (e ? 0.4 : 1.4), 1.2 + R() * 0.3, 0), pick()); }
  // dock workers + visitors standing
  [[-25.6, -3.2, 0.4], [-25, -2.4, 3], [-11, -3, -0.5], [-5, -2, 2.5], [24, 9, 1.2], [25, 9.5, 4], [33, 1.2, 0.3], [-46, -12, 1], [-45.2, -11.5, 3.6]].forEach(([x, z, h]) => crowd.add(standPath(x, z, h), { ...pick(), shirt: R() < 0.5 ? PAL.red : pick().shirt }));
  // parking → office
  for (let k = 0; k < 4; k++) crowd.add(pingPath(-46, -18 + k * 6, -8 + k * 3, -3, 1.25, 4), pick());
  crowd.finalize();
  anims.push((t) => crowd.update(t));

  /* ---------------- small loops ---------------- */
  anims.push((t) => {
    fans.forEach((f, i) => { f.rotation.y = t * (5 + i); });
    dishG.rotation.y = Math.sin(t * 0.25) * 0.9;
    beacon.visible = (t * 1.2) % 1 < 0.55;
    flags.forEach((f) => f(t));
  });

  /* ---------------- hotspots ---------------- */
  hotspots.push(
    { pos: new THREE.Vector3(TX, TOP + 9, TZ), title: 'One central intelligence', text: 'Kairox HQ — one AI core that runs all six worlds, from Tokyo and Chennai.' },
    { pos: new THREE.Vector3(-18, 10.5, -5), title: 'Kairox AI Lab', text: 'Where our models, agents and computer-vision systems are trained, tested and deployed.' },
    { pos: new THREE.Vector3(28, 9.5, 5), title: 'Built in Japan', text: 'Seven years of Japanese discipline behind every system we ship.' },
  );

  return { root, anims, hotspots };
}
