"""The hold button, from the same metals as the press.  python button.py folder [pixels] [samples]
Four pictures on nothing: up and down, cold and hot. The app fades from up to down under the finger, and uncovers
the hot ones round the groove as it's held. The words on it are the app's: they change."""
import bpy, bmesh, math, os, runpy, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); OUT, PX, SAMPLES = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 480, sys.argv[3] if len(sys.argv) > 3 else '96'
sys.argv = ['scene.py', 'x.png', '100', SAMPLES, '-build']; G = runpy.run_path(HERE + '/scene.py'); sc = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
for o in bpy.data.objects:
    if o.type != 'CAMERA': o.hide_render = True
Mat = G['Mat']

def turned(name, color, rough, lines, fine):
    """Metal cut on a lathe: fine rings, and light that fans out from the middle."""
    m = Mat(name, color, rough, 1); xyz = m.n('ShaderNodeVectorMath', operation='MULTIPLY'); m.link(m.co, xyz.inputs[0]); xyz.inputs[1].default_value = (1, 1, 0); ln = m.n('ShaderNodeVectorMath', operation='LENGTH'); m.link(xyz.outputs[0], ln.inputs[0])
    cx = m.n('ShaderNodeCombineXYZ'); m.link(m.math('MULTIPLY', ln.outputs['Value'], lines), cx.inputs[0]); z = m.n('ShaderNodeTexNoise', Detail=3, Scale=1.0); m.link(cx.outputs[0], z.inputs[0])
    r = m.n('ShaderNodeMapRange'); [setattr(r.inputs[k], 'default_value', v) for k, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), (.3, .7, -fine, fine))]; m.link(z.outputs[0], r.inputs[0]); m.link(m.math('ADD', m.math('ADD', r.outputs[0], m.noise((2, 2, 2), 6, .6, (-.05, .05), (.3, .7))), rough), m.b.inputs['Roughness'])
    m.b.inputs['Anisotropic'].default_value = .82; t = m.n('ShaderNodeTangent', direction_type='RADIAL', axis='Z'); m.link(t.outputs[0], m.b.inputs['Tangent']); m.h.append((r.outputs[0], .004)); return m.done()
capm, bezel = turned('cap', (.46, .465, .485), .36, 95, .09), turned('bezel', (.085, .088, .096), .36, 70, .08)
bright = turned('chamfer', (.60, .60, .63), .28, 60, .05)
# the groove: brightest along its middle, patchy, darker towards the walls
groove = Mat('groove', (.012, .011, .011), .55, .4); hv = groove.n('ShaderNodeValue'); xy = groove.n('ShaderNodeVectorMath', operation='MULTIPLY'); groove.link(groove.co, xy.inputs[0]); xy.inputs[1].default_value = (1, 1, 0); ln = groove.n('ShaderNodeVectorMath', operation='LENGTH'); groove.link(xy.outputs[0], ln.inputs[0])
off = groove.math('ABSOLUTE', groove.math('DIVIDE', groove.math('SUBTRACT', ln.outputs['Value'], .777), .043), 0); level = groove.math('MULTIPLY', groove.math('MAXIMUM', groove.math('SUBTRACT', 1.0, groove.math('MULTIPLY', groove.math('POWER', off, 2.0), .80)), 0), groove.noise((3.4, 3.4, 3.4), 7, .70, (.42, 1.12), (.32, .66)))
ramp = groove.n('ShaderNodeValToRGB'); groove.link(level, ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].position = .05; e[0].color = (.30, .012, .0005, 1); e[1].position = .98; e[1].color = (1, .40, .025, 1); q = e.new(.5); q.color = (1, .145, .003, 1)
groove.link(ramp.outputs[0], groove.b.inputs['Emission Color']); groove.link(groove.math('MULTIPLY', groove.math('ADD', groove.math('MULTIPLY', level, 1.9), .25), hv.outputs[0]), groove.b.inputs['Emission Strength']); groove = groove.done()

def ring(name, prof, m, closed=False, n=256):
    """scene.py's lathe closes both ends with a lid; a ring is open."""
    bm = bmesh.new(); rows = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in prof]
    for p, q in zip(rows, rows[1:]):
        for i in range(n): f = bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i])); f.smooth = True
    if closed: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if closed else None; me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = G['obj'](me, name, m); d = o.modifiers.new('split', 'EDGE_SPLIT'); d.split_angle = math.radians(30); return o
ring('bezel', [(1.0, -.10), (1.0, .085), (.985, .10)], bezel); ring('lip', [(.985, .10), (.985, .1001), (.965, .118), (.835, .118), (.818, .10), (.818, -.06)], bezel); ring('edge', [(.968, .1165), (.985, .0995), (.9855, .099)], bright); ring('inner edge', [(.8345, .1185), (.8175, .1005)], bright)
ring('groove', [(.83, -.05), (.60, -.0499)], groove)
cap = [ring('cap', [(.735, -.2), (.735, .150), (.715, .168)] + [(.715 * (1 - i / 14), .168 - .022 * (1 - (1 - i / 14) ** 2)) for i in range(1, 14)] + [(.004, .146)], capm, True), ring('cap edge', [(.7355, .1495), (.7145, .1688)], bright)]

def area(loc, sx, sy, power, color):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, power, color; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o)
area((3.4, 3.2, 4.0), .9, .9, 400, (.80, .89, 1)); area((-4.2, 1.6, 3.2), .5, 2.4, 80, (.62, .76, 1)); area((-.6, -4.4, 3.4), 1.6, .4, 22, (.80, .88, 1))
cam, co = G['cam'], G['co']; co.location = (0, 0, 14); co.rotation_euler = (0, 0, 0); cam.dof.use_dof = False; cam.sensor_width = 36; cam.lens = 36 * 14 / 2.12; sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = PX; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
for name, down, hot in (('up-cold', 0, 0), ('up-hot', 0, 1), ('down-cold', 1, 0), ('down-hot', 1, 1)):
    for o in cap: o.location.z = -.105 * down
    hv.outputs[0].default_value = hot; sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('DONE', name, flush=True)
