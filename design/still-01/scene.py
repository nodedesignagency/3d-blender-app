"""The press, drawn in Blender.  python scene.py out.png [scale%] [samples]

A belt printed with the days of the week runs under a press. On Friday the press comes down
and cuts a slab, your pay, into three pieces: Bills, Tax and Yours. Yours is the gold one.
+X runs down the belt (to the lower right), +Y across it, Z up."""
import bpy, bmesh, math, os, sys, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('-')]
OUT = args[0]; SCALE = int(args[1]) if len(args) > 1 else 100; SAMPLES = int(args[2]) if len(args) > 2 else 160

LIFT = 1.62          # gap between the die and the slab
CELL = 1.42          # one day on the belt
BELT_W = 2.9         # across
SLAB = 2.0; SLAB_H = .30; TRAY_H = .13
GAP = .075           # how far the cut pieces have drawn apart
# where the pieces are cut, as shares of the slab
BILLS, TAX = .46, .44

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- materials
def mat(name, color, rough, metal, coat=0, emit=None, power=0, aniso=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; i = b.inputs
    i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal
    i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = .12
    if aniso: i['Anisotropic'].default_value = aniso
    if emit: i['Emission Color'].default_value = (*emit, 1); i['Emission Strength'].default_value = power
    return m

def grain(m, scale=(60, 60, 60), amount=.05, bump=.0):
    """Uneven roughness, so metal looks handled and not computed."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; base = b.inputs['Roughness'].default_value
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = 6
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = base - amount; mr.inputs['To Max'].default_value = base + amount
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .002
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

gun = grain(mat('gunmetal', (.115, .117, .125), .30, 1), (9, 9, 9), .05)
steel = grain(mat('steel', (.56, .56, .58), .27, 1), (7, 7, 7), .05)
slabm = grain(mat('slab', (.46, .455, .47), .29, 1), (5, 5, 5), .05)
chrome = mat('chrome', (.80, .80, .82), .09, 1)
gold = grain(mat('gold', (1.0, .56, .16), .25, 1), (5, 5, 5), .04)
beltm = grain(mat('belt', (.70, .71, .74), .38, .55), (3, 3, 3), .06)
edge = mat('belt edge', (.45, .44, .43), .30, 1)
ink = mat('ink', (.006, .006, .007), .42, 0)
cutm = mat('letter', (.02, .02, .022), .45, .4)
floor = mat('floor', (.012, .018, .030), .62, 0)
hot = mat('hot', (0, 0, 0), .5, 0, emit=(1, .27, .045), power=9)

# ---------- shapes
def link(me, name, m, z=0, bevel=0, seg=5):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location.z = z; me.materials.append(m)
    if bevel:
        d = o.modifiers.new('bevel', 'BEVEL'); d.width = bevel; d.segments = seg; d.limit_method = 'ANGLE'; d.angle_limit = math.radians(40); d.harden_normals = True
    for p in me.polygons: p.use_smooth = bool(bevel)       # smoothing a big flat face leaves a seam across it
    return o

def ring(x0, y0, x1, y1, r, n=20):
    """A rectangle's outline, each corner with its own radius: lower left, lower right, upper right, upper left."""
    if not isinstance(r, (list, tuple)): r = [r] * 4
    pts = []
    for (cx, cy, a), q in zip([(x0, y0, 180), (x1, y0, 270), (x1, y1, 0), (x0, y1, 90)], r):
        sx = 1 if cx == x0 else -1; sy = 1 if cy == y0 else -1
        k = n if q > .15 else 6
        for j in range(k + 1):
            t = math.radians(a + 90 * j / k); pts.append((cx + sx * q + q * math.cos(t), cy + sy * q + q * math.sin(t)))
    return pts

def prism(name, pts, h, m, z=0, bevel=.03, seg=5, plane='XY'):
    bm = bmesh.new(); put = (lambda x, y, k: (x, y, k)) if plane == 'XY' else (lambda x, y, k: (k, x, y))
    a = [bm.verts.new(put(x, y, 0)) for x, y in pts]; b = [bm.verts.new(put(x, y, h)) for x, y in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b); n = len(pts)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(me, name, m, z, bevel, seg)

def lathe(name, prof, m, x=0, y=0, n=128):
    """prof: (radius, z) from the bottom up."""
    bm = bmesh.new(); rows = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in prof]
    for p, q in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(me, name, m, 0, .018, 4); o.location.x = x; o.location.y = y; return o

FONTS = {k: bpy.data.fonts.load(f'{HERE}/fonts/Geist-{k}.ttf') for k in ('Black', 'SemiBold')}
def words(text, size, m, loc, font='Black', depth=.002, align='CENTER', sx=1):
    c = bpy.data.curves.new(text, 'FONT'); c.body = text; c.font = FONTS[font]; c.size = size; c.extrude = depth
    c.align_x = align; c.align_y = 'CENTER'; o = bpy.data.objects.new(text, c); sc.collection.objects.link(o)
    o.location = loc; o.scale.x = sx; c.materials.append(m); return o

def engrave(o, text, size, loc, depth=.035):
    """Cuts a word into a piece, and lays black in the bottom of it."""
    c = words(text, size, cutm, (loc[0], loc[1], loc[2]), 'SemiBold', depth)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(c.evaluated_get(dg)); me.materials.clear(); me.materials.append(cutm); t = bpy.data.objects.new(text + ' cutter', me); t.matrix_world = c.matrix_world
    sc.collection.objects.link(t); bpy.data.objects.remove(c); t.hide_render = True; t.display_type = 'WIRE'
    # the flat top stays flat-shaded: smoothed, the cut letters drag its light about
    o.modifiers['bevel'].harden_normals = False
    b = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = b
    if b.has_custom_normals: b.normals_split_custom_set([(0, 0, 0)] * len(b.loops))
    if 'custom_normal' in b.attributes: b.attributes.remove(b.attributes['custom_normal'])
    for q in b.polygons: q.use_smooth = q.area < .02 and abs(q.normal.z) < .9999
    d = o.modifiers.new('engrave', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.object = t; d.solver = 'EXACT'; d.material_mode = 'TRANSFER'

# ---------- the belt
prism('belt', ring(-14, -BELT_W / 2, 14, BELT_W / 2, .001), .20, beltm, -.20, .012, 3)
prism('belt side', ring(-14, -BELT_W / 2 - .02, 14, BELT_W / 2 + .02, .001), .30, edge, -.53, .02, 3)
for i in range(-9, 10):                                     # a hairline between days, and the side plates' joins
    x = (i + .5) * CELL
    prism('line', ring(x - .006, -BELT_W / 2 + .001, x + .006, BELT_W / 2 - .001, .001), .003, ink, 0, 0)
    prism('join', ring(x - .008, -BELT_W / 2 - .024, x + .008, -BELT_W / 2, .001), .30, ink, -.53, 0)
for y in (-BELT_W / 2 + .30, BELT_W / 2 - .30):
    prism('rule', ring(-14, y - .005, 14, y + .005, .001), .003, ink, 0, 0)
WEEK = 'MTWTFSS'
for i in range(-9, 10):
    words(WEEK[(4 + i) % 7], 1.98, ink, (i * CELL, -.02, .002), 'Black', .002)

# ---------- your pay, cut in three
h = SLAB / 2; R = .46; r = .05; g = GAP / 2; TOP = TRAY_H + SLAB_H
prism('tray', ring(-h - .17, -h - .17, h + .17, h + .17, R + .15), TRAY_H, gun, .004, .035)
cx = -h + SLAB * BILLS; cy = h - SLAB * TAX
def pieces(z, height, grow=0, gap=g):
    return [('Bills', (-h - gap - grow, -h - grow, cx - gap, h + grow), (R, r, r, R)),
            ('Tax', (cx + gap, cy + gap, h + gap + grow, h + grow + gap * .0), (r, r, R, r)),
            ('Yours', (cx + gap, -h - grow, h + gap + grow, cy - gap), (r, R, r, r))]
for name, box, rad in pieces(0, SLAB_H):
    o = prism(name, ring(*box, rad), SLAB_H, gold if name == 'Yours' else slabm, TRAY_H + .006, .030, 10)
    if name == 'Yours': YOURS = o
    engrave(o, name, .37, ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, TOP + .006), .03)
# the cut is still hot
prism('hot x', ring(cx - g * .8, -h + .05, cx + g * .8, h - .05, .001), .10, hot, TRAY_H + .006, 0)
prism('hot y', ring(cx, cy - g * .8, h - .03, cy + g * .8, .001), .10, hot, TRAY_H + .006, 0)

# ---------- the press
Z = TOP + LIFT                                              # the die's lower face
for name, box, rad in pieces(0, 0, 0, .022):
    prism('die ' + name, ring(*box, rad), .17, steel, Z, .02, 4)
prism('plate', ring(-h - .12, -h - .12, h + .12, h + .12, R + .1), .24, gun, Z + .17, .045)
P = Z + .41
for x in (-.86, .86):
    for y in (-.86, .86): lathe('bolt', [(.07, P - .01), (.07, P + .035), (.035, P + .036), (.035, P + .012)], steel, x, y, 6)
lathe('foot', [(.50, P), (.50, P + .08), (.36, P + .10), (.36, P + .17)], steel)
lathe('piston', [(.235, P + .1), (.235, P + 1.3)], chrome)
for x, y in ((-.66, -.66), (.66, .66)): lathe('rod', [(.075, P), (.075, P + 1.72)], chrome, x, y, 48)
C = P + .62                                                 # the housing's lower rim
lathe('housing', [(.52, C), (.66, C + .03), (.66, C + .20), (.625, C + .215), (.625, C + .25), (.66, C + .265), (.66, C + 4.5)], gun)
lathe('band', [(.672, C + .72), (.672, C + .79)], gold)

# the frame: one bent bar over the belt
W2 = BELT_W / 2 + .52; T = .40; D = .62; BASE = -1.45; HIGH = C + 1.02
def arch(w, top, rad, n=28):
    return [(-w, BASE)] + [(-w + rad - rad * math.cos(math.pi / 2 * i / n), top - rad + rad * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)] \
         + [(w - rad + rad * math.sin(math.pi / 2 * i / n), top - rad + rad * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)] + [(w, BASE)]
frame = arch(W2 + T, HIGH, .95) + arch(W2, HIGH - T, .56)[::-1]
o = prism('frame', frame, D, gun, 0, .04, 5, 'YZ'); o.location.x = -D / 2
for s in (-1, 1):
    y = s * (W2 + T / 2); prism('shoe', ring(-.47, y - .36, .47, y + .36, .05), .72, gun, BASE - .55, .03, 4)
prism('floor', ring(-40, -40, 40, 40, .1), .1, floor, BASE - .66, 0)

# ---------- light
AIM = Vector((0, 0, .5))
def area(loc, size, power, color, aim=AIM, sy=None, spread=None):
    l = bpy.data.lights.new('light', 'AREA'); l.energy = power; l.color = color; l.size = size
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    if spread: l.spread = math.radians(spread)
    o = bpy.data.objects.new('light', l); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; sc.collection.objects.link(o); return o
area((5.2, 1.2, 3.2), 1.5, 230, (1, .84, .80), (.4, 0, .3))                    # key: pink-white, low from the right
card = area((-3.1, 5.9, 5.0), 2.2, 82, (1, .87, .82), (0, 0, .4))              # what the slab's top mirrors to the camera
blue = [area((-9, 1.8, 2.6), 4, 420, (.10, .42, 1), (-3.5, 0, 0)),             # blue from behind, down the belt
        area((-4.6, -4.2, 1.2), 1.2, 120, (.06, .33, .95), (-1.8, -2, -1), 2.4),
        area((-4.2, -5.2, 2.2), 4, 260, (.05, .28, .95), (-4.0, -5.0, -2))]    # blue on the near leg, and a pool of it on the floor
area((2.4, -4.4, 1.0), .5, 210, (1, .05, .045), (0, -1.4, 2.4), 3.6)           # red, a strip, up the near leg and the housing
amber = area((4.6, -4.0, -.5), 1.4, 190, (1, .50, .07), (1.4, -1.4, -.3), 2.4)   # gold along the belt's edge
area((1.2, 5.5, 5.5), 2.2, 130, (.95, .70, .55), (0, 0, 3))                    # warm rim behind the housing
no_gold = bpy.data.collections.new('not on gold'); no_gold.objects.link(YOURS)  # blue light turns gold green
no_gold.collection_objects[0].light_linking.link_state = 'EXCLUDE'
for b in blue: b.light_linking.receiver_collection = no_gold
no_floor = bpy.data.collections.new('not on the floor'); no_floor.objects.link(bpy.data.objects['floor'])
no_floor.collection_objects[0].light_linking.link_state = 'EXCLUDE'; amber.light_linking.receiver_collection = no_floor
w = bpy.data.worlds.new('world'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.006, .010, .018, 1)

# ---------- camera: a long lens at the isometric angle
cam = bpy.data.cameras.new('cam'); c = bpy.data.objects.new('cam', cam); sc.collection.objects.link(c); sc.camera = c
CENTRE = Vector((0, 0, -.62)); el, az = math.radians(33), math.radians(-45); dist = 34
c.location = CENTRE + dist * Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
c.rotation_euler = (CENTRE - c.location).to_track_quat('-Z', 'Y').to_euler()
WIDE = 5.0; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 36 * dist / WIDE
cam.dof.use_dof = True; cam.dof.focus_distance = (Vector((.5, -.5, TOP)) - c.location).length; cam.dof.aperture_fstop = .55

# ---------- render
sc.render.engine = 'CYCLES'; cy_ = sc.cycles; cy_.samples = SAMPLES; cy_.use_denoising = True; cy_.use_adaptive_sampling = True; cy_.adaptive_threshold = .015
cy_.max_bounces = 7; cy_.sample_clamp_indirect = 8; cy_.caustics_reflective = False; cy_.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1179, 2556, SCALE
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print(e)
sc.view_settings.exposure = .35
if '-slab' in sys.argv:                                       # a close look at the slab only
    sc.render.use_border = sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = .2, .82, .46, .66
sc.render.filepath = OUT; t = time.time(); bpy.ops.render.render(write_still=True); print('SECONDS %.1f' % (time.time() - t))
if '-blend' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.png', '.blend'))
