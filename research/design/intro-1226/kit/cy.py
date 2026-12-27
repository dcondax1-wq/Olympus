"""Small Cycles kit for the intro films. import cy; everything else is plain bpy.
  sc = cy.scene(603, 1311, spp=48)                 empty scene, CPU path tracing, denoised, black world, filmic curve
  cy.strip(loc, look_at, w, h, watts, rgb)         a long soft light (area light), the main tool for metal and glass
  m = cy.metal('steel', rgb, rough, aniso=0)       metal; cy.glass('g', rgb, rough, ior); cy.glow('l', rgb, strength)
  cam = cy.camera(lens=50, fstop=2.0)              camera with depth of field
  P = cy.Path([0, 2, 5.2, 9], [(x,y,z), ...])      a curve through keys without a jerk; P(t) -> numpy vector
  cy.aim(cam, pos, target, roll=0, focus=None)     put the camera, sharp at target (or at a distance)
  cy.shoot(pose, t, 'out.png', shutter=0.5, fps=24) one picture; pose(t) moves everything; real motion blur for every object in `moving`
  cy.film(pose, 0, 10.2, 24, 'frames', part=(i, n)) all pictures of a film; skips the ones that exist, so you can stop and go on
"""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix

def scene(w, h, spp=48, bounces=6, look='AgX - Medium High Contrast', exposure=0.0, seed=0):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; c = sc.cycles
    c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.adaptive_min_samples = 12; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.max_bounces = bounces; c.glossy_bounces = bounces; c.transmission_bounces = bounces + 2; c.diffuse_bounces = 2; c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6; c.blur_glossy = .3; c.seed = seed; c.use_animated_seed = True
    r.use_persistent_data = True; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; r.film_transparent = False; r.use_motion_blur = True; r.motion_blur_shutter = 1.0
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = look; sc.view_settings.exposure = exposure
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); return sc

def _link(o): bpy.context.scene.collection.objects.link(o); return o
def _aim(o, loc, at, roll=0.0):
    d = Vector(at) - Vector(loc); q = d.to_track_quat('-Z', 'Y'); o.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
def strip(loc, at, w, h, watts, rgb=(1, 1, 1), spread=3.14159, roll=0.0, seen=False):
    l = bpy.data.lights.new('strip', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color, l.spread = w, h, watts, rgb, spread; o = _link(bpy.data.objects.new('strip', l)); o.visible_camera = seen; _aim(o, loc, at, roll); return o

def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes['Principled BSDF']
def metal(name, rgb=(.6, .62, .65), rough=.25, aniso=0.0, coat=0.0):
    m, b = _mat(name); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = rough; b.inputs['Anisotropic'].default_value = aniso; b.inputs['Coat Weight'].default_value = coat; return m
def glass(name, rgb=(1, 1, 1), rough=0.0, ior=1.5):
    m, b = _mat(name); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Transmission Weight'].default_value = 1; b.inputs['Roughness'].default_value = rough; b.inputs['IOR'].default_value = ior; return m
def glow(name, rgb=(.7, .87, 1), strength=5.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new('ShaderNodeEmission'); o = n.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = strength; m.node_tree.links.new(e.outputs[0], o.inputs[0]); return m

def mesh(name, verts, faces, mat=None, smooth=False):   # numpy in, object out (faces: n x 3 or n x 4)
    v, f = np.asarray(verts, np.float32), np.asarray(faces, np.int32); me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); k = f.shape[1]
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype=np.int32)); me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    if mat: me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me))

def camera(lens=50, fstop=2.0, sensor=24, blades=9):
    c = bpy.data.cameras.new('cam'); o = _link(bpy.data.objects.new('cam', c)); bpy.context.scene.camera = o; c.sensor_fit = 'VERTICAL'; c.sensor_height = sensor; c.lens = lens; c.dof.use_dof = fstop > 0; c.dof.aperture_fstop = max(fstop, .01); c.dof.aperture_blades = blades; c.clip_start, c.clip_end = .001, 1e5; return o
def aim(cam, pos, at, roll=0.0, focus=None):
    pos, at = Vector(pos), Vector(at); _aim(cam, pos, at, roll); cam.data.dof.focus_distance = float(focus) if focus else (at - pos).length

class Path:                                             # natural cubic through keys: position, speed and acceleration without a jump
    def __init__(s, t, y):
        s.t = np.asarray(t, float); y = np.asarray(y, float); s.one = y.ndim == 1; s.y = y.reshape(len(s.t), -1); n = len(s.t); h = s.h = np.diff(s.t); A = np.eye(n); r = np.zeros_like(s.y)
        for i in range(1, n - 1): A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((s.y[i + 1] - s.y[i]) / h[i] - (s.y[i] - s.y[i - 1]) / h[i - 1])
        s.m = np.linalg.solve(A, r)
    def __call__(s, x):
        x = float(np.clip(x, s.t[0], s.t[-1])); i = int(np.clip(np.searchsorted(s.t, x) - 1, 0, len(s.h) - 1)); h = s.h[i]; a = (s.t[i + 1] - x) / h; b = 1 - a
        v = a * s.y[i] + b * s.y[i + 1] + ((a**3 - a) * s.m[i] + (b**3 - b) * s.m[i + 1]) * h * h / 6; return float(v[0]) if s.one else v
def smooth(a, b, x): k = min(max((x - a) / (b - a), 0), 1); return k * k * k * (k * (k * 6 - 15) + 10)

moving = []                                              # objects whose own movement must blur (the camera always does)
def _keys(o, f):
    for p in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(p, frame=f)
def shoot(pose, t, out, shutter=.5, fps=24):
    sc = bpy.context.scene; obs = [sc.camera, *moving]
    for o in obs: o.animation_data_clear(); o.rotation_mode = 'QUATERNION'
    if shutter > 0:
        got = []                                         # first read where everything is, then write the two keys (never mix: old keys would win)
        for x in (t - shutter / fps / 2, t + shutter / fps / 2): pose(x); bpy.context.view_layer.update(); got.append([o.matrix_world.decompose() for o in obs])
        for f in (0, 1):
            for o, (l, q, s) in zip(obs, got[f]):
                if f and q.dot(got[0][obs.index(o)][1]) < 0: q = -q
                o.location, o.rotation_quaternion, o.scale = l, q, s; _keys(o, f)
        for o in obs:
            for fc in _curves(o):
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        sc.render.use_motion_blur = True; sc.render.motion_blur_position = 'START'; sc.frame_set(0)
    else: pose(t); sc.render.use_motion_blur = False
    sc.cycles.seed = int(round(t * 1000)); sc.render.filepath = os.path.abspath(out); k = time.time(); bpy.ops.render.render(write_still=True); return time.time() - k
def _curves(o):
    a = o.animation_data.action if o.animation_data else None
    if a is None: return []
    if hasattr(a, 'fcurves'): return list(a.fcurves)
    return [fc for ly in a.layers for st in ly.strips for bag in st.channelbags for fc in bag.fcurves]
def film(pose, t0, t1, fps, folder, part=(0, 1), shutter=.5):
    os.makedirs(folder, exist_ok=True); n = int(round((t1 - t0) * fps))
    for i in range(part[0], n, part[1]):
        p = f'{folder}/{i:04d}.png'
        if os.path.exists(p): continue
        s = shoot(pose, t0 + i / fps, p + '.tmp.png', shutter, fps); os.replace(p + '.tmp.png', p); print(f'{i + 1}/{n}  {s:.0f} s', flush=True)
