# That's Nuts! #2 Eupalinos: Blender scenes (Cycles). Modes 2 (cutaway) and 5 (isometric).
# blender -b -P eup3d.py -- --scene island --out /w/out --samples 24 --pct 100 --device GPU [--fstart 1 --fend N]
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
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, PCT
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

# ---------------- scenes ----------------
def scene_island():
    global NFR; NFR = 480
    random.seed(2)
    sea = box('sea', (0, 0, -0.32), (16, 11, 0.1), mat('seam', SEA, 0.25))
    floating_base(16, 11, z=-0.37)
    land = mat('land', GRASS, 0.9)
    def hf(x, y):
        isl = 1 - ((x / 7.2) ** 2 + ((y - 0.3) / 4.6) ** 2)
        if isl < 0: return -0.3
        return 0.15 + 0.25 * isl + mountain_h(x, y - 0.2, 2.6, 4.8, 2.4)
    lowpoly_terrain('island', 44, 30, 15.6, 10.6, hf, land, z0=-0.3)
    # city on south coast: toy buildings
    wm = mat('wall', WHITE, 0.8); rm = mat('roof', ROOF, 0.8)
    rng = random.Random(5); city = []
    for k in range(34):
        x = rng.uniform(-3.2, 2.6); y = rng.uniform(-4.0, -2.9)
        if hf(x, y) < 0: continue
        z = hf(x, y); s = rng.uniform(0.18, 0.32); hh = rng.uniform(0.18, 0.4)
        b = box(f'h{k}', (x, y, z + hh / 2), (s, s * rng.uniform(0.8, 1.4), hh), wm)
        r = box(f'r{k}', (x, y, z + hh + 0.04), (s * 1.05, s * 1.05 * b.scale[1] / s, 0.08), rm)
        city += [b, r]
    # harbour mole
    box('mole', (1.2, -4.7, -0.18), (2.6, 0.18, 0.2), mat('molem', STONE, 0.8))
    # spring on the north side
    sp = cyl('spring', (0.6, 3.0, hf(0.6, 3.0) + 0.02), 0.32, 0.08, mat('springm', WATER, 0.1, emit=1.5), v=12)
    # open pipe around the mountain (east side) from spring to city
    pts = []
    for k in range(40):
        a = math.radians(90 - 180 * k / 39)
        x = 0.6 + 4.6 * math.cos(a) * (1 if a < math.pi else 1); y = -0.2 + 3.2 * math.sin(a)
        pts.append((x, y, hf(x, y) + 0.08))
    pts = [(0.6, 3.0, hf(0.6, 3.0) + 0.08)] + pts + [(0.2, -3.2, hf(0.2, -3.2) + 0.08)]
    pm = mat('pipem', TERRA, 0.6, emit=0.0)
    pipe = tube('pipe', pts, 0.07, pm)
    grow(pipe, 20, 110)
    # pipe glows red 140-260, then fades away 270-300
    p = pm.node_tree.nodes['Principled BSDF']
    for f, e in ((130, 0.0), (150, 6.0), (190, 1.5), (220, 6.0), (250, 1.5), (265, 3.0)):
        p.inputs['Emission Strength'].default_value = e; p.inputs['Emission Color'].default_value = srgb((255, 40, 30))
        p.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    cu = pipe.data
    cu.bevel_factor_start = 0.0; cu.keyframe_insert('bevel_factor_start', frame=270)
    cu.bevel_factor_start = 1.0; cu.keyframe_insert('bevel_factor_start', frame=305)
    # tunnel through the mountain (appears 310-420), shown as a glowing line slightly above terrain? -> buried: draw through, mountain goes translucent
    tm = flowmat('tunm', WATER, axis='Y', speed=1.2, nfr=NFR)
    tun = tube('tunnel', [(0.15, 2.9, 0.75), (0.15, -2.9, 0.75)], 0.12, tm)
    grow(tun, 330, 420)
    hide_until(tun, 330)
    # translucent ghost of mountain over the tunnel: switch island material alpha
    # (simple approach: keyed alpha on land material)
    landm = bpy.data.materials['land']
    nt = landm.node_tree; out = nt.nodes['Material Output']; pr = nt.nodes['Principled BSDF']
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    val = nt.nodes.new('ShaderNodeValue'); val.name = 'ALPHA'
    nt.links.new(val.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(pr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    key_alpha(landm, [(300, 1.0), (330, 0.62), (470, 0.62)])
    anchor('city', (-0.4, -3.5, 0.5)); anchor('mountain', (0.0, 0.0, 2.6)); anchor('spring', (0.6, 3.0, hf(0.6, 3.0)))
    anchor('pipe', (5.2, -0.2, hf(5.2, -0.2) + 0.1)); anchor('tunnel', (0.15, 0.4, 0.75))
    lights()
    cam = cam_iso((0, -0.4, 0.4), 16.5, 30, 56)
    set_cam(cam, (0, -0.4, 0.4), 22, 56, frame=1); set_cam(cam, (0, -0.2, 0.6), 40, 52, frame=NFR)
    _linearize(cam.parent)

def mountain_block(alpha_keys=None, cut=False):
    """mountain on a floating base; tunnel runs along Y at z=0.6."""
    rm = mat('rock', ROCK, 0.9) if not alpha_keys else mat('rock', ROCK, 0.9, alpha=1.0)
    if alpha_keys: key_alpha(rm, alpha_keys)
    def hf(x, y): return 0.2 + mountain_h(x, y, 2.6, 4.2, 4.6)
    lowpoly_terrain('mtn', 34, 40, 9.0, 11.0, hf, rm, z0=0.0)
    floating_base(9.2, 11.2, z=-0.25)
    return hf

def scene_miss():
    global NFR; NFR = 420
    hf = mountain_block(alpha_keys=[(1, 1.0), (40, 0.32)])
    # entrances
    em = mat('entr', (30, 30, 30), 0.9)
    box('portS', (0, -5.45, 0.55), (0.35, 0.12, 0.45), em); box('portN', (0, 5.45, 0.55), (0.35, 0.12, 0.45), em)
    sm = mat('tS', EMBER, 0.4, emit=3.0); nm = mat('tN', BRASS, 0.4, emit=3.0)
    S = [(0, -5.5 + 5.6 * k / 20, 0.6) for k in range(21)] + [(0, 0.1 + 0.25 * k, 0.6) for k in range(1, 9)]
    N = [(0.0 + 0.62 * (k / 20) ** 1.6, 5.5 - 5.6 * k / 20, 0.6 + 0.12 * (k / 20)) for k in range(21)] + \
        [(0.62 + 0.03 * k, -0.1 - 0.25 * k, 0.72) for k in range(1, 9)]
    ts = tube('tunS', S, 0.11, sm, square=True); tn = tube('tunN', N, 0.11, nm, square=True)
    grow(ts, 50, 330); grow(tn, 50, 330)
    anchor('south', S[8]); anchor('north', N[6]); anchor('gap', (0.31, 0.0, 0.66))
    anchor('sface', (0, -5.5, 0.6)); anchor('nface', (0, 5.5, 0.6))
    lights()
    cam = cam_iso((0, 0, 0.8), 12.5, 30, 58)
    set_cam(cam, (0, 0, 0.8), 25, 58, frame=1); set_cam(cam, (0.2, 0, 0.7), 52, 40, frame=NFR); _linearize(cam.parent)

def scene_line():
    global NFR; NFR = 480
    hf = mountain_block(alpha_keys=[(1, 1.0), (300, 1.0), (330, 0.35)])
    pm = mat('pole', BRASS, 0.4, metal=0.6); fl = mat('flag', EMBER, 0.6, emit=0.6)
    poles = []
    ys = [-5.0 + 10.0 * k / 12 for k in range(13)]
    for k, y in enumerate(ys):
        z = hf(0, y)
        p = cyl(f'pole{k}', (0, y, z + 0.35), 0.04, 0.7, pm, v=6)
        fla = box(f'flag{k}', (0.12, y, z + 0.62), (0.22, 0.02, 0.14), fl)
        f0 = 30 + k * 12
        pop(p, f0, f0 + 8); pop(fla, f0 + 4, f0 + 12)
        poles.append((0, y, z + 0.7))
    rope = tube('rope', poles, 0.015, mat('ropem', (250, 222, 140), 0.5, emit=2.0))
    grow(rope, 200, 270); hide_until(rope, 200)
    sm = flowmat('tS', EMBER, axis='Y', speed=0.8, nfr=NFR, strength=4); nm = flowmat('tN', BRASS, axis='Y', speed=-0.8, nfr=NFR, strength=4)
    ts = tube('tunS', [(0, -5.5, 0.6), (0, -0.4, 0.6)], 0.11, sm, square=True)
    tn = tube('tunN', [(0, 5.5, 0.6), (0, 0.4, 0.6)], 0.11, nm, square=True)
    grow(ts, 330, 450); grow(tn, 330, 450); hide_until(ts, 330); hide_until(tn, 330)
    # dashed drop lines from the line over the top to the tunnel line at both ends
    dm = mat('drop', (250, 222, 140), 0.5, emit=2.0)
    for nm_, y in (('dS', -5.0), ('dN', 5.0)):
        d = tube(nm_, [(0, y, hf(0, y) + 0.7), (0, y, 0.6)], 0.012, dm); grow(d, 300, 330); hide_until(d, 300)
    anchor('poles', poles[6]); anchor('south', (0, -4.2, 0.6)); anchor('north', (0, 4.2, 0.6)); anchor('first', poles[0]); anchor('last', poles[-1])
    lights()
    cam = cam_iso((0, 0, 1.0), 12.5, 60, 60)
    set_cam(cam, (0, 0, 1.0), 62, 60, frame=1); set_cam(cam, (0, 0, 0.9), 78, 52, frame=NFR); _linearize(cam.parent)

def scene_catch():
    global NFR; NFR = 420
    # rock slab seen from above, tunnels as trenches of light
    rm = mat('rock', ROCK, 0.9, alpha=1.0); key_alpha(rm, [(1, 0.25)])
    lowpoly_terrain('slab', 26, 26, 9.0, 9.0, lambda x, y: 0.9 + 0.08 * noise.noise(Vector((x, y, 0.5))), rm, z0=0.0)
    floating_base(9.2, 9.2, z=-0.25)
    sm = mat('tS', EMBER, 0.4, emit=3.0); nm = mat('tN', BRASS, 0.4, emit=3.0)
    gm = mat('ghost', (250, 222, 140), 0.5, emit=1.2)
    # phase 1 (frames 20-170): straight approach with sideways offset 0.9 -> they slide past (dashed ghost)
    s1 = tube('s1', [(0, -4.4, 0.5), (0, 2.2, 0.5)], 0.13, sm, square=True)
    n1 = tube('n1', [(0.9, 4.4, 0.5), (0.9, -2.2, 0.5)], 0.13, nm, square=True)
    grow(s1, 20, 150); grow(n1, 20, 150)
    hide_from(s1, 185); hide_from(n1, 185)
    # phase 2 (frames 190-380): both bend near the meeting zone and cross at ~right angle
    S2 = [(0, -4.4, 0.5), (0, -0.9, 0.5), (0.25, -0.4, 0.5), (1.6, 0.05, 0.5)]
    N2 = [(0.9, 4.4, 0.5), (0.9, 1.0, 0.5), (0.6, 0.55, 0.5), (-0.6, 0.1, 0.5)]
    # densify
    def dens(P, n=12):
        out = []
        for a, b in zip(P[:-1], P[1:]):
            for k in range(n): t = k / n; out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
        out.append(P[-1]); return out
    s2 = tube('s2', dens(S2), 0.13, sm, square=True); n2 = tube('n2', dens(N2), 0.13, nm, square=True)
    hide_until(s2, 190); hide_until(n2, 190); grow(s2, 190, 340); grow(n2, 190, 340)
    # catch zone band (wide translucent ember strip), grows 250-330
    zm = mat('zone', EMBER, 0.6, emit=0.8, alpha=0.0); key_alpha(zm, [(240, 0.0), (300, 0.45)])
    z = box('zone', (0.45, 0.25, 0.42), (2.9, 0.16, 0.04), zm, rot=(0, 0, math.radians(18)))
    flash = cyl('flash', (0.45, 0.28, 0.6), 0.25, 0.05, mat('flashm', (255, 240, 200), 0.3, emit=12.0), v=16)
    hide_until(flash, 336); pop(flash, 336, 346, (1.0, 1.0, 1.0))
    anchor('south', (0, -2.6, 0.5)); anchor('north', (0.9, 2.6, 0.5)); anchor('meet', (0.45, 0.28, 0.5)); anchor('zone', (1.7, 0.6, 0.5))
    lights()
    cam = cam_iso((0.4, 0.0, 0.5), 11.0, 20, 30)
    set_cam(cam, (0.4, 0.0, 0.5), 15, 28, frame=1); set_cam(cam, (0.4, 0.1, 0.5), 30, 42, frame=NFR); _linearize(cam.parent)

def scene_window():
    global NFR; NFR = 360
    # side section (camera looks from -X). Tunnel axis along Y; south tunnel from -Y, north from +Y. 1 unit = 1 m.
    rockm = mat('rock', ROCK, 0.9); cutm = mat('cut', (184, 128, 92), 0.8, emit=0.12, ecol=EMBER)
    # rock block behind the section plane (x>0), with the tunnels carved: build as boxes around voids
    L = 14.0
    # back wall
    box('back', (0.9, 0, 3.0), (0.2, L, 8.0), rockm)
    # floor/roof blocks for south (y<0) and north (y>0) tunnels, animated
    # south tunnel: floor at z=0, height 1.8; near the join floor lowers by 0.6 (y in -2..0)
    sfloor = box('sfloor', (0.4, -5.2, -2.0), (0.8, 3.6, 4.0), cutm)        # z top = 0
    sroof = box('sroof', (0.4, -L / 4 - 0.5, 1.8 + 2.0), (0.8, L / 2 - 1, 4.0), cutm)      # z bottom = 1.8
    # north tunnel slightly higher (closing error 0.3 m), floor at 0.3
    nfloor = box('nfloor', (0.4, L / 4 + 0.5, 0.3 - 2.0), (0.8, L / 2 - 1, 4.0), cutm)
    nroof = box('nroof', (0.4, 5.2, 0.3 + 1.8 + 2.0), (0.8, 3.6, 4.0), cutm)
    # join pieces (the 2 m around the meeting point)
    jfloor = box('jfloor', (0.4, 0, -2.0), (0.8, 2.0, 4.0), cutm)
    jroof = box('jroof', (0.4, 0, 1.8 + 2.0), (0.8, 2.0, 4.0), cutm)
    # animate: north roof raised 2.5 m near join (frames 60-150) -> represented by the join roof block + a piece of north roof
    nroofj = box('nroofj', (0.4, 2.2, 0.3 + 1.8 + 2.0), (0.8, 2.4, 4.0), cutm)
    sfloorj = box('sfloorj', (0.4, -2.2, -2.0), (0.8, 2.4, 4.0), cutm)
    for o, dz, f0, f1 in ((nroofj, 2.5, 60, 150), (jroof, 2.5, 60, 150), (sfloorj, -0.6, 170, 240), (jfloor, -0.6, 170, 240)):
        o.keyframe_insert('location', frame=f0); o.location.z += dz; o.keyframe_insert('location', frame=f1)
    # tunnel interior shading (dark) on back wall is the back box. Person for scale (1.7 m)
    pm = mat('person', (240, 240, 235), 0.6)
    body = cyl('pbody', (0.3, -4.0, 0.62), 0.18, 0.9, pm, v=10); head = cyl('phead', (0.3, -4.0, 1.37), 0.12, 0.26, pm, v=10)
    legs = cyl('plegs', (0.3, -4.0, 0.0 + 0.09), 0.14, 0.18, pm, v=10)
    # lamp glow
    lamp = cyl('lamp', (0.3, -3.6, 1.0), 0.05, 0.08, mat('lampm', (255, 200, 120), 0.3, emit=25.0), v=8)
    pl = bpy.data.lights.new('lampL', 'POINT'); pl.energy = 30; pl.color = (1.0, 0.75, 0.45); plo = link(bpy.data.objects.new('lampL', pl)); plo.location = (0.2, -3.6, 1.1)
    anchor('roof', (0.0, 1.2, 0.3 + 1.8 + 2.5)); anchor('floor', (0.0, -1.2, -0.6)); anchor('meet', (0.0, 0.0, 0.9))
    anchor('person', (0.0, -4.0, 1.5)); anchor('north', (0.0, 5.0, 1.2)); anchor('south', (0.0, -5.5, 0.9))
    lights((70, 0, -90), 2.5)
    camd = bpy.data.cameras.new('cam'); cam = link(bpy.data.objects.new('cam', camd)); sc.camera = cam
    camd.type = 'ORTHO'; camd.ortho_scale = 13.0
    cam.location = (-30, 0, 1.4); cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
    cam.keyframe_insert('location', frame=1); camd.keyframe_insert('ortho_scale', frame=1)
    camd.ortho_scale = 11.0; camd.keyframe_insert('ortho_scale', frame=NFR)
    bg.inputs[0].default_value = srgb(NAVY)

def scene_channel():
    global NFR; NFR = 540
    # section plane x = -1.2 faces the camera (-X). Walking tunnel x -1.2..0.6 (1.8 m), floor z=0, roof 1.8.
    # channel x -1.2..-0.6 (0.6 m wide) below the floor, depth 4 m (north, +Y) -> 8.5 m (south, -Y).
    rockm = mat('rock', ROCK, 0.9); cutm = mat('cut', (184, 128, 92), 0.8, emit=0.12, ecol=EMBER)
    L = 30.0
    def depth(y): return 4.0 + (8.5 - 4.0) * (L / 2 - y) / L
    box('back', (1.6, 0, -3.5), (2.0, L, 14.0), rockm)                    # x 0.6..2.6
    box('roof', (-0.3, 0, 2.65), (1.8, L, 1.7), cutm)                     # above tunnel
    n = 30
    for k in range(n):
        y0 = -L / 2 + L * k / n; yc = y0 + L / n / 2; dch = depth(yc)
        box(f'under{k}', (0.0, yc, -5.25), (1.2, L / n + 0.001, 10.5), cutm)          # x -0.6..0.6 under floor
        box(f'chb{k}', (-0.9, yc, (-10.5 - dch) / 2), (0.6, L / n + 0.001, 10.5 - dch), cutm)  # under channel bottom
    box('chback', (-0.605, 0, -4.3), (0.01, L, 8.6), mat('chbk', (30, 34, 44), 0.9))
    box('tunback', (0.595, 0, 0.9), (0.01, L, 1.8), mat('tbk', (70, 62, 54), 0.9))
    shm = mat('shaft', (250, 222, 140), 0.5, emit=1.5, alpha=0.0); key_alpha(shm, [(200, 0.0), (240, 0.6)])
    for k, y in enumerate((-10.0, 0.0, 10.0)):
        box(f'shaft{k}', (-0.9, y, -depth(y) / 2), (0.62, 0.8, depth(y)), shm)
    pts = [(-0.9, y, -depth(y) + 0.2) for y in [L / 2 - L * k / 20 for k in range(21)]]
    pipe = tube('pipe', pts, 0.14, mat('pipe', TERRA, 0.6), bevel_res=3)
    wat = tube('water', [(p[0] - 0.02, p[1], p[2]) for p in pts], 0.09, flowmat('wat', WATER, axis='Y', speed=-1.5, nfr=NFR, scale=1.2, strength=5), bevel_res=3)
    for o in (pipe, wat): hide_until(o, 300); grow(o, 300, 420)
    pm = mat('person', (240, 240, 235), 0.6)
    cyl('pbody', (0.0, 6.0, 0.62), 0.18, 0.9, pm, v=10); cyl('phead', (0.0, 6.0, 1.37), 0.12, 0.26, pm, v=10); cyl('plegs', (0.0, 6.0, 0.09), 0.14, 0.18, pm, v=10)
    lamp = cyl('lamp', (0.0, 6.4, 1.0), 0.05, 0.08, mat('lampm', (255, 200, 120), 0.3, emit=25.0), v=8)
    anchor('tunnel', (-0.3, 0.0, 1.5)); anchor('chN', (-0.9, 12.0, -depth(12.0) / 2)); anchor('chS', (-0.9, -12.0, -depth(-12.0) / 2))
    anchor('shaft', (-0.9, 0.0, -2.0)); anchor('pipe', (-0.9, -5.0, -depth(-5.0) + 0.2)); anchor('person', (0.0, 6.0, 1.6))
    lights((60, 0, -60), 3.0)
    cam = cam_iso((0, 0, -3.2), 29.0, -90, 82)
    set_cam(cam, (0, 1.5, -3.2), -84, 80, frame=1); set_cam(cam, (0, -1.5, -3.2), -96, 80, frame=NFR); _linearize(cam.parent)

def scene_pipe():
    global NFR; NFR = 300
    # three terracotta pipe sections 0.72 m long, 0.26 m diameter, top quarter cut open, lime mortar joints
    tm = mat('terra', TERRA, 0.75); mm = mat('mortar', (232, 226, 210), 0.9)
    for k in range(3):
        y0 = -1.08 + 0.72 * k
        bm = bmesh.new(); seg = 24; R = 0.13; r = 0.11
        # 3/4 ring (open on top quarter: angles 45..135 deg removed)
        angs = [math.radians(135 + 270 * i / seg) for i in range(seg + 1)]
        vo0 = [bm.verts.new((R * math.cos(a), y0, R * math.sin(a))) for a in angs]
        vo1 = [bm.verts.new((R * math.cos(a), y0 + 0.70, R * math.sin(a))) for a in angs]
        vi0 = [bm.verts.new((r * math.cos(a), y0, r * math.sin(a))) for a in angs]
        vi1 = [bm.verts.new((r * math.cos(a), y0 + 0.70, r * math.sin(a))) for a in angs]
        for i in range(seg):
            bm.faces.new((vo0[i], vo0[i + 1], vo1[i + 1], vo1[i])); bm.faces.new((vi0[i], vi1[i], vi1[i + 1], vi0[i + 1]))
            bm.faces.new((vo0[i], vi0[i], vi0[i + 1], vo0[i + 1])); bm.faces.new((vo1[i], vo1[i + 1], vi1[i + 1], vi1[i]))
        for vs in ((vo0[0], vo1[0], vi1[0], vi0[0]), (vo0[-1], vi0[-1], vi1[-1], vo1[-1])): bm.faces.new(vs)
        me = bpy.data.meshes.new(f'p{k}'); bm.to_mesh(me); bm.free()
        o = link(bpy.data.objects.new(f'p{k}', me)); o.data.materials.append(tm)
        if k < 2:
            cyl(f'j{k}', (0, y0 + 0.71, 0), 0.142, 0.03, mm, rot=(math.radians(90), 0, 0), v=24)
    # water inside with flow + a bit of mud
    w = tube('water', [(0, -1.1, -0.06), (0, 1.1, -0.06)], 0.06, flowmat('wat', WATER, axis='Y', speed=-0.5, nfr=NFR, scale=4, strength=4))
    mud = box('mud', (0, 0.5, -0.085), (0.12, 0.3, 0.03), mat('mudm', (110, 84, 56), 0.95))
    mud.keyframe_insert('location', frame=150); mud.location.z += 0.25; mud.keyframe_insert('location', frame=200)
    hide_from(mud, 205)
    # ground slab
    floating_base(1.2, 2.8, z=-0.15)
    anchor('cut', (0, -0.6, 0.13)); anchor('joint', (0, -0.37, -0.1)); anchor('water', (0, 0.9, -0.06)); anchor('len', (0.13, -0.72, 0.0))
    lights((55, 0, 30), 3.0)
    cam = cam_iso((0, 0, 0), 2.6, 30, 55)
    set_cam(cam, (0, -0.1, 0), 20, 55, frame=1); set_cam(cam, (0, 0.1, 0), 55, 50, frame=NFR); _linearize(cam.parent)

def scene_spring():
    global NFR; NFR = 420
    random.seed(9)
    land = mat('land', GRASS, 0.9, alpha=1.0); key_alpha(land, [(1, 1.0), (60, 0.38)])
    def hf(x, y): return 0.4 + 1.6 * math.exp(-(((x - 1.5) / 4.0) ** 2 + ((y + 3.5) / 2.2) ** 2)) + 0.2 * noise.noise(Vector((x * 0.5, y * 0.5, 7)))
    lowpoly_terrain('hill', 36, 28, 12.0, 9.0, hf, land, z0=0.0)
    floating_base(12.2, 9.2, z=-0.25)
    stm = mat('stone', STONE, 0.85); wm = mat('wat', WATER, 0.1, emit=0.6)
    # reservoir chamber at (-4, 2): 3 x 5 pillars under slab roof, water inside
    cx, cy0 = -4.0, 2.0
    hz = hf(cx, cy0); zb = hz - 1.25
    box('res_floor', (cx, cy0, zb + 0.05), (1.8, 2.8, 0.1), mat('resf', STONE_D, 0.9))
    box('res_water', (cx, cy0, zb + 0.22), (1.7, 2.7, 0.18), wm)
    for i in range(3):
        for j in range(5):
            p = box(f'pil{i}{j}', (cx - 0.6 + 0.6 * i, cy0 - 1.1 + 0.55 * j, zb + 0.5), (0.14, 0.14, 0.8), stm)
            pop(p, 70 + (i * 5 + j) * 4, 78 + (i * 5 + j) * 4)
    roof = box('res_roof', (cx, cy0, zb + 0.98), (1.9, 2.9, 0.16), stm)
    roof.keyframe_insert('location', frame=150); roof.location.z += 0.0; roof.keyframe_insert('location', frame=151)
    hide_until(roof, 140)
    # chapel on top (white walls, red roof)
    ch = box('church', (cx, cy0, hz + 0.32), (0.9, 1.3, 0.64), mat('chw', WHITE, 0.8))
    chr_ = box('churchroof', (cx, cy0, hz + 0.72), (1.0, 1.4, 0.18), mat('chr', ROOF, 0.8))
    hide_until(ch, 170); hide_until(chr_, 170); pop(ch, 170, 182); pop(chr_, 176, 188)
    # buried channel winding along the hillside to the tunnel entrance at (4.5,-2.6)
    ex, ey = 4.6, -2.8
    pts = []
    for k in range(60):
        t = k / 59
        x = cx + (ex - cx) * t + 1.4 * math.sin(t * math.pi * 3.0) * (1 - t * 0.3)
        y = cy0 + (ey - cy0) * t + 1.6 * math.sin(t * math.pi * 1.0 + 0.4)
        pts.append((x, y, hf(x, y) - 0.12))
    chn = tube('channel', pts, 0.08, flowmat('chf', WATER, axis='X', speed=1.0, nfr=NFR, scale=2.0, strength=4))
    hide_until(chn, 220); grow(chn, 220, 330)
    straight = tube('straight', [(cx, cy0, hz + 0.2), (ex, ey, hf(ex, ey) + 0.3)], 0.025, mat('st', (250, 222, 140), 0.5, emit=2.5))
    hide_until(straight, 340); grow(straight, 340, 380)
    # tunnel entrance: dark arch in the hillside
    box('portal', (ex, ey, hf(ex, ey) + 0.15), (0.45, 0.15, 0.4), mat('portm', (25, 25, 28), 0.9))
    anchor('reservoir', (cx - 0.9, cy0, zb + 0.5)); anchor('church', (cx, cy0, hz + 0.85)); anchor('channel', pts[30]); anchor('entrance', (ex, ey, hf(ex, ey) + 0.3)); anchor('straight', ((cx + ex) / 2, (cy0 + ey) / 2, 1.0))
    lights()
    cam = cam_iso((0, 0, 0.6), 13.5, 25, 55)
    set_cam(cam, (-1.0, 0.5, 0.6), 18, 55, frame=1); set_cam(cam, (0, -0.2, 0.6), 34, 52, frame=NFR); _linearize(cam.parent)

SCENES = dict(island=scene_island, miss=scene_miss, line=scene_line, catch=scene_catch, window=scene_window,
              channel=scene_channel, pipe=scene_pipe, spring=scene_spring)
SCENES[SCENE]()
for ob in bpy.data.objects:
    for idb in (ob, ob.data):
        try: _linearize(idb)
        except Exception: pass
sc.frame_start = 1; sc.frame_end = NFR
if FE == 0: FE = NFR

# tracks of anchors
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
