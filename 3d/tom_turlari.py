"""To'rt xil tomning qurilishi: tuzilma, hisob-kitob, rasm va yig'ilish animatsiyasi.

Ishga tushirish:
  blender-python tom_turlari.py TUR CHIQISH_PAPKA [--anim | --hisob]
TUR: bir | ikki | tort | mansard. O'lchamlar metrda.

Har bir nishab reja ko'rinishidagi ko'pburchak va tekislik (z = A*x + B*y + C)
sifatida beriladi. Stropila, obreshyotka va tunuka shu ko'pburchakdan kesib olinadi,
shuning uchun kalta stropilalar (narojnik) ham o'zi to'g'ri chiqadi.
"""
import math
import sys

import bpy

TUR, OUT = sys.argv[1], sys.argv[2]
ANIM, HISOB = "--anim" in sys.argv, "--hisob" in sys.argv

L, W, H = 12.0, 8.0, 3.0   # uy uzunligi, eni, devor balandligi
OV = 0.5                   # svess
STEP = 0.6                 # stropila qadami (o'qdan o'qqacha)
RB, RH = 0.05, 0.15        # stropila kesimi
BAT_W, BAT_T, BAT_STEP = 0.10, 0.025, 0.30  # obreshyotka
SHEET = 0.012              # tunuka (ko'rinishi uchun qalinroq chizilgan)
Z0 = H + 0.15              # mauerlat usti
E = 0.15                   # mauerlat o'qi devor chetidan

parts = []                 # (nom, bosqich, material, vertices, faces)
stat = {"stropila": [], "yogoch": 0.0, "yuza": 0.0}


def tan(g):
    return math.tan(math.radians(g))


# ---------- Geometriya ----------
def clip(poly, a, b, c):
    """Ko'pburchakning a*x + b*y <= c qismini qoldiradi."""
    res = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if dp <= 1e-9:
            res.append(p)
        if (dp < -1e-9 and dq > 1e-9) or (dp > 1e-9 and dq < -1e-9):
            t = dp / (dp - dq)
            res.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return res


def area2(poly):
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2


def add(name, stage, mat, bottom, top, wood=True):
    n = len(bottom)
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    parts.append((name, stage, mat, list(bottom) + list(top), faces))


def slab(name, stage, mat, poly, plane, z0, z1):
    if len(poly) < 3:
        return
    A, B, C = plane
    add(name, stage, mat, [(x, y, A * x + B * y + C + z0) for x, y in poly],
        [(x, y, A * x + B * y + C + z1) for x, y in poly])


def box(name, stage, mat, x0, x1, y0, y1, z0, z1):
    slab(name, stage, mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (0, 0, 0), z0, z1)
    if mat == "yogoch":
        stat["yogoch"] += (x1 - x0) * (y1 - y0) * (z1 - z0)


def beam(name, stage, p, q, w, h):
    """p dan q ga pastki o'qi bo'yicha to'sin, uchlari tik kesilgan."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy)
    sx, sy = -dy / d * w / 2, dx / d * w / 2
    v = h * math.dist(p, q) / d
    base = [(p[0] + sx, p[1] + sy, p[2]), (p[0] - sx, p[1] - sy, p[2]),
            (q[0] - sx, q[1] - sy, q[2]), (q[0] + sx, q[1] + sy, q[2])]
    add(name, stage, "yogoch", base, [(x, y, z + v) for x, y, z in base])
    stat["yogoch"] += w * h * math.dist(p, q)


def end_wall(name, x0, x1, yz):
    """Fronton: yz tekisligidagi ko'pburchakni x bo'yicha cho'zadi."""
    add(name, "devor", "devor", [(x0, y, z) for y, z in yz], [(x1, y, z) for y, z in yz])


# ---------- Nishab: stropila + obreshyotka + tunuka ----------
def slope(name, poly, plane, h=RH, total=None, bat_from=None, cover_from=None, xs=None):
    """bat_from / cover_from: kesmada qaysi x dan boshlab ko'rsatish (None = to'liq)."""
    A, B, C = plane
    g = math.hypot(A, B)
    gx, gy = A / g, B / g          # nishab bo'ylab tepaga
    cx, cy = -gy, gx               # karniz bo'ylab
    k = math.sqrt(1 + g * g)       # 1 / cos
    us = [p[0] * cx + p[1] * cy for p in poly]
    lo, hi = min(us), max(us)
    # Uy o'rtasiga nisbatan simmetrik qadam
    mid = (L / 2) * cx if abs(cx) > 0.5 else 0.0
    if xs is None:
        m = int((hi - mid - RB / 2) / STEP)
        us_r = [mid + i * STEP for i in range(-m, m + 1)]
    else:
        us_r = [x * cx for x in xs]
    for i, u in enumerate(sorted(us_r)):
        s = clip(clip(poly, cx, cy, u + RB / 2), -cx, -cy, -(u - RB / 2))
        if len(s) < 3 or area2(s) < 0.01:
            continue
        slab(f"Stropila_{name}_{i}", "stropila", "yogoch", s, plane, 0, h * k)
        vs = [p[0] * gx + p[1] * gy for p in s]
        ln = (max(vs) - min(vs)) * k
        stat["stropila"].append(ln)
        stat["yogoch"] += area2(s) * k * h
    stat["yuza"] += area2(poly) * k

    vs = [p[0] * gx + p[1] * gy for p in poly]
    v = min(vs)
    show = poly if bat_from is None else clip(poly, -1, 0, -bat_from)
    while v < max(vs) - 0.03:
        w = BAT_W / k
        full = clip(clip(poly, gx, gy, v + w), -gx, -gy, -v)
        if len(full) >= 3:
            stat["yogoch"] += area2(full) * k * BAT_T
        s = clip(clip(show, gx, gy, v + w), -gx, -gy, -v)
        if len(s) >= 3:
            slab(f"Obr_{name}_{v:.2f}", "obreshyotka", "taxta", s, plane, h * k, (h + BAT_T) * k)
        v += BAT_STEP / k
    cov = poly if cover_from is None else clip(poly, -1, 0, -cover_from)
    slab(f"Tunuka_{name}", "tunuka", "tunuka", cov, plane, (h + BAT_T) * k, (h + BAT_T + SHEET) * k)
    # Falslar: tunuka listlarining tik choklari
    for j in range(int((hi - lo) / 0.6) + 1):
        u = lo + 0.02 + j * 0.6
        s = clip(clip(cov, cx, cy, u + 0.015), -cx, -cy, -(u - 0.015))
        if len(s) >= 3 and area2(s) > 0.002:
            slab(f"Fals_{name}_{j}", "tunuka", "tunuka", s, plane,
                 (h + BAT_T) * k, (h + BAT_T + SHEET) * k + 0.03)


# ---------- Umumiy qismlar ----------
T = 0.3


def walls(hb=H):
    box("Devor_old", "devor", "devor", 0, L, -W / 2, -W / 2 + T, 0, H)
    box("Devor_orqa", "devor", "devor", 0, L, W / 2 - T, W / 2, 0, hb)
    box("Devor_chap", "devor", "devor", 0, T, -W / 2 + T, W / 2 - T, 0, H)
    box("Devor_ong", "devor", "devor", L - T, L, -W / 2 + T, W / 2 - T, 0, H)
    box("Devor_orta", "devor", "devor", T, L - T, -0.15, 0.15, 0, H)
    y = -W / 2
    box("Eshik", "devor", "eshik", 5.5, 6.5, y - 0.03, y - 0.001, 0, 2.1)
    for i, x in enumerate((1.8, 8.4)):
        box(f"Rom_{i}", "devor", "rom", x - 0.08, x + 1.88, y - 0.04, y - 0.001, 0.82, 2.28)
        box(f"Oyna_{i}", "devor", "oyna", x, x + 1.8, y - 0.05, y - 0.041, 0.9, 2.2)
    for i, yy in enumerate((-2.6, 1.0)):
        box(f"RomY_{i}", "devor", "rom", L + 0.001, L + 0.04, yy - 0.08, yy + 1.68, 0.82, 2.28)
        box(f"OynaY_{i}", "devor", "oyna", L + 0.041, L + 0.05, yy, yy + 1.6, 0.9, 2.2)


def mauerlat(x0=0.0, x1=L, back=True, zb=H):
    box("Mauerlat_old", "mauerlat", "yogoch", x0, x1, -W / 2 + E - 0.075, -W / 2 + E + 0.075, H, Z0)
    if back:
        box("Mauerlat_orqa", "mauerlat", "yogoch", x0, x1, W / 2 - E - 0.075, W / 2 - E + 0.075, zb, zb + 0.15)
    box("Lejen", "mauerlat", "yogoch", T, L - T, -0.075, 0.075, H, Z0)


def balka(x0, x1, step=1.2):
    n = round((x1 - x0) / step)
    for i in range(n + 1):
        x = x0 + i * (x1 - x0) / n
        box(f"Balka_{i}", "mauerlat", "yogoch", x - 0.05, x + 0.05, -W / 2 + 0.08, W / 2 - 0.08, Z0, Z0 + 0.15)


def post(x, y, z0, z1, s=0.12):
    box(f"Stoyka_{x:.1f}_{y:.1f}", "tayanch", "yogoch", x - s / 2, x + s / 2, y - s / 2, y + s / 2, z0, z1)


FRAMES = [L / 2 + k * STEP for k in (-8, -4, 0, 4, 8)]   # tayanch ramalar stropila o'qlarida
CUT_B, CUT_C = 4.6, 7.9    # old nishabda obreshyotka va tunuka boshlanadigan joy
GX = [L / 2 + i * STEP for i in range(-10, 11)]          # stropila o'qlari: 0 .. 12
GX[0], GX[-1] = 0.03, L - 0.03
GABLE_XS = [-OV + 0.03] + GX + [L + OV - 0.03]


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def bir():
    t = tan(12)
    C = Z0 + (W / 2 - E) * t
    pl = (0, t, C)
    zb = lambda y: t * y + C
    walls(hb=zb(W / 2 - E) - 0.15)
    mauerlat(zb=zb(W / 2 - E) - 0.15)
    for x0, x1, n in ((0, T, "chap"), (L - T, L, "ong")):
        end_wall(f"Fronton_{n}", x0, x1, [(-W / 2 + T, H), (W / 2 - T, H), (W / 2 - T, zb(W / 2 - T) - 0.01),
                                          (-W / 2 + T, zb(-W / 2 + T) - 0.01)])
    box("Progon", "tayanch", "yogoch", T, L - T, -0.075, 0.075, zb(0) - 0.2, zb(0))
    for x in FRAMES:
        post(x, 0, Z0, zb(0) - 0.2)
    slope("old", rect(-OV, L + OV, -W / 2 - OV, W / 2 + OV), pl, h=0.20,
          bat_from=CUT_B, cover_from=CUT_C, xs=GABLE_XS)
    return "12°", zb(W / 2) - H


def struts(z_of, reach=1.9):
    """Podkos: lejendan stropila o'rtasiga."""
    for x in FRAMES[1:-1]:
        for s in (-1, 1):
            y1 = s * reach
            beam(f"Podkos_{x:.1f}_{s}", "tayanch", (x, s * 0.06, Z0 + 0.15), (x, y1, z_of(y1) - 0.12), 0.05, 0.10)


def ikki():
    t = tan(30)
    C = Z0 + (W / 2 - E) * t
    walls()
    mauerlat()
    balka(0.9, L - 0.9)
    z = lambda y: C - t * abs(y)
    box("Progon", "tayanch", "yogoch", T, L - T, -0.075, 0.075, C - 0.24, C - 0.04)
    for x in FRAMES:
        post(x, 0, Z0, C - 0.24)
    struts(z)
    end_wall("Fronton_ong", L - T, L, [(-W / 2 + 0.35, H), (W / 2 - 0.35, H), (0, z(0) - 0.01)][:2]
             + [(W / 2 - 0.35, z(W / 2 - 0.35) - 0.01), (0, C - 0.01), (-W / 2 + 0.35, z(W / 2 - 0.35) - 0.01)])
    slope("old", rect(-OV, L + OV, -W / 2 - OV, 0), (0, t, C), bat_from=CUT_B, cover_from=CUT_C, xs=GABLE_XS)
    slope("orqa", rect(-OV, L + OV, 0, W / 2 + OV), (0, -t, C), xs=GABLE_XS)
    return "30°", C + (RH + BAT_T + SHEET) / math.cos(math.radians(30)) - H


def tort():
    t = tan(30)
    C = Z0 + (W / 2 - E) * t
    walls()
    mauerlat()
    for n, x in (("chap", E), ("ong", L - E)):
        for s, (y0, y1) in enumerate(((-W / 2 + 0.225, -0.075), (0.075, W / 2 - 0.225))):
            box(f"Mauerlat_{n}_{s}", "mauerlat", "yogoch", x - 0.075, x + 0.075, y0, y1, H, Z0)
    balka(0.9, L - 0.9)
    r0, r1 = W / 2, L - W / 2
    box("Progon", "tayanch", "yogoch", r0 - 0.06, r1 + 0.06, -0.075, 0.075, C - 0.24, C - 0.04)
    for x in (r0, L / 2, r1):
        post(x, 0, Z0, C - 0.24)
    # Diagonal (burchak) stropilalar va ularning ustunlari
    zc = Z0 - (OV + E) * t
    for n, x, xr, sx in (("chap", 0, r0, 1), ("ong", L, r1, -1)):
        for s in (-1, 1):
            c = (x - sx * OV, s * (W / 2 + OV))
            beam(f"Diagonal_{n}_{s}", "stropila", (*c, zc - 0.05), (xr, 0, C - 0.05), 0.10, 0.20 * 0.94)
            m = 0.9 + (L - 1.8) / 8          # ikkinchi balka ustida
            post(x + sx * m, s * (W / 2 - m), Z0 + 0.15, Z0 + (m - E) * t - 0.05)
    lo, hi, y = -OV, L + OV, W / 2 + OV
    slope("old", [(lo, -y), (hi, -y), (r1, 0), (r0, 0)], (0, t, C), bat_from=CUT_B, cover_from=CUT_C)
    slope("orqa", [(r0, 0), (r1, 0), (hi, y), (lo, y)], (0, -t, C))
    slope("chap", [(lo, -y), (r0, 0), (lo, y)], (t, 0, Z0 - E * t), bat_from=99, cover_from=99)
    slope("ong", [(hi, -y), (hi, y), (r1, 0)], (-t, 0, Z0 - E * t + L * t))
    return "30°", C + (RH + BAT_T + SHEET) / math.cos(math.radians(30)) - H


def mansard():
    g1, g2, k, ov = 65, 28, 1.6, 0.3
    t1, t2 = tan(g1), tan(g2)
    tot = RH + BAT_T + SHEET
    yk = W / 2 - k
    C1 = Z0 + (W / 2 - E) * t1                       # pastki tik nishab
    top = C1 - t1 * yk + tot / math.cos(math.radians(g1))
    C2 = top - tot / math.cos(math.radians(g2)) + t2 * yk
    zu = C2 - t2 * yk
    walls()
    mauerlat()
    balka(0.9, L - 0.9)
    box("Pol", "mauerlat", "taxta", T, L - T, -W / 2 + 0.75, W / 2 - 0.75, Z0 + 0.15, Z0 + 0.18)
    yp = yk - 0.12
    for s in (-1, 1):
        zp = C2 - t2 * yp
        box(f"Progon_{s}", "tayanch", "yogoch", T, L - T, s * yp - 0.06, s * yp + 0.06, zp - 0.20, zp - 0.03)
        for x in FRAMES:
            post(x, s * yp, Z0 + 0.18, zp - 0.20)
    zt = C2 - t2 * yp - 0.03
    for i, x in enumerate(GX[1:-1]):
        if i % 2:
            box(f"Zatyajka_{i}", "tayanch", "yogoch", x + 0.03, x + 0.08, -yk, yk, zt, zt + 0.15)
    e = W / 2 - 0.35
    d = 0.01
    end_wall("Fronton_ong", L - T, L, [(-e, H), (e, H), (e, C1 - t1 * e - d), (yk, C1 - t1 * yk - d),
                                       (yk, zu - d), (0, C2 - d), (-yk, zu - d), (-yk, C1 - t1 * yk - d),
                                       (-e, C1 - t1 * e - d)])
    box("RomM", "devor", "rom", L + 0.001, L + 0.04, -0.98, 0.98, H + 1.02, H + 2.48)
    box("OynaM", "devor", "oyna", L + 0.041, L + 0.05, -0.9, 0.9, H + 1.1, H + 2.4)
    X = (-OV, L + OV)
    y = W / 2 + ov
    slope("old1", rect(*X, -y, -yk), (0, t1, C1), bat_from=CUT_B, cover_from=CUT_C, xs=GABLE_XS)
    slope("old2", rect(*X, -yk, 0), (0, t2, C2), bat_from=CUT_B, cover_from=CUT_C, xs=GABLE_XS)
    slope("orqa1", rect(*X, yk, y), (0, -t1, C1), xs=GABLE_XS)
    slope("orqa2", rect(*X, 0, yk), (0, -t2, C2), xs=GABLE_XS)
    return "65° / 28°", C2 + tot / math.cos(math.radians(g2)) - H


deg, height = {"bir": bir, "ikki": ikki, "tort": tort, "mansard": mansard}[TUR]()
r = stat["stropila"]
print(f"HISOB|{TUR}|{deg}|{height:.2f}|{len(r)}|{min(r):.2f}|{max(r):.2f}|{sum(r):.0f}|"
      f"{stat['yuza']:.1f}|{stat['yuza'] * 1.1:.0f}|{stat['yogoch']:.1f}")
if HISOB:
    sys.exit()

# ---------- Sahna ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = {"yogoch": (0.60, 0.36, 0.15), "taxta": (0.78, 0.58, 0.33), "devor": (0.80, 0.74, 0.64),
       "tunuka": (0.30, 0.045, 0.035), "eshik": (0.16, 0.09, 0.05), "rom": (0.9, 0.9, 0.9),
       "oyna": (0.05, 0.10, 0.15), "yer": (0.30, 0.33, 0.24)}
mats = {}
for name, c in COL.items():
    m = mats[name] = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value = (*c, 1)
    s.inputs["Roughness"].default_value = {"tunuka": 0.35, "oyna": 0.1}.get(name, 0.75)
    s.inputs["Metallic"].default_value = 0.3 if name == "tunuka" else 0.0

START = {"devor": 1, "mauerlat": 5, "tayanch": 14, "stropila": 24, "obreshyotka": 42, "tunuka": 54}
SPAN = {"devor": 0, "mauerlat": 5, "tayanch": 6, "stropila": 14, "obreshyotka": 8, "tunuka": 0}
box("Yer", "devor", "yer", -400, 400, -400, 400, -0.1, 0)
count = {}
for p in parts:
    count[p[1]] = count.get(p[1], 0) + 1
seen = {}
for name, stage, mat, verts, faces in sorted(parts, key=lambda p: min(v[0] for v in p[3])):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    o = bpy.data.objects.new(name, me)
    me.materials.append(mats[mat])
    sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.select_set(False)
    if ANIM and stage != "devor":
        i = seen.get(stage, 0)
        seen[stage] = i + 1
        f = START[stage] + round(SPAN[stage] * i / max(count[stage] - 1, 1))
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f)
        o.location.z = 1.5
        o.keyframe_insert("location", index=2, frame=f)
        o.location.z = 0
        o.keyframe_insert("location", index=2, frame=f + 5)

tgt = bpy.data.objects.new("Nishon", None)
tgt.location = (L / 2 + 0.2, 0, 2.6 if TUR != "mansard" else 3.2)
sc.collection.objects.link(tgt)
cam_d = bpy.data.cameras.new("Kamera")
cam_d.lens = 42 if TUR != "mansard" else 39
cam = bpy.data.objects.new("Kamera", cam_d)
cam.location = (L / 2 + 9.5, -18.5, 11.5)
sc.collection.objects.link(cam)
c = cam.constraints.new("TRACK_TO")
c.target = tgt
sc.camera = cam
sun_d = bpy.data.lights.new("Quyosh", "SUN")
sun_d.energy, sun_d.angle = 3.2, 0.03
sun = bpy.data.objects.new("Quyosh", sun_d)
sun.rotation_euler = (math.radians(48), 0, math.radians(-28))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("Osmon")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.90, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.65

# Rasmga raqam qo'yish uchun qismlarning ekrandagi o'rni
NUQTA = {
    "bir": [("Mauerlat", 2.1, -3.85, Z0), ("Stropila", 1.2, -1.0, Z0 + 0.86), ("Progon", 2.7, -0.075, Z0 + 0.72),
            ("Stoyka", 3.6, -0.06, Z0 + 0.3)],
    "ikki": [("Mauerlat", 2.1, -3.85, Z0), ("Stropila", 1.2, -2.5, Z0 + 0.95), ("Progon", 2.7, -0.075, Z0 + 2.05),
             ("Stoyka", 3.6, -0.06, Z0 + 1.2), ("Podkos", 3.6, -1.1, Z0 + 0.62)],
    "tort": [("Mauerlat", 2.7, -3.85, Z0), ("Stropila", 3.6, -2.2, Z0 + 1.12), ("Progon", 4.3, -0.075, Z0 + 2.05),
             ("Stoyka", 4.0, -0.06, Z0 + 1.2), ("Diagonal", 1.6, 2.4, Z0 + 1.0), ("Narojnik", 1.2, -3.4, Z0 + 0.42)],
    "mansard": [("Mauerlat", 2.1, -3.85, Z0), ("Stropila", 1.2, -3.2, Z0 + 1.75), ("Progon", 2.7, -2.34, Z0 + 3.05),
                ("Stoyka", 3.6, -2.34, Z0 + 1.6), ("Zatyajka", 1.86, -0.6, Z0 + 3.3), ("Pol", 2.6, -1.0, Z0 + 0.18)],
}[TUR]
zo = Z0 + {"bir": 0.95, "ikki": 1.35, "tort": 1.35, "mansard": 2.0}[TUR]
yo = {"bir": -0.7, "ikki": -1.95, "tort": -1.95, "mansard": -3.05}[TUR]
NUQTA += [("Obreshyotka", 6.4, yo, zo), ("Tunuka", 9.4 if TUR != "tort" else 8.6, yo, zo)]

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.view_settings.view_transform = "Standard"
if ANIM:
    sc.cycles.samples = 8
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = 854, 480
    sc.frame_start, sc.frame_end = 1, 60
    sc.render.filepath = f"{OUT}/{TUR}_"
    bpy.ops.render.render(animation=True)
else:
    sc.cycles.samples = 40
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.filepath = f"{OUT}/{TUR}.png"
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    bpy.context.view_layer.update()
    for nom, x, y, z in NUQTA:
        u = world_to_camera_view(sc, cam, Vector((x, y, z)))
        print(f"NUQTA|{nom}|{u.x:.4f}|{1 - u.y:.4f}")
    bpy.ops.render.render(write_still=True)
