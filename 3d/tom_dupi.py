"""Dupi tom (tik nishabli, tepasi karnizli, arkali): fasad va karkas.

  blender-python tom_dupi.py CHIQISH_PAPKA KORINISH [--tez | --nuqta]
KORINISH: arka | yaqin | lyukarna | karkas. O'lchamlar metrda, fotosuratlardan chamalab olingan.

Har bir tom bloki uy devori to'rtburchagidan chiqadi: d = devordan tashqariga masofa,
z = balandlik. Bitta (d, z) profil to'rt tomonga burchaklari bilan yuritiladi.
"""
import math
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

OUT, VIEW = sys.argv[1], sys.argv[2]
OV, FAS, RISE, INS = .60, .20, 1.90, 1.00     # svess, lob taxta, nishab balandligi, ichkariga qochishi
DT = OV - INS                                 # nishab tepasining d si
SL = math.hypot(RISE, INS)
ND, NZ = RISE / SL, INS / SL                  # nishab normali
CORN = [(.0, -.10), (.05, -.10), (.05, .05), (.11, .05), (.11, .12), (.13, .19), (.18, .24), (.23, .25), (.23, .34),
        (.30, .34), (.30, .45), (.05, .47)]   # tepa karniz profili
PAL = {"antratsit": (.040, .044, .050), "kok": (.022, .036, .062)}
lyu = VIEW == "lyukarna"
rc = PAL["kok" if lyu else "antratsit"]
COL = {"tom": rc, "planka": tuple(c * .85 for c in rc), "sofit": tuple(c * .7 for c in rc), "devor": (.60, .54, .46),
       "bezak": (.78, .73, .64), "sokol": (.09, .09, .095), "oyna": (.03, .045, .06), "rom": (.03, .03, .035),
       "oltin": (.62, .30, .06), "gisht": (.58, .38, .20), "beton": (.33, .32, .30), "maysa": (.09, .17, .035),
       "yol": (.36, .36, .36), "yogoch": (.60, .36, .15), "taxta": (.78, .58, .33), "plyonka": (.55, .62, .68),
       "faner": (.72, .50, .26), "yer": (.30, .33, .24)}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
mats = {}
for n, c in COL.items():
    m = mats[n] = bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = {"oyna": .06, "tom": .38, "planka": .35}.get(n, .7)
    if n in ("devor", "gisht", "maysa"):
        nt = m.node_tree
        tx = nt.nodes.new("ShaderNodeTexBrick" if n == "gisht" else "ShaderNodeTexNoise")
        co = nt.nodes.new("ShaderNodeTexCoord")
        if n == "gisht":
            tx.inputs["Color1"].default_value, tx.inputs["Color2"].default_value = (.62, .40, .20, 1), (.50, .28, .13, 1)
            tx.inputs["Mortar"].default_value = (.42, .38, .32, 1)
            tx.inputs["Scale"].default_value = 1
            tx.inputs["Brick Width"].default_value, tx.inputs["Row Height"].default_value = .26, .085
            tx.inputs["Mortar Size"].default_value = .008
            sp, cb, ad = (nt.nodes.new(t) for t in ("ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeMath"))
            nt.links.new(co.outputs["Object"], sp.inputs[0])
            nt.links.new(sp.outputs[0], ad.inputs[0])
            nt.links.new(sp.outputs[1], ad.inputs[1])
            nt.links.new(ad.outputs[0], cb.inputs[0])
            nt.links.new(sp.outputs[2], cb.inputs[1])
            nt.links.new(cb.outputs[0], tx.inputs["Vector"])
            nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        else:
            tx.inputs["Scale"].default_value = 1.6 if n == "devor" else 14
            tx.inputs["Detail"].default_value = 8
            rp = nt.nodes.new("ShaderNodeValToRGB")
            for e, k in zip(rp.color_ramp.elements, (.82, 1.12) if n == "devor" else (.55, 1.5)):
                e.color = (*[v * k for v in c], 1)
            nt.links.new(co.outputs["Object"], tx.inputs["Vector"])
            nt.links.new(tx.outputs[0], rp.inputs[0])
            nt.links.new(rp.outputs[0], b.inputs["Base Color"])


def mesh(mat, v, f):
    me = bpy.data.meshes.new(mat)
    me.from_pydata([tuple(p) for p in v], [], f)
    me.materials.append(mats[mat])
    o = bpy.data.objects.new(mat, me)
    sc.collection.objects.link(o)


def prism(mat, a, b):
    n = len(a)
    mesh(mat, list(a) + list(b), [tuple(range(n))[::-1], tuple(range(n, 2 * n))] +
         [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


class Side:
    """Blokning bir tomoni: (u, d, z) -> (x, y, z). miter=False bo'lsa uchlari to'g'ri kesilgan."""

    def __init__(s, k, x0, x1, y0, y1, miter=True):
        s.k, s.r, s.m = k, (x0, x1, y0, y1), miter
        s.a, s.b = (x0, x1) if k in "ob" else (y0, y1)

    def lim(s, d):
        return (s.a - d, s.b + d) if s.m else (s.a, s.b)

    def __call__(s, u, d, z):
        x0, x1, y0, y1 = s.r
        return {"o": (u, y0 - d, z), "b": (u, y1 + d, z), "l": (x0 - d, u, z), "r": (x1 + d, u, z)}[s.k]

    def strip(s, mat, prof, gaps=(), lo=None):
        for p, q in zip(prof, prof[1:]):
            (a0, b0), (a1, b1) = s.lim(p[0]), s.lim(q[0])
            if lo is not None:
                a0 = a1 = lo
            cuts = [(a0, a1)] + [(e, e) for g in sorted(gaps) for e in g] + [(b0, b1)]
            for (l0, l1), (r0, r1) in zip(cuts[::2], cuts[1::2]):
                mesh(mat, [s(l0, *p), s(r0, *p), s(r1, *q), s(l1, *q)], [(0, 1, 2, 3)])

    def box(s, mat, u0, u1, d0, d1, z0, z1):
        q = [(u0, d0), (u1, d0), (u1, d1), (u0, d1)]
        prism(mat, [s(u, d, z0) for u, d in q], [s(u, d, z1) for u, d in q])

    def plate(s, mat, pts, d0, d1):
        """(u, z) ko'pburchak, d bo'yicha qalinlik."""
        prism(mat, [s(u, d0, z) for u, z in pts], [s(u, d1, z) for u, z in pts])

    def bar(s, mat, u0, u1, dz):
        """(d, z) kesim, u bo'ylab cho'zilgan."""
        prism(mat, [s(u0, d, z) for d, z in dz], [s(u1, d, z) for d, z in dz])


def tile(s, zE, holes=(), lo=None):
    """Metallocherepitsa: to'lqin 20 sm, pog'ona 35 sm."""
    W, P = .20, .35
    a, b = s.lim(OV)
    a = lo if lo is not None else a
    n = int((b - a) / .02)
    us = [a + (b - a) * i / n for i in range(n + 1)]
    rows = int(SL / P) + 2
    V, F = [], []
    for r in range(rows * 2):
        k, hi = r // 2, r % 2
        for u in us:
            c = abs(math.sin(math.pi * u / W)) ** .75
            v = k * P - .045 * c
            v = min(max(v, 0), SL)
            h = .030 * c + (.024 if hi else 0) + .004
            d, z = OV - v * INS / SL, zE + v * RISE / SL
            l0, h0 = s.lim(d)
            V.append(s(min(max(u, l0 if lo is None else lo), h0), d + h * ND, z + h * NZ))
            V[-1] = (*V[-1], u, z)
    m = n + 1
    for r in range(rows * 2 - 1):
        for i in range(n):
            q = (r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i)
            u, z = (V[q[0]][3] + V[q[1]][3]) / 2, (V[q[0]][4] + V[q[2]][4]) / 2
            if any(math.hypot(u - uc, z - zc) < R for uc, zc, R in holes):
                continue
            F.append(q)
    mesh("tom", [p[:3] for p in V], F)


def on(d_n, v, zE):
    """Nishab ustida: v pastdan yuqoriga, d_n normal bo'yicha ko'tarish -> (d, z)."""
    return OV - v * INS / SL + d_n * ND, zE + v * RISE / SL + d_n * NZ


def arc(uc, zc, r, n=48, a0=0.0, a1=math.pi):
    return [(uc + r * math.cos(a0 + (a1 - a0) * i / n), zc + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def slope_d(z, zE):
    return OV - (z - zE) * INS / RISE


def ring(s, mat, uc, zc, r0, r1, d0, d1, leg=0.0):
    """Yarim halqa (oyoqlari bilan)."""
    A, B = arc(uc, zc, r0), arc(uc, zc, r1)
    if leg:
        A = [(uc + r0, zc - leg)] + A + [(uc - r0, zc - leg)]
        B = [(uc + r1, zc - leg)] + B + [(uc - r1, zc - leg)]
    for i in range(len(A) - 1):
        s.plate(mat, [A[i], A[i + 1], B[i + 1], B[i]], d0, d1)


def flange(s, uc, zc, r0, r1, zE, leg=0.0):
    A, B = arc(uc, zc, r0), arc(uc, zc, r1)
    if leg:
        A, B = [(uc + r0, zc - leg)] + A + [(uc - r0, zc - leg)], [(uc + r1, zc - leg)] + B + [(uc - r1, zc - leg)]
    f = lambda p, h: s(p[0], slope_d(p[1], zE) + h * ND, p[1] + h * NZ)
    for i in range(len(A) - 1):
        q = [A[i], A[i + 1], B[i + 1], B[i]]
        prism("planka", [f(p, .0) for p in q], [f(p, .066) for p in q])


def big_arch(s, uc, R, H):
    """Karnizni kesib o'tuvchi katta arka: qobiq, lob halqa, sofit va yarim doira oyna."""
    zE = zc = H + FAS
    D = OV + .06
    pts = arc(uc, zc, R)
    V, F = [], []
    for u, z in pts:
        V += [s(u, D, z), s(u, slope_d(z, zE) - .05, z)]
    F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(pts) - 1)]
    mesh("tom", V, F)
    for i in range(1, 16):                     # qobiq choklari
        a = math.pi * i / 16
        e = .012 / R
        q = [(uc + r * math.cos(t), zc + r * math.sin(t)) for r, t in ((R, a - e), (R + .03, a - e), (R + .03, a + e), (R, a + e))]
        s.plate("tom", q, D - .02, slope_d(q[1][1], zE) - .03)
    inn = arc(uc, zc, R - .07)                 # ichki sofit
    inn = [(uc + R - .07, H)] + inn + [(uc - R + .07, H)]
    mesh("sofit", [s(u, d, z) for u, z in inn for d in (D, -.02)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(inn) - 1)])
    ring(s, "planka", uc, zc, R - .09, R + .05, D - .02, D + .03, FAS)
    ring(s, "planka", uc, zc, R - .03, R + .075, D + .02, D + .05, FAS)
    for k in (-1, 1):
        s.box("planka", uc + k * R - .035, uc + k * R + .035, 0, D, H - .01, zc)
    flange(s, uc, zc, R - .01, R + .17, zE)
    s.plate("devor", [(uc + R - .05, H - .05)] + arc(uc, zc, R - .05) + [(uc - R + .05, H - .05)], -.06, .012)
    r = R - .17
    zb = zc - .12
    s.plate("rom", arc(uc, zb, r), 0, .035)
    s.plate("oyna", arc(uc, zb + .06, r - .10), .02, .045)
    for k in (-1, 1):
        x = uc + k * r * .36
        s.box("rom", x - .03, x + .03, .0, .065, zb, zb + math.sqrt(r * r - (r * .36) ** 2) - .02)


def lucarne(s, uc, H, w=.52, leg=.72, base=.28):
    """Nishab ustidagi kichik arkali fortichka (lyukarna)."""
    zE = H + FAS
    z0 = zE + base
    zc = z0 + leg
    dF = slope_d(z0, zE) + .10
    body = [(uc + w, z0 - .05)] + arc(uc, zc, w) + [(uc - w, z0 - .05)]
    prism("planka", [s(u, dF, z) for u, z in body], [s(u, slope_d(z, zE) - .05, z) for u, z in body])
    ring(s, "planka", uc, zc, w - .06, w + .13, dF - .3, dF + .12)          # soyabon
    ring(s, "planka", uc, zc, w - .0, w + .18, dF + .02, dF + .07)
    for i in range(24):                                                     # soyabon qobig'i
        q = [arc(uc, zc, r, 24)[j] for r, j in ((w, i), (w, i + 1), (w + .13, i + 1), (w + .13, i))]
        prism("planka", [s(u, dF - .01, z) for u, z in q], [s(u, slope_d(z, zE) - .05, z) for u, z in q])
    for k in (-1, 1):
        s.box("planka", uc + k * (w + .06) - .13, uc + k * (w + .06) + .13, dF - .35, dF + .13, zc - .10, zc + .01)
    ring(s, "oltin", uc, zc, w - .19, w - .03, dF, dF + .07, leg)
    ring(s, "oltin", uc, zc, w - .15, w - .08, dF, dF + .095, leg)
    s.box("oltin", uc - .05, uc + .05, dF, dF + .11, zc + w - .21, zc + w - .02)
    s.box("oltin", uc - w + .03, uc + w - .03, dF, dF + .10, z0 - .06, z0 + .02)
    r = w - .19
    s.plate("oyna", [(uc + r, z0)] + arc(uc, zc, r) + [(uc - r, z0)], dF - .02, dF + .012)
    s.box("rom", uc - .02, uc + .02, dF, dF + .03, z0, zc + r)
    s.box("rom", uc - r, uc + r, dF, dF + .03, zc - .02, zc + .02)
    flange(s, uc, zc, w - .01, w + .12, zE, leg + .10)


def sides(x0, x1, y0, y1):
    return {k: Side(k, x0, x1, y0, y1) for k in "obrl"}


def roof(S, H, arches={}, lucs={}, low=True, light=()):
    """Dupi tom bloki: sofit, lob, jelob, cherepitsa, burchak planka, tepa karniz va past nishabli usti."""
    zE, zT = H + FAS, H + FAS + RISE
    half = min(S["o"].b - S["o"].a, S["r"].b - S["r"].a) / 2
    g = [(OV + .075 + .075 * math.cos(t), H + .155 + .075 * math.sin(t)) for t in [math.pi * (1 + i / 8) for i in range(9)]]
    for k, s in S.items():
        A = arches.get(k, [])
        gaps = [(u - R, u + R) for u, R in A]
        s.strip("sofit", [(-.02, H), (OV, H)], gaps)
        s.strip("planka", [(OV, H), (OV, zE), (OV - .03, zE + .01)], gaps)
        s.strip("planka", g + [(g[-1][0] + .012, g[-1][1] + .012), (g[-1][0] + .012, g[-1][1] - .01)], gaps)
        if k != "b":
            tile(s, zE, [(u, zE, R + .02) for u, R in A])
        else:
            s.strip("tom", [(OV, zE), (DT, zT)])
        for e in (0, 1):                       # burchak planka
            q = []
            for v, w in ((0, .17), (SL, .17), (SL, 0), (0, 0)):
                d, z = on(.068, v, zE)
                L = s.lim(d)
                q.append(s(L[1] - w if e else L[0] + w, d, z))
            mesh("planka", q, [(0, 1, 2, 3)])
        s.strip("planka", [(DT + a, zT + b) for a, b in CORN])
        if low:
            s.strip("tom", [(DT + .05, zT + .47), (-half, zT + .47 + (half + DT + .05) * math.tan(math.radians(8)))])
        for u, R in A:
            big_arch(s, u, R, H)
        for u in lucs.get(k, []):
            lucarne(s, u, H)


def mold(S, z, h, out, mat="bezak"):
    p = [(0, 0), (.25, 0), (.25, .18), (.45, .30), (.45, .48), (.75, .70), (1, .74), (1, 1), (0, 1)]
    for s in S.values():
        s.strip(mat, [(a * out, z + b * h) for a, b in p])


def box(mat, x0, x1, y0, y1, z0, z1):
    q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    prism(mat, [(x, y, z0) for x, y in q], [(x, y, z1) for x, y in q])


def window(s, uc, w, z0, z1, trim=True, cols=3):
    if trim:
        t = .17
        for a, b, c, d in ((uc - w / 2 - t, uc - w / 2, z0, z1 + t), (uc + w / 2, uc + w / 2 + t, z0, z1 + t), (uc - w / 2, uc + w / 2, z1, z1 + t)):
            s.box("bezak", a, b, 0, .06, c, d)
        s.box("bezak", uc - w / 2 - t - .08, uc + w / 2 + t + .08, 0, .13, z1 + t, z1 + t + .10)
        s.box("bezak", uc - .09, uc + .09, 0, .11, z1 - .02, z1 + t + .06)
    s.box("rom", uc - w / 2, uc + w / 2, 0, .025, z0, z1)
    c = (w - .06 * (cols + 1)) / cols
    zt = z1 - (z1 - z0) * .24
    for i in range(cols):
        a = uc - w / 2 + .06 + i * (c + .06)
        s.box("oyna", a, a + c, .015, .032, z0 + .06, zt - .03)
        s.box("oyna", a, a + c, .015, .032, zt + .03, z1 - .06)


def column(x, y, z0, z1, a=.21):
    box("sokol", x - a - .10, x + a + .10, y - a - .10, y + a + .10, 0, z0)
    box("bezak", x - a - .06, x + a + .06, y - a - .06, y + a + .06, z0, z0 + .12)
    box("bezak", x - a, x + a, y - a, y + a, z0 + .12, z1 - .28)
    for i in range(5):
        t = -a + .07 + i * (2 * a - .14) / 4
        for p in ((x + t - .017, x + t + .017, y - a - .012, y - a), (x + t - .017, x + t + .017, y + a, y + a + .012),
                  (x - a - .012, x - a, y + t - .017, y + t + .017), (x + a, x + a + .012, y + t - .017, y + t + .017)):
            box("devor", *p, z0 + .35, z1 - .45)
    for i, e in enumerate((.03, .07, .12)):
        box("bezak", x - a - e, x + a + e, y - a - e, y + a + e, z1 - .28 + i * .09, z1 - .28 + (i + 1) * .095)


PT = {}
if VIEW in ("arka", "yaqin"):
    H, HP = 4.2, 4.85
    M, P = (-9, 9, 0, 9), (-2.7, 2.7, -2.0, 6.0)
    S, Q = sides(*M), sides(*P)
    box("devor", *M, 0, H + .3)
    box("devor", -2.7, 2.7, -2.0, 6, 3.35, HP + .3)
    box("bezak", -2.72, 2.72, -2.02, -.0, 3.3, 3.36)
    for s in S.values():
        s.strip("sokol", [(.05, 0), (.05, .55), (0, .56)])
    mold(S, H - .42, .42, .16)
    mold(S, H - 1.0, .24, .10)
    mold(Q, HP - .42, .42, .16)
    mold(Q, 3.36, .34, .12)
    roof(S, H, {"o": [(-6.0, 1.45), (6.0, 1.45)], "l": [(4.5, 1.45)]})
    roof(Q, HP, {"o": [(0, 1.60)]})
    for u in (-6.0, 6.0):
        window(S["o"], u, 2.0, .62, 2.9)
    window(S["l"], 4.5, 1.6, .9, 2.9, cols=2)
    window(S["o"], 0, 1.7, .5, 3.0, cols=2)
    for u in (-1.75, 1.75):
        window(S["o"], u, .7, .5, 3.0, cols=1)
    for x in (-2.35, 2.35):
        column(x, -1.68, .5, 3.32)
    box("devor", -2.9, 2.9, -2.1, 0, 0, .5)
    for i in range(3):
        box("bezak", -2.0, 2.0, -2.1 - .34 * (3 - i), -2.0, i * .125, .125 * (i + 1))
    for x in (-8.75, 8.75):
        S["o"].box("bezak", x - .2, x + .2, 0, .07, .56, H - 1.0)
    for x in (-3.15, 3.15):                      # suv trubasi
        S["o"].box("planka", x - .05, x + .05, .17, .27, .3, H + .1)
    box("maysa", -60, 60, -60, 60, -.2, -.02)
    box("yol", -9.8, 9.8, -1.1, 0, -.1, 0)
    box("yol", -2.6, 2.6, -40, -1, -.1, .0)
    box("bezak", -40, -9.3, 5.0, 5.3, 0, 2.6)
    box("bezak", 9.3, 40, 5.0, 5.3, 0, 2.6)
    box("sokol", -40, -9.3, 4.96, 5.34, 0, .5)
    box("sokol", 9.3, 40, 4.96, 5.34, 0, .5)
    CAM = ((-10.0, -13.5, 1.7), (-.3, 0, 3.6), 28) if VIEW == "arka" else ((-8.6, -7.6, 3.4), (-4.9, 0, 5.05), 34)
    s = S["o"]
    if VIEW == "arka":
        PT = {}
    else:
        zE, zc, R, q = H + FAS, H + FAS, 1.45, Q["o"]
        zQ = HP + FAS
        c = lambda t, r: (-6.0 + r * math.cos(math.radians(t)), zc + r * math.sin(math.radians(t)))
        u, z = c(80, R - .02)
        a5 = math.radians(158)
        u2, z2 = 1.70 * math.cos(a5), zQ + 1.70 * math.sin(a5)
        u3, z3 = c(20, R - .05)
        d, z4 = on(.07, 1.25, zQ)
        PT = {1: s(-6.6, DT + .3, zE + RISE + .4), 2: s(-3.75, *on(.04, 1.2, zE)), 3: q(q.lim(d)[0] + .06, d, z4),
              4: s(u, OV + .1, z), 5: q(u2, slope_d(z2, zQ) + .06, z2), 6: s(u3, .32, z3),
              7: s(-6.35, .05, zc + .55), 8: s(-7.75, OV + .15, H + .14), 9: q(-2.2, .4, HP)}
elif lyu:
    H = 6.7
    M, P = (-7.5, 7.5, 0, 10), (-7.9, -1.5, -1.6, 6)
    S, Q = sides(*M), sides(*P)
    for r in (M, P):
        box("gisht", *r, 0, H + .3)
    for x, y in ((-7.9, -1.6), (-1.5, -1.6), (7.5, 0), (2.6, 0), (-7.5, 10), (-7.5, 4)):
        box("beton", x - .2, x + .2, y - .015, y + .4, 0, H - .5)
        box("beton", x - .215, x + .215, y, y + .4, 0, H - .5)
    for z in (0, 3.2):
        for T_ in (S, Q):
            for s in T_.values():
                s.strip("beton", [(0, z), (.02, z), (.02, z + .38), (0, z + .38)])
    for T_ in (S, Q):
        mold(T_, H - .62, .62, .34)
        for k, s in T_.items():
            if k in "ol":
                n = int((s.b - s.a) / .22)
                for i in range(n):
                    u = s.a + (i + .5) * (s.b - s.a) / n
                    s.box("bezak", u - .055, u + .055, .0, .17, H - .50, H - .36)
        roof(T_, H, {}, {"o": [-4.5] if T_ is Q else [1.2, 5.0], "l": [1.6] if T_ is Q else []})
    for T_, us in ((S, (.6, 5.0)), (Q, (-6.0, -3.1))):
        for u in us:
            for z in (.95, 4.15):
                window(T_["o"], u, 1.5, z, z + 1.65, False, 2)
    for u in (.6, 3.6):
        for z in (.95, 4.15):
            window(Q["l"], u, 1.3, z, z + 1.65, False, 2)
    box("maysa", -60, 60, -60, 60, -.2, -.02)
    box("yol", -60, 60, -14, -1.6, -.1, 0)
    CAM = ((-13.5, -15.5, 2.2), (-.9, 0, 5.1), 28)
else:
    # Karkas: to'g'ri bo'lak, chap tomoni kesilgan
    H, L, X1, X2 = 1.1, 11.4, 4.7, 6.1
    zE, zT = H + FAS, H + FAS + RISE
    s = Side("o", 0, L, 0, 5, False)
    U1, U2, R = 2.35, 8.9, 1.30
    s.box("gisht", 0, L, -.38, 0, 0, H - .15)
    s.box("yogoch", 0, L, -.27, -.12, H - .15, H)              # mauerlat
    a = math.degrees(math.atan2(RISE, INS))
    tk = .15
    inA = lambda x, uc: abs(x - uc) < R + .02
    xs = [.05 + i * .60 for i in range(19)]
    dU = DT - .08
    for x in xs:
        b = (x - .025, x + .025)
        if not inA(x, U1) and not inA(x, U2):
            s.bar("yogoch", *b, [(OV - .03, H + .01), (-3.2, H + .01), (-3.2, H + .20), (OV - .03, H + .20)])
            lo = 0
        else:
            uc = U1 if inA(x, U1) else U2
            s.bar("yogoch", *b, [(-.14, H + .01), (-3.2, H + .01), (-3.2, H + .20), (-.14, H + .20)])
            lo = math.sqrt(max((R + .02) ** 2 - (x - uc) ** 2, 0))
        # tik stropila, arka ustida kalta
        v0 = lo * SL / RISE
        p = [on(-.055, v0, zE), on(-.055, SL, zE), on(-.055 - tk, SL, zE), on(-.055 - tk, v0, zE)]
        s.bar("yogoch", *b, p)
        # ustun, ustki balka va karniz kronshteyni
        s.bar("yogoch", x + .025, x + .075, [(dU - .28, H + .20), (dU - .16, H + .20), (dU - .16, zT - .02), (dU - .28, zT - .02)])
        t8 = math.tan(math.radians(8))
        f = lambda d: zT + .30 + (DT - d) * t8
        s.bar("yogoch", x - .075, x - .025, [(DT + .12, zT + .12), (DT + .22, zT + .26), (DT + .22, f(DT + .2)), (-3.2, f(-3.2)), (-3.2, f(-3.2) - .15), (DT - .05, f(DT) - .15), (DT - .05, zT + .12)])
    s.box("yogoch", 0, L, dU - .29, dU - .14, zT - .02, zT + .13)   # progon
    s.box("yogoch", 0, L, -3.3, -3.15, f(-3.2) - .30, f(-3.2) - .15)
    for x in (.05, 3.65, 7.25, 10.85):
        s.box("yogoch", x - .06, x + .06, -3.28, -3.17, H + .2, f(-3.2) - .30)
    for uc in (U1,):                                           # arka qovurg'alari
        for d in (OV - .02, .16):
            rr = R - .02
            A, B = arc(uc, zE, rr - .14, 24), arc(uc, zE, rr, 24)
            for i in range(24):
                s.plate("faner", [A[i], A[i + 1], B[i + 1], B[i]], d - .04, d)
            for k in (-1, 1):
                s.box("yogoch", uc + k * (rr - .07) - .05, uc + k * (rr - .07) + .05, d - .06, d, H, zE + .02)
        for i in range(1, 14):
            t = math.pi * i / 14
            u, z = uc + (R - .01) * math.cos(t), zE + (R - .01) * math.sin(t)
            s.bar("taxta", u - .025, u + .025, [(OV - .02, z - .02), (slope_d(z, zE) - .12, z - .02), (slope_d(z, zE) - .12, z + .02), (OV - .02, z + .02)])
        for k in (-1, 1):
            s.box("yogoch", uc + k * R - .06, uc + k * R + .06, -.14, OV - .03, H + .01, H + .20)
    v = .0                                                     # obreshyotka va plyonka
    s.bar("plyonka", X1, X2, [on(-.052, 0, zE), on(-.052, SL, zE), on(-.046, SL, zE), on(-.046, 0, zE)])
    while v < SL - .05:
        z = zE + (v + .05) * RISE / SL
        h = z - zE
        w = math.sqrt(max((R + .02) ** 2 - h * h, 0))
        for p, q in ((X1 - .55, L),):
            segs = [(p, U2 - w), (U2 + w, q)] if w else [(p, q)]
            for g0, g1 in segs:
                s.bar("taxta", g0, g1, [on(-.045, v, zE), on(-.045, v + .1, zE), on(-.02, v + .1, zE), on(-.02, v, zE)])
        v += .35
    g = [(OV + .075 + .075 * math.cos(t), H + .155 + .075 * math.sin(t)) for t in [math.pi * (1 + i / 8) for i in range(9)]]
    gap = [(U2 - R, U2 + R)]
    s.strip("sofit", [(-.02, H), (OV, H)], gap, X2)
    s.strip("planka", [(OV, H), (OV, zE)], gap, X2)
    s.strip("planka", g, gap, X2)
    tile(s, zE, [(U2, zE, R + .02)], X2)
    s.strip("planka", [(DT + p, zT + q) for p, q in CORN], (), X2)
    s.bar("tom", X2, L, [(DT + .05, zT + .47), (-3.3, zT + .47 + 2.95 * t8), (-3.3, zT + .45 + 2.95 * t8), (DT + .05, zT + .45)])
    s.bar("taxta", X1, X2, [(DT + .05, zT + .44), (-3.3, zT + .44 + 2.95 * t8), (-3.3, zT + .42 + 2.95 * t8), (DT + .05, zT + .42)])
    big_arch(s, U2, R, H)
    box("yer", -300, 300, -300, 300, -.1, 0)
    CAM = ((-2.6, -9.6, 4.7), (4.75, .2, 1.95), 33)
    PT = {1: s(2.35, -.12, H - .07), 2: s(.65, OV - .05, H + .10), 3: s(4.25, *on(0, 1.2, zE)), 4: s(.10, dU - .2, H + .75), 5: s(1.0, dU - .14, zT + .05),
          6: s(1.80, DT + .2, zT + .24), 7: s(U1 - .92, OV, zE + .92), 8: s(5.2, *on(-.02, 1.1, zE)), 9: s(6.9, *on(.05, 1.0, zE)),
          10: s(9.0, DT + .30, zT + .38), 11: s(U2, OV + .1, zE + R), 12: s(10.75, OV + .15, H + .1), 13: s(7.0, .25, H), 14: s(4.2, -1.9, f(-1.9))}

pos, tg, lens = CAM
t = bpy.data.objects.new("Nishon", None)
t.location = tg
sc.collection.objects.link(t)
cd = bpy.data.cameras.new("Kamera")
cd.lens = lens
cam = bpy.data.objects.new("Kamera", cd)
cam.location = pos
sc.collection.objects.link(cam)
cam.constraints.new("TRACK_TO").target = t
sc.camera = cam
sd = bpy.data.lights.new("Quyosh", "SUN")
sd.energy, sd.angle, sd.color = 3.6, .01, (1, .95, .87)
so = bpy.data.objects.new("Quyosh", sd)
so.rotation_euler = (math.radians(50), 0, math.radians(-38 if VIEW != "karkas" else -30))
sc.collection.objects.link(so)
w = sc.world = bpy.data.worlds.new("Osmon")
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
bg.inputs[1].default_value = .8
co, sp, rp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.62, .78, .95, 1), (.13, .30, .72, 1)
rp.color_ramp.elements[1].position = .6
nt.links.new(co.outputs["Generated"], sp.inputs[0])
nt.links.new(sp.outputs[2], rp.inputs[0])
nt.links.new(rp.outputs[0], bg.inputs[0])
fast = "--tez" in sys.argv
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 12 if fast else 48, True, 4
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = .1
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.resolution_percentage = 50 if fast else 100
sc.render.filepath = f"{OUT}/{VIEW}.png"
bpy.context.view_layer.update()
for i, p in PT.items():
    u = world_to_camera_view(sc, cam, Vector(p))
    print(f"NUQTA|{i}|{u.x:.4f}|{1 - u.y:.4f}")
if "--nuqta" not in sys.argv:
    bpy.ops.render.render(write_still=True)
