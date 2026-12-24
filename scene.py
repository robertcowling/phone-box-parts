"""A red phone box (K6, 2.51 m tall) with a year's rain standing in it.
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
DUCK = mat("duck", (.93, .62, .02), .3, coat=.3); DUCK.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .15; DUCK.node_tree.nodes["Principled BSDF"].inputs["Subsurface Scale"].default_value = .02; BEAK = mat("beak", (.85, .16, .01), .35)
def thin_glass():
    m, t, o = nodes("pane"); tr = N(m, "BsdfTransparent"); gl = N(m, "BsdfGlossy", Roughness=.03); fo = N(m, "BsdfTranslucent", Color=(.8, .85, .85, 1)); lw = N(m, "LayerWeight"); L = t.links
    f = calc(m, "ADD", calc(m, "MULTIPLY", calc(m, "POWER", lw.outputs["Facing"], 5), .85), .07); mist = calc(m, "MULTIPLY", noise(m, 4, (1, 1, .7), .38, .72), ramp(m, height(m), Z0_ + A.depth, 1.95, .10, .34))
    a_ = N(m, "MixShader"); b_ = N(m, "MixShader"); L.new(mist, a_.inputs[0]); L.new(tr.outputs[0], a_.inputs[1]); L.new(fo.outputs[0], a_.inputs[2]); L.new(f, b_.inputs[0]); L.new(a_.outputs[0], b_.inputs[1]); L.new(gl.outputs[0], b_.inputs[2]); L.new(b_.outputs[0], o.inputs[0]); return m
def water():
    m, t, o = nodes("water"); g = t.nodes.new("ShaderNodeBsdfGlass"); g.inputs["IOR"].default_value = 1.33; g.inputs["Roughness"].default_value = 0; g.inputs["Color"].default_value = (.93, .99, 1, 1)
    tr = t.nodes.new("ShaderNodeBsdfTransparent"); lp = t.nodes.new("ShaderNodeLightPath"); x = t.nodes.new("ShaderNodeMixShader")   # shadow rays pass, so the lamp lights what is under water
    t.links.new(lp.outputs["Is Shadow Ray"], x.inputs[0]); t.links.new(g.outputs[0], x.inputs[1]); t.links.new(tr.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs["Surface"])
    v = t.nodes.new("ShaderNodeVolumeAbsorption"); v.inputs["Color"].default_value = (.30, .66, .80, 1); v.inputs["Density"].default_value = 2.3; t.links.new(v.outputs[0], o.inputs["Volume"]); return m
PANE, WATER = thin_glass(), water(); DROP = water(); DROP.node_tree.links.remove(DROP.node_tree.nodes["Material Output"].inputs["Volume"].links[0])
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

# ---------- the box
W = .46; P = .10; Z0 = .06; ZG0, ZG1, ZT = .30, 1.98, 2.06; FACE = W - .035
box(-W - .02, W + .02, -W - .02, W + .02, 0, Z0, BLACK, .008)
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx * (W - P / 2), sy * (W - P / 2); box(x - P / 2, x + P / 2, y - P / 2, y + P / 2, Z0, ZT, RED, .012)
def face(ang):
    y = -FACE; I = W - P; r = []; r.append(box(-I, I, y, y + .04, Z0, ZG0, RED, .006)); r.append(box(-I + .06, I - .06, y - .008, y + .01, Z0 + .06, ZG0 - .05, RED, .006))
    r.append(box(-I, I, y, y + .04, ZG1, ZT, RED, .004))
    for s in (-1, 1): r.append(box(min(s * I, s * (I - .045)), max(s * I, s * (I - .045)), y, y + .04, ZG0, ZG1, RED, .004)); r.append(box(s * .215 - .011, s * .215 + .011, y + .006, y + .032, ZG0, ZG1, RED, .004))
    for k in range(1, 8): z = ZG0 + (ZG1 - ZG0) * k / 8; r.append(box(-I + .04, I - .04, y + .0075, y + .0305, z - .011, z + .011, RED, .004))
    me = bpy.data.meshes.new("pane"); me.from_pydata([(-I + .04, y + .018, ZG0), (I - .04, y + .018, ZG0), (I - .04, y + .018, ZG1), (-I + .04, y + .018, ZG1)], [], [(0, 1, 2, 3)]); r.append(add("pane", me, PANE))
    if ang != math.pi / 2:
        r.append(drops(1500, (-I + .04, I - .04), (ZG0, ZG1), y + .017, runs=45))
        for s in (-1, 1): r.append(drops(420, (s * (W - .05) - .036, s * (W - .05) + .036), (.1, 2.05), -W, .0036, 14))
        r.append(drops(260, (-I + .02, I - .02), (.08, ZG0 - .01), y - .001, .0036, 8)); r.append(drops(200, (-W + .02, W - .02), (2.07, 2.25), -W, .003, 6))
    if ang == 0: r += [box(.285, .305, y - .035, y - .02, 1.02, 1.2, GOLD, .004), box(.288, .302, y - .03, y + .005, 1.03, 1.05, STEEL), box(.288, .302, y - .03, y + .005, 1.17, 1.19, STEEL)]
    turn(r, ang)
def top(ang):
    r = [box(-.33, .33, -W - .012, -W + .02, 2.095, 2.215, BLACK, .003), box(-.32, .32, -W - .016, -W, 2.105, 2.205, SIGN)]
    c = bpy.data.curves.new("t", "FONT"); c.body = "TELEPHONE"; c.size = .098; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = .001; c.space_character = 1.08
    c.font = bpy.data.fonts.load("C:/Windows/Fonts/timesbd.ttf" if os.name == "nt" else "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"); o = bpy.data.objects.new("t", c); C.objects.link(o); c.materials.append(BLACK)
    e = bpy.data.objects.new("turn", None); C.objects.link(e); o.parent = e; e.rotation_euler.z = ang; o.location = (0, -W - .018, 2.155); o.rotation_euler.x = math.pi / 2
    # a small crown on the pediment
    y = -W - .006; r += [box(-.045, .045, y - .008, y + .01, 2.305, 2.318, GOLD, .002)] + [ball((x, y, z), s, GOLD, (1, .5, 1)) for x, z, s in ((-.038, 2.335, .013), (0, 2.345, .018), (.038, 2.335, .013), (0, 2.37, .008), (-.019, 2.332, .012), (.019, 2.332, .012))]; turn(r, ang)
for k in (0, 1, 3): face(k * math.pi / 2)
for k in range(4): top(k * math.pi / 2)
box(-W, W, -W, W, ZT, 2.255, RED, .008); box(-W - .03, W + .03, -W - .03, W + .03, 2.255, 2.29, RED, .01)
R = 1.071; RN = 40; b = bmesh.new(); g = {}         # the roof: a sphere cut square, which gives each side its curved top
hz = lambda x, y: 2.51 - R + math.sqrt(R * R - x * x - y * y)
for i in range(RN + 1):
    for j in range(RN + 1): x = -W + 2 * W * i / RN; y = -W + 2 * W * j / RN; g[i, j] = b.verts.new((x, y, hz(x, y)))
for i in range(RN):
    for j in range(RN): b.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
ring = [(i, 0) for i in range(RN)] + [(RN, j) for j in range(RN)] + [(i, RN) for i in range(RN, 0, -1)] + [(0, j) for j in range(RN, 0, -1)]; low = [b.verts.new((g[q].co.x, g[q].co.y, 2.28)) for q in ring]
for k in range(len(ring)): q = (k + 1) % len(ring); b.faces.new((low[k], low[q], g[ring[q]], g[ring[k]]))
me = bpy.data.meshes.new("roof"); b.to_mesh(me); b.free(); o = add("roof", me, RED); d = o.modifiers.new("b", "BEVEL"); d.width = .012; d.segments = 3; d.limit_method = "ANGLE"

hz_top = hz
# inside: back wall, notice board, phone, lamp
box(-W + P, W - P, FACE - .04, FACE, Z0, ZT, RED); by = FACE - .045
box(-W + P, W - P, by - .012, by, Z0, 1.95, CREAM, .004); box(-.17, .17, by - .16, by - .012, 1.02, 1.50, BLACK, .015); box(-.13, .06, by - .168, by - .15, 1.30, 1.46, STEEL, .004); box(-.13, .13, by - .166, by - .15, 1.06, 1.16, STEEL, .004)
for x in range(3):
    for z in range(4): box(-.115 + x * .055, -.08 + x * .055, by - .178, by - .16, 1.315 + z * .034, 1.338 + z * .034, BLACK, .003)
box(.085, .125, by - .215, by - .17, 1.22, 1.46, BLACK, .015); box(.075, .135, by - .235, by - .165, 1.42, 1.475, BLACK, .015); box(.075, .135, by - .235, by - .165, 1.205, 1.26, BLACK, .015)
for k, (x, z, w, h, c) in enumerate(((-.2, 1.62, .15, .21, (.7, .66, .52)), (-.03, 1.66, .11, .15, (.55, .12, .05)), (.12, 1.6, .16, .22, (.62, .62, .58)), (-.27, 1.36, .07, .11, (.75, .6, .1)), (.26, 1.32, .08, .11, (.12, .28, .4)))):
    m = mat(f"card{k}", c, .7); m.node_tree.links.new(mix(m, noise(m, 90, (.35, 1, 1.6), .5, .56, 3), c, tuple(q * .25 for q in c)), m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); q = box(x - w / 2, x + w / 2, by - .0155, by - .0125, z, z + h, m)
box(-.2, .2, -.2, .2, 2.035, 2.05, LAMP)

# ---------- the water, with a gently moving top
I = FACE - .046; zt = Z0 + A.depth; n = 90; t = A.t
def wave(x, y): return .0035 * math.sin(17 * x + 6 * y + 2.1 * t) + .003 * math.sin(-9 * x + 21 * y + 1.7 * t + 1) + .0016 * math.sin(38 * x + 31 * y - 3.4 * t) + sum(.005 * math.exp(-5 * r) * math.cos(55 * r - 9 * t) for r in (math.hypot(x + .2, y + .22), math.hypot(x - .27, y - .02)))
if A.depth > 0:
    b = bmesh.new(); g = {}
    for i in range(n + 1):
        for j in range(n + 1): x = -I + 2 * I * i / n; y = -I + (I + FACE - .05) * j / n; g[i, j] = b.verts.new((x, y, zt + wave(x, y)))
    for i in range(n):
        for j in range(n): b.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]; low = [b.verts.new((g[q].co.x, g[q].co.y, Z0 + .002)) for q in ring]
    for k in range(len(ring)): q = (k + 1) % len(ring); b.faces.new((low[k], low[q], g[ring[q]], g[ring[k]]))
    b.faces.new(low[::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new("water"); b.to_mesh(me); b.free(); o = add("water", me, WATER)
    for p in o.data.polygons: p.use_smooth = p.normal.z > .5
    # the duck
    dk = [ball((0, 0, .035), .085, DUCK, (1.25, .9, .68)), ball((.062, 0, .125), .052, DUCK), ball((-.1, 0, .068), .034, DUCK, (1.3, .8, .7)), ball((.118, 0, .118), .024, BEAK, (1.2, 1, .45))] + [ball((.098, s * .028, .142), .0085, BLACK) for s in (-1, 1)] + [ball((-.015, s * .07, .05), .045, DUCK, (1.2, .4, .7)) for s in (-1, 1)]
    e = bpy.data.objects.new("duck", None); C.objects.link(e); OUT = LEVEL > 2.56; e.location = (.04, -.33, Z0 + LEVEL + 1.6 * wave(.04, -.33) - .004 + .22 * math.sin(math.pi * min(1, (LEVEL - 2.56) / .32))) if OUT else (.0, -.22, min(zt + wave(.0, -.22) - .004, 1.785 + .012 * math.sin(1.9 * t))); e.rotation_euler = (.05 * math.sin(1.3 * t), -.06 + .04 * math.sin(1.7 * t), math.radians(-28 + 9 * math.sin(.8 * t)))
    for o in dk: o.parent = e

# ---------- Seathwaite: the water goes on up, out through the roof, as a clear column the size of the box
if LEVEL > 2.26:
    m, tt, o = nodes("column"); gl = N(m, "BsdfGlass", IOR=1.33, Roughness=0.0, Color=(.90, .98, 1, 1)); tr = N(m, "BsdfTransparent"); em = N(m, "Emission", Color=(.16, .62, .85, 1)); lw = N(m, "LayerWeight"); lp = N(m, "LightPath"); a_ = N(m, "AddShader"); x_ = N(m, "MixShader"); K_ = tt.links
    K_.new(ramp(m, calc(m, "POWER", lw.outputs["Facing"], 3), 0, 1, .022, .17), em.inputs["Strength"]); K_.new(gl.outputs[0], a_.inputs[0]); K_.new(em.outputs[0], a_.inputs[1]); K_.new(lp.outputs["Is Shadow Ray"], x_.inputs[0]); K_.new(a_.outputs[0], x_.inputs[1]); K_.new(tr.outputs[0], x_.inputs[2]); K_.new(x_.outputs[0], o.inputs["Surface"])
    v = N(m, "VolumeAbsorption", Color=(.30, .66, .80, 1), Density=1.0); K_.new(v.outputs[0], o.inputs["Volume"])
    b = bmesh.new(); g = {}; n = 90; J = W + .012; zc = Z0 + LEVEL; ROWS = 40; rnd = lambda x, y: (max(-J, min(J, x)), max(-J, min(J, y)))
    side = lambda x, y, z: 1 + .017 * math.sin(7 * z - 3.1 * t + 5 * x) + .010 * math.sin(15 * z - 5.3 * t + 9 * y) + .005 * math.sin(31 * z - 8 * t + 23 * (x + y))       # its sides slide and shiver
    for i in range(n + 1):
        for j in range(n + 1): x = -J + 2 * J * i / n; y = -J + 2 * J * j / n; q = side(x, y, zc); g[i, j] = b.verts.new((x * q, y * q, zc + 1.6 * wave(x, y)))
    for i in range(n):
        for j in range(n): b.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]; prev = [g[q] for q in ring]
    for r_ in range(1, ROWS + 1):
        z = zc + (2.262 - zc) * r_ / ROWS; cur = []
        for q in ring: x = -J + 2 * J * q[0] / n; y = -J + 2 * J * q[1] / n; k = side(x, y, z); cur.append(b.verts.new((x * k, y * k, z)))
        for k in range(len(ring)): q = (k + 1) % len(ring); b.faces.new((cur[k], cur[q], prev[q], prev[k]))
        prev = cur
    b.faces.new(prev[::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new("column"); b.to_mesh(me); b.free(); add("column", me, m, True)
    BUB = mat("bubble", (.8, .95, 1), .1, emit=(.45, .85, 1), power=.2); g_ = random.Random(11)
    for k in range(120):       # bubbles going up through it
        x, y, r_, sp = g_.uniform(-.4, .4), g_.uniform(-.4, .4), g_.uniform(.0016, .0062), g_.uniform(.35, .8); z = 2.3 + (g_.uniform(0, 1.6) + sp * t) % 1.6
        if z < zc - .03 and z > hz_top(x, y) + .02: ball((x + .015 * math.sin(6 * z + k), y, z), r_, BUB)
# ---------- the gauge board: a river level board, marked every 10 cm from the floor of the box
BX, BY = .755, -.30; BW = .105; HT = min(4.2, max(2.5, LEVEL + .42)); WHITE = mat("board", (.78, .77, .70), .45); L_ = WHITE.node_tree.links; b_ = WHITE.node_tree.nodes["Principled BSDF"]
c_ = mix(WHITE, calc(WHITE, "MULTIPLY", noise(WHITE, 22, (1, 1, .07), .5, .75), .55), (.62, .59, .48), (.20, .16, .10)); L_.new(c_, b_.inputs["Base Color"]); L_.new(c_, b_.inputs["Emission Color"]); b_.inputs["Emission Strength"].default_value = .05
MARK = mat("mark", (.012, .013, .016), .4); box(BX - .03, BX + .03, BY + .012, BY + .07, 0, Z0 + HT + .06, BLACK, .004); box(BX - BW, BX + BW, BY, BY + .014, Z0, Z0 + HT, WHITE, .003)
for k in range(int(HT * 10)):
    z = Z0 + k * .1; box(BX - BW + .004, BX - BW + (.075 if k % 10 == 0 else .055 if k % 5 == 0 else .038), BY - .003, BY + .002, z, z + .05, MARK)
def write(body, size, x, z, m):
    c = bpy.data.curves.new("n", "FONT"); c.body = body; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = .002; c.font = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf" if os.name == "nt" else "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
    o = bpy.data.objects.new("n", c); C.objects.link(o); c.materials.append(m); o.location = (x, BY - .004, z); o.rotation_euler.x = math.pi / 2
RUST = mat("redmark", (.45, .012, .012), .4)
for k in [k for k in range(1, 9) if k * .5 + .22 < HT]: write(f"{k // 2}" if k % 2 == 0 else "5", .205 if k % 2 == 0 else .085, BX + .038, Z0 + k * .5 + (.10 if k % 2 == 0 else 0), RUST if k % 2 == 0 else MARK)
for k in [k for k in range(1, 5) if k < HT]: box(BX - BW, BX + BW, BY - .0025, BY + .001, Z0 + k - .004, Z0 + k + .004, RUST)
# ---------- the street
WET = mat("pavement", (.09, .088, .084), .5); nd = WET.node_tree; pb = nd.nodes["Principled BSDF"]; oi = N(WET, "ObjectInfo"); tone = ramp(WET, oi.outputs["Random"], 0, 1, 0, .8)
gc_ = mix(WET, tone, (.115, .11, .10), (.055, .055, .056)); gc_ = mix(WET, noise(WET, 160, lo=.45, hi=.62, detail=3), gc_, (.035, .035, .035)); gc_ = mix(WET, calc(WET, "MULTIPLY", noise(WET, 2.2), .6), gc_, (.03, .029, .027)); nd.links.new(gc_, pb.inputs["Base Color"])
pud = noise(WET, 1.3, lo=.47, hi=.56, detail=5); nd.links.new(calc(WET, "ADD", ramp(WET, pud, 0, 1, .02, .24), calc(WET, "MULTIPLY", noise(WET, 60), calc(WET, "MULTIPLY", pud, .2))), pb.inputs["Roughness"])
hn = N(WET, "TexNoise", Scale=130.0, Detail=5.0); hc = N(WET, "TexCoord"); hb = N(WET, "Bump", Distance=.006); nd.links.new(hc.outputs["Object"], hn.inputs["Vector"]); nd.links.new(hn.outputs["Fac"], hb.inputs["Height"]); nd.links.new(ramp(WET, pud, 0, 1, .03, .7), hb.inputs["Strength"]); nd.links.new(hb.outputs[0], pb.inputs["Normal"])



for i in range(-9, 13):        # paving slabs
    for j in range(-13, 7): x = i * .62 + (.31 if j % 2 else 0); y = j * .62 + .1; z = random.uniform(-.005, .003); box(x - .3065, x + .3065, y - .3065, y + .3065, -.08, z, WET, .004)
box(-40, 40, -40, 60, -.2, -.075, WET)
BR = mat("brick", (.12, .05, .035), .75); tn = BR.node_tree; bk = tn.nodes.new("ShaderNodeTexBrick"); bk.inputs["Color1"].default_value = (.16, .06, .04, 1); bk.inputs["Color2"].default_value = (.09, .035, .025, 1); bk.inputs["Mortar"].default_value = (.12, .11, .1, 1); bk.inputs["Scale"].default_value = 4.5
gc = tn.nodes.new("ShaderNodeTexCoord"); mp = tn.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (math.pi / 2, 0, 0); tn.links.new(gc.outputs["Object"], mp.inputs[0]); tn.links.new(mp.outputs[0], bk.inputs["Vector"]); tn.links.new(bk.outputs["Color"], tn.nodes["Principled BSDF"].inputs["Base Color"])
SLATE = mat("slate", (.03, .034, .045), .35); STONE = mat("stone", (.3, .28, .25), .6); DARK = mat("dark", (.02, .025, .035), .15)
WIN = [mat(f"win{k}", emit=c, power=p) for k, (c, p) in enumerate((((1, .40, .11), .8), ((1, .48, .17), .55), ((1, .34, .09), .42)))]; DOORS = [mat(f"door{k}", c, .3) for k, c in enumerate(((.02, .07, .12), (.12, .02, .03), (.02, .08, .05)))]
CURT = mat("curtain", (.1, .03, .02), .8, emit=(1, .3, .1), power=.05); Y = 24.0
for h in range(-5, 6):         # a terrace over the road, out of focus
    x = h * 4.4 + 7; box(x - 2.2, x + 2.2, Y, Y + 6, -.1, 5.6, BR); box(x + 1.75, x + 2.45, Y + 1.5, Y + 2.6, 5.4, 8.0, BR)
    me = bpy.data.meshes.new("roof"); me.from_pydata([(x - 2.2, Y - .25, 5.5), (x + 2.2, Y - .25, 5.5), (x + 2.2, Y + 3, 7.3), (x - 2.2, Y + 3, 7.3)], [], [(0, 1, 2, 3)]); add("roof", me, SLATE)
    for (wx, wz, w, hh) in ((-1.0, .9, 1.3, 1.5), (-1.0, 3.4, 1.1, 1.4), (1.1, 3.4, 1.0, 1.4)):
        box(x + wx - w / 2 - .1, x + wx + w / 2 + .1, Y - .06, Y, wz - .14, wz + hh + .14, STONE); box(x + wx - w / 2, x + wx + w / 2, Y - .08, Y - .05, wz, wz + hh, random.choice(WIN) if random.random() < .4 else DARK); box(x + wx - .03, x + wx + .03, Y - .1, Y - .07, wz, wz + hh, STONE); box(x + wx - w / 2, x + wx + w / 2, Y - .1, Y - .07, wz + hh / 2 - .03, wz + hh / 2 + .03, STONE)
    box(x + .65, x + 1.55, Y - .07, Y, 0, 2.15, random.choice(DOORS)); box(x + .65, x + 1.55, Y - .07, Y, 2.2, 2.6, random.choice(WIN))
    for wx, wz, w, hh in ((-1.0, .9, 1.3, 1.5), (-1.0, 3.4, 1.1, 1.4), (1.1, 3.4, 1.0, 1.4)):
        for s in (-1, 1): q = x + wx + s * w * .39; box(q - w * .11, q + w * .11, Y - .09, Y - .075, wz, wz + hh, CURT)
def light(kind, loc, power, col, size=1, aim=None):
    l = bpy.data.lights.new("l", kind); l.energy = power; l.color = col; o = bpy.data.objects.new("l", l); C.objects.link(o); o.location = loc
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    if aim: o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
for m in WIN: p = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; m.node_tree.links.new(ramp(m, noise(m, 1.7, lo=.3, hi=.7), 0, 1, p.default_value * .25, p.default_value * 1.9), p)
GLOW = mat("street", emit=(1, .50, .16), power=45); HEAD = mat("head", emit=(1, .86, .66), power=60); TAIL = mat("tail", emit=(1, .03, .01), power=22); GREEN = mat("green", emit=(.05, 1, .45), power=16)
for x, y, z, r, m in ((3.75, 15, .7, .07, HEAD), (4.5, 15, .7, .07, HEAD), (8.2, 17, .8, .06, TAIL), (9.0, 17, .8, .06, TAIL), (5.1, 19, 2.9, .08, GREEN), (6.2, 23, 3.0, .07, GLOW), (11.4, 23, 3.4, .07, GLOW), (5.9, 23, 1.6, .05, HEAD), (10.6, 23, 2.4, .05, HEAD), (11.9, 23, 1.2, .05, GLOW)): ball((x - (.16 * A.t if m is HEAD and y == 15 else 0), y + (.35 * A.t if m is TAIL else 0), z), r, m)
for x, y in ((4.75, 18), (9.9, 20), (-4, 20), (15, 19)): box(x - .05, x + .05, y - .05, y + .05, 0, 4.5, BLACK); ball((x, y, 4.6), .16, GLOW); light("POINT", (x, y - .4, 4.4), 520, (1, .6, .28), .15)
light("AREA", (-4.2, -4.4, 5.2), 330, (.66, .78, 1), 2.6, (0, 0, 1.1)); light("AREA", (2.6, 3.4, 4.2), 420, (1, .58, .26), .5, (0, 0, 1.3)); light("AREA", (3.4, -2.6, 3.8), 90, (1, .64, .36), 1.0, (0, 0, 1.2)); light("AREA", (2.4, -4.2, 5.4), 150, (.70, .82, 1), 1.6, (.2, 0, 3.2)); light("AREA", (-1.6, 3.6, 4.6), 260 if LEVEL > 2.3 else 60, (.45, .78, 1), 1.0, (0, 0, 3.1)); light("POINT", (0, -.05, 1.98), 15, (1, .80, .54), .12)
if A.depth > .15: light("POINT", (0, -.12, Z0 + A.depth * .55), 3.2 * min(1, A.depth), (.85, 1, .9), .12).visible_camera = False

# ---------- rain: thin streaks, a little brighter towards the lamps
m, tt, oo = nodes("rain"); e = tt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (.72, .82, 1, 1); e.inputs[1].default_value = .5; tr = tt.nodes.new("ShaderNodeBsdfTransparent"); x = tt.nodes.new("ShaderNodeMixShader"); x.inputs[0].default_value = .15
tt.links.new(tr.outputs[0], x.inputs[1]); tt.links.new(e.outputs[0], x.inputs[2]); tt.links.new(x.outputs[0], oo.inputs[0])
V, F = [], []; CAM = timeline.camera(A.t)[0]
for k in range(5200):
    y = random.uniform(-4.5, 14); sp = 1.3 + (y + 9) * .17; x0 = random.uniform(-sp, sp); L = random.uniform(.16, .42); w = random.uniform(.0006, .0012); z = (random.uniform(0, 6) - 7 * t) % 6; x0 += .07 * z
    if abs(x0) < W + .06 and abs(y) < W + .06 and z < max(2.6, Z0 + LEVEL): continue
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
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.020, .030, .055, 1); bg.inputs[1].default_value = .7
c = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", c); C.objects.link(cam); S.camera = cam; CP, CT, CL = timeline.camera(A.t); cam.location = CP; cam.rotation_euler = (Vector(CT) - cam.location).to_track_quat("-Z", "Y").to_euler()
c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.lens = CL; c.dof.use_dof = True; c.dof.focus_distance = math.dist(CP, (0, -.36, min(max(CP[2], 1.2), max(1.5, CT[2])))); c.dof.aperture_fstop = .55 * (CL / 88) ** 1.3 * (9.2 / math.hypot(CP[0], CP[1])) ** 1.4
r = S.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, A.scale; y = S.cycles; y.device = "CPU"; y.samples = A.samples; y.use_adaptive_sampling = True; y.adaptive_threshold = .03
y.seed = round(A.t * 30); y.use_denoising = True; y.denoiser = "OPENIMAGEDENOISE"; y.max_bounces = 14; y.transmission_bounces = 10; y.transparent_max_bounces = 16; y.diffuse_bounces = 3; y.glossy_bounces = 5; y.caustics_reflective = y.caustics_refractive = False; y.sample_clamp_indirect = 4
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .6; r.image_settings.file_format = "PNG"; r.filepath = os.path.join(H, A.out)
for o in S.objects:
    if o.type == "LIGHT": o.visible_glossy = o.visible_transmission = False
if A.crop: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = A.crop
S.use_nodes = True; ct = S.node_tree; rl = next(n for n in ct.nodes if n.type == "R_LAYERS"); cp = next(n for n in ct.nodes if n.type == "COMPOSITE"); gg = ct.nodes.new("CompositorNodeGlare"); gg.glare_type = "BLOOM"        # the lens glow round bright lamps
for k, v in (("Threshold", 1.2), ("Strength", .28), ("Size", .5)):
    if k in gg.inputs: gg.inputs[k].default_value = v
ct.links.new(rl.outputs["Image"], gg.inputs["Image"]); ct.links.new(gg.outputs["Image"], cp.inputs["Image"])
t0 = time.time(); bpy.ops.render.render(write_still=True); print("RENDER SECONDS", round(time.time() - t0, 1))
