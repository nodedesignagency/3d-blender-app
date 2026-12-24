"""The music box, drawn in Blender.  python scene.py out.png [scale%] [samples] [-close]

An upright drum. Each ring is a habit and each column a day: a pin for a day it was kept, an
empty hole for a day it wasn't. The drum turns to the left past a steel comb whose teeth carry
the habits' names; a pin that has just been plucked is hot, and cools as it moves away.
X is right, -Y is towards the camera, Z up."""
import bpy, bmesh, math, os, random, sys, time
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('-')]
OUT = args[0]; SCALE = int(args[1]) if len(args) > 1 else 100; SAMPLES = int(args[2]) if len(args) > 2 else 160

HABITS = ['Water', 'Walk', 'Read', 'Stretch', 'Cook', 'Write', 'Sleep']
DAYS, TODAY = 31, 24
R, ROW = 1.20, .475                       # the drum's radius, and a ring's height
PHI = math.radians(50)                    # where the comb touches: this far round to the right
STEP = 2 * math.pi / DAYS
PIN, OUTP = .047, .10                     # a pin's radius, and how far it stands out
# days missed, by habit (what's silent in the song)
MISSED = {'Water': {14, 19}, 'Walk': {12, 17, 18, 22}, 'Read': {13, 16, 21, 24}, 'Stretch': {11, 12, 15, 18, 20, 23},
          'Cook': {14, 15, 19, 21}, 'Write': {12, 13, 17, 20, 22, 23}, 'Sleep': {16, 24}}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- materials
def mat(name, color, rough, metal, emit=None, power=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; i = m.node_tree.nodes['Principled BSDF'].inputs
    i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal
    if emit: i['Emission Color'].default_value = (*emit, 1); i['Emission Strength'].default_value = power
    return m

def grain(m, scale, amount):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; base = b.inputs['Roughness'].default_value; N = nt.nodes.new
    tc, mp, nz, mr = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexNoise'), N('ShaderNodeMapRange')
    mp.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 5
    mr.inputs['To Min'].default_value = base - amount; mr.inputs['To Max'].default_value = base + amount
    for a, b_ in ((tc.outputs['Object'], mp.inputs['Vector']), (mp.outputs['Vector'], nz.inputs['Vector']), (nz.outputs['Fac'], mr.inputs['Value']), (mr.outputs['Result'], b.inputs['Roughness'])): nt.links.new(a, b_)
    return m

def round_normals(m):
    """Shades a face as part of a true cylinder, however the holes have cut it up."""
    nt = m.node_tree; N = nt.nodes.new; tc, mul, nor = N('ShaderNodeTexCoord'), N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = (1, 1, 0); nor.operation = 'NORMALIZE'
    nt.links.new(tc.outputs['Object'], mul.inputs[0]); nt.links.new(mul.outputs[0], nor.inputs[0]); nt.links.new(nor.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); return m

DRUM = (.105, .105, .115)
side = round_normals(grain(mat('drum side', DRUM, .30, 1), (3, 3, 60), .05))
lip = mat('drum lip', DRUM, .24, 1)
gun = grain(mat('gunmetal', (.10, .10, .11), .30, 1), (6, 6, 6), .05)
steel = grain(mat('comb steel', (.50, .51, .54), .24, 1), (2.5, 14, 2.5), .05)
gold = mat('gold', (1.0, .58, .17), .16, 1)
hole = mat('hole', (.012, .012, .013), .5, .5)
ink = mat('letter', (.012, .012, .014), .5, .3)
pale = mat('number', (.72, .72, .74), .4, .2)
floor = mat('floor', (.008, .012, .022), .30, 0)
# a pin on the comb is hot; a day later it's nearly gold again
HEAT = [mat(f'hot {i}', (1.0, .5, .13), .3, 1, emit=c, power=p) for i, (c, p) in enumerate([((1, .30, .02), 8), ((1, .20, .006), 1.9), ((1, .13, .003), .85), ((1, .10, .002), .32)])]

# ---------- shapes
def obj(me, name, *mats):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    return o

def lathe(name, prof, *mats, n=256, pick=None):
    """prof: (radius, z), bottom up. pick(i) gives the material of the i-th band."""
    bm = bmesh.new(); rows = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in prof]
    for k, (p, q) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            f = bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i])); f.smooth = True
            if pick: f.material_index = pick(k)
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return obj(me, name, *mats)

def soft(r, z0, z1, b, k=5):
    """The side of a round slab with rounded edges."""
    return [(r - b + b * math.sin(math.pi / 2 * i / k), z0 + b - b * math.cos(math.pi / 2 * i / k)) for i in range(k + 1)] \
         + [(r - b + b * math.cos(math.pi / 2 * i / k), z1 - b + b * math.sin(math.pi / 2 * i / k)) for i in range(k + 1)]

def around(a, r, z): return Vector((r * math.sin(a), -r * math.cos(a), z))
def facing(a, r, z):
    """Stands on the drum at angle a: local Z points out of it, local Y up, local X to the right."""
    m = Matrix((( math.cos(a), 0, math.sin(a)), (math.sin(a), 0, -math.cos(a)), (0, 1, 0))).to_4x4(); m.translation = around(a, r, z); return m
def bake(o):
    """Turns an object and its modifiers into a plain mesh."""
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; return o
def cut(o, c):
    d = o.modifiers.new('cut', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.object = c; d.solver = 'EXACT'; d.material_mode = 'TRANSFER'
    bake(o); bpy.data.objects.remove(c); return o
FONTS = {k: bpy.data.fonts.load(f'{HERE}/fonts/Geist-{k}.ttf') for k in ('Black', 'SemiBold')}
def words(text, size, m, font='SemiBold', depth=.002, align='CENTER'):
    c = bpy.data.curves.new(text, 'FONT'); c.body = text; c.font = FONTS[font]; c.size = size; c.extrude = depth; c.align_x = align; c.align_y = 'CENTER'
    o = bpy.data.objects.new(text, c); sc.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.materials.clear(); return obj(me, text, m)

def row(i): return (3 - i) * ROW
def day_angle(d): return PHI - (TODAY - d) * STEP

# ---------- the drum: a ring for each habit
b = .016
stud = lathe('pin', [(PIN, -.05), (PIN, OUTP - .03)] + [(PIN * math.cos(t), OUTP - .03 + .03 * math.sin(t)) for t in (.4, .8, 1.15, 1.45)], gold, n=24).data
for i, h in enumerate(HABITS):
    z = row(i); prof = soft(R, z - ROW / 2 + .004, z + ROW / 2 - .004, b); mid = b and 5
    ring = lathe(h + ' ring', prof, side, lip, hole, n=372, pick=lambda k: 0 if k == mid else 1)
    bm = bmesh.new()
    for d in range(1, DAYS + 1):                            # every day has a hole; a pin fills it if it was kept
        bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=PIN * 1.12, radius2=PIN * 1.12, depth=.16, matrix=facing(day_angle(d), R, z))
    me = bpy.data.meshes.new('holes'); bm.to_mesh(me); bm.free(); cut(ring, obj(me, 'holes', hole))
    for d in range(1, TODAY + 1):
        if d in MISSED[h]: continue
        p = bpy.data.objects.new(f'{h} {d}', stud); sc.collection.objects.link(p); p.matrix_world = facing(day_angle(d), R, z)
        if TODAY - d < len(HEAT): p.material_slots[0].link = 'OBJECT'; p.material_slots[0].material = HEAT[TODAY - d]

BOT, TOP = row(6) - ROW / 2, row(0) + ROW / 2
lathe('days', soft(R + .10, BOT - .34, BOT - .012, .03), gun, n=256)                # the days' collar
for d in range(1, DAYS + 1):
    w = words(str(d), .135, HEAT[1] if d == TODAY else pale, 'SemiBold', .003); w.matrix_world = facing(day_angle(d), R + .101, BOT - .175)
lathe('foot', soft(R - .16, BOT - .52, BOT - .33, .02), gun)
# the cap: a milled edge to turn it by, a dished top and the shaft
n = 220; bm = bmesh.new(); prof = soft(R + .05, TOP + .012, TOP + .24, .03, 4); rows = []
for r, z in prof: rows.append([bm.verts.new(((r - (.018 if k % 2 else 0)) * math.cos(math.pi * k / n), (r - (.018 if k % 2 else 0)) * math.sin(math.pi * k / n), z)) for k in range(2 * n)])
for p, q in zip(rows, rows[1:]):
    for k in range(2 * n): bm.faces.new((p[k], p[(k + 1) % (2 * n)], q[(k + 1) % (2 * n)], q[k]))
bm.faces.new(rows[-1]); me = bpy.data.meshes.new('cap'); bm.to_mesh(me); bm.free(); obj(me, 'cap', gold)
lathe('cap top', [(R - .04, TOP + .20), (R - .04, TOP + .246), (R - .06, TOP + .25), (R - .10, TOP + .225), (.34, TOP + .225), (.33, TOP + .30), (.31, TOP + .315), (.13, TOP + .315), (.13, TOP + .36)], gun)
lathe('stem', soft(.075, TOP + .34, TOP + .56, .012, 3), gold, n=64)
# the wind-up key: two loops and a waist, drawn flat and given thickness
cu = bpy.data.curves.new('key', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .034; cu.bevel_depth = .020; cu.bevel_resolution = 4
def loop(pts):
    q = cu.splines.new('POLY'); q.points.add(len(pts) - 1); q.use_cyclic_u = True
    for v, (x, z_) in zip(q.points, pts): v.co = (x, z_, 0, 1)
C, A, B = .30, .235, .125                                   # where a loop sits, its outside and its hole
def edge_y(x):                                              # the outline: two circles joined by a smooth waist
    d = abs(abs(x) - C); ring_y = math.sqrt(max(A * A - d * d, 0)); t = max(0, 1 - abs(x) / .20)
    return max(ring_y, .115 * (1 if abs(x) < .20 else 0) + .0 * t)
xs = [-(C + A) * math.cos(math.pi * i / 160) for i in range(161)]
loop([(x, edge_y(x)) for x in xs] + [(x, -edge_y(x)) for x in xs[::-1][1:-1]])
for q in (-1, 1): loop([(q * C + B * math.cos(2 * math.pi * i / 48), B * math.sin(2 * math.pi * i / 48)) for i in range(48)])
key = bpy.data.objects.new('key', cu); sc.collection.objects.link(key); cu.materials.append(gold)
key.location = (0, 0, TOP + .60); key.rotation_euler = (math.pi / 2, 0, math.radians(-24))

# ---------- the comb
u = around(PHI + math.radians(2.6), 1, 0); up = Vector((0, 0, 1)); nrm = u.cross(up)
TIP = R + .035; LONG = 3.4; T = .085; H = ROW * .425
for i, h in enumerate(HABITS):
    pts = [(TIP, -.045), (TIP + .30, -H), (TIP + LONG, -H), (TIP + LONG, H), (TIP + .30, H), (TIP, .045)]
    bm = bmesh.new(); a = [bm.verts.new((x, y, 0)) for x, y in pts]; c = [bm.verts.new((x, y, T)) for x, y in pts]
    bm.faces.new(a[::-1]); bm.faces.new(c)
    for k in range(6): bm.faces.new((a[k], a[(k + 1) % 6], c[(k + 1) % 6], c[k]))
    me = bpy.data.meshes.new(h + ' tooth'); bm.to_mesh(me); bm.free(); o = obj(me, h + ' tooth', steel, ink)
    d = o.modifiers.new('bevel', 'BEVEL'); d.width = .014; d.segments = 4; d.limit_method = 'ANGLE'; bake(o)
    w = words(h, .25, ink, 'SemiBold', .022, 'LEFT'); w.location = (TIP + .36, -.008, T); bpy.context.view_layer.update(); cut(o, w)
    m = Matrix((u, up, nrm)).transposed().to_4x4(); m.translation = nrm * -.01 + up * row(i); o.matrix_world = m

# ---------- the room
FLOOR = BOT - .52
# floor and wall are one sheet, curved where they meet, glossy below and matt above, so there's no line between them
bm = bmesh.new(); prof = [(-30, 0), (3, 0)] + [(3 + 6 * math.sin(t * math.pi / 48), 6 - 6 * math.cos(t * math.pi / 48)) for t in range(1, 25)] + [(9, 30)]
ends = [[bm.verts.new((x, y_, FLOOR + z_)) for y_, z_ in prof] for x in (-30, 30)]
for k in range(len(prof) - 1): f = bm.faces.new((ends[0][k], ends[1][k], ends[1][k + 1], ends[0][k + 1])); f.smooth = True
me = bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free(); obj(me, 'floor', floor)
nt = floor.node_tree; N = nt.nodes.new; g, x_, m1, m2 = N('ShaderNodeNewGeometry'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeMapRange'), N('ShaderNodeMapRange'); hue = N('ShaderNodeCombineColor')
nt.links.new(g.outputs['Position'], x_.inputs[0]); B_ = nt.nodes['Principled BSDF']
for q, lo, hi in ((m1, .30, .85), (m2, .010, .034)):
    q.interpolation_type = 'SMOOTHSTEP'; q.inputs['From Min'].default_value = FLOOR; q.inputs['From Max'].default_value = FLOOR + 1.6; q.inputs['To Min'].default_value = lo; q.inputs['To Max'].default_value = hi; nt.links.new(x_.outputs['Z'], q.inputs['Value'])
nt.links.new(m1.outputs['Result'], B_.inputs['Roughness'])
for k in range(3): nt.links.new(m2.outputs['Result'], hue.inputs[k])
nt.links.new(hue.outputs[0], B_.inputs['Base Color'])

# ---------- light
def area(loc, aim, size, tall, power, color):
    l = bpy.data.lights.new('light', 'AREA'); l.shape = 'RECTANGLE'; l.size = size; l.size_y = tall; l.energy = power; l.color = color
    o = bpy.data.objects.new('light', l); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o); return o
def at(deg, dist, z): a = math.radians(deg); return (dist * math.sin(a), -dist * math.cos(a), z)
warm = area(at(-34, 6, .4), (0, 0, -.2), .8, 5, 165, (1, .80, .66))           # key: a tall warm strip, front left
cool = area(at(-78, 6, -1.5), (.8, -.8, -.7), 1.6, 5.5, 135, (.62, .78, 1))    # cool, from the left: the comb's face mirrors this one
red = area(at(-128, 5, .2), (0, 0, 0), .7, 5, 260, (1, .06, .04))            # red, on the drum's left edge
area(at(100, 6, .6), (1.4, -.8, 0), 2.5, 4, 260, (.08, .36, 1))        # blue, from the right along the comb
area((1.5, 5, 5.5), (0, 0, 1.6), 4, 2, 190, (.55, .70, 1))             # from behind and above: the cap's top
area((.6, 5.0, 1.6), (1.0, 9, 1.0), 2.5, 2.5, 250, (.04, .22, .95))       # a pool of blue on the wall
fill = area(at(34, 7, .2), (0, 0, -.1), 1.1, 5, 32, (.80, .84, 1))      # so the empty holes by the comb can be seen
only = bpy.data.collections.new('not on the floor'); only.objects.link(bpy.data.objects['floor'])
only.collection_objects[0].light_linking.link_state = 'EXCLUDE'         # these would muddy the floor, where the words go
for q in (warm, red, cool, fill): q.light_linking.receiver_collection = only
w = bpy.data.worlds.new('world'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.004, .006, .011, 1)

# ---------- camera
cam = bpy.data.cameras.new('cam'); c = bpy.data.objects.new('cam', cam); sc.collection.objects.link(c); sc.camera = c
CENTRE = Vector((.60, 0, -1.14)); el = math.radians(15); dist = 17
c.location = CENTRE + dist * Vector((0, -math.cos(el), math.sin(el))); c.rotation_euler = (CENTRE - c.location).to_track_quat('-Z', 'Y').to_euler()
WIDE = 4.22; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 36 * dist / WIDE
cam.dof.use_dof = True; cam.dof.focus_distance = (around(PHI, R, 0) - c.location).length; cam.dof.aperture_fstop = .9

# ---------- render
sc.render.engine = 'CYCLES'; y = sc.cycles; y.samples = SAMPLES; y.use_denoising = True; y.use_adaptive_sampling = True; y.adaptive_threshold = .015
y.max_bounces = 7; y.sample_clamp_indirect = 6; y.caustics_reflective = False; y.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1179, 2556, SCALE
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3
if '-close' in sys.argv:
    sc.render.use_border = sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = .3, 1, .52, .76
sc.render.filepath = OUT; t = time.time(); bpy.ops.render.render(write_still=True); print('SECONDS %.1f' % (time.time() - t))
