"""Rough sketches of three belt ideas.  python scene.py <idea> out.png [scale%] [samples]
Ideas: crush sugar scam freeze steps talk hello sheep dinner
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

# ---------- the second round
def tunnel(shell, light, loc, W=2.35, H=2.4, D=1.25, mw=1.75, mh=1.62, text=None, drop=.42, power=9, r=.42):
    """A machine standing over the belt, its mouth towards you."""
    body = prism('machine', outline(W, H, r, 16), D, shell, .07, 6); f = -H/2+drop+mh-.45
    arch = [(-mw/2, -H/2-.2), (mw/2, -H/2-.2)] + [(mw/2-.45+.45*math.cos(math.radians(t)), f+.45*math.sin(math.radians(t))) for t in range(0, 91, 6)] + [(-mw/2+.45+.45*math.cos(math.radians(t)), f+.45*math.sin(math.radians(t))) for t in range(90, 181, 6)]
    cut = prism('mouth', arch, 3, mat('inside', (.03, .03, .035), .5), 0); cut.location.z = -1; cut.hide_render = True
    b = body.modifiers.new('mouth', 'BOOLEAN'); b.object = cut; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'
    cu = bpy.data.curves.new('rim', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .028; q = cu.splines.new('POLY'); pts = arch[1:] + [arch[0]]; q.points.add(len(pts)-1)
    for v, (x, y) in zip(q.points, pts): v.co = (x, max(y, -H/2+drop), D+.01, 1)
    rim = bpy.data.objects.new('rim', cu); sc.collection.objects.link(rim); cu.materials.append(mat('rim', (0, 0, 0), .5, 0, light, power)); k = [body, cut, rim]
    if text:
        sy = H/2-(H-drop-mh)/2; screen = prism('screen', outline(.30+.13*len(text), .27, .10), .02, mat('glass', (.01, .01, .012), .08), .008); screen.location = (0, sy, D)
        n = words(text, .19, mat('digits', (0, 0, 0), .5, 0, light, 6), .002, 'SemiBold'); n.location = (0, sy-.005, D+.024); k += [screen, n]
    return group(k, (loc[0], loc[1]+D/2, H/2-drop), UP)
def ball(name, r, m, loc=(0, 0, 0), sub=4, scale=(1, 1, 1), shape=None):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if shape:
        for v in bm.verts: v.co = shape(v.co)
    o = done(bm, name, m); o.location = loc; o.scale = scale; return o
def lights(key=(1, .95, .9), k=420, side=(.3, .5, 1), sp=300, back=(.3, .5, 1), bp=500, wall=None, wp=600):
    area((4.5, -5, 4.5), (0, -1, .5), 2, 4, k, key); area((-5, -3, 2.5), (0, -1, .5), 1, 4, sp, side); area((-3, 5, 5), (0, 2, .5), 3, 3, bp, back)
    if wall: area((0, 8, 2), (0, 13, 3), 5, 4, wp, wall)

def freeze():
    """Phones ride in and come out in blocks of ice."""
    straight_belt(-9, 14, 1.75, steel, dark, mat('glow', (0, 0, 0), .5, 0, (.05, .55, 1), 3)); body = mat('phone', (.10, .10, .115), .25, 1); face = mat('screen', (.01, .012, .02), .1, 0, (.10, .16, .45), .6)
    apps = [mat('app', c, .4, 0, c, 1.3) for c in ((1, .04, .10), (1, .45, .02), (.05, .75, .15), (.05, .30, 1), (.75, .06, .85), (.9, .9, .95))]
    def phone(z=.02):
        k = [prism('phone', outline(.78, 1.52, .15), .10, body, .025), prism('face', outline(.71, 1.45, .12), .012, face, 0)]; k[1].location.z = .10
        for i in range(4):
            for j in range(5): a = prism('app', outline(.125, .125, .035, 3), .008, random.choice(apps), 0); a.location = (-.252+i*.168, .50-j*.19, .113); k.append(a)
        return group(k, (0, .05, .76+z), UP)
    ice = mat('ice', (.86, .95, 1), .05); i_ = ice.node_tree.nodes['Principled BSDF'].inputs; i_['Transmission Weight'].default_value = 1; i_['IOR'].default_value = 1.24; nt = ice.node_tree; N = nt.nodes.new
    nz, bp, lp, tr, mx = N('ShaderNodeTexNoise'), N('ShaderNodeBump'), N('ShaderNodeLightPath'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader'); nz.inputs['Scale'].default_value = 3.2; nz.inputs['Detail'].default_value = 3; bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .05
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal']); out = nt.nodes['Material Output']
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    for y, a in ((-1.35, .10), (-3.55, -.08)): b = prism('ice', outline(1.18, .72, .09, 6), 1.86, ice, .06, 4); group([b, phone(.15)], (0, y, .01), (0, 0, a))
    for y in (2.6, 4.2, 5.8): group([phone()], (0, y, .01), (0, 0, random.uniform(-.1, .1)))
    tunnel(mat('shell', (.66, .74, .80), .26, .9), (.10, .65, 1), (0, .35), H=2.95, mh=2.1, text='-18°'); room(-1.4, mat('floor', (.006, .028, .06), .4)); world((.006, .02, .04))
    lights((.92, .97, 1), 480, (.25, .75, 1), 300, (.35, .8, 1), 700, (.02, .35, .75), 700); camera((-.22, -.1, -.50), 25, 5.5, yaw=-31); return 'AgX - Medium High Contrast', .35

def steps():
    """A boulder goes in, small numbered blocks come out."""
    yellow = mat('yellow', (1, .47, .01), .34, 0, coat=.6); straight_belt(-9, 14, 1.75, steel, dark); from mathutils import noise
    stone = mat('stone', (.20, .19, .185), .85)
    def rock(y, r, seed):
        rnd = random.Random(seed); cuts = [(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(.70, .90)*r) for _ in range(22)]
        def shape(p):
            for n, d in cuts:
                e = p.dot(n)-d
                if e > 0: p = p-n*e
            return p + p.normalized()*.035*(noise.noise(p*4)+.5*noise.noise(p*11))
        ball('rock', r, stone, (0, y, r*.78), 6, (1, 1, .95), shape)
    rock(2.75, 1.06, 3); rock(5.3, 1.0, 8)
    ink = mat('ink', (.02, .02, .02), .5)
    for i, y in enumerate((-.75, -1.7, -2.65, -3.6)):
        c = prism('step', outline(.58, .58, .10, 6), .58, white if i else yellow, .05, 5); n = words(str(4-i), .40, ink, .004); n.rotation_euler = UP; n.location = (0, -.293, .28); n2 = words(str(4-i), .40, ink, .004); n2.location.z = .583; group([c, n, n2], (0, y, .01), (0, 0, random.uniform(-.12, .12)))
    tunnel(yellow, (1, .9, .7), (0, .25), W=2.5, H=2.15, D=1.2, mw=1.75, mh=1.30, power=5); room(-1.4, mat('studio', (.86, .84, .80), .6)); world((.32, .31, .29))
    area((5, -5, 7), (0, 0, 0), 2.2, 2.2, 900, (1, .97, .92)); area((-5, -3, 5), (0, 0, 0), 3, 3, 170); area((0, 6, 6), (0, 0, 0), 5, 2, 260); camera((.42, .25, -.55), 30, 5.5, yaw=37); return 'Standard', -.3

def talk():
    """Your voice rides in as a sound wave and comes out as written notes."""
    straight_belt(-9, 14, 1.75, dark, steel, mat('glow', (0, 0, 0), .5, 0, (.45, .08, 1), 4)); y = 1.75; i = 0
    while y < 8:
        h = .22 + 1.25*abs(math.sin(i*.55)*math.sin(i*.21+.6)) + .18*abs(math.sin(i*1.7)); t = min(1, max(0, (y-1.7)/4)); c = (1-.35*t, .10+.05*t, .32+.65*t)
        k = 7; r = .095; b = lathe('bar', [(r*math.sin(math.pi/2*q/k)+.001, r-r*math.cos(math.pi/2*q/k)) for q in range(k+1)] + [(r*math.cos(math.pi/2*q/k)+.001, h+r*math.sin(math.pi/2*q/k)) for q in range(k+1)], mat('bar', c, .3, 0, c, .7, coat=.5), 32, at=(0, y, .02)); b.modifiers.clear(); y += .27; i += 1
    ink = mat('line', (.55, .55, .62), .6); tick = mat('tick', (.42, .06, .95), .4)
    for q, yy in enumerate((-.95, -2.35, -3.75)):
        k = [prism('note', outline(1.42, 1.5, .16), .09, mat('paper', (.92, .92, .95), .5), .03)]
        for j, w in enumerate(((.78, .60, .70), (.62, .80, .5), (.8, .7, .6))[q]):
            l = prism('line', outline(w, .085, .042, 5), .012, ink, 0); l.location = (-.22+w/2, .08-j*.27, .088); b = prism('box', outline(.15, .15, .045, 5), .02, tick, 0); b.location = (-.44, .08-j*.27, .088); k += [l, b]
        l = prism('title', outline(.72, .13, .06, 5), .012, mat('head', (.05, .05, .08), .5), 0); l.location = (-.16, .46, .088); k.append(l); group([group(k, (0, .05, .76), UP)], (0, yy, .01), (0, 0, random.uniform(-.07, .07)))
    tunnel(dark, (.75, .12, 1), (0, .25), H=2.75, D=.75, mh=1.9, mw=1.72); room(-1.4, mat('floor', (.020, .008, .05), .4)); world((.012, .004, .03))
    lights((1, .93, .95), 430, (1, .15, .5), 280, (.6, .3, 1), 550, (.30, .05, 1), 700); camera((-.50, .35, -.55), 28, 5.8, yaw=-38)

def hello():
    """A word goes in in one language and comes out in others."""
    straight_belt(-9, 14, 2.2, steel, mat('green rail', (.01, .30, .13), .35, 0, coat=.6))
    def word(t, y, color, size=.86):
        w = words(t, size, mat('letters', color, .3, 0, coat=.8), .13); w.data.bevel_depth = .018; w.data.bevel_resolution = 3; w.rotation_euler = UP; w.data.align_y = 'BOTTOM_BASELINE'; w.location = (0, y, .03)
    for y in (2.3, 3.6, 4.9, 6.2): word('Hello', y, (.012, .03, .02), .92)
    word('Hola', -.70, (1, .20, .02), 1.0); word('Ciao', -1.95, (1, .62, .02), 1.0); word('Salut', -3.2, (.95, .05, .25), .92)
    tunnel(mat('shell', (.02, .42, .19), .32, 0, coat=.6), (.85, 1, .75), (0, .3), W=2.95, H=2.35, mw=2.3, mh=1.45, power=5); room(-1.4, mat('studio', (.70, .84, .70), .6)); world((.26, .32, .27))
    area((5, -5, 7), (0, 0, 0), 2.2, 2.2, 850, (1, .97, .9)); area((-5, -3, 5), (0, 0, 0), 3, 3, 170); area((0, 6, 6), (0, 0, 0), 5, 2, 260); camera((-.40, .2, -.55), 32, 6.0, yaw=-33); return 'Standard', -.3

def sheep():
    """Sheep ride in wide awake and come out asleep."""
    C, RM = (2.15, .25), 3.0; ring_belt(C, RM, 1.45, dark, steel, dark, mat('glow', (0, 0, 0), .5, 0, (.14, .25, 1), 2.5), .46); wool = mat('wool', (.88, .87, .90), .95, 0, sss=.2); skin = mat('skin', (.035, .03, .045), .5)
    def on(deg, z=0): a = math.radians(deg); return (C[0]+RM*math.cos(a), C[1]+RM*math.sin(a), z)
    def one(deg, asleep):
        k = []; z0 = .30 if asleep else .62; rnd = random.Random(int(deg))
        for i in range(46):
            g = math.pi*(1+5**.5)*i; c = 1-2*(i+.5)/46; q = math.sqrt(1-c*c); k.append(ball('curl', rnd.uniform(.115, .15), wool, (.33*q*math.cos(g), .40*q*math.sin(g), z0+.25*c), 2))
        k.append(ball('mid', .33, wool, (0, 0, z0), 3)); hz = z0+(-.02 if asleep else .16); k.append(ball('head', .19, skin, (0, -.50, hz), 3, (.88, 1, 1.15))); k.append(ball('tuft', .14, wool, (0, -.45, hz+.19), 2, (1.2, 1, .8)))
        for s in (-1, 1):
            e = ball('ear', .085, skin, (s*.22, -.44, hz+.07), 2, (1.35, .6, .6)); e.rotation_euler.y = s*.4; k.append(e)
            if asleep:
                cu = bpy.data.curves.new('lid', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .011; q = cu.splines.new('POLY'); q.points.add(8)
                for n, v in enumerate(q.points): t = math.pi*n/8; v.co = (s*.075+.045*math.cos(t), -.685+.02*abs(math.cos(t)), hz+.045-.032*math.sin(t), 1)
                o = bpy.data.objects.new('lid', cu); sc.collection.objects.link(o); cu.materials.append(white); k.append(o)
            else: k += [ball('eye', .052, white, (s*.075, -.655, hz+.06), 2), ball('pupil', .026, skin, (s*.075, -.70, hz+.06), 2)]
            if not asleep:
                for t in (-.2, .2): k.append(lathe('leg', [(.05, 0), (.05, .42)], skin, 20, at=(s*.17, t, 0)))
        group(k, on(deg, .01), (0, 0, math.radians(-14 + (deg-210)*.12) if asleep else math.radians(12)))
    for d in (130, 108, 86, 64): one(d, False)
    for d in (210, 234, 258, 282): one(d, True)
    x, y_, _ = on(180); tunnel(mat('shell', (.16, .18, .30), .3, .8), (.55, .65, 1), (x, y_-.1), H=2.5, mh=1.55, mw=1.5, text='248', power=6); moon = mat('moon', (1, .93, .78), .8, 0, (1, .86, .60), 1.6); ball('moon', .62, moon, (1.05, 6.2, 2.75), 5)
    room(-1.25, mat('floor', (.010, .014, .05), .45)); world((.008, .012, .035)); lights((.80, .86, 1), 520, (.35, .45, 1), 260, (.5, .6, 1), 600, (.07, .11, .6), 500); camera((.12, 0, -.7), 31, 4.9)

def dinner():
    """What's in the fridge goes in, a burger comes out."""
    C, RM = (2.15, .25), 3.0; cream = mat('cream', (.86, .78, .62), .34, 0, coat=.6); ring_belt(C, RM, 1.45, mat('roller', (.62, .63, .65), .28, 1), mat('teal', (.01, .22, .20), .3, 0, coat=.7), cream, None, .50)
    def on(deg, z=0): a = math.radians(deg); return (C[0]+RM*math.cos(a), C[1]+RM*math.sin(a), z)
    red, leaf, cheese = mat('tomato', (.75, .02, .01), .22, 0, coat=.8), mat('leaf', (.10, .38, .02), .5), mat('cheese', (1, .50, .02), .4, 0, sss=.2); bun, meat, seed = mat('bun', (.62, .26, .06), .42, 0, coat=.3), mat('meat', (.10, .035, .015), .7), mat('seed', (.95, .85, .62), .5); from mathutils import noise
    def tomato(d): t = ball('tomato', .40, red, (0, 0, .33), 5, (1, 1, .84)); s = [prism('stalk', [(0, -.04), (.24, 0), (0, .04)], .02, leaf, 0) for _ in range(5)]; [setattr(q, 'location', (0, 0, .655)) or setattr(q, 'rotation_euler', (0, .25, i*1.257)) for i, q in enumerate(s)]; group([t]+s, on(d))
    def wedge(d): group([prism('cheese', [(-.42, -.30), (.46, 0), (-.42, .34)], .46, cheese, .03)], on(d, .01), (0, 0, -.6))
    def lettuce(d): group([ball('lettuce', .42, leaf, (0, 0, .40), 5, (1, 1, .95), lambda p: p*(1+.10*noise.noise(p*7)+.07*noise.noise(p*17)))], on(d))
    wedge(130); tomato(108); lettuce(86); wedge(64)
    def dome(r, h, z, n=10): return [(r*math.cos(math.pi/2*i/n)+.001, z+h*math.sin(math.pi/2*i/n)) for i in range(n+1)]
    def burger(d):
        k = [lathe('bun', [(.36, .0), (.45, .04), (.47, .12), (.45, .17)], bun), lathe('patty', [(.46, .20), (.50, .24), (.50, .33), (.46, .37)], meat), lathe('tomato', [(.42, .40), (.44, .42), (.42, .46)], red), lathe('top', [(.40, .49), (.48, .52)] + dome(.49, .36, .56), bun)]
        c = prism('cheese', outline(.86, .86, .05, 4), .03, cheese, .01); c.location.z = .372; c.rotation_euler.z = .6; k.append(c); bm = bmesh.new(); rows = [[bm.verts.new(((r+.035*math.sin(14*t)*(j > 0))*math.cos(t), (r+.035*math.sin(14*t)*(j > 0))*math.sin(t), .475+.035*math.sin(9*t)*(j > 0))) for t in [2*math.pi*i/120 for i in range(120)]] for j, r in enumerate((.05, .40, .55))]
        for a, b in zip(rows, rows[1:]):
            for i in range(120): bm.faces.new((a[i], a[(i+1) % 120], b[(i+1) % 120], b[i]))
        k.append(done(bm, 'leaf', leaf))
        for i in range(34): a = 2.4*i; t = .25+.95*math.sqrt(i/34); e = ball('seed', .026, seed, (.49*math.sin(t)*math.cos(a)*1.0, .49*math.sin(t)*math.sin(a), .56+.36*math.cos(t)), 1, (1, 1.5, .6)); k.append(e)
        group(k, on(d, .01), (0, 0, random.uniform(0, 6)))
    for d in (208, 232, 256, 280): burger(d)
    x, y_, _ = on(180); tunnel(cream, (1, .35, .06), (x, y_-.1), H=2.35, mh=1.36, mw=1.45, text='12 min')
    for d in (160, 215, 262): q = on(d); lathe('leg', [(.07, -1.25), (.07, -.4)], cream, at=(q[0], q[1], 0)); lathe('pad', [(.17, -1.25), (.17, -1.2)], dark, at=(q[0], q[1], 0))
    room(-1.25, mat('studio', (.93, .62, .42), .6)); world((.34, .27, .22)); area((-5, -5, 7), (0, 0, 0), 2.2, 2.2, 760, (1, .95, .88)); area((5, -3, 5), (0, 0, 0), 3, 3, 170); area((0, 6, 6), (0, 0, 0), 5, 2, 240); camera((.12, 0, -.75), 31, 4.9); return 'Standard', -.25

r = globals()[IDEA]()
if r: look, exposure = r
sc.render.engine = 'CYCLES'; y = sc.cycles; y.samples = SAMPLES; y.use_denoising = True; y.use_adaptive_sampling = True; y.adaptive_threshold = .02; y.max_bounces = 6; y.sample_clamp_indirect = 6; y.caustics_reflective = y.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1179, 2556, SCALE
sc.view_settings.view_transform = 'Standard' if look == 'Standard' else 'AgX'; sc.view_settings.look = 'None' if look == 'Standard' else look; sc.view_settings.exposure = exposure
sc.render.filepath = OUT; t = time.time(); bpy.ops.render.render(write_still=True); print(IDEA, 'SECONDS %.1f' % (time.time()-t))
