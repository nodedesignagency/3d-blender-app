"""The card press, moving, in the five parts the app plays.  python move.py folder [scale%] [samples] [parts, e.g. hold,stamp]

idle   the press waits and a soft light slides across the steel
hold   follows the finger, by how long it has been held: the press comes down, then squeezes and the heat grows
stamp  the slam at full pressure: a flash, sparks, a jolt
glow   held on: the heat low, and the heat high
open   let go: it lifts off the name, the card rides out and the camera climbs over it

Every picture has its moment in times.json, so slow parts have few pictures and fast ones many; the app blends
between neighbours. -at open:1.2,hold:.8 draws single moments. It picks up where it stopped."""
import bpy, bmesh, json, math, os, random, runpy, sys, time
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); argv = sys.argv[1:]; OUT = argv[0]; SCALE, SAMPLES = argv[1], argv[2]
AT = argv[argv.index('-at') + 1].split(',') if '-at' in argv else None; ONLY = argv[3].split(',') if len(argv) > 3 and not argv[3].startswith('-') else None
sys.argv = ['scene.py', 'x.png', SCALE, SAMPLES, '-build'] + (['-name', argv[argv.index('-name') + 1]] if '-name' in argv else [])
G = runpy.run_path(HERE + '/scene.py'); sc = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
press, turn, card, blank, rollers, heat, co, cam = (G[k] for k in ('press', 'turn', 'card', 'blank', 'ROLLERS', 'HEAT', 'co', 'cam')); key = G['key'].data; T, GAP, RR, NY = G['T'], G['GAP'], G['RR'], G['NY']

# the same moments as in Billet/Engine/Press.swift. Holding, in seconds held:
TOUCHDOWN, FULL = 1.05, 1.75
# after letting go, in seconds:
UP, RIDE, THERE, GLEAM, END = .85, 1.65, 3.75, 3.70, 5.56
def curve(x1, y1, x2, y2):
    """A CSS cubic-bezier."""
    def f(x):
        x = min(1, max(0, x)); lo, hi = 0, 1
        for _ in range(30):
            m = (lo + hi) / 2
            if 3*(1-m)**2*m*x1 + 3*(1-m)*m*m*x2 + m**3 < x: lo = m
            else: hi = m
        return 3*(1-m)**2*m*y1 + 3*(1-m)*m*m*y2 + m**3
    return f
out, inout, crane = curve(.23, 1, .32, 1), curve(.70, 0, .20, 1), curve(.62, .02, .18, 1)
span = lambda t, a, b: min(1, max(0, (t - a) / (b - a)))

def area(name, size, size_y, color):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.color = size, size_y, color; l.energy = 0; o = bpy.data.objects.new(name, l); o.visible_camera = False; sc.collection.objects.link(o); return l, o
def aim(o, at): o.rotation_euler = (Vector(at) - o.location).to_track_quat('-Z', 'Y').to_euler()
sweep, so = area('sweep', .5, 9, (.82, .90, 1)); gleam, go = area('gleam', .22, 12, (.90, .95, 1)); fill, fo = area('fill', 1.2, 1.2, (.74, .85, 1)); fo.location = (-5.6, -7.0, 5.6); aim(fo, (0, -1.6, 0))
sheen, sh = area('sheen', 1.1, 5, (.78, .87, 1))

# hot light escaping between the die and the card: patchy, and strongest in front of the letters, so it never looks like an LED strip
lm = G['Mat']('leak', (.02, .015, .012), .6, .3); xyz = lm.n('ShaderNodeSeparateXYZ'); lm.link(lm.co, xyz.inputs[0])
near = lm.math('MAXIMUM', lm.math('SUBTRACT', 1.0, lm.math('POWER', lm.math('ABSOLUTE', lm.math('DIVIDE', xyz.outputs[0], 1.72), 0), 2.4)), 0); patch = lm.math('POWER', lm.noise((4.5, 4.5, 1), 5, .7, (.05, 1.25), (.30, .68)), 2.0)
leak_v = lm.n('ShaderNodeValue'); lm.b.inputs['Emission Color'].default_value = (1, .235, .010, 1); lm.link(lm.math('MULTIPLY', lm.math('MULTIPLY', near, patch), lm.math('MULTIPLY', leak_v.outputs[0], 15.0)), lm.b.inputs['Emission Strength'])
rings = [G['rounded'](G['W'] + q, G['H'] + q, G['CR'] + q / 2) for q in (.006, -.05)]; bm = bmesh.new(); v = [[bm.verts.new((x, y, z)) for x, y in rg] for rg in rings for z in (T - .010, T + .012)]; n = len(rings[0])       # a thin ring, so the card is clear as soon as the press lifts
for a_, b_ in ((0, 1), (1, 3), (3, 2), (2, 0)):
    for k in range(n): bm.faces.new((v[a_][k], v[a_][(k + 1) % n], v[b_][(k + 1) % n], v[b_][k]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('leak'); bm.to_mesh(me); bm.free(); leak = G['obj'](me, 'leak', lm.done()); leak.parent = turn

# a few sparks, thrown from the die's edge as it bites
random.seed(7); em = bpy.data.materials.new('spark'); em.use_nodes = True; b = em.node_tree.nodes['Principled BSDF'].inputs; b['Emission Color'].default_value = (1, .33, .03, 1); b['Emission Strength'].default_value = 14; b['Base Color'].default_value = (0, 0, 0, 1)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.011); seed = bpy.context.object; seed.data.materials.append(em); sparks = []
for i in range(44):
    o = seed if i == 0 else bpy.data.objects.new('spark', seed.data)
    if i: sc.collection.objects.link(o)
    s = random.choice((-1, 1)); side = random.random() < .55; x, y = (s * 1.70, random.uniform(-1, .6)) if side else (random.uniform(-1.6, 1.6), -1.08)
    v = Vector((s * random.uniform(3, 9), random.uniform(-4, 1), random.uniform(.6, 4))) if side else Vector((random.uniform(-3, 3), random.uniform(-8, -3), random.uniform(.6, 4))); sparks.append((o, Vector((x, y, T + .02)), v, random.uniform(.18, .55), random.uniform(.6, 1.5)))

def pose(part, t):
    """Sets the whole scene. Only `open` moves the card and the camera."""
    opened = part == 'open'; held = {'idle': 0, 'hold': t}.get(part, FULL); hit = t if part == 'stamp' else 9
    # the press: it answers the finger at once but gently, gathers speed evenly, then a last bite as it squeezes
    x = span(held, 0, TOUCHDOWN); down = .4 * x + .6 * x * x; lifted = curve(.36, 0, .14, 1)(span(t, .06, UP)) if opened else 0
    press.location.z = ((GAP - (GAP - T) * down) if not opened else T + (GAP - T) * lifted) - GAP
    s = math.exp(-hit / .085) if part == 'stamp' else .35 * math.exp(-(held - TOUCHDOWN) / .06) if part == 'hold' and held >= TOUCHDOWN else 0          # a small jolt as it touches, a big one as it bites
    go_ = 2.95 * inout(span(t, RIDE, THERE)) if opened else 0; turn.location = (.02, -.06 - go_, .003 - .012 * s); turn.rotation_euler.z = math.radians(-2.2 + (2.2 * inout(span(t, RIDE, THERE)) if opened else 0))
    card.hide_render = not opened; blank.hide_render = opened                          # the name is under the die until it lifts
    for k, o in enumerate(rollers): o.rotation_euler.z = k * 1.7 + go_ / RR
    warm = 0 if not opened else 1 if t < .75 else math.exp(-(t - .75) / 1.75) * (1 - inout(span(t, 2.75, 3.80)))       # still red while the camera climbs; bare steel for the gleam
    for h in heat: h.outputs[0].default_value = warm
    grown = span(held, TOUCHDOWN + .05, FULL) ** 1.5; hotness = {'idle': 0, 'hold': grown, 'stamp': 1 + 1.7 * math.exp(-hit / .07), 'glow': .72 + .5 * t, 'open': 1 - span(t, .02, .24)}[part]
    leak_v.outputs[0].default_value = hotness; leak.hide_render = hotness <= 0
    k = crane(span(t, RIDE + .10, THERE + .20)) if opened else 0; push = .10 + (.06 * span(t, 0, RIDE) if opened else 0)
    a, z = Vector((0, -6.75 + push, 5.0 - .6 * push)), Vector((0, -3.75, 7.50 - (.24 * span(t, THERE - .3, END) if opened else 0))); mid = (a + z) / 2 + Vector((0, -.9, .7)); at = (1-k)**2 * a + 2*(1-k)*k * mid + k*k * z
    look = Vector((0, 0, 1.0)).lerp(Vector((0, -3.42, 0)), k); n = (hit if part == 'stamp' else held) * 95
    co.location = at + Vector((.035 * math.sin(n) * s, 0, .075 * math.cos(n * .8) * s)); co.rotation_euler = (look - at).to_track_quat('-Z', 'Y').to_euler('XYZ', co.rotation_euler)
    f = co.rotation_euler.to_matrix() @ Vector((0, 0, -1)); cam.dof.focus_distance = (Vector((0, turn.location.y + NY * (1 - k), T)) - co.location).dot(f)
    w = span(t, RIDE + .7, END) if opened else 0; so.location = (-6.5 + 9.1 * out(w), -3.2, 8.6); aim(so, (0, -3, 0)); sweep.energy = 88 * inout(span(t, RIDE + .5, THERE)) if opened else 0
    q = span(t, GLEAM, GLEAM + 1.25) if opened else 0; go.location = (-7.5 + 15 * curve(.45, .05, .40, 1)(q), -3.2, 8.8); go.rotation_euler = (0, math.atan2(go.location.x, 8.8), math.radians(-17)); gleam.energy = 700 * min(1, (1 - q) / .3) if q > 0 else 0       # fades out: switched off, it flicks
    lift = inout(span(t, RIDE + .15, RIDE + .85)) * (1 - inout(span(t, THERE - .75, THERE + .15))) if opened else 0; key.energy = 3600 * (1 + .30 * lift); fill.energy = 1000 * lift
    p = t if part == 'idle' else 0; sh.location = (-9 + 18 * p, -8.5, 3.4); aim(sh, (-2.6 + 5.2 * p, -1.5, 3.2)); sheen.energy = 36 * math.sin(math.pi * p) ** 1.5
    for o, p0, v, life, size in sparks:
        on = part == 'stamp' and hit < life; o.location = p0 + v * min(hit, 1) + Vector((0, 0, -14 * min(hit, 1) ** 2)); o.scale = [size * (1 - hit / life) if on else 0] * 3
        if o.location.z < .02: o.location.z = .04 - o.location.z * .3

steps = lambda a, b, rate: [min(b, a + i / rate) for i in range(int(math.ceil((b - a) * rate - 1e-6)) + 1)]
PARTS = {'idle': [i / 11 for i in range(12)], 'hold': steps(0, TOUCHDOWN + .10, 60) + [1.24, 1.34, 1.45, 1.55, 1.65, FULL], 'stamp': steps(0, .55, 40), 'glow': [0, 1],
         'open': steps(0, UP + .05, 30) + steps(1.0, RIDE, 8)[:-1] + steps(RIDE + .05, THERE + .25, 40) + steps(THERE + .30, END, 20)}
sc.render.use_persistent_data = True; sc.cycles.adaptive_threshold = .03; sc.cycles.max_bounces = 4
if AT:
    for m in AT: part, t = m.split(':'); pose(part, float(t)); sc.render.filepath = f'{OUT}/at-{part}-{float(t):.2f}.png'; q = time.time(); bpy.ops.render.render(write_still=True); print('AT', m, '%.1fs' % (time.time() - q), flush=True)
else:
    json.dump(PARTS, open(OUT + '/times.json', 'w')); objs = [press, turn, co, so, go, sh, *rollers, *(x[0] for x in sparks)]; start = time.time(); done = 0
    print({p: len(ts) for p, ts in PARTS.items()}, sum(map(len, PARTS.values())), 'pictures', flush=True)
    for part in ONLY or PARTS:
        os.makedirs(f'{OUT}/{part}', exist_ok=True); fast = part in ('hold', 'stamp', 'open')
        for i, t in enumerate(PARTS[part]):
            path = f'{OUT}/{part}/{i:04d}.png'
            if os.path.exists(path): continue
            # what moves gets a key a 120th either side, so it blurs as it would on film
            for o in objs: o.animation_data_clear()
            blurred = fast and not (part == 'hold' and t == 0)       # at rest it has to match the idle pictures exactly
            if blurred:
                for fr, d in ((1, -1/120), (3, 1/120)):
                    pose(part, max(0, t + d))
                    for o in objs: o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_euler', frame=fr)
                    for x in sparks: x[0].keyframe_insert('scale', frame=fr)
            pose(part, t); sc.frame_set(2); sc.render.use_motion_blur = blurred; sc.render.motion_blur_shutter = .9
            sc.render.filepath = path; bpy.ops.render.render(write_still=True); done += 1
            if done % 10 == 0: print('DONE', part, i, '%.1fs each' % ((time.time() - start) / done), flush=True)
    print('ALL DONE', flush=True)
