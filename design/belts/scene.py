"""Rough sketches of three belt ideas.  python scene.py crush|sugar|scam out.png [scale%] [samples]
X is right, -Y towards the camera, Z up. The top of the rollers is z = 0."""
import bpy, bmesh, math, os, random, sys, time
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); IDEA, OUT = sys.argv[1:3]
SCALE = int(sys.argv[3]) if len(sys.argv) > 3 else 40; SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 32
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; random.seed(4)

def mat(name, color, rough=.3, metal=0, emit=None, power=0, coat=0, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; i = m.node_tree.nodes['Principled BSDF'].inputs
    i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal; i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = .06
    if sss: i['Subsurface Weight'].default_value = sss; i['Subsurface Radius'].default_value = (.06, .06, .06)
    if emit: i['Emission Color'].default_value = (*emit, 1); i['Emission Strength'].default_value = power
    return m
def obj(me, name, *mats):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    return o
def done(bm, name, m, bevel=0, seg=4, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(me, name, m)
    if smooth:
        for f in me.polygons: f.use_smooth = True
    if bevel: d = o.modifiers.new('bevel', 'BEVEL'); d.width = bevel; d.segments = seg; d.limit_method = 'ANGLE'; d.angle_limit = math.radians(40); d.harden_normals = True
    return o
def outline(w, h, r, n=12):
    p = []
    for cx, cy, a in ((-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270), (w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90)):
        p += [(cx + r*math.cos(math.radians(a+90*k/n)), cy + r*math.sin(math.radians(a+90*k/n))) for k in range(n+1)]
    return p
def prism(name, pts, h, m, bevel=.03, seg=4):
    """A flat shape given height, lying in XY from z = 0 up."""
    bm = bmesh.new(); a = [bm.verts.new((x, y, 0)) for x, y in pts]; b = [bm.verts.new((x, y, h)) for x, y in pts]; n = len(pts)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    return done(bm, name, m, bevel, seg, bool(bevel))
def lathe(name, prof, m, n=128, closed=False, at=(0, 0, 0)):
    bm = bmesh.new(); rows = [[bm.verts.new((r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z)) for i in range(n)] for r, z in prof]
    for p, q in zip(rows, rows[1:] + ([rows[0]] if closed else [])):
        for i in range(n): bm.faces.new((p[i], p[(i+1) % n], q[(i+1) % n], q[i]))
    if not closed: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    o = done(bm, name, m, .012, 3); o.location = at; return o
FONT = {k: bpy.data.fonts.load(f'{HERE}/fonts/Geist-{k}.ttf') for k in ('Black', 'SemiBold')}
def words(t, size, m, depth=.01, font='Black'):
    c = bpy.data.curves.new(t, 'FONT'); c.body = t; c.font = FONT[font]; c.size = size; c.extrude = depth; c.align_x = c.align_y = 'CENTER'
    o = bpy.data.objects.new(t, c); sc.collection.objects.link(o); c.materials.append(m); return o
def group(objs, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new('group', None); sc.collection.objects.link(e)
    for o in objs: o.parent = e
    e.location = loc; e.rotation_euler = rot; return e
UP = (math.pi/2, 0, 0)                                      # stands a flat thing up, facing the camera

# ---------- conveyors
def rounded(r0, r1, z0, z1, b=.03, k=4):
    p = []
    for cx, cz, a in ((r0+b, z0+b, 180), (r1-b, z0+b, 270), (r1-b, z1-b, 0), (r0+b, z1-b, 90)): p += [(cx + b*math.cos(math.radians(a+90*i/k)), cz + b*math.sin(math.radians(a+90*i/k))) for i in range(k+1)]
    return p
def ring_belt(centre, rm, w, roller, rail, inner, glow=None, deep=.42, step=.17):
    lathe('outer rail', rounded(rm+w/2, rm+w/2+.09, -deep, .10), rail, 256, True, (*centre, 0)); lathe('inner rail', rounded(rm-w/2-.09, rm-w/2, -deep, .10), inner, 256, True, (*centre, 0))
    n = int(2*math.pi*rm/step); r = step*.44; bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r*(1-w/2/rm), radius2=r*(1+w/2/rm), depth=w); base = done(bm, 'roller', roller)
    for i in range(n):
        o = base if i == 0 else bpy.data.objects.new('roller', base.data)
        if i: sc.collection.objects.link(o)
        a = 2*math.pi*i/n; o.matrix_world = Matrix.Translation((centre[0]+rm*math.cos(a), centre[1]+rm*math.sin(a), -r)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.pi/2, 4, 'Y')
    if glow: lathe('light under it', [(rm-w/2+.02, -.36), (rm+w/2-.02, -.36), (rm+w/2-.02, -.34), (rm-w/2+.02, -.34)], glow, 256, True, (*centre, 0)); lathe('tray', rounded(rm-w/2, rm+w/2, -deep-.03, -.37, .01), inner, 256, True, (*centre, 0))
def straight_belt(y0, y1, w, roller, rail, glow=None, step=.17):
    out = []
    for s in (-1, 1):
        o = prism('rail', [(s*(w/2+.045)-.045, y0), (s*(w/2+.045)+.045, y0), (s*(w/2+.045)+.045, y1), (s*(w/2+.045)-.045, y1)], .52, rail, .02); o.location.z = -.42; out.append(o)
    bm = bmesh.new(); r = step*.44; bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=w); base = done(bm, 'roller', roller); y = y0; first = True
    while y < y1:
        o = base if first else bpy.data.objects.new('roller', base.data)
        if not first: sc.collection.objects.link(o)
        first = False; o.location = (0, y, -r); o.rotation_euler = (0, math.pi/2, 0); y += step; out.append(o)
    if glow: g = prism('light', [(-w/2, y0), (w/2, y0), (w/2, y1), (-w/2, y1)], .02, glow, 0); g.location.z = -.36; out.append(g)
    return out

# ---------- light, camera
def area(loc, aim, sx, sy, power, color=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = power; l.color = color
    o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o); return o
def room(z, m):
    bm = bmesh.new(); prof = [(-40, 0), (7, 0)] + [(7+6*math.sin(t*math.pi/48), 6-6*math.cos(t*math.pi/48)) for t in range(1, 25)] + [(13, 40)]
    e = [[bm.verts.new((x, y, z+q)) for y, q in prof] for x in (-40, 40)]
    for k in range(len(prof)-1): bm.faces.new((e[0][k], e[1][k], e[1][k+1], e[0][k+1]))
    done(bm, 'room', m)
def camera(centre, elev, wide, dist=16, yaw=0):
    cam = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cam); sc.collection.objects.link(c); sc.camera = c; C = Vector(centre); e, a = math.radians(elev), math.radians(yaw)
    c.location = C + dist*Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))); c.rotation_euler = (C-c.location).to_track_quat('-Z', 'Y').to_euler(); cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 36*dist/wide
def world(c): w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*c, 1)

steel = mat('steel', (.55, .56, .60), .25, 1); dark = mat('dark steel', (.09, .09, .105), .28, 1); chrome = mat('chrome', (.8, .8, .83), .10, 1); gold = mat('gold', (1, .58, .16), .2, 1)
white = mat('white', (.9, .9, .9), .35); look, exposure = 'AgX - Medium High Contrast', .3

def crush():
    """Subscriptions you forgot ride in, the press slams, coins ride out."""
    C, RM = (0, 3.3), 3.3
    ring_belt(C, RM, 1.35, steel, dark, dark, mat('glow', (0, 0, 0), .5, 0, (1, .27, .03), 4))
    def on(d, z=0): a = d/RM; return (C[0]+RM*math.sin(a), C[1]-RM*math.cos(a), z), a
    def tile(d, color, glyph):
        body = prism('tile', outline(.98, .98, .24), .26, mat('paint', color, .32, 0, coat=.35), .05, 6); parts = [body]
        for pts, off in glyph: g = prism('glyph', pts, .03, white, .008, 2); g.location = (*off, .25); parts.append(g)
        p, a = on(d, .01); group(parts, p, (0, 0, a + random.uniform(-.12, .12)))
    circle = lambda r: [(r*math.cos(math.pi*k/20), r*math.sin(math.pi*k/20)) for k in range(40)]
    play = [([(-.17, -.24), (.27, 0), (-.17, .24)], (0, 0))]
    bell = [(outline(.46, .09, .03), (0, 0))] + [(outline(.10, .42, .04), (s*.19, 0)) for s in (-1, 1)] + [(outline(.09, .26, .04), (s*.31, 0)) for s in (-1, 1)]
    cloud = [(outline(.62, .22, .11), (0, -.09)), (circle(.19), (-.04, .05)), (circle(.13), (.17, 0))]
    tile(-1.5, (.85, .02, .03), play); tile(-2.8, (.02, .55, .16), bell); tile(-4.0, (.10, .12, .9), cloud)
    stamp = mat('stamp', (.16, .07, .015), .4, 1)
    def coin(d, m=gold, z=0, tilt=0):
        parts = [lathe('coin', [(.40, 0), (.44, .02), (.44, .11), (.40, .13), (.36, .13), (.355, .11)], m)]; t = words('$', .56, m if z == 0 and d == 0 else stamp, .012, 'SemiBold'); t.location.z = .124; parts.append(t)
        p, a = on(d, .01+z); group(parts, p, (tilt, 0, a+random.uniform(-.12, .12)))
    hot = mat('hot', (1, .4, .08), .3, 1, (1, .22, .01), 2.2); coin(0, hot)
    for d in (1.42, 2.55, 3.7): coin(d); coin(d + .05, z=.13)
    # the press hangs from the top of the screen
    Z = .86
    lathe('die', [(.80, Z), (.85, Z+.05), (.85, Z+.28), (.80, Z+.33)], steel); lathe('collar', [(.60, Z+.33), (.60, Z+.46), (.42, Z+.52)], dark)
    lathe('piston', [(.33, Z+.45), (.33, Z+1.7)], chrome); lathe('sleeve', [(.60, Z+1.35), (.66, Z+1.41), (.66, Z+1.62), (.62, Z+1.65), (.62, Z+1.70), (.66, Z+1.73), (.66, Z+7)], dark); lathe('band', [(.672, Z+1.95), (.672, Z+2.04)], gold)
    room(-1.25, mat('floor', (.012, .016, .07), .45)); world((.004, .006, .03))
    area((-5, -4, 3.5), (0, 0, .5), 1.4, 5, 420, (1, .86, .78)); area((5, -2.5, 3), (0, 0, 1.5), 1, 5, 300, (1, .12, .10)); area((-5, 3, 4), (0, 1, 1), 3, 4, 420, (.15, .32, 1)); top = area((0, 9, 5.2), (0, 0, 0), 6, 1.6, 230, (1, .88, .76)); no = bpy.data.collections.new('no floor'); no.objects.link(bpy.data.objects['room']); no.collection_objects[0].light_linking.link_state = 'EXCLUDE'; top.light_linking.receiver_collection = no; area((0, 8, 2), (0, 13, 3), 5, 4, 900, (.05, .10, 1))
    camera((0, 0, -.62), 33, 5.0)

def sugar():
    """A can goes in, the sugar in it comes out."""
    C, RM = (2.15, .25), 3.0; red = mat('red', (.62, .008, .012), .30, 0, coat=.8); pale = mat('machine', (.80, .80, .81), .32, 0, coat=.4)
    ring_belt(C, RM, 1.45, mat('roller', (.62, .63, .65), .28, 1), red, pale, None, .50)
    def on(deg, z=0): a = math.radians(deg); return (C[0]+RM*math.cos(a), C[1]+RM*math.sin(a), z)
    def can(deg):
        k = [lathe('can', [(.24, 0), (.31, .05), (.32, .10), (.32, 1.02), (.30, 1.08), (.245, 1.16)], red), lathe('lid', [(.24, 1.15), (.262, 1.16), (.262, 1.19), (.245, 1.195), (.235, 1.17), (.05, 1.17)], chrome), lathe('foot', [(.22, -.0), (.25, .015), (.245, .03)], chrome)]
        for i, ch in enumerate('Cola'):
            a = (-.70, -.06, .36, .78)[i] + .10; w = words(ch, .34, white, .004); w.matrix_world = Matrix((( math.cos(a), 0, math.sin(a), .325*math.sin(a)), (math.sin(a), 0, -math.cos(a), -.325*math.cos(a)), (0, 1, 0, .55), (0, 0, 0, 1))); k.append(w)
        group(k, on(deg, .01))
    for d in (134, 113, 92, 71): can(d)
    grit = mat('sugar', (.93, .92, .90), .75, 0, sss=.35); nt = grit.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .01; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    def pile(deg):                                          # ten cubes: about the 39 g in a can
        s = .225; k = []
        for z, spots in enumerate(([(-1, -.5), (0, -.5), (1, -.5), (-1, .5), (0, .5), (1, .5)], [(-.5, -.1), (.5, -.1), (0, .75)], [(0, 0)])):
            for x, y in spots: c = prism('cube', outline(s, s, .012, 2), s, grit, .014, 2); c.location = (x*s*1.05, y*s*1.05, z*s*1.002); c.rotation_euler.z = random.uniform(-.09, .09); k.append(c)
        group(k, on(deg, .01), (0, 0, math.radians(deg+90)))
    for d in (207, 229, 251, 273): pile(d)
    # the machine sits over the belt's left side; its mouth faces you
    M = 180; W, H, D, mw, mh = 2.25, 2.35, 1.25, 1.45, 1.36; shell = mat('shell', (.62, .63, .66), .30, .85, coat=.3)
    body = prism('machine', outline(W, H, .42, 16), D, shell, .07, 6); arch = [(-mw/2, -H/2-.2), (mw/2, -H/2-.2)] + [(mw/2-.45+.45*math.cos(math.radians(t)), -H/2+.42+mh-.45+.45*math.sin(math.radians(t))) for t in range(0, 91, 6)] + [(-mw/2+.45+.45*math.cos(math.radians(t)), -H/2+.42+mh-.45+.45*math.sin(math.radians(t))) for t in range(90, 181, 6)]
    cut = prism('mouth', arch, 3, mat('inside', (.05, .05, .055), .5), 0); cut.location.z = -1; cut.hide_render = True
    b = body.modifiers.new('mouth', 'BOOLEAN'); b.object = cut; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'
    cu = bpy.data.curves.new('rim', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .026; q = cu.splines.new('POLY'); pts = arch[1:] + [arch[0]]; q.points.add(len(pts)-1)
    for v, (x, y) in zip(q.points, pts): v.co = (x, y, D+.01, 1)
    rim = bpy.data.objects.new('rim', cu); sc.collection.objects.link(rim); cu.materials.append(mat('rim', (0, 0, 0), .5, 0, (1, .05, .03), 9))
    screen = prism('screen', outline(.78, .27, .10), .02, mat('glass', (.01, .01, .012), .08), .008); screen.location = (0, H/2-.30, D); n = words('39 g', .19, mat('digits', (0, 0, 0), .5, 0, (1, .10, .06), 7), .002, 'SemiBold'); n.location = (0, H/2-.305, D+.024)
    x, y, _ = on(M); group([body, cut, rim, screen, n], (x, y+D/2-.1, H/2-.42), UP)
    for d in (160, 215, 262): p = on(d); lathe('leg', [(.07, -1.25), (.07, -.4)], pale, at=(p[0], p[1], 0)); lathe('pad', [(.17, -1.25), (.17, -1.2)], dark, at=(p[0], p[1], 0))
    room(-1.25, mat('studio', (.80, .80, .805), .6)); world((.30, .31, .33))
    area((-5, -5, 7), (0, 0, 0), 2.2, 2.2, 800, (1, .97, .93)); area((5, -3, 5), (0, 0, 0), 3, 3, 160); area((0, 6, 6), (0, 0, 0), 5, 2, 260)
    camera((.12, 0, -.75), 31, 4.9); return 'Standard', -.25

def scam():
    """Messages ride through a gate. The scam is lit red and knocked off the belt."""
    straight = straight_belt(-9, 14, 1.75, dark, steel, mat('glow', (0, 0, 0), .5, 0, (.10, .30, 1), 5))
    def bubble(t, y, color, ink, x=0, z=.01, rot=(0, 0, 0), emit=None, w=1.35):
        m = mat('bubble', color, .35, 0, emit, .30 if emit else 0, coat=.6); o = outline(w, .74, .26); i = next(k for k, p in enumerate(o) if p[0] > -w/2+.25 and p[1] < 0); o[i:i] = [(-w/2+.20, -.37), (-w/2+.16, -.56), (-w/2+.42, -.37)]
        o = [p for k, p in enumerate(o) if k == 0 or p != o[k-1]]
        b = prism('bubble', o, .20, m, .03, 4); n = words(t, .30, ink, .006, 'SemiBold'); n.location = (0, .0, .205); e = group([b, n], (0, .56, .1), UP); g = group([e], (x, y, z), rot); e.location = (0, .1, .56); return g
    ink = mat('ink', (.02, .02, .03), .5); W = (.88, .89, .92)
    bubble('On my way', -1.75, W, ink, w=1.62); bubble('Lunch?', -3.55, W, ink)
    bubble('You won!', -.35, (1, .03, .02), white, x=-1.72, z=.42, rot=(-.10, .38, .16), emit=(1, .03, .01))
    bubble('Hey', 1.75, W, ink, w=1.0); bubble('Pay now', 3.4, W, ink); bubble('Call me', 5.0, W, ink)
    H, WG = 2.15, 2.9; frame = outline(WG, H, .45, 16); hole = [(x*.76, y*.76 - .02) for x, y in outline(WG, H, .45, 16)]
    g = prism('gate', frame, .75, steel, .05, 5); c = prism('hole', hole, 3, dark, 0); c.location.z = -1; c.hide_render = True; b = g.modifiers.new('b', 'BOOLEAN'); b.object = c; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'
    cu = bpy.data.curves.new('rim', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .028; q = cu.splines.new('POLY'); q.points.add(len(hole)-1); q.use_cyclic_u = True
    for v, (x, y) in zip(q.points, hole): v.co = (x, y, .76, 1)
    rim = bpy.data.objects.new('rim', cu); sc.collection.objects.link(rim); cu.materials.append(mat('rim', (0, 0, 0), .5, 0, (1, .04, .02), 12)); group([g, c, rim], (0, .75, .60), UP)
    arm = prism('arm', outline(.55, .16, .06), .16, chrome, .02); arm.location = (1.15, -.55, .35); pad = prism('pad', outline(.14, .55, .05), .55, dark, .03); pad.location = (.85, -.55, .15)
    room(-1.4, mat('floor', (.008, .012, .03), .42)); world((.004, .006, .014))
    area((4.5, -5, 4.5), (0, -1.5, .5), 2, 4, 420, (.95, .95, 1)); area((-5, -3, 2.5), (0, -1, .5), 1, 4, 200, (1, .15, .10)); area((-4, 5, 5), (0, 2, .5), 3, 3, 500, (.2, .4, 1)); area((0, 8, 2), (0, 13, 3), 5, 4, 420, (.05, .18, 1))
    camera((-.05, -.6, -.35), 27, 5.0, yaw=30)

r = {'crush': crush, 'sugar': sugar, 'scam': scam}[IDEA]()
if r: look, exposure = r
sc.render.engine = 'CYCLES'; y = sc.cycles; y.samples = SAMPLES; y.use_denoising = True; y.use_adaptive_sampling = True; y.adaptive_threshold = .02; y.max_bounces = 6; y.sample_clamp_indirect = 6; y.caustics_reflective = y.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1179, 2556, SCALE
sc.view_settings.view_transform = 'Standard' if look == 'Standard' else 'AgX'; sc.view_settings.look = 'None' if look == 'Standard' else look; sc.view_settings.exposure = exposure
sc.render.filepath = OUT; t = time.time(); bpy.ops.render.render(write_still=True); print(IDEA, 'SECONDS %.1f' % (time.time()-t))
