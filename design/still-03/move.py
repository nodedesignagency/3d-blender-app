"""The card press, moving.  python move.py folder [scale%] [samples] [-at 1.2,3.5]

Hold: the press takes up its slack at once, then falls. Let go: it lifts, and the name is hot.
The rollers carry the card towards you and the camera follows it over the top. Times are in seconds."""
import bpy, math, os, random, runpy, sys, time
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); argv = sys.argv[1:]; OUT = argv[0]; SCALE, SAMPLES = argv[1], argv[2]
AT = [float(x) for x in argv[argv.index('-at') + 1].split(',')] if '-at' in argv else None
sys.argv = ['scene.py', 'x.png', SCALE, SAMPLES, '-build'] + (['-name', argv[argv.index('-name') + 1]] if '-name' in argv else [])
G = runpy.run_path(HERE + '/scene.py'); sc = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
press, turn, card, blank, rollers, heat, co, cam = (G[k] for k in ('press', 'turn', 'card', 'blank', 'ROLLERS', 'HEAT', 'co', 'cam')); T, GAP, RR, NY = G['T'], G['GAP'], G['RR'], G['NY']

FPS, LONG = 30, 7.0
TOUCH, HIT, LET, UP, RIDE, THERE = .90, 1.36, 1.80, 2.75, 3.45, 5.55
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

def gap(t):
    if t < TOUCH: return GAP
    if t < HIT: return max(T, GAP - .07 * out(span(t, TOUCH, TOUCH + .10)) - (GAP - .07 - T) * span(t, TOUCH + .05, HIT) ** 2.7)
    if t < LET: return T
    return T + .035 * out(span(t, LET, LET + .12)) + (GAP - T - .035) * curve(.45, 0, .12, 1)(span(t, LET + .10, UP))
def warmth(t): return 0 if t < HIT else 1 if t < 2.55 else math.exp(-(t - 2.55) / 1.05)
def travel(t): return 2.95 * inout(span(t, RIDE, THERE))
shock = lambda t: math.exp(-(t - HIT) / .085) if t >= HIT else 0
sweep = bpy.data.lights.new('sweep', 'AREA'); sweep.shape = 'RECTANGLE'; sweep.size = .5; sweep.size_y = 9; sweep.color = (.82, .90, 1); so = bpy.data.objects.new('sweep', sweep); so.visible_camera = False; sc.collection.objects.link(so)

# a few sparks, thrown from the die's edge as it lands
random.seed(7); em = bpy.data.materials.new('spark'); em.use_nodes = True; b = em.node_tree.nodes['Principled BSDF'].inputs; b['Emission Color'].default_value = (1, .33, .03, 1); b['Emission Strength'].default_value = 14; b['Base Color'].default_value = (0, 0, 0, 1)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.011); seed = bpy.context.object; seed.data.materials.append(em); sparks = []
for i in range(30):
    o = seed if i == 0 else bpy.data.objects.new('spark', seed.data)
    if i: sc.collection.objects.link(o)
    s = random.choice((-1, 1)); side = random.random() < .55; x, y = (s * 1.70, random.uniform(-1, .6)) if side else (random.uniform(-1.6, 1.6), -1.08)
    v = Vector((s * random.uniform(3, 9), random.uniform(-4, 1), random.uniform(.6, 4))) if side else Vector((random.uniform(-3, 3), random.uniform(-8, -3), random.uniform(.6, 4))); sparks.append((o, Vector((x, y, T + .02)), v, random.uniform(.16, .46), random.uniform(.5, 1.2)))

def pose(t):
    press.location.z = gap(t) - GAP
    s = shock(t); turn.location = (.02, -.06 - travel(t), .003 - .012 * s); turn.rotation_euler.z = math.radians(-2.2 + 2.2 * inout(span(t, RIDE, THERE)))
    card.hide_render = t < HIT + .02; blank.hide_render = not card.hide_render
    for k, o in enumerate(rollers): o.rotation_euler.z = k * 1.7 + travel(t) / RR
    for h in heat: h.outputs[0].default_value = warmth(t)
    k = crane(span(t, RIDE + .10, THERE + .20)); push = .10 * span(t, 0, TOUCH) + .06 * span(t, LET, RIDE)
    a, z = Vector((0, -6.75 + push, 5.0 - .6 * push)), Vector((0, -3.75, 7.50)); mid = (a + z) / 2 + Vector((0, -.9, .7)); pos_ = (1-k)**2 * a + 2*(1-k)*k * mid + k*k * z
    aim = Vector((0, 0, 1.0)).lerp(Vector((0, -3.42, 0)), k); n = t * 95
    co.location = pos_ + Vector((.035 * math.sin(n) * s, 0, .075 * math.cos(n * .8) * s)); co.rotation_euler = (aim - pos_).to_track_quat('-Z', 'Y').to_euler('XYZ', co.rotation_euler)
    f = co.rotation_euler.to_matrix() @ Vector((0, 0, -1)); cam.dof.focus_distance = (Vector((0, turn.location.y + NY * (1 - k), T)) - co.location).dot(f)
    w = span(t, RIDE + .7, LONG); so.location = (-6.5 + 10.2 * out(w), -3.2, 8.6); so.rotation_euler = (Vector((0, -3, 0)) - so.location).to_track_quat('-Z', 'Y').to_euler(); sweep.energy = 260 * inout(span(t, RIDE + .5, THERE))
    for o, p, v, life, size in sparks:
        q = t - HIT; on = 0 <= q < life; o.location = p + v * max(0, q) + Vector((0, 0, -14 * max(0, q) ** 2)); o.scale = [size * (1 - q / life) if on else 0] * 3
        if o.location.z < .02: o.location.z = .04 - o.location.z * .3

sc.render.use_persistent_data = True; sc.render.fps = FPS; sc.cycles.adaptive_threshold = .03
if AT:
    for t in AT: pose(t); sc.render.filepath = f'{OUT}/at-{t:.2f}.png'; q = time.time(); bpy.ops.render.render(write_still=True); print('AT', t, '%.1fs' % (time.time() - q))
else:                                                   # every frame gets a key, so fast parts blur
    N = int(FPS * LONG); objs = [press, turn, co, so, *rollers, *(x[0] for x in sparks)]
    for f in range(N):
        pose(f / FPS)
        for o in objs: o.keyframe_insert('location', frame=f)
        for o in (turn, co, *rollers): o.keyframe_insert('rotation_euler', frame=f)
        for x in sparks: x[0].keyframe_insert('scale', frame=f)
        for o in (card, blank): o.keyframe_insert('hide_render', frame=f)
        for h in heat: h.outputs[0].keyframe_insert('default_value', frame=f)
        cam.dof.keyframe_insert('focus_distance', frame=f); sweep.keyframe_insert('energy', frame=f); so.keyframe_insert('rotation_euler', frame=f)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .45; q = time.time()
    for f in range(N):
        path = f'{OUT}/{f:04d}.png'
        if os.path.exists(path): continue                # pick up where it stopped
        sc.frame_set(f); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
        if f % 15 == 0: print('FRAME', f, 'of', N, '%.0fs' % (time.time() - q), flush=True)
    print('DONE')
