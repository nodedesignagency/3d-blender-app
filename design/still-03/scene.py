"""The card press, drawn in Blender.  python scene.py out.png [scale%] [samples] [-name MILO] [-card] [-head]

A huge steel press has just lifted off a black metal card, and the name it stamped is still hot.
One unit is an inch. X is right, -Y towards the camera, Z up; the rollers' tops are z = 0."""
import bpy, bmesh, math, os, sys, tempfile, time
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); argv = sys.argv[1:]
NAME = argv[argv.index('-name') + 1] if '-name' in argv else 'MILO'
pos = [a for i, a in enumerate(argv) if not a.startswith('-') and (i == 0 or argv[i-1] != '-name')]
OUT = pos[0]; SCALE = int(pos[1]) if len(pos) > 1 else 100; SAMPLES = int(pos[2]) if len(pos) > 2 else 200

W, H, T, CR = 3.37, 2.125, .075, .125            # the card
GAP = 1.95                                       # how far the die has lifted
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

# ---------- materials
class Mat:
    """A principled material with a few helpers for wear."""
    def __init__(s, name, color, rough, metal, coat=0):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.b = s.nt.nodes['Principled BSDF']; s.rough = rough
        i = s.b.inputs; i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal; i['Coat Weight'].default_value = coat
        s.co = s.n('ShaderNodeTexCoord').outputs['Object']; s.h = []
    def n(s, t, **k):
        x = s.nt.nodes.new(t)
        for a, v in k.items():
            if a in x.inputs: x.inputs[a].default_value = v
            else: setattr(x, a, v)
        return x
    def link(s, a, b): s.nt.links.new(a, b)
    def noise(s, scale, detail=5, rough=.55, to=(0, 1), clip=(0, 1)):
        mp = s.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; s.link(s.co, mp.inputs[0]); z = s.n('ShaderNodeTexNoise', Detail=detail, Roughness=rough, Scale=1.0); s.link(mp.outputs[0], z.inputs[0])
        r = s.n('ShaderNodeMapRange'); [setattr(r.inputs[k], 'default_value', v) for k, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), (*clip, *to))]; s.link(z.outputs[0], r.inputs[0]); return r.outputs[0]
    def math(s, op, a, b): x = s.n('ShaderNodeMath', operation=op); [s.link(v, x.inputs[k]) if hasattr(v, 'links') else setattr(x.inputs[k], 'default_value', v) for k, v in enumerate((a, b))]; return x.outputs[0]
    def worn(s, lines, blot=.10, fine=.10, bump=.004):
        """Smears of oil, and fine tool marks that run one way."""
        big = s.noise((.9, .9, .9), 7, .62, (-blot, blot), (.3, .7)); grain = s.noise(lines, 3, .6, (-fine, fine), (.25, .75))
        s.link(s.math('MAXIMUM', s.math('ADD', s.math('ADD', big, grain), s.rough), .04), s.b.inputs['Roughness']); s.h.append((grain, bump)); return s
    def scratches(s, scale=(1.2, 26, 1.2), turn=.5, amount=.14):
        mp = s.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; mp.inputs['Rotation'].default_value = (0, 0, turn); s.link(s.co, mp.inputs[0]); z = s.n('ShaderNodeTexNoise', Detail=2, Scale=3.0); s.link(mp.outputs[0], z.inputs[0])
        r = s.n('ShaderNodeMapRange'); [setattr(r.inputs[k], 'default_value', v) for k, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), (.70, .74, 0, amount))]; s.link(z.outputs[0], r.inputs[0]); s.h.append((r.outputs[0], -.006)); return s
    def done(s):
        last = None
        for v, d in s.h:
            bp = s.n('ShaderNodeBump', Strength=1.0, Distance=d); s.link(v, bp.inputs['Height'])
            if last: s.link(last, bp.inputs['Normal'])
            last = bp.outputs[0]
        if last: s.link(last, s.b.inputs['Normal'])
        return s.m
ram = Mat('ram', (.17, .175, .185), .40, 1).worn((3, 3, 90), .10, .10, .003).scratches((1, 1, 22), .3).done()
holder = Mat('holder', (.23, .235, .25), .33, 1).worn((70, 3, 3), .10, .09, .0025).scratches((1.2, 1.2, 26), .2).done()
die = Mat('die', (.50, .50, .53), .26, 1).worn((90, 4, 4), .08, .06, .0015).done()
worn = Mat('worn edge', (.40, .40, .43), .50, 1).worn((9, 9, 9), .22, .12, .006).done()
bolt = Mat('bolt', (.055, .056, .062), .34, 1).worn((20, 20, 20), .12, .05, .002).done()
column = Mat('column', (.50, .51, .54), .10, 1).worn((3, 3, 50), .05, .04, .0008).done()
roll = Mat('roller', (.085, .088, .097), .27, 1).worn((3, 3, 80), .06, .07, .0016).scratches((26, 1.2, 1.2), .15).done()
black = mat_black = Mat('black metal', (.018, .018, .021), .36, .85).worn((5, 160, 5), .06, .06, .0009)
cutedge = Mat('cut edge', (.72, .72, .75), .18, 1).worn((40, 40, 40), .05, .05, .001).done()
chip = Mat('chip', (.50, .40, .24), .28, 1).worn((40, 40, 40), .06, .05, .001).done()
seam = Mat('seam', (.02, .018, .015), .6, 0).done(); void = Mat('void', (.004, .004, .005), .7, 0).done()

# ---------- shapes
def obj(me, name, *mats):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    return o
def prism(name, pts, z0, z1, m, chamfer=0, edge=None, seg=1, loc=(0, 0, 0)):
    bm = bmesh.new(); a = [bm.verts.new((x, y, z0)) for x, y in pts]; b = [bm.verts.new((x, y, z1)) for x, y in pts]; n = len(pts)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(me, name, m, *([edge] if edge else [])); o.location = loc
    if chamfer: d = o.modifiers.new('chamfer', 'BEVEL'); d.width = chamfer; d.segments = seg; d.limit_method = 'ANGLE'; d.angle_limit = math.radians(35); d.material = 1 if edge else -1
    return o
def box(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def rounded(w, h, r, n=14):
    p = []
    for cx, cy, a in ((-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270), (w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90)): p += [(cx + r*math.cos(math.radians(a+90*k/n)), cy + r*math.sin(math.radians(a+90*k/n))) for k in range(n+1)]
    return p
def lathe(name, prof, m, n=96, loc=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new(); rows = [[bm.verts.new((r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z)) for i in range(n)] for r, z in prof]
    for p, q in zip(rows, rows[1:]):
        for i in range(n): f = bm.faces.new((p[i], p[(i+1) % n], q[(i+1) % n], q[i])); f.smooth = True
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(me, name, m)
    for i, (p, q) in enumerate(zip(prof, prof[1:])): pass
    d = o.modifiers.new('split', 'EDGE_SPLIT'); d.split_angle = math.radians(40); o.location = loc; o.rotation_euler = rot; return o
def cut(o, c, solver='EXACT'):
    d = o.modifiers.new('cut', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.object = c; d.solver = solver; d.material_mode = 'TRANSFER'
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(c)
FONT = {k: bpy.data.fonts.load(f'{HERE}/fonts/{f}.ttf') for k, f in (('stamp', 'Archivo-Stamp'), ('mark', 'Geist-SemiBold'))}
def words(t, size, m, depth, font='stamp', space=1):
    c = bpy.data.curves.new(t, 'FONT'); c.body = t; c.font = FONT[font]; c.size = size; c.extrude = depth; c.align_x = c.align_y = 'CENTER'; c.space_character = space; c.resolution_u = 10
    o = bpy.data.objects.new(t, c); sc.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.materials.clear(); return obj(me, t, m)

# ---------- the name, as hot metal
name = words(NAME, 1.0, None, .036, space=1.02); xs = [v.co.x for v in name.data.vertices]; ys = [v.co.y for v in name.data.vertices]
fit = min((W - .62) / (max(xs) - min(xs)), .98 / (max(ys) - min(ys))); mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2; NY = -.30
for v in name.data.vertices: v.co = ((v.co.x - mx) * fit, (v.co.y - my) * fit + NY, v.co.z)
# a map of the heat in the card, blurred out from the letters
from PIL import Image, ImageDraw, ImageFilter
PX = 1600; im = Image.new('L', (PX, int(PX * H / W)), 0); dr = ImageDraw.Draw(im); put = lambda v: ((v.co.x + W/2) / W * PX, (H/2 - v.co.y) / W * PX)
name.data.calc_loop_triangles()
for t in name.data.loop_triangles:
    if abs(t.normal.z) > .9: dr.polygon([put(name.data.vertices[i]) for i in t.vertices], fill=255)
near, far = im.filter(ImageFilter.GaussianBlur(PX * .012)), im.filter(ImageFilter.GaussianBlur(PX * .045))
heat = Image.merge('RGB', (im, near, far)); hp = os.path.join(tempfile.mkdtemp(), 'heat.png'); heat.save(hp); img = bpy.data.images.load(hp); img.colorspace_settings.name = 'Non-Color'
def heatmap(M):
    mp = M.n('ShaderNodeMapping'); mp.inputs['Location'].default_value = (.5, .5, 0); mp.inputs['Scale'].default_value = (1/W, 1/H, 1); M.link(M.co, mp.inputs[0]); tx = M.n('ShaderNodeTexImage', extension='EXTEND'); tx.image = img; M.link(mp.outputs[0], tx.inputs[0]); sp = M.n('ShaderNodeSeparateColor'); M.link(tx.outputs[0], sp.inputs[0]); return sp.outputs
HEAT = []
def heat_of(M): v = M.n('ShaderNodeValue'); v.outputs[0].default_value = 1; HEAT.append(v); return v.outputs[0]
# in the letters: brightest in the middle of a stroke, patchy, cooling from the edges in
hot = Mat('hot', (.42, .42, .44), .27, 1).worn((4, 150, 4), .07, .09, .0014); _, nr, _ = heatmap(hot); hh = heat_of(hot); level = hot.math('MULTIPLY', hot.math('MULTIPLY', hot.math('POWER', nr, 1.5), hot.noise((9, 9, 9), 7, .68, (.66, 1.10), (.32, .62))), hh)
tint = hot.n('ShaderNodeValToRGB'); hot.link(hot.math('ADD', nr, hot.noise((3, 3, 3), 4, .6, (-.16, .16), (.3, .7))), tint.inputs[0]); te = tint.color_ramp.elements       # the colours steel keeps once it has cooled
te[0].position = .40; te[0].color = (.30, .215, .12, 1); te[1].position = .84; te[1].color = (.30, .305, .32, 1)
for p, c in ((.52, (.215, .155, .145, 1)), (.62, (.17, .165, .205, 1)), (.72, (.20, .225, .27, 1))): q = te.new(p); q.color = c
scale = hot.n('ShaderNodeMix', data_type='RGBA'); hot.link(hot.math('MINIMUM', hot.math('MULTIPLY', hh, 4.0), 1.0), scale.inputs[0]); hot.link(tint.outputs[0], scale.inputs[6]); scale.inputs[7].default_value = (.02, .014, .012, 1); hot.link(scale.outputs[2], hot.b.inputs['Base Color'])
ramp = hot.n('ShaderNodeValToRGB'); hot.link(level, ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].position = .10; e[0].color = (.10, .004, .001, 1); e[1].position = .95; e[1].color = (1, .46, .030, 1)
for p, c in ((.35, (.55, .030, .0005, 1)), (.62, (1, .20, .002, 1))): q = e.new(p); q.color = c
hot.link(ramp.outputs[0], hot.b.inputs['Emission Color']); hot.link(hot.math('ADD', hot.math('MULTIPLY', level, 2.1), hot.math('MULTIPLY', hh, .30)), hot.b.inputs['Emission Strength']); name.data.materials[0] = hot.done()
# round them: the black metal glows a dull red and has gone rougher
_, nr, fr = heatmap(mat_black); mat_black.b.inputs['Emission Color'].default_value = (1, .06, .008, 1)
mat_black.link(mat_black.math('MULTIPLY', mat_black.math('ADD', mat_black.math('MULTIPLY', mat_black.math('POWER', nr, 2.2), .42), mat_black.math('MULTIPLY', fr, .035)), heat_of(mat_black)), mat_black.b.inputs['Emission Strength']); mat_black.done()

# ---------- the card
card = prism('card', rounded(W, H, CR), 0, T, mat_black.m, .013, cutedge, 1); name.location.z = T; cut(card, name)
bm = bmesh.new(); bm.from_mesh(card.data)                  # the black coat has cracked off the stamp's edge and shows bright steel
rim = [e for e in bm.edges if len(e.link_faces) == 2 and all(abs(v.co.z - T) < 1e-4 and abs(v.co.x) < W/2 - .06 and abs(v.co.y) < H/2 - .06 for v in e.verts) and sorted(abs(f.normal.z) > .9 for f in e.link_faces) == [False, True]]
bmesh.ops.bevel(bm, geom=rim, offset=.0075, segments=1, affect='EDGES', profile=.5, material=1, clamp_overlap=True); bm.to_mesh(card.data); bm.free(); print('rim edges', len(rim))
blank = prism('blank card', rounded(W, H, CR), 0, T, mat_black.m, .013, cutedge, 1); blank.hide_render = True
for o in (card, blank): cut(o, prism('chip well', rounded(.50, .40, .07), T - .012, T + .1, seam, loc=(-W/2 + .62, H/2 - .56, 0)))
pads = [prism('pad', rounded(w, h, .022, 4), T - .012, T + .001, chip, .004, loc=(-W/2 + .62 + x, H/2 - .56 + y, 0)) for x, y, w, h in ((-.165, .125, .14, .105), (-.165, 0, .14, .115), (-.165, -.125, .14, .105), (.165, .125, .14, .105), (.165, 0, .14, .115), (.165, -.125, .14, .105), (0, 0, .165, .355))]
turn = bpy.data.objects.new('card on the rollers', None); sc.collection.objects.link(turn)
for o in (card, blank, *pads): o.parent = turn
turn.rotation_euler.z = math.radians(-2.2); turn.location = (.02, -.06, .003)

before = set(bpy.data.objects)
# ---------- the press: a die the size of the card, a holder, and a ram too big for the screen
prism('die', rounded(W + .05, H + .05, CR + .02), GAP, GAP + .46, die, .026, worn, 2); prism('die line', rounded(W - .05, H - .05, CR), GAP + .46, GAP + .50, void)
prism('holder', box(-2.22, 2.22, -1.42, 1.6), GAP + .50, GAP + 1.12, holder, .028, worn)
prism('gap line', box(-2.24, 2.24, -1.47, 1.6), GAP + 1.12, GAP + 1.16, void)
r = prism('ram', box(-7, 7, -1.95, 3.2), GAP + 1.16, GAP + 9, ram, .032, worn)
mark = words('40 T', .26, seam, .02, 'mark'); mark.rotation_euler = (math.pi/2, 0, 0); mark.location = (0, -1.95, GAP + 1.62); cut(r, mark)
def screw(x, y, z, s=1):
    """A socket-cap screw in a front face, sunk in a ring."""
    lathe('ring', [(.215*s, 0), (.215*s, .012), (.205*s, .02), (.170*s, .02), (.165*s, .004)], worn, 48, (x, y, z), (math.pi/2, 0, 0)); lathe('head', [(.155*s, 0), (.155*s, .085*s), (.14*s, .10*s)], bolt, 48, (x, y, z), (math.pi/2, 0, 0)); lathe('hex', [(.078*s, .0), (.078*s, .1012*s)], void, 6, (x, y, z), (math.pi/2, .3 + x, 0))
for x in (-1.78, -.60, .60, 1.78): screw(x, -1.42, GAP + .82, .92)
for x in (-1.32, 1.32): screw(x, -1.95, GAP + 2.02, 1.35)
press = bpy.data.objects.new('press', None); sc.collection.objects.link(press)
for o in set(bpy.data.objects) - before - {press}: o.parent = press
for x in (-2.75, 2.75): lathe('column', [(.52, -3), (.52, 9)], column, 128, (x, 2.55, 0))

# ---------- the rollers
RR, STEP = .335, .72
ROLLERS = []
for k in range(-11, 13):                         # each turned its own way, so the wear doesn't line up
    o = lathe('roller', [(RR - .02, -7), (RR, -6.98), (RR, 6.98), (RR - .02, 7)], roll, 96, (0, k * STEP + .18, -RR)); o.rotation_mode = 'ZYX'; o.rotation_euler = (0, math.pi/2, k * 1.7); ROLLERS.append(o)
prism('dark', box(-20, 20, -20, 30), -4, -3.9, void)

# ---------- light: one hard one, and what the hot name gives off
def area(loc, aim, sx, sy, power, color):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = power; l.color = color; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o); return o
key = area((7.0, -7.5, 7.5), (0, -1.2, 2.2), .8, .8, 3600, (.80, .89, 1))
area((0, 9.5, 6.4), (0, 0, 0), 7, .5, 160, (.62, .78, 1))                       # a thin strip behind, only to be mirrored in the black card
w_ = bpy.data.worlds.new('w'); sc.world = w_; w_.use_nodes = True; w_.node_tree.nodes['Background'].inputs[0].default_value = (.0025, .003, .004, 1)

# ---------- camera: close, looking down past the press
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, -6.75, 5.0); AIM = Vector((0, 0, 1.0)); co.rotation_euler = (AIM - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 74
cam.dof.use_dof = True; cam.dof.focus_distance = (Vector((0, NY, T)) - co.location).dot((AIM - co.location).normalized()); cam.dof.aperture_fstop = 2.2

# ---------- render
sc.render.engine = 'CYCLES'; y = sc.cycles; y.samples = SAMPLES; y.use_denoising = True; y.use_adaptive_sampling = True; y.adaptive_threshold = .012; y.max_bounces = 6; y.sample_clamp_indirect = 5; y.caustics_reflective = y.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1179, 2556, SCALE; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
for flag, b in (('-card', (0, 1, .26, .52)), ('-head', (0, 1, .62, .9))):
    if flag in argv: sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = b
if '-build' not in argv: sc.render.filepath = OUT; t = time.time(); bpy.ops.render.render(write_still=True); print('SECONDS %.1f' % (time.time() - t))
