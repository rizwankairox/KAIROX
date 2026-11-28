"""
Kairox film v2 — Blender bridge from the HQ hero loop into the Kling factory interior.

  frames   1–360  LOOP 0  HQ campus (unchanged, same procedural scene as kairox_hq.py)
  frames 361–460  BRIDGE  camera flies to the NEW Kairox Smart Factory, roof lifts off,
                          front + left walls drop — the camera lands on the exact framing of the
                          Kling factory loop (kling/kf_b.png), which the web film cross-dissolves into.

The factory shell, sign, docks, racks, conveyor, crane and lift are laid out from a camera solve of
the Kling frame (camera + hall measured in hall-local metres; local origin = far inner corner).

    blender -b -P kairox_film2.py -- --still out.png --frame 450 [--w 960 --h 540 --samples 16]
"""
import bpy, bmesh, math, os, sys, runpy, random
from mathutils import Vector, Matrix, Quaternion

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = r'C:\Users\USER1\Downloads\kairox-web\blender'
FNS = runpy.run_path(os.path.join(HERE, 'kairox_film.py'), run_name='film_lib')
HQ = FNS['NS']
L0, B0 = 360, 100
FILM = L0 + B0
HQ['FILM_FRAMES'] = FILM
for k in ('office_tower', 'roof_kit', 'build', 'setup_render', 'mat', 'cube', 'cyl', 'ico', 'text', 'tree', 'car', 'link', 'mesh_obj', 'coll'):
    globals()[k] = HQ[k]
fm, empty, par = FNS['fm'], FNS['empty'], FNS['par']

# ---------------------------------------------------------------- camera solve of the Kling frame
O = Vector((420.0, 50.0, 0.5))                 # hall-local origin in world space (floor sits on a 0.5 m plinth)
CAM_C = Vector((-135.63633424, -173.18092423, 51.95676873))
CAM_ROWS = [[0.799988936, -0.598375094, -0.044327754], [-0.178855894, -0.167294489, -0.969547896], [0.572737524, 0.78355587, -0.240856653]]   # camera axes in world (rows: right, down, fwd)
CAM_F_PX = 8126.018823263681
T_W, H_W = 1.2, 11.0                            # wall thickness, wall height
LB, SC, LS = 33.97, 12.72, 41.59                # hall depth (to front wall), front-wall stub length, slab half-width
SIGN = (-22.4, -14.98, 6.13, 9.23)              # x1, x2, z1, z2 on the back wall
DOCKS = (-35.67, -29.47)
RF = random.Random(11)

def L(x, y, z=0.0): return O + Vector((x, y, z))

def key(ob, path, f, idx=None):
    if idx is None: ob.keyframe_insert(path, frame=f)
    else: ob.keyframe_insert(path, index=idx, frame=f)

# ---------------------------------------------------------------- factory v3 (matches the Kling interior)
def build_factory3(cam_rows):
    M = fm()
    M['wallk'] = mat('kwall', (0.80, 0.79, 0.78), rough=0.6)
    M['floork'] = mat('kfloor', (0.86, 0.85, 0.84), rough=0.35, coat=0.25)
    M['slabk'] = mat('kslab', (0.90, 0.89, 0.88), rough=0.5)
    M['upr'] = mat('kupr', (0.30, 0.31, 0.33), rough=0.4, metal=0.7)
    M['beam'] = mat('kbeam', (0.85, 0.36, 0.06), rough=0.45)
    M['kraft'] = mat('fkraft', (0.72, 0.52, 0.32), rough=0.75)
    M['kraft2'] = mat('fkraft2', (0.80, 0.62, 0.42), rough=0.75)
    M['bin'] = mat('kbin', (0.66, 0.67, 0.69), rough=0.35, metal=0.6)
    M['roller'] = mat('froller', (0.62, 0.63, 0.65), rough=0.3, metal=0.9)
    M['cap'] = mat('kcap', (0.93, 0.93, 0.92), rough=0.5)
    M['pallet'] = mat('fpallet', (0.62, 0.45, 0.28), rough=0.8)
    M['sawtop'] = mat('fsawtop', (0.80, 0.79, 0.77), rough=0.8)
    M['sawglass'] = mat('sawglass', (0.05, 0.06, 0.07), rough=0.05, coat=1.0)
    t, H = T_W, H_W
    xL = -LS + 2.0                                  # inner face of the left wall
    yF = -LB                                        # inner face of the front wall
    cut = []                                        # walls that drop during the bridge
    # slab + floor
    cube('k_slab', (LS + t + 0.6, LB + 2 * t + 1.2, 0.5), L((-LS + t) / 2, (yF - t + t) / 2, -0.5), M['slabk'], bevel=0.12)
    cube('k_floor', (-xL, LB, 0.02), L(xL / 2, yF / 2, 0.0), M['floork'], bevel=0)
    # back wall A (sign + docks) and right wall B — stay
    cube('k_wA', (-xL + 2 * t, t, H), L(xL / 2 + 0.0, t / 2, 0), M['wallk'], bevel=0.05)
    cube('k_wA_cap', (-xL + 2 * t + 0.2, t + 0.2, 0.35), L(xL / 2, t / 2, H), M['cap'], bevel=0.04)
    cube('k_wB', (t, LB + 2 * t, H), L(t / 2, yF / 2, 0), M['wallk'], bevel=0.05)
    cube('k_wB_cap', (t + 0.2, LB + 2 * t + 0.2, 0.35), L(t / 2, yF / 2, H), M['cap'], bevel=0.04)
    # front wall C: the stub (x > -SC) stays, the rest drops
    cube('k_wC_stub', (SC + t, t, H), L((-SC + t) / 2, yF - t / 2, 0), M['wallk'], bevel=0.05)
    cube('k_wC_stubcap', (SC + t + 0.2, t + 0.2, 0.35), L((-SC + t) / 2, yF - t / 2, H), M['cap'], bevel=0.04)
    wcl = -SC - (xL - t)
    for nm, size, loc in (('k_wC', (wcl, t, H), L((-SC + xL - t) / 2, yF - t / 2, 0)),
                          ('k_wC_cap', (wcl, t + 0.2, 0.35), L((-SC + xL - t) / 2, yF - t / 2, H)),
                          ('k_wL', (t, LB + 2 * t, H), L(xL - t / 2, yF / 2, 0)),
                          ('k_wL_cap', (t + 0.2, LB + 2 * t + 0.2, 0.35), L(xL - t / 2, yF / 2, H))):
        cut.append(cube(nm, size, loc, M['wallk'] if 'cap' not in nm else M['cap'], bevel=0.05))
    # exterior branding on the dropping front wall (seen during the approach)
    red_ext = cube('k_extred', (14, 0.3, 4.2), L(-27, yF - t - 0.15, 6.0), M['red'], bevel=0.05); cut.append(red_ext)
    tx = text('k_extlogo', 'KAIROX', 2.6, L(-27, yF - t - 0.35, 8.4), (math.radians(90), 0, 0), mat('white', rough=0.35), extrude=0.06); cut.append(tx)
    tx2 = text('k_extlogo2', 'SMART FACTORY', 0.9, L(-27, yF - t - 0.35, 6.7), (math.radians(90), 0, 0), mat('white', rough=0.35), extrude=0.03); cut.append(tx2)
    for k in range(3):   # exterior loading doors on the front wall
        cut.append(cube(f'k_extdoor{k}', (4.0, 0.25, 5.0), L(-36 + k * 5.2, yF - t - 0.12, 0), mat('fdock', (0.7, 0.71, 0.72), rough=0.4, metal=0.4), bevel=0.04))
    band = cube('k_extband', (wcl, 0.3, 1.0), L((-SC + xL - t) / 2, yF - t - 0.15, H - 1.2), M['red'], bevel=0.04); cut.append(band)
    # sign on the back wall
    x1, x2, z1, z2 = SIGN
    cube('k_sign', (x2 - x1, 0.25, z2 - z1), L((x1 + x2) / 2, -0.12, z1), M['red'], bevel=0.06)
    text('k_signt', 'KAIROX', 1.55, L((x1 + x2) / 2, -0.3, z1 + (z2 - z1) * 0.62), (math.radians(90), 0, 0), mat('white', rough=0.35), extrude=0.04)
    text('k_signt2', 'SMART FACTORY', 0.55, L((x1 + x2) / 2, -0.3, z1 + (z2 - z1) * 0.25), (math.radians(90), 0, 0), mat('white', rough=0.35), extrude=0.02)
    # dock doors (inner back wall)
    for k, xd in enumerate((DOCKS[0] + 1.6, DOCKS[0] + 4.7)):
        cube(f'k_dockf{k}', (3.4, 0.4, 5.0), L(xd, -0.2, 0), mat('kdockf', (0.88, 0.88, 0.87), rough=0.5), bevel=0.06)
        cube(f'k_dock{k}', (2.7, 0.45, 4.3), L(xd, -0.25, 0), mat('kdockd', (0.08, 0.08, 0.09), rough=0.5), bevel=0.02)
        cube(f'k_dockleveler{k}', (2.6, 1.6, 0.5), L(xd, -1.0, 0), M['dsteel'], bevel=0.03)
    # ---------- pallet racking, rows run front-to-back (parallel to the right wall)
    row_x = [-21.6, -18.2, -14.8, -11.4]
    levels = [0.02, 1.7, 3.4, 5.1]
    items = [M['kraft'], M['kraft'], M['kraft2'], M['kraft2'], M['bin']]
    for ri, rx in enumerate(row_x):
        ya, yb = -1.8, -21.0 - 1.9 * ri
        nb = int((ya - yb) / 2.4)
        for b in range(nb + 1):
            yy = ya - b * 2.4
            for side in (-0.6, 0.6):
                cube(f'k_up{ri}_{b}{side}', (0.14, 0.14, 6.6), L(rx + side, yy, 0), M['upr'], bevel=0.01)
        for z in levels[1:] + [6.5]:
            for side in (-0.6, 0.6):
                cube(f'k_bm{ri}_{z}{side}', (0.1, ya - yb + 0.2, 0.22), L(rx + side, (ya + yb) / 2, z - 0.2), M['beam'], bevel=0.01)
        for yy in (ya, yb):   # X-bracing on row ends
            for k in range(3):
                for sgn in (-1, 1):
                    cube(f'k_x{ri}{yy}{k}{sgn}', (1.3, 0.06, 0.07), L(rx, yy, 1.1 + k * 2.1), M['upr'], rot=(0, math.radians(sgn * 55), 0), bevel=0, base=False)
        for b in range(nb):
            yy = ya - 1.2 - b * 2.4
            for li, z in enumerate(levels):
                if RF.random() < 0.06: continue
                n_ = RF.choice([2, 2, 3])
                for j in range(n_):
                    w_, d_, h_ = RF.uniform(0.9, 1.15), RF.uniform(0.55, 2.1 / n_), RF.uniform(0.7, 1.35)
                    cube(f'k_it{ri}{b}{li}{j}', (w_, d_, h_), L(rx + RF.uniform(-0.08, 0.08), yy - 1.05 + (j + 0.5) * 2.1 / n_, z + 0.03), RF.choice(items), bevel=0.04)
    # ---------- production line along the left side: U-shaped roller conveyor
    for k, (xa, ya, xb, yb) in enumerate(((-37.2, -2.5, -37.2, -30.0), (-32.6, -6.0, -32.6, -30.0), (-37.2, -30.0, -32.6, -30.0))):
        cx_, cy_ = (xa + xb) / 2, (ya + yb) / 2
        sx, sy = (abs(xb - xa) + 1.4, 1.4) if abs(yb - ya) < 1e-3 else (1.4, abs(yb - ya) + 1.4)
        cube(f'k_cv{k}', (sx, sy, 0.22), L(cx_, cy_, 0.95), M['roller'], bevel=0.03)
        cube(f'k_cvs{k}', (sx + 0.2, sy + 0.2, 0.2), L(cx_, cy_, 0.75), M['dsteel'], bevel=0.02)
        n = max(2, int(max(sx, sy) / 2.5))
        for j in range(n + 1):
            px = xa + (xb - xa) * j / n; py = ya + (yb - ya) * j / n
            cube(f'k_cvl{k}{j}', (0.15, 0.15, 0.75), L(px, py, 0), M['dsteel'], bevel=0.01)
    for j in range(9):   # boxes on the line
        yy = -5 - j * 2.9
        cube(f'k_lbox{j}', (0.9, 0.9, 0.7), L(-32.6 if j % 2 else -37.2, yy, 1.17), M['kraft2'], bevel=0.04)
    for k, yy in enumerate((-11.5, -15.0)):   # red machines on the back lane
        cube(f'k_mach{k}', (2.2, 2.6, 2.0), L(-37.2, yy, 0.6), M['red'], bevel=0.18)
        cube(f'k_machd{k}', (0.05, 1.4, 0.9), L(-36.08, yy, 1.4), M['dark'], bevel=0)
    for k, (rx, ry) in enumerate(((-34.9, -9.4), (-34.9, -15.8), (-30.8, -11.0), (-30.8, -16.2))):   # robot arms
        base = cyl(f'k_rb{k}', 0.5, 0.6, L(rx, ry, 0), M['red'], seg=20)
        cyl(f'k_rbw{k}', 0.42, 0.5, L(rx, ry, 0.6), M['white'], seg=20)
        up = cube(f'k_rup{k}', (0.36, 0.36, 1.9), L(rx, ry, 1.0), M['white'], rot=(math.radians(-18), 0, math.radians(30 + 50 * k)), bevel=0.14)
        ico(f'k_rj{k}', 0.32, L(rx + 0.25, ry - 0.2, 2.8), M['red'], sub=2)
        cube(f'k_rfo{k}', (0.3, 1.6, 0.3), L(rx + 0.6, ry - 0.7, 2.6), M['white'], rot=(math.radians(-30), 0, math.radians(30 + 50 * k)), bevel=0.1, base=False)
    gx, gy = -32.6, -22.6                      # AI vision scanner arch
    for side in (-1, 1): cube(f'k_scp{side}', (0.5, 0.5, 3.0), L(gx + side * 1.1, gy, 0), M['red'], bevel=0.08)
    cube('k_sct', (2.8, 0.7, 0.6), L(gx, gy, 3.0), M['red'], bevel=0.12)
    for gx_ in range(2):   # pallets + boxes near the docks
        for gy_ in range(2):
            pp = L(-27.5 + gx_ * 2.2, -1.6 - gy_ * 2.2, 0)
            cube(f'k_spal{gx_}{gy_}', (1.9, 1.9, 0.25), pp, M['pallet'], bevel=0.03)
            for s_ in range(RF.randint(1, 3)):
                cube(f'k_sbox{gx_}{gy_}{s_}', (1.7, 1.7, 0.75), pp + Vector((0, 0, 0.25 + s_ * 0.77)), RF.choice([M['kraft'], M['kraft2']]), bevel=0.04)
    for k in range(4):
        cube(f'k_pstack{k}', (1.9, 1.9, 0.25), L(-30.5, -1.4, k * 0.26), M['pallet'], bevel=0.03)
    # ---------- red overhead crane (girders run front-to-back like the Kling frame)
    for ry in (-0.7, -21.6):
        cube(f'k_rail{ry}', (30.0, 0.35, 0.4), L(-16.0, ry, 10.1), M['steel'], bevel=0.03)
    for dx in (-0.9, 0.9):
        cube(f'k_gird{dx}', (0.55, 21.6, 0.75), L(-8.1 + dx, -11.15, 10.5), M['red'], bevel=0.06)
    for ry in (-0.9, -21.4):
        cube(f'k_truck{ry}', (3.0, 0.9, 0.7), L(-8.1, ry, 10.5), M['red'], bevel=0.08)
    for dy in (-0.5, 0.5):
        cube(f'k_tbeam{dy}', (9.0, 0.4, 0.5), L(-8.0, -19.6 + dy, 11.25), M['red'], bevel=0.05)
    cube('k_trolley', (1.4, 1.8, 0.7), L(-9.4, -19.6, 10.6), M['red'], bevel=0.08)
    cube('k_cable', (0.05, 0.05, 1.8), L(-9.4, -19.6, 8.8), M['dark'], bevel=0)
    cube('k_hook', (0.3, 0.3, 0.45), L(-9.4, -19.6, 8.4), M['dsteel'], bevel=0.05)
    # ---------- red freight lift tower near the front-right
    ex, ey = -9.9, -30.4
    for dx in (-1.2, 1.2):
        for dy in (-1.2, 1.2):
            cube(f'k_ep{dx}{dy}', (0.3, 0.3, 13.0), L(ex + dx, ey + dy, 0), M['red'], bevel=0.04)
    for z in (4.4, 8.8, 13.0):
        for dx, dy, sx, sy in ((0, -1.2, 2.7, 0.3), (0, 1.2, 2.7, 0.3), (-1.2, 0, 0.3, 2.7), (1.2, 0, 0.3, 2.7)):
            cube(f'k_eb{z}{dx}{dy}', (sx, sy, 0.3), L(ex + dx, ey + dy, z - 0.3), M['red'], bevel=0.03)
    cube('k_ecar', (2.0, 2.0, 2.3), L(ex, ey, 0.2), M['alu'], bevel=0.08)
    cube('k_eglass', (2.1, 0.06, 4.0), L(ex, ey - 1.15, 0.2), M['glass'], bevel=0)
    # ---------- red forklifts
    for k, (fx, fy, rz) in enumerate(((-20.0, -9.5, 0.0), (-15.0, -28.6, math.radians(200)))):
        root = empty(f'k_fork{k}', L(fx, fy, 0), cname='Factory'); root.rotation_euler = (0, 0, rz)
        par(cube(f'k_fkb{k}', (1.1, 1.7, 0.9), (0, 0, 0.25), M['red'], bevel=0.12, cname='Factory'), root)
        par(cube(f'k_fkc{k}', (1.0, 0.7, 0.8), (0, -0.3, 1.15), M['dark'], bevel=0.08, cname='Factory'), root)
        par(cube(f'k_fkm{k}', (0.9, 0.15, 2.6), (0, 0.9, 0.15), M['dsteel'], bevel=0.02, cname='Factory'), root)
        par(cube(f'k_fkf{k}', (0.8, 1.0, 0.06), (0, 1.5, 0.25), M['alu'], bevel=0.01, cname='Factory'), root)
    # ---------- roof (flat slab + sawtooth skylights) — lifts off in the bridge
    roof = empty('k_roof', L(0, 0, 0), cname='Factory')
    rs = cube('k_roofslab', (-xL + 2 * t + 0.4, LB + 2 * t + 0.4, 0.5), L(xL / 2, yF / 2, H), M['wallk'], bevel=0.05); par(rs, roof)
    rs.location = rs.location - O
    def saw(nm, xa, ya, w, d, h):
        bm = bmesh.new()
        v = [bm.verts.new(q) for q in [(0, 0, 0), (0, w, 0), (0, 0, h)]]
        f_ = bm.faces.new(v); ext = bmesh.ops.extrude_face_region(bm, geom=[f_])
        bmesh.ops.translate(bm, vec=(d, 0, 0), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj(nm, bm, [M['sawtop'], M['sawglass']], cname='Factory', bevel=0.03)
        for pp in o.data.polygons:
            if pp.normal.y < -0.5: pp.material_index = 1
        o.location = (xa, ya, H + 0.5)
        return o
    nsaw = 8
    for k in range(nsaw):
        o = saw(f'k_saw{k}', 0, 0, -(LB - 2) / nsaw + 0.25, -xL - 2.0, 2.4)
        o.location = Vector((xL + 1.0, yF + 1.0 + (k + 1) * (LB - 2) / nsaw, H + 0.5))   # roof-local
        par(o, roof)
    rb_ = cube('k_roofband', (-xL + 2 * t + 0.6, 0.3, 0.9), L(xL / 2, yF - t - 0.3, H - 0.4), M['red'], bevel=0.04)
    par(rb_, roof); rb_.location = rb_.location - O
    for k in range(6):    # rooftop units
        u_ = cube(f'k_ru{k}', (2.2, 1.6, 1.1), L(-34 + k * 5.5, -5.0, H + 0.5), M['alu'], bevel=0.12); par(u_, roof); u_.location = u_.location - O
    return roof, cut

# ---------------------------------------------------------------- trees + extra campus along the flight
KLING_TREES = [(0.0, 65.3, 0.8), (6.2, 73.1, 0.6), (1.4, 58.1, 0.9), (9.2, 65.9, 0.75), (12.7, 59.0, 0.8), (17.7, 60.9, 0.8),
               (40.7, 34.9, 0.8), (45.5, 34.7, 0.7), (43.0, 28.1, 0.85), (47.1, 29.3, 0.75), (43.4, 20.2, 0.85),
               (-49.4, -20.8, 0.95), (-51.0, -29.8, 0.8), (-37.1, -44.5, 0.9), (-29.1, -50.5, 0.95), (-22.5, -49.2, 1.0)]

def scatter_route(sc, cam0, camb):
    VIEWS = []
    for fr, cam in ((L0, cam0), (FILM, camb)):
        sc.frame_set(fr)
        VIEWS.append((cam.matrix_world.inverted(), cam.data.lens, cam.data.shift_x, cam.data.shift_y))
    ar = 1920 / 1080
    def inside(v, co, pad):
        mi, lens, shx, shy = v
        p = mi @ Vector(co)
        if p.z >= -0.1: return False
        k = lens / 36.0
        x = (p.x / -p.z) * k + 0.5 - shx
        y = (p.y / -p.z) * k * ar + 0.5 - shy * ar
        return -pad < x < 1 + pad and -pad < y < 1 + pad
    def hidden_in(co_list, pad=0.04, final_too=True):
        vs = VIEWS if final_too else VIEWS[:1]
        return not any(inside(v, c, pad) for v in vs for c in co_list)
    tp = []
    for k in range(5):
        c = bpy.data.collections.new(f'KTreeTpl{k}')
        tree(f'ktpl{k}', 0, 0, 1.0, cname='Trees')
        for ob in [o for o in bpy.data.objects if o.name.startswith(f'ktpl{k}_')]:
            for uc in list(ob.users_collection): uc.objects.unlink(ob)
            c.objects.link(ob)
        tp.append(c)
    def put_tree(wx, wy, s_):
        e = bpy.data.objects.new('ktree', None); e.instance_type = 'COLLECTION'; e.instance_collection = RF.choice(tp)
        e.location = (wx, wy, 0.0); e.scale = (s_, s_, s_); e.rotation_euler = (0, 0, RF.uniform(0, 6)); link(e, 'KTrees')
    n_fixed = 0
    for x, y, s_ in KLING_TREES:            # trees exactly where the Kling frame has them
        w = L(x, y, -O.z)
        if hidden_in([w, w + Vector((0, 0, 5))], pad=0.0, final_too=False): put_tree(w.x, w.y, s_); n_fixed += 1
    # extra Kairox buildings + solar field along the route (never visible in the hero or final frame)
    nb = 0; placed = []
    for k, (bx, by, bw, bd, fl) in enumerate(((300, -70, 26, 22, 7), (345, -95, 22, 20, 9), (250, -105, 30, 22, 6), (470, -70, 24, 22, 8), (520, 20, 26, 24, 10))):
        corners = [Vector((bx + sx * bw / 2, by + sy * bd / 2, z)) for sx in (-1, 1) for sy in (-1, 1) for z in (0, fl * 3.4 + 8)]
        if hidden_in(corners, pad=0.02):
            hh = office_tower(f'k_city{k}', bx, by, bw, bd, floors=fl, red_fin=(k % 2 == 0), frame='white' if k % 2 else 'dark')
            roof_kit(f'k_cityr{k}', bx, by, hh, bw, bd); nb += 1; placed.append((bx, by, bw, bd))
    for i in range(6):
        for j in range(10):
            px, py = 255 + j * 4.2, -45 - i * 3.2
            if hidden_in([Vector((px, py, 0)), Vector((px, py, 1.5))], pad=0.02):
                cube(f'k_pv{i}_{j}', (3.6, 2.2, 0.08), (px, py, 1.0), mat('pv', (0.03, 0.05, 0.09), rough=0.2, metal=0.4), rot=(math.radians(-22), 0, 0), bevel=0, cname='Extra')
                cube(f'k_pvl{i}_{j}', (0.12, 0.12, 1.0), (px, py, 0), mat('dark'), bevel=0, cname='Extra')
    # dense low-poly woods along the flight
    nt = 0
    hall_lo, hall_hi = L(-46, -40), L(6, 6)
    for _ in range(4200):
        wx, wy = RF.uniform(140, 520), RF.uniform(-140, 170)
        if hall_lo.x < wx < hall_hi.x and hall_lo.y < wy < hall_hi.y: continue
        if -32 < wy < -14: continue
        if any(abs(bx_ - wx) < bw_ / 2 + 3 and abs(by_ - wy) < bd_ / 2 + 3 for bx_, by_, bw_, bd_ in placed): continue
        if 245 < wx < 300 and -66 < wy < -38: continue
        s_ = RF.uniform(0.8, 1.5)
        if hidden_in([Vector((wx, wy, 0)), Vector((wx, wy, 5 * s_))], pad=0.03):
            put_tree(wx, wy, s_); nt += 1
    print('scatter: kling trees', n_fixed, 'buildings', nb, 'trees', nt)
    return n_fixed, nb, nt

# ---------------------------------------------------------------- camera helpers
def look_quat(loc, target, roll=0.0):
    f = (target - loc).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    r = r * math.cos(roll) + f.cross(r) * math.sin(roll)
    u = r.cross(f)
    m = Matrix((r, u, -f)).transposed()
    return m.to_quaternion()

def build_film2():
    sc = build()                                   # HQ (hero loop), keyed 1..FILM
    cam0 = sc.camera
    o = bpy.data.objects
    for nm in ('ground', 'road_main', 'sidewalk'):
        ob = o[nm]; ob.scale.x = 2.2; ob.location.x = 180
    for k in range(60, 140):
        cube(f'dash{k}', (3, 0.22, 0.02), (k * 7.5, -26, 0.05), mat('line', (0.95, 0.95, 0.95), rough=0.6), bevel=0, cname='Marks')
    roof, cut = build_factory3(None)
    # roof + cutaway walls: closed until the bridge, opened at its end
    ease = lambda x: x * x * (3 - 2 * x)
    for w_ in cut: w_['z0'] = w_.location.z
    R0, R1 = L0 + 72, L0 + 96
    for f in [1, R0] + list(range(R0 + 2, R1, 2)) + [R1, FILM]:
        tt = 0 if f <= R0 else (1 if f >= R1 else ease((f - R0) / (R1 - R0)))
        roof.location = (O.x - 8 * tt, O.y + 10 * tt, O.z + 70 * tt * tt); roof.rotation_euler = (math.radians(-10) * tt, math.radians(6) * tt, 0)
        roof.hide_render = tt > 0.97
        key(roof, 'location', f); key(roof, 'rotation_euler', f); key(roof, 'hide_render', f)
        for w_ in cut:
            w_.location.z = w_['z0'] - 12.5 * ease(min(1, tt * 1.15)); w_.hide_render = tt > 0.97
            key(w_, 'location', f, 2); key(w_, 'hide_render', f)
    # camera end = solved Kling camera
    rows = [Vector(r) for r in CAM_ROWS]
    right, down, fwd = rows
    c1 = O + CAM_C
    t1 = c1 + fwd * 199.11
    hr = fwd.cross(Vector((0, 0, 1))).normalized()
    roll1 = math.atan2(hr.cross(right).dot(fwd), hr.dot(right))
    lens1 = CAM_F_PX * 36.0 / 1920.0
    # camera start = hero camera
    sc.frame_set(L0)
    c0 = cam0.matrix_world.translation.copy()
    t0 = bpy.data.objects['Focus'].matrix_world.translation.copy()
    cd = cam0.data.copy(); cd.name = 'cam_bridge2'; cd.dof.focus_object = None; cd.dof.use_dof = True
    camb = bpy.data.objects.new('CamBridge2', cd); link(camb, 'Cameras'); camb.rotation_mode = 'QUATERNION'
    l0, fs0, sx0 = cam0.data.lens, cam0.data.dof.aperture_fstop, cam0.data.shift_x
    d0 = (t0 - c0).length
    MOVE = 64
    for f in range(L0, FILM + 1):
        tt = min(1.0, max(0.0, (f - L0) / MOVE))
        e = tt * tt * tt * (tt * (tt * 6 - 15) + 10)
        lift = math.sin(math.pi * e)
        loc = c0.lerp(c1, e) + Vector((0, -10, 18)) * lift
        tgt = t0.lerp(t1, e) + Vector((0, 0, 4)) * lift
        camb.location = loc
        camb.rotation_quaternion = look_quat(loc, tgt, roll1 * e)
        cd.lens = math.exp(math.log(l0) + (math.log(lens1) - math.log(l0)) * e)
        cd.shift_x = sx0 * (1 - e); cd.shift_y = 0.0
        cd.dof.focus_distance = d0 + ((t1 - c1).length - d0) * e
        cd.dof.aperture_fstop = math.exp(math.log(fs0) + (math.log(0.3) - math.log(fs0)) * e)
        key(camb, 'location', f); key(camb, 'rotation_quaternion', f)
        for p in ('lens', 'shift_x', 'shift_y'): cd.keyframe_insert(p, frame=f)
        cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
    scatter_route(sc, cam0, camb)
    for fr, cam, nm in ((1, cam0, 'LOOP_HQ'), (L0 + 1, camb, 'BRIDGE_FACTORY')):
        m = sc.timeline_markers.new(nm, frame=fr); m.camera = cam
    sc.frame_start, sc.frame_end = 1, FILM
    sc.camera = cam0
    return sc

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    sc = build_film2()
    setup_render(sc, int(arg('--w', 1920)), int(arg('--h', 1080)), int(arg('--samples', 96)))
    if '--still' in argv:
        fr = int(arg('--frame', FILM)); sc.frame_set(fr)
        cams = {m.frame: m.camera for m in sc.timeline_markers}
        sc.camera = cams[max(k for k in cams if k <= fr)]
        sc.render.filepath = arg('--still'); bpy.ops.render.render(write_still=True)
    if '--save' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
