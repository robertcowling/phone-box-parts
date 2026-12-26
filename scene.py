"""An American glass phone booth (about 2.18 m tall, to be confirmed) outside a diner, with a year's rain standing in it. From ../rain-phone-box/scene.py.
blender -b -P scene.py -- --depth 0.83 --scale 25 --samples 32 --out work/draft.png"""
import bpy, bmesh, math, random, sys, time, argparse, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import timeline
from mathutils import Vector
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
a = argparse.ArgumentParser(); a.add_argument("--depth", type=float, default=None); a.add_argument("--scale", type=int, default=25)
a.add_argument("--samples", type=int, default=32); a.add_argument("--out", default="work/draft.png"); a.add_argument("--t", type=float, default=0)
a.add_argument("--crop", type=float, nargs=4)   # x0 x1 y0 y1, 0 to 1, from the bottom left
A = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
LEVEL = A.depth if A.depth is not None else timeline.level(A.t); A.depth = min(LEVEL, timeline.FULL)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = S.collection; random.seed(4)

# ---------- materials
Z0_ = .06
def mat(name, col=(.5, .5, .5), rough=.5, metal=0, emit=None, power=0, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = power
    return m
def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); return m, t, o
def bump(m, scale, strength, dist=.01, detail=4):
    t = m.node_tree; n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    g = t.nodes.new("ShaderNodeTexCoord"); t.links.new(g.outputs["Object"], n.inputs["Vector"]); b = t.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = strength; b.inputs["Distance"].default_value = dist
    t.links.new(n.outputs["Fac"], b.inputs["Height"]); t.links.new(b.outputs["Normal"], t.nodes["Principled BSDF"].inputs["Normal"]); return n
def N(m, kind, **kw):
    n = m.node_tree.nodes.new("ShaderNode" + kind)
    for k, v in kw.items():
        if k in n.bl_rna.properties: setattr(n, k, v)
        else: n.inputs[k.replace("_", " ")].default_value = v
    return n
def noise(m, scale, stretch=(1, 1, 1), lo=.4, hi=.6, detail=6):       # soft patches, 0 to 1
    g = N(m, "TexCoord"); p = N(m, "Mapping", Scale=stretch); n = N(m, "TexNoise", Scale=scale, Detail=detail); r = N(m, "MapRange", From_Min=lo, From_Max=hi); L = m.node_tree.links
    L.new(g.outputs["Object"], p.inputs[0]); L.new(p.outputs[0], n.inputs["Vector"]); L.new(n.outputs["Fac"], r.inputs["Value"]); return r.outputs[0]
def mix(m, fac, a, b):
    n = N(m, "MixRGB"); L = m.node_tree.links
    for k, v in ((0, fac), (1, a), (2, b)):
        if isinstance(v, tuple): n.inputs[k].default_value = (*v, 1)
        elif isinstance(v, (int, float)): n.inputs[k].default_value = v
        else: L.new(v, n.inputs[k])
    return n.outputs[0]
def calc(m, op, a, b):
    n = N(m, "Math", operation=op); L = m.node_tree.links
    for k, v in enumerate((a, b)):
        if isinstance(v, (int, float)): n.inputs[k].default_value = v
        else: L.new(v, n.inputs[k])
    return n.outputs[0]
def height(m): g = N(m, "TexCoord"); x = N(m, "SeparateXYZ"); m.node_tree.links.new(g.outputs["Object"], x.inputs[0]); return x.outputs[2]
def ramp(m, v, a, b, c=0, d=1): r = N(m, "MapRange", From_Min=a, From_Max=b, To_Min=c, To_Max=d); m.node_tree.links.new(v, r.inputs["Value"]); return r.outputs[0]
RED = mat("red", (.36, .008, .008), .3, coat=.35); bump(RED, 38, .10, .004, 8); b_ = RED.node_tree.nodes["Principled BSDF"]; L_ = RED.node_tree.links
c_ = mix(RED, noise(RED, 3, lo=.35, hi=.7), (.40, .010, .009), (.24, .006, .008)); runs = calc(RED, "MULTIPLY", noise(RED, 26, (1, 1, .05), .52, .72), .55); c_ = mix(RED, runs, c_, (.055, .012, .010))
mud = calc(RED, "MULTIPLY", ramp(RED, height(RED), .06, .55, .85, 0), noise(RED, 14, lo=.3, hi=.65)); c_ = mix(RED, mud, c_, (.035, .025, .018))
ao = N(RED, "AmbientOcclusion", Distance=.035, samples=3); c_ = mix(RED, ramp(RED, ao.outputs["AO"], .35, .85, .75, 0), c_, (.02, .008, .007)); chip = noise(RED, 17, lo=.715, hi=.735, detail=9); c_ = mix(RED, chip, c_, (.05, .045, .042))
L_.new(c_, b_.inputs["Base Color"]); L_.new(ramp(RED, noise(RED, 7, (1, 1, .3)), 0, 1, .16, .48), b_.inputs["Roughness"])
BLACK = mat("black", (.012, .012, .014), .35, coat=.4); STEEL = mat("steel", (.6, .6, .62), .25, 1); CREAM = mat("backboard", (.42, .37, .28), .5)
GOLD = mat("gold", (.85, .55, .16), .42, .55); SIGN = mat("sign", (.9, .86, .74), .35, emit=(1, .86, .62), power=.85); LAMP = mat("lamp", emit=(1, .80, .52), power=15)
tn_ = SIGN.node_tree; tn_.links.new(ramp(SIGN, noise(SIGN, 5, lo=.3, hi=.7), 0, 1, .55, 1.0), tn_.nodes["Principled BSDF"].inputs["Emission Strength"])
tn_ = CREAM.node_tree; cr = mix(CREAM, noise(CREAM, 5, (1, 1, .4)), (.50, .45, .34), (.30, .26, .18)); cr = mix(CREAM, calc(CREAM, "MULTIPLY", noise(CREAM, 24, (1, 1, .06), .5, .75), .5), cr, (.12, .09, .05)); tn_.links.new(cr, tn_.nodes["Principled BSDF"].inputs["Base Color"])
g_ = N(CREAM, "TexCoord"); w_ = N(CREAM, "TexNoise", noise_dimensions="4D", Scale=5.0, Detail=2.0, W=A.t * .55); v_ = N(CREAM, "TexVoronoi", Scale=15.0, feature="DISTANCE_TO_EDGE"); ad = N(CREAM, "MixRGB"); ad.inputs[0].default_value = .30     # rippling light on the wall under water
tn_.links.new(g_.outputs["Object"], w_.inputs["Vector"]); tn_.links.new(g_.outputs["Object"], ad.inputs[1]); tn_.links.new(w_.outputs["Color"], ad.inputs[2]); tn_.links.new(ad.outputs[0], v_.inputs["Vector"])
ca = calc(CREAM, "POWER", ramp(CREAM, v_.outputs["Distance"], 0, .26, 1, 0), 2.4); wl = Z0_ + A.depth; ca = calc(CREAM, "MULTIPLY", ca, ramp(CREAM, height(CREAM), wl - .01, wl - .6, .055, .008)); ca = calc(CREAM, "MULTIPLY", ca, ramp(CREAM, height(CREAM), wl - .005, wl, 1, 0))
tn_.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .9, .62, 1); tn_.links.new(ca, tn_.nodes["Principled BSDF"].inputs["Emission Strength"])
DUCK = mat("duck", (.92, .50, .004), .32, coat=.3); DUCK.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .15; DUCK.node_tree.nodes["Principled BSDF"].inputs["Subsurface Scale"].default_value = .02; BEAK = mat("beak", (.85, .16, .01), .35)
def thin_glass():
    m, t, o = nodes("pane"); tr = N(m, "BsdfTransparent"); gl = N(m, "BsdfGlossy", Roughness=.03); fo = N(m, "BsdfTranslucent", Color=(.8, .85, .85, 1)); lw = N(m, "LayerWeight"); L = t.links
    f = calc(m, "ADD", calc(m, "MULTIPLY", calc(m, "POWER", lw.outputs["Facing"], 5), .85), .07); mist = calc(m, "MULTIPLY", noise(m, 4, (1, 1, .7), .38, .72), ramp(m, height(m), Z0_ + A.depth, 1.95, .10, .34))
    a_ = N(m, "MixShader"); b_ = N(m, "MixShader"); L.new(mist, a_.inputs[0]); L.new(tr.outputs[0], a_.inputs[1]); L.new(fo.outputs[0], a_.inputs[2]); L.new(f, b_.inputs[0]); L.new(a_.outputs[0], b_.inputs[1]); L.new(gl.outputs[0], b_.inputs[2]); L.new(b_.outputs[0], o.inputs[0]); return m
def water():
    m, t, o = nodes("water"); g = t.nodes.new("ShaderNodeBsdfGlass"); g.inputs["IOR"].default_value = 1.33; g.inputs["Roughness"].default_value = 0; g.inputs["Color"].default_value = (.93, .99, 1, 1)
    tr = t.nodes.new("ShaderNodeBsdfTransparent"); lp = t.nodes.new("ShaderNodeLightPath"); x = t.nodes.new("ShaderNodeMixShader")   # shadow rays pass, so the lamp lights what is under water
    t.links.new(lp.outputs["Is Shadow Ray"], x.inputs[0]); t.links.new(g.outputs[0], x.inputs[1]); t.links.new(tr.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs["Surface"])
    v = t.nodes.new("ShaderNodeVolumeAbsorption"); v.inputs["Color"].default_value = (.30, .66, .80, 1); v.inputs["Density"].default_value = 2.3; t.links.new(v.outputs[0], o.inputs["Volume"]); return m
PANE, WATER = thin_glass(), water(); wt_ = WATER.node_tree; ve = N(WATER, "Emission", Color=(.03, .42, .62, 1), Strength=.21); va = N(WATER, "AddShader"); vl = WATER.node_tree.nodes["Material Output"].inputs["Volume"].links[0].from_socket; wt_.links.new(vl, va.inputs[0]); wt_.links.new(ve.outputs[0], va.inputs[1]); wt_.links.new(va.outputs[0], WATER.node_tree.nodes["Material Output"].inputs["Volume"]); DROP = water(); DROP.node_tree.links.remove(DROP.node_tree.nodes["Material Output"].inputs["Volume"].links[0])
def drops(n, xs, zs, y, big=.0042, runs=0):        # raindrops standing on a face, drawn as flattened beads
    V, F = [], []; U, K = 8, 3
    for k in range(n + runs):
        r = .0011 + (big - .0011) * random.random() ** 3; x, z = random.uniform(*xs), random.uniform(*zs); up = random.uniform(1, 1.35) if k < n else random.uniform(8, 26); r = r if k < n else random.uniform(.0012, .0022); z = z if k < n else zs[0] + (z - zs[0] - A.t * (.012 + .05 * (k % 7) / 7)) % (zs[1] - zs[0]); q = len(V); V.append((x, y - r * .55, z))
        for i in range(1, K + 1):
            p = math.pi / 2 * i / K; V += [(x + r * math.sin(p) * math.cos(u * 2 * math.pi / U), y - r * .55 * math.cos(p), z + r * up * math.sin(p) * math.sin(u * 2 * math.pi / U)) for u in range(U)]
        F += [(q, q + 1 + (u + 1) % U, q + 1 + u) for u in range(U)] + [(q + 1 + i * U + u, q + 1 + i * U + (u + 1) % U, q + 1 + (i + 1) * U + (u + 1) % U, q + 1 + (i + 1) * U + u) for i in range(K - 1) for u in range(U)]
    me = bpy.data.meshes.new("drops"); me.from_pydata(V, [], F); return add("drops", me, DROP, True)

# ---------- shapes
def add(name, me, m, smooth=False):
    o = bpy.data.objects.new(name, me); C.objects.link(o); me.materials.append(m)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o
def box(x0, x1, y0, y1, z0, z1, m, bev=0):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0))
    me = bpy.data.meshes.new("box"); b.to_mesh(me); b.free(); o = add("box", me, m)
    if bev: d = o.modifiers.new("b", "BEVEL"); d.width = bev; d.segments = 3
    return o
def ball(c, r, m, sq=(1, 1, 1)):
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=32, v_segments=20, radius=r)
    for v in b.verts: v.co = Vector((v.co.x * sq[0], v.co.y * sq[1], v.co.z * sq[2])) + Vector(c)
    me = bpy.data.meshes.new("ball"); b.to_mesh(me); b.free(); return add("ball", me, m, True)
def turn(objs, ang):          # turn a face's parts about the box's middle
    for o in objs: o.rotation_euler.z = ang

# ---------- the booth: aluminium and glass
W = .44; P = .05; Z0 = .06; ZG0, ZG1, ZT = .115, 1.88, 1.90; RT = 2.17; FACE = W - .012
ALU = mat("aluminium", (.62, .63, .64), .30, .82); L_ = ALU.node_tree.links; b_ = ALU.node_tree.nodes["Principled BSDF"]; bump(ALU, 60, .05, .002, 6)
c_ = mix(ALU, noise(ALU, 5, (1, 1, .4), .3, .7), (.66, .67, .68), (.50, .51, .52)); c_ = mix(ALU, calc(ALU, "MULTIPLY", noise(ALU, 28, (1, 1, .05), .60, .80), .16), c_, (.12, .11, .10)); c_ = mix(ALU, calc(ALU, "MULTIPLY", ramp(ALU, height(ALU), .05, .4, .8, 0), noise(ALU, 14, lo=.3, hi=.65)), c_, (.05, .045, .04)); L_.new(c_, b_.inputs["Base Color"]); L_.new(ramp(ALU, noise(ALU, 6), 0, 1, .24, .40), b_.inputs["Roughness"])
TEAL = mat("enamel", (.012, .20, .24), .28, coat=.5); PANEL = mat("lit panel", (.9, .9, .86), .35, emit=(1, .95, .84), power=1.5); BLUE = mat("letters", (.01, .05, .22), .4); RUB = mat("rubber", (.015, .015, .016), .7)
box(-W - .03, W + .03, -W - .03, W + .03, 0, Z0, mat("plinth", (.16, .155, .145), .8), .01)
for sx in (-1, 1):
    for sy in (-1, 1): x, y = sx * (W - P / 2), sy * (W - P / 2); box(x - P / 2, x + P / 2, y - P / 2, y + P / 2, Z0, RT - .02, ALU, .006)
def face(ang, door):
    y = -FACE; I = W - P; r = [box(-I, I, y, y + .03, Z0, ZG0, TEAL, .004), box(-I, I, y - .003, y + .033, ZG0 - .012, ZG0 + .012, ALU, .003), box(-I + .027, I - .027, y + .003, y + .027, .98, 1.015, ALU, .003), box(-I + .001, I - .001, y - .002, y + .032, ZG1 - .02, ZT, ALU, .003)]
    if door:        # two folding leaves, with a rubber edge between
        for s in (-1, 1): r += [box(min(s * .005, s * .032), max(s * .005, s * .032), y - .004, y + .03, ZG0, ZG1, ALU, .003), box(min(s * (I - .026), s * I), max(s * (I - .026), s * I), y, y + .03, ZG0, ZG1, ALU, .003)]
        r += [box(-.005, .005, y - .001, y + .025, ZG0, ZG1, RUB), box(.045, .062, y - .042, y - .026, .90, 1.10, STEEL, .005), box(.047, .060, y - .03, y + .004, .91, .925, STEEL), box(.047, .060, y - .03, y + .004, 1.075, 1.09, STEEL)]
    me = bpy.data.meshes.new("pane"); me.from_pydata([(-I, y + .014, ZG0), (I, y + .014, ZG0), (I, y + .014, ZG1), (-I, y + .014, ZG1)], [], [(0, 1, 2, 3)]); r.append(add("pane", me, PANE))
    if ang != math.pi / 2: r.append(drops(1500, (-I, I), (ZG0, ZG1), y + .013, runs=50)); r += [drops(130, (s * (W - .025) - .02, s * (W - .025) + .02), (.1, 1.9), -W, .0034, 6) for s in (-1, 1)]
    turn(r, ang)
def top(ang):       # a lit sign on every side
    y = -W - .012; r = [box(-W - .012, W + .012, y, y + .03, ZT, RT - .02, ALU, .004), box(-.38, .38, y - .006, y + .002, ZT + .035, RT - .055, PANEL, .002)]
    c = bpy.data.curves.new("t", "FONT"); c.body = "TELEPHONE"; c.size = .135; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = .001; c.space_character = 1.06; c.font = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf" if os.name == "nt" else "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
    o = bpy.data.objects.new("t", c); C.objects.link(o); c.materials.append(BLUE); e = bpy.data.objects.new("turn", None); C.objects.link(e); o.parent = e; e.rotation_euler.z = ang; o.location = (0, y - .0085, (ZT + RT - .02) / 2 - .002); o.rotation_euler.x = math.pi / 2; turn(r, ang)
for k in range(4): face(k * math.pi / 2, k == 0); top(k * math.pi / 2)
box(-W - .035, W + .035, -W - .035, W + .035, RT - .022, RT + .018, ALU, .012); hz_top = lambda x, y: RT + .02
# inside: the pay phone on its back panel, a shelf with the directory hung from it
by = FACE - .035; box(-.24, .24, by - .014, by, .75, 1.80, CREAM, .004); PH = mat("pay phone", (.02, .02, .022), .3, coat=.5)
PX, PZ = -.06, .17; bx = lambda x0, x1, y0, y1, z0, z1, m, v=0: box(PX + x0, PX + x1, by - y0, by - y1, PZ + z0, PZ + z1, m, v); IVORY = mat("ivory", (.70, .66, .55), .4)
bx(-.115, .115, .17, .014, 1.10, 1.56, PH, .018); bx(-.108, .108, .176, .165, 1.452, 1.548, STEEL, .006); bx(.005, .09, .178, .165, 1.125, 1.195, STEEL, .005)
for q in range(3): ball((PX - .06 + .06 * q, by - .17, PZ + 1.565), .015, STEEL, (1, 1, .6))
ball((PX + .035, by - .172, PZ + 1.325), .074, IVORY, (1, .10, 1)); ball((PX + .035, by - .177, PZ + 1.325), .060, STEEL, (1, .10, 1)); ball((PX + .035, by - .182, PZ + 1.325), .024, IVORY, (1, .12, 1))
for q in range(10): u_ = math.radians(-60 + q * 30); ball((PX + .035 + .043 * math.cos(u_), by - .183, PZ + 1.325 + .043 * math.sin(u_)), .0088, PH, (1, .35, 1))
for z0, z1, y0, y1, w_ in ((1.235, 1.445, .150, .105, .019), (1.42, 1.49, .172, .092, .031), (1.18, 1.25, .172, .092, .031)): bx(-.165 - w_, -.165 + w_, y0, y1, z0, z1, PH, .017)      # the handset on its hook
bx(-.135, -.11, .14, .10, 1.40, 1.425, STEEL, .004)
V_ = [(PX - .165 + .035 * math.sin(k * .33) * (k / 40), by - .13 + .03 * math.cos(k * .9), PZ + 1.18 - .30 * math.sin(math.pi * k / 44)) for k in range(41)]; cu = bpy.data.curves.new("cord", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .006; sp_ = cu.splines.new("POLY"); sp_.points.add(40); [setattr(p_, "co", (*v, 1)) for p_, v in zip(sp_.points, V_)]; o = bpy.data.objects.new("cord", cu); C.objects.link(o); cu.materials.append(STEEL)
box(-.26, .26, by - .25, by - .014, .915, .935, STEEL, .006); BOOK = mat("directory", (.75, .42, .01), .6); box(-.19, .02, by - .165, by - .155, .62, .90, BOOK, .003); box(-.19, .02, by - .115, by - .105, .62, .90, BOOK, .003); box(-.182, .012, by - .155, by - .115, .627, .893, IVORY); box(-.16, -.01, by - .167, by - .164, .78, .85, PH); [box(-.16, -.01 - .03 * q, by - .167, by - .164, .74 - .03 * q, .752 - .03 * q, PH) for q in range(3)]
for q, (x, z, w, h, c) in enumerate(((-.17, 1.62, .11, .13, (.62, .60, .52)), (.13, 1.62, .13, .10, (.08, .20, .40)), (.18, 1.30, .07, .12, (.55, .10, .05)))): box(x - w / 2, x + w / 2, by - .0175, by - .0145, z, z + h, mat(f"card{q}", c, .7))
box(-.25, .25, -.25, .25, ZT - .03, ZT - .012, LAMP)

# ---------- the water, with a gently moving top
I = FACE - .032; zt = Z0 + A.depth; n = 90; t = A.t
def wave(x, y): return .0035 * math.sin(17 * x + 6 * y + 2.1 * t) + .003 * math.sin(-9 * x + 21 * y + 1.7 * t + 1) + .0016 * math.sin(38 * x + 31 * y - 3.4 * t) + sum(.005 * math.exp(-5 * r) * math.cos(55 * r - 9 * t) for r in (math.hypot(x + .2, y + .22), math.hypot(x - .27, y - .02)))
if A.depth > 0:
    b = bmesh.new(); g = {}
    for i in range(n + 1):
        for j in range(n + 1): x = -I + 2 * I * i / n; y = -I + (I + FACE - .04) * j / n; g[i, j] = b.verts.new((x, y, zt + wave(x, y)))
    for i in range(n):
        for j in range(n): b.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]; low = [b.verts.new((g[q].co.x, g[q].co.y, Z0 + .002)) for q in ring]
    for k in range(len(ring)): q = (k + 1) % len(ring); b.faces.new((low[k], low[q], g[ring[q]], g[ring[k]]))
    b.faces.new(low[::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new("water"); b.to_mesh(me); b.free(); o = add("water", me, WATER)
    for p in o.data.polygons: p.use_smooth = p.normal.z > .5
    # the duck
    dk = [ball((0, 0, .035), .085, DUCK, (1.25, .9, .68)), ball((.062, 0, .125), .052, DUCK), ball((-.1, 0, .068), .034, DUCK, (1.3, .8, .7)), ball((.118, 0, .118), .024, BEAK, (1.2, 1, .45))] + [ball((.098, s * .028, .142), .0085, BLACK) for s in (-1, 1)] + [ball((-.015, s * .07, .05), .045, DUCK, (1.2, .4, .7)) for s in (-1, 1)]
    e = bpy.data.objects.new("duck", None); C.objects.link(e); OUT = Z0 + LEVEL > RT + .25; e.location = (.04, -.33, Z0 + LEVEL + 1.6 * wave(.04, -.33) - .004 + .22 * math.sin(math.pi * min(1, (Z0 + LEVEL - RT - .25) / .32))) if OUT else (.245, -.27, min(zt + wave(.245, -.27) - .004, 1.70 + .012 * math.sin(1.9 * t))); e.rotation_euler = (.05 * math.sin(1.3 * t), -.06 + .04 * math.sin(1.7 * t), math.radians(-28 + 9 * math.sin(.8 * t)))
    for o in dk: o.parent = e

# ---------- Mount Waialeale: the water goes on up, out through the roof, as a clear column the size of the box
if Z0 + LEVEL > RT:
    m, tt, o = nodes("column"); gl = N(m, "BsdfGlass", IOR=1.33, Roughness=0.0, Color=(.90, .98, 1, 1)); tr = N(m, "BsdfTransparent"); em = N(m, "Emission", Color=(.16, .62, .85, 1)); lw = N(m, "LayerWeight"); lp = N(m, "LightPath"); a_ = N(m, "AddShader"); x_ = N(m, "MixShader"); K_ = tt.links
    K_.new(ramp(m, calc(m, "POWER", lw.outputs["Facing"], 3), 0, 1, .022, .17), em.inputs["Strength"]); K_.new(gl.outputs[0], a_.inputs[0]); K_.new(em.outputs[0], a_.inputs[1]); K_.new(lp.outputs["Is Shadow Ray"], x_.inputs[0]); K_.new(a_.outputs[0], x_.inputs[1]); K_.new(tr.outputs[0], x_.inputs[2]); K_.new(x_.outputs[0], o.inputs["Surface"])
    v = N(m, "VolumeAbsorption", Color=(.30, .66, .80, 1), Density=.8); K_.new(v.outputs[0], o.inputs["Volume"])
    b = bmesh.new(); g = {}; n = 90; J = W + .012; zc = Z0 + LEVEL; ROWS = int(40 * max(1, (Z0 + LEVEL - RT) / 1.5)); rnd = lambda x, y: (max(-J, min(J, x)), max(-J, min(J, y)))
    side = lambda x, y, z: 1 + .017 * math.sin(7 * z - 3.1 * t + 5 * x) + .010 * math.sin(15 * z - 5.3 * t + 9 * y) + .005 * math.sin(31 * z - 8 * t + 23 * (x + y))       # its sides slide and shiver
    for i in range(n + 1):
        for j in range(n + 1): x = -J + 2 * J * i / n; y = -J + 2 * J * j / n; q = side(x, y, zc); g[i, j] = b.verts.new((x * q, y * q, zc + 1.6 * wave(x, y)))
    for i in range(n):
        for j in range(n): b.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]; prev = [g[q] for q in ring]
    for r_ in range(1, ROWS + 1):
        z = zc + ((RT + .019) - zc) * r_ / ROWS; cur = []
        for q in ring: x = -J + 2 * J * q[0] / n; y = -J + 2 * J * q[1] / n; k = side(x, y, z); cur.append(b.verts.new((x * k, y * k, z)))
        for k in range(len(ring)): q = (k + 1) % len(ring); b.faces.new((cur[k], cur[q], prev[q], prev[k]))
        prev = cur
    b.faces.new(prev[::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new("column"); b.to_mesh(me); b.free(); add("column", me, m, True)
    BUB = mat("bubble", (.8, .95, 1), .1, emit=(.45, .85, 1), power=.2); g_ = random.Random(11)
    for k in range(900):       # bubbles going up through it
        x, y, r_, sp = g_.uniform(-.4, .4), g_.uniform(-.4, .4), g_.uniform(.0016, .0062), g_.uniform(.35, .8); ht = 12.0; z = RT + .1 + (g_.uniform(0, ht) + sp * t) % ht
        if z < zc - .03 and z > hz_top(x, y) + .02: ball((x + .015 * math.sin(6 * z + k), y, z), r_, BUB)
# ---------- the gauge board: a river level board, marked in feet from the floor of the box
FT = .3048; BX, BY = .74, -.30; BW = .105; HT = max(8 * FT, LEVEL + 1.4 * FT)
WHITE = mat("board", (.78, .77, .70), .45); L_ = WHITE.node_tree.links; b_ = WHITE.node_tree.nodes["Principled BSDF"]
c_ = mix(WHITE, calc(WHITE, "MULTIPLY", noise(WHITE, 22, (1, 1, .07), .5, .75), .55), (.62, .59, .48), (.20, .16, .10)); L_.new(c_, b_.inputs["Base Color"]); L_.new(c_, b_.inputs["Emission Color"]); b_.inputs["Emission Strength"].default_value = .05
MARK = mat("mark", (.012, .013, .016), .4); box(BX - .03, BX + .03, BY + .012, BY + .07, 0, Z0 + HT + .06, BLACK, .004); box(BX - BW, BX + BW, BY, BY + .014, Z0, Z0 + HT, WHITE, .003)
for k in range(int(HT / FT * 10)):        # a river gauge board in feet, a mark every tenth of a foot
    if k % 2 == 0: z = Z0 + k * FT / 10; box(BX - BW + .004, BX - BW + (.080 if k % 10 == 0 else .042), BY - .003, BY + .002, z, z + FT / 10, MARK)
def write(body, size, x, z, m):
    c = bpy.data.curves.new("n", "FONT"); c.body = body; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = .002; c.font = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf" if os.name == "nt" else "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
    o = bpy.data.objects.new("n", c); C.objects.link(o); c.materials.append(m); o.location = (x, BY - .004, z); o.rotation_euler.x = math.pi / 2
RUST = mat("redmark", (.45, .012, .012), .4)
for k in range(1, int(HT / FT) + 1): box(BX - BW, BX + BW, BY - .0025, BY + .001, Z0 + k * FT - .004, Z0 + k * FT + .004, RUST); (write(str(k), .155 if k < 10 else .125, BX + .042, Z0 + k * FT + .075, RUST) if (k + .5) * FT < HT else None)
# ---------- the street
WET = mat("pavement", (.09, .088, .084), .5); nd = WET.node_tree; pb = nd.nodes["Principled BSDF"]; oi = N(WET, "ObjectInfo"); tone = ramp(WET, oi.outputs["Random"], 0, 1, 0, .8)
gc_ = mix(WET, tone, (.115, .11, .10), (.055, .055, .056)); gc_ = mix(WET, noise(WET, 160, lo=.45, hi=.62, detail=3), gc_, (.035, .035, .035)); gc_ = mix(WET, calc(WET, "MULTIPLY", noise(WET, 2.2), .6), gc_, (.03, .029, .027)); nd.links.new(gc_, pb.inputs["Base Color"])
pud = noise(WET, 1.3, lo=.47, hi=.56, detail=5); nd.links.new(calc(WET, "ADD", ramp(WET, pud, 0, 1, .02, .24), calc(WET, "MULTIPLY", noise(WET, 60), calc(WET, "MULTIPLY", pud, .2))), pb.inputs["Roughness"])
hn = N(WET, "TexNoise", Scale=130.0, Detail=5.0); hc = N(WET, "TexCoord"); hb = N(WET, "Bump", Distance=.006); nd.links.new(hc.outputs["Object"], hn.inputs["Vector"]); nd.links.new(hn.outputs["Fac"], hb.inputs["Height"]); nd.links.new(ramp(WET, pud, 0, 1, .03, .7), hb.inputs["Strength"]); nd.links.new(hb.outputs[0], pb.inputs["Normal"])



for i in range(-8, 11):        # a concrete sidewalk in big squares, then the wet road
    for j in range(-15, 3): x = i * 1.22 + .2; y = j * 1.22; z = random.uniform(-.004, .003); box(x - .605, x + .605, y - .605, y + .605, -.08, z, WET, .006)
box(-7, 9, 3.05, 3.25, -.12, .002, WET, .02); box(-60, 60, -40, 90, -.2, -.075, WET)
def light(kind, loc, power, col, size=1, aim=None):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = col; o = bpy.data.objects.new("l", l); C.objects.link(o); o.location = loc
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    if aim: o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
NEON = lambda n, c, p: mat(n, c, .4, emit=c, power=p); RN_, TN_, WN_ = NEON("neon red", (1, .008, .006), 3.4), NEON("neon teal", (.02, .75, .72), 3.2), NEON("neon warm", (1, .16, .07), 5); Y = 13.0; XC = 5.0
CHR = mat("diner steel", (.55, .56, .58), .22, 1); EN = mat("diner enamel", (.42, .012, .014), .25, coat=.5); DARK = mat("dark", (.02, .025, .035), .15)
box(XC - 9, XC + 7, Y, Y + 5, 0, 3.35, CHR)
for k in range(9): box(XC - 9.02, XC + 7.02, Y - .035, Y, .12 + k * .10, .19 + k * .10, CHR, .012)      # fluted steel below the windows
box(XC - 9.03, XC + 7.03, Y - .05, Y, 1.04, 1.20, EN, .01); box(XC - 9.03, XC + 7.03, Y - .07, Y, 2.62, 3.05, EN, .02); box(XC - 9.3, XC + 7.3, Y - .35, Y + 5.2, 3.30, 3.52, CHR, .08)
INN = mat("inside", emit=(1, .56, .24), power=.6); p = INN.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; INN.node_tree.links.new(ramp(INN, noise(INN, .9, lo=.3, hi=.7), 0, 1, .22, .75), p); SHADE = mat("shade", (.05, .02, .015), .6, emit=(1, .2, .08), power=.06); PEND = mat("pendant", emit=(1, .74, .42), power=14)
for k in range(10):
    x = XC - 8.2 + k * 1.6; box(x - .72, x + .72, Y - .02, Y - .005, 1.24, 2.58, INN); box(x + .73, x + .87, Y - .06, Y, 1.2, 2.62, CHR, .01); ball((x, Y - .10, 2.30), .09, PEND, (1, .5, .8)); box(x - .72, x + .72, Y - .03, Y - .02, 1.24, 1.42, SHADE)
    for q in (-.42, .05, .45):
        if random.random() < .6: ball((x + q, Y - .05, 1.62), .10, SHADE, (.9, .3, 1.15)); ball((x + q, Y - .05, 1.38), .19, SHADE, (1, .3, .9))      # people at the counter, far out of focus
for z, m in ((3.62, RN_), (3.14, TN_), (2.56, TN_)): box(XC - 9.2, XC + 7.2, Y - .40 if z > 3.2 else Y - .10, Y - .36 if z > 3.2 else Y - .06, z, z + .04, m)
def neon(body, size, x, y, z, m, tube, font="arialbd.ttf"):       # letters drawn in glass tube
    c = bpy.data.curves.new("neon", "FONT"); c.body = body; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.fill_mode = "NONE"; c.bevel_depth = tube; c.space_character = 1.12; c.font = bpy.data.fonts.load("C:/Windows/Fonts/" + font if os.name == "nt" else "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
    o = bpy.data.objects.new("neon", c); C.objects.link(o); c.materials.append(m); o.location = (x, y, z); o.rotation_euler.x = math.pi / 2; return o
neon("DINER", 1.0, XC - .42, Y - .3, 4.45, RN_, .042); neon("DINER", 1.0, XC - .42, Y - .18, 4.45, WN_, .012)
for x in (XC - 1.6, XC - .8, XC, XC + .8): box(x - .03, x + .03, Y - .1, Y - .04, 3.5, 4.7, BLACK)
neon("OPEN", .42, XC + 2.55, Y - .12, 1.98, TN_, .018); neon("EAT", .5, XC - 2.35, Y - .12, 1.98, RN_, .02)
for h in range(-4, 6): x = h * 7 + 4; z = 4.5 + 3 * random.random(); box(x - 3.4, x + 3.4, 34, 40, 0, z, DARK); [box(x + q - .5, x + q + .5, 33.95, 34, zz, zz + 1.2, INN) for q in (-2, 0, 2) for zz in (1.2, 3.6) if random.random() < .35 and zz + 1.2 < z]
GLOW = mat("street", emit=(1, .50, .16), power=45); HEAD = mat("head", emit=(1, .86, .66), power=60); TAIL = mat("tail", emit=(1, .03, .01), power=22); GREEN = mat("green", emit=(.05, 1, .45), power=16)
for x, y, z, r, m in ((1.55, 9.5, .72, .07, TAIL), (2.75, 9.5, .72, .07, TAIL), (7.6, 24, .75, .07, HEAD), (8.4, 24, .75, .07, HEAD), (9.6, 30, 4.6, .10, GREEN), (.6, 30, 4.6, .10, GREEN)): ball((x, y, z), r, m)
for x, y in ((1.2, 17), (10.5, 19), (-4, 18)): box(x - .05, x + .05, y - .05, y + .05, 0, 6.0, BLACK); ball((x, y, 6.1), .16, GLOW); light("POINT", (x, y - .4, 5.8), 420, (1, .6, .28), .15)
light("AREA", (XC - 1, Y - .8, 4.6), 700, (1, .10, .08), 3.5, (0, 0, .6)); light("AREA", (XC, Y - .6, 2.0), 420, (1, .60, .30), 4, (2, 0, .2)); light("AREA", (2.2, 3.0, 3.2), 150, (1, .16, .12), .9, (0, 0, 1.2)); light("AREA", (-2.6, 2.6, 3.0), 110, (.10, .85, .85), .9, (0, 0, 1.2))      # the neon's light on the booth and the ground
light("AREA", (-4.2, -4.4, 5.2), 420, (.66, .78, 1), 2.6, (0, 0, 1.1)); light("AREA", (3.4, -2.6, 3.8), 90, (1, .64, .36), 1.0, (0, 0, 1.2)); light("AREA", (-1.6, -5.2, 1.6), 60, (.85, .92, 1), 2.2, (0, 0, 1.1)); light("POINT", (0, -.05, 1.80), 13, (1, .88, .70), .12)
[light("AREA", (-3.2, 2.6, z), 260 * timeline.clip((LEVEL - z + 2) / 2), (.45, .78, 1), 1.6, (0, 0, z)) for z in range(3, 15, 3) if LEVEL > z - 2]
if A.depth > .15: light("POINT", (0, -.12, Z0 + A.depth * .55), 2.8 * min(1, A.depth), (.85, 1, .9), .12).visible_camera = False

# ---------- far off, only seen from the top: the ocean under a low moon
UP = timeline.ez((LEVEL - 3) / 6)
SEA = mat("sea", (.010, .055, .085), .06); sn = bump(SEA, .30, 1.0, 1.6, 9); sn.noise_dimensions = "4D"; sn.inputs["W"].default_value = A.t * .7; me = bpy.data.meshes.new("sea"); me.from_pydata([(-6000, 95, .3), (6000, 95, .3), (6000, 9000, .3), (-6000, 9000, .3)], [], [(0, 1, 2, 3)]); add("sea", me, SEA)
MOON = mat("moon", emit=(1, .90, .72), power=2.6); moon = ball((560, 2600, timeline.TOP + 74.4), 40, MOON); l = light("SUN", (560, 2600, 255), .035, (1, .88, .70), .02, (0, 0, 10)); l.data.angle = .03; l.visible_glossy = False
for o in [q for q in bpy.data.objects if q.data and getattr(q.data, "materials", None) and MOON.name in q.data.materials]: o.visible_glossy = False
# the moon's path on the sea: hundreds of separate glints, each opening and closing as the swell turns it
gr = random.Random(8); vs, fs = [], []; eye = Vector((-1.4, -6.2, timeline.TOP + .8)); az0 = math.atan2(560 - eye.x, 2600 - eye.y)
for k in range(1500):
    down = math.radians(.14 + 7.0 * gr.random() ** 1.7); az = az0 + math.radians(gr.gauss(0, .55 + .20 * math.degrees(down))); ph, sp = gr.uniform(0, 6.283), gr.uniform(1.6, 4.2); on = max(0, math.sin(ph + sp * A.t)) ** 1.5; wide = math.radians(gr.uniform(.08, .30)) * (.55 + .05 * math.degrees(down)) * on; tall = math.radians(.020 + .004 * math.degrees(down)) * (.4 + .6 * on)
    if on < .06: continue
    d = (eye.z - .3) / math.tan(down)
    if d < 100: continue
    cx, cy = eye.x + d * math.sin(az), eye.y + d * math.cos(az); hw, hh = d * wide / 2, d * tall; ux, uy = math.cos(az), -math.sin(az); n = len(vs)
    vs += [(cx - ux * hw, cy - uy * hw, .32 + hh / 2), (cx, cy, .32), (cx + ux * hw, cy + uy * hw, .32 + hh / 2), (cx, cy, .32 + hh)]; fs.append((n, n + 1, n + 2, n + 3))
me = bpy.data.meshes.new("glints"); me.from_pydata(vs, [], fs); add("glints", me, mat("glint", (0, 0, 0), 1, emit=(1, .88, .70), power=1.5 * UP))
light("AREA", (-2.2, -3.4, Z0 + LEVEL + 2.4), UP * 150, (1, .93, .82), 1.4, (0, -.3, Z0 + LEVEL)); light("AREA", (2.6, 2.2, Z0 + LEVEL + 1.6), UP * 70, (.55, .80, 1), 1.2, (0, -.3, Z0 + LEVEL))      # the duck's own light, up there
for k in range(150): x, y = random.uniform(-90, 130), random.uniform(42, 92); ball((x, y, random.uniform(1, 5)), .11, random.choice((GLOW, GLOW, HEAD)))      # the town between here and the shore

# ---------- rain: thin streaks, a little brighter towards the lamps
m, tt, oo = nodes("rain"); e = tt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (.72, .82, 1, 1); e.inputs[1].default_value = .5; tr = tt.nodes.new("ShaderNodeBsdfTransparent"); x = tt.nodes.new("ShaderNodeMixShader"); x.inputs[0].default_value = .15
tt.links.new(tr.outputs[0], x.inputs[1]); tt.links.new(e.outputs[0], x.inputs[2]); tt.links.new(x.outputs[0], oo.inputs[0])
V, F = [], []; CAM = timeline.camera(A.t)[0]
RH = 18
for k in range(15000):
    y = random.uniform(-4.5, 14); sp = 1.3 + (y + 9) * .17; x0 = random.uniform(-sp, sp); L = random.uniform(.16, .42); w = random.uniform(.0006, .0012); z = (random.uniform(0, RH) - 7 * t) % RH; x0 += .07 * z
    if abs(x0) < W + .06 and abs(y) < W + .06 and z < max(2.2, Z0 + LEVEL): continue
    if math.dist((x0, y, z), CAM) < 1.6: continue
    q = len(V); V += [(x0 - w, y, z), (x0 + w, y, z), (x0 + w + L * .07, y, z + L), (x0 - w + L * .07, y, z + L)]; F.append((q, q + 1, q + 2, q + 3))
me = bpy.data.meshes.new("rain"); me.from_pydata(V, [], F); add("rain", me, m).visible_shadow = False

V, F = [], []        # each splash: a low ring of tiny beads thrown up from the paving
for k in range(760):
    ph = t / .34 + k * .6180; g_ = random.Random(k * 7919 + int(ph)); age = (ph % 1) * .34; y = g_.uniform(-4, 4); x0 = g_.uniform(-2.8, 3.4)       # each lives a third of a second, then lands somewhere new
    if abs(x0) < .5 and abs(y) < .5: continue
    for i in range(g_.randint(5, 11)):
        u = g_.uniform(0, 6.28); out = g_.uniform(.08, .24) * age; h = g_.uniform(.5, 1.45) * age - 4.9 * age * age; s_ = g_.uniform(.0010, .0026); X, Y_, Z = x0 + out * math.cos(u), y + out * math.sin(u), h; q = len(V)
        if h < 0: continue
        V += [(X + s_, Y_, Z), (X - s_, Y_, Z), (X, Y_ + s_, Z), (X, Y_ - s_, Z), (X, Y_, Z + s_ * 1.8), (X, Y_, Z - s_ * 1.8)]; F += [(q + p, q + r_, q + v) for p, r_, v in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
me = bpy.data.meshes.new("splash"); me.from_pydata(V, [], F); add("splash", me, DROP, True)

# ---------- sky, camera, render
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.018, .034, .060, 1); bg.inputs[1].default_value = .7
c = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", c); C.objects.link(cam); S.camera = cam; CP, CT, CL = timeline.camera(A.t); cam.location = CP; cam.rotation_euler = (Vector(CT) - cam.location).to_track_quat("-Z", "Y").to_euler()
c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.lens = CL; c.clip_end = 20000; c.dof.use_dof = True; c.dof.focus_distance = math.dist(CP, (0, -.36, min(max(CP[2], 1.2), max(1.5, CT[2])))); c.dof.aperture_fstop = timeline.sharp(A.t) * (CL / 88) ** 1.3 * (9.2 / math.hypot(CP[0], CP[1])) ** 1.4
r = S.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, A.scale; y = S.cycles; y.device = "CPU"; y.samples = A.samples; y.use_adaptive_sampling = True; y.adaptive_threshold = .03
y.seed = round(A.t * 30); y.use_denoising = True; y.denoiser = "OPENIMAGEDENOISE"; y.max_bounces = 14; y.transmission_bounces = 10; y.transparent_max_bounces = 16; y.diffuse_bounces = 3; y.glossy_bounces = 5; y.caustics_reflective = y.caustics_refractive = False; y.sample_clamp_indirect = 4
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .6; r.image_settings.file_format = "PNG"; r.filepath = os.path.join(H, A.out)
for o in S.objects:
    if o.type == "LIGHT" and o.data.type != "SUN": o.visible_glossy = o.visible_transmission = False
if A.crop: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = A.crop
S.use_nodes = True; ct = S.node_tree; rl = next(n for n in ct.nodes if n.type == "R_LAYERS"); cp = next(n for n in ct.nodes if n.type == "COMPOSITE"); gg = ct.nodes.new("CompositorNodeGlare"); gg.glare_type = "BLOOM"        # the lens glow round bright lamps
for k, v in (("Threshold", 1.2), ("Strength", .28), ("Size", .5)):
    if k in gg.inputs: gg.inputs[k].default_value = v
ct.links.new(rl.outputs["Image"], gg.inputs["Image"]); ct.links.new(gg.outputs["Image"], cp.inputs["Image"])
t0 = time.time(); bpy.ops.render.render(write_still=True); print("RENDER SECONDS", round(time.time() - t0, 1))
