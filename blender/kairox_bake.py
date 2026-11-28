"""
Kairox HQ → WebGL export with baked lighting.

1. builds the scene (kairox_hq.py), freezes it at frame 1
2. separates: static architecture (baked) / trees (instanced in three.js) / dynamic actors (animated in three.js)
3. joins static geometry into a few chunks, gives each a 'Lightmap' UV and bakes Cycles DIFFUSE lighting
   (direct + indirect, no colour) into an HDR image per chunk
4. exports:  web/hero_static.glb  (+ lightmaps web/lm_<chunk>.exr)
             web/hero_dynamic.glb (robotaxi, drone, data-pod, road car, ...)
             web/hero_scene.json  (camera, sun, tree instances, chunk → lightmap mapping)

Run:  blender -b -P kairox_bake.py -- <out_dir> [lightmap_px] [samples]
"""
import bpy, bmesh, os, sys, json, math, runpy, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(HERE, 'web')
LM = int(argv[1]) if len(argv) > 1 else 4096
SAMPLES = int(argv[2]) if len(argv) > 2 else 256
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
def log(*a): print(f'[bake {time.time() - T0:6.1f}s]', *a, flush=True)

ns = runpy.run_path(os.path.join(HERE, 'kairox_hq.py'), run_name='kairox_build')
sc = ns['build']()
ns['setup_render'](sc, 1920, 1080, SAMPLES)
sc.frame_set(1)

# GPU if available
try:
    cp = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            cp.compute_device_type = t; cp.refresh_devices()
            if any(d.type == t for d in cp.devices):
                for d in cp.devices: d.use = d.type == t
                sc.cycles.device = 'GPU'; break
        except Exception:
            pass
except Exception:
    pass
log('device', sc.cycles.device)

# ------------------------------------------------------------------ classify
DYN_PREFIX = ('robotaxi', 'taxi_', 'drone', 'datapod', 'car', 'ringlab', 'ringhq', 'hqroof_beacon')
def is_dynamic(o):
    if o.name.startswith('car') and not o.name.startswith(('car0', 'car1', 'car2', 'car3', 'car4', 'car5', 'car6', 'car7')): return False
    root = o
    while root.parent: root = root.parent
    return root.name.startswith(DYN_PREFIX)
def is_tree(o): return o.name.startswith(('tree', 'gtree', 'htree'))

# camera + sun info (frame 1)
cam = sc.camera
cam_data = {
    'position': list(cam.matrix_world.translation), 'target': list(bpy.data.objects['Focus'].location),
    'lens': cam.data.lens, 'sensor': cam.data.sensor_width, 'shift_x': cam.data.shift_x, 'shift_y': cam.data.shift_y,
}
sun = bpy.data.objects['Sun']
sun_dir = list((sun.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized())

# tree instances: trunk + crowns → one record per tree (position, scale, colour)
trees = []
for o in bpy.data.objects:
    if o.type == 'MESH' and is_tree(o) and o.name.endswith('_t'):
        base = o.name[:-2]
        crown = bpy.data.objects.get(base + '_c0')
        col = crown.active_material.diffuse_color[:3] if crown and crown.active_material else (0.5, 0.2, 0.06)
        s = o.dimensions.z / 1.8
        trees.append([round(o.location.x, 2), round(o.location.y, 2), round(o.location.z - 0.9 * s, 2), round(s, 3), [round(c, 4) for c in col]])
log('trees', len(trees))

# strip animation so everything is frozen at frame 1
for o in bpy.data.objects:
    o.animation_data_clear()
for m in bpy.data.materials:
    if m.node_tree and m.node_tree.animation_data: m.node_tree.animation_data_clear()

# ------------------------------------------------------------------ export dynamic actors (before joining)
dyn = [o for o in bpy.data.objects if is_dynamic(o)]
# keep one road car as a template, remove the rest (three.js clones it)
roadcars = [o for o in dyn if o.name.startswith('car') and o.parent is None]
for o in bpy.data.objects: o.select_set(False)
keep_roots = {'robotaxi_body', 'drone', 'datapod', 'car0_body'}
for o in dyn:
    root = o
    while root.parent: root = root.parent
    if root.name in keep_roots: o.select_set(True)
for nm in ('robotaxi_body', 'drone', 'datapod', 'car0_body'):
    ob = bpy.data.objects.get(nm)
    if ob: ob.location = (0, 0, 0); ob.rotation_euler = (0, 0, 0)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'hero_dynamic.glb'), export_format='GLB', use_selection=True,
                          export_apply=True, export_animations=False, export_cameras=False, export_lights=False)
log('dynamic exported')
# remove all dynamic actors from the bake (they move, so they must not leave baked shadows)
for o in dyn: bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ static: realise + join into chunks
def realise(objs):
    """apply modifiers / convert curves+text to mesh, make single user"""
    for o in bpy.data.objects: o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.make_single_user(object=True, obdata=True)
    bpy.ops.object.convert(target='MESH')

static = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'FONT') and not is_tree(o)]
realise(static)
static = [o for o in bpy.data.objects if o.type == 'MESH' and not is_tree(o)]

def chunk_of(o):
    x, y = o.matrix_world.translation.x, o.matrix_world.translation.y
    n = o.name
    if n.startswith(('ground', 'lane', 'road', 'sidewalk', 'forecourt', 'garden', 'lawn', 'curb', 'dropzone', 'dash', 'lanedash', 'fcline', 'gpath')): return 'ground'
    if n.startswith(('Grid', 'Plane')): return 'far'
    if n.startswith(('city', 'cityroof')): return 'city'
    if abs(x) < 80 and -20 < y < 60: return 'campus'
    return 'city'
chunks = {}
for o in static: chunks.setdefault(chunk_of(o), []).append(o)
joined = {}
for name, objs in chunks.items():
    for o in bpy.data.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = f'chunk_{name}'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    joined[name] = ob
    log('chunk', name, len(ob.data.polygons), 'faces')

# ------------------------------------------------------------------ lightmap UVs + bake
LM_SIZE = {'campus': LM, 'city': LM // 2, 'ground': LM // 2, 'far': LM // 4}
sc.render.bake.use_pass_direct = True; sc.render.bake.use_pass_indirect = True; sc.render.bake.use_pass_color = False
sc.render.bake.margin = 4
manifest = {}
for name, ob in joined.items():
    me = ob.data
    if 'Lightmap' not in me.uv_layers: me.uv_layers.new(name='Lightmap')
    me.uv_layers.active = me.uv_layers['Lightmap']
    for o in bpy.data.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.lightmap_pack(PREF_CONTEXT='ALL_FACES', PREF_PACK_IN_ONE=True, PREF_NEW_UVLAYER=False, PREF_BOX_DIV=48, PREF_MARGIN_DIV=0.15)
    bpy.ops.object.mode_set(mode='OBJECT')
    size = LM_SIZE.get(name, LM // 2)
    img = bpy.data.images.new(f'lm_{name}', size, size, float_buffer=True, alpha=False)
    # point every material on this chunk at the image (active node) using the Lightmap UV
    for slot in ob.material_slots:
        m = slot.material
        if not m or not m.use_nodes: continue
        nt = m.node_tree
        n = nt.nodes.get('__lm__') or nt.nodes.new('ShaderNodeTexImage'); n.name = '__lm__'
        uv = nt.nodes.get('__lmuv__') or nt.nodes.new('ShaderNodeUVMap'); uv.name = '__lmuv__'; uv.uv_map = 'Lightmap'
        nt.links.new(uv.outputs['UV'], n.inputs['Vector'])
        n.image = img; n.select = True; nt.nodes.active = n
    log('baking', name, size)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_selected_to_active=False, margin=4)
    img.filepath_raw = os.path.join(OUT, f'lm_{name}.exr'); img.file_format = 'OPEN_EXR'
    img.save()
    manifest[name] = f'lm_{name}.exr'
    log('baked', name)

# remove helper nodes so the glTF exporter doesn't pick the lightmap up as a base-colour texture
for m in bpy.data.materials:
    if m.use_nodes:
        for nm in ('__lm__', '__lmuv__'):
            n = m.node_tree.nodes.get(nm)
            if n: m.node_tree.nodes.remove(n)

# ------------------------------------------------------------------ export static
for o in bpy.data.objects: o.select_set(False)
for ob in joined.values(): ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'hero_static.glb'), export_format='GLB', use_selection=True,
                          export_texcoords=True, export_normals=True, export_apply=True, export_animations=False,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
log('static exported')

json.dump({'camera': cam_data, 'sunDir': sun_dir, 'trees': trees, 'lightmaps': manifest,
           'loopSeconds': ns['LOOP_FRAMES'] / ns['FPS']}, open(os.path.join(OUT, 'hero_scene.json'), 'w'))
log('done')
