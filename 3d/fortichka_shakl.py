"""Fortichka shakllari: geometriya va o'lchamlar (Blender'siz ham ishlaydi).

Asosiy tom z = T*y, fortichkaning old devori y = 0 da turadi. O'lchamlar metrda.
Har tur: devor (old ko'rinish), yon (yon devor balandligi) va qoplama.
"""
import math

QIYALIK = 30
T = math.tan(math.radians(QIYALIK))
OV = 0.15                      # oldga chiqish


def _eave(p, q, ov):
    """p dan boshlanadigan chetni q-p yo'nalishida ov ga uzaytiradi."""
    k = ov / abs(q[0] - p[0])
    return (p[0] - (q[0] - p[0]) * k, p[1] - (q[1] - p[1]) * k)


def _sym(half):
    """Chap yarim profil (chetdan markazgacha) -> to'liq profil."""
    return half + [(-x, z) for x, z in half[::-1] if abs(x) > 1e-9]


def _ext(nom, izoh, half, yon, ov=OV):
    wall = _sym(half)
    prof = wall
    if ov and yon:
        prof = _sym([_eave(half[0], half[1], ov)] + half[1:])
    base = [] if yon == 0 else [(half[0][0], 0), (-half[0][0], 0)]
    return dict(nom=nom, izoh=izoh, tur="ext", prof=prof, devor=base + wall[::-1] if base else wall[::-1],
                yon=yon, w=-half[0][0])


def _plane(nom, izoh, w, h, grad):
    return dict(nom=nom, izoh=izoh, tur="bir", w=w, yon=h, t2=math.tan(math.radians(grad)),
                devor=[(-w, 0), (w, 0), (w, h), (-w, h)])


arc = [(-.55 * math.cos(a), .60 + .55 * math.sin(a)) for a in [i * math.pi / 24 for i in range(13)]]
eye = [(x, .325 * (1 + math.cos(math.pi * x / 1.5))) for x in [-1.5 + i * .125 for i in range(13)]]

TURLAR = {
    "ikki": _ext("Ikki nishabli", "eng ko'p uchraydi", [(-.6, .8), (0, 1.22)], .8),
    "tort": dict(nom="To'rt nishabli", izoh="valmali tomga mos", tur="tort", w=.6, yon=.8, t2=.7,
                 devor=[(-.6, 0), (.6, 0), (.6, .8), (-.6, .8)]),
    "bir": _plane("Bir nishabli", "keng oynaga qulay, arzon", .8, .9, 12),
    "tekis": _plane("Tekis", "zamonaviy uyga, falsli tunuka shart", .8, .9, 3),
    "uch": _ext("Uchburchak", "yon devorsiz, asosan shamollatish", [(-.95, 0), (0, .95)], 0),
    "arka": _ext("Arkali", "tepasi yarim doira", arc, .6, ov=0),
    "siniq": _ext("Siniq tomli", "mansard uslubida", [(-.7, .7), (-.47, 1.08), (0, 1.32)], .7, ov=.08),
    "kozcha": _ext("Ko'zcha", "silliq to'lqin, eng murakkabi", eye, 0),
    "oyna": dict(nom="Tom oynasi", izoh="tom tekisligida, devorsiz", tur="oyna", w=.39, yon=0, devor=None),
}


def olcham(k):
    """Balandlik, chuqurlik, tunuka yuzasi, yon devor yuzasi, endova uzunligi va kesish andozalari."""
    d = TURLAR[k]
    w, h = d["w"], d["yon"]
    yon = h * h / T                    # ikkita uchburchak yon devor
    if d["tur"] == "oyna":
        return dict(eni=.78, bal=0, chuq=1.18, tunuka=0, yon=0, endova=0, andoza=[])
    if d["tur"] == "ext":
        s, pts = 0.0, []
        P = d["prof"]
        for i, p in enumerate(P):
            if i:
                s += math.dist(P[i - 1], p)
            pts.append((s, OV + p[1] / T))
        end = sum(math.dist((a[0], a[1], a[1] / T), (b[0], b[1], b[1] / T)) for a, b in zip(P, P[1:]))
        poly = [(0, 0), (s, 0)] + pts[::-1]
        top = max(z for _, z in P)
        fold = [pts[i] for i in range(1, len(P) - 1)] if len(P) < 8 else []
        and_ = [("Qoplama", poly, fold)]
        tun = area(poly)
    elif d["tur"] == "bir":
        y1, k1 = h / (T - d["t2"]), math.hypot(1, d["t2"])
        a, b = 2 * (w + OV), (y1 + OV) * k1
        poly = [(0, 0), (a, 0), (a, b), (0, b)]
        side = 0.5 * h * y1 * 2
        yon, tun, end, top = side, a * b, a, T * y1
        and_ = [("Qoplama", poly, [])]
    else:
        t, m = d["t2"], w + OV
        k1, ze = math.hypot(1, t), h - OV * d["t2"]
        top = ze + t * m
        side = [(0, 0), (OV + ze / T, 0), (OV + top / T, m * k1), (m, m * k1)]
        front = [(0, 0), (2 * m, 0), (m, m * k1)]
        tun = 2 * area(side) + area(front)
        end = 2 * math.dist((m, ze / T, ze), (0, top / T, top))
        and_ = [("Yon, 2 dona", side, []), ("Old", front, [])]
    if h:
        y1 = h / (T - d["t2"]) if d["tur"] == "bir" else h / T
        # Yon devor: old qirrasi tik (h), pasti tom qiyaligi bo'ylab, tepasi qoplama ostida
        and_.append(("Yon devor, 2 dona", [(0, 0), (y1, T * y1), (0, h)], []))
    return dict(eni=2 * w, bal=top, chuq=top / T, tunuka=tun, yon=yon, endova=end, andoza=and_)


def area(p):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2


if __name__ == "__main__":
    for k in TURLAR:
        o = olcham(k)
        print(f"{k:7} eni {o['eni']:.2f} bal {o['bal']:.2f} chuq {o['chuq']:.2f} tunuka {o['tunuka']:.2f} "
              f"yon {o['yon']:.2f} endova {o['endova']:.2f}")
