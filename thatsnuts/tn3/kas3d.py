# That's Nuts! #3 Kashagan: Blender scenes (Cycles). Modes 2 (cutaway) and 5 (isometric).
# blender -b -P kas3d.py -- --scene island --out /w/out --samples 24 --pct 100 --device GPU [--fstart 1 --fend N]
import bpy, bmesh, math, sys, json, os, random
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d):
    return argv[argv.index('--' + k) + 1] if '--' + k in argv else d
SCENE = arg('scene', 'island'); OUT = arg('out', '/tmp/eup'); SAMPLES = int(arg('samples', '24'))
PCT = int(arg('pct', '100')); DEVICE = arg('device', 'GPU'); FS = int(arg('fstart', '1')); FE = int(arg('fend', '0'))
STILLS = arg('stills', '')  # comma list of frames to render as stills (preview)
FPS = 30
os.makedirs(OUT, exist_ok=True)

def srgb(c):
    def f(x):
        x = x / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)
NAVY = (12, 32, 60); BP = (16, 50, 92); CHAR = (40, 41, 46); BRASS = (214, 172, 74); EMBER = (236, 108, 44)
WATER = (60, 140, 230); STONE = (196, 178, 140); STONE_D = (150, 132, 100); ROCK = (170, 150, 118); GRASS = (120, 140, 80)
TERRA = (190, 96, 52); WHITE = (238, 236, 228); ROOF = (176, 70, 48); SEA = (40, 96, 150)

# ---------------- scene reset ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
RW = int(arg('w', '1920'))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RW, RW * 9 // 16, PCT
sc.render.fps = FPS
cy = sc.cycles
cy.samples = SAMPLES; cy.use_denoising = True
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 1; cy.transmission_bounces = 2; cy.transparent_max_bounces = 12
cy.use_adaptive_sampling = True
if DEVICE == 'GPU':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    ok = False
    for typ in ('OPTIX', 'CUDA'):
        try: prefs.compute_device_type = typ
        except Exception as e: print('gpu err set', typ, e, flush=True); continue
        for fn in ('refresh_devices', 'get_devices'):
            try: getattr(prefs, fn)()
            except Exception as e: print('gpu err', fn, e, flush=True)
        print('DEVICES', typ, [(d.name, d.type) for d in prefs.devices], flush=True)
        devs = [d for d in prefs.devices if d.type == typ]
        if devs:
            for d in prefs.devices: d.use = (d.type == typ)
            ok = True; print('GPU_DEVICE', typ, [d.name for d in devs], flush=True); break
    if not ok:
        print('NO GPU FOUND, exiting', flush=True); sys.exit(3)
    cy.device = 'GPU'
    try: cy.denoiser = 'OPTIX'
    except Exception: pass
else:
    cy.device = 'CPU'
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
sc.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = srgb(NAVY); bg.inputs[1].default_value = 0.35

# ---------------- helpers ----------------
def mat(name, col, rough=0.8, emit=0.0, ecol=None, alpha=None, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = srgb(col); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = srgb(ecol or col); p.inputs['Emission Strength'].default_value = emit
    if alpha is not None:
        out = nt.nodes['Material Output']
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
        val = nt.nodes.new('ShaderNodeValue'); val.outputs[0].default_value = alpha; val.name = 'ALPHA'
        nt.links.new(val.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(p.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m

def key_alpha(m, frames_vals):
    v = m.node_tree.nodes['ALPHA'].outputs[0]
    for f, a in frames_vals:
        v.default_value = a; v.keyframe_insert('default_value', frame=f)

def flowmat(name, col, axis='Y', speed=1.0, scale=3.0, strength=6.0, nfr=600):
    """emissive material with stripes moving along an axis (water flow)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = nt.nodes['Material Output']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = scale
    wv.bands_direction = axis; wv.inputs['Distortion'].default_value = 0.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = tuple(x * 0.35 for x in srgb(col)[:3]) + (1,)
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1); ramp.color_ramp.elements[1].position = 0.85
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    mixc = nt.nodes.new('ShaderNodeMixRGB'); mixc.blend_type = 'MULTIPLY'; mixc.inputs[0].default_value = 1.0
    mixc.inputs[2].default_value = srgb(col)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], mixc.inputs[1])
    nt.links.new(mixc.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    idx = {'X': 0, 'Y': 1, 'Z': 2}[axis]
    loc = mp.inputs['Location']
    loc.default_value[idx] = 0; loc.keyframe_insert('default_value', index=idx, frame=1)
    loc.default_value[idx] = -speed * nfr / FPS; loc.keyframe_insert('default_value', index=idx, frame=nfr + 1)
    for fc in (m.node_tree.animation_data.action.fcurves if hasattr(m.node_tree.animation_data.action, 'fcurves') else []):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    _linearize(m.node_tree)
    return m

def _linearize(idblock):
    ad = getattr(idblock, 'animation_data', None)
    if not ad or not ad.action: return
    act = ad.action
    fcs = []
    try: fcs = list(act.fcurves)
    except Exception:
        try:
            for layer in act.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags: fcs += list(cb.fcurves)
        except Exception: pass
    for fc in fcs:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def link(o):
    bpy.context.collection.objects.link(o); return o

def mesh_obj(name, verts, faces, m=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = link(bpy.data.objects.new(name, me))
    if m: o.data.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    return o

def box(name, c, s, m=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object
    o.name = name; o.scale = s
    if m: o.data.materials.append(m)
    return o

def cyl(name, c, r, d, m=None, rot=(0, 0, 0), v=8):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=c, rotation=rot); o = bpy.context.object
    o.name = name
    if m: o.data.materials.append(m)
    return o

def cone(name, c, r, d, m=None, v=6):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, depth=d, location=c); o = bpy.context.object
    o.name = name
    if m: o.data.materials.append(m)
    return o

def tube(name, pts, r, m, bevel_res=2, square=False):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], p[2], 1)
    cu.bevel_depth = r; cu.bevel_resolution = 0 if square else bevel_res
    cu.use_fill_caps = True
    o = link(bpy.data.objects.new(name, cu)); o.data.materials.append(m)
    return o

def grow(o, f0, f1, a=0.0, b=1.0):
    cu = o.data
    cu.bevel_factor_end = a; cu.keyframe_insert('bevel_factor_end', frame=f0)
    cu.bevel_factor_end = b; cu.keyframe_insert('bevel_factor_end', frame=f1)

def pop(o, f0, f1=None, s=None):
    s = s or tuple(o.scale); f1 = f1 or f0 + 8
    o.scale = (0.001, 0.001, 0.001); o.keyframe_insert('scale', frame=f0)
    o.scale = s; o.keyframe_insert('scale', frame=f1)

def hide_until(o, f):
    o.hide_render = True; o.keyframe_insert('hide_render', frame=max(1, f - 1))
    o.hide_render = False; o.keyframe_insert('hide_render', frame=f)

def hide_from(o, f):
    o.hide_render = False; o.keyframe_insert('hide_render', frame=max(1, f - 1))
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f)

def lowpoly_terrain(name, nx, ny, sx, sy, hfun, m, z0=0.0, seed=1):
    verts = []; faces = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = -sx / 2 + sx * i / nx; y = -sy / 2 + sy * j / ny
            jx = (random.Random(seed * 1000 + j * 97 + i).random() - 0.5) * sx / nx * 0.5 if 0 < i < nx else 0
            jy = (random.Random(seed * 7 + j * 31 + i * 13).random() - 0.5) * sy / ny * 0.5 if 0 < j < ny else 0
            verts.append((x + jx, y + jy, z0 + hfun(x + jx, y + jy)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; b = a + 1; c = a + nx + 2; d = a + nx + 1
            faces += [(a, b, c), (a, c, d)] if (i + j) % 2 else [(a, b, d), (b, c, d)]
    # skirt down to base
    base = len(verts)
    ring = [j * (nx + 1) + i for i in range(nx + 1) for j in [0]] + [j * (nx + 1) + nx for j in range(1, ny + 1)] + \
           [ny * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [j * (nx + 1) for j in range(ny - 1, 0, -1)]
    for k in ring:
        x, y, _ = verts[k]; verts.append((x, y, z0 - 0.25))
    n = len(ring)
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]; faces.append((a, base + k, base + (k + 1) % n, b))
    faces.append(tuple(base + k for k in range(n - 1, -1, -1)))
    return mesh_obj(name, verts, faces, m)

def floating_base(rx, ry, z=-0.25, h=0.5):
    b = box('base', (0, 0, z - h / 2), (rx, ry, h), mat('basem', CHAR, 0.6))
    rim = box('rim', (0, 0, z - 0.09), (rx + 0.12, ry + 0.12, 0.08), mat('rimm', BRASS, 0.3, metal=0.9))
    return b

def cam_iso(target=(0, 0, 0), scale=12.0, rot_z=45.0, tilt=58.0, ortho=True, dist=40):
    camd = bpy.data.cameras.new('cam'); cam = link(bpy.data.objects.new('cam', camd)); sc.camera = cam
    if ortho: camd.type = 'ORTHO'; camd.ortho_scale = scale
    else: camd.lens = 50
    camd.clip_end = 500
    rig = link(bpy.data.objects.new('rig', None)); cam.parent = rig
    cam.location = (0, 0, dist); cam.rotation_euler = (0, 0, 0)
    set_cam(cam, target, rot_z, tilt, dist)
    return cam

def set_cam(cam, target, rot_z, tilt, dist=40, frame=None):
    rig = cam.parent
    rig.location = target; rig.rotation_euler = (math.radians(tilt), 0, math.radians(rot_z))
    if frame is not None:
        rig.keyframe_insert('location', frame=frame); rig.keyframe_insert('rotation_euler', frame=frame)
        try: _linearize(rig)
        except Exception: pass

def lights(sun_rot=(50, 10, 35), e=3.2):
    s = bpy.data.lights.new('sun', 'SUN'); s.energy = e; s.angle = math.radians(8)
    o = link(bpy.data.objects.new('sun', s)); o.rotation_euler = tuple(math.radians(a) for a in sun_rot)
    f = bpy.data.lights.new('fill', 'SUN'); f.energy = 0.8; f.color = (0.7, 0.8, 1.0)
    o2 = link(bpy.data.objects.new('fill', f)); o2.rotation_euler = (math.radians(60), 0, math.radians(-140))

ANCH = {}
def anchor(name, loc, parent=None):
    e = link(bpy.data.objects.new('A_' + name, None)); e.location = loc
    if parent: e.parent = parent
    ANCH[name] = e; return e

def mountain_h(x, y, peak=2.4, rx=5.5, ry=3.6):
    d = (x / rx) ** 2 + (y / ry) ** 2
    h = peak * math.exp(-d * 2.2) + 0.35 * noise.noise(Vector((x * 0.6, y * 0.6, 3.1))) * math.exp(-d)
    return max(0.0, h)

NFR = 300

# ================= Kashagan scenes =================
ORANGE = (236, 120, 40); STEEL = (118, 124, 134); INCO = (215, 220, 228); ICEC = (225, 238, 250); SAND = (196, 176, 130)
OILC = (60, 38, 14); LIME = (214, 200, 160); HYD = (120, 230, 255); SULF = (240, 210, 60); MEMB = (18, 18, 20)
STRATA = [(150, 128, 98), (120, 104, 84), (172, 150, 112), (110, 96, 80), (160, 140, 104)]

def ico(name, c, r, m, sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=c); o = bpy.context.object
    o.name = name; o.data.materials.append(m); return o

def uvs(name, c, s, m, seg=24, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1, location=c); o = bpy.context.object
    o.name = name; o.scale = s; o.data.materials.append(m); return o

def keyloc(o, f, loc):
    o.location = loc; o.keyframe_insert('location', frame=f)

def keyrot(o, f, rot):
    o.rotation_euler = tuple(math.radians(a) for a in rot); o.keyframe_insert('rotation_euler', frame=f)

def keyemit(m, frames_vals):
    p = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f, v in frames_vals:
        p.default_value = v; p.keyframe_insert('default_value', frame=f)

def prism(name, prof, y0, y1, m):
    """extrude a closed x-z profile along y"""
    n = len(prof); verts = [(x, y0, z) for x, z in prof] + [(x, y1, z) for x, z in prof]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n; faces.append((i, j, n + j, n + i))
    return mesh_obj(name, verts, faces, m)

def sector_tube(name, r0, r1, a0, a1, x0, x1, m, n=40):
    verts = []; faces = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        for r in (r0, r1):
            for x in (x0, x1):
                verts.append((x, r * math.cos(a), r * math.sin(a)))
    def V(k, ri, xi): return k * 4 + ri * 2 + xi
    for k in range(n):
        for ri in (0, 1):  # inner/outer surface
            faces.append((V(k, ri, 0), V(k + 1, ri, 0), V(k + 1, ri, 1), V(k, ri, 1)))
        for xi in (0, 1):  # end rings
            faces.append((V(k, 0, xi), V(k, 1, xi), V(k + 1, 1, xi), V(k + 1, 0, xi)))
    for k in (0, n):  # cut faces
        faces.append((V(k, 0, 0), V(k, 0, 1), V(k, 1, 1), V(k, 1, 0)))
    o = mesh_obj(name, verts, faces, m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def scene_reef():
    global NFR; NFR = 450
    floating_base(12.4, 4.4, z=-6.3)
    # translucent strata
    zt = 0.0; th = [0.9, 1.2, 1.0, 1.3, 1.6]
    for i, t in enumerate(th):
        m = mat(f'str{i}', STRATA[i], 0.9, alpha=1.0); key_alpha(m, [(1, 1.0), (40, 1.0), (90, 0.28)])
        box(f'strat{i}', (0, 0, zt - t / 2), (12, 4, t), m); zt -= t
    water = box('water', (0, 0, 0.25), (12, 4, 0.5), mat('wat', WATER, 0.1, alpha=0.55))
    # reef dome + oil column
    rm_ = mat('reefm', LIME, 0.85, alpha=1.0); key_alpha(rm_, [(1, 1.0), (150, 1.0), (185, 0.4)])
    reef = uvs('reef', (0, 0, -5.2), (4.6, 1.7, 2.6), rm_); hide_until(reef, 95); pop(reef, 95, 125)
    oil = uvs('oil', (0, 0, -5.0), (3.6, 1.45, 1.9), mat('oilm', OILC, 0.4, emit=0.6, ecol=(140, 80, 20)))
    hide_until(oil, 160); oil.scale = (3.6, 1.45, 0.01); oil.keyframe_insert('scale', frame=160); oil.scale = (3.6, 1.45, 1.9); oil.keyframe_insert('scale', frame=215)
    # island + derrick on top, well grows down
    isl = box('isl', (0.6, 0, 0.6), (1.4, 1.2, 0.4), mat('islm', SAND, 0.9)); hide_until(isl, 230); pop(isl, 230, 245)
    der = cone('der', (0.6, 0, 1.25), 0.25, 0.9, mat('derm', ORANGE, 0.5), v=4); hide_until(der, 240); pop(der, 240, 252)
    well = tube('well', [(0.6, 0, 0.8), (0.6, 0, -3.0)], 0.06, mat('wellm', BRASS, 0.3, emit=1.5, metal=0.8)); hide_until(well, 255); grow(well, 255, 330)
    anchor('water', (-4.5, -2.0, 0.3)); anchor('reef', (-3.6, -1.2, -5.0)); anchor('oil', (1.6, -1.3, -4.2)); anchor('island', (0.6, -0.6, 0.8)); anchor('top', (0.6, -0.4, -3.0))
    lights((55, 0, 25), 3.2)
    cam = cam_iso((0, 0, -2.6), 13.5, 18, 72)
    set_cam(cam, (0, 0, -2.6), 12, 74, frame=1); set_cam(cam, (0, 0, -2.6), 30, 68, frame=NFR); _linearize(cam.parent)

def scene_islandx():
    global NFR; NFR = 540
    random.seed(4)
    floating_base(17, 6.4, z=-0.35)
    box('seabed', (0, 0, -0.15), (17, 6.2, 0.3), mat('sb', SAND, 0.95))
    sea = box('sea', (0, 0, 0.45), (17, 6.2, 0.9), mat('seam', WATER, 0.1, alpha=0.45))
    # membrane under the island
    mem = box('membrane', (0, 0, 0.03), (8.6, 5.0, 0.06), mat('memm', MEMB, 0.4)); hide_until(mem, 40); pop(mem, 40, 70)
    core = prism('core', [(-4, 0.06), (4, 0.06), (2.9, 1.6), (-2.9, 1.6)], -2.4, 2.4, mat('corem', LIME, 0.9))
    hide_until(core, 80); core.scale = (1, 1, 0.01); core.keyframe_insert('scale', frame=80); core.scale = (1, 1, 1); core.keyframe_insert('scale', frame=140)
    arm = mat('arm', (128, 120, 110), 0.9); k = 0
    for side in (-1, 1):
        for j in range(9):
            for i in range(4):
                u = (i + 0.5) / 4; x = side * (4.05 - 1.1 * u); z = 0.15 + 1.45 * u; y = -2.2 + 4.4 * (j + random.random() * 0.3) / 9
                r = ico(f'arm{k}', (x + side * 0.12, y, z), 0.24 + random.random() * 0.08, arm); r.rotation_euler = (random.random(), random.random(), random.random())
                hide_until(r, 150 + k // 3); pop(r, 150 + k // 3, 158 + k // 3); k += 1
    # ice-barrier mounds
    for side in (-1, 1):
        md = prism(f'mound{side}', [(side * 5.0 - 1.0, 0.0), (side * 5.0 + 1.0, 0.0), (side * 5.0 + 0.35, 1.25), (side * 5.0 - 0.35, 1.25)], -2.4, 2.4, mat(f'mdm{side}', (140, 132, 120), 0.9))
        hide_until(md, 215); md.scale = (1, 1, 0.01); md.keyframe_insert('scale', frame=215); md.scale = (1, 1, 1); md.keyframe_insert('scale', frame=255)
    # equipment
    for i in range(5):
        r = box(f'rack{i}', (-1.8 + 0.9 * i, 0.4, 1.95), (0.7, 2.6, 0.12), mat(f'rk{i}', ORANGE, 0.6)); hide_until(r, 260 + 4 * i); pop(r, 260 + 4 * i, 270 + 4 * i)
        for yy in (-0.8, 1.6):
            lg = box(f'leg{i}{yy}', (-1.8 + 0.9 * i, yy, 1.78), (0.06, 0.06, 0.36), mat(f'lg{i}{yy}', STEEL, 0.5)); hide_until(lg, 258)
    der = cone('der', (1.9, -1.4, 2.3), 0.35, 1.4, mat('derm', ORANGE, 0.5), v=4); hide_until(der, 280); pop(der, 280, 292)
    # ice floes from the left: slide, hit the mound, ride up and pile
    icem = mat('icem', ICEC, 0.35)
    for i in range(10):
        y = -2.0 + (i % 5) * 0.95 + random.random() * 0.2
        p = box(f'ice{i}', (-9.5, y, 0.93), (1.3 + random.random() * 0.5, 0.85, 0.12), icem)
        f0 = 300 + (i // 5) * 70 + (i % 5) * 6
        hide_until(p, f0); keyloc(p, f0, (-9.5 - (i // 5) * 0.6, y, 0.93)); keyrot(p, f0, (0, 0, 0))
        keyloc(p, f0 + 70, (-6.4, y, 0.93)); keyrot(p, f0 + 70, (0, 0, 0))
        top = 0.95 + 0.55 * (i // 5) + random.random() * 0.2
        keyloc(p, f0 + 110, (-5.7 + random.random() * 0.4, y, top + 0.25)); keyrot(p, f0 + 110, (random.uniform(-12, 12), random.uniform(25, 40), 0))
    anchor('core', (0, -2.4, 0.8)); anchor('armour', (3.5, -2.3, 0.7)); anchor('membrane', (-3.6, -2.5, 0.04)); anchor('mound', (-5.0, -2.4, 1.1)); anchor('ice', (-6.0, -1.0, 1.3)); anchor('rack', (0, -0.8, 2.0))
    lights((50, 0, 30), 3.2)
    cam = cam_iso((0, 0, 0.6), 15.5, 10, 70)
    set_cam(cam, (0, 0, 0.6), 6, 72, frame=1); set_cam(cam, (-1.2, 0, 0.6), 24, 66, frame=NFR); _linearize(cam.parent)

def island_d(cx, cy, s=1.0, f0=1):
    box('D', (cx, cy, 0.05), (3.6 * s, 2.4 * s, 0.3), mat('Dm', SAND, 0.9))
    mm = mat('Dmd', (140, 132, 120), 0.9)
    for k in range(28):
        a = 2 * math.pi * k / 28; x = cx + 2.2 * s * math.cos(a); y = cy + 1.6 * s * math.sin(a)
        b = box(f'Dmd{k}', (x, y, 0.08), (0.5 * s, 0.5 * s, 0.32), mm); b.rotation_euler = (0, 0, a)
    for i in range(6):
        r = box(f'Drack{i}', (cx - 1.2 * s + 0.48 * s * i, cy + 0.2 * s, 0.42), (0.3 * s, 1.6 * s, 0.1), mat(f'Drk{i}', ORANGE, 0.6)); pop(r, f0 + 10 + 4 * i)
    for i in range(12):
        w = cyl(f'Dwell{i}', (cx + 0.9 * s + 0.22 * s * (i % 3), cy - 0.9 * s + 0.2 * s * (i // 3), 0.3), 0.05 * s, 0.25, mat(f'Dw{i}', (230, 230, 225), 0.5)); pop(w, f0 + 30 + i * 2)
    for i in range(3):
        g = box(f'Dgen{i}', (cx - 1.3 * s + 0.5 * s * i, cy - 0.85 * s, 0.38), (0.4 * s, 0.35 * s, 0.35 * s), mat(f'Dg{i}', (90, 110, 130), 0.5)); pop(g, f0 + 50 + 3 * i)
    fl = cyl('Dflare', (cx - 1.5 * s, cy + 1.0 * s, 1.0), 0.04, 1.6, mat('Dfl', STEEL, 0.5)); pop(fl, f0 + 60)
    tip = ico('Dtip', (cx - 1.5 * s, cy + 1.0 * s, 1.85), 0.12, mat('Dtipm', EMBER, 0.5, emit=8)); pop(tip, f0 + 66)
    barge = box('barge', (cx, cy + 2.4 * s, 0.05), (2.0 * s, 0.6 * s, 0.25), mat('bg', WHITE, 0.6))
    box('bargeh', (cx - 0.3 * s, cy + 2.4 * s, 0.32), (1.0 * s, 0.45 * s, 0.3), mat('bgh', (200, 205, 210), 0.6))

def scene_complex():
    global NFR; NFR = 600
    random.seed(5)
    box('sea', (0, 0, -0.12), (18, 11, 0.1), mat('seam', SEA, 0.25)); floating_base(18, 11, z=-0.17)
    island_d(-3.5, 0.5, 1.0, 20)
    sats = [(-7.0, 3.6), (-6.6, -3.4), (-0.8, 3.8)]
    pm = mat('pipe', (70, 70, 74), 0.5)
    for i, (x, y) in enumerate(sats):
        s = box(f'sat{i}', (x, y, 0.0), (1.1, 0.9, 0.24), mat(f'sm{i}', SAND, 0.9)); hide_until(s, 100 + 15 * i); pop(s, 100 + 15 * i, 115 + 15 * i)
        d = cone(f'satd{i}', (x, y, 0.55), 0.18, 0.8, mat(f'sd{i}', ORANGE, 0.5), v=4); hide_until(d, 110 + 15 * i); pop(d, 110 + 15 * i)
        p = tube(f'flow{i}', [(x, y, -0.04), (-3.5, 0.5, -0.04)], 0.06, flowmat(f'ff{i}', (60, 40, 20), axis='X', speed=0.8, nfr=NFR, strength=3))
        hide_until(p, 170 + 15 * i); grow(p, 170 + 15 * i, 230 + 15 * i)
    # shore + Bolashak plant on the right
    box('shore', (7.6, 0, 0.0), (2.8, 11, 0.26), mat('shm', (176, 160, 118), 0.95))
    for i in range(6):
        t = cyl(f'tank{i}', (7.0 + 0.6 * (i % 2), -2.2 + 0.9 * (i // 2), 0.38), 0.24, 0.5, mat(f'tk{i}', (225, 225, 220), 0.5), v=16); hide_until(t, 300); pop(t, 300 + 4 * i)
    for i in range(3):
        c = box(f'plant{i}', (7.6, 1.2 + 0.8 * i, 0.45), (1.4, 0.5, 0.5), mat(f'pl{i}', (100, 120, 140), 0.5)); hide_until(c, 312); pop(c, 312 + 4 * i)
    oilf = flowmat('oilf', (90, 60, 25), axis='X', speed=1.0, nfr=NFR, strength=3); gasf = flowmat('gasf', (220, 200, 60), axis='X', speed=1.0, nfr=NFR, strength=3)
    l1 = tube('line_oil', [(-1.8, 0.3, -0.04), (2.0, -0.4, -0.04), (6.3, 0.0, -0.04)], 0.07, oilf); hide_until(l1, 360); grow(l1, 360, 470)
    l2 = tube('line_gas', [(-1.8, 0.8, -0.04), (2.0, 0.4, -0.04), (6.3, 0.9, -0.04)], 0.07, gasf); hide_until(l2, 375); grow(l2, 375, 485)
    icem = mat('ice', ICEC, 0.4)
    for i in range(14):
        x = random.uniform(-8.5, 5.5); y = random.uniform(-5.2, 5.2)
        if abs(x + 3.5) < 3 and abs(y - 0.5) < 2.6: continue
        p = box(f'floe{i}', (x, y, -0.05), (random.uniform(0.4, 1.1), random.uniform(0.3, 0.8), 0.05), icem); p.rotation_euler = (0, 0, random.random() * 3)
        keyloc(p, 1, (x, y, -0.05)); keyloc(p, NFR, (x + 0.8, y - 0.3, -0.05))
    anchor('D', (-3.5, -0.8, 0.6)); anchor('sat', (-6.6, -3.4, 0.6)); anchor('flare', (-5.0, 1.5, 1.85)); anchor('lines', (2.0, 0.2, 0.0)); anchor('plant', (7.3, -1.2, 0.6)); anchor('barge', (-3.5, 2.9, 0.3))
    lights((50, 0, 35), 3.2)
    cam = cam_iso((-1.0, 0, 0), 15.0, 30, 55)
    set_cam(cam, (-3.0, 0.4, 0), 22, 56, frame=1); set_cam(cam, (0.0, 0, 0), 40, 52, frame=NFR); _linearize(cam.parent)

def scene_ssc():
    global NFR; NFR = 510
    random.seed(7)
    stm = mat('steel', STEEL, 0.45, metal=0.6, alpha=1.0); key_alpha(stm, [(1, 1.0), (70, 1.0), (110, 0.45)])
    box('wall', (0, 0, -0.8), (7, 3.4, 1.6), stm)
    weld = cyl('weld', (0, 0, 0.0), 0.45, 3.4, mat('weldm', (150, 140, 128), 0.6, metal=0.5), rot=(math.radians(90), 0, 0), v=16)
    weld.scale = (1, 1, 1); weld.location.z = -0.25
    hz = mat('hard', (200, 40, 30), 0.5, emit=0.0, ecol=(255, 60, 30), alpha=1.0); keyemit(hz, [(1, 0.0), (150, 0.0), (190, 1.2)])
    key_alpha(hz, [(1, 0.0), (150, 0.0), (175, 0.85)])
    box('hardzone', (0.75, 0, -0.55), (0.45, 3.3, 0.9), hz)
    film = box('film', (0, 0, 0.12), (7, 3.4, 0.24), mat('filmm', WATER, 0.1, alpha=0.45)); hide_until(film, 20)
    # H2S molecules in the film
    sm = mat('S', SULF, 0.4); hm = mat('Hm', (240, 240, 240), 0.4)
    for i in range(10):
        x = random.uniform(-3.2, 3.2); y = random.uniform(-1.5, 1.5)
        s = ico(f'h2s{i}', (x, y, 0.15), 0.1, sm); hide_until(s, 25 + i * 3)
        for j, dx in enumerate((-0.11, 0.11)):
            h = ico(f'h2sH{i}{j}', (dx, 0, 0.06), 0.06, hm); h.parent = s
        keyloc(s, 25, (x, y, 0.15)); keyloc(s, NFR, (x + random.uniform(-0.6, 0.6), y + random.uniform(-0.4, 0.4), 0.15))
    # hydrogen atoms migrate into the steel and gather at the hard zone
    am = mat('atom', HYD, 0.3, emit=5)
    for i in range(26):
        x = random.uniform(-3.0, 3.0); y = random.uniform(-1.4, 1.4)
        a = ico(f'H{i}', (x, y, 0.02), 0.06, am, sub=2); f0 = 120 + i * 4
        hide_until(a, f0); keyloc(a, f0, (x, y, 0.02))
        mid = (x * 0.5 + 0.35, y * 0.8, -0.3); keyloc(a, f0 + 60, mid)
        keyloc(a, f0 + 130, (0.75 + random.uniform(-0.18, 0.18), y * 0.9, -0.55 + random.uniform(-0.35, 0.35)))
    # crack: dark jagged sheet that grows down from the surface through the hard zone
    pts = []; zz = 0.0; xx = 0.75
    for k in range(9):
        pts.append((xx, zz)); zz -= 0.18; xx += random.uniform(-0.08, 0.08)
    prof = [(x - 0.03, z) for x, z in pts] + [(x + 0.03, z) for x, z in reversed(pts)]
    cr = prism('crack', prof, -1.6, 1.6, mat('crk', (10, 10, 12), 0.9, emit=1.2, ecol=(255, 80, 30)))
    hide_until(cr, 360); cr.scale = (1, 1, 0.01); cr.keyframe_insert('scale', frame=360); cr.scale = (1, 1, 1); cr.keyframe_insert('scale', frame=450)
    anchor('film', (-2.6, -1.7, 0.2)); anchor('h2s', (-1.2, -0.8, 0.18)); anchor('atoms', (-0.3, -1.4, -0.3)); anchor('hard', (0.75, -1.7, -0.55)); anchor('weld', (0, -1.7, 0.15)); anchor('crack', (0.75, -1.65, -0.6))
    lights((55, 0, 20), 3.0)
    cam = cam_iso((0, 0, -0.5), 6.6, 8, 68)
    set_cam(cam, (-0.4, 0, -0.4), 4, 70, frame=1); set_cam(cam, (0.5, 0, -0.5), 22, 64, frame=NFR); _linearize(cam.parent)

def scene_weld():
    global NFR; NFR = 390
    stm = mat('steel', STEEL, 0.4, metal=0.7)
    sector_tube('pipeL', 0.82, 1.0, 40, 400, -4.0, -0.06, stm)
    sector_tube('pipeR', 0.82, 1.0, 40, 400, 0.06, 4.0, stm)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.1, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    wr = bpy.context.object; wr.name = 'weldring'; wr.data.materials.append(mat('wrm', (150, 140, 128), 0.6, metal=0.5))
    hz = mat('haz', (120, 60, 40), 0.5, emit=0.0, ecol=(255, 120, 30))
    keyemit(hz, [(1, 0.0), (60, 0.0), (100, 4.0), (170, 1.2), (230, 0.6)])
    for sx in (-1, 1):
        sector_tube(f'haz{sx}', 0.815, 1.005, 40, 400, sx * 0.06, sx * 0.45, hz)
    am = mat('arrow', EMBER, 0.4, emit=4)
    for sx in (-1, 1):
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            sh = cyl(f'ash{sx}{k}', (sx * 2.3, 1.35 * math.cos(a), 1.35 * math.sin(a)), 0.05, 1.3, am, rot=(0, math.radians(90), 0))
            hd = cone(f'ahd{sx}{k}', (sx * 3.05, 1.35 * math.cos(a), 1.35 * math.sin(a)), 0.14, 0.3, am, v=12)
            hd.rotation_euler = (0, math.radians(90 * sx), 0)
            for o in (sh, hd): hide_until(o, 240 + k * 4); pop(o, 240 + k * 4, 254 + k * 4)
    anchor('weld', (0, -0.2, 1.1)); anchor('haz', (0.3, 0.6, 0.85)); anchor('stress', (2.6, 1.0, -0.7))
    lights((55, 0, 30), 3.2)
    cam = cam_iso((0, 0, 0), 7.5, 20, 62)
    set_cam(cam, (0, 0, 0), 15, 64, frame=1); set_cam(cam, (0, 0, 0), 45, 58, frame=NFR); _linearize(cam.parent)

def scene_clad():
    global NFR; NFR = 450
    random.seed(11)
    stm = mat('steel', STEEL, 0.45, metal=0.6)
    out = sector_tube('carbon', 0.86, 1.2, 140, 400, -3.2, 3.2, stm); hide_until(out, 1); pop(out, 1, 30)
    inc = sector_tube('inconel', 0.70, 0.86, 140, 400, -3.2, 3.2, mat('inc', INCO, 0.12, metal=1.0, emit=0.35, ecol=(200, 225, 255)))
    hide_until(inc, 90); keyloc(inc, 90, (-9.5, 0, 0)); keyloc(inc, 180, (0, 0, 0))
    gas = cyl('gas', (0, 0, 0), 0.5, 6.4, flowmat('gasf', (210, 200, 70), axis='Z', speed=1.2, nfr=NFR, scale=0.8, strength=1.6), rot=(0, math.radians(90), 0), v=32)
    gm = gas.data.materials[0]
    hide_until(gas, 200)
    am = mat('atom', HYD, 0.3, emit=5)
    for i in range(16):
        x = random.uniform(-2.6, 2.4); ang = random.uniform(math.radians(150), math.radians(390))
        a = ico(f'H{i}', (x, 0, 0), 0.06, am, sub=2); f0 = 240 + i * 9
        hide_until(a, f0); keyloc(a, f0, (x, 0.2 * math.cos(ang), 0.2 * math.sin(ang)))
        keyloc(a, f0 + 25, (x + 0.2, 0.66 * math.cos(ang), 0.66 * math.sin(ang)))
        keyloc(a, f0 + 50, (x + 0.4, 0.25 * math.cos(ang + 0.6), 0.25 * math.sin(ang + 0.6)))
        hide_from(a, f0 + 52)
    anchor('carbon', (1.0, 1.03 * math.cos(math.radians(140)), 1.03 * math.sin(math.radians(140)))); anchor('inconel', (-0.8, 0.82 * math.cos(math.radians(40)), 0.82 * math.sin(math.radians(40)))); anchor('gas', (2.5, 0.0, -0.3))
    lights((50, 0, 30), 3.2)
    cam = cam_iso((0, 0, 0), 8.5, 20, 50)
    set_cam(cam, (-0.3, 0, 0), 14, 48, frame=1); set_cam(cam, (0.3, 0, 0), 34, 44, frame=NFR); _linearize(cam.parent)

def scene_lines():
    global NFR; NFR = 450
    floating_base(18, 8, z=-0.65)
    box('seabed', (0, 0, -0.45), (18, 8, 0.3), mat('sb', SAND, 0.95))
    box('sea', (0, 0, -0.1), (18, 8, 0.4), mat('seam', WATER, 0.1, alpha=0.4))
    box('D', (-7.0, 0, 0.1), (2.6, 2.6, 0.5), mat('Dm', SAND, 0.9))
    for i in range(4):
        r = box(f'rk{i}', (-7.6 + 0.4 * i, 0, 0.45), (0.25, 1.8, 0.1), mat(f'rkm{i}', ORANGE, 0.6))
    box('shore', (8.0, 0, 0.0), (2.4, 8, 0.4), mat('shm', (176, 160, 118), 0.95))
    for i in range(4):
        cyl(f'tank{i}', (7.6 + 0.7 * (i % 2), -1.0 + 1.2 * (i // 2), 0.45), 0.28, 0.5, mat(f'tk{i}', (225, 225, 220), 0.5), v=16)
    old = mat('old', (150, 60, 50), 0.6, alpha=1.0); key_alpha(old, [(1, 1.0), (80, 1.0), (120, 0.0)])
    for k, y in enumerate((-0.35, 0.35)):
        o = tube(f'old{k}', [(-5.7, y, -0.27), (6.8, y, -0.27)], 0.08, old); hide_from(o, 122)
    newm = mat('new', INCO, 0.2, metal=1.0, emit=0.4, ecol=(200, 220, 255))
    for k, y in enumerate((-0.35, 0.35)):
        n = tube(f'new{k}', [(-5.7, y, -0.27), (6.8, y, -0.27)], 0.08, newm); hide_until(n, 150 + 10 * k); grow(n, 150 + 10 * k, 400 + 10 * k)
    bg = box('layb', (-5.7, 1.2, 0.12), (1.8, 0.6, 0.25), mat('lb', (230, 230, 225), 0.6))
    cr = box('laybc', (-5.9, 1.2, 0.5), (0.12, 0.12, 0.7), mat('lbc', ORANGE, 0.5)); cr.parent = bg; cr.location = (-0.2, 0, 0.38)
    hide_until(bg, 140); keyloc(bg, 150, (-5.7, 1.2, 0.12)); keyloc(bg, 410, (6.6, 1.2, 0.12))
    anchor('D', (-7.0, -1.3, 0.4)); anchor('plant', (8.0, -1.6, 0.5)); anchor('lines', (0.5, 0.0, -0.27)); anchor('barge', (-5.7, 1.2, 0.5))
    lights((55, 0, 30), 3.2)
    cam = cam_iso((0, 0, 0), 18.5, 12, 55)
    set_cam(cam, (-0.5, 0, 0), 8, 56, frame=1); set_cam(cam, (0.5, 0, 0), 24, 50, frame=NFR); _linearize(cam.parent)

SCENES = dict(reef=scene_reef, islandx=scene_islandx, complex=scene_complex, ssc=scene_ssc, weld=scene_weld, clad=scene_clad, lines=scene_lines)
SCENES[SCENE]()
for ob in bpy.data.objects:
    for idb in (ob, ob.data):
        try: _linearize(idb)
        except Exception: pass
sc.frame_start = 1; sc.frame_end = NFR
if FE == 0: FE = NFR
cam = sc.camera
track = {}
for f in range(1, NFR + 1):
    sc.frame_set(f)
    track[str(f)] = {k: [round(v.x, 4), round(1 - v.y, 4), round(v.z, 3)] for k, e in ANCH.items() for v in [world_to_camera_view(sc, cam, e.matrix_world.translation)]}
json.dump(track, open(os.path.join(OUT, f'track_{SCENE}.json'), 'w'))
print('NFR', NFR, flush=True)
if STILLS:
    for f in [int(x) for x in STILLS.split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f'{SCENE}_still_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
else:
    sc.frame_start, sc.frame_end = FS, FE
    sc.render.filepath = os.path.join(OUT, SCENE, 'f_')
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
print('DONE', SCENE, flush=True)
