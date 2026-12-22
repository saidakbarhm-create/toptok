"""Tom aksesuarlari: old chiqmali ikki nishabli tomda hamma elementlar.

  blender-python tom_aksesuar.py CHIQISH_PAPKA KORINISH
KORINISH: umumiy | konyok | karniz | endova | sayt. O'lchamlar metrda.
Rang (ixtiyoriy): --rang NOM (RANG lug'atidan). Endova ham planka rangida chiqadi.
"""
import math
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

OUT, VIEW = sys.argv[1], sys.argv[2]
L, W, H, OV = 12.0, 8.0, 3.0, 0.5
XC, HW, YW = 2.0, 2.0, -6.0        # chiqma o'qi, yarim eni, old devori
T = math.tan(math.radians(30))
K = 1 / math.cos(math.radians(30))
C = H + 0.16 + W / 2 * T           # konyokda karkas usti
RID = C + 0.02 * K                 # tunuka usti (konyokda)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = {"devor": (.80, .74, .64), "tom": (.27, .33, .38), "planka": (.42, .05, .035), "vodostok": (.85, .85, .83),
       "metall": (.09, .10, .11), "gisht": (.42, .17, .10), "oyna": (.05, .10, .15), "rom": (.9, .9, .9),
       "panel": (.015, .03, .10), "eshik": (.16, .09, .05), "yer": (.30, .33, .24), "mis": (.65, .27, .10),
       "taxta": (.6, .4, .2), "endova": (.85, .42, .05)}
RANG = {"kulrang": ((.27, .33, .38), (.42, .05, .035)), "qizil": ((.30, .045, .035), (.22, .03, .025)),
        "grafit": ((.045, .05, .058), (.03, .034, .04)), "yashil": ((.035, .12, .07), (.025, .085, .05))}
if "--rang" in sys.argv:
    COL["tom"], COL["planka"] = RANG[sys.argv[sys.argv.index("--rang") + 1]]
    COL["endova"] = COL["planka"]
mats = {}
for n, c in COL.items():
    m = mats[n] = bpy.data.materials.new(n)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value = (*c, 1)
    s.inputs["Roughness"].default_value = .15 if n in ("oyna", "panel") else .5


def mesh(mat, v, f):
    me = bpy.data.meshes.new(mat)
    me.from_pydata(v, [], f)
    me.materials.append(mats[mat])
    o = bpy.data.objects.new(mat, me)
    sc.collection.objects.link(o)
    return o


def prism(mat, a, b):
    n = len(a)
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(mat, list(a) + list(b), f)


def slab(mat, poly, z, h0, h1):
    return prism(mat, [(x, y, z(x, y) + h0) for x, y in poly], [(x, y, z(x, y) + h1) for x, y in poly])


def box(mat, x0, x1, y0, y1, z0, z1, M=None):
    b = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    v = [Vector((x, y, z)) for z in (z0, z1) for x, y in b]
    if M:
        v = [M @ p for p in v]
    return prism(mat, v[:4], v[4:])


def tube(mat, pts, r, n=14):
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = [u * math.cos(i * math.tau / n) * r + w * math.sin(i * math.tau / n) * r for i in range(n)]
        prism(mat, [p + e for e in ring], [q + e for e in ring])


def clip(poly, a, b, c):
    res = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if dp <= 1e-9:
            res.append(p)
        if dp * dq < -1e-15:
            t = dp / (dp - dq)
            res.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return res


# Tekisliklar (tunuka usti)
zf = lambda x, y: RID + T * y
zr = lambda x, y: RID - T * y
CW = RID - T * (W / 2) + T * HW            # chiqma konyogi balandligi
zl = lambda x, y: CW - T * (XC - x)
zp = lambda x, y: CW - T * (x - XC)
YJ = -(W / 2 - HW)                         # chiqma konyogi asosiy nishabga tutashgan y
x0, x1, ye = -OV, L + OV, -W / 2 - OV
xl, xr, yw = XC - HW - OV, XC + HW + OV, YW - OV


def roof(poly, z, along):
    slab("taxta", poly, z, -0.14, -0.02)
    slab("tom", poly, z, -0.02, 0)
    i = 0 if along == "x" else 1
    u = min(p[i] for p in poly) + 0.02
    while u < max(p[i] for p in poly):
        a, b = (1, 0) if i == 0 else (0, 1)
        s = clip(clip(poly, a, b, u + .012), -a, -b, -(u - .012))
        if len(s) > 2:
            slab("tom", s, z, 0, 0.035)
        u += 0.5


roof([(xl, ye), (XC, YJ), (XC, 0), (xl, 0)], zf, "x")
roof([(XC, YJ), (xr, ye), (xr, 0), (XC, 0)], zf, "x")
roof([(xr, ye), (x1, ye), (x1, 0), (xr, 0)], zf, "x")
roof([(x0, 0), (x1, 0), (x1, -ye), (x0, -ye)], zr, "x")
roof([(xl, yw), (XC, yw), (XC, YJ), (xl, ye)], zl, "y")
roof([(XC, yw), (xr, yw), (xr, ye), (XC, YJ)], zp, "y")

# Devorlar
box("yer", -400, 400, -400, 400, -.1, 0)
box("devor", 0, L, -W / 2, W / 2, 0, H)
box("devor", XC - HW, XC + HW, YW, -W / 2, 0, H)
e = 0.15
for xa, xb in ((0, .3), (L - .3, L)):
    pr = [(-W / 2, H), (W / 2, H), (W / 2, zr(0, W / 2) - e), (0, RID - e), (-W / 2, zf(0, -W / 2) - e)]
    prism("devor", [(xa, y, z) for y, z in pr], [(xb, y, z) for y, z in pr])
pr = [(XC - HW, H), (XC + HW, H), (XC + HW, zp(XC + HW, 0) - e), (XC, CW - e), (XC - HW, zl(XC - HW, 0) - e)]
prism("devor", [(x, YW, z) for x, z in pr], [(x, YW + .3, z) for x, z in pr])
box("eshik", XC - .5, XC + .5, YW - .03, YW + .01, 0, 2.1)
for x in (5.6, 9.0):
    box("rom", x - .08, x + 1.88, -W / 2 - .04, -W / 2 + .01, .82, 2.28)
    box("oyna", x, x + 1.8, -W / 2 - .05, -W / 2, .9, 2.2)
for y in (-2.6, 1.0):
    box("rom", L - .01, L + .04, y - .08, y + 1.68, .82, 2.28)
    box("oyna", L, L + .05, y, y + 1.6, .9, 2.2)


# 1. Konyok planka
def ridge(p, q, sx, sy):
    for s in (-1, 1):
        a = [Vector(p), Vector(q)]
        d = Vector((sx * s * .17, sy * s * .17, -.17 * T))
        up = Vector((0, 0, .055))
        base = [a[0] + up, a[1] + up, a[1] + up + d, a[0] + up + d]
        prism("planka", base, [v + Vector((0, 0, .015)) for v in base])
    tube("planka", [Vector(p) + Vector((0, 0, .07)), Vector(q) + Vector((0, 0, .07))], .035)


ridge((x0, 0, RID), (x1, 0, RID), 0, 1)
ridge((XC, yw, CW), (XC, YJ + .12, CW), 1, 0)

# 2. Karniz planka (kapelnik) va 4. jelob, kronshteyn, 5. voronka va truba
gut = []


def eave(p, q, out):
    """p-q: tunuka chetining pastki chizig'i, out: tashqariga birlik vektor."""
    p, q, out = Vector(p), Vector(q), Vector(out)
    d = (q - p).normalized()
    a = p - out * .10 + Vector((0, 0, .10 * T + .004))
    b = q - out * .10 + Vector((0, 0, .10 * T + .004))
    r0 = [a, b, q + out * .015, p + out * .015]
    prism("planka", r0, [v + Vector((0, 0, .008)) for v in r0])
    r1 = [p + out * .005, q + out * .005, q + out * .015, p + out * .015]
    prism("planka", [v - Vector((0, 0, .13)) for v in r1], [v + Vector((0, 0, .008)) for v in r1])
    # Jelob: yarim aylana, r = 62 mm (125 mm)
    r, n = .0625, 10
    c0, c1 = p + out * .08 - Vector((0, 0, .10)), q + out * .08 - Vector((0, 0, .10))
    arc = lambda c, rr: [c + out * math.cos(math.pi + i * math.pi / n) * rr
                         + Vector((0, 0, math.sin(math.pi + i * math.pi / n) * rr)) for i in range(n + 1)]
    A, B, Ai, Bi = arc(c0, r), arc(c1, r), arc(c0, r - .006), arc(c1, r - .006)
    m = n + 1
    f = [(i, i + 1, m + i + 1, m + i) for i in range(n)]
    f += [(2 * m + i + 1, 2 * m + i, 3 * m + i, 3 * m + i + 1) for i in range(n)]
    f += [(0, m, 3 * m, 2 * m), (n, m + n, 3 * m + n, 2 * m + n)]
    mesh("vodostok", A + B + Ai + Bi, f)
    for c in (c0, c1):
        prism("vodostok", arc(c, r), [v + d * .004 for v in arc(c, r)])
    ln = (q - p).length
    for i in range(int(ln / .5) + 1):          # kronshteyn har 50 sm
        c = p + d * min(.05 + i * .5, ln - .05) + out * .08 - Vector((0, 0, .10))
        a2 = arc(c, r + .008)
        for u, v in zip(a2, a2[1:]):
            tube("metall", [u, v], .006, 6)
    gut.append((c0, c1))


def down(c, out, wall):
    """c: jelob o'qi nuqtasi, wall: devor yuzasigacha bo'lgan masofa."""
    c, out = Vector(c), Vector(out)
    tube("vodostok", [c - Vector((0, 0, .05)), c - Vector((0, 0, .17))], .06)
    k = c - Vector((0, 0, .17))
    w = k - out * (wall - .08) - Vector((0, 0, .32))
    g = Vector((w.x, w.y, .33))
    tube("vodostok", [k, w, g, g + out * .16 - Vector((0, 0, .08))], .045)
    for z in (.9, 2.1):
        box("metall", w.x - .055, w.x + .055, w.y - .055, w.y + .055, z, z + .03)


zE = zf(0, ye) - .02
eave((xr + .08, ye, zE), (x1, ye, zE), (0, -1, 0))
eave((x1, -ye, zE), (x0, -ye, zE), (0, 1, 0))
eave((xr, yw, zE), (xr, ye - .08, zE), (1, 0, 0))
eave((xl, ye, zE), (xl, yw, zE), (-1, 0, 0))
out = OV + .08
down((L - .12, ye - .08, zE - .10), (0, -1, 0), out)
down((L - .12, -ye + .08, zE - .10), (0, 1, 0), out)
down((.12, -ye + .08, zE - .10), (0, 1, 0), out)
down((xl - .08, YW + .12, zE - .10), (-1, 0, 0), out)


# 3. Torets (shamol) planka
def verge(p, q, out):
    p, q, out = Vector(p), Vector(q), Vector(out)
    up = Vector((0, 0, .045))
    a = [p + up - out * .10, q + up - out * .10, q + up + out * .012, p + up + out * .012]
    prism("planka", a, [v + Vector((0, 0, .008)) for v in a])
    b = [p + out * .002, q + out * .002, q + out * .012, p + out * .012]
    prism("planka", [v - Vector((0, 0, .17)) for v in b], [v + up + Vector((0, 0, .008)) for v in b])


for x, o in ((x1, (1, 0, 0)), (x0, (-1, 0, 0))):
    for s in (-1, 1):
        if x == x0 and s < 0:
            verge((x, YJ - 2.5, zf(0, YJ - 2.5)), (x, 0, RID), o)
        else:
            verge((x, s * -ye, zf(0, ye)), (x, 0, RID), o)
for x in (xl, xr):
    verge((x, yw, zl(xl, 0)), (XC, yw, CW), (0, -1, 0))

# Endova planka
for xe in (xl, xr):
    s = 1 if xe > XC else -1
    n = Vector((s, 1, 0)).normalized() * .12
    a, b = Vector((XC, YJ, 0)), Vector((xe, ye, 0))
    b += (b - a).normalized() * .10
    zs = zp if s > 0 else zl
    main = [a, b, b + n, a + n]
    wing = [a, b, b - n, a - n]
    slab("endova", [(v.x, v.y) for v in main], zf, .030, .045)
    slab("endova", [(v.x, v.y) for v in wing], zs, .030, .045)


# Asosiy old nishabdagi mahalliy o'qlar: x, nishab bo'ylab tepaga, normal
def on(x, up):
    """up: karnizdan nishab bo'ylab masofa."""
    y = ye + up / K
    a = math.radians(30)
    return Matrix(((1, 0, 0, x), (0, math.cos(a), -math.sin(a), y),
                   (0, math.sin(a), math.cos(a), zf(0, y)), (0, 0, 0, 1)))


RUN = 4.5 * K
# Qor tutgich: karnizdan 0,9 m, kronshteyn har 0,8 m
M = on(0, .9)
for sx0, sx1 in ((xr + .4, 7.6), (8.4, L + .3)):       # narvon joyi ochiq qoladi
    for h in (.06, .13):
        tube("metall", [M @ Vector((sx0, 0, h)), M @ Vector((sx1, 0, h))], .016)
    n = math.ceil((sx1 - sx0 - .4) / .8)
    for i in range(n + 1):
        x = sx0 + .2 + i * (sx1 - sx0 - .4) / n
        box("metall", x - .02, x + .02, -.02, .02, 0, .17, M)
        box("metall", x - .025, x + .025, -.05, .22, .035, .045, M)

# Aeratorlar: konyokdan 60 sm past
for x in (5.4, 11.6):
    M = on(x, RUN - .6)
    box("metall", -.17, .17, -.2, .2, 0, .045, M)
    p = M @ Vector((0, 0, 0))
    tube("metall", [p, p + Vector((0, 0, .38))], .06)
    tube("metall", [p + Vector((0, 0, .36)), p + Vector((0, 0, .50))], .10)

# Mo'ri, primikaniye fartugi va zont
cx, cy, s = 7.0, -.75, .30
top = RID + .75                            # konyokdan 0,5 m dan baland
box("gisht", cx - s, cx + s, cy - s, cy + s, zf(0, cy) - .5, top)
for i in range(1, 9):
    z = zf(0, cy) + .22 + i * .115
    if z < top - .03:
        box("rom", cx - s - .002, cx + s + .002, cy - s - .002, cy + s + .002, z, z + .01)
g = .16
ring = lambda q: [(cx - q, cy - q), (cx + q, cy - q), (cx + q, cy + q), (cx - q, cy + q)]
slab("planka", ring(s + g), zf, .03, .05)
slab("planka", ring(s + .012), zf, .03, .20)
box("planka", cx - s - .05, cx + s + .05, cy - s - .05, cy + s + .05, top, top + .04)
for a in (-1, 1):
    for b in (-1, 1):
        box("metall", cx + a * .27 - .012, cx + a * .27 + .012, cy + b * .27 - .012, cy + b * .27 + .012, top, top + .27)
apex = (cx, cy, top + .47)
base = [(x, y, top + .27) for x, y in ring(s + .1)]
mesh("planka", base + [apex], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)])

# Mansard oyna
M = on(6.55, 2.0)
box("planka", -.47, .47, -.68, .68, .0, .05, M)
box("metall", -.39, .39, -.59, .59, .0, .11, M)
box("oyna", -.32, .32, -.52, .52, .1, .118, M)

# Tom narvoni: karnizdan konyokgacha
M = on(8.0, 0)
for d in (-.2, .2):
    tube("metall", [M @ Vector((d, .15, .12)), M @ Vector((d, RUN - .1, .12))], .018)
i = .3
while i < RUN - .2:
    tube("metall", [M @ Vector((-.2, i, .12)), M @ Vector((.2, i, .12))], .012)
    i += .3
for i in (.5, 2.0, 3.5, 4.8):
    for d in (-.2, .2):
        box("metall", d - .015, d + .015, i - .015, i + .015, 0, .12, M)

# Quyosh panellari
for i in range(3):
    M = on(9.25 + i * 1.08, 2.85)
    box("rom", -.52, .52, -.86, .86, .08, .12, M)
    box("panel", -.50, .50, -.84, .84, .11, .125, M)
    for j in range(1, 6):
        yy = -.84 + j * .28
        box("rom", -.50, .50, yy - .003, yy + .003, .12, .127, M)
    box("rom", -.003, .003, -.84, .84, .12, .127, M)

# Yashin qaytargich
tube("mis", [(L + .1, 0, RID + .05), (L + .1, 0, RID + 1.5)], .014)
tube("mis", [(L + .1, .0, RID + .12), (L + .56, .0, RID + .05), (L + .56, 1.2, RID - 1.2 * T + .02),
             (L + .56, 4.0, RID - 4.0 * T), (L + .05, 4.0, H - .1), (L + .05, 4.0, 0)], .010)

# Sofit: svess osti
slab("rom", [(L, ye), (x1, ye), (x1, 0), (L, 0)], zf, -.155, -.142)
slab("rom", [(xr, ye), (x1, ye), (x1, -W / 2), (xr, -W / 2)], zf, -.155, -.142)

# ---------- Kamera ----------
PT = {
    1: (9.6, 0, RID + .1), 2: (10.4, ye + .04, zE + .05), 3: (x1, -2.6, zf(0, -2.6) + .02),
    4: (4.1, -2.0 - 2.1, zf(0, -4.1) + .05), 5: (7.7, ye - .10, zE - .11), 6: (L - .12, -W / 2 - .08, 1.5),
    7: tuple(on(11.35, .9) @ Vector((0, 0, .1))), 8: tuple(on(5.4, RUN - .6) @ Vector((0, 0, .35))),
    9: (cx - .1, cy - s - .1, zf(0, cy - s - .1) + .08), 10: (cx, cy - .2, top + .35),
    11: tuple(on(6.55, 2.0) @ Vector((0, 0, .1))), 12: tuple(on(8.0, 3.3) @ Vector((0, 0, .1))),
    13: (L + .1, 0, RID + 1.1), 14: tuple(on(10.33, 2.85) @ Vector((0, 0, .1))),
}
CAM = {
    "umumiy": ((14.5, -19, 11), (6.0, -1.2, 2.7), 40, list(PT)),
    "sayt": ((14.5, -19, 9.5), (6.0, -1.2, 2.9), 43, []),
    "konyok": ((9.3, -7.5, 8.6), (6.5, -.6, 5.75), 62, [1, 8, 9, 10]),
    "karniz": ((14.3, -8.2, 4.7), (11.5, -4.4, 2.95), 58, [2, 3, 5, 6, 7]),
    "endova": ((8.2, -9.6, 7.6), (3.9, -3.7, 3.6), 56, [4]),
}
if VIEW == "konyok":
    PT[1] = (5.9, 0, RID + .1)
if VIEW == "karniz":
    PT.update({2: (11.0, ye + .04, zE + .05), 5: (10.1, ye - .10, zE - .11), 6: (L - .12, -W / 2 - .08, 2.35),
               3: (x1, -3.7, zf(0, -3.7) + .02), 7: tuple(on(11.2, .9) @ Vector((0, 0, .1)))})
pos, tg, lens, show = CAM[VIEW]
t = bpy.data.objects.new("Nishon", None)
t.location = tg
sc.collection.objects.link(t)
cd = bpy.data.cameras.new("Kamera")
cd.lens = lens
cam = bpy.data.objects.new("Kamera", cd)
cam.location = pos
sc.collection.objects.link(cam)
if VIEW == "sayt":                 # chapda matn uchun bo'sh joy
    cd.shift_x, cd.shift_y = -.17, .035
cam.constraints.new("TRACK_TO").target = t
sc.camera = cam
sd = bpy.data.lights.new("Quyosh", "SUN")
sd.energy, sd.angle = 3.2, .03
so = bpy.data.objects.new("Quyosh", sd)
so.rotation_euler = (math.radians(48), 0, math.radians(-28))
sc.collection.objects.link(so)
w = sc.world = bpy.data.worlds.new("Osmon")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .74, .90, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .7
for o in list(sc.objects):
    if o.type == "MESH":
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 40, True, 4
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = {"umumiy": (1600, 1000), "sayt": (1920, 960)}.get(VIEW, (900, 640))
sc.render.filepath = f"{OUT}/{VIEW}.png"
bpy.context.view_layer.update()
for i in show:
    u = world_to_camera_view(sc, cam, Vector(PT[i]))
    print(f"NUQTA|{i}|{u.x:.4f}|{1 - u.y:.4f}")
bpy.ops.render.render(write_still=True)
