"""
Kairox film — one continuous timeline, Emons-style:

  frames   1–360  LOOP 0  HQ campus            (camera locked)
  frames 361–420  BRIDGE  fly HQ → factory, roof lifts off, front walls cut away
  frames 421–780  LOOP 1  automated smart factory (camera locked)

All object motion is periodic over 360 frames, so each loop's last frame == its first, and the bridge
ends exactly on the first frame of loop 1. Cameras switch with timeline markers.

    blender -b -P kairox_film.py -- --save kairox_film.blend
    blender -b -P kairox_film.py -- --still out.png --frame 500 [--w 960 --h 540 --samples 16]
"""
import bpy, bmesh, math, os, sys, runpy, random
from mathutils import Vector, Matrix

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = '/home/claude/kairox-web/blender'
NS = runpy.run_path(os.path.join(HERE, 'kairox_hq.py'), run_name='kairox_build')
L0, B0 = 360, 90                                  # loop length, bridge length
SECTIONS = [(1, L0), (L0 + 1, L0 + B0), (L0 + B0 + 1, L0 + B0 + L0)]
FILM = SECTIONS[-1][1]
NS['FILM_FRAMES'] = FILM
globals().update({k: v for k, v in NS.items() if not k.startswith('__')})
T = LOOP_FRAMES
RF = random.Random(5)
FX = 360.0                                         # factory world origin x

def P(x, y, z=0.0): return Vector((FX + x, y, z))
def key(ob, path, f, idx=None):
    if idx is None: ob.keyframe_insert(path, frame=f)
    else: ob.keyframe_insert(path, index=idx, frame=f)
def empty(name, loc=(0, 0, 0), parent=None, cname='Factory'):
    e = bpy.data.objects.new(name, None); link(e, cname); e.location = loc
    if parent: e.parent = parent
    return e
def par(o, p): o.parent = p; return o

# ------------------------------------------------------------------ materials
def fm():
    return dict(
        floor=mat('ffloor', (0.80, 0.79, 0.77), rough=0.35, coat=0.3),
        wall=mat('white', rough=0.5),
        red=mat('red', rough=0.22, coat=1.0),
        steel=mat('fsteel', (0.55, 0.56, 0.58), rough=0.3, metal=0.85),
        dsteel=mat('fdsteel', (0.18, 0.18, 0.2), rough=0.35, metal=0.7),
        dark=mat('dark'),
        white=mat('fwhite', (0.9, 0.9, 0.88), rough=0.3, coat=0.5),
        alu=mat('falu', (0.75, 0.76, 0.78), rough=0.25, metal=1.0),
        glass=mat('fglass', (0.6, 0.75, 0.8), rough=0.02, alpha=0.18),
        screen=mat('fscreen', (0.9, 0.1, 0.12), emit=(1, 0.1, 0.12), emit_strength=3.0),
        screenw=mat('fscreenw', (1, 1, 1), emit=(0.85, 0.92, 1.0), emit_strength=2.5),
        yellow=mat('fyellow', (0.85, 0.62, 0.1), rough=0.5),
        lamp=mat('flamp', (1, 1, 1), emit=(1, 0.96, 0.9), emit_strength=6.0),
        copper=mat('copper', (0.8, 0.36, 0.13), rough=0.25, metal=1.0),
        part=mat('fpart', (0.62, 0.63, 0.66), rough=0.3, metal=0.9),
        crate=mat('fcrate', (0.25, 0.27, 0.3), rough=0.5),
        box=mat('fbox', (0.92, 0.9, 0.86), rough=0.6),
    )

# ------------------------------------------------------------------ the factory
def build_factory():
    M = fm()
    HW, HD, HH = 96.0, 56.0, 12.0                  # hall inner size
    cx, cy = 18.0, 34.0                            # hall centre (local)
    x0, x1, y0, y1 = cx - HW / 2, cx + HW / 2, cy - HD / 2, cy + HD / 2
    # floor + markings
    cube('f_floor', (HW + 2, HD + 2, 0.3), P(cx, cy, 0), M['floor'], bevel=0.05)
    for y in (y0 + 14, y0 + 30):
        cube(f'f_walk{y}', (HW - 4, 0.3, 0.02), P(cx, y, 0.3), M['yellow'], bevel=0)
    for x in range(int(x0) + 6, int(x1) - 4, 12):
        cube(f'f_mark{x}', (0.25, HD - 6, 0.02), P(x, cy, 0.3), mat('fline', (0.9, 0.9, 0.9)), bevel=0)
    # walls: back + right full height; front + left are "cutaway" walls that drop during the bridge
    cube('f_wallB', (HW + 2, 1.2, HH), P(cx, y1 + 0.6, 0.3), M['wall'], bevel=0.08)
    cube('f_wallR', (1.2, HD + 2, HH), P(x1 + 0.6, cy, 0.3), M['wall'], bevel=0.08)
    cube('f_bandB', (HW + 2.4, 1.6, 1.4), P(cx, y1 + 0.6, HH), M['red'], bevel=0.06)
    cube('f_bandR', (1.6, HD + 2.4, 1.4), P(x1 + 0.6, cy, HH), M['red'], bevel=0.06)
    text('f_logoB', 'KAIROX', 4.0, P(cx + 22, y1 - 0.08, HH - 3.6), (math.radians(90), 0, 0), M['red'], extrude=0.1)
    text('f_logoB2', 'KAIROX  SMART FACTORY', 1.3, P(cx - 18, y1 - 0.08, HH - 2.6), (math.radians(90), 0, 0), M['dark'], extrude=0.03)
    cut = []
    for nm, size, loc in (('f_wallF', (HW + 2, 1.2, HH), P(cx, y0 - 0.6, 0.3)), ('f_wallL', (1.2, HD + 2, HH), P(x0 - 0.6, cy, 0.3))):
        w_ = cube(nm, size, loc, M['wall'], bevel=0.08); cut.append(w_)
    for nm, size, loc in (('f_bandF', (HW + 2.4, 1.6, 1.4), P(cx, y0 - 0.6, HH)), ('f_bandL', (1.6, HD + 2.4, 1.4), P(x0 - 0.6, cy, HH))):
        b_ = cube(nm, size, loc, M['red'], bevel=0.06); cut.append(b_)
    # low red cutaway lips (what stays after the cut, like Emons)
    cube('f_lipF', (HW + 2, 1.3, 2.2), P(cx, y0 - 0.6, 0.3), M['red'], bevel=0.08)
    cube('f_lipL', (1.3, HD + 2, 2.2), P(x0 - 0.6, cy, 0.3), M['red'], bevel=0.08)
    # sawtooth roof on an empty, lifts away during the bridge
    roof = empty('f_roof', P(0, 0, 0))
    for k in range(10):
        xa = x0 + 1 + k * (HW - 2) / 10
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in [(0, 0, 0), ((HW - 2) / 10, 0, 0), ((HW - 2) / 10, 0, 4.2)]]
        f_ = bm.faces.new(v); ext = bmesh.ops.extrude_face_region(bm, geom=[f_])
        bmesh.ops.translate(bm, vec=(0, HD + 1, 0), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj(f'f_saw{k}', bm, [M['wall'], mat('sawglass', (0.05, 0.06, 0.07), rough=0.05, coat=1.0)], cname='Factory', bevel=0.05)
        for pp in o.data.polygons:
            if pp.normal.x > 0.5: pp.material_index = 1
        o.location = (FX + xa, y0 - 0.5, HH + 1.4); par(o, roof)
    rs = cube('f_roofslab', (HW + 2.4, HD + 2.4, 0.5), P(cx, cy, HH + 1.2), M['wall'], bevel=0.05); par(rs, roof)

    # ---------- automated storage: 3 tall rack rows in the back half + robotic stacker shuttles in the aisles
    rx0, rx1 = x0 + 26, x1 - 6
    rows = [cy + 3, cy + 12, cy + 21]
    bin_mats = [M['crate'], M['crate'], mat('fbinc', (0.62, 0.3, 0.12), rough=0.35, metal=0.6), mat('fbinr', (0.55, 0.02, 0.04), rough=0.3, coat=0.6), M['alu']]
    for ri, ry_ in enumerate(rows):
        for x in range(int(rx0), int(rx1) + 1, 4):
            for yy in (ry_ - 1.6, ry_ + 1.6):
                cube(f'f_up{ri}{x}{yy}', (0.28, 0.28, 11.2), P(x, yy, 0.3), M['steel'], bevel=0.02)
        for z in (0.35, 3.0, 5.7, 8.4, 11.2):
            for yy in (ry_ - 1.6, ry_ + 1.6):
                cube(f'f_beam{ri}{z}{yy}', (rx1 - rx0, 0.22, 0.28), P((rx0 + rx1) / 2, yy, z), M['red'] if z > 11 else M['steel'], bevel=0.02)
        for x in range(int(rx0) + 2, int(rx1), 4):
            for zi, z in enumerate((0.65, 3.3, 6.0, 8.7)):
                if RF.random() < 0.88:
                    cube(f'f_bin{ri}{x}{zi}', (3.3, 2.8, 2.0), P(x, ry_, z), RF.choice(bin_mats), bevel=0.14)
                    cube(f'f_binl{ri}{x}{zi}', (1.2, 0.05, 0.5), P(x, ry_ - 1.42, z + 0.9), M['white'], bevel=0)
    stackers = []
    for si, ay in enumerate((cy + 7.5, cy + 16.5)):
        cube(f'f_stk_rail{si}', (rx1 - rx0 + 4, 0.5, 0.2), P((rx0 + rx1) / 2, ay, 0.3), M['dsteel'], bevel=0.02)
        cube(f'f_stk_top{si}', (rx1 - rx0 + 4, 0.4, 0.3), P((rx0 + rx1) / 2, ay, 11.6), M['dsteel'], bevel=0.02)
        stk_ = empty(f'f_stacker{si}', P(rx0, ay, 0.3))
        par(cube(f'f_stk_mast{si}', (1.0, 1.0, 11.4), (0, 0, 0), M['red'], bevel=0.08, cname='Factory'), stk_)
        par(cube(f'f_stk_base{si}', (3.2, 1.6, 0.8), (0, 0, 0), M['dark'], bevel=0.1, cname='Factory'), stk_)
        car__ = empty(f'f_stk_car{si}', (0, 0, 2), stk_)
        par(cube(f'f_stk_fork{si}', (3.0, 2.2, 0.35), (0, 0, 0), M['alu'], bevel=0.05, cname='Factory'), car__)
        par(cube(f'f_stk_bin{si}', (2.8, 2.2, 1.8), (0, 0, 0.4), bin_mats[2 + si], bevel=0.12, cname='Factory'), car__)
        stackers.append((stk_, car__, si))
    rx0_amr, ry = rx0, rows[0]
    # ---------- production line: conveyor loop with stations
    line_y = y0 + 14; lx0, lx1 = x0 + 6, x1 - 8
    path = [Vector((lx0, line_y)), Vector((lx1, line_y)), Vector((lx1, line_y + 9)), Vector((lx0, line_y + 9))]
    segs = [(path[k], path[(k + 1) % len(path)]) for k in range(len(path))]
    seglen = [(b - a).length for a, b in segs]; tot = sum(seglen)
    for k, (a, b) in enumerate(segs):
        mid = (a + b) / 2; L = (b - a).length; horiz = abs(b.y - a.y) < 1e-3
        cube(f'f_belt{k}', ((L + 2.2) if horiz else 2.2, 2.2 if horiz else (L + 2.2), 0.45), P(mid.x, mid.y, 1.25), M['dark'], bevel=0.05)
        cube(f'f_bframe{k}', ((L + 2.4) if horiz else 2.4, 2.4 if horiz else (L + 2.4), 0.35), P(mid.x, mid.y, 0.95), M['alu'], bevel=0.04)
        n = max(2, int(L / 4))
        for j in range(n + 1):
            pp = a.lerp(b, j / n)
            cube(f'f_bleg{k}{j}', (0.25, 0.25, 0.95), P(pp.x, pp.y, 0.3), M['steel'], bevel=0.02)
    def along(t):
        d = (t % 1.0) * tot
        for (a, b), L in zip(segs, seglen):
            if d <= L:
                return a.lerp(b, d / L), math.atan2(-(b.x - a.x), b.y - a.y)
            d -= L
        return path[0], 0
    # products: raw metal block → assembled module (red cap + screen) after the robot cell, boxed at packing
    NPROD = 18
    prods = []
    for k in range(NPROD):
        root = empty(f'f_prod{k}', cname='FactoryAnim')
        raw = par(cube(f'f_raw{k}', (1.5, 1.5, 0.9), (0, 0, 0), M['part'], bevel=0.12, cname='FactoryAnim', base=False), root)
        done = empty(f'f_done{k}', parent=root, cname='FactoryAnim')
        par(cube(f'f_dbody{k}', (1.5, 1.5, 0.9), (0, 0, 0), M['white'], bevel=0.18, cname='FactoryAnim', base=False), done)
        par(cube(f'f_dcap{k}', (1.2, 1.2, 0.25), (0, 0, 0.55), M['red'], bevel=0.08, cname='FactoryAnim', base=False), done)
        par(cube(f'f_dscr{k}', (0.8, 0.05, 0.4), (0, -0.76, 0.05), M['screenw'], bevel=0, cname='FactoryAnim', base=False), done)
        boxed = par(cube(f'f_boxed{k}', (1.8, 1.8, 1.4), (0, 0, 0.2), M['box'], bevel=0.08, cname='FactoryAnim', base=False), root)
        prods.append((root, raw, done, boxed, k))
    # stations along the first straight
    ST_ROBOT = lx0 + 34; ST_CNC = lx0 + 50; ST_SCAN = lx0 + 63; ST_PACK = lx1 - 8
    # robot cell: 4 six-axis arms with welding sparks
    arms = []
    for k, (ax, side) in enumerate(((ST_ROBOT - 3, -1), (ST_ROBOT - 3, 1), (ST_ROBOT + 4, -1), (ST_ROBOT + 4, 1))):
        bp = P(ax, line_y + side * 4.8, 0.3)
        cube(f'f_rplate{k}', (4, 4, 0.3), bp, M['dsteel'], bevel=0.05)
        base = empty(f'f_rbase{k}', bp + Vector((0, 0, 0.3)), cname='FactoryAnim')
        par(cyl(f'f_rb{k}', 1.0, 1.2, (0, 0, 0), M['red'], seg=24), base)
        sh = empty(f'f_rsh{k}', (0, 0, 1.2), base, 'FactoryAnim')
        par(cube(f'f_rup{k}', (0.8, 0.8, 3.4), (0, 0, 0), M['red'], bevel=0.25, cname='FactoryAnim'), sh)
        par(cyl(f'f_rj1{k}', 0.55, 1.0, (0, 0, -0.5), M['dsteel'], seg=16), sh).rotation_euler = (0, math.radians(90), 0)
        el = empty(f'f_rel{k}', (0, 0, 3.4), sh, 'FactoryAnim')
        par(cube(f'f_rfo{k}', (0.6, 3.2, 0.6), (0, 1.5, 0), M['white'], bevel=0.2, cname='FactoryAnim', base=False), el)
        wr = empty(f'f_rwr{k}', (0, 3.1, 0), el, 'FactoryAnim')
        par(cube(f'f_rtool{k}', (0.5, 0.5, 1.0), (0, 0, -0.6), M['dsteel'], bevel=0.1, cname='FactoryAnim', base=False), wr)
        spark = par(ico(f'f_spark{k}', 0.35, (0, 0, -1.25), mat('fspark', (1, 0.6, 0.2), emit=(1, 0.55, 0.15), emit_strength=40), sub=1, cname='FactoryAnim'), wr)
        base.scale = (1.45, 1.45, 1.45)
        arms.append((base, sh, el, wr, spark, side, k))
    # safety fence around the robot cell
    for k in range(9):
        for side in (-1, 1):
            cube(f'f_fence{k}{side}', (1.9, 0.08, 2.2), P(ST_ROBOT - 8 + k * 2, line_y + side * 8.2, 0.3), mat('fmesh', (0.85, 0.75, 0.2), rough=0.6, alpha=0.6), bevel=0)
    # CNC machines (two enclosures with glowing panels, door slides)
    cnc_doors = []
    for k, side in enumerate((-1, 1)):
        c = P(ST_CNC, line_y + side * 4.4, 0.3)
        cube(f'f_cnc{k}', (5.2, 3.4, 4.4), c, M['white'], bevel=0.3)
        cube(f'f_cncband{k}', (5.24, 3.44, 0.5), c + Vector((0, 0, 3.4)), M['red'], bevel=0.05)
        cube(f'f_cncscr{k}', (1.0, 0.05, 0.7), c + Vector((-1.8, -side * 1.72, 2.4)), M['screen'], bevel=0)
        d_ = cube(f'f_cncdoor{k}', (2.4, 0.08, 2.0), c + Vector((0.6, -side * 1.74, 1.0)), M['glass'], bevel=0.02, cname='FactoryAnim')
        cnc_doors.append((d_, c, side, k))
    # AI vision scanner gate (red laser sheet + flash)
    gx = P(ST_SCAN, line_y, 0)
    for side in (-1, 1): cube(f'f_scanp{side}', (0.7, 0.7, 4.6), gx + Vector((0, side * 1.9, 0.3)), M['red'], bevel=0.1)
    cube('f_scant', (1.4, 4.6, 0.8), gx + Vector((0, 0, 4.6)), M['red'], bevel=0.1)
    text('f_scantext', 'AI VISION', 0.45, gx + Vector((0, -2.32, 4.85)), (math.radians(90), 0, 0), mat('white'), extrude=0.01)
    lasm = mat('flaser', (1, 0.05, 0.08), emit=(1, 0.05, 0.08), emit_strength=8, alpha=0.35)
    laser = cube('f_laser', (0.06, 3.0, 2.6), gx + Vector((0, 0, 1.7)), lasm, bevel=0, cname='FactoryAnim')
    # packing station: box erector + palletizer arm + pallet stacks
    pk = P(ST_PACK, line_y - 4.6, 0.3)
    cube('f_pack', (6, 3, 3.6), pk, M['white'], bevel=0.25); cube('f_packband', (6.04, 3.04, 0.5), pk + Vector((0, 0, 2.8)), M['red'], bevel=0.05)
    for j in range(3):
        cube(f'f_pal{j}', (3.2, 3.2, 0.4), P(ST_PACK - 4 + j * 4.5, line_y - 9.5, 0.3), mat('fpallet', (0.55, 0.38, 0.22), rough=0.8), bevel=0.05)
        for s in range(2 + j):
            cube(f'f_palbox{j}{s}', (2.8, 2.8, 1.3), P(ST_PACK - 4 + j * 4.5, line_y - 9.5, 0.7 + s * 1.35), M['box'], bevel=0.08)
            cube(f'f_paltape{j}{s}', (2.82, 0.4, 1.32), P(ST_PACK - 4 + j * 4.5, line_y - 9.5, 0.7 + s * 1.35), M['red'], bevel=0)

    # ---------- autonomous mobile robots (AMRs) shuttling between line and racks
    amrs = []
    amr_paths = [
        [Vector((x0 + 22, cy - 1)), Vector((x1 - 8, cy - 1)), Vector((x1 - 8, cy - 3.5)), Vector((x0 + 22, cy - 3.5))],
        [Vector((x0 + 6, y0 + 5)), Vector((x1 - 8, y0 + 5)), Vector((x1 - 8, y0 + 8)), Vector((x0 + 6, y0 + 8))],
        [Vector((x0 + 24, cy + 25)), Vector((x1 - 8, cy + 25)), Vector((x1 - 8, cy + 7.5)), Vector((x0 + 24, cy + 7.5))],
    ]
    for k, pts in enumerate(amr_paths):
        root = empty(f'f_amr{k}', cname='FactoryAnim')
        par(cube(f'f_amrb{k}', (2.2, 3.0, 0.7), (0, 0, 0.35), M['white'], bevel=0.25, cname='FactoryAnim', base=False), root)
        par(cube(f'f_amrs{k}', (2.24, 3.04, 0.12), (0, 0, 0.55), mat('famrled', (1, 0.1, 0.12), emit=(1, 0.1, 0.12), emit_strength=6), bevel=0.05, cname='FactoryAnim', base=False), root)
        par(cube(f'f_amrload{k}', (1.9, 1.9, 1.3), (0, 0, 1.4), M['box'] if k != 1 else M['crate'], bevel=0.1, cname='FactoryAnim', base=False), root)
        segs_a = [(pts[j], pts[(j + 1) % len(pts)]) for j in range(len(pts)) if (pts[(j + 1) % len(pts)] - pts[j]).length > 0.01]
        amrs.append((root, segs_a, k))

    # ---------- control room (glass mezzanine) with live screens
    cr = P(x0 + 11, y1 - 9, 0.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cube(f'f_crcol{sx}{sy}', (0.5, 0.5, 4.5), cr + Vector((sx * 6.5, sy * 5, 0)), M['dsteel'], bevel=0.04)
    cube('f_crfloor', (14, 11, 0.5), cr + Vector((0, 0, 4.5)), M['wall'], bevel=0.08)
    cube('f_crglass', (14, 11, 4.2), cr + Vector((0, 0, 5.0)), M['glass'], bevel=0.06)
    cube('f_crroof', (14.4, 11.4, 0.5), cr + Vector((0, 0, 9.2)), M['red'], bevel=0.08)
    scr_mats = []
    for j in range(4):
        sm_ = mat(f'fcr{j}', (0.9, 0.1, 0.12), emit=(1, 0.12 + j * 0.1, 0.14), emit_strength=3.0)
        cube(f'f_crscr{j}', (2.6, 0.1, 1.6), cr + Vector((-4.5 + j * 3, 4.6, 6.2)), sm_, bevel=0)
        cube(f'f_crdesk{j}', (2.8, 1.4, 0.9), cr + Vector((-4.5 + j * 3, 2.6, 5.0)), M['white'], bevel=0.1)
        scr_mats.append(sm_)
    text('f_crname', 'KAIROX OS', 0.8, cr + Vector((0, -5.72, 9.45)), (math.radians(90), 0, 0), mat('white'), extrude=0.02)

    # ---------- outside: forecourt, silos, chimney, trees, KAIROX entrance
    cube('f_apron', (HW + 30, 18, 0.12), P(cx, y0 - 10, 0), mat('paving'), bevel=0.05)
    for k in range(3):
        sp = P(x1 + 12, y1 - 8 - k * 8, 0)
        cyl(f'f_silo{k}', 3.2, 18, sp, M['wall'], seg=32); cyl(f'f_silob{k}', 3.25, 1.4, sp + Vector((0, 0, 13)), M['red'], seg=32)
        cyl(f'f_siloc{k}', 3.2, 2.2, sp + Vector((0, 0, 18)), mat('concrete'), seg=32, r2=0.6)
    cyl('f_chim', 1.5, 34, P(x1 + 12, cy - 18, 0), M['wall'], seg=20, r2=1.1); cyl('f_chimb', 1.4, 2, P(x1 + 12, cy - 18, 27), M['red'], seg=20)
    tp = []
    for k in range(5):
        c = bpy.data.collections.new(f'FTreeTpl{k}')
        tree(f'ftpl{k}', 0, 0, 1.0, cname='Trees')
        for ob in [o for o in bpy.data.objects if o.name.startswith(f'ftpl{k}_')]:
            for uc in list(ob.users_collection): uc.objects.unlink(ob)
            c.objects.link(ob)
        tp.append(c)
    for _ in range(420):
        x, y = RF.uniform(-160, 190), RF.uniform(-12, 140)
        if -24 < y < 0: continue
        if x0 - 6 < x < x1 + 20 and y0 - 22 < y < y1 + 6: continue
        e = bpy.data.objects.new('ftree', None); e.instance_type = 'COLLECTION'; e.instance_collection = RF.choice(tp)
        e.location = P(x, y); s_ = RF.uniform(0.8, 1.5); e.scale = (s_, s_, s_); e.rotation_euler = (0, 0, RF.uniform(0, 6)); link(e, 'FTrees')
    for k, (bx, by, bw, bd, fl) in enumerate(((-82, 40, 28, 30, 9), (-60, 100, 34, 26, 7), (40, 104, 40, 24, 10), (120, 96, 28, 26, 8))):
        hh = office_tower(f'f_city{k}', FX + bx, by, bw, bd, floors=fl, red_fin=(k % 2 == 0), frame='white' if k % 2 else 'dark')
        roof_kit(f'f_cityr{k}', FX + bx, by, hh, bw, bd)

    hall = dict(cx=cx, cy=cy, HW=HW, HD=HD, HH=HH, x0=x0, x1=x1, y0=y0, y1=y1)

    # ------------------------------------------------------------------ animation (periodic over T)
    ease = lambda x: x * x * (3 - 2 * x)
    def step(f, u, a):
        # products
        for root, raw, done, boxed, k in prods:
            t = (k / NPROD + u * 1.0) % 1.0
            p, h = along(t)
            root.location = P(p.x, p.y, 2.0); root.rotation_euler = (0, 0, h); key(root, 'location', f); key(root, 'rotation_euler', f)
            d_ = t * tot
            if d_ < ST_ROBOT - lx0: stage = 0
            elif d_ < ST_PACK - lx0: stage = 1
            elif d_ < seglen[0] + seglen[1] + seglen[2] * 0.35: stage = 2
            else: stage = 0                                     # return leg carries fresh raw parts
            raw.hide_render = stage != 0; done.hide_render = stage != 1; boxed.hide_render = stage != 2
            for ob in (raw, boxed): key(ob, 'hide_render', f)
            for ch in done.children: ch.hide_render = stage != 1; key(ch, 'hide_render', f)
        # robot arms: one weld cycle per passing product
        cyc = u * NPROD
        for base, sh, el, wr, spark, side, k in arms:
            ph = (cyc + k * 0.25) % 1.0
            dip = ease(min(1, ph / 0.35)) * (1 - ease(max(0, (ph - 0.65) / 0.35)))
            base.rotation_euler = (0, 0, (math.radians(90) if side < 0 else math.radians(-90)) + math.sin(a * 2 + k) * 0.35); key(base, 'rotation_euler', f)
            sh.rotation_euler = (math.radians(-20 - 25 * dip), 0, 0); key(sh, 'rotation_euler', f)
            el.rotation_euler = (math.radians(-35 - 30 * dip), 0, 0); key(el, 'rotation_euler', f)
            wr.rotation_euler = (math.radians(55 * dip), 0, math.sin(a * 6 + k) * 0.3); key(wr, 'rotation_euler', f)
            on = dip > 0.8 and ((f * 7 + k * 3) % 4) != 0
            spark.hide_render = not on; key(spark, 'hide_render', f)
            spark.scale = (1 + 0.6 * ((f * 13 + k) % 3),) * 3; key(spark, 'scale', f)
        # CNC doors slide open/closed
        for d_, c, side, k in cnc_doors:
            o_ = 0.5 + 0.5 * math.sin(a * 4 + k * math.pi)
            d_.location = c + Vector((0.6 - 2.2 * ease(o_), -side * 1.74, 1.0)); key(d_, 'location', f)
        # scanner laser sweep + flash
        laser.location = P(ST_SCAN, line_y + math.sin(a * NPROD) * 1.0, 1.7); key(laser, 'location', f)
        ls = lasm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        ls.default_value = 6 + 10 * max(0, math.sin(a * NPROD)); ls.keyframe_insert('default_value', frame=f)
        # stackers
        for stk_, car__, si in stackers:
            stk_.location = P(rx0 + 4 + (rx1 - rx0 - 8) * (0.5 - 0.5 * math.cos(a * 2 + si * 2.2)), stk_.location.y, 0.3); key(stk_, 'location', f)
            car__.location = (0, 0, 1.2 + 7.2 * (0.5 - 0.5 * math.cos(a * 4 + si))); key(car__, 'location', f)
        # AMRs
        for root, sg, k in amrs:
            L_ = [(b - a_).length for a_, b in sg]; tt = ((u * (1 + (k % 2)) + k * 0.33) % 1.0) * sum(L_)
            for (a_, b), Ls in zip(sg, L_):
                if tt <= Ls:
                    pp = a_.lerp(b, tt / Ls); hd = math.atan2(-(b.x - a_.x), b.y - a_.y); break
                tt -= Ls
            root.location = P(pp.x, pp.y, 0.3); root.rotation_euler = (0, 0, hd); key(root, 'location', f); key(root, 'rotation_euler', f)
        # control room screens pulse
        for j, sm_ in enumerate(scr_mats):
            e_ = sm_.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
            e_.default_value = 2.2 + 1.3 * math.sin(a * 3 + j * 1.3); e_.keyframe_insert('default_value', frame=f)
    return step, roof, cut, hall

# ------------------------------------------------------------------ the factory v2 (Emons composition)
def build_factory2():
    M = fm()
    M['upr'] = mat('fupr', (0.22, 0.23, 0.25), rough=0.45, metal=0.6)
    M['shelf'] = mat('fshelf', (0.86, 0.86, 0.85), rough=0.5)
    M['kraft'] = mat('fkraft', (0.72, 0.52, 0.32), rough=0.75)
    M['kraft2'] = mat('fkraft2', (0.80, 0.62, 0.42), rough=0.75)
    M['wbox'] = mat('fwbox', (0.93, 0.92, 0.9), rough=0.6)
    M['roller'] = mat('froller', (0.62, 0.63, 0.65), rough=0.3, metal=0.9)
    M['wall2'] = mat('fwall2', (0.86, 0.86, 0.85), rough=0.6)
    M['cap'] = mat('fcap', (0.35, 0.35, 0.37), rough=0.6)
    HW, HD, HH = 84.0, 60.0, 11.0
    cx, cy = 18.0, 36.0
    x0, x1, y0, y1 = cx - HW / 2, cx + HW / 2, cy - HD / 2, cy + HD / 2
    WT = 2.0
    cube('f_floor', (HW + 2 * WT, HD + 2 * WT, 0.3), P(cx, cy, 0), mat('ffloor2', (0.84, 0.84, 0.83), rough=0.4, coat=0.2), bevel=0.05)
    # ---------- walls (thick, parapet cap, red corner panels like Emons)
    def wall(nm, size, loc):
        w_ = cube(nm, size, loc, M['wall2'], bevel=0.06)
        c_ = cube(nm + '_cap', (size[0] + 0.2, size[1] + 0.2, 0.5), loc + Vector((0, 0, size[2])), M['cap'], bevel=0.05)
        return w_, c_
    wall('f_wB', (HW + 2 * WT, WT, HH), P(cx, y1 + WT / 2, 0.3))
    wall('f_wL', (WT, HD + 2 * WT, HH), P(x0 - WT / 2, cy, 0.3))
    cube('f_redB', (7, WT + 0.1, HH + 0.4), P(x1 - 2.5, y1 + WT / 2, 0.3), M['red'], bevel=0.08)
    cube('f_redL', (WT + 0.1, 7, HH + 0.4), P(x0 - WT / 2, y0 + 2.5, 0.3), M['red'], bevel=0.08)
    for k in range(5):   # dock doors on the inner back wall
        cube(f'f_dock{k}', (0.2, 4.6, 5.2), P(x0 + 0.08, y0 + 14 + k * 8.0, 0.3), mat('fdock', (0.7, 0.71, 0.72), rough=0.4, metal=0.4), bevel=0.04)
    text('f_logoB', 'KAIROX', 3.4, P(x0 + 16, y1 - 0.1, HH - 3.0), (math.radians(90), 0, 0), M['red'], extrude=0.08)
    text('f_logoB2', 'SMART FACTORY', 1.0, P(x0 + 16, y1 - 0.1, HH - 5.2), (math.radians(90), 0, 0), M['dark'], extrude=0.03)
    cut = []
    for nm, size, loc in (('f_wF', (HW + 2 * WT, WT, HH), P(cx, y0 - WT / 2, 0.3)), ('f_wR', (WT, HD + 2 * WT, HH), P(x1 + WT / 2, cy, 0.3))):
        w_, c_ = wall(nm, size, loc); cut += [w_, c_]
    cube('f_lipF', (HW + 2 * WT, WT, 1.6), P(cx, y0 - WT / 2, 0.3), M['wall2'], bevel=0.06)
    cube('f_lipR', (WT, HD + 2 * WT, 1.6), P(x1 + WT / 2, cy, 0.3), M['wall2'], bevel=0.06)
    cube('f_lipFred', (8, WT + 0.1, 1.7), P(x1 - 4, y0 - WT / 2, 0.3), M['red'], bevel=0.06)
    # ---------- main roof (lifts off in the bridge) + rear hall with a sawtooth roof that stays
    roof = empty('f_roof', P(0, 0, 0))
    rs = cube('f_roofslab', (HW + 2 * WT, HD + 2 * WT, 0.6), P(cx, cy, HH + 0.3), M['wall2'], bevel=0.05); par(rs, roof)
    def saw(nm, xa, ya, w, d, h, parent=None):
        bm = bmesh.new()
        v = [bm.verts.new(q) for q in [(0, 0, 0), (w, 0, 0), (0, 0, h)]]
        f_ = bm.faces.new(v); ext = bmesh.ops.extrude_face_region(bm, geom=[f_])
        bmesh.ops.translate(bm, vec=(0, d, 0), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj(nm, bm, [mat('fsawtop', (0.74, 0.73, 0.71), rough=0.8), mat('sawglass', (0.05, 0.06, 0.07), rough=0.05, coat=1.0)], cname='Factory', bevel=0.04)
        for pp in o.data.polygons:
            if pp.normal.x < -0.5: pp.material_index = 1
        o.location = (xa, ya, 0); o.location.z = parent if isinstance(parent, float) else 0
        return o
    for k in range(9):
        o = saw(f'f_saw{k}', FX + x0 + k * HW / 9, y0, HW / 9 - 0.3, HD - 1, 3.4)
        o.location.z = HH + 0.6; par(o, roof)
    RY0, RY1 = y1 + WT, y1 + WT + 26
    cube('f_rear', (HW + 2 * WT, RY1 - RY0, HH + 1), P(cx, (RY0 + RY1) / 2, 0), M['wall2'], bevel=0.08)
    for k in range(12):
        o = saw(f'f_rsaw{k}', FX + x0 - WT + k * (HW + 2 * WT) / 12, RY0 + 1, (HW + 2 * WT) / 12 - 0.4, RY1 - RY0 - 2, 3.6)
        o.location.z = HH + 1
    cube('f_rearband', (HW + 2 * WT + 0.2, 0.4, 1.0), P(cx, RY0 + 0.2, HH + 1), M['red'], bevel=0.04)

    # ---------- open pallet racking: rows run front-to-back (like Emons) with X-bracing on the row ends
    RYa, RYb = y0 + 18, y1 - 5
    row_x = [cx - 9 + k * 8.0 for k in range(7)]
    levels = [0.3, 2.9, 5.5, 8.1]
    items = [M['kraft'], M['kraft'], M['kraft2'], M['wbox'], M['wbox'], M['crate'], M['part']]
    for ri, rx in enumerate(row_x):
        nb = int((RYb - RYa) / 3.0)
        for b in range(nb + 1):
            yy = RYa + b * 3.0
            for side in (-1.6, 1.6):
                cube(f'f_up{ri}_{b}{side}', (0.2, 0.2, 10.6), P(rx + side, yy, 0.3), M['upr'], bevel=0.02)
        for z in levels[1:]:
            cube(f'f_sh{ri}_{z}', (3.5, RYb - RYa + 0.3, 0.14), P(rx, (RYa + RYb) / 2, z), M['shelf'], bevel=0.02)
            for side in (-1.6, 1.6):
                cube(f'f_bm{ri}_{z}{side}', (0.12, RYb - RYa + 0.3, 0.32), P(rx + side, (RYa + RYb) / 2, z - 0.25), mat('forange', (0.75, 0.35, 0.1), rough=0.5), bevel=0.02)
        for side in (-1.6, 1.6):
            cube(f'f_bmtop{ri}{side}', (0.12, RYb - RYa + 0.3, 0.32), P(rx + side, (RYa + RYb) / 2, 10.6), M['upr'], bevel=0.02)
        for yy in (RYa, RYb):     # X-bracing on both ends
            for k in range(4):
                z0 = 0.3 + k * 2.6
                for sgn in (-1, 1):
                    br = cube(f'f_x{ri}{yy}{k}{sgn}', (3.6, 0.08, 0.09), P(rx, yy, z0 + 1.3), M['upr'], rot=(0, math.radians(sgn * 42), 0), bevel=0, base=False)
        for b in range(nb):
            yy = RYa + 1.5 + b * 3.0
            for li, z in enumerate(levels):
                if RF.random() < 0.04: continue
                n_ = RF.choice([2, 2, 3, 3])
                for j in range(n_):
                    w_, d_, h_ = RF.uniform(2.0, 3.0), RF.uniform(0.75, 2.7 / n_), RF.uniform(1.2, 2.3)
                    m_ = RF.choice(items)
                    o = cube(f'f_it{ri}{b}{li}{j}', (w_, d_, h_), P(rx + RF.uniform(-0.2, 0.2), yy - 1.2 + (j + 0.5) * 2.4 / n_, z + 0.14), m_, bevel=0.06)
                    if m_ in (M['wbox'],) and RF.random() < 0.5:
                        cube(f'f_tp{ri}{b}{li}{j}', (w_ + 0.02, 0.25, h_ + 0.02), P(o.location.x, o.location.y, z + 0.14), M['red'], bevel=0)
    # ---------- AGV forklifts in the aisles (red, like Emons)
    forks = []
    for k, ax in enumerate((row_x[0] + 4.0, row_x[2] + 4.0, row_x[4] + 4.0)):
        root = empty(f'f_fork{k}', cname='FactoryAnim')
        par(cube(f'f_fkb{k}', (1.4, 2.2, 1.2), (0, 0, 0.35), M['red'], bevel=0.15, cname='FactoryAnim'), root)
        par(cube(f'f_fkc{k}', (1.3, 0.9, 1.0), (0, -0.4, 1.55), M['dark'], bevel=0.1, cname='FactoryAnim'), root)
        par(cube(f'f_fkm{k}', (1.2, 0.2, 3.4), (0, 1.15, 0.2), M['dsteel'], bevel=0.03, cname='FactoryAnim'), root)
        lift = empty(f'f_fkl{k}', (0, 1.6, 0.4), root, 'FactoryAnim')
        par(cube(f'f_fkf{k}', (1.1, 1.2, 0.08), (0, 0, 0), M['alu'], bevel=0.02, cname='FactoryAnim'), lift)
        par(cube(f'f_fkload{k}', (1.2, 1.2, 1.1), (0, 0, 0.1), M['kraft'], bevel=0.06, cname='FactoryAnim'), lift)
        forks.append((root, lift, ax, k))

    # ---------- production line along the front (silver rollers, white/red robots, steel machines)
    line_y = y0 + 8; lx0, lx1 = x0 + 6, cx + 10
    path = [Vector((lx0, line_y)), Vector((lx1, line_y)), Vector((lx1, line_y + 7)), Vector((lx0, line_y + 7))]
    segs = [(path[k], path[(k + 1) % 4]) for k in range(4)]
    seglen = [(b - a).length for a, b in segs]; tot = sum(seglen)
    for k, (a, b) in enumerate(segs):
        mid = (a + b) / 2; L = (b - a).length; horiz = abs(b.y - a.y) < 1e-3
        sx, sy = ((L + 2.0), 2.0) if horiz else (2.0, (L + 2.0))
        cube(f'f_cv{k}', (sx, sy, 0.3), P(mid.x, mid.y, 1.2), M['roller'], bevel=0.04)
        cube(f'f_cvs{k}', (sx + 0.3, sy + 0.3, 0.25), P(mid.x, mid.y, 1.0), M['dsteel'], bevel=0.03)
        n = max(2, int(L / 3))
        for j in range(n + 1):
            pp = a.lerp(b, j / n); cube(f'f_cvl{k}{j}', (0.2, 0.2, 0.9), P(pp.x, pp.y, 0.3), M['dsteel'], bevel=0.02)
        if horiz:
            for j in range(int(L / 0.7)):
                xx = min(a.x, b.x) + j * 0.7
                cube(f'f_rl{k}{j}', (0.12, 1.8, 0.12), P(xx, mid.y, 1.5), M['alu'], bevel=0)
    def along(t):
        d = (t % 1.0) * tot
        for (a, b), L in zip(segs, seglen):
            if d <= L: return a.lerp(b, d / L), math.atan2(-(b.x - a.x), b.y - a.y)
            d -= L
        return path[0], 0
    ST_ROBOT, ST_CNC, ST_SCAN = lx0 + 14, lx0 + 26, lx0 + 36
    NPROD = 14; prods = []
    for k in range(NPROD):
        root = empty(f'f_prod{k}', cname='FactoryAnim')
        raw = par(cube(f'f_raw{k}', (1.3, 1.3, 0.8), (0, 0, 0), M['part'], bevel=0.1, cname='FactoryAnim', base=False), root)
        done = empty(f'f_done{k}', parent=root, cname='FactoryAnim')
        par(cube(f'f_dbody{k}', (1.3, 1.3, 0.8), (0, 0, 0), M['white'], bevel=0.16, cname='FactoryAnim', base=False), done)
        par(cube(f'f_dcap{k}', (1.0, 1.0, 0.2), (0, 0, 0.5), M['red'], bevel=0.07, cname='FactoryAnim', base=False), done)
        boxed = par(cube(f'f_boxed{k}', (1.5, 1.5, 1.2), (0, 0, 0.2), M['kraft'], bevel=0.06, cname='FactoryAnim', base=False), root)
        prods.append((root, raw, done, boxed, k))
    arms = []
    for k, (ax, side) in enumerate(((ST_ROBOT - 2.5, -1), (ST_ROBOT + 2.5, 1))):
        bp = P(ax, line_y + side * 3.4 + (3.5 if side > 0 else 0), 0.3)
        cube(f'f_rplate{k}', (3, 3, 0.3), bp, M['dsteel'], bevel=0.05)
        base = empty(f'f_rbase{k}', bp + Vector((0, 0, 0.3)), cname='FactoryAnim')
        par(cyl(f'f_rb{k}', 0.9, 1.0, (0, 0, 0), M['white'], seg=24), base)
        par(cyl(f'f_rbr{k}', 0.95, 0.25, (0, 0, 0.75), M['red'], seg=24), base)
        sh = empty(f'f_rsh{k}', (0, 0, 1.0), base, 'FactoryAnim')
        par(cube(f'f_rup{k}', (0.7, 0.7, 3.0), (0, 0, 0), M['white'], bevel=0.25, cname='FactoryAnim'), sh)
        par(ico(f'f_rj{k}', 0.55, (0, 0, 0), M['red'], sub=2, cname='FactoryAnim'), sh)
        el = empty(f'f_rel{k}', (0, 0, 3.0), sh, 'FactoryAnim')
        par(ico(f'f_rj2{k}', 0.45, (0, 0, 0), M['red'], sub=2, cname='FactoryAnim'), el)
        par(cube(f'f_rfo{k}', (0.55, 2.8, 0.55), (0, 1.3, 0), M['white'], bevel=0.2, cname='FactoryAnim', base=False), el)
        wr = empty(f'f_rwr{k}', (0, 2.7, 0), el, 'FactoryAnim')
        par(cube(f'f_rtool{k}', (0.45, 0.45, 0.9), (0, 0, -0.5), M['dsteel'], bevel=0.1, cname='FactoryAnim', base=False), wr)
        spark = par(ico(f'f_spark{k}', 0.3, (0, 0, -1.1), mat('fspark', (1, 0.6, 0.2), emit=(1, 0.55, 0.15), emit_strength=40), sub=1, cname='FactoryAnim'), wr)
        base.scale = (1.3, 1.3, 1.3)
        arms.append((base, sh, el, wr, spark, side, k))
    for k, side in enumerate((-1, 1)):      # steel machine enclosures (like Emons' metal boxes)
        c = P(ST_CNC, line_y + (-3.0 if side < 0 else 10.0), 0.3)
        cube(f'f_cnc{k}', (4.6, 3.0, 3.6), c, M['alu'], bevel=0.25)
        cube(f'f_cnct{k}', (4.0, 2.4, 0.5), c + Vector((0, 0, 3.6)), M['white'], bevel=0.15)
        cube(f'f_cncs{k}', (0.9, 0.05, 0.6), c + Vector((-1.3, -1.52, 2.4)), M['screen'], bevel=0)
    gx = P(ST_SCAN, line_y, 0)
    for side in (-1, 1): cube(f'f_scp{side}', (0.6, 0.6, 4.0), gx + Vector((0, side * 1.7, 0.3)), M['red'], bevel=0.1)
    cube('f_sct', (1.2, 4.0, 0.7), gx + Vector((0, 0, 4.0)), M['red'], bevel=0.1)
    lasm = mat('flaser', (1, 0.05, 0.08), emit=(1, 0.05, 0.08), emit_strength=8, alpha=0.35)
    laser = cube('f_laser', (0.05, 2.6, 2.4), gx + Vector((0, 0, 1.6)), lasm, bevel=0, cname='FactoryAnim')
    for j in range(3):   # finished pallets at the line end
        pp = P(lx1 + 4.5, line_y - 1 + j * 3.4, 0.3)
        cube(f'f_pal{j}', (2.6, 2.6, 0.35), pp, mat('fpallet', (0.62, 0.45, 0.28), rough=0.8), bevel=0.04)
        for s_ in range(1 + j):
            cube(f'f_pb{j}{s_}', (2.3, 2.3, 1.1), pp + Vector((0, 0, 0.35 + s_ * 1.12)), M['kraft2'], bevel=0.06)

    for gx_ in range(3):
        for gy_ in range(4):
            pp = P(x0 + 6 + gx_ * 4.2, cy + 2 + gy_ * 4.6, 0.3)
            cube(f'f_spal{gx_}{gy_}', (3.0, 3.0, 0.35), pp, mat('fpallet', (0.62, 0.45, 0.28), rough=0.8), bevel=0.04)
            for s_ in range(RF.randint(1, 3)):
                cube(f'f_sbox{gx_}{gy_}{s_}', (2.7, 2.7, 1.1), pp + Vector((0, 0, 0.35 + s_ * 1.12)), RF.choice([M['kraft'], M['kraft2'], M['wbox']]), bevel=0.06)
    for k in range(3):
        c = P(x0 + 24, cy - 6 + k * 6.5, 0.3)
        cube(f'f_mc{k}', (5.0, 4.4, 3.8), c, M['alu'], bevel=0.3); cube(f'f_mct{k}', (4.4, 3.8, 0.4), c + Vector((0, 0, 3.8)), M['white'], bevel=0.12)
        cube(f'f_mcs{k}', (1.0, 0.05, 0.7), c + Vector((-1.4, -2.22, 2.6)), M['screen'], bevel=0)
        cube(f'f_mcd{k}', (2.2, 0.06, 1.8), c + Vector((0.8, -2.22, 0.9)), M['glass'], bevel=0.02)
    # ---------- outside: parking, lamps, silos, trees, city
    cube('f_apron', (HW + 40, 20, 0.12), P(cx, y0 - 13, 0), mat('paving'), bevel=0.05)
    for k in range(10):
        cube(f'f_pk{k}', (0.15, 5, 0.02), P(x0 + 4 + k * 3, y0 - 9, 0.13), mat('fline', (0.95, 0.95, 0.95)), bevel=0)
    for k in range(7):
        if k in (2, 5): continue
        car(f'f_pcar{k}', FX + x0 + 5.5 + k * 3, y0 - 9, 0, RF.choice([(0.8, 0.8, 0.8), (0.62, 0.63, 0.65), (0.05, 0.05, 0.055)]))
    for k in range(6):
        cyl(f'f_lp{k}', 0.12, 7, P(x0 + 6 + k * 16, y0 - 4, 0), M['dark'], seg=8)
    for k in range(3):
        sp = P(x1 + 12, cy - 6 - k * 8, 0)
        cyl(f'f_silo{k}', 3.2, 18, sp, M['wall'], seg=32); cyl(f'f_silob{k}', 3.25, 1.4, sp + Vector((0, 0, 13)), M['red'], seg=32)
        cyl(f'f_siloc{k}', 3.2, 2.2, sp + Vector((0, 0, 18)), mat('concrete'), seg=32, r2=0.6)
    tp = []
    for k in range(5):
        c = bpy.data.collections.new(f'FTreeTpl{k}')
        tree(f'ftpl{k}', 0, 0, 1.0, cname='Trees')
        for ob in [o for o in bpy.data.objects if o.name.startswith(f'ftpl{k}_')]:
            for uc in list(ob.users_collection): uc.objects.unlink(ob)
            c.objects.link(ob)
        tp.append(c)
    for _ in range(460):
        x, y = RF.uniform(-160, 190), RF.uniform(-14, 160)
        if -24 < y < -2: continue
        if x0 - 8 < x < x1 + 20 and y0 - 24 < y < RY1 + 4: continue
        e = bpy.data.objects.new('ftree', None); e.instance_type = 'COLLECTION'; e.instance_collection = RF.choice(tp)
        e.location = P(x, y); s_ = RF.uniform(0.9, 1.7); e.scale = (s_, s_, s_); e.rotation_euler = (0, 0, RF.uniform(0, 6)); link(e, 'FTrees')
    for k, (bx, by, bw, bd, fl) in enumerate(((-82, 40, 28, 30, 9), (-60, 112, 34, 26, 7), (110, 108, 28, 26, 8))):
        hh = office_tower(f'f_city{k}', FX + bx, by, bw, bd, floors=fl, red_fin=(k % 2 == 0), frame='white' if k % 2 else 'dark')
        roof_kit(f'f_cityr{k}', FX + bx, by, hh, bw, bd)
    hall = dict(cx=cx, cy=cy, HW=HW, HD=HD, HH=HH, x0=x0, x1=x1, y0=y0, y1=y1)

    ease = lambda x: x * x * (3 - 2 * x)
    def step(f, u, a):
        for root, raw, done, boxed, k in prods:
            t = (k / NPROD + u) % 1.0
            p, h = along(t)
            root.location = P(p.x, p.y, 1.95); root.rotation_euler = (0, 0, h); key(root, 'location', f); key(root, 'rotation_euler', f)
            d_ = t * tot
            stage = 0 if d_ < ST_ROBOT - lx0 else (1 if d_ < seglen[0] else (2 if d_ < seglen[0] + seglen[1] + seglen[2] * 0.4 else 0))
            raw.hide_render = stage != 0; boxed.hide_render = stage != 2
            key(raw, 'hide_render', f); key(boxed, 'hide_render', f)
            for ch in done.children: ch.hide_render = stage != 1; key(ch, 'hide_render', f)
        cyc = u * NPROD
        for base, sh, el, wr, spark, side, k in arms:
            ph = (cyc + k * 0.5) % 1.0
            dip = ease(min(1, ph / 0.35)) * (1 - ease(max(0, (ph - 0.65) / 0.35)))
            base.rotation_euler = (0, 0, (math.radians(0) if side < 0 else math.radians(180)) + math.sin(a * 2 + k) * 0.3); key(base, 'rotation_euler', f)
            sh.rotation_euler = (math.radians(-20 - 25 * dip), 0, 0); key(sh, 'rotation_euler', f)
            el.rotation_euler = (math.radians(-35 - 30 * dip), 0, 0); key(el, 'rotation_euler', f)
            wr.rotation_euler = (math.radians(55 * dip), 0, math.sin(a * 6 + k) * 0.3); key(wr, 'rotation_euler', f)
            spark.hide_render = not (dip > 0.8 and ((f * 7 + k * 3) % 4) != 0); key(spark, 'hide_render', f)
        laser.location = P(ST_SCAN, line_y + math.sin(a * NPROD) * 0.9, 1.6); key(laser, 'location', f)
        ls = lasm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        ls.default_value = 6 + 10 * max(0, math.sin(a * NPROD)); ls.keyframe_insert('default_value', frame=f)
        for root, lift, ax, k in forks:
            ph = (u * 2 + k * 0.37) % 1.0
            yy = RYa + 2 + (RYb - RYa - 4) * (0.5 - 0.5 * math.cos(ph * math.tau))
            heading = 0 if math.sin(ph * math.tau) >= 0 else math.pi
            root.location = P(ax, yy, 0.3); root.rotation_euler = (0, 0, heading); key(root, 'location', f); key(root, 'rotation_euler', f)
            lift.location = (0, 1.6, 0.4 + 2.2 * (0.5 - 0.5 * math.cos(ph * math.tau * 2))); key(lift, 'location', f)
    return step, roof, cut, hall

# ------------------------------------------------------------------ film assembly
def build_film():
    sc = build()                                           # HQ, keyed over the whole film
    cam0 = sc.camera
    step, roof, cut, hall = build_factory2()
    # extend ground/road/sidewalk + street fabric to the factory
    o = bpy.data.objects
    for nm in ('ground', 'road_main', 'sidewalk'):
        ob = o[nm]; ob.scale.x = 2.2; ob.location.x = FX / 2
    for k in range(60, 140):
        cube(f'dash{k}', (3, 0.22, 0.02), (k * 7.5, -26, 0.05), mat('line', (0.95, 0.95, 0.95), rough=0.6), bevel=0, cname='Marks')
    for ob in [ob for ob in o if ob.name.startswith(('Grid', 'lamp'))]:
        c = ob.copy(); c.location.x += FX; link(c, 'Shared')
    st = bpy.data.collections.new('SlopeTreesF')
    for ob in [ob for ob in o if ob.name.startswith('htree')]:
        for uc in list(ob.users_collection): uc.objects.unlink(ob)
        st.objects.link(ob)
    for dx in (0, FX):
        e = bpy.data.objects.new(f'slope_{dx}', None); e.instance_type = 'COLLECTION'; e.instance_collection = st; e.location = (dx, 0, 0); link(e, 'Shared')
    # factory traffic
    traffic = []
    for k in range(4):
        c = car(f'fcar{k}', 0, 0, 0, RF.choice([(0.8, 0.8, 0.8), (0.62, 0.63, 0.65), (0.05, 0.05, 0.055), (0.5, 0.004, 0.022)]))
        traffic.append((c, k / 4, 1 if k % 2 else -1))
    # keyframes over the whole film (motion periodic over T)
    rb0, rb1 = SECTIONS[1]
    for f in range(1, FILM + 1):
        u = ((f - 1) % T) / T; a = u * math.tau
        step(f, u, a)
        for c, off, d in traffic:
            x = FX + ((off + u * 2 * d) % 1) * 300 - 150
            c.location = (x, -28.5 if d > 0 else -23.5, 0.0); c.rotation_euler = (0, 0, -math.pi / 2 if d > 0 else math.pi / 2)
            key(c, 'location', f); key(c, 'rotation_euler', f)
    # roof + cutaway walls: closed until the bridge, opened during it, open for loop 1
    ease = lambda x: x * x * (3 - 2 * x)
    for w_ in cut: w_['z0'] = w_.location.z
    R0, R1 = rb0 + 40, rb0 + 84
    for f in [1, R0] + list(range(R0 + 4, R1, 4)) + [R1, FILM]:
        t = 0 if f <= R0 else (1 if f >= R1 else ease((f - R0) / (R1 - R0)))
        roof.location = (0, 0, 60 * t); roof.hide_render = t > 0.98; key(roof, 'location', f); key(roof, 'hide_render', f)
        for w_ in cut:
            w_.location.z = w_['z0'] - 12.5 * t; w_.hide_render = t > 0.98; key(w_, 'location', f, 2); key(w_, 'hide_render', f)
    # cameras
    cd1 = cam0.data.copy(); cd1.name = 'cam_factory'; cd1.lens = 33; cd1.shift_x = -0.06; cd1.shift_y = 0.0; cd1.dof.aperture_fstop = 3.2
    cam1 = bpy.data.objects.new('CamFactory', cd1); link(cam1, 'Cameras')
    foc1 = bpy.data.objects.new('FocusFactory', None); link(foc1, 'Cameras'); foc1.location = P(hall['cx'] - 2, hall['cy'] + 2, 3)
    cd1.dof.focus_object = foc1
    tc = cam1.constraints.new('TRACK_TO'); tc.target = foc1; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    cam1.location = P(hall['cx'] + 24, hall['cy'] - 54, 34)
    # bridge camera: from cam0 to cam1, smootherstep with a lift
    cdb = cam0.data.copy(); cdb.name = 'cam_bridge'; cdb.dof.aperture_fstop = 5.0
    camb = bpy.data.objects.new('CamBridge', cdb); link(camb, 'Cameras')
    focb = bpy.data.objects.new('FocusBridge', None); link(focb, 'Cameras'); cdb.dof.focus_object = focb
    tc = camb.constraints.new('TRACK_TO'); tc.target = focb; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    f0 = bpy.data.objects['Focus']
    for f in range(rb0 - 1, rb1 + 2):
        t = min(1, max(0, (f - rb0 + 1) / 64.0))
        e = t * t * t * (t * (t * 6 - 15) + 10); lift = math.sin(math.pi * t)
        camb.location = cam0.location.lerp(cam1.location, e) + Vector((0, -25, 40)) * lift
        focb.location = f0.location.lerp(foc1.location, e) + Vector((0, 0, 6)) * lift
        camb.data.lens = cam0.data.lens + (cd1.lens - cam0.data.lens) * e
        camb.data.shift_x = cam0.data.shift_x + (cd1.shift_x - cam0.data.shift_x) * e
        camb.data.shift_y = cam0.data.shift_y + (cd1.shift_y - cam0.data.shift_y) * e
        key(camb, 'location', f); key(focb, 'location', f)
        camb.data.keyframe_insert('lens', frame=f); camb.data.keyframe_insert('shift_x', frame=f); camb.data.keyframe_insert('shift_y', frame=f)
    # markers switch cameras
    for fr, cam, nm in ((SECTIONS[0][0], cam0, 'LOOP_HQ'), (rb0, camb, 'BRIDGE_1'), (SECTIONS[2][0], cam1, 'LOOP_FACTORY')):
        m = sc.timeline_markers.new(nm, frame=fr); m.camera = cam
    sc.frame_start, sc.frame_end = 1, FILM
    sc.camera = cam0
    return sc

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    sc = build_film()
    setup_render(sc, int(arg('--w', 1920)), int(arg('--h', 1080)), int(arg('--samples', 96)))
    if '--still' in argv:
        fr = int(arg('--frame', 500)); sc.frame_set(fr)
        cams = {m.frame: m.camera for m in sc.timeline_markers}
        sc.camera = cams[max(k for k in cams if k <= fr)]
        sc.render.filepath = arg('--still'); bpy.ops.render.render(write_still=True)
    if '--save' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
