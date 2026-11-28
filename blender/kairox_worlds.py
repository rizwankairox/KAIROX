"""
Kairox — the six worlds + cameras + fly-over transitions, built on top of kairox_hq.py (HQ = phase 0).

World i sits at x = SPACING * i on the same street, so the whole thing is one connected Kairox city.
Each phase has a FIXED camera (like Emons). Transition clips fly from phase i's camera to phase i+1's.
All motion is periodic over LOOP_FRAMES, so every loop is seamless and a transition that starts at frame 1
ends on a frame the next loop can continue from (the web player seeks the loop to that time).

    blender -b -P kairox_worlds.py -- --save kairox_city.blend
    blender -b -P kairox_worlds.py -- --still out.png --phase 3 [--frame 120] [--w 960 --h 540 --samples 16]
"""
import bpy, bmesh, math, os, sys, runpy, random, json
from mathutils import Vector

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = '/home/claude/kairox-web/blender'
NS = runpy.run_path(os.path.join(HERE, 'kairox_hq.py'), run_name='kairox_build')
globals().update({k: v for k, v in NS.items() if not k.startswith('__')})

SPACING = 360.0
TRANS_FRAMES = 75                                   # 2.5 s fly-over
CAM_OFF = Vector((-100, -138, 138))                 # same composition for every phase
CAM_DIST = [1.0, 0.68, 0.86, 0.74, 0.70, 0.72, 0.84]  # closer for the lower worlds so the hero feature fills the frame
FOCUS = [Vector((14, 22, 40)), Vector((12, 24, 18)), Vector((14, 24, 34)), Vector((10, 22, 20)),
         Vector((10, 22, 16)), Vector((12, 22, 20)), Vector((12, 24, 22))]
RW = random.Random(42)
T = LOOP_FRAMES

def W(i, x=0.0, y=0.0, z=0.0): return Vector((SPACING * i + x, y, z))

# ------------------------------------------------------------------ helpers
_tpls = []
def tree_templates():
    if _tpls: return _tpls
    for k in range(6):
        c = bpy.data.collections.new(f'TreeTpl{k}')     # NOT linked to the scene: only used for instancing
        tree(f'tpl{k}', 0, 0, 1.0, cname='Trees')
        for ob in [o for o in bpy.data.objects if o.name.startswith(f'tpl{k}_')]:
            for uc in list(ob.users_collection): uc.objects.unlink(ob)
            c.objects.link(ob)
        _tpls.append(c)
    return _tpls

def inst(coll, loc, scale=1.0, rotz=0.0, cname='WTrees', name='inst'):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = coll
    e.location = loc; e.scale = (scale, scale, scale); e.rotation_euler = (0, 0, rotz)
    return link(e, cname)

def linked_copy(ob, dx, cname='Shared'):
    c = ob.copy(); c.location.x += dx
    if c.animation_data: c.animation_data_clear()
    return link(c, cname)

def scatter_trees(i, blocks, n=260):
    tp = tree_templates()
    made = 0
    for _ in range(n * 6):
        x, y = RW.uniform(-150, 170), RW.uniform(-12, 120)
        if -24 < y < 14: continue
        if any(abs(x - bx) < hw + 4 and abs(y - by) < hh + 4 for bx, by, hw, hh in blocks): continue
        for _j in range(RW.randint(1, 3)):
            inst(RW.choice(tp), W(i, x + RW.uniform(-3, 3), y + RW.uniform(-3, 3)), RW.uniform(0.8, 1.5), RW.uniform(0, 6))
            made += 1
        if made >= n: break

def filler_city(i, spots):
    """KAIROX office blocks around each world (same language as HQ)."""
    blocks = []
    for k, (x, y, w, d, fl, fr) in enumerate(spots):
        c = W(i, x, y)
        hh = office_tower(f'w{i}_b{k}', c.x, c.y, w, d, floors=fl, red_fin=(k % 3 == 0), frame=fr)
        roof_kit(f'w{i}_r{k}', c.x, c.y, hh, w, d)
        blocks.append((x, y, w / 2, d / 2))
    return blocks

def anim(ob, path, f, idx=None):
    if idx is None: ob.keyframe_insert(path, frame=f)
    else: ob.keyframe_insert(path, index=idx, frame=f)

# ------------------------------------------------------------------ world 1: Manufacturing
def world_mfg(i):
    red = mat('red', rough=0.22, coat=1.0); white = mat('white', rough=0.5); grey = mat('concrete')
    X = W(i)
    # main hall with sawtooth roof
    hx, hy, hw, hd, hh = 18, 34, 74, 34, 13
    cube(f'w{i}_hall', (hw, hd, hh), X + Vector((hx, hy, 0)), white, bevel=0.15)
    cube(f'w{i}_hallband', (hw + 0.4, hd + 0.4, 1.4), X + Vector((hx, hy, hh)), red, bevel=0.06)
    for k in range(9):
        x0 = hx - hw / 2 + 4 + k * 8.2
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in [(0, 0, 0), (7.6, 0, 0), (7.6, 0, 5.2)]]
        f_ = bm.faces.new(v); ext = bmesh.ops.extrude_face_region(bm, geom=[f_])
        bmesh.ops.translate(bm, vec=(0, hd - 2, 0), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj(f'w{i}_saw{k}', bm, [white, mat('sawglass', (0.05, 0.06, 0.07), rough=0.05, coat=1.0)], bevel=0.05)
        for p in o.data.polygons:
            if abs(p.normal.x) > 0.5 and p.normal.x > 0: p.material_index = 1
        o.location = X + Vector((x0, hy - hd / 2 + 1, hh + 1.4))
    text(f'w{i}_hallsign', 'KAIROX', 4.2, X + Vector((hx - 14, hy - hd / 2 - 0.08, hh - 3.6)), (math.radians(90), 0, 0), mat('white', rough=0.35), extrude=0.1)
    cube(f'w{i}_signbg', (30, 0.3, 6.2), X + Vector((hx - 14, hy - hd / 2 + 0.05, hh - 6.7)), red, bevel=0.1)
    text(f'w{i}_hallsub', 'MANUFACTURING INTELLIGENCE', 1.2, X + Vector((hx + 20, hy - hd / 2 - 0.08, hh - 2.2)), (math.radians(90), 0, 0), mat('dark'), extrude=0.03)
    # dock doors + windows strip
    for k in range(6):
        cube(f'w{i}_door{k}', (4.4, 0.3, 5.6), X + Vector((hx + 6 + k * 5.2, hy - hd / 2 - 0.05, 0)), mat('dark'), bevel=0.04)
    cube(f'w{i}_winstrip', (hw - 6, 0.2, 1.6), X + Vector((hx, hy - hd / 2 - 0.06, 8.4)), interior_mat(), bevel=0)
    # silos + chimney
    for k in range(3):
        sx = X + Vector((-36 + k * 7.5, 44, 0))
        cyl(f'w{i}_silo{k}', 3.2, 18, sx, white, seg=32); cyl(f'w{i}_silob{k}', 3.25, 1.4, sx + Vector((0, 0, 13)), red, seg=32)
        cyl(f'w{i}_siloc{k}', 3.2, 2.2, sx + Vector((0, 0, 18)), grey, seg=32, r2=0.6)
    cyl(f'w{i}_chim', 1.4, 34, X + Vector((60, 54, 0)), white, seg=20, r2=1.1); cyl(f'w{i}_chimb', 1.3, 2, X + Vector((60, 54, 27)), red, seg=20)
    # conveyor in front of the hall, QA scan gate, robot arms
    cx0, cx1, cy = -40, 52, 10.5
    cube(f'w{i}_belt', (cx1 - cx0, 2.6, 0.5), X + Vector(((cx0 + cx1) / 2, cy, 1.6)), mat('dark'), bevel=0.05)
    for x in range(cx0 + 2, cx1, 5):
        cube(f'w{i}_leg{x}', (0.3, 2.2, 1.6), X + Vector((x, cy, 0)), mat('steel', (0.5, 0.5, 0.52), rough=0.35, metal=0.7), bevel=0.02)
    nb = 22
    boxes = []
    for k in range(nb):
        b_ = cube(f'w{i}_box{k}', (1.6, 1.6, 1.3), (0, 0, 0), mat('beige'), bevel=0.08, cname='WAnim', base=False)
        boxes.append(b_)
    gx = X + Vector((10, cy, 0))
    cube(f'w{i}_gateL', (0.8, 0.8, 6.4), gx + Vector((0, -2.2, 0)), red, bevel=0.1); cube(f'w{i}_gateR', (0.8, 0.8, 6.4), gx + Vector((0, 2.2, 0)), red, bevel=0.1)
    cube(f'w{i}_gateT', (1.6, 5.2, 1.0), gx + Vector((0, 0, 6.2)), red, bevel=0.1)
    scanm = mat('scan', (1, 0.1, 0.12), emit=(1, 0.08, 0.1), emit_strength=0.0)
    scan = cube(f'w{i}_scan', (0.12, 3.8, 3.4), gx + Vector((0, 0, 2.3)), scanm, bevel=0, cname='WAnim')
    arms = []
    for k, ax in enumerate((-18, 30)):
        base = X + Vector((ax, cy - 4.6, 0))
        cyl(f'w{i}_abase{k}', 1.1, 1.0, base, mat('dark'), seg=20)
        root = bpy.data.objects.new(f'w{i}_arm{k}', None); link(root, 'WAnim'); root.location = base + Vector((0, 0, 1.0))
        a1 = cube(f'w{i}_a1_{k}', (0.9, 0.9, 4.2), (0, 0, 0), red, bevel=0.2, cname='WAnim'); a1.parent = root
        e2 = bpy.data.objects.new(f'w{i}_el{k}', None); link(e2, 'WAnim'); e2.parent = root; e2.location = (0, 0, 4.2)
        a2 = cube(f'w{i}_a2_{k}', (0.7, 4.2, 0.7), (0, 2.0, 0), white, bevel=0.15, cname='WAnim', base=False); a2.parent = e2
        tip = cube(f'w{i}_tip{k}', (1.0, 0.8, 1.0), (0, 4.2, -0.4), mat('dark'), bevel=0.1, cname='WAnim', base=False); tip.parent = e2
        arms.append((root, e2, k))
    # big copper gear on the facade
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=3.6)
    for k in range(16):
        g = bmesh.ops.create_cube(bm, size=1.0)['verts']; bmesh.ops.scale(bm, vec=(1.0, 1.3, 1.0), verts=g)
        bmesh.ops.translate(bm, vec=(0, 4.0, 0), verts=g); bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(k / 16 * math.tau, 3, 'Z'), verts=g)
    gear = mesh_obj(f'w{i}_gear', bm, mat('copper', (0.8, 0.36, 0.13), rough=0.25, metal=1.0), cname='WAnim', bevel=0.05)
    sol = gear.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.8
    gear.location = X + Vector((hx + 30, hy - hd / 2 - 0.6, 9)); gear.rotation_euler = (math.radians(90), 0, 0)
    blocks = filler_city(i, [(84, 72, 30, 26, 9, 'white'), (34, 84, 36, 24, 7, 'dark'), (-30, 84, 34, 24, 10, 'white'), (-90, 40, 30, 30, 6, 'dark'), (110, 20, 26, 26, 8, 'white')])
    scatter_trees(i, blocks + [(hx, hy, hw / 2, hd / 2), (-28, 44, 14, 6), (60, 54, 4, 4)])

    def step(f, u, a):
        L = cx1 - cx0
        for k, b_ in enumerate(boxes):
            x = cx0 + ((k / nb + u * 2) % 1.0) * L
            b_.location = X + Vector((x, cy, 2.5)); anim(b_, 'location', f)
        ph = (u * 2 * 22) % 1.0   # scan flash when a box passes the gate
        scanm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 6 * max(0, 1 - abs(ph - 0.5) * 6)
        scanm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        for root, e2, k in arms:
            root.rotation_euler = (0, 0, math.radians(90) + math.sin(a * 3 + k * 2) * 1.1); anim(root, 'rotation_euler', f)
            e2.rotation_euler = (math.radians(-25) + math.sin(a * 6 + k) * 0.35, 0, 0); anim(e2, 'rotation_euler', f)
        gear.rotation_euler = (math.radians(90), a * 2, 0); anim(gear, 'rotation_euler', f)
    return step

# ------------------------------------------------------------------ world 2: Real Estate (construction + crane)
def world_re(i):
    red = mat('red', rough=0.22, coat=1.0); white = mat('white', rough=0.5)
    X = W(i)
    h1 = office_tower(f'w{i}_t1', X.x + 2, 40, 22, 22, floors=13, red_fin=True); roof_kit(f'w{i}_tr1', X.x + 2, 40, h1, 22, 22)
    h2 = office_tower(f'w{i}_t2', X.x - 32, 34, 20, 20, floors=9, red_fin=False, frame='white'); roof_kit(f'w{i}_tr2', X.x - 32, 34, h2, 20, 20)
    # building under construction: slabs + columns, top slab rises in the loop
    ux, uy, uw = X.x + 38, 30, 22
    cube(f'w{i}_core', (6, 6, 52), Vector((ux, uy, 0)), mat('concrete'), bevel=0.1)
    for k in range(13):
        cube(f'w{i}_slab{k}', (uw, uw, 0.6), Vector((ux, uy, k * 3.6)), mat('slab', (0.78, 0.76, 0.73), rough=0.8), bevel=0.05)
        for cxs in (-1, 1):
            for cys in (-1, 1):
                cube(f'w{i}_col{k}{cxs}{cys}', (0.7, 0.7, 3.6), Vector((ux + cxs * (uw / 2 - 0.6), uy + cys * (uw / 2 - 0.6), k * 3.6)), mat('concrete'), bevel=0.03)
    cube(f'w{i}_scaff', (uw + 1.2, 0.2, 22), Vector((ux, uy - uw / 2 - 0.7, 24)), mat('netting', (0.7, 0.05, 0.08), rough=0.9, alpha=0.55), bevel=0)
    # tower crane
    mx, my = ux - 18, uy - 14
    for z in range(0, 78, 3):
        cube(f'w{i}_mast{z}', (2.2, 2.2, 3.0), Vector((mx, my, z)), red, bevel=0.06)
        cube(f'w{i}_mastx{z}', (2.4, 2.4, 0.2), Vector((mx, my, z + 2.9)), mat('redd', (0.3, 0.0, 0.01), rough=0.4), bevel=0.02)
    jib = bpy.data.objects.new(f'w{i}_jib', None); link(jib, 'WAnim'); jib.location = (mx, my, 78)
    for o in (cube(f'w{i}_jibarm', (1.6, 52, 1.8), (0, 16, 0), red, bevel=0.1, cname='WAnim'),
              cube(f'w{i}_cab', (3.2, 3.2, 3.2), (0, 0, -3.2), white, bevel=0.2, cname='WAnim'),
              cube(f'w{i}_cw', (3, 5, 3), (0, -8, -1.2), mat('concrete'), bevel=0.1, cname='WAnim'),
              cube(f'w{i}_apex', (0.6, 0.6, 8), (0, 0, 1.8), red, bevel=0.05, cname='WAnim')):
        o.parent = jib
    text(f'w{i}_jibname', 'KAIROX', 1.4, (0.82, 18, 0.9), (math.radians(90), 0, math.radians(90)), mat('white'), extrude=0.02, cname='WAnim').parent = jib
    trolley = bpy.data.objects.new(f'w{i}_trolley', None); link(trolley, 'WAnim'); trolley.parent = jib
    cable = cube(f'w{i}_cable', (0.08, 0.08, 1.0), (0, 0, -1.0), mat('dark'), bevel=0, cname='WAnim'); cable.parent = trolley
    load = cube(f'w{i}_load', (5.5, 1.4, 1.2), (0, 0, 0), mat('copper', (0.8, 0.36, 0.13), rough=0.25, metal=1.0), bevel=0.06, cname='WAnim', base=False); load.parent = trolley
    # SiteSense camera poles with sweeping red light cones
    cones = []
    for k, (px, py) in enumerate([(ux - 14, uy - 16), (ux + 15, uy - 16)]):
        cyl(f'w{i}_pole{k}', 0.25, 9, Vector((px, py, 0)), mat('dark'), seg=10)
        hd_ = bpy.data.objects.new(f'w{i}_cam{k}', None); link(hd_, 'WAnim'); hd_.location = (px, py, 9)
        cube(f'w{i}_camb{k}', (1.0, 1.6, 0.8), (0, 0, 0), white, bevel=0.15, cname='WAnim', base=False).parent = hd_
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=0.2, radius2=4.5, depth=10)
        cone = mesh_obj(f'w{i}_cone{k}', bm, mat('conelight', (1, 0.1, 0.12), emit=(1, 0.1, 0.12), emit_strength=1.5, alpha=0.18), cname='WAnim')
        cone.parent = hd_; cone.location = (0, 4.6, -2.8); cone.rotation_euler = (math.radians(-110), 0, 0)
        cones.append((hd_, k))
    # site fence + containers
    for k in range(18):
        cube(f'w{i}_fence{k}', (2.4, 0.15, 2.2), Vector((ux - 20 + k * 2.5, uy - 19, 0)), mat('fence', (0.85, 0.85, 0.83)), bevel=0.02)
    for k, c_ in enumerate((red, white, white)):
        cube(f'w{i}_cont{k}', (7, 2.8, 2.8), Vector((ux + 24, uy - 12 + k * 3.2, 0)), c_, bevel=0.1)
    text(f'w{i}_sitesign', 'KAIROX  REAL ESTATE', 1.1, Vector((ux, uy - 19.12, 1.2)), (math.radians(90), 0, 0), red, extrude=0.03)
    blocks = filler_city(i, [(84, 72, 30, 26, 11, 'dark'), (30, 86, 34, 24, 8, 'white'), (-40, 84, 34, 24, 12, 'dark'), (-95, 36, 28, 30, 7, 'white'), (110, 22, 26, 26, 9, 'white')])
    scatter_trees(i, blocks + [(2, 40, 13, 13), (-32, 34, 12, 12), (ux - X.x, uy, 26, 22), (mx - X.x, my, 3, 3)])

    def step(f, u, a):
        jib.rotation_euler = (0, 0, math.radians(-30) + math.sin(a) * 0.9); anim(jib, 'rotation_euler', f)
        d = 14 + 9 * math.sin(a * 2)
        trolley.location = (0, 26 + 12 * math.sin(a + 1), 0); anim(trolley, 'location', f)
        cable.scale = (1, 1, d); cable.location = (0, 0, -d); anim(cable, 'scale', f); anim(cable, 'location', f)
        load.location = (0, 0, -d - 0.7); anim(load, 'location', f)
        for hd_, k in cones:
            hd_.rotation_euler = (0, 0, math.sin(a * 2 + k * 2) * 0.8 + (0.4 if k else -0.4)); anim(hd_, 'rotation_euler', f)
    return step

# ------------------------------------------------------------------ world 3: AI Agents (command centre + core + pulses)
def world_agents(i):
    red = mat('red', rough=0.22, coat=1.0); white = mat('white', rough=0.45)
    X = W(i); C = X + Vector((14, 34, 0))
    cyl(f'w{i}_drum', 15, 12, C, white, seg=64)
    cyl(f'w{i}_drumglass', 15.08, 5, C + Vector((0, 0, 4)), interior_mat(), seg=64)
    cyl(f'w{i}_drumcap', 15.4, 1.6, C + Vector((0, 0, 12)), red, seg=64)
    cyl(f'w{i}_drumtop', 12, 1.5, C + Vector((0, 0, 13.6)), mat('concrete'), seg=64, r2=10)
    cyl(f'w{i}_pillar', 1.4, 14, C + Vector((0, 0, 15)), mat('dark'), seg=16)
    text(f'w{i}_drumsign', 'KAIROX AI AGENTS', 1.6, C + Vector((0, -15.5, 12.8)), (math.radians(90), 0, 0), mat('white'), extrude=0.05)
    core = ico(f'w{i}_core', 3.2, C + Vector((0, 0, 34)), mat('agentcore', (0.8, 0.02, 0.05), emit=(1, 0.05, 0.08), emit_strength=3.0, rough=0.3), sub=1, cname='WAnim')
    rings = []
    for k, (r_, tilt) in enumerate(((5.4, 70), (6.6, 110), (7.6, 30))):
        bpy.ops.mesh.primitive_torus_add(major_radius=r_, minor_radius=0.12, major_segments=96, minor_segments=8, location=C + Vector((0, 0, 34)))
        rg = bpy.context.active_object; rg.name = f'w{i}_ring{k}'; rg.data.materials.append(mat('copper', (0.8, 0.36, 0.13), rough=0.25, metal=1.0))
        for uc in list(rg.users_collection): uc.objects.unlink(rg)
        link(rg, 'WAnim'); rings.append((rg, tilt, k))
    # agent pods around, light beams + travelling pulses
    pods, beams = [], []
    beamm = mat('beam', (1, 0.3, 0.2), emit=(1, 0.35, 0.2), emit_strength=2.0, alpha=0.6)
    pulsem = mat('pulse', (1, 0.1, 0.1), emit=(1, 0.08, 0.1), emit_strength=12)
    names = ['SALES', 'SUPPORT', 'VOICE AI', 'RESEARCH', 'MARKETING', 'OPERATIONS']
    for k in range(6):
        ang = math.radians(200 + k * 32)
        P = C + Vector((math.cos(ang) * 40, math.sin(ang) * 32 + 6, 0))
        hh = office_tower(f'w{i}_pod{k}', P.x, P.y, 12, 12, floors=3 + (k % 3), red_fin=False, frame='white', sign=False)
        text(f'w{i}_podname{k}', names[k], 1.0, Vector((P.x, P.y - 6.32, hh + 1.5)), (math.radians(90), 0, 0), mat('white'), extrude=0.03)
        top = Vector((P.x, P.y, hh + 3.2)); src = C + Vector((0, 0, 30))
        mid = (top + src) / 2; L = (src - top).length
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.08, radius2=0.08, depth=L)
        bo = mesh_obj(f'w{i}_beam{k}', bm, beamm); bo.location = mid
        bo.rotation_euler = (src - top).to_track_quat('Z', 'Y').to_euler()
        ps = [ico(f'w{i}_pulse{k}_{j}', 0.42, (0, 0, 0), pulsem, sub=1, cname='WAnim') for j in range(2)]
        beams.append((top, src, ps, k))
    blocks = filler_city(i, [(84, 72, 30, 26, 10, 'white'), (40, 90, 34, 24, 8, 'dark'), (-36, 88, 34, 24, 9, 'white'), (110, 24, 26, 26, 7, 'dark')])
    scatter_trees(i, blocks + [(14, 34, 50, 40)])

    def step(f, u, a):
        core.rotation_euler = (a, a * 2, 0); anim(core, 'rotation_euler', f)
        core.location.z = 34 + 0.8 * math.sin(a * 2); anim(core, 'location', f, 2)
        for rg, tilt, k in rings:
            rg.rotation_euler = (math.radians(tilt), 0, a * (2 if k % 2 else -1)); anim(rg, 'rotation_euler', f)
        for top, src, ps, k in beams:
            for j, p_ in enumerate(ps):
                t = (u * 3 + k / 6 + j / 2) % 1.0
                p_.location = top.lerp(src, t) if j == 0 else src.lerp(top, t); anim(p_, 'location', f)
    return step

# ------------------------------------------------------------------ world 4: AI Workshop (campus + dome + hologram)
def world_workshop(i):
    red = mat('red', rough=0.22, coat=1.0); white = mat('white', rough=0.45)
    X = W(i)
    h1 = office_tower(f'w{i}_campA', X.x - 10, 42, 46, 18, floors=4, red_fin=False, frame='white'); roof_kit(f'w{i}_cra', X.x - 10, 42, h1, 46, 18)
    h2 = office_tower(f'w{i}_campB', X.x - 42, 22, 18, 30, floors=4, red_fin=True, frame='white'); roof_kit(f'w{i}_crb', X.x - 42, 22, h2, 18, 30)
    D = X + Vector((32, 32, 0))
    cyl(f'w{i}_domebase', 13, 4, D, white, seg=64); cyl(f'w{i}_domering', 13.2, 1.0, D + Vector((0, 0, 4)), red, seg=64)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=12.6, segments=48, ring_count=24, location=D + Vector((0, 0, 5)))
    dome = bpy.context.active_object; dome.name = f'w{i}_dome'
    bm = bmesh.new(); bm.from_mesh(dome.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS'); bm.to_mesh(dome.data); bm.free()
    dome.data.materials.append(mat('white', rough=0.3, coat=0.6))
    for p in dome.data.polygons: p.use_smooth = True
    text(f'w{i}_domesign', 'KAIROX AI WORKSHOP', 1.5, D + Vector((0, -13.25, 2.0)), (math.radians(90), 0, 0), red, extrude=0.05)
    holo = bpy.data.objects.new(f'w{i}_holo', None); link(holo, 'WAnim'); holo.location = D + Vector((0, 0, 30))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=4.2, location=(0, 0, 0))
    h = bpy.context.active_object; h.name = f'w{i}_holoico'
    wf = h.modifiers.new('wf', 'WIREFRAME'); wf.thickness = 0.12
    h.data.materials.append(mat('holo', (1, 0.5, 0.2), emit=(1, 0.45, 0.15), emit_strength=6))
    for uc in list(h.users_collection): uc.objects.unlink(h)
    link(h, 'WAnim'); h.parent = holo
    bpy.ops.mesh.primitive_torus_add(major_radius=6.5, minor_radius=0.14, major_segments=96, minor_segments=8, location=(0, 0, 0))
    hr = bpy.context.active_object; hr.name = f'w{i}_holoring'; hr.data.materials.append(red)
    for uc in list(hr.users_collection): uc.objects.unlink(hr)
    link(hr, 'WAnim'); hr.parent = holo
    beam = cyl(f'w{i}_holobeam', 0.6, 13, D + Vector((0, 0, 17)), mat('holobeam', (1, 0.4, 0.2), emit=(1, 0.4, 0.2), emit_strength=3, alpha=0.25), seg=24, r2=3.5)
    # amphitheatre + big screen
    A = X + Vector((-4, 8, 0))
    for k in range(5):
        cyl(f'w{i}_amph{k}', 16 - k * 2.4, 0.6 + k * 0.6, A, mat('slab', (0.78, 0.76, 0.73), rough=0.8) if k % 2 else white, seg=64)
    cube(f'w{i}_screen', (16, 0.6, 8), A + Vector((0, 18, 0.5)), mat('dark'), bevel=0.1)
    scrm = mat('screen', (0.9, 0.05, 0.1), emit=(1, 0.06, 0.1), emit_strength=2.5)
    cube(f'w{i}_screenface', (15, 0.1, 7), A + Vector((0, 17.66, 1.0)), scrm, bevel=0)
    text(f'w{i}_screentext', 'BUILD · TRAIN · SHIP', 1.4, A + Vector((0, 17.56, 4.6)), (math.radians(90), 0, 0), mat('white', emit=(1, 1, 1), emit_strength=2), extrude=0.01)
    # three level pavilions
    for k, (nm, hgt) in enumerate((('EXPLORER', 6), ('BUILDER', 10), ('SPECIALIST', 14))):
        P = X + Vector((62 + k * 0, 4 + k * 12, 0))
        cube(f'w{i}_pav{k}', (10, 9, hgt), P, red if k == 2 else white, bevel=0.2)
        cube(f'w{i}_pavw{k}', (10.1, 9.1, 1.4), P + Vector((0, 0, hgt - 3)), interior_mat(), bevel=0.02)
        text(f'w{i}_pavn{k}', nm, 0.9, P + Vector((0, -4.62, hgt - 1.2)), (math.radians(90), 0, 0), mat('white') if k == 2 else red, extrude=0.03)
    blocks = filler_city(i, [(84, 74, 30, 26, 8, 'dark'), (34, 88, 34, 24, 10, 'white'), (-40, 84, 34, 24, 7, 'dark'), (-96, 40, 28, 30, 9, 'white'), (112, 22, 24, 24, 6, 'white')])
    scatter_trees(i, blocks + [(-10, 42, 24, 10), (-42, 22, 10, 16), (32, 32, 14, 14), (-4, 18, 18, 14), (62, 16, 7, 20)])

    def step(f, u, a):
        holo.rotation_euler = (0.3 * math.sin(a), 0, a * 2); anim(holo, 'rotation_euler', f)
        holo.location.z = 30 + 1.2 * math.sin(a * 2); anim(holo, 'location', f, 2)
        hr.rotation_euler = (math.radians(90) + math.sin(a * 2) * 0.4, 0, 0); anim(hr, 'rotation_euler', f)
        sb = scrm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        sb.default_value = 2.0 + 1.2 * math.sin(a * 6); sb.keyframe_insert('default_value', frame=f)
    return step

# ------------------------------------------------------------------ world 5: Recruitment (talent pool → shortlist)
def world_recruit(i):
    red = mat('red', rough=0.22, coat=1.0); white = mat('white', rough=0.45)
    X = W(i)
    h1 = office_tower(f'w{i}_talent', X.x + 34, 40, 26, 22, floors=7, red_fin=True, frame='white'); roof_kit(f'w{i}_trr', X.x + 34, 40, h1, 26, 22)
    text(f'w{i}_talentsign', 'TALENT', 2.2, Vector((X.x + 20, 28.8, 9)), (math.radians(90), 0, 0), red, extrude=0.06)
    # talent pool plaza: grid of profile tiles
    P0 = X + Vector((-44, 14, 0))
    cube(f'w{i}_pool', (40, 30, 0.3), P0 + Vector((0, 0, 0)), mat('paving'), bevel=0.1)
    tilew = mat('tilew', (0.92, 0.9, 0.87), rough=0.4)
    for gx in range(8):
        for gy in range(6):
            c = P0 + Vector((-16 + gx * 4.6, -11 + gy * 4.4, 0.3))
            cube(f'w{i}_tile{gx}{gy}', (3.2, 3.2, 0.5), c, tilew, bevel=0.15)
            cyl(f'w{i}_tilep{gx}{gy}', 0.8, 0.2, c + Vector((0, 0.3, 0.5)), mat('dark'), seg=16)
    # magnifier lens scanning the pool
    lens = bpy.data.objects.new(f'w{i}_lens', None); link(lens, 'WAnim')
    bpy.ops.mesh.primitive_torus_add(major_radius=7, minor_radius=0.5, major_segments=96, minor_segments=12, location=(0, 0, 0))
    lr = bpy.context.active_object; lr.name = f'w{i}_lensring'; lr.data.materials.append(mat('copper', (0.8, 0.36, 0.13), rough=0.25, metal=1.0))
    for uc in list(lr.users_collection): uc.objects.unlink(lr)
    link(lr, 'WAnim'); lr.parent = lens
    gl = cyl(f'w{i}_lensglass', 6.8, 0.1, (0, 0, -0.05), mat('lensg', (1, 0.3, 0.3), emit=(1, 0.2, 0.2), emit_strength=0.8, alpha=0.18), seg=64); gl.parent = lens
    hd_ = cube(f'w{i}_lenshandle', (1.0, 7, 1.0), (0, -10, 0), mat('copper', (0.8, 0.36, 0.13), rough=0.25, metal=1.0), bevel=0.3, cname='WAnim', base=False); hd_.parent = lens
    spot = cyl(f'w{i}_lensspot', 6.5, 0.05, (0, 0, 0), mat('spotr', (1, 0.1, 0.12), emit=(1, 0.08, 0.1), emit_strength=2.5, alpha=0.5), seg=64)
    for uc in list(spot.users_collection): uc.objects.unlink(spot)
    link(spot, 'WAnim')
    # shortlist track: cards ride from the pool into the talent centre; shortlisted ones are red
    track = [P0 + Vector((22, 0, 0.2)), X + Vector((0, 6, 0.2)), X + Vector((14, 20, 0.2)), X + Vector((24, 29, 0.2))]
    for k in range(len(track) - 1):
        a_, b_ = track[k], track[k + 1]; mid = (a_ + b_) / 2; L = (b_ - a_).length
        o = cube(f'w{i}_trk{k}', (2.4, L + 1.2, 0.3), mid, mat('dark'), bevel=0.05)
        o.rotation_euler = (0, 0, math.atan2(-(b_.x - a_.x), b_.y - a_.y))
    cards = []
    for k in range(12):
        c = cube(f'w{i}_card{k}', (1.8, 2.4, 0.4), (0, 0, 0), red if k % 3 == 0 else tilew, bevel=0.1, cname='WAnim', base=False)
        cards.append(c)
    seglen = [(track[k + 1] - track[k]).length for k in range(len(track) - 1)]; tot = sum(seglen)
    def along(t):
        d = t * tot
        for k, L in enumerate(seglen):
            if d <= L: return track[k].lerp(track[k + 1], d / L), math.atan2(-(track[k + 1].x - track[k].x), track[k + 1].y - track[k].y)
            d -= L
        return track[-1], 0
    blocks = filler_city(i, [(84, 74, 30, 26, 9, 'dark'), (34, 88, 34, 24, 8, 'white'), (-30, 86, 34, 24, 11, 'dark'), (-96, 44, 28, 28, 7, 'white'), (112, 20, 24, 24, 8, 'dark')])
    scatter_trees(i, blocks + [(34, 40, 15, 13), (-44, 14, 22, 17), (0, 14, 16, 14)])

    def step(f, u, a):
        c = P0 + Vector((math.sin(a) * 12, math.sin(a * 2) * 7, 0))
        lens.location = c + Vector((0, 0, 9)); lens.rotation_euler = (math.radians(20), 0, math.radians(-30) + math.sin(a) * 0.3)
        anim(lens, 'location', f); anim(lens, 'rotation_euler', f)
        spot.location = c + Vector((0, 0, 0.9)); anim(spot, 'location', f)
        for k, cd in enumerate(cards):
            p, h = along((k / len(cards) + u * 2) % 1.0)
            cd.location = p + Vector((0, 0, 0.6)); cd.rotation_euler = (0, 0, h); anim(cd, 'location', f); anim(cd, 'rotation_euler', f)
    return step

# ------------------------------------------------------------------ world 6: IoT & Automation
def world_iot(i):
    red = mat('red', rough=0.22, coat=1.0); white = mat('white', rough=0.4)
    X = W(i)
    h1 = office_tower(f'w{i}_fac', X.x + 6, 40, 34, 22, floors=5, red_fin=False, frame='white');
    fans = []
    for k in range(4):
        P = Vector((X.x - 6 + k * 8, 36, h1 + 3.0))
        cube(f'w{i}_hv{k}', (5, 5, 2.2), P, mat('concrete'), bevel=0.15)
        fan = bpy.data.objects.new(f'w{i}_fan{k}', None); link(fan, 'WAnim'); fan.location = P + Vector((0, 0, 2.35))
        for j in range(3):
            bl = cube(f'w{i}_fb{k}{j}', (0.5, 3.8, 0.08), (0, 0, 0), mat('dark'), bevel=0.02, cname='WAnim', base=False); bl.parent = fan; bl.rotation_euler = (0, 0, j * math.tau / 3)
        fans.append((fan, k))
    text(f'w{i}_facsign', 'KAIROX SMART FACILITY', 1.4, Vector((X.x + 6, 28.7, h1 - 2.5)), (math.radians(90), 0, 0), mat('white'), extrude=0.04)
    # comms tower + signal rings
    TP = X + Vector((-30, 30, 0))
    for z in range(0, 60, 3):
        cube(f'w{i}_ct{z}', (2.6 - z * 0.025, 2.6 - z * 0.025, 3), TP + Vector((0, 0, z)), red if (z // 3) % 2 else white, bevel=0.05)
    cyl(f'w{i}_ctant', 0.25, 10, TP + Vector((0, 0, 60)), mat('dark'), seg=8)
    ico(f'w{i}_cttip', 0.6, TP + Vector((0, 0, 70.5)), mat('beacon', (1, 0.05, 0.08), emit=(1, 0.05, 0.08), emit_strength=25), sub=2)
    ringm = mat('sigring', (1, 0.1, 0.12), emit=(1, 0.1, 0.12), emit_strength=6, alpha=0.7)
    rings = []
    for k in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.05, major_segments=96, minor_segments=6, location=TP + Vector((0, 0, 64)))
        rg = bpy.context.active_object; rg.name = f'w{i}_sig{k}'; rg.data.materials.append(ringm)
        for uc in list(rg.users_collection): uc.objects.unlink(rg)
        link(rg, 'WAnim'); rings.append((rg, k))
    # wind turbines
    rotors = []
    for k, (wx, wy) in enumerate([(-70, 54), (-52, 74), (60, 70), (84, 50)]):
        P = X + Vector((wx, wy, 0))
        cyl(f'w{i}_wt{k}', 0.7, 40, P, white, seg=16, r2=0.4)
        cube(f'w{i}_nac{k}', (1.8, 4.2, 1.8), P + Vector((0, 0, 39.2)), white, bevel=0.4)
        rot = bpy.data.objects.new(f'w{i}_wr{k}', None); link(rot, 'WAnim'); rot.location = P + Vector((0, -2.4, 40.1))
        for j in range(3):
            bl = cube(f'w{i}_wb{k}{j}', (0.9, 0.25, 15), (0, 0, 0), red if j == 0 else white, bevel=0.1, cname='WAnim', base=False)
            pv = bpy.data.objects.new(f'w{i}_wp{k}{j}', None); link(pv, 'WAnim'); pv.parent = rot; pv.rotation_euler = (0, j * math.tau / 3, 0)
            bl.parent = pv; bl.location = (0, 0, 7.6)
        ico(f'w{i}_whub{k}', 0.9, P + Vector((0, -2.6, 40.1)), white, sub=2)
        rotors.append((rot, k))
    # solar field
    for gx in range(10):
        for gy in range(4):
            cube(f'w{i}_pv{gx}{gy}', (3.4, 2.0, 0.12), X + Vector((-40 + gx * 4.2, -6 + gy * 3.4, 1.4)), mat('pv', (0.03, 0.05, 0.09), rough=0.2, metal=0.4), rot=(math.radians(-25), 0, 0), bevel=0)
    # sensor poles with travelling blink
    lampm = mat('lamp_on', (1, 0.1, 0.1), emit=(1, 0.08, 0.1), emit_strength=10)
    lamps = []
    for k in range(10):
        P = X + Vector((10 + k * 6, 8, 0))
        cyl(f'w{i}_sp{k}', 0.12, 4.5, P, mat('dark'), seg=8)
        lamps.append(ico(f'w{i}_sl{k}', 0.35, P + Vector((0, 0, 4.8)), lampm, sub=1, cname='WAnim'))
    blocks = filler_city(i, [(84, 20, 26, 26, 9, 'dark'), (30, 88, 34, 24, 8, 'white'), (-24, 86, 30, 24, 10, 'dark'), (-104, 30, 28, 30, 7, 'white')])
    scatter_trees(i, blocks + [(6, 40, 18, 12), (-30, 30, 4, 4), (-22, 0, 22, 8), (-70, 54, 3, 3), (-52, 74, 3, 3), (60, 70, 3, 3), (84, 50, 3, 3)])

    def step(f, u, a):
        for fan, k in fans:
            fan.rotation_euler = (0, 0, a * (8 + k)); anim(fan, 'rotation_euler', f)
        for rg, k in rings:
            t = (u * 4 + k / 3) % 1.0
            rg.scale = (1 + t * 26, 1 + t * 26, 1); anim(rg, 'scale', f)
            rg.hide_render = t > 0.92; anim(rg, 'hide_render', f)
        for rot, k in rotors:
            rot.rotation_euler = (0, a * (2 + k % 2), 0); anim(rot, 'rotation_euler', f)
        for k, lp in enumerate(lamps):
            lp.hide_render = ((u * 6 - k / 10) % 1.0) > 0.25; anim(lp, 'hide_render', f)
    return step

# ------------------------------------------------------------------ shared city fabric for every world
def extend_city(n):
    o = bpy.data.objects
    span = SPACING * (n - 1)
    for nm in ('ground', 'road_main', 'sidewalk'):
        ob = o[nm]; ob.scale.x = (900 + span + 600) / 900; ob.location.x = span / 2
    for k in range(60, int((span + 450) / 7.5)):
        cube(f'dash{k}', (3, 0.22, 0.02), (k * 7.5, -26, 0.05), mat('line', (0.95, 0.95, 0.95), rough=0.6), bevel=0, cname='Marks')
    shared = [ob for ob in o if ob.name.startswith(('lane', 'curbN', 'curbS', 'lamp', 'Grid', 'fcline', 'forecourt'))]
    slope_trees = bpy.data.collections.new('SlopeTrees')
    for ob in [ob for ob in o if ob.name.startswith('htree')]:
        for uc in list(ob.users_collection): uc.objects.unlink(ob)
        slope_trees.objects.link(ob)
    inst(slope_trees, (0, 0, 0), name='slope_trees_0', cname='Shared')
    for i in range(1, n):
        for ob in shared: linked_copy(ob, SPACING * i)
        inst(slope_trees, (SPACING * i, 0, 0), name=f'slope_trees_{i}', cname='Shared')
    # far hills: one more copy every two worlds
    hills = [ob for ob in o if ob.name.startswith('Grid')]
    return hills

# ------------------------------------------------------------------ cameras + transitions
def make_cameras(sc, n):
    cams = []
    hq_cam = sc.camera
    for i in range(n):
        cd = hq_cam.data.copy(); cd.name = f'cam{i}'
        cam = bpy.data.objects.new(f'Cam{i}', cd); link(cam, 'Cameras')
        foc = bpy.data.objects.new(f'Focus{i}', None); link(foc, 'Cameras'); foc.location = W(i) + FOCUS[i]
        cd.dof.focus_object = foc
        tc = cam.constraints.new('TRACK_TO'); tc.target = foc; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
        cam.location = W(i) + FOCUS[i] + (CAM_OFF - FOCUS[0]) * CAM_DIST[i]
        cams.append((cam, foc))
    trans = []
    for i in range(n - 1):
        cd = hq_cam.data.copy(); cd.name = f'camT{i}'
        cam = bpy.data.objects.new(f'CamT{i}', cd); link(cam, 'Cameras')
        foc = bpy.data.objects.new(f'FocusT{i}', None); link(foc, 'Cameras'); cd.dof.focus_object = foc
        tc = cam.constraints.new('TRACK_TO'); tc.target = foc; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
        (c0, f0), (c1, f1) = cams[i], cams[i + 1]
        for fr in range(1, TRANS_FRAMES + 1):
            t = (fr - 1) / (TRANS_FRAMES - 1)
            e = t * t * t * (t * (t * 6 - 15) + 10)            # smootherstep
            lift = math.sin(math.pi * t)
            cam.location = c0.location.lerp(c1.location, e) + Vector((0, -40, 55)) * lift
            foc.location = f0.location.lerp(f1.location, e) + Vector((0, 0, 8)) * lift
            cam.keyframe_insert('location', frame=fr); foc.keyframe_insert('location', frame=fr)
        cd.dof.aperture_fstop = 4.0
        trans.append((cam, foc))
    return cams, trans

def build_city():
    sc = build()                                    # HQ (phase 0) + its animation
    steps = [w(i + 1) for i, w in enumerate((world_mfg, world_re, world_agents, world_workshop, world_recruit, world_iot))]
    n = 7
    extend_city(n)
    # per-world road traffic
    traffic = []
    for i in range(1, n):
        for k in range(4):
            c = car(f'w{i}_car{k}', 0, 0, 0, RW.choice([(0.8, 0.8, 0.8), (0.62, 0.63, 0.65), (0.05, 0.05, 0.055), (0.9, 0.9, 0.9), (0.5, 0.004, 0.022)]))
            traffic.append((c, i, k / 4, 1 if k % 2 else -1))
    for f in range(1, T + 1):
        u = (f - 1) / T; a = u * math.tau
        for st in steps: st(f, u, a)
        for c, i, off, d in traffic:
            x = SPACING * i + ((off + u * 2 * d) % 1) * 300 - 150
            c.location = (x, -28.5 if d > 0 else -23.5, 0.0); c.rotation_euler = (0, 0, -math.pi / 2 if d > 0 else math.pi / 2)
            c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    cams, trans = make_cameras(sc, n)
    sc.camera = cams[0][0]
    return sc, cams, trans

def hotspots(sc, cams):
    from bpy_extras.object_utils import world_to_camera_view
    o = bpy.data.objects; H1 = o['hq_roofband'].location.z; pad = o['hqpad'].location
    pts = [
        {'tower': (34, 17, H1 - 14), 'ops': (-4, 33, o['ops_roofband'].location.z + 4), 'entrance': (31, 12.5, 6.5), 'pad': (pad.x, pad.y, pad.z + 7)},
        {'hall': W(1, 4, 17, 10), 'belt': W(1, 10, 10.5, 7), 'silo': W(1, -28, 44, 20), 'gear': W(1, 48, 16.4, 13)},
        {'crane': W(2, 20, 16, 80), 'site': W(2, 38, 30, 48), 'cam': W(2, 23, 14, 10), 'tower': W(2, 2, 29, 50)},
        {'core': W(3, 14, 34, 40), 'drum': W(3, 14, 19, 12), 'pods': W(3, -24, 20, 18)},
        {'dome': W(4, 32, 32, 18), 'screen': W(4, -4, 25, 9), 'levels': W(4, 62, 28, 16)},
        {'lens': W(5, -44, 14, 12), 'track': W(5, 6, 12, 3), 'talent': W(5, 34, 29, 26)},
        {'tower': W(6, -30, 30, 66), 'wind': W(6, -52, 74, 42), 'solar': W(6, -20, 0, 4), 'facility': W(6, 6, 29, 20)},
    ]
    out = []
    for i, (cam, _) in enumerate(cams):
        sc.camera = cam; bpy.context.view_layer.update()
        d = {}
        for k, p in pts[i].items():
            v = world_to_camera_view(sc, cam, Vector(p)); d[k] = [round(v.x, 4), round(1 - v.y, 4)]
        out.append(d)
    sc.camera = cams[0][0]
    return out

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    sc, cams, trans = build_city()
    setup_render(sc, int(arg('--w', 1920)), int(arg('--h', 1080)), int(arg('--samples', 96)))
    if '--still' in argv:
        ph = arg('--phase', '0')
        sc.camera = trans[int(ph[1:])][0] if ph.startswith('t') else cams[int(ph)][0]
        sc.frame_set(int(arg('--frame', 1))); sc.render.filepath = arg('--still'); bpy.ops.render.render(write_still=True)
    if '--hotspots' in argv:
        json.dump(hotspots(sc, cams), open(arg('--hotspots'), 'w'))
    if '--save' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
