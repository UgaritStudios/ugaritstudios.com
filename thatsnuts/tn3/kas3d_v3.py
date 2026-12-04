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

# ===== v3 scenes (appended into kas3d.py by build_v3.py) =====
GREY = (150, 154, 160); GLASS = (210, 230, 240); PINK = (236, 150, 170); YEL = (240, 214, 80); GREENG = (140, 200, 60)
RED = (220, 56, 44); WOOD = (214, 170, 110); ROOFC = (176, 70, 48); WALL = (236, 228, 210)

def annulus(name, r0, r1, y0, y1, m, n=40):
    """ring (pipe wall) along y: inner r0, outer r1"""
    verts = []; faces = []
    for k in range(n):
        a = 2 * math.pi * k / n
        for r in (r0, r1):
            for y in (y0, y1):
                verts.append((r * math.cos(a), y, r * math.sin(a)))
    def V(k, ri, yi): return (k % n) * 4 + ri * 2 + yi
    for k in range(n):
        for ri in (0, 1): faces.append((V(k, ri, 0), V(k + 1, ri, 0), V(k + 1, ri, 1), V(k, ri, 1)))
        for yi in (0, 1): faces.append((V(k, 0, yi), V(k, 1, yi), V(k + 1, 1, yi), V(k + 1, 0, yi)))
    o = mesh_obj(name, verts, faces, m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def sea_slab(w, d, z=0.0, h=0.3, alpha=0.5, name='sea'):
    return box(name, (0, 0, z), (w, d, h), mat(name + 'm', WATER, 0.1, alpha=alpha))

def house(cx, cy, z0, s=1.0, f0=1):
    parts = [box('hw', (cx, cy, z0 + 0.55 * s), (1.0 * s, 0.8 * s, 1.1 * s), mat('hwm', WALL, 0.8)),
             prism('hr', [(-0.62 * s, 0), (0.62 * s, 0), (0, 0.5 * s)], -0.5 * s, 0.5 * s, mat('hrm', ROOFC, 0.8))]
    parts[1].location = (cx, cy, z0 + 1.1 * s)
    for k in (0.35, 0.8):
        parts.append(box('win', (cx, cy - 0.41 * s, z0 + k * s), (0.2 * s, 0.02, 0.22 * s), mat('winm', (80, 120, 170), 0.2)))
    for o in parts: hide_until(o, f0); pop(o, f0, f0 + 10)
    return parts

def jacket_platform(cx, cy, z0, h, f0=1):
    steel = mat('jk', ORANGE, 0.5); os_ = []
    for sx in (-0.9, 0.9):
        for sy in (-0.9, 0.9):
            os_.append(cyl('leg', (cx + sx, cy + sy, z0 + h / 2), 0.09, h, steel, v=8))
    os_.append(box('deck', (cx, cy, z0 + h + 0.15), (2.4, 2.4, 0.3), mat('dk', STEEL, 0.5)))
    os_.append(box('cab', (cx + 0.5, cy, z0 + h + 0.55), (0.7, 0.8, 0.5), mat('cb', WHITE, 0.6)))
    for o in os_: hide_until(o, f0); pop(o, f0, f0 + 12)
    return os_

def bobbing(o, f0, f1, base, amp=0.05, step=18):
    for f in range(f0, f1, step):
        keyloc(o, f, (base[0], base[1], base[2] + amp * math.sin(f * 0.37)))

# -------- 1. Caspian map: Atyrau, helicopter route, Kashagan islands, pipelines to the onshore plant --------
def scene_caspian():
    global NFR; NFR = 600
    random.seed(11)
    floating_base(17, 9.6, z=-0.3)
    box('seabed', (0, 0, -0.15), (17, 9.5, 0.2), mat('sbm', SAND, 0.95))
    sea_slab(17, 9.5, z=0.05, h=0.3, alpha=0.5)
    landm = mat('landm', (176, 160, 118), 0.95)
    for i in range(17):
        x = -8.0 + i; edge = 2.5 + 0.45 * math.sin(i * 0.62) + 0.25 * math.sin(i * 1.7)
        box(f'land{i}', (x, (edge + 4.75) / 2, 0.12), (1.0, 4.75 - edge, 0.5), landm)
    box('ural', (-5.5, 3.7, 0.4), (0.22, 2.2, 0.06), mat('uralm', WATER, 0.1, emit=0.4))
    # Atyrau city
    for i in range(9):
        box(f'city{i}', (-5.9 + 0.22 * (i % 3), 3.05 + 0.22 * (i // 3), 0.5 + 0.08 * (i % 4)), (0.17, 0.17, 0.2 + 0.1 * (i % 4)), mat(f'cm{i}', (230, 226, 214), 0.7))
    # Bolashak onshore plant
    for i in range(4):
        cyl(f'tank{i}', (-1.9 + 0.38 * (i % 2), 2.95 + 0.38 * (i // 2), 0.55), 0.15, 0.4, mat(f'tkm{i}', (230, 230, 225), 0.5), v=16)
    box('plantpad', (-1.75, 3.1, 0.38), (1.1, 0.9, 0.06), mat('ppad', (120, 112, 96), 0.9))
    # helicopter route (dotted) Atyrau -> Island D, with a helicopter
    A = (-5.5, 2.6); D = (3.0, -1.6)
    hm = mat('hel', ORANGE, 0.4, emit=1.2, ecol=(255, 150, 40))
    for k in range(18):
        u = k / 17.0; p = box(f'dot{k}', (A[0] + (D[0] - A[0]) * u, A[1] + (D[1] - A[1]) * u, 0.55), (0.12, 0.12, 0.06), hm)
        hide_until(p, 20 + k * 6)
    heli = box('heli', (A[0], A[1], 0.9), (0.45, 0.2, 0.18), mat('helm', (240, 240, 235), 0.4))
    rot = box('rotor', (0, 0, 0.14), (0.7, 0.04, 0.02), mat('rotm', (50, 50, 55), 0.5)); rot.parent = heli
    for f in range(1, 130, 2): rot.rotation_euler = (0, 0, f * 1.5); rot.keyframe_insert('rotation_euler', frame=f)
    heli.rotation_euler = (0, 0, math.atan2(D[1] - A[1], D[0] - A[0]))
    hide_until(heli, 10); keyloc(heli, 10, (A[0], A[1], 0.9)); keyloc(heli, 130, (D[0] - 0.4, D[1] + 0.25, 0.9))
    # islands appear: hub D first, then satellites
    def isl(name, c, rx, ry, f0, col=SAND, emit=0.0):
        m = mat(name + 'm', col, 0.9, emit=emit, ecol=(255, 200, 80))
        o = cyl(name, (c[0], c[1], 0.3), 1.0, 0.45, m, v=10); o.scale = (rx, ry, 1); hide_until(o, f0); pop(o, f0, f0 + 14, (rx, ry, 1))
        return o
    d_m = isl('islD', D, 1.4, 0.95, 150, col=(205, 150, 70), emit=0.3)
    keyemit(d_m.data.materials[0], [(150, 0.0), (190, 0.9), (230, 0.3), (330, 0.9), (360, 0.3)])
    sats = [('sat1', (1.2, -0.3), 0.7, 0.5, 175), ('sat2', (4.8, -0.4), 0.65, 0.48, 185), ('sat3', (4.2, -3.0), 0.7, 0.5, 195), ('sat4', (1.6, -2.9), 0.6, 0.45, 205)]
    for n, c, rx, ry, f0 in sats: isl(n, c, rx, ry, f0)
    # rig on D
    der = cone('derD', (D[0] - 0.2, D[1], 0.75), 0.18, 0.7, mat('derm', ORANGE, 0.5), v=4); hide_until(der, 215); pop(der, 215, 227)
    box('rackD', (D[0] + 0.25, D[1], 0.6), (0.5, 0.2, 0.08), mat('rkm', ORANGE, 0.6)); 
    # two pipelines D -> plant on shore (oil + gas)
    om = mat('oilp', (255, 120, 40), 0.3, emit=1.0, ecol=(255, 140, 40)); gm = mat('gasp', (130, 210, 255), 0.3, emit=1.0, ecol=(150, 220, 255))
    P = (-1.75, 2.95)
    for k, (m, off) in enumerate(((om, -0.09), (gm, 0.09))):
        pts = [(D[0] - 0.9, D[1] + off, 0.2), (D[0] - 2.2, D[1] + 0.9 + off, 0.2), (P[0] + 0.6, P[1] - 1.8 + off, 0.2), (P[0] + off, P[1] - 0.45, 0.35)]
        t = tube(f'pipe{k}', pts, 0.045, m); hide_until(t, 280 + 12 * k); grow(t, 280 + 12 * k, 440 + 12 * k)
    # tanker leaving the coast later (export)
    tk = box('tanker', (P[0] + 0.1, P[1] - 0.8, 0.28), (0.9, 0.28, 0.18), mat('tkr', (60, 70, 90), 0.5)); hide_until(tk, 470)
    keyloc(tk, 470, (P[0] + 0.1, P[1] - 0.8, 0.28)); keyloc(tk, 600, (P[0] + 5.2, P[1] - 4.3, 0.28)); tk.rotation_euler = (0, 0, -0.5)
    anchor('atyrau', (-5.9, 2.6, 0.5)); anchor('D', (D[0], D[1] - 0.9, 0.3)); anchor('sat', (4.6, -1.0, 0.3)); anchor('sat2', (1.7, -3.2, 0.3))
    anchor('plant', (-1.75, 2.5, 0.5)); anchor('route', (-1.2, 0.5, 0.55)); anchor('lines', (-0.4, 0.7, 0.3)); anchor('tanker', (P[0] + 2.7, P[1] - 2.6, 0.3))
    lights((52, 0, 28), 3.2)
    cam = cam_iso((-0.2, 0.2, 0), 14.0, 6, 56)
    set_cam(cam, (-1.6, 1.2, 0), 2, 58, frame=1); set_cam(cam, (0.8, -0.9, 0), 12, 54, frame=200); set_cam(cam, (0.4, -0.2, 0), 14, 54, frame=330); set_cam(cam, (-1.2, 0.6, 0), 8, 56, frame=NFR); _linearize(cam.parent)

# -------- 2. shallow vs deep: house, jacket platform, barge that grounds --------
def scene_shallow():
    global NFR; NFR = 420
    floating_base(19, 5.0, z=-6.9)
    sea = box('sea', (0, 0, -3.1), (18.5, 4.6, 6.2), mat('seam', WATER, 0.1, alpha=0.38))
    sandm = mat('sandm', SAND, 0.95)
    prism('seabed', [(-9.2, -6.8), (-9.2, -6.0), (-1.0, -6.0), (2.0, -1.25), (9.2, -1.25), (9.2, -6.8)], -2.3, 2.3, sandm)
    # depth ruler on the shallow side (3 m and 9 m ticks; 1 m = 0.17 units)
    rm = mat('rulem', WHITE, 0.4, emit=0.8)
    box('ruler', (8.0, -2.35, -0.75), (0.07, 0.07, 1.5), rm)
    for z, lab in ((-0.51, '3'), (-0.97, '6'), (-1.25, '9')): box('tick' + lab, (8.0, -2.35, z), (0.35, 0.06, 0.05), rm)
    hs = house(5.2, 0.0, -1.25, 1.05, f0=20)
    deep = jacket_platform(-6.0, 0.0, -6.0, 6.0, f0=170)
    barge = box('barge', (-2.0, 0.0, -0.5), (3.0, 1.7, 1.7), mat('bgm', (200, 60, 50), 0.6))
    cabin = box('bcab', (-0.9, 0.0, 0.7), (0.7, 1.0, 0.8), mat('bcm', WHITE, 0.6)); cabin.parent = barge; cabin.location = (0.95, 0, 1.2)
    cr = box('bcr', (0, 0, 0), (0.1, 0.1, 1.8), mat('bcr', ORANGE, 0.5)); cr.parent = barge; cr.location = (-1.0, 0, 1.7)
    hide_until(barge, 200); hide_until(cabin, 200); hide_until(cr, 200); keyloc(barge, 200, (-3.0, 0, -0.55)); keyloc(barge, 280, (-0.2, 0, -0.55)); keyloc(barge, 330, (1.5, 0, -0.45)); keyloc(barge, 336, (1.78, 0, -0.38)); keyrot(barge, 330, (0, 0, 0)); keyrot(barge, 346, (0, -6, 0)); keyloc(barge, NFR, (1.78, 0, -0.38))
    warn = mat('warn', RED, 0.5, emit=0.0, ecol=(255, 60, 40)); barge.data.materials.append(warn)
    stuck = box('stuck', (1.9, 0, -1.1), (0.3, 1.9, 0.14), mat('stk', RED, 0.4, emit=2.0, ecol=(255, 60, 40))); hide_until(stuck, 338)
    anchor('house', (5.2, -0.9, 0.8)); anchor('depth', (8.0, -2.4, -0.75)); anchor('platform', (-6.0, -1.2, 2.0)); anchor('barge', (-1.0, -0.9, 0.6)); anchor('aground', (1.9, -1.0, -1.1)); anchor('deep', (-6.0, -2.3, -3.2))
    lights((62, 0, 18), 3.0)
    cam = cam_iso((0, 0, -2.2), 20.5, 0, 82)
    set_cam(cam, (1.2, 0, -2.0), 0, 82, frame=1); set_cam(cam, (-0.8, 0, -2.4), 4, 80, frame=NFR); _linearize(cam.parent)

# -------- 3. sea ice ridge: floes pile up against a platform --------
def scene_ridge():
    global NFR; NFR = 330
    random.seed(5)
    floating_base(17, 7, z=-0.35)
    box('seabed', (0, 0, -0.2), (17, 6.8, 0.2), mat('sbm', SAND, 0.95))
    sea_slab(17, 6.8, z=0.1, h=0.5, alpha=0.5)
    icem = mat('icem', ICEC, 0.35)
    for sx in (-0.9, 0.9):
        for sy in (-0.9, 0.9): cyl('leg', (3.8 + sx, sy, 0.9), 0.09, 2.0, mat('jk', ORANGE, 0.5), v=8)
    box('deck', (3.8, 0, 1.95), (2.4, 2.4, 0.3), mat('dk', STEEL, 0.5)); box('cab', (4.3, 0, 2.35), (0.7, 0.8, 0.5), mat('cb', WHITE, 0.6))
    for i in range(16):
        y = -2.7 + (i % 8) * 0.75 + random.random() * 0.2; wave = i // 8
        p = box(f'ice{i}', (-9, y, 0.37), (1.5 + random.random() * 0.7, 0.9, 0.14), icem)
        f0 = 10 + wave * 90 + (i % 8) * 5
        hide_until(p, f0); keyloc(p, f0, (-9, y, 0.37)); keyrot(p, f0, (0, 0, 0))
        stop = 1.7 - wave * 0.55 + random.uniform(-0.15, 0.15)
        keyloc(p, f0 + 80, (stop - 2.6, y, 0.37))
        top = 0.4 + 0.22 * (i % 8) * 0.5 + wave * 0.5 + random.uniform(0, 0.3)
        keyloc(p, f0 + 130, (stop, y, top)); keyrot(p, f0 + 130, (random.uniform(-10, 10), random.uniform(-35, -18), 0))
    anchor('ridge', (-1.0, -2.4, 1.0)); anchor('platform', (3.8, -1.4, 1.9)); anchor('ice', (-5.5, -2.6, 0.5))
    lights((50, 0, 30), 3.2)
    cam = cam_iso((0, 0, 0.8), 16.0, 12, 62)
    set_cam(cam, (0, 0, 0.8), 20, 62, frame=1); set_cam(cam, (0.4, 0, 0.8), 6, 58, frame=NFR); _linearize(cam.parent)

# -------- 4. pores: milkshake through a kitchen sponge, then oil trapped in tiny rock pores --------
def scene_pores():
    global NFR; NFR = 450
    random.seed(21)
    floating_base(20, 6, z=-0.4)
    # sponge standing upright; straw from the milkshake glass passes through it
    sp = box('sponge', (-4.6, 0, 1.5), (1.5, 2.0, 2.4), mat('spm', YEL, 0.95))
    dm = mat('holem', (140, 108, 24), 0.95)
    for i in range(26):
        x = -5.25 + random.random() * 1.3; z = 0.5 + random.random() * 2.0
        uvs(f'sh{i}', (x, -1.01, z), (0.07 + random.random() * 0.07, 0.03, 0.07 + random.random() * 0.07), dm, seg=10, ring=6)
    box('scrub', (-4.6, 0, 2.78), (1.5, 2.0, 0.1), mat('scm', (60, 150, 90), 0.95))
    glass = cyl('glass', (-7.4, 0, 1.2), 0.7, 2.2, mat('glm', GLASS, 0.05, alpha=0.35), v=24); hide_until(glass, 30); pop(glass, 30, 45)
    shake = cyl('shake', (-7.4, 0, 1.05), 0.64, 1.8, mat('shm', PINK, 0.5), v=24); hide_until(shake, 30)
    shake.scale = (1, 1, 1.0); shake.keyframe_insert('scale', frame=140); shake.scale = (1, 1, 0.98); shake.keyframe_insert('scale', frame=210)
    straw = tube('straw', [(-7.3, 0.1, 0.4), (-7.3, 0.1, 2.5), (-3.2, 0.1, 2.5)], 0.07, mat('str', WHITE, 0.4)); hide_until(straw, 60); grow(straw, 60, 110)
    # milkshake drops stuck inside the sponge (a few barely move)
    for i in range(5):
        d = ico(f'drop{i}', (-5.2 + 0.25 * i, -1.0, 1.0 + 0.3 * i), 0.07, mat(f'dr{i}', PINK, 0.3, emit=0.6, ecol=PINK), sub=2)
        hide_until(d, 100 + 8 * i); keyloc(d, 100 + 8 * i, (-5.2 + 0.25 * i, -1.0, 1.0 + 0.3 * i)); keyloc(d, 220 + 8 * i, (-5.2 + 0.25 * i + 0.04, -1.0, 0.95 + 0.3 * i))
    # rock block with pores
    rock = box('rockblk', (5.0, 0, 0.3), (4.4, 2.6, 1.6), mat('rkb', (176, 158, 120), 0.95))
    pm = mat('porem', (24, 20, 16), 0.9); om = mat('oilpore', (255, 140, 20), 0.3, emit=0.9, ecol=(255, 130, 20))
    pores = []
    for i in range(34):
        x = 3.0 + random.random() * 4.0; z = -0.35 + random.random() * 1.25
        r = 0.09 + random.random() * 0.08; pores.append((x, z, r))
        s = uvs(f'pore{i}', (x, -1.31, z), (r, 0.05, r), pm, seg=12, ring=8); hide_until(s, 250 + i)
        if random.random() < 0.55:
            o = uvs(f'oil{i}', (x, -1.34, z), (r * 0.75, 0.04, r * 0.75), om, seg=10, ring=6); hide_until(o, 260 + i)
    for i in range(10):  # a few narrow throats
        a, b = random.sample(pores, 2)
        if abs(a[0] - b[0]) < 1.2:
            t = tube(f'thr{i}', [(a[0], -1.32, a[1]), (b[0], -1.32, b[1])], 0.012, pm); hide_until(t, 300 + 3 * i)
    anchor('sponge', (-5.2, -1.1, 0.6)); anchor('straw', (-5.8, 0.1, 2.6)); anchor('shake', (-7.4, -0.7, 2.0)); anchor('pore', (3.5, -1.4, 0.7)); anchor('oil', (5.6, -1.4, 0.2)); anchor('rock', (7.2, -1.4, -0.4))
    lights((52, 0, 20), 3.2)
    cam = cam_iso((-5.4, 0, 1.2), 9.5, 4, 62)
    set_cam(cam, (-5.4, 0, 1.4), 2, 64, frame=1); set_cam(cam, (-5.4, 0, 1.4), 8, 62, frame=210); set_cam(cam, (5.0, 0, 0.6), 0, 74, frame=300); set_cam(cam, (5.0, 0, 0.5), 3, 72, frame=NFR); _linearize(cam.parent)

# -------- 5. rubber band to dry twig (hydrogen embrittlement) --------
def scene_rubber():
    global NFR; NFR = 270
    floating_base(7, 4, z=-0.4)
    box('table', (0, 0, -0.2), (7, 3.6, 0.3), mat('tbl', WOOD, 0.8))
    for x in (-1.5, 1.5): cyl('peg', (x, 0, 0.35), 0.16, 1.0, mat('pgm', STEEL, 0.4), v=12)
    band_m = mat('band', (30, 30, 34), 0.5)
    pb = band_m.node_tree.nodes['Principled BSDF'].inputs['Base Color']
    for f, c in ((1, (30, 30, 34)), (100, (30, 30, 34)), (150, (120, 84, 50))):
        pb.default_value = srgb(c); pb.keyframe_insert('default_value', frame=f)
    band = tube('bandt', [(-1.5, -0.2, 0.55), (1.5, -0.2, 0.55), (1.5, 0.2, 0.55), (-1.5, 0.2, 0.55), (-1.5, -0.2, 0.55)], 0.08, band_m, square=False)
    hide_from(band, 190)
    for k, sgn in enumerate((-1, 1)):
        h = tube(f'half{k}', [(0.1 * sgn, -0.2, 0.55), (1.5 * sgn, -0.2, 0.55), (1.5 * sgn, 0.2, 0.55), (0.1 * sgn, 0.2, 0.55)], 0.05, mat(f'twig{k}', (120, 84, 50), 0.9))
        hide_until(h, 190); keyloc(h, 190, (0, 0, 0)); keyloc(h, 230, (0.7 * sgn, 0, 0.1)); keyrot(h, 190, (0, 0, 0)); keyrot(h, 230, (0, 0, 14 * sgn))
    flash = ico('snap', (0, 0, 0.6), 0.3, mat('snp', (255, 220, 120), 0.3, emit=6, ecol=(255, 220, 120))); hide_until(flash, 190); hide_from(flash, 198)
    anchor('band', (0, -0.8, 0.6)); anchor('snap', (0, -0.5, 0.7)); anchor('pegL', (-1.5, -0.5, 1.0))
    lights((55, 0, 20), 3.2)
    cam = cam_iso((0, 0, 0.4), 6.2, 5, 60)
    set_cam(cam, (0, 0, 0.4), 4, 60, frame=1); set_cam(cam, (0, 0, 0.4), 12, 56, frame=NFR); _linearize(cam.parent)

# -------- 6. H2S leak hazard: gas cloud + rotten egg --------
def scene_h2s():
    global NFR; NFR = 270
    random.seed(3)
    floating_base(9, 6, z=-0.4)
    box('deck', (0, 0, -0.1), (9, 5.6, 0.3), mat('dk', STEEL, 0.5))
    pipe = tube('well', [(-2.5, 0, 0.0), (-2.5, 0, 1.6), (0, 0, 1.6)], 0.14, mat('pm', ORANGE, 0.5), square=False)
    cyl('valve', (-1.2, 0, 1.6), 0.28, 0.35, mat('vm', RED, 0.5), rot=(0, math.radians(90), 0), v=12)
    cm = mat('cloud', GREENG, 0.9, alpha=0.3)
    for i in range(14):
        x = random.uniform(-0.2, 0.6); y = random.uniform(-0.8, 0.8)
        c = uvs(f'cl{i}', (0 + x, y, 1.6), (0.4, 0.4, 0.4), cm); hide_until(c, 40 + i * 6)
        keyloc(c, 40 + i * 6, (0 + x, y, 1.6)); keyloc(c, 40 + i * 6 + 150, (0.8 + x + random.uniform(0, 2.4), y + random.uniform(-1.0, 1.0), 1.9 + random.uniform(0, 0.9)))
        c.scale = (0.2, 0.2, 0.2); c.keyframe_insert('scale', frame=40 + i * 6); c.scale = (0.5 + random.random() * 0.3,) * 3; c.keyframe_insert('scale', frame=40 + i * 6 + 150)
    egg = uvs('egg', (2.6, -1.0, 0.45), (0.5, 0.5, 0.65), mat('eggm', (225, 215, 150), 0.6)); hide_until(egg, 120); pop(egg, 120, 135, (0.5, 0.5, 0.65))
    yolk = uvs('crk', (2.6, -1.4, 0.7), (0.28, 0.1, 0.22), mat('gy', (130, 170, 40), 0.5, emit=0.6, ecol=(140, 200, 50))); hide_until(yolk, 150)
    for k in range(4):
        sk = tube(f'stink{k}', [(2.0 + 0.3 * k, -0.2, 1.3), (2.1 + 0.3 * k, -0.2, 1.7), (1.9 + 0.3 * k, -0.2, 2.1), (2.1 + 0.3 * k, -0.2, 2.5)], 0.03, mat(f'sk{k}', GREENG, 0.5, emit=1.0, ecol=GREENG)); hide_until(sk, 160 + 8 * k); grow(sk, 160 + 8 * k, 200 + 8 * k)
    anchor('gas', (0.8, -1.0, 2.2)); anchor('egg', (2.6, -1.4, 1.2)); anchor('well', (-2.5, -0.5, 1.0))
    lights((50, 0, 25), 3.0)
    cam = cam_iso((0.5, 0, 1.0), 8.0, 5, 62)
    set_cam(cam, (0.3, 0, 1.0), 2, 62, frame=1); set_cam(cam, (0.9, 0, 1.0), 12, 58, frame=NFR); _linearize(cam.parent)

# -------- 7. flare stack burning off sour gas --------
def scene_flare():
    global NFR; NFR = 330
    random.seed(9)
    floating_base(11, 7, z=-0.5)
    box('seabed', (0, 0, -0.35), (11, 6.8, 0.2), mat('sbm', SAND, 0.95)); sea_slab(11, 6.8, z=-0.1, h=0.4, alpha=0.5)
    box('isl', (0, 0, 0.18), (5.5, 4.2, 0.5), mat('islm', SAND, 0.9))
    cyl('stack', (1.6, 0, 2.2), 0.09, 3.8, mat('stk', STEEL, 0.4), v=8)
    for i in range(3): box(f'rk{i}', (-1.8 + 0.8 * i, 0.3, 0.6), (0.6, 1.8, 0.1), mat(f'rkm{i}', ORANGE, 0.6))
    fl = mat('flame', (255, 140, 30), 0.4, emit=6, ecol=(255, 150, 40))
    f1 = cone('flame', (1.6, 0, 4.4), 0.38, 1.3, mat('flame0', (255, 110, 20), 0.4, emit=5, ecol=(255, 110, 20)), v=8); f1.rotation_euler = (0, 0, 0)
    for f in range(1, NFR, 3):
        s = 0.8 + random.random() * 0.55; f1.scale = (s, s, 0.9 + random.random() * 0.7); f1.keyframe_insert('scale', frame=f)
    sm = mat('smoke', (120, 118, 108), 0.9, alpha=0.5)
    for i in range(16):
        c = uvs(f'sm{i}', (1.6, 0, 4.9), (0.3, 0.3, 0.3), sm); f0 = 20 + i * 14
        hide_until(c, f0); keyloc(c, f0, (1.6, 0, 4.9)); keyloc(c, f0 + 120, (3.2 + random.random() * 1.2, random.uniform(-0.8, 0.8), 5.8 + random.random()))
        c.scale = (0.2, 0.2, 0.2); c.keyframe_insert('scale', frame=f0); c.scale = (0.6 + random.random() * 0.3,) * 3; c.keyframe_insert('scale', frame=f0 + 120)
    so = mat('so2', SULF, 0.5, emit=1.2, ecol=SULF)
    for i in range(10):
        a = ico(f'so{i}', (2.4, 0, 5.2), 0.11, so, sub=2); f0 = 70 + i * 16
        hide_until(a, f0); keyloc(a, f0, (2.0, 0, 5.0)); keyloc(a, f0 + 110, (4.0 + random.random(), random.uniform(-1, 1), 6.2 + random.random() * 0.8))
    anchor('flame', (1.6, -0.5, 4.6)); anchor('so2', (3.8, -0.6, 5.8)); anchor('lines', (-1.2, -1.0, 0.8))
    lights((50, 0, 28), 3.2)
    cam = cam_iso((0.8, 0, 3.0), 13.0, 8, 66)
    set_cam(cam, (0.8, 0, 3.0), 2, 68, frame=1); set_cam(cam, (1.4, 0, 3.2), 16, 62, frame=NFR); _linearize(cam.parent)

# -------- 8. crack that grows suddenly after a long delay --------
def scene_delay():
    global NFR; NFR = 360
    floating_base(9, 5, z=-0.5)
    stm = mat('steel', STEEL, 0.45, metal=0.6)
    L = box('blockL', (-1.5, 0, 0.5), (3.0, 2.6, 1.0), stm); R = box('blockR', (1.5, 0, 0.5), (3.0, 2.6, 1.0), stm)
    box('seam', (0, -1.32, 0.5), (0.08, 0.03, 0.95), mat('crk0', (40, 40, 44), 0.9))   # hairline at the hard spot
    crk = mat('crk', (10, 10, 12), 0.9, emit=0.0, ecol=(255, 80, 30)); keyemit(crk, [(1, 0.0), (200, 0.0), (214, 3.0), (260, 1.0)])
    c = box('crack', (0, -1.34, 0.5), (0.05, 0.03, 0.15), crk); c.scale = (1, 1, 1)
    # crack grows very slowly, then suddenly
    for f, s in ((1, 0.12), (120, 0.17), (200, 0.2), (210, 1.0)):
        c.scale = (0.05, 0.03, 0.15 * s * 6.0); c.keyframe_insert('scale', frame=f)
    keyloc(L, 1, (-1.5, 0, 0.5)); keyloc(L, 211, (-1.5, 0, 0.5)); keyloc(L, 236, (-1.9, 0, 0.5)); keyloc(R, 1, (1.5, 0, 0.5)); keyloc(R, 211, (1.5, 0, 0.5)); keyloc(R, 236, (1.9, 0, 0.5))
    # clock
    face = cyl('clock', (0, -3.3, 1.5), 0.9, 0.12, mat('ck', WHITE, 0.4), rot=(math.radians(90), 0, 0), v=32)
    hand = box('hand', (0, -3.4, 1.5), (0.06, 0.04, 0.7), mat('hd', (20, 20, 24), 0.4)); hand.location = (0, -3.4, 1.5)
    pivot = link(bpy.data.objects.new('piv', None)); pivot.location = (0, -3.4, 1.5); hand.parent = pivot; hand.location = (0, 0, 0.3)
    for f in range(1, NFR + 1, 10):
        pivot.rotation_euler = (0, math.radians(-(f * 3.2) % 360 if f < 200 else 0), 0); pivot.keyframe_insert('rotation_euler', frame=f)
    for k in range(12):
        a = math.radians(k * 30); box(f'tk{k}', (0.78 * math.sin(a), -3.4, 1.5 + 0.78 * math.cos(a)), (0.05, 0.03, 0.09), mat(f'tkm{k}', (20, 20, 24), 0.5))
    anchor('crack', (0, -1.7, 1.1)); anchor('clock', (0, -3.4, 2.5)); anchor('block', (2.8, -1.5, 0.6))
    lights((52, 0, 22), 3.2)
    cam = cam_iso((0, -1.2, 1.0), 8.0, 0, 66)
    set_cam(cam, (0, -1.2, 1.0), 3, 66, frame=1); set_cam(cam, (0, -1.0, 1.0), -3, 62, frame=NFR); _linearize(cam.parent)

# -------- 9. membrane under the island: spill stays on the island --------
def scene_membrane():
    global NFR; NFR = 480
    random.seed(13)
    floating_base(14, 6, z=-2.9)
    box('seabed', (0, 0, -2.5), (14, 5.8, 0.4), mat('sbm', SAND, 0.95))
    sea = box('sea', (0, 0, -1.0), (14, 5.8, 2.1), mat('seam', WATER, 0.1, alpha=0.2))
    core = prism('core', [(-3.6, -2.3), (3.6, -2.3), (2.9, 0.4), (-2.9, 0.4)], -2.5, 2.5, mat('corem', LIME, 0.9))
    # membrane: thick black liner hugging the core like a pool lining
    mem = prism('mem', [(-3.9, -2.35), (3.9, -2.35), (3.08, 0.5), (2.9, 0.4), (3.6, -2.15), (-3.6, -2.15), (-2.9, 0.4), (-3.08, 0.5)], -2.55, 2.55, mat('memm', MEMB, 0.4, emit=0.0, ecol=(120, 160, 255)))
    keyemit(mem.data.materials[0], [(1, 0.0), (30, 2.5), (80, 0.0), (90, 0.0), (110, 2.5), (160, 0.0)]); hide_until(mem, 20); pop(mem, 20, 50)
    # berm walls + equipment on the island top
    for sx in (-1, 1): box(f'berm{sx}', (sx * 2.75, 0, 0.6), (0.3, 5.0, 0.4), mat(f'brm{sx}', (140, 130, 112), 0.9))
    for i in range(3): box(f'tank{i}', (-1.2 + 1.2 * i, 0.8, 0.7), (0.7, 0.7, 0.55), mat(f'tk{i}', ORANGE, 0.5))
    # spill spreads across the island top and stops at the berm
    sp = cyl('spill', (0, -0.6, 0.45), 1.0, 0.05, mat('spl', (30, 18, 8), 0.2, emit=1.2, ecol=(255, 110, 30)), v=32)
    hide_until(sp, 170); sp.scale = (0.15, 0.1, 1); sp.keyframe_insert('scale', frame=170); sp.scale = (2.4, 1.6, 1); sp.keyframe_insert('scale', frame=300)
    # fish and bird stay clean: sturgeon under water
    fm = mat('fish', (110, 126, 140), 0.5)
    for i in range(3):
        b = uvs(f'fish{i}', (-5.0, -1.6 + i * 1.3, -1.4), (0.55, 0.14, 0.14), fm); t = cone(f'tail{i}', (-0.6, 0, 0), 0.14, 0.3, fm, v=4); t.parent = b; t.location = (-1.0, 0, 0); t.rotation_euler = (0, math.radians(90), 0)
        hide_until(b, 60 + 20 * i); keyloc(b, 60 + 20 * i, (-6.2, -1.6 + i * 1.3, -1.4)); keyloc(b, NFR, (6.2, -1.6 + i * 1.3, -1.2))
    anchor('membrane', (3.4, -2.6, -1.0)); anchor('spill', (0, -1.3, 0.6)); anchor('berm', (-2.75, -2.5, 0.8)); anchor('fish', (-1.0, -2.0, -1.4)); anchor('core', (0, -2.6, -1.6))
    lights((55, 0, 25), 3.2)
    cam = cam_iso((0, 0, -0.6), 14.5, 6, 62)
    set_cam(cam, (0, 0, -0.5), 4, 60, frame=1); set_cam(cam, (0, 0, -0.4), 16, 54, frame=NFR); _linearize(cam.parent)

# -------- 10. bowling-lane bumpers, then ice riding up the mound --------
def scene_bumper():
    global NFR; NFR = 270
    floating_base(15, 5, z=-0.4)
    box('lane', (0, 0, 0), (13, 2.6, 0.2), mat('lanem', WOOD, 0.4))
    for sy in (-1, 1): box(f'rail{sy}', (0, sy * 1.5, 0.3), (13, 0.4, 0.5), mat(f'rl{sy}', (110, 130, 170), 0.5))
    box('pins0', (5.8, 0, 0.35), (0.3, 0.3, 0.5), mat('pin', WHITE, 0.4))
    ball = ico('ball', (-5.5, -0.6, 0.55), 0.38, mat('bm', (30, 40, 90), 0.2), sub=2)
    keyloc(ball, 1, (-5.5, -0.6, 0.55)); keyloc(ball, 50, (-1.0, -1.05, 0.55)); keyloc(ball, 70, (0.4, -0.2, 0.55)); keyloc(ball, 110, (4.0, 0.5, 0.55))
    hide_from(ball, 125)
    # ice sheet + mound (island edge)
    mound = prism('mound', [(3.0, 0.1), (5.8, 0.1), (5.0, 1.3), (3.9, 1.3)], -1.2, 1.2, mat('mdm', (140, 132, 120), 0.9)); hide_until(mound, 120); pop(mound, 120, 140, (1, 1, 1))
    ice = box('ice', (-4.5, 0, 0.3), (1.8, 1.3, 0.16), mat('icem', ICEC, 0.35)); hide_until(ice, 125)
    keyloc(ice, 125, (-4.5, 0, 0.3)); keyloc(ice, 190, (2.8, 0, 0.3)); keyloc(ice, 225, (4.3, 0, 1.2)); keyrot(ice, 190, (0, 0, 0)); keyrot(ice, 225, (0, -30, 0))
    anchor('ball', (-1.0, -1.8, 0.8)); anchor('mound', (4.4, -1.4, 0.9)); anchor('ice', (2.8, -1.0, 0.6))
    lights((52, 0, 25), 3.2)
    cam = cam_iso((0, 0, 0.4), 13.0, 8, 58)
    set_cam(cam, (0, 0, 0.4), 14, 58, frame=1); set_cam(cam, (1.0, 0, 0.5), 4, 56, frame=NFR); _linearize(cam.parent)

# -------- 11. pipeline repair: leaking section swapped for a new one, flow restarts --------
def scene_swap():
    global NFR; NFR = 360
    floating_base(15, 5, z=-0.5)
    box('seabed', (0, 0, -0.35), (15, 4.8, 0.2), mat('sbm', SAND, 0.95)); sea_slab(15, 4.8, z=-0.1, h=0.4, alpha=0.4)
    pm = mat('pipe', STEEL, 0.35, metal=0.7)
    tube('pl', [(-7, 0, 0.0), (-1.8, 0, 0.0)], 0.28, pm); tube('pr', [(1.8, 0, 0.0), (7, 0, 0.0)], 0.28, pm)
    old = tube('old', [(-1.8, 0, 0.0), (1.8, 0, 0.0)], 0.28, mat('oldm', (150, 60, 50), 0.5, emit=0.0, ecol=(255, 70, 40)))
    keyemit(old.data.materials[0], [(1, 0.0), (20, 0.9), (50, 0.4), (70, 1.0)])
    leak = ico('leak', (0, 0, 0.45), 0.2, mat('lk', (255, 200, 80), 0.3, emit=4, ecol=(255, 200, 80)), sub=2); hide_from(leak, 120)
    for f in range(20, 120, 6): leak.scale = (1 + 0.5 * math.sin(f), 1 + 0.5 * math.sin(f), 1 + 0.5 * math.sin(f * 0.8)); leak.keyframe_insert('scale', frame=f)
    keyloc(old, 1, (0, 0, 0)); keyloc(old, 130, (0, 0, 0)); keyloc(old, 175, (0, 0, 3.2)); hide_from(old, 180)
    crane = box('crane', (0, 0, 4.8), (1.4, 0.8, 0.5), mat('crm', ORANGE, 0.5)); hide_until(crane, 100); pop(crane, 100, 115)
    cable = box('cab', (0, 0, 3.6), (0.1, 0.1, 2.4), mat('cbm', (230, 230, 230), 0.5)); hide_until(cable, 105)
    nw = tube('new', [(-1.8, 0, 0.0), (1.8, 0, 0.0)], 0.28, mat('nwm', INCO, 0.2, metal=1.0, emit=0.3, ecol=(200, 220, 255))); hide_until(nw, 190)
    keyloc(nw, 190, (0, 0, 3.2)); keyloc(nw, 240, (0, 0, 0))
    flow = tube('flow', [(-7, 0, 0.0), (7, 0, 0.0)], 0.17, flowmat('flowm', (255, 140, 40), axis='X', speed=4.0, scale=2.0, strength=5.0, nfr=NFR)); hide_until(flow, 260)
    anchor('leak', (0, -0.9, 0.5)); anchor('crane', (0, -0.7, 4.8)); anchor('new', (0, -0.9, 0.2)); anchor('flow', (4.5, -0.9, 0.3))
    lights((52, 0, 25), 3.2)
    cam = cam_iso((0, 0, 1.9), 10.0, 4, 66)
    set_cam(cam, (0, 0, 1.9), 3, 68, frame=1); set_cam(cam, (0, 0, 1.7), 14, 62, frame=NFR); _linearize(cam.parent)

# -------- 12. frying pan vs clad pipe --------
def scene_pan():
    global NFR; NFR = 300
    floating_base(14, 5.4, z=-0.45)
    box('table', (0, 0, -0.25), (14, 5, 0.3), mat('tbl', (60, 64, 76), 0.8))
    body = cyl('panbody', (-3.6, 0, 0.25), 1.55, 0.5, mat('pnb', STEEL, 0.4, metal=0.6), v=40)
    coat = cyl('coating', (-3.6, 0, 0.52), 1.38, 0.06, mat('cot', (16, 16, 20), 0.15, emit=0.0, ecol=(120, 200, 255)), v=40)
    keyemit(coat.data.materials[0], [(1, 0.0), (120, 0.0), (140, 1.6), (180, 0.0)])
    box('handle', (-5.7, 0, 0.35), (1.5, 0.28, 0.16), mat('hdl', (40, 40, 44), 0.6))
    for o in (body, coat): hide_until(o, 5); pop(o, 5, 25)
    egg = uvs('egg', (-3.6, 0, 0.7), (0.3, 0.3, 0.14), mat('eggm', WHITE, 0.4)); yo = uvs('yolk', (-3.6, 0, 0.78), (0.14, 0.14, 0.1), mat('yk', YEL, 0.4)); hide_until(egg, 90); hide_until(yo, 90)
    # clad pipe, end-on ring: outer carbon steel, inner Inconel lining
    p1 = annulus('pipeOut', 0.95, 1.4, -1.0, 1.0, mat('po', STEEL, 0.4, metal=0.6)); p2 = annulus('pipeIn', 0.8, 0.95, -1.0, 1.05, mat('pi', INCO, 0.15, metal=1.0, emit=0.0, ecol=(200, 230, 255)))
    keyemit(p2.data.materials[0], [(1, 0.0), (190, 0.0), (210, 2.0), (260, 0.4)])
    for o in (p1, p2): o.location = (3.6, 0, 0.0); o.rotation_euler = (math.radians(90), 0, 0); hide_until(o, 150); pop(o, 150, 170, (1, 1, 1))
    pipe_h = 1
    gm = mat('gasarrow', (255, 120, 40), 0.3, emit=3, ecol=(255, 140, 40))
    for i in range(4):
        a = cone(f'gas{i}', (3.6 + (i - 1.5) * 0.28, -2.2 - i * 0.2, 0.9 + (i - 1.5) * 0.08), 0.09, 0.4, gm, v=4); a.rotation_euler = (math.radians(-110), 0, 0); hide_until(a, 190 + 6 * i)
        keyloc(a, 190 + 6 * i, (3.6 + (i - 1.5) * 0.28, -2.4, 0.9)); keyloc(a, 230 + 6 * i, (3.6 + (i - 1.5) * 0.28, -1.3, 0.9))
    anchor('pan', (-3.6, -1.7, 0.4)); anchor('coating', (-3.6, -0.3, 0.7)); anchor('pipe', (3.6, -1.8, 0.4)); anchor('lining', (3.6, -0.3, 1.5)); anchor('steel', (4.6, -0.2, 0.8))
    lights((55, 0, 25), 3.2)
    cam = cam_iso((0, 0, 0.6), 12.5, 0, 64)
    set_cam(cam, (-0.2, 0, 0.5), 2, 62, frame=1); set_cam(cam, (0.2, 0, 0.5), -4, 60, frame=NFR); _linearize(cam.parent)

# -------- 13. 35 Empire State Buildings of limestone --------
def scene_esb():
    global NFR; NFR = 240
    random.seed(2)
    floating_base(17, 7, z=-0.4)
    box('ground', (0, 0, -0.2), (17, 6.6, 0.3), mat('grd', (70, 74, 84), 0.9))
    bm = mat('bld', (210, 208, 196), 0.6)
    k = 0
    for r in range(5):
        for c in range(7):
            x = -0.2 + c * 1.0; y = -2.4 + r * 1.2
            ps = [box(f'e{k}a', (x, y, 0.35), (0.5, 0.5, 0.7), bm), box(f'e{k}b', (x, y, 0.9), (0.36, 0.36, 0.5), bm), box(f'e{k}c', (x, y, 1.3), (0.2, 0.2, 0.3), bm), cone(f'e{k}d', (x, y, 1.7), 0.04, 0.6, mat('sp', ORANGE, 0.4), v=4)]
            for p in ps: hide_until(p, 15 + k * 4); pop(p, 15 + k * 4, 25 + k * 4)
            k += 1
    heap = []
    for i in range(46):
        a = random.uniform(0, 6.28); r = random.random() ** 0.5 * 1.9
        heap.append(ico(f'rock{i}', (-6.0 + math.cos(a) * r, math.sin(a) * r, 0.2 + max(0, 1.2 - r * 0.6) * random.uniform(0.7, 1.0)), random.uniform(0.25, 0.45), mat(f'rm{i}', LIME, 0.9)))
        hide_until(heap[-1], 3 + i)
    anchor('rock', (-6.0, -2.1, 1.3)); anchor('esb', (1.4, -3.2, 1.3))
    lights((52, 0, 25), 3.2)
    cam = cam_iso((-1.5, 0, 0.8), 16.5, 0, 56)
    set_cam(cam, (-1.5, 0, 0.8), 8, 58, frame=1); set_cam(cam, (-1.2, 0, 0.8), 18, 54, frame=NFR); _linearize(cam.parent)

# -------- 14. pressure cooker + reservoir pressure --------
def scene_pressure():
    global NFR; NFR = 270
    random.seed(8)
    floating_base(14, 5.5, z=-0.4)
    box('table', (0, 0, -0.2), (14, 5, 0.3), mat('tbl', (60, 64, 76), 0.8))
    pot = cyl('pot', (-3.2, 0, 0.9), 1.1, 1.8, mat('ptm', STEEL, 0.3, metal=0.8), v=32); lid = cyl('lid', (-3.2, 0, 1.9), 1.15, 0.22, mat('ldm', GREY, 0.3, metal=0.8), v=32)
    valve = cyl('valve', (-3.2, 0, 2.2), 0.14, 0.4, mat('vlv', RED, 0.4), v=12)
    box('hnd1', (-4.5, 0, 1.1), (0.5, 0.3, 0.14), mat('hd', (30, 30, 34), 0.6)); box('hnd2', (-1.9, 0, 1.1), (0.5, 0.3, 0.14), mat('hd2', (30, 30, 34), 0.6))
    for o in (pot, lid, valve): hide_until(o, 3); pop(o, 3, 20)
    gm = cyl('gauge', (-3.2, -1.16, 1.0), 0.45, 0.1, mat('gg', WHITE, 0.4), rot=(math.radians(90), 0, 0), v=24)
    gp = link(bpy.data.objects.new('gpiv', None)); gp.location = (-3.2, -1.25, 1.0)
    nd = box('needle', (0, 0, 0.2), (0.05, 0.03, 0.4), mat('nd', RED, 0.3, emit=2.0, ecol=(255, 60, 40))); nd.parent = gp; nd.location = (0, 0, 0.2)
    gp.rotation_euler = (0, math.radians(-120), 0); gp.keyframe_insert('rotation_euler', frame=1)
    gp.rotation_euler = (0, math.radians(110), 0); gp.keyframe_insert('rotation_euler', frame=170)
    sm = mat('steam', (235, 240, 245), 0.9, alpha=0.5)
    for i in range(10):
        c = uvs(f'st{i}', (-3.2, 0, 2.5), (0.2, 0.2, 0.2), sm); f0 = 120 + i * 10
        hide_until(c, f0); keyloc(c, f0, (-3.2, 0, 2.5)); keyloc(c, f0 + 60, (-3.0 + random.uniform(-0.5, 0.5), random.uniform(-0.4, 0.4), 4.0))
    # reservoir: pressurised oil under a rock cap with arrows pushing out
    rock = box('cap', (3.8, 0, 1.0), (4.2, 3.0, 1.4), mat('cpr', (150, 130, 100), 0.9, alpha=0.35)); oilb = box('oilb', (3.8, 0, 0.05), (4.0, 2.8, 0.6), mat('oilbm', (60, 38, 14), 0.4, emit=0.6, ecol=(160, 90, 20)))
    for k in range(6):
        a = cone(f'pa{k}', (2.5 + 0.5 * k, 0, 0.45), 0.14, 0.5, mat('pam', RED, 0.3, emit=3, ecol=(255, 70, 40)), v=4); hide_until(a, 175 + 5 * k)
        keyloc(a, 175 + 5 * k, (2.5 + 0.5 * k, 0, 0.5)); keyloc(a, 250, (2.5 + 0.5 * k, 0, 0.9))
    anchor('cooker', (-3.2, -1.3, 2.1)); anchor('gauge', (-3.2, -1.3, 1.0)); anchor('reservoir', (3.8, -1.6, 0.4)); anchor('cap', (3.8, -1.6, 1.3))
    lights((52, 0, 25), 3.2)
    cam = cam_iso((0, 0, 1.0), 13.0, 0, 64)
    set_cam(cam, (-1.0, 0, 1.0), 3, 62, frame=1); set_cam(cam, (1.0, 0, 0.9), -5, 60, frame=NFR); _linearize(cam.parent)

SCENES = dict(reef=scene_reef, islandx=scene_islandx, complex=scene_complex, ssc=scene_ssc, weld=scene_weld, clad=scene_clad, lines=scene_lines, caspian=scene_caspian, shallow=scene_shallow, ridge=scene_ridge, pores=scene_pores, rubber=scene_rubber, h2s=scene_h2s, flare=scene_flare, delay=scene_delay, membrane=scene_membrane, bumper=scene_bumper, swap=scene_swap, pan=scene_pan, esb=scene_esb, pressure=scene_pressure)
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
