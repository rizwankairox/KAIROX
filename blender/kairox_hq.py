"""
Kairox HQ + AI campus — Blender scene builder (Emons-style pre-rendered hero).

Run inside Blender (Scripting tab → Open → Run) or headless:
    blender -b -P kairox_hq.py -- --still out.png            # one style frame
    blender -b -P kairox_hq.py -- --anim out/frame_          # hero loop frames (LOOP_FRAMES)
    blender -b -P kairox_hq.py -- --save kairox_hq.blend     # just build + save

Everything is procedural (no external assets). All motion loops seamlessly over LOOP_FRAMES.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Euler, Matrix

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = '/home/claude/kairox-web/blender'
LOGO_PATH = os.path.join(HERE, 'kairox_logo_sign.png')
LOOP_FRAMES = 360          # 12 s @ 30 fps, seamless
FILM_FRAMES = 360          # total timeline keyed (film script raises this; motion stays periodic over LOOP_FRAMES)
FPS = 30
R = random.Random(7)

# ------------------------------------------------------------------ palette
PAL = dict(
    ground=(0.84, 0.74, 0.62), paving=(0.88, 0.82, 0.74), asphalt=(0.66, 0.61, 0.56),
    white=(0.86, 0.86, 0.85), concrete=(0.62, 0.62, 0.62), dark=(0.02, 0.02, 0.022),
    red=(0.50, 0.004, 0.022), copper=(0.80, 0.36, 0.13), beige=(0.80, 0.66, 0.48),
    grass=(0.78, 0.64, 0.48), hill=(0.80, 0.67, 0.52), tree=(0.0, 0.36, 0.26),
    tree2=(0.02, 0.45, 0.33), trunk=(0.25, 0.16, 0.10), sea=(0.86, 0.78, 0.68),
)

def reset():
    # clear the current scene without a factory reset (keeps add-ons such as the MCP server alive)
    sc = bpy.context.scene
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
        for d in list(blk): blk.remove(d)
    _mats.clear(); COLL.clear()

_mats = {}
def mat(name, color=None, rough=0.6, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0, transmission=0.0, flat=False, coat=0.0):
    key = (name, color, rough, metal, emit, emit_strength, alpha, transmission, coat)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    c = color or PAL.get(name, (0.8, 0.8, 0.8))
    bsdf.inputs['Base Color'].default_value = (*c, 1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emit:
        bsdf.inputs['Emission Color'].default_value = (*emit, 1)
        bsdf.inputs['Emission Strength'].default_value = emit_strength
    if transmission:
        bsdf.inputs['Transmission Weight'].default_value = transmission
    if coat:
        bsdf.inputs['Coat Weight'].default_value = coat; bsdf.inputs['Coat Roughness'].default_value = 0.05
    if alpha < 1:
        bsdf.inputs['Alpha'].default_value = alpha
    m.diffuse_color = (*c, 1)
    _mats[key] = m
    return m

COLL = {}
def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); COLL[name] = c
    return COLL[name]

def link(obj, cname='Campus'):
    coll(cname).objects.link(obj)
    return obj

def mesh_obj(name, bm, material, cname='Campus', bevel=0.0, segments=2, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    if isinstance(material, (list, tuple)):
        for mm in material: me.materials.append(mm)
    else:
        me.materials.append(material)
    if bevel > 0:
        md = ob.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = segments; md.limit_method = 'ANGLE'; md.harden_normals = False
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return link(ob, cname)

def cube(name, size, loc, material, rot=(0, 0, 0), bevel=0.04, cname='Campus', base=True):
    """box with its base on loc.z when base=True"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = mesh_obj(name, bm, material, cname, bevel=bevel)
    ob.location = Vector(loc) + Vector((0, 0, size[2] / 2 if base else 0))
    ob.rotation_euler = rot
    return ob

def cyl(name, r, h, loc, material, seg=24, r2=None, bevel=0.0, cname='Campus'):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = mesh_obj(name, bm, material, cname, bevel=bevel, smooth=seg > 8)
    ob.location = Vector(loc) + Vector((0, 0, h / 2))
    return ob

def ico(name, r, loc, material, sub=1, cname='Campus'):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ob = mesh_obj(name, bm, material, cname); ob.location = loc; return ob

def text(name, body, size, loc, rot, material, extrude=0.08, cname='Campus', align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = 'CENTER'; cu.space_character = 1.15
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(material)
    ob.location = loc; ob.rotation_euler = rot
    return link(ob, cname)

# ------------------------------------------------------------------ building blocks
def interior_mat():
    """Warm office interiors. Runs of windows switch on/off and travel around each floor like a snake (Emons look).
    lit = window( fract(lu*|lk| + lr - sign(lk)*time) < lw ), time 0→1 over the loop (seamless)."""
    if 'interior_v' in _mats: return _mats['interior_v']
    m = bpy.data.materials.new('interior_v'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; Lk = nt.links.new
    b.inputs['Roughness'].default_value = 0.85
    b.inputs['Emission Color'].default_value = (1.0, 0.78, 0.50, 1)
    def attr(n_):
        at = N('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = n_; return at.outputs['Fac']
    def op(o, x_, y_=None):
        nd = N('ShaderNodeMath'); nd.operation = o
        for i_, v_ in enumerate((x_, y_)):
            if v_ is None: continue
            if isinstance(v_, (int, float)): nd.inputs[i_].default_value = v_
            else: Lk(v_, nd.inputs[i_])
        return nd.outputs[0]
    tm = N('ShaderNodeValue'); tm.name = 'LightTime'; tm.outputs[0].default_value = 0.0
    lu, lr, lk, lw = attr('lu'), attr('lr'), attr('lk'), attr('lw')
    kabs = op('ABSOLUTE', lk); ksgn = op('SIGN', lk)
    phase = op('ADD', op('MULTIPLY', lu, kabs), lr)
    phase = op('SUBTRACT', phase, op('MULTIPLY', ksgn, tm.outputs[0]))
    fr = op('FRACT', phase)
    # soft edges so windows fade in/out as the run passes
    head = op('MINIMUM', op('MAXIMUM', op('MULTIPLY', op('SUBTRACT', lw, fr), 30.0), 0.0), 1.0)
    tail = op('MINIMUM', op('MULTIPLY', fr, 30.0), 1.0)
    lit = op('MULTIPLY', head, tail)
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (0.03, 0.028, 0.026, 1); mix.inputs[7].default_value = (0.9, 0.62, 0.32, 1)
    Lk(lit, mix.inputs[0]); Lk(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Emission Color'].default_value = (1.0, 0.66, 0.34, 1)
    Lk(op('MULTIPLY', lit, 1.15), b.inputs['Emission Strength'])
    _mats['interior_v'] = m; return m

def office_tower(name, x, y, w, d, floors, fh=3.4, base=4.5, red_fin=True, lit=0.5, cname='Campus', frame='dark', sign=True):
    """Dark-glass curtain-wall tower with white floor bands and warm lit interiors (Emons look)."""
    H = base + floors * fh
    glass = mat('glass', (0.035, 0.037, 0.04), rough=0.06, metal=0.0, coat=1.0)
    band = mat('frame', (0.015, 0.015, 0.016), rough=0.3, metal=0.2) if frame == 'dark' else mat('white', rough=0.5); interior = interior_mat()
    interior_dim = mat('interior_dim', (0.03, 0.032, 0.036), rough=0.05, metal=0.0, coat=1.0)
    core = cube(f'{name}_glass', (w - 0.6, d - 0.6, H - base), (x, y, base), glass, bevel=0.02, cname=cname)
    # floor slabs as one mesh
    bm = bmesh.new()
    for f in range(floors + 1):
        z = base + f * fh
        g = bmesh.ops.create_cube(bm, size=1.0)['verts']
        bmesh.ops.scale(bm, vec=(w + 0.25, d + 0.25, 0.55), verts=g); bmesh.ops.translate(bm, vec=(x, y, z), verts=g)
    # lobby mullions
    for side in range(4):
        L = w if side < 2 else d
        n = max(4, int(L / 1.2))
        for k in range(n + 1):
            a = -L / 2 + L * k / n
            g = bmesh.ops.create_cube(bm, size=1.0)['verts']
            if side < 2:
                bmesh.ops.scale(bm, vec=(0.14, 0.25, base), verts=g); bmesh.ops.translate(bm, vec=(x + a, y + (d / 2 - 0.35) * (1 if side == 0 else -1), base / 2), verts=g)
            else:
                bmesh.ops.scale(bm, vec=(0.25, 0.14, base), verts=g); bmesh.ops.translate(bm, vec=(x + (w / 2 - 0.35) * (1 if side == 2 else -1), y + a, base / 2), verts=g)
    # mullions
    for f in range(floors):
        z = base + f * fh + fh / 2 + 0.25
        for side in range(4):
            L = w if side < 2 else d
            n = max(4, int(L / 1.5))
            for k in range(n + 1):
                a = -L / 2 + L * k / n
                g = bmesh.ops.create_cube(bm, size=1.0)['verts']
                if side < 2:
                    bmesh.ops.scale(bm, vec=(0.12, 0.2, fh - 0.5), verts=g); bmesh.ops.translate(bm, vec=(x + a, y + (d / 2 if side == 0 else -d / 2), z - 0.25), verts=g)
                else:
                    bmesh.ops.scale(bm, vec=(0.2, 0.12, fh - 0.5), verts=g); bmesh.ops.translate(bm, vec=(x + (w / 2 if side == 2 else -w / 2), y + a, z - 0.25), verts=g)
    mesh_obj(f'{name}_frame', bm, band, cname, bevel=0.02, segments=1)
    # interior light panels behind the glass. Every panel stores where it sits around its floor (lu),
    # and per-floor snake params; the shader turns runs of windows on/off that travel around each floor.
    bm1 = bmesh.new()
    L_u, L_r, L_k, L_w = (bm1.faces.layers.float.new(n_) for n_ in ('lu', 'lr', 'lk', 'lw'))
    for f in range(floors):
        z = base + f * fh + 0.6
        fr = R.random(); fk = R.choice([1, 1, 2, 2, 3]) * R.choice([1, -1]); fw = R.uniform(0.32, 0.68)
        for side in range(4):
            L = w if side < 2 else d
            n = max(4, int(L / 1.5))
            for k in range(n):
                a = -L / 2 + L * (k + 0.5) / n
                g = bmesh.ops.create_cube(bm1, size=1.0)['verts']
                if side < 2:
                    px, py = x + a, y + (d / 2 - 0.27) * (1 if side == 0 else -1)
                    bmesh.ops.scale(bm1, vec=(L / n - 0.15, 0.05, fh - 1.0), verts=g)
                else:
                    px, py = x + (w / 2 - 0.27) * (1 if side == 2 else -1), y + a
                    bmesh.ops.scale(bm1, vec=(0.05, L / n - 0.15, fh - 1.0), verts=g)
                bmesh.ops.translate(bm1, vec=(px, py, z + (fh - 1.0) / 2), verts=g)
                u = (math.atan2(py - y, px - x) / math.tau) % 1.0
                for fc in {fc for v in g for fc in v.link_faces}:
                    fc[L_u] = u; fc[L_r] = fr; fc[L_k] = fk; fc[L_w] = fw
    mesh_obj(f'{name}_lit', bm1, interior, cname)
    # ground-floor lobby
    cube(f'{name}_lobby', (w - 0.8, d - 0.8, base - 0.3), (x, y, 0), mat('lobbywarm', (0.95, 0.78, 0.55), emit=(1.0, 0.78, 0.5), emit_strength=1.4, rough=0.85), bevel=0.02, cname=cname)
    # red roof band + parapet
    cube(f'{name}_roofband', (w + 0.5, d + 0.5, 3.0), (x, y, H), mat('red', rough=0.22, coat=1.0), bevel=0.06, cname=cname)
    if sign:   # KAIROX name board on the red crown, both camera-facing sides
        sz = min(2.3, w * 0.11)
        text(f'{name}_board_s', 'KAIROX', sz, (x, y - (d + 0.5) / 2 - 0.07, H + 1.5), (math.radians(90), 0, 0), mat('white', rough=0.35), extrude=0.06, cname=cname)
        text(f'{name}_board_w', 'KAIROX', min(2.3, d * 0.11), (x - (w + 0.5) / 2 - 0.07, y, H + 1.5), (math.radians(90), 0, math.radians(-90)), mat('white', rough=0.35), extrude=0.06, cname=cname)
    cube(f'{name}_roof', (w - 0.2, d - 0.2, 0.3), (x, y, H + 2.8), mat('dark', (0.12, 0.12, 0.13), rough=0.8), bevel=0.02, cname=cname)
    if red_fin:
        cube(f'{name}_fin', (3.2, d + 1.0, H + 3.0), (x + w / 2 + 0.6, y, 0), mat('red', rough=0.22, coat=1.0), bevel=0.08, cname=cname)
        cube(f'{name}_fin2', (w * 0.32, 1.2, H + 3.0), (x + w / 2 - w * 0.16 + 1.6, y - d / 2 - 0.4, 0), mat('red', rough=0.22, coat=1.0), bevel=0.08, cname=cname)
    return H

def roof_kit(name, x, y, H, w, d, cname='Campus', pad=False):
    grey = mat('roofgrey', (0.30, 0.30, 0.31), rough=0.7)
    for k in range(3):
        cube(f'{name}_hvac{k}', (3.0, 2.2, 1.4), (x - w / 4 + k * 3.4, y - d / 4, H + 3.0), mat('concrete'), bevel=0.06, cname=cname)
        cyl(f'{name}_fan{k}', 0.75, 0.15, (x - w / 4 + k * 3.4, y - d / 4, H + 4.4), grey, seg=20, cname=cname)
    if not pad:
        cube(f'{name}_box', (5, 4, 3.4), (x + w / 4, y + d / 6, H + 3.0), grey, bevel=0.08, cname=cname)
    for k in range(0 if pad else 5):
        cube(f'{name}_pv{k}', (1.6, 1.0, 0.08), (x - w / 3 + k * 1.9, y + d / 3, H + 3.7), mat('pv', (0.03, 0.05, 0.09), rough=0.2, metal=0.4), rot=(math.radians(-25), 0, 0), bevel=0.0, cname=cname)
    # dishes
    for k, (dx, dy) in enumerate([(w / 6 - 2, -d / 3 + 1)] if pad else [(-w / 6, d / 8), (w / 6 - 2, -d / 3 + 1)]):
        cyl(f'{name}_dishpole{k}', 0.18, 1.6, (x + dx, y + dy, H + 3.0), grey, seg=10, cname=cname)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=10, radius=1.4)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -0.5], context='VERTS')
        ob = mesh_obj(f'{name}_dish{k}', bm, mat('white'), cname, smooth=True)
        ob.location = (x + dx, y + dy, H + 5.5); ob.rotation_euler = (math.radians(-60), 0, math.radians(30 + 60 * k))
    # antenna mast
    cyl(f'{name}_mast', 0.25, 12, (x + w / 4, y - d / 3, H + 3.0), grey, seg=8, cname=cname)
    for z in range(3):
        cyl(f'{name}_mastring{z}', 0.6, 0.12, (x + w / 4, y - d / 3, H + 6.5 + z * 3), grey, seg=12, cname=cname)
    return ico(f'{name}_beacon', 0.35, (x + w / 4, y - d / 3, H + 15.3), mat('beacon', (1, 0.05, 0.08), emit=(1, 0.05, 0.08), emit_strength=25), sub=2, cname=cname)

def tree(name, x, y, s=1.0, cname='Trees', z=0.0):
    tm = mat(*R.choice([('tcopper', (0.53, 0.19, 0.06)), ('tsand', (0.67, 0.33, 0.12)), ('tdeep', (0.40, 0.09, 0.025)), ('tlight', (0.75, 0.52, 0.29)), ('tcopper', (0.53, 0.19, 0.06))]), rough=0.75)
    trunk = cyl(f'{name}_t', 0.18 * s, 1.8 * s, (x, y, z), mat('trunk', (0.16, 0.08, 0.04)), seg=6, cname=cname)
    crowns = []
    for k, (dx, dy, dz, r) in enumerate([(0, 0, 2.6, 1.3), (0.5, 0.3, 2.0, 0.95), (-0.45, -0.3, 2.2, 0.9), (0.1, -0.1, 3.5, 0.85)]):
        o = ico(f'{name}_c{k}', r * s, (x + dx * s, y + dy * s, z + dz * s), tm, sub=1, cname=cname)
        o.rotation_euler = (R.random() * 3, R.random() * 3, R.random() * 3); o.scale = (1, 1, 1.15)
        crowns.append(o)
    return trunk

def person(name, x, y, color, cname='People'):
    b = cyl(f'{name}_b', 0.22, 1.1, (x, y, 0.45), mat(f'p{color}', color, rough=0.7), seg=8, cname=cname)
    l = cyl(f'{name}_l', 0.16, 0.5, (x, y, 0), mat('pdark', (0.08, 0.07, 0.07)), seg=8, cname=cname)
    h = ico(f'{name}_h', 0.17, (x, y, 1.75), mat('skin', (0.55, 0.38, 0.28), rough=0.6), sub=1, cname=cname)
    for o in (l, h): o.parent = b; o.matrix_parent_inverse = b.matrix_world.inverted()
    return b

SEDAN = [  # (y, width, belt z, top z, top width) from rear to nose
    (-2.30, 1.62, 0.78, 0.86, 1.30), (-2.15, 1.80, 0.86, 0.95, 1.52), (-1.35, 1.84, 0.88, 1.00, 1.56),
    (-0.70, 1.84, 0.90, 1.42, 1.30), (0.45, 1.84, 0.90, 1.44, 1.30), (1.10, 1.84, 0.88, 0.98, 1.56),
    (2.05, 1.80, 0.80, 0.86, 1.50), (2.32, 1.62, 0.64, 0.70, 1.20)]

def car(name, x, y, rotz, color, cname='Cars'):
    """Smooth subdivided sedan (Emons-style): paint body + glass greenhouse + wheels."""
    zb = 0.30
    bm = bmesh.new(); rings = []
    for (yy, w, zbelt, ztop, wt) in SEDAN:
        pts = [(-w / 2 * 0.94, zb), (-w / 2, zb + 0.22), (-w / 2, zbelt), (-wt / 2, ztop), (wt / 2, ztop), (w / 2, zbelt), (w / 2, zb + 0.22), (w / 2 * 0.94, zb)]
        rings.append([bm.verts.new((px, yy, pz)) for px, pz in pts])
    glass_faces = []
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(8):
            k2 = (k + 1) % 8
            f = bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            cabin = 2 <= i <= 4
            if cabin and k in (2, 4): glass_faces.append(f)          # side windows
            if k == 3 and i in (2, 4): glass_faces.append(f)          # rear glass / windscreen
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces: f.material_index = 1 if f in glass_faces else 0; f.smooth = True
    paint = mat(f'paint{color}', color, rough=0.22, metal=0.55, coat=1.0)
    glassm = mat('carglass', (0.02, 0.022, 0.026), rough=0.04, coat=1.0)
    body = mesh_obj(f'{name}_body', bm, [paint, glassm], cname)
    sub = body.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    for sx in (-0.84, 0.84):
        for sy in (-1.42, 1.42):
            t = cyl(f'{name}_t{sx}{sy}', 0.34, 0.24, (0, 0, 0), mat('tyre', (0.025, 0.025, 0.025), rough=0.85), seg=20, cname=cname)
            t.rotation_euler = (0, math.radians(90), 0); t.location = (sx, sy, 0.34); t.parent = body
            hb = cyl(f'{name}_h{sx}{sy}', 0.22, 0.25, (0, 0, 0), mat('rim', (0.7, 0.7, 0.72), rough=0.25, metal=1.0), seg=16, cname=cname)
            hb.rotation_euler = (0, math.radians(90), 0); hb.location = (sx * 1.01, sy, 0.34); hb.parent = body
    for sx in (-0.55, 0.55):
        hl = cube(f'{name}_hl{sx}', (0.36, 0.08, 0.1), (sx, 2.3, 0.62), mat('headl', (1, 0.95, 0.9), emit=(1, 0.95, 0.85), emit_strength=4), bevel=0.03, cname=cname, base=False); hl.parent = body
        tl = cube(f'{name}_tl{sx}', (0.4, 0.06, 0.1), (sx, -2.29, 0.78), mat('taill', (0.6, 0.01, 0.02), emit=(1, 0.02, 0.03), emit_strength=3), bevel=0.03, cname=cname, base=False); tl.parent = body
    body.location = (x, y, 0.0); body.rotation_euler = (0, 0, rotz)
    return body

# ------------------------------------------------------------------ scene
def build():
    reset()
    sc = bpy.context.scene
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = LOOP_FRAMES
    anim = []  # (obj, fn(frame) -> None)

    # ground, roads, paving
    cube('ground', (900, 900, 0.2), (0, 0, -0.2), mat('ground', rough=0.85), bevel=0)
    cube('road_main', (900, 12, 0.05), (0, -26, 0), mat('asphalt', rough=0.75), bevel=0)
    for k in range(-60, 60): cube(f'dash{k}', (3, 0.22, 0.02), (k * 7.5, -26, 0.05), mat('line', (0.95, 0.95, 0.95), rough=0.6), bevel=0, cname='Marks')
    cube('sidewalk', (900, 4, 0.18), (0, -18, 0), mat('paving', rough=0.8), bevel=0.04)
    cube('forecourt', (80, 11, 0.12), (8, 11.5, 0), mat('paving', rough=0.8), bevel=0.04)
    for k in range(14): cube(f'fcline{k}', (0.06, 11, 0.02), (-31 + k * 6, 11.5, 0.12), mat('concrete'), bevel=0, cname='Marks')
    cube('lane', (300, 7, 0.06), (0, 2.5, 0), mat('asphalt', rough=0.75), bevel=0)
    for k in range(-20, 21): cube(f'lanedash{k}', (2.4, 0.16, 0.02), (k * 6, 2.5, 0.06), mat('line', (0.95, 0.95, 0.95), rough=0.6), bevel=0, cname='Marks')
    cube('curbN', (300, 0.35, 0.2), (0, 6.1, 0), mat('white'), bevel=0.05); cube('curbS', (300, 0.35, 0.2), (0, -1.1, 0), mat('white'), bevel=0.05)
    cube('dropzone', (10, 3.0, 0.02), (31, 4.3, 0.06), mat('red', rough=0.5, coat=0.3), bevel=0)
    cube('garden', (80, 15, 0.14), (8, -9.2, 0), mat('grass', rough=0.9), bevel=0.2)
    for k in range(9): cube(f'gpath{k}', (1.2, 15, 0.02), (-28 + k * 9, -9.2, 0.14), mat('paving'), bevel=0, cname='Marks')
    cube('lawn', (60, 40, 0.15), (68, 6, 0), mat('grass', rough=0.9), bevel=0.3)
    cube('lawn2', (36, 26, 0.15), (-52, 4, 0), mat('grass', rough=0.9), bevel=0.3)

    # --- HQ tower (hero) + second office (Emons-like pair)
    TX, TY, TW, TD = 34, 31, 28, 28
    H1 = office_tower('hq', TX, TY, TW, TD, floors=14, base=5.5, sign=False)
    beacon = roof_kit('hqroof', TX, TY, H1, TW, TD, pad=True)
    anim.append(('blink', beacon))
    # KAIROX stacked letter-by-letter down the red front (K / A / I / R / O / X)
    LX = TX + TW / 2 - TW * 0.16 + 1.6; LY = TY - TD / 2 - 1.06
    for i_, ch in enumerate('KAIROX'):
        text(f'hq_logo_{ch}{i_}', ch, 3.4, (LX, LY, H1 - 4 - i_ * 4.2), (math.radians(90), 0, 0), mat('white', rough=0.35), extrude=0.08)

    # THE red rising sun from the logo, crowning the HQ roof (one, big, facing the camera)
    bm = bmesh.new()
    arc = [bm.verts.new((9.5 * math.cos(math.pi * k / 72), 9.5 * math.sin(math.pi * k / 72), 0)) for k in range(73)]
    bm.faces.new(arc)                                   # half-disc (arc + its diameter)
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); bmesh.ops.translate(bm, vec=(0, 0, 0.7), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sun = mesh_obj('hq_sun', bm, mat('red', rough=0.22, coat=1.0), bevel=0.08)
    sun.location = (TX - 2, TY - TD / 2 + 0.8, H1 + 3.05); sun.rotation_euler = (math.radians(90), 0, 0)
    for fp in (r'C:\Windows\Fonts\YuGothB.ttc', r'C:\Windows\Fonts\msgothic.ttc', r'C:\Windows\Fonts\meiryob.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'):
        try:
            jp = bpy.data.fonts.load(fp); break
        except Exception:
            jp = None
    if jp:
        kt = text('hq_sun_kata', 'カイロクス', 2.1, (TX - 2, TY - TD / 2 + 0.05, H1 + 7.0), (math.radians(90), 0, 0), mat('white', rough=0.4), extrude=0.04)
        kt.data.font = jp
    H2 = office_tower('ops', -4, 33, 32, 30, floors=8, red_fin=False, lit=0.55)
    
    roof_kit('opsroof', -4, 33, H2, 32, 30)
    # entrance portals
    cube('hq_portal', (7, 4.5, 5.4), (31, 15.6, 0.1), mat('red', rough=0.22, coat=1.0), bevel=0.15)
    cube('hq_portal_door', (4.2, 0.2, 3.9), (31, 13.3, 0.1), mat('glass'), bevel=0.02)

    # --- surrounding city: big mid-rise blocks in the Kairox palette (Zlín-like density)
    CITY = [(84, 30, 28, 30, 10, 'white'), (84, 74, 34, 26, 7, 'dark'), (34, 80, 40, 26, 9, 'white'), (-14, 82, 34, 24, 6, 'dark'),
            (-62, 80, 40, 26, 8, 'white'), (-112, 36, 30, 34, 6, 'white'), (-108, 82, 30, 26, 11, 'dark'), (128, 58, 30, 26, 12, 'white'),
            (128, 10, 26, 24, 5, 'dark'), (-150, 60, 34, 30, 7, 'white')]
    for i_, (cx, cy, cw, cd, fl, fr) in enumerate(CITY):
        hh = office_tower(f'city{i_}', cx, cy, cw, cd, floors=fl, red_fin=(i_ % 3 == 0), lit=0.45, frame=fr)
        roof_kit(f'cityroof{i_}', cx, cy, hh, cw, cd)
    # --- AI lab: long white building, glass front, glowing server racks inside
    cube('lab', (46, 24, 14), (-50, 30, 0), mat('white', rough=0.55), bevel=0.15)
    cube('lab_redband', (46.4, 24.4, 1.4), (-50, 30, 14), mat('red', rough=0.22, coat=1.0), bevel=0.06)
    cube('lab_glass', (40, 0.15, 11.4), (-50, 17.9, 0.6), mat('labglass', (0.02, 0.025, 0.03), rough=0.03, metal=0.1, alpha=0.18), bevel=0)
    racks = mat('rackled', (0.9, 0.05, 0.08), emit=(1, 0.08, 0.1), emit_strength=6)
    for k in range(22):
        cube(f'rack{k}', (1.2, 1.0, 8.0), (-68 + k * 1.7, 19.4, 0.8), mat('dark'), bevel=0.03, cname='Lab')
        for r in range(6):
            led = cube(f'led{k}_{r}', (0.8, 0.06, 0.08), (-68 + k * 1.7, 18.86, 1.6 + r * 1.2), racks if R.random() < 0.6 else mat('ledw', (1, 1, 1), emit=(1, 0.9, 0.8), emit_strength=4), bevel=0, cname='Lab')
    cube('lab_ceiling_light', (40, 3, 0.1), (-50, 20, 12.0), mat('labceil', (1, 0.9, 0.8), emit=(1, 0.85, 0.7), emit_strength=2.5), bevel=0)
    cube('lab_back', (44, 0.3, 13.5), (-50, 21.5, 0.3), mat('dark', (0.06, 0.06, 0.07)), bevel=0)
    text('lab_sign', 'KAIROX AI LAB', 1.6, (-50, 17.75, 14.7), (math.radians(90), 0, 0), mat('white'), extrude=0.05)
    for k in range(9): cube(f'labmull{k}', (0.25, 0.3, 11.6), (-70 + k * 5, 17.8, 0.5), mat('white'), bevel=0.02)
    cyl('dronepad', 3.2, 0.1, (-42, 30, 15.4), mat('red', rough=0.22, coat=1.0), seg=40)
    cube('padH1', (0.5, 2.6, 0.05), (-42.9, 30, 15.5), mat('white'), bevel=0); cube('padH2', (0.5, 2.6, 0.05), (-41.1, 30, 15.5), mat('white'), bevel=0); cube('padH3', (1.6, 0.5, 0.05), (-42, 30, 15.5), mat('white'), bevel=0)
    for k in range(12): cube(f'labpv{k}', (3.2, 2.0, 0.1), (-68 + (k % 6) * 3.8, 34 + (k // 6) * 2.6, 15.8), mat('pv', (0.03, 0.05, 0.09), rough=0.2, metal=0.4), rot=(math.radians(-20), 0, 0), bevel=0)

    # --- trees (clusters like Emons), avoiding buildings/roads
    def free(x, y):
        if -24 < y < -15: return False
        boxes = [(34, 31, 18, 18), (-4, 33, 20, 19), (-50, 30, 27, 16), (8, 0, 60, 18)] + [(c[0], c[1], c[2] / 2 + 4, c[3] / 2 + 4) for c in CITY]
        return not any(abs(x - bx) < hw and abs(y - by) < hh for bx, by, hw, hh in boxes)
    n = 0
    for k in range(900):
        x, y = R.uniform(-150, 170), R.uniform(-90, 150)
        if not free(x, y): continue
        for j in range(R.randint(1, 4)):
            tree(f'tree{n}', x + R.uniform(-4, 4), y + R.uniform(-4, 4), R.uniform(0.8, 1.5)); n += 1
        if n > 700: break
    for r_, yy in enumerate((-4.5, -9.5, -14.5)):
        for k in range(9):
            tree(f'gtree{r_}_{k}', -32 + k * 9 + (4.5 if r_ % 2 else 0), yy, 0.85 + 0.15 * ((k + r_) % 3))
    for k in range(-3, 6):
        cyl(f'lamp{k}', 0.08, 5.5, (k * 12 + 2, -1.6, 0), mat('lampp', (0.05, 0.05, 0.05), rough=0.4), seg=8)
        cube(f'lamph{k}', (0.5, 1.2, 0.15), (k * 12 + 2, -1.1, 5.4), mat('lampp', (0.05, 0.05, 0.05), rough=0.4), bevel=0.03)

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=16, size=1, location=(-40, 175, -1))
    slope = bpy.context.active_object; slope.scale = (260, 120, 1)
    for v in slope.data.vertices:
        wy = v.co.y * 120 + 60
        v.co.z = max(0, wy) * 0.28 + R.uniform(-1.5, 1.5) * (wy > 5)
    slope.data.materials.append(mat('hill', rough=0.95))
    for k in range(260):
        tx, ty = R.uniform(-160, 90), R.uniform(120, 230)
        tree(f'htree{k}', tx, ty, R.uniform(0.9, 1.6), z=max(0, ty - 115) * 0.28 - 1)
    # --- distant low-poly hills + sea (Emons backdrop)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=30, size=1, location=(0, 260, -2))
    hills = bpy.context.active_object; hills.scale = (700, 260, 1)
    for v in hills.data.vertices:
        wx, wy = v.co.x * 700, v.co.y * 260
        h = max(0, (wy + 60) / 200) * (40 + 30 * math.sin(wx / 60) + 20 * math.sin(wx / 23 + 1.3) + R.uniform(-6, 6))
        v.co.z = h
    hills.data.materials.append(mat('hill', rough=0.95))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-300, -150, 0.02)); sea = bpy.context.active_object; sea.scale = (500, 260, 1)
    sea.data.materials.append(mat('sea', rough=0.15))

    # --- road traffic (main road)
    cars = []
    for k in range(8):
        c = car(f'car{k}', 0, 0, 0, R.choice([(0.8, 0.8, 0.8), (0.62, 0.63, 0.65), (0.05, 0.05, 0.055), (0.9, 0.9, 0.9)]))
        cars.append((c, k / 8, 1 if k % 2 else -1))
    for k in range(9): car(f'park{k}', -72 + k * 2.8, 9, 0, R.choice([(0.8, 0.8, 0.8), (0.62, 0.63, 0.65), (0.05, 0.05, 0.055), (0.9, 0.9, 0.9)]))
    car('vip1', 18.0, 8.6, math.radians(90), (0.78, 0.78, 0.8)); car('vip2', 44, 8.6, math.radians(90), (0.62, 0.63, 0.65))

    # --- SIGNATURE 1: Kairox robotaxi — arrives, stops at the HQ entrance, door opens, leaves
    taxi = car('robotaxi', 0, 0, 0, (0.50, 0.004, 0.022))
    lidar = cyl('taxi_lidar', 0.28, 0.22, (0, 0.1, 1.45), mat('lidar', (0.02, 0.02, 0.02), rough=0.2, coat=1.0), seg=24); lidar.parent = taxi
    lbar = cube('taxi_bar', (1.0, 0.35, 0.12), (0, 0.1, 1.42), mat('white', rough=0.3), bevel=0.05, base=False); lbar.parent = taxi
    door = cube('taxi_door', (0.06, 1.15, 0.52), (0.93, 0.25, 0.86), mat('red', rough=0.22, coat=1.0), bevel=0.02, base=False); door.parent = taxi
    sig = []
    for sx in (-0.75, 0.75):
        o = cube(f'taxi_sig{sx}', (0.18, 0.06, 0.08), (sx, 2.3, 0.72), mat('amber', (1, 0.45, 0.05), emit=(1, 0.45, 0.05), emit_strength=8), bevel=0.02, base=False); o.parent = taxi; sig.append(o)
    text('taxi_logo', 'KAIROX', 0.28, (0.94, -0.6, 0.62), (math.radians(90), 0, math.radians(90)), mat('white'), extrude=0.01).parent = taxi

    # --- SIGNATURE 2: Kairox helicopter — arrives high above the city, lands on the HQ roof, takes off, leaves
    def ease(x): return x * x * (3 - 2 * x)
    H1 = bpy.data.objects['hq_roofband'].location.z
    PAD_HQ = Vector((TX - TW / 2 + 6.5, TY + TD / 2 - 6.5, H1 + 3.15))
    cyl('hqpad', 5.0, 0.12, (PAD_HQ.x, PAD_HQ.y, PAD_HQ.z - 0.12), mat('red', rough=0.22, coat=1.0), seg=56)
    cyl('hqpad_ring', 4.3, 0.02, (PAD_HQ.x, PAD_HQ.y, PAD_HQ.z), mat('white'), seg=56)
    cyl('hqpad_in', 4.0, 0.03, (PAD_HQ.x, PAD_HQ.y, PAD_HQ.z), mat('red', rough=0.22, coat=1.0), seg=56)
    for i_, (dx, dy, sx_, sy_) in enumerate([(-1.5, 0, 0.8, 4.2), (1.5, 0, 0.8, 4.2), (0, 0, 2.6, 0.8)]):
        cube(f'hqpadH{i_}', (sx_, sy_, 0.04), (PAD_HQ.x + dx, PAD_HQ.y + dy, PAD_HQ.z + 0.03), mat('white'), bevel=0)
    glow = mat('padglow', (1, 0.2, 0.2), emit=(1, 0.15, 0.15), emit_strength=0.0)
    padlights = []
    for k in range(10):
        ang = k / 10 * math.tau
        o = ico(f'padlight{k}', 0.16, (PAD_HQ.x + math.cos(ang) * 4.7, PAD_HQ.y + math.sin(ang) * 4.7, PAD_HQ.z + 0.1), glow, sub=1)
        padlights.append(o)

    # helicopter model (origin = bottom of skids, nose = +Y)
    HC = 'Heli'
    heli = bpy.data.objects.new('heli', None); link(heli, HC); heli.scale = (1.2, 1.2, 1.2)
    def hp(o): o.parent = heli; return o
    red = mat('red', rough=0.22, coat=1.0); white = mat('white', rough=0.3, coat=0.5); dk = mat('dark')
    hglass = mat('heliglass', (0.01, 0.012, 0.015), rough=0.04, coat=1.0)
    hp(cube('heli_body', (2.5, 5.0, 2.3), (0, -0.2, 0.75), red, bevel=0.95, cname=HC))
    hp(cube('heli_nose', (2.3, 2.4, 1.7), (0, 1.65, 1.05), hglass, bevel=0.8, cname=HC))
    hp(cube('heli_belly', (2.52, 4.2, 0.45), (0, -0.4, 0.75), white, bevel=0.2, cname=HC))
    hp(cube('heli_boom', (0.6, 6.2, 0.7), (0, -5.4, 1.7), white, bevel=0.25, cname=HC))
    hp(cube('heli_boomstripe', (0.64, 5.6, 0.16), (0, -5.2, 2.15), red, bevel=0.05, cname=HC))
    hp(cube('heli_fin', (0.2, 1.5, 2.3), (0, -8.3, 1.9), red, bevel=0.12, cname=HC))
    hp(cube('heli_stab', (2.6, 0.7, 0.14), (0, -7.6, 1.9), white, bevel=0.06, cname=HC))
    hp(cube('heli_engine', (1.5, 2.2, 0.7), (0, -0.9, 3.0), white, bevel=0.3, cname=HC))
    hp(cyl('heli_mast', 0.18, 0.7, (0, -0.4, 3.6), dk, seg=10))
    for sx in (-1, 1):
        sk = cyl(f'heli_skid{sx}', 0.12, 5.6, (0, 0, 0), dk, seg=10); sk.rotation_euler = (math.radians(90), 0, 0); sk.location = (sx * 1.25, -0.3, 0.12); hp(sk)
        for sy in (-1.6, 1.2):
            hp(cube(f'heli_strut{sx}{sy}', (0.1, 0.12, 0.75), (sx * 1.1, sy, 0.12), dk, rot=(0, math.radians(-14 * sx), 0), bevel=0.02, cname=HC))
    for sx, rz in ((1, 90), (-1, -90)):
        hp(text(f'heli_name{sx}', 'KAIROX', 0.72, (sx * 1.27, -0.5, 1.35), (math.radians(90), 0, math.radians(rz)), mat('white', rough=0.35), extrude=0.02, cname=HC))
        hp(text(f'heli_tail{sx}', 'KAIROX', 0.36, (sx * 0.33, -5.6, 1.72), (math.radians(90), 0, math.radians(rz)), red, extrude=0.01, cname=HC))
    beac = hp(ico('heli_beacon', 0.13, (0, -2.2, 3.4), mat('beacon', (1, 0.05, 0.08), emit=(1, 0.05, 0.08), emit_strength=25), sub=1, cname=HC))
    rotor = bpy.data.objects.new('heli_rotor', None); link(rotor, HC); rotor.parent = heli; rotor.location = (0, -0.4, 4.3)
    for k in range(2):
        bl = cube(f'heli_blade{k}', (0.42, 12.8, 0.07), (0, 0, 0), dk, bevel=0.03, cname=HC, base=False)
        bl.parent = rotor; bl.location = (0, 0, 0); bl.rotation_euler = (0, 0, k * math.pi / 2)
    hp(cyl('heli_hub', 0.32, 0.25, (0, -0.4, 4.18), dk, seg=14))
    disc = cyl('heli_disc', 6.5, 0.02, (0, 0, -0.03), mat('rotorblur', (0.05, 0.05, 0.05), alpha=0.16), seg=48); disc.parent = rotor
    trotor = bpy.data.objects.new('heli_trotor', None); link(trotor, HC); trotor.parent = heli; trotor.location = (0.25, -8.4, 2.4)
    for k in range(2):
        tb = cube(f'heli_tblade{k}', (0.06, 0.22, 2.2), (0, 0, 0), dk, bevel=0.02, cname=HC, base=False); tb.parent = trotor; tb.rotation_euler = (k * math.pi / 2, 0, 0)

    HOVER = 12.0
    P_IN = PAD_HQ + Vector((110, 150, 95))     # far behind/above the city (out of frame)
    P_OUT = PAD_HQ + Vector((-170, 120, 105))
    HD_IN = math.atan2(-(PAD_HQ.x - P_IN.x), PAD_HQ.y - P_IN.y)
    HD_OUT = math.atan2(-(P_OUT.x - PAD_HQ.x), P_OUT.y - PAD_HQ.y)
    def heli_state(t):
        """returns (pos, heading, pitch, roll, rotor_speed 0..1)"""
        above = PAD_HQ + Vector((0, 0, HOVER))
        if t < 3.6:
            f = 1 - (1 - t / 3.6) ** 2.2
            p = P_IN.lerp(above, f); return p, HD_IN, -0.18 * (1 - f), 0.0, 1.0
        if t < 5.2:
            f = ease((t - 3.6) / 1.6); return above.lerp(PAD_HQ, f), HD_IN, 0.04 * (1 - f), 0.0, 1.0
        if t < 7.2:
            spd = 0.75 + 0.25 * abs(math.cos((t - 5.2) / 2.0 * math.pi)); return PAD_HQ.copy(), HD_IN, 0.0, 0.0, spd
        if t < 8.7:
            f = ease((t - 7.2) / 1.5)
            hd = HD_IN + ((HD_OUT - HD_IN + math.pi) % math.tau - math.pi) * ease(min(1, max(0, (t - 7.7) / 1.0)))
            return PAD_HQ.lerp(above, f), hd, 0.0, 0.0, 1.0
        f = ((t - 8.7) / 3.3) ** 1.9
        return above.lerp(P_OUT, f), HD_OUT, -0.2 * min(1, f * 4), 0.12 * min(1, f * 4), 1.0

    def taxi_x(t):
        if t < 3.6: return 31 + (120 - 31) * (1 - ease(t / 3.6)) ** 1.6
        if t < 7.6: return 31
        return 31 - (31 + 130) * ((t - 7.6) / 4.4) ** 2.2

    # ------------------------------------------------------------ animation (seamless loop)
    T = LOOP_FRAMES
    for f in range(1, FILM_FRAMES + 1):
        u = ((f - 1) % T) / T  # 0..1, periodic
        a = u * math.tau
        t = u * T / FPS
        for c, off, dirn in cars:
            x = ((off + u * 2 * dirn) % 1) * 300 - 150
            c.location = (x, -28.5 if dirn > 0 else -23.5, 0.0); c.rotation_euler = (0, 0, -math.pi / 2 if dirn > 0 else math.pi / 2)
            c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
        # robotaxi
        taxi.location = (taxi_x(t), 1.4, 0.0); taxi.rotation_euler = (0, 0, math.pi / 2)
        taxi.keyframe_insert('location', frame=f); taxi.keyframe_insert('rotation_euler', frame=f)
        op = ease(min(1, max(0, (t - 4.2) / 0.6))) * (1 - ease(min(1, max(0, (t - 6.8) / 0.6))))
        door.location = (0.93 + 0.14 * min(1, op * 3), 0.25 - 1.05 * op, 0.86); door.keyframe_insert('location', frame=f)
        blink = 3.8 < t < 7.8 and int(t * 3) % 2 == 0
        for o in sig: o.hide_render = not blink; o.keyframe_insert('hide_render', frame=f)
        # helicopter
        hpos, hhd, hpitch, hroll, rs = heli_state(t)
        heli.location = hpos; heli.rotation_euler = (hpitch, hroll, hhd)
        heli.keyframe_insert('location', frame=f); heli.keyframe_insert('rotation_euler', frame=f)
        rotor.rotation_euler = (0, 0, f * math.radians(37) * rs); rotor.keyframe_insert('rotation_euler', frame=f)
        trotor.rotation_euler = (f * math.radians(61), 0, 0); trotor.keyframe_insert('rotation_euler', frame=f)
        beac.hide_render = (f // 8) % 2 == 1; beac.keyframe_insert('hide_render', frame=f)
        gs = glow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        gs.default_value = (8.0 if (f // 6) % 2 == 0 else 1.0) if (2.5 < t < 9.5) else 0.6; gs.keyframe_insert('default_value', frame=f)
        # live window lights: snake runs travel one full lap around each floor per loop (seamless)
        lt = interior_mat().node_tree.nodes['LightTime'].outputs[0]
        lt.default_value = u; lt.keyframe_insert('default_value', frame=f)
        beacon.hide_render = (f // 15) % 2 == 1; beacon.keyframe_insert('hide_render', frame=f)
    bs = racks.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
    for f in range(1, FILM_FRAMES + 1, 3):
        bs.default_value = 6 if (f * 7919 % 13) > 4 else 1.5; bs.keyframe_insert('default_value', frame=f)
    for ob in bpy.data.objects:
        if ob.animation_data and ob.animation_data.action:
            for fc in getattr(ob.animation_data.action, 'fcurves', []):
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

    # ------------------------------------------------------------ camera (fixed, like Emons — only the world moves)
    cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 40; cam_data.sensor_width = 36
    cam_data.shift_x = -0.14; cam_data.shift_y = 0.0
    cam_data.dof.use_dof = True; cam_data.dof.aperture_fstop = 2.2
    cam = bpy.data.objects.new('Camera', cam_data); link(cam, 'Campus'); sc.camera = cam
    focus = bpy.data.objects.new('Focus', None); link(focus); focus.location = (14, 22, 40)
    cam_data.dof.focus_object = focus
    tc = cam.constraints.new('TRACK_TO'); tc.target = focus; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    cam.location = (-100, -138, 138)

    # ------------------------------------------------------------ light + world
    w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    try:
        env.image = bpy.data.images.load(bpy.utils.system_resource('DATAFILES', path='studiolights/world') + '/city.exr')
        mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
        mp.inputs['Rotation'].default_value[2] = math.radians(140)
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
        # desaturate the HDRI so it lights neutrally
        hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 0.2
        nt.links.new(env.outputs['Color'], hsv.inputs['Color']); nt.links.new(hsv.outputs['Color'], bg.inputs['Color'])
    except Exception:
        bg.inputs['Color'].default_value = (0.85, 0.89, 0.94, 1)
    bg.inputs['Strength'].default_value = 0.5
    # aerial haze: a soft mist pass mixed in the compositor (cheap and does not dim the sun)
    sc.view_layers[0].use_pass_mist = True
    sc.world.mist_settings.start = 210; sc.world.mist_settings.depth = 320; sc.world.mist_settings.falloff = 'QUADRATIC'
    sun_d = bpy.data.lights.new('Sun', 'SUN'); sun_d.energy = 3.6; sun_d.angle = math.radians(8); sun_d.color = (1.0, 0.93, 0.84)
    sun_o = bpy.data.objects.new('Sun', sun_d); link(sun_o); sun_o.rotation_euler = (math.radians(46), 0, math.radians(-140))
    # mist for depth
    sc.render.film_transparent = False
    return sc

def setup_render(sc, w=1920, h=1080, samples=64, engine='CYCLES', device='GPU'):
    sc.render.engine = engine
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'; sc.view_settings.exposure = -0.75
    if engine == 'CYCLES':
        sc.cycles.samples = samples; sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
        sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
        sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
        sc.cycles.sample_clamp_indirect = 8.0
        sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02; sc.cycles.adaptive_min_samples = 16
        try:
            sc.cycles.denoiser = 'OPTIX' if device == 'GPU' else 'OPENIMAGEDENOISE'
        except TypeError:
            sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        sc.render.use_persistent_data = True   # keep scene + BVH on the GPU between frames
        # windows, LEDs, pods glow on camera but are not sampled as light sources (thousands of them) -> big speed-up
        for m in bpy.data.materials:
            try:
                m.cycles.emission_sampling = 'NONE'
            except Exception:
                pass
        sc.cycles.adaptive_threshold = 0.03; sc.cycles.samples = min(samples, 96)
        try:
            prefs = bpy.context.preferences.addons['cycles'].preferences
            for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
                try:
                    prefs.compute_device_type = t; prefs.refresh_devices()
                    if any(d.type == t for d in prefs.devices):
                        for d in prefs.devices: d.use = d.type == t
                        sc.cycles.device = device; break
                except Exception:
                    pass
        except Exception:
            pass
    try:
        add_mist_comp(sc)
    except Exception as e:
        print('mist comp skipped', e)
    sc.render.image_settings.file_format = 'PNG'

def add_mist_comp(sc):
    """Blender 5.x compositor: blend a soft haze colour in with the Mist pass (aerial perspective)."""
    tree = bpy.data.node_groups.new('KairoxComp', 'CompositorNodeTree')
    rl = tree.nodes.new('CompositorNodeRLayers')
    mix = tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
    mix.inputs[7].default_value = (0.92, 0.86, 0.78, 1)   # B colour = haze
    curve = tree.nodes.new('ShaderNodeMath'); curve.operation = 'MULTIPLY'; curve.inputs[1].default_value = 0.55
    out = tree.nodes.new('NodeGroupOutput')
    tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    tree.links.new(rl.outputs['Mist'], curve.inputs[0])
    tree.links.new(curve.outputs[0], mix.inputs[0])
    tree.links.new(rl.outputs['Image'], mix.inputs[6])
    tree.links.new(mix.outputs[2], out.inputs[0])
    sc.compositing_node_group = tree

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    sc = build()
    if '--still' in argv:
        out = argv[argv.index('--still') + 1]
        wv = int(argv[argv.index('--w') + 1]) if '--w' in argv else 1920
        hv = int(argv[argv.index('--h') + 1]) if '--h' in argv else 1080
        sm = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 64
        setup_render(sc, wv, hv, sm)
        sc.frame_set(int(argv[argv.index('--frame') + 1]) if '--frame' in argv else 1)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
    elif '--anim' in argv:
        setup_render(sc)
        sc.render.filepath = argv[argv.index('--anim') + 1]
        bpy.ops.render.render(animation=True)
    if '--save' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1])
