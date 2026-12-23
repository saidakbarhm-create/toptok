"""To'rt tom uchun o'quv rasmlari: tashqi ko'rinish va karkasdan qoplamagacha.

  blender-python tom_varaq.py TUR CHIQISH_PAPKA tashqi|karkas [--tez]
TUR: bir | ikki | tort | mansard. Tuzilma (devor, mauerlat, balka, progon, ustun, nishab tekisliklari)
tom_turlari.py dan olinadi; bu yerda qoplama to'lqini, planka, jelob, sofit qo'shiladi.
NUQTA|raqam|x|y|ok: raqamning rasmdagi o'rni va u kameradan ko'rinishi (ray_cast bilan tekshiriladi).
"""
import math
import os
import sys

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tom_turlari.py"), encoding="utf-8").read()
exec(src.split("\ndeg, height = {")[0])      # faqat funksiyalar va o'lchamlar, sahnasiz

from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

VIEW, TEZ = sys.argv[3], "--tez" in sys.argv
KAR = VIEW == "karkas"
PROF = TUR == "bir"                            # 12 gradusda metallocherepitsa emas, profnastil
BAT_STEP = .30 if PROF else .35
CB, CC = 4.75, 7.7                           # obreshyotka, qoplama boshlanadigan x
XR = L + OV
NISH = {}                                      # nom -> (plane, h, k)


def tolqin(u):
    if PROF:
        q = abs(u / .2 % 1 - .5) * 2
        return .024 * max(0, min(1, (q - .42) / .16))
    return .030 * (.5 + .5 * math.cos(2 * math.pi * u / .18333)) ** .8


def qoplama(name, poly, plane, base):
    A, B, C = plane
    g = math.hypot(A, B)
    gx, gy, k = A / g, B / g, math.sqrt(1 + g * g)
    cx, cy = -gy, gx
    us, vs = [p[0] * cx + p[1] * cy for p in poly], [p[0] * gx + p[1] * gy for p in poly]
    lo, hi, v0, v1 = min(us), max(us), min(vs), max(vs)
    if PROF:
        ub = sorted({round(i * .2 + d, 4) for i in range(int(lo / .2) - 2, int(hi / .2) + 3) for d in (.042, .058, .142, .158)} | {lo, hi})
    else:
        ub = [i * .18333 / 6 for i in range(int(lo / .0305556) - 2, int(hi / .0305556) + 3)]
    ub = [u for u in ub if lo - .2 < u < hi + .2]
    st = (1.0 if PROF else .35) / k
    V, F, SM, idx = [], [], [], {}

    def nuq(x, y, z, key):
        if key is not None and key in idx:
            return idx[key]
        V.append((x, y, A * x + B * y + C + z * k))
        if key is not None:
            idx[key] = len(V) - 1
        return len(V) - 1
    for a, b in zip(ub, ub[1:]):
        col = clip(clip(poly, cx, cy, b), -cx, -cy, -a)
        if len(col) < 3 or area2(col) < 1e-6:
            continue
        j = 0
        while v0 + j * st < v1 - 1e-6:
            lo_v = v0 + j * st
            c = clip(clip(col, gx, gy, lo_v + st), -gx, -gy, -lo_v)
            j += 1
            if len(c) < 3 or area2(c) < 1e-7:
                continue
            ids, past = [], []
            for x, y in c:
                u, v = x * cx + y * cy, x * gx + y * gy
                q = (v - lo_v) / st
                z = base + tolqin(u) + (0 if PROF else .017 * (1 - q))
                i = nuq(x, y, z, None if PROF else (round(u, 4), round(v, 4), j))
                if i not in ids:
                    ids.append(i)
                if v - lo_v < 1e-5 and not PROF:
                    past.append((u, x, y, base + tolqin(u)))
            if len(ids) >= 3:
                F.append(ids)
                SM.append(not PROF)
            if len(past) >= 2:
                past.sort()
                (_, x0, y0, z0), (_, x1, y1, z1) = past[0], past[-1]
                F.append([nuq(x0, y0, z0 - .003, None), nuq(x1, y1, z1 - .003, None), nuq(x1, y1, z1 + .017, None), nuq(x0, y0, z0 + .017, None)])
                SM.append(False)
    parts.append((f"Qoplama_{name}", "tunuka", "tom", V, F, SM))


def slope(name, poly, plane, h=RH, total=None, bat_from=None, cover_from=None, xs=None):
    A, B, C = plane
    g = math.hypot(A, B)
    k = math.sqrt(1 + g * g)
    gx, gy = A / g, B / g
    cx, cy = -gy, gx
    NISH[name] = (plane, h, k)
    stat["yuza"] += area2(poly) * k
    old, chap = name.startswith("old"), name == "chap"
    mid = (L / 2) * cx if abs(cx) > .5 else 0.0
    us = [p[0] * cx + p[1] * cy for p in poly]
    m = int((max(us) - mid - RB / 2) / STEP)
    us_r = sorted([mid + i * STEP for i in range(-m, m + 1)] if xs is None else [x * cx for x in xs])
    for i, u in enumerate(us_r):
        s = clip(clip(poly, cx, cy, u + RB / 2), -cx, -cy, -(u - RB / 2))
        if len(s) < 3 or area2(s) < .01:
            continue
        vs = [p[0] * gx + p[1] * gy for p in s]
        stat["stropila"].append((max(vs) - min(vs)) * k)
        if KAR:
            slab(f"Str_{name}_{i}", "stropila", "yogoch", s, plane, 0, h * k)
    if chap and KAR:
        return
    if KAR and old:
        show, v, e = clip(poly, -1, 0, -CB), min(p[0] * gx + p[1] * gy for p in poly), max(p[0] * gx + p[1] * gy for p in poly)
        while v < e - .03:
            s = clip(clip(show, gx, gy, v + BAT_W / k), -gx, -gy, -v)
            if len(s) >= 3:
                slab(f"Obr_{name}_{v:.2f}", "obreshyotka", "taxta", s, plane, h * k, (h + BAT_T) * k)
            v += BAT_STEP / k
    qoplama(name, clip(poly, -1, 0, -CC) if KAR and old else poly, plane, h + BAT_T + .004)


# ---------- Plankalar, jelob, sofit ----------
def quvur(name, mat, pts, r, n=14):
    pts = [Vector(p) for p in pts]
    V, F = [], []
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])).normalized()
        a = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
        b = t.cross(a)
        V += [tuple(p + a * r * math.cos(2 * math.pi * j / n) + b * r * math.sin(2 * math.pi * j / n)) for j in range(n)]
    for i in range(len(pts) - 1):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
    parts.append((name, "tunuka", mat, V, F, [True] * (len(F) - 2) + [False] * 2))


def jelob(name, P, Q, out):
    """P-Q: lob taxta yuzasidagi ustki chiziq, out: tashqariga (x, y)."""
    r, r2 = .075, .068
    pr = [(r - r * math.cos(math.pi * i / 12), -r * math.sin(math.pi * i / 12)) for i in range(13)]
    pr += [(r + r2 * math.cos(math.pi * i / 12), -r2 * math.sin(math.pi * i / 12)) for i in range(13)]
    V = [(p[0] + out[0] * a, p[1] + out[1] * a, p[2] + b) for p in (P, Q) for a, b in pr]
    n = len(pr)
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    parts.append((name, "tunuka", "planka", V, F))


def novcha(x, y, z, dy=0.0, dx=0.0):
    """Jelobdan devorgacha burilib tushadigan quvur; (dx, dy) devor tomonga."""
    quvur(f"Novcha_{x:.1f}", "planka", [(x, y, z - .05), (x, y, z - .16), (x + dx, y + dy, z - .16 - .8 * (abs(dx) + abs(dy))), (x + dx, y + dy, .25), (x + dx - .12 * (dx < 0) * -1, y + dy - (.12 if dy else 0), .12)], .045)


def karniz(plane, h, k, x0, x1, ye):
    """Old karniz: lob taxta, jelob, sofit."""
    ze = plane[1] * ye + plane[2]
    zt = ze + h * k
    box("Lob", "tunuka", "planka", x0, x1, ye - .025, ye, ze - .02, zt + BAT_T * k - .004)
    jelob("Jelob", (x0, ye - .025, zt - .01), (x1, ye - .025, zt - .01), (0, -1))
    box("Sofit", "tunuka", "sofit", x0, x1, ye, -W / 2, ze - .015, ze - .003)
    return ze, zt


def fronton(plane, h, k, y0, y1, n=""):
    """O'ng yon chet: tik planka va ustki qayrilma, sofit."""
    top = (h + BAT_T) * k
    slab(f"Yon_{n}", "tunuka", "planka", rect(XR, XR + .022, y0, y1), plane, -.02, top + .055 * k)
    slab(f"YonUst_{n}", "tunuka", "planka", rect(XR - .13, XR + .022, y0, y1), plane, top + .045 * k, top + .055 * k)
    slab(f"YonSofit_{n}", "tunuka", "sofit", rect(L, XR, y0, y1), plane, -.014, -.002)


def konyok(p, q, r=.095):
    quvur(f"Konyok_{p[0]:.1f}_{p[1]:.1f}_{q[1]:.1f}", "planka", [p, q], r)


def qor(plane, h, k, x0, x1, y):
    n = Vector((0, -plane[1], 1)).normalized()
    b = Vector((0, y, plane[1] * y + plane[2] + (h + BAT_T) * k))
    for d in (.10, .20):
        q = b + n * d
        quvur(f"Qor_{d}", "planka", [(x0, q.y, q.z), (x1, q.y, q.z)], .014, 8)
    m = max(2, round((x1 - x0) / 1.0))
    for i in range(m + 1):
        x = x0 + .1 + (x1 - x0 - .2) * i / m
        quvur(f"QorT_{i}", "planka", [(x, *(b - n * .02).yz), (x, *(b + n * .23).yz)], .013, 6)


deg, height = {"bir": bir, "ikki": ikki, "tort": tort, "mansard": mansard}[TUR]()
if TUR == "mansard":                           # svess pastga tushadi: oynalar undan pastroq
    parts[:] = [(p[0], p[1], p[2], [(x, y, z - .22) for x, y, z in p[3]], *p[4:]) if p[0].startswith(("Rom_", "Oyna_", "RomY", "OynaY")) else p for p in parts]
if not KAR:                                    # tashqi rasmda karkas ko'rinmaydi
    parts[:] = [p for p in parts if p[2] not in ("yogoch", "taxta")]
box("Sokol", "devor", "sokol", -.015, L + .015, -W / 2 - .015, W / 2 + .015, 0, .4)
X0 = CC if KAR else -OV
pl, h, k = NISH["old1" if TUR == "mansard" else "old"]
YE = -W / 2 - (.3 if TUR == "mansard" else OV)
ze, zt = karniz(pl, h, k, X0, XR, YE)
f = lambda y, p=None: (p or pl)[1] * y + (p or pl)[2]
tp = lambda y, p=None, d=.02: f(y, p) + (h + BAT_T + d) * math.hypot((p or pl)[1], 1)     # qoplama usti
gy = YE - .10
if TUR != "tort":
    novcha(L - .35, gy, zt, dy=-W / 2 - .07 - gy)
if TUR == "ikki":
    p2 = NISH["orqa"][0]
    fronton(pl, h, k, YE, 0), fronton(p2, h, k, 0, -YE, "o")
    konyok((X0, 0, tp(0)), (XR + .03, 0, tp(0)))
elif TUR == "bir":
    fronton(pl, h, k, YE, -YE)
    top = (h + BAT_T) * k
    slab("Yuqori", "tunuka", "planka", rect(X0, XR + .02, -YE - .16, -YE + .025), pl, top + .03, top + .042)
    box("YuqoriLob", "tunuka", "planka", X0, XR + .02, -YE, -YE + .025, f(-YE) - .02, f(-YE) + top + .04)
elif TUR == "mansard":
    p2, p3, p4 = NISH["old2"][0], NISH["orqa1"][0], NISH["orqa2"][0]
    yk = W / 2 - 1.6
    fronton(pl, h, k, YE, -yk, "1"), fronton(p3, h, k, yk, -YE, "3")
    k2 = NISH["old2"][2]
    fronton(p2, h, k2, -yk, 0, "2"), fronton(p4, h, k2, 0, yk, "4")
    konyok((X0, 0, tp(0, p2)), (XR + .03, 0, tp(0, p2)))
    for a, b, p, kk in ((-yk - .09, -yk, pl, k), (-yk, -yk + .16, p2, k2)):
        slab("Sinish", "tunuka", "planka", rect(X0, XR + .02, a, b), p, (h + BAT_T + .036) * kk, (h + BAT_T + .046) * kk)
else:
    r0, r1 = W / 2, L - W / 2
    po = NISH["ong"][0]
    konyok((max(X0, r0), 0, tp(0)), (r1, 0, tp(0)))
    for s in (-1, 1):
        konyok((r1, 0, tp(0)), (XR, s * -YE, tp(YE)))
    if not KAR:
        for s in (-1, 1):
            konyok((r0, 0, tp(0)), (-OV, s * -YE, tp(YE)))
    box("LobO", "tunuka", "planka", XR, XR + .025, YE - .025, -YE, ze - .02, zt + BAT_T * k - .004)
    box("SofitO", "tunuka", "sofit", L, XR, YE, -YE, ze - .015, ze - .003)
    jelob("JelobO", (XR + .025, YE - .1, zt - .01), (XR + .025, -YE, zt - .01), (1, 0))
    novcha(XR + .10, -W / 2 + .35, zt, dx=-(OV + .10 - .07))
if not KAR and TUR != "bir":
    if TUR == "mansard":
        h_, k_ = h, k
        qor(NISH["old2"][0], h, NISH["old2"][2], .3, L - .3, -yk + .35)
    else:
        qor(pl, h, k, 1.2, L - 1.2, YE + .85)

# Fronton chetidagi ochiq joylar: devor ustidan nishab tagigacha
if TUR in ("ikki", "mansard"):
    e = W / 2 - .36
    ych = min(W / 2, (pl[2] - H) / pl[1])
    for s in (-1, 1):
        yz = [(s * e, H), (s * ych, H), (s * ych, f(-ych) - .01), (s * e, f(-e) - .01)]
        end_wall(f"FrontonChet_{s}", L - T, L, yz if f(-ych) - .01 > H + .005 else [yz[0], yz[1], yz[3]])
if TUR == "mansard":
    for s in (-1, 1):
        box(f"SofitSinish_{s}", "tunuka", "sofit", L, XR, s * yk - .006, s * yk + .006, f(-yk) - .014, f(-yk, NISH["old2"][0]))
r = stat["stropila"]
print(f"HISOB|{TUR}|{deg}|{height:.3f}|{len(r)}|{min(r):.2f}|{max(r):.2f}|{sum(r):.0f}|{stat['yuza']:.1f}")

# ---------- Sahna ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
RC = (.040, .044, .050)
COL = {"yogoch": (.60, .36, .15), "taxta": (.78, .58, .33), "devor": (.70, .63, .52), "tom": RC, "planka": tuple(c * .8 for c in RC),
       "sofit": (.62, .58, .50), "eshik": (.10, .055, .03), "rom": (.85, .85, .83), "oyna": (.03, .05, .07), "sokol": (.13, .13, .13),
       "yer": (.24, .29, .17)}
mats = {}
for name, c in COL.items():
    m = mats[name] = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value = (*c, 1)
    s.inputs["Roughness"].default_value = {"tom": .42, "planka": .42, "oyna": .08}.get(name, .8)
    s.inputs["Metallic"].default_value = .15 if name in ("tom", "planka") else 0
import bmesh

box("Yer", "devor", "yer", -400, 400, -400, 400, -.1, 0)
for name, stage, mat, verts, faces, *sm in parts:
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if sm:
        me.polygons.foreach_set("use_smooth", sm[0])
    else:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    me.materials.append(mats[mat])
    sc.collection.objects.link(bpy.data.objects.new(name, me))

KAM = {("karkas", "bir"): ((14.5, -17, 11.5), (5.75, -.2, 3.0), 45), ("karkas", "ikki"): ((14.5, -17, 11.5), (5.75, -.3, 3.7), 43),
       ("karkas", "tort"): ((14.5, -17, 11.5), (5.75, -.3, 3.7), 43), ("karkas", "mansard"): ((14.5, -17.5, 11), (5.75, -.2, 4.3), 39),
       ("tashqi", "bir"): ((19.5, -12.5, 7.6), (7.4, -.6, 2.7), 41), ("tashqi", "ikki"): ((19.5, -12.5, 5.2), (7.6, -.6, 3.3), 40),
       ("tashqi", "tort"): ((19.5, -12.5, 5.2), (7.4, -.6, 3.2), 40), ("tashqi", "mansard"): ((20, -13, 4.6), (7.6, -.6, 3.9), 36)}
loc, tgt, lens = KAM[VIEW, TUR]
cam_d = bpy.data.cameras.new("Kamera")
cam_d.lens = lens
cam = bpy.data.objects.new("Kamera", cam_d)
cam.location = loc
cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(cam)
sc.camera = cam
sun_d = bpy.data.lights.new("Quyosh", "SUN")
sun_d.energy, sun_d.angle = 3.6, .02
sun = bpy.data.objects.new("Quyosh", sun_d)
sun.rotation_euler = (math.radians(50), 0, math.radians(58 if not KAR else -28))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("Osmon")
sc.world = w
w.use_nodes = True
N, K = w.node_tree.nodes, w.node_tree.links
tc, sx, rp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
K.new(tc.outputs["Generated"], sx.inputs[0]), K.new(sx.outputs["Z"], rp.inputs[0]), K.new(rp.outputs[0], N["Background"].inputs[0])
rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.62, .75, .88, 1), (.16, .32, .66, 1)
rp.color_ramp.elements[1].position = .6
N["Background"].inputs[1].default_value = .85

# ---------- Raqamlar o'rni ----------
S1, S3 = -2.2, -1.2
rz = lambda y, p=None: f(y, p) + h * math.hypot((p or pl)[1], 1)           # stropila usti
if KAR:
    ORTA = {"bir": -1.6, "ikki": -2.0, "tort": -2.0, "mansard": -3.0}[TUR]
    NUQ = [("Mauerlat", (2.7, -3.925, Z0 - .03)), ("Stropila", (1.2 if TUR != "tort" else 3.0, ORTA, rz(ORTA)))]
    NUQ += {"bir": [("Progon", (2.7, -.075, f(0) - .08)), ("Ustun", (3.6, -.06, Z0 + .35))],
            "ikki": [("Balka", (2.175, -2.6, Z0 + .15)), ("Progon", (2.1, -.075, f(0) - .12)), ("Ustun", (3.6, -.06, Z0 + 1.35)), ("Podkos", (3.6, -1.0, Z0 + .15 + (f(-1.9) - .12 - Z0 - .15) * .51 + .08))],
            "tort": [("Balka", (3.45, -2.6, Z0 + .15)), ("Diagonal", (1.5, -2.5, 0)), ("Narojnik", (1.2, -3.6, rz(-3.6))), ("Progon", (4.3, -.075, f(0) - .12)), ("Ustun", (4.0, -.06, Z0 + 1.3))],
            "mansard": [("Pol", (2.4, -2.4, Z0 + .18)), ("Progon", (2.1, -2.34, 0)), ("Ustun", (3.6, -2.34, Z0 + 1.5)), ("Zatyajka", (2.46, -1.0, 0)), ("Ustki", (1.2, -1.2, rz(-1.2, NISH["old2"][0]) if TUR == "mansard" else 0))]}[TUR]
    NUQ += [("Obreshyotka", (6.3, ORTA, rz(ORTA) + .05)), ("Qoplama", (9.6 if TUR != "tort" else 8.7, ORTA, tp(ORTA)))]
    if TUR == "mansard":
        z2 = lambda y: f(y, NISH["old2"][0])
        NUQ = [(n, {"Progon": (2.1, -2.34, z2(-2.28) - .1), "Zatyajka": (2.46, -1.0, z2(-2.28) + .05)}.get(n, p)) for n, p in NUQ]
        NUQ.append(("Sinish", (9.6, -yk, tp(-yk) + .03)))
    if TUR == "tort":
        q = (1.5 + OV) / (r0 + OV)
        NUQ = [(n, (1.5, -(W / 2 + OV) * (1 - q), Z0 - (OV + E) * pl[1] + q * (W / 2 + OV) * pl[1] + .15)) if n == "Diagonal" else (n, p) for n, p in NUQ]
    if TUR != "bir":
        NUQ.append(("Konyok", (8.6 if TUR != "tort" else 7.95, 0 if TUR != "tort" else 0, tp(0, NISH["old2"][0] if TUR == "mansard" else pl) + .09)))
    else:
        NUQ.append(("Yuqori planka", (9.6, -YE - .08, tp(-YE - .08) + .03)))
    NUQ.append(("Jelob", (9.6, YE - .17, zt - .05)))
    if TUR == "tort":
        NUQ.append(("Qirra", (10.2, -2.2 + 0 * 1, 0)))
        a = (10.2 - r1) / (XR - r1)
        NUQ[-1] = ("Qirra", (10.2, YE * a, tp(YE * a) + .09))
    else:
        NUQ.append(("Yon planka", (XR + .02, {"bir": .5, "ikki": -2.6, "mansard": -3.2}[TUR], f({"bir": .5, "ikki": -2.6, "mansard": -3.2}[TUR]) + .1)))
else:
    yo = {"bir": -1.0, "ikki": -2.0, "tort": -2.0, "mansard": -3.4}[TUR]
    if TUR == "bir":
        NUQ = [("yuqori", (7.5, -YE - .08, tp(-YE - .08) + .03)), ("nishab", (7.5, yo, tp(yo))), ("yon", (XR + .022, .6, f(.6) + .14)), ("devor", (L, 1.6, H + .35)),
               ("jelob", (7.6, YE - .172, zt - .035)), ("lob", (XR, YE - .02, ze + .03)), ("novcha", (L - .35, -W / 2 - .11, 1.7))]
    elif TUR == "ikki":
        NUQ = [("konyok", (7.0, 0, tp(0) + .09)), ("nishab", (6.0, yo, tp(yo))), ("yon", (XR + .022, -2.4, f(-2.4) + .1)), ("fronton", (L, 0, H + 1.1)),
               ("qor", (8.6, YE + .85, 0)), ("jelob", (7.6, YE - .172, zt - .035)), ("lob", (XR - .02, YE - .025, ze + .02)), ("sofit", (L + .3, 1.9, f(1.9, NISH["orqa"][0]) - .014)), ("novcha", (L - .35, -W / 2 - .11, 1.6))]
    elif TUR == "tort":
        a = .52
        NUQ = [("konyok", (6.2, 0, tp(0) + .09)), ("qirra", (r1 + (XR - r1) * a, YE * a, tp(YE * a) + .08)), ("uchlik", (r1, 0, tp(0) + .09)), ("trapetsiya", (6.0, yo, tp(yo))),
               ("uchburchak", (10.6, .3, po[0] * 10.6 + po[2] + (h + BAT_T + .02) * k)), ("qor", (7.4, YE + .85, 0)), ("jelob", (7.6, YE - .172, zt - .035)), ("novcha", (L + .11, -W / 2 + .35, 1.5))]
    else:
        p2 = NISH["old2"][0]
        NUQ = [("konyok", (6.6, 0, tp(0, p2) + .09)), ("ustki", (6.6, -.9, tp(-.9, p2))), ("sinish", (8.2, -yk - .04, tp(-yk - .04) + .02)), ("pastki", (6.0, yo, tp(yo))),
               ("yon", (XR + .022, -3.3, f(-3.3) + .15)), ("oyna", (L + .05, .45, H + 1.7)), ("jelob", (7.6, YE - .172, zt - .035)), ("sofit", (L + .3, 1.2, f(1.2, NISH["orqa2"][0]) - .014)), ("novcha", (L - .35, -W / 2 - .11, 1.3))]
    if TUR in ("ikki", "tort"):
        n = Vector((0, -pl[1], 1)).normalized() * .20
        NUQ = [(a, (b[0], b[1] + n.y, f(b[1]) + (h + BAT_T) * k + n.z)) if a == "qor" else (a, b) for a, b in NUQ]

sc.render.engine, sc.cycles.device, sc.cycles.use_denoising, sc.cycles.max_bounces = "CYCLES", "CPU", True, 4
sc.view_settings.view_transform = "Standard"
sc.cycles.samples = 6 if TEZ else 48
sc.render.resolution_x, sc.render.resolution_y = 1580, 990
sc.render.resolution_percentage = 50 if TEZ else 100
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
o = Vector(loc)
OLD = {"Ustun": "Stoyka", "Progon": "Progon", "Podkos": "Podkos", "Balka": "Balka", "Zatyajka": "Zatyajka", "Mauerlat": "Mauerlat", "Stropila": "Str_",
       "Narojnik": "Str_", "Ustki": "Str_", "Diagonal": "Diagonal", "Obreshyotka": "Obr_"}


def tegdi(p):
    hit, at, _, _, ob, _ = sc.ray_cast(dg, o, (p - o).normalized())
    return ob, hit and (at - p).length < .22


for i, (nom, p) in enumerate(NUQ, 1):
    p0 = p = Vector(p)
    ob, ok = tegdi(p)
    if KAR and nom in OLD and not (ok and ob.name.startswith(OLD[nom])):      # yog'och qisman to'silgan: yonidan ko'rinadigan joyini topadi
        sil = sorted(((dx * .05, dy * .05, dz * .06) for dx in range(-9, 10) for dy in range(-3, 4) for dz in range(-9, 10)), key=lambda v: math.hypot(*v))
        for v in sil:
            ob, ok = tegdi(p0 + Vector(v))
            if ok and ob.name.startswith(OLD[nom]):
                p = p0 + Vector(v)
                break
        else:
            ok = False
    hit = ob is not None
    u = world_to_camera_view(sc, cam, p)
    print(f"NUQTA|{i}|{u.x:.4f}|{1 - u.y:.4f}|{nom}|{'ok' if ok else 'TOSILGAN ' + ob.name if hit else 'boshliq'}")
sc.render.filepath = f"{OUT}/{TUR}_{VIEW}.png"
bpy.ops.render.render(write_still=True)
