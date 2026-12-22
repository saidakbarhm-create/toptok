"""9 xil fortichkaning 3D rasmi: blender-python fortichka.py CHIQISH_PAPKA [tur ...]"""
import math
import os
import sys

import bpy
import bmesh  # bpy dan keyin yuklanishi shart
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fortichka_shakl import OV, T, TURLAR

OUT = sys.argv[1]
COL = {"tom": (.27, .33, .38), "qoplama": (.42, .05, .035), "devor": (.82, .77, .68), "rom": (.92, .92, .92),
       "oyna": (.05, .10, .15), "metall": (.09, .10, .11), "taxta": (.6, .4, .2)}
TH = .03


def mesh(mat, v, f):
    me = bpy.data.meshes.new(mat)
    me.from_pydata(v, [], f)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats[mat])
    o = bpy.data.objects.new(mat, me)
    bpy.context.scene.collection.objects.link(o)


def prism(mat, a, b):
    n = len(a)
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    mesh(mat, list(a) + list(b), f + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


def slab(mat, poly, z, h0, h1):
    prism(mat, [(x, y, z(x, y) + h0) for x, y in poly], [(x, y, z(x, y) + h1) for x, y in poly])


def wallp(mat, pts, y0, y1):
    prism(mat, [(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts])


def tube(mat, pts, r, n=10):
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        c = [u * math.cos(i * math.tau / n) * r + w * math.sin(i * math.tau / n) * r for i in range(n)]
        prism(mat, [p + e for e in c], [q + e for e in c])


def inset(pts, dist):
    """Qavariq ko'pburchakni ichkariga dist ga siljitadi (CCW tartib)."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]
    ln = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        d = math.dist(a, b)
        n = (-(b[1] - a[1]) / d, (b[0] - a[0]) / d)
        ln.append((n[0], n[1], n[0] * a[0] + n[1] * a[1] + dist))
    big = [(-9, -9), (9, -9), (9, 9), (-9, 9)]
    for a, b, c in ln:
        res = []
        for p, q in zip(big, big[1:] + big[:1]):
            dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
            if dp >= 0:
                res.append(p)
            if dp * dq < 0:
                t = dp / (dp - dq)
                res.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        big = res
    return big


def window(pts, bars=True):
    wallp("rom", pts, -.03, .0)
    g = inset(pts, .05)
    wallp("oyna", g, -.035, -.02)
    x0, x1 = min(p[0] for p in g), max(p[0] for p in g)
    z0, z1 = min(p[1] for p in g), max(p[1] for p in g)
    if bars:
        wallp("rom", [(-.014, z0), (.014, z0), (.014, z1), (-.014, z1)], -.045, -.03)


def build(k):
    d = TURLAR[k]
    zt = lambda x, y: T * y
    X, Y0, Y1 = 2.3, -1.3, 3.3
    slab("tom", [(-X, Y0), (X, Y0), (X, Y1), (-X, Y1)], zt, -.05, 0)
    for i in range(10):
        x = -2.25 + i * .5
        slab("tom", [(x - .012, Y0), (x + .012, Y0), (x + .012, Y1), (x - .012, Y1)], zt, 0, .035)
    w, h = d["w"], d["yon"]
    if d["tur"] == "oyna":
        a = math.atan(T)
        M = Matrix.Translation((0, .5, T * .5)) @ Matrix.Rotation(a, 4, "X")
        for mat, x, y, z0, z1 in (("metall", .48, .69, 0, .05), ("qoplama", .39, .59, 0, .10), ("oyna", .32, .52, .05, .108)):
            c = [(-x, -y), (x, -y), (x, y), (-x, y)]
            prism(mat, [M @ Vector((*p, z0)) for p in c], [M @ Vector((*p, z1)) for p in c])
        return .6
    wallp("devor", d["devor"], 0, .05)
    y1 = 0
    if h:
        y1 = h / (T - d["t2"]) if d["tur"] == "bir" else h / T
        for s in (-1, 1):
            tri = [(.051, T * .051), (y1, T * y1), (.051, h + .051 * d.get("t2", 0) * (d["tur"] == "bir"))]
            prism("devor", [(s * w, y, z) for y, z in tri], [(s * (w - .05), y, z) for y, z in tri])
    edge = []
    if d["tur"] == "ext":
        P = d["prof"]
        N = []
        for i in range(len(P)):
            a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
            ns = [(-(q[1] - p[1]) / math.dist(p, q), (q[0] - p[0]) / math.dist(p, q))
                  for p, q in ((a, P[i]), (P[i], b)) if p != q]
            nx, nz = sum(n[0] for n in ns) / len(ns), sum(n[1] for n in ns) / len(ns)
            m = nx * nx + nz * nz
            N.append((P[i][0] + nx / m * TH, P[i][1] + nz / m * TH))
        yy = lambda p: max(p[1], 0) / T + .02
        for i in range(len(P) - 1):
            a, b, c, e = P[i], P[i + 1], N[i + 1], N[i]
            q = (a, b, c, e)
            prism("qoplama", [(p[0], -OV, p[1]) for p in q], [(p[0], yy(p), p[1]) for p in q])
        edge = [(p[0], p[1] / T, p[1] + .02) for p in N]
        if len(P) < 8:
            for p in N[1:-1]:
                tube("qoplama", [(p[0], -OV, p[1]), (p[0], p[1] / T, p[1])], .022)
    elif d["tur"] == "bir":
        z = lambda x, y: h + d["t2"] * y
        m = w + OV
        slab("qoplama", [(-m, -OV), (m, -OV), (m, y1 + .05), (-m, y1 + .05)], z, 0, TH)
        for i in range(5):
            x = -m + .02 + i * (2 * m - .04) / 4
            slab("qoplama", [(x - .01, -OV), (x + .01, -OV), (x + .01, y1), (x - .01, y1)], z, TH, TH + .03)
        edge = [(-m, y1 * .93, T * y1 * .93 + .02), (-m, y1 + .05, T * y1 + .05), (m, y1 + .05, T * y1 + .05),
                (m, y1 * .93, T * y1 * .93 + .02)]
    else:
        t, m = d["t2"], w + OV
        ze = h - OV * t
        top = ze + t * m
        for s in (-1, 1):
            z = lambda x, y: ze + t * (m - abs(x))
            slab("qoplama", [(s * m, -OV), (s * m, ze / T + .03), (0, top / T + .03), (0, m - OV)], z, 0, TH)
            tube("qoplama", [(s * m, -OV, ze + TH), (0, m - OV, top + TH)], .022)
        slab("qoplama", [(-m, -OV), (m, -OV), (0, m - OV)], lambda x, y: ze + t * (y + OV), 0, TH)
        tube("qoplama", [(0, m - OV, top + TH), (0, top / T, top + TH)], .022)
        edge = [(-m, ze / T, ze + .03), (0, top / T, top + .03), (m, ze / T, ze + .03)]
    if d["tur"] != "bir":
        tube("metall", edge, .02)
    # Oyna shakli
    if k == "kozcha":
        pts = [(x, .10 + .40 * (1 + math.cos(math.pi * x / .95)) / 2) for x in [-.70 + i * .1 for i in range(15)]]
        pts = [(-.70, .10)] + pts + [(.70, .10)]
        g = [(x * .92, .13 + (z - .10) * .84) for x, z in pts]
        wallp("rom", pts, -.03, 0)
        wallp("oyna", g, -.035, -.02)
        for x in (-.33, 0, .33):
            wallp("rom", [(x - .012, .12), (x + .012, .12), (x + .012, .47 - abs(x) * .3), (x - .012, .47 - abs(x) * .3)], -.045, -.03)
    else:
        window(inset(d["devor"], .10 if k != "uch" else .13))
    return {"bir": .85, "tekis": .75, "kozcha": .55}.get(k, .75)


for k in sys.argv[2:] or list(TURLAR):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = {}
    for n, c in COL.items():
        m = mats[n] = bpy.data.materials.new(n)
        m.use_nodes = True
        s = m.node_tree.nodes["Principled BSDF"]
        s.inputs["Base Color"].default_value = (*c, 1)
        s.inputs["Roughness"].default_value = .15 if n == "oyna" else .5
    zc = build(k)
    t = bpy.data.objects.new("Nishon", None)
    t.location = (0.05, .55, zc)
    sc.collection.objects.link(t)
    cd = bpy.data.cameras.new("Kamera")
    cd.lens = 66
    cam = bpy.data.objects.new("Kamera", cd)
    cam.location = (3.6, -5.6, 3.3)
    sc.collection.objects.link(cam)
    cam.constraints.new("TRACK_TO").target = t
    sc.camera = cam
    sd = bpy.data.lights.new("Quyosh", "SUN")
    sd.energy, sd.angle = 3.0, .05
    so = bpy.data.objects.new("Quyosh", sd)
    so.rotation_euler = (math.radians(48), 0, math.radians(-30))
    sc.collection.objects.link(so)
    w = sc.world = bpy.data.worlds.new("Osmon")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.72, .80, .90, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .75
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 32, True, 4
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 640, 500
    sc.render.filepath = f"{OUT}/{k}.png"
    bpy.ops.render.render(write_still=True)
