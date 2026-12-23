"""To'rt tom uchun varaqlar: python3 yorliq_tur.py PAPKA [TUR ...]
PAPKA da tom_varaq.py ning TUR_tashqi / TUR_karkas rasmlari va .log fayllari turadi.
Har tomga uch varaq: TUR_1_qismlar, TUR_2_karkas, TUR_3_olcham (png)."""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1]
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
font = lambda s, b=False: ImageFont.truetype(F + ("-Bold" if b else "") + ".ttf", round(s))
INK, GRAY, RED, TEAL, WOOD, DARK = "#1c2430", "#4a5563", "#b3261e", "#0b7285", "#e2bd86", "#b07a3e"
NOM = {"tort": "To'rt nishabli tom", "ikki": "Ikki nishabli tom", "bir": "Bir nishabli tom", "mansard": "Mansard tom"}
METAL = "metallocherepitsa"
TASHQI = {
    "bir": [("Yuqori planka", "baland chetni yopadi"), ("Nishab", "profnastil, 12°"), ("Torets planka", "yon chetni shamoldan yopadi"), ("Yon devor", "orqaga qarab balandlashadi"),
            ("Jelob", "faqat past tomonda"), ("Lob taxta", "stropila uchini yopadi"), ("Suv quvuri", "jelobdan pastga")],
    "ikki": [("Konyok planka", "ikki nishab tepasini yopadi"), ("Nishab", METAL + ", 30°"), ("Torets planka", "chetni shamoldan yopadi"), ("Fronton", "uchburchak yon devor"),
             ("Qor to'sqich", "qor birdan tushmaydi"), ("Jelob", "ikki uzun tomonda"), ("Lob taxta", "stropila uchini yopadi"), ("Svess sofiti", "tagi yopilgan, 50 sm"), ("Suv quvuri", "jelobdan pastga")],
    "tort": [("Konyok planka", "uzunligi 4 m"), ("Qirra planka", "4 ta burchakni yopadi"), ("Tutashuv joyi", "konyok va 2 qirra uchrashadi"), ("Trapetsiya nishab", "2 ta, uzun tomonda, 30°"),
             ("Uchburchak nishab", "2 ta, qisqa tomonda, 30°"), ("Qor to'sqich", "qor birdan tushmaydi"), ("Jelob", "to'rt tomonda aylanadi"), ("Suv quvuri", "burchakka yaqin")],
    "mansard": [("Konyok planka", "tepa qirrani yopadi"), ("Ustki nishab", METAL + ", 28°"), ("Sinish plankasi", "ikki nishab orasi"), ("Pastki tik nishab", METAL + ", 65°"),
                ("Torets planka", "chetni shamoldan yopadi"), ("Fronton oynasi", "ichkariga yorug'lik beradi"), ("Jelob", "ikki uzun tomonda"), ("Svess sofiti", "tagi yopilgan"), ("Suv quvuri", "jelobdan pastga")]}
KARKAS = {"Mauerlat": "devor ustidagi to'sin", "Stropila": "60 sm qadam", "Progon": "stropilani ushlaydigan to'sin", "Ustun": "progonni ko'taradi", "Balka": "shift to'sini",
          "Podkos": "qiya tirgak", "Diagonal": "burchak stropilasi", "Narojnik": "kalta stropila", "Pol": "mansard xona poli", "Zatyajka": "ikki tomonni bog'laydi",
          "Ustki": "ustki stropila|28° qiya", "Obreshyotka": "35 sm qadam, to'lqin bo'yicha", "Qoplama": METAL.capitalize() + "|pastdan tepaga yotqiziladi",
          "Sinish": "Sinish plankasi|ikki nishab orasi", "Konyok": "Konyok planka|tepani yopadi", "Jelob": "yomg'ir suvini yig'adi", "Qirra": "Qirra planka|burchakni yopadi",
          "Yon planka": "Torets planka|chetni shamoldan yopadi", "Yuqori planka": "baland chetni yopadi"}


def dot(d, x, y, n, r=21):
    d.ellipse((x - r, y - r, x + r, y + r), fill=INK, outline="white", width=3)
    d.text((x, y), str(n), font=font(r * 1.05, True), fill="white", anchor="mm")


def raqamli(tur, view, title, items, out):
    im = Image.open(f"{D}/{tur}_{view}.png").convert("RGB").resize((1580, 990))
    w, h = im.size
    rows = -(-len(items) // 3)
    o = Image.new("RGB", (w, 90 + h + 40 + rows * 78), "white")
    o.paste(im, (0, 90))
    d = ImageDraw.Draw(o)
    d.text((34, 20), title, font=font(42, True), fill=INK)
    pts = [x.strip().split("|") for x in open(f"{D}/{tur}_{view}.log") if x.startswith("NUQTA")]
    assert len(pts) == len(items) and all(p[5] == "ok" for p in pts), (tur, view, len(pts), len(items), [p for p in pts if p[5] != "ok"])
    for p in pts:
        dot(d, float(p[2]) * w, 90 + float(p[3]) * h, int(p[1]))
    for i, (t, s) in enumerate(items):
        x, y = 34 + (i // rows) * 525, 90 + h + 28 + (i % rows) * 78
        dot(d, x + 20, y + 26, i + 1, 19)
        d.text((x + 54, y), t, font=font(23, True), fill=INK)
        d.text((x + 54, y + 31), s, font=font(19), fill=GRAY)
    o.save(f"{D}/{out}.png")


# ---------- O'lchamli varaq. z = 0 devor tepasi, y = 0 uy o'rtasi (metr) ----------
Z = 2
W2, E, Z0, OV, BT = 4.0, .15, .15, .5, .025
T = lambda g: math.tan(math.radians(g))


class Tom:
    def __init__(s, tur):
        s.tur, s.h, s.ov = tur, .20 if tur == "bir" else .15, .3 if tur == "mansard" else .5
        tot = s.h + BT + .012
        if tur == "bir":
            t = T(12)
            c = Z0 + (W2 - E) * t
            s.nish = [(-W2 - OV, W2 + OV, lambda y: t * y + c, 12)]
            s.top = t * (W2 + OV) + c
        elif tur == "mansard":
            s.yk = W2 - 1.6
            c1 = Z0 + (W2 - E) * T(65)
            top = c1 - T(65) * s.yk + tot / math.cos(math.radians(65))
            c2 = top - tot / math.cos(math.radians(28)) + T(28) * s.yk
            a, b = lambda y: c1 - T(65) * abs(y), lambda y: c2 - T(28) * abs(y)
            s.nish = [(-W2 - .3, -s.yk, a, 65), (-s.yk, 0, b, 28), (W2 + .3, s.yk, a, 65), (s.yk, 0, b, 28)]
            s.zk, s.top, s.zt = top, c2, c2 - T(28) * (s.yk - .12) - .03
        else:
            c = Z0 + (W2 - E) * T(30)
            f = lambda y: c - T(30) * abs(y)
            s.nish = [(-W2 - OV, 0, f, 30), (W2 + OV, 0, f, 30)]
            s.top = c
        s.usti = s.top + tot / math.cos(math.radians(s.nish[-1][3]))


def chiz_kesim(d, P, k, s, tugun=False):
    """P: (y, z) -> piksel, k: 1 m necha piksel."""
    fill = lambda pts, c: d.polygon([P(*p) for p in pts], fill=c)
    ln = lambda pts, c, w: d.line([P(*p) for p in pts], fill=c, width=max(2, round(w)), joint="curve")
    rec = lambda y0, y1, z0, z1, c: fill([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], c)
    past, bir_ = -1.0, s.tur == "bir"
    f0 = s.nish[0][2]
    zb = f0(W2 - E) - .15 if bir_ else 0
    rec(-W2, -W2 + .3, past, 0, "#d9b98a"), rec(W2 - .3, W2, past, zb, "#d9b98a"), rec(-.15, .15, past, 0, "#d9b98a")
    if not bir_:
        rec(-W2 + .08, W2 - .08, .15, .30, WOOD)
    if s.tur == "mansard":
        rec(-W2 + .75, W2 - .75, .30, .33, "#c79a58")
        for g in (-1, 1):
            yp = s.yk - .12
            zp = s.nish[1][2](yp)
            rec(g * yp - .06, g * yp + .06, .33, zp - .2, WOOD), rec(g * yp - .06, g * yp + .06, zp - .2, zp - .03, DARK)
        rec(-s.yk, s.yk, s.zt, s.zt + .15, WOOD)
    elif bir_:
        rec(-.06, .06, .15, f0(0) - .2, WOOD), rec(-.075, .075, f0(0) - .2, f0(0), DARK)
    else:
        for g in (-1, 1):
            a, b = (g * .06, .30), (g * 1.9, f0(1.9) - .06)
            n = math.dist(a, b)
            u = (-(b[1] - a[1]) / n * .05, (b[0] - a[0]) / n * .05)
            fill([(a[0] + u[0], a[1] + u[1]), (b[0] + u[0], b[1] + u[1]), (b[0] - u[0], b[1] - u[1]), (a[0] - u[0], a[1] - u[1])], WOOD)
        rec(-.06, .06, .15, s.top - .24, WOOD), rec(-.075, .075, s.top - .24, s.top - .04, DARK)
    for y0, z0, z1 in ((-W2 + E, 0, .15), (W2 - E, zb, zb + .15), (0, 0, .15)):
        rec(y0 - .075, y0 + .075, z0, z1, DARK)
    for a, b, f, g in s.nish:
        q = 1 / math.cos(math.radians(g))
        lay = lambda z0, z1, c, y0=a, y1=b: fill([(y0, f(y0) + z0 * q), (y1, f(y1) + z0 * q), (y1, f(y1) + z1 * q), (y0, f(y0) + z1 * q)], c)
        lay(0, s.h, WOOD)
        st, L = .30 if bir_ else .35, abs(b - a) * q
        i = 0
        while i * st < L - .02:                    # obreshyotka va qoplama to'lqini
            g0, g1 = a + (b - a) * i * st / L, a + (b - a) * min(1, (i * st + .1) / L)
            lay(s.h, s.h + BT, "#8a5a28", g0, g1)
            i += 1
        if bir_:
            cov = [(a, f(a) + (s.h + BT + .012) * q), (b, f(b) + (s.h + BT + .012) * q)]
        else:
            cov, i = [], 0
            while i * .35 < L - 1e-6:
                g0, g1 = a + (b - a) * i * .35 / L, a + (b - a) * min(1, (i + 1) * .35 / L)
                cov += [(g0, f(g0) + (s.h + BT + .004) * q), (g0, f(g0) + (s.h + BT + .026) * q), (g1, f(g1) + (s.h + BT + .008) * q)]
                i += 1
        ln(cov, TEAL, .014 * k if tugun else 7)
    for a, _, f, g in s.nish:                      # lob, jelob, sofit
        if abs(a) < W2 or (bir_ and a > 0):
            continue
        o = -1 if a < 0 else 1
        q = 1 / math.cos(math.radians(g))
        ze, zt = f(a), f(a) + s.h * q
        w = .012 * k if tugun else 6
        rec(a, a + o * .025, ze - .02, zt + BT * q - .01, "#39424d")
        ln([(a, ze - .01), (o * W2, ze - .01)], TEAL, w)
        ln([(a + o * (.1 - .075 * math.cos(math.pi * i / 16)), zt - .01 - .075 * math.sin(math.pi * i / 16)) for i in range(17)], TEAL, w)
    if bir_:
        a, f = W2 + OV, f0
        rec(a, a + .025, f(a) - .02, f(a) + .30, "#39424d")
        ln([(a, f(a) - .01), (W2, f(a) - .01)], TEAL, .012 * k if tugun else 6)
    else:
        ln([(-.16, s.usti - .16 * T(s.nish[-1][3]) + .03), (0, s.usti + .035), (.16, s.usti - .16 * T(s.nish[-1][3]) + .03)], "#39424d", 10)


def olcham(tur, hisob):
    s = Tom(tur)
    im = Image.new("RGB", (1600 * Z, 1120 * Z), "white")
    d = ImageDraw.Draw(im)
    txt = lambda x, y, t, z=20, b=False, c=INK, a="la", dr=d: dr.text((x * Z, y * Z), t, font=font(z * Z, b), fill=c, anchor=a)

    def dim(p, q, t, off=(0, 0), col=RED):
        ox, oy = off[0] * Z, off[1] * Z
        for x, y in (p, q):
            d.line([(x, y), (x + ox * 1.08, y + oy * 1.08)], fill="#9aa4ae", width=2)
        a, b = (p[0] + ox, p[1] + oy), (q[0] + ox, q[1] + oy)
        d.line([a, b], fill=col, width=4)
        n = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        for (x, y), g in ((a, 1), (b, -1)):
            d.polygon([(x, y), (x + g * ux * 20 - uy * 7, y + g * uy * 20 + ux * 7), (x + g * ux * 20 + uy * 7, y + g * uy * 20 - ux * 7)], fill=col)
        m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
        if n < 120:
            m = [m[0] + (0 if abs(ux) > .5 else 40 * Z), m[1] + (20 * Z if abs(ux) > .5 else 0)]
        bb = d.textbbox(m, t, font=font(19 * Z, True), anchor="mm")
        d.rectangle((bb[0] - 8, bb[1] - 4, bb[2] + 8, bb[3] + 4), fill="white")
        d.text(m, t, font=font(19 * Z, True), fill=col, anchor="mm")

    def izoh(x, y, t, e, a="lm"):
        """Yozuv va u ko'rsatgan nuqta."""
        w = d.textlength(t, font=font(18 * Z))
        x0, x1 = (x * Z, x * Z + w) if a == "lm" else (x * Z - w, x * Z)
        if x0 - 20 < e[0] < x1 + 60 and abs(e[1] - y * Z) > 40:      # nuqta yozuvning tepasida yoki ostida
            b = ((x0 + x1) / 2, y * Z + (-26 if e[1] < y * Z else 26))
        else:
            b = (x0 - 10, y * Z) if e[0] < x0 else (x1 + 10, y * Z)
        d.line([b, e], fill=GRAY, width=3)
        d.ellipse((e[0] - 7, e[1] - 7, e[0] + 7, e[1] + 7), fill=GRAY)
        txt(x, y, t, 18, a=a)

    sm = lambda v: str(round(v * 100))
    txt(34, 24, NOM[tur] + " o'lchamlari", 38, True)
    txt(34, 76, "12 × 8 m uy misolida, o'lchamlar sm da. Bu o'quv namunasi: aniq o'lcham zamerdan, yog'och kesimi hisobdan keyin belgilanadi.", 19, c=GRAY)

    # Kesim
    txt(34, 122, "Kesim", 26, True)
    k = 72 if tur == "mansard" else 84
    ox, oy = 500, {"mansard": 530, "bir": 470, "ikki": 510, "tort": 510}[tur]
    P = lambda y, z: ((ox + y * k) * Z, (oy - z * k) * Z)
    chiz_kesim(d, P, k * Z, s)
    y0 = -W2 - s.ov
    f0 = s.nish[0][2]
    dim(P(-W2, -1), P(W2, -1), "800", (0, 34))
    dim(P(y0, f0(y0)), P(-W2, f0(y0)), sm(s.ov), (0, (f0(y0) + 1) * k + 34))
    xr = 4.72
    if tur == "bir":
        zb = f0(W2 - E) - .15
        dim(P(W2, 0), P(W2, zb), sm(zb), (62, 0))
        a, b = P(y0, f0(y0) + .28), P(W2 + OV, f0(W2 + OV) + .28)
        dim(a, b, "920", (-9, -42))
        d.line([P(W2, 0), P(W2 + .85, 0)], fill="#9aa4ae", width=2)
        txt(ox - 2.6 * k, oy - f0(-2.6) * k + 18, "12°", 21, True, a="mm")
        L = [("Profnastil", (1.7, f0(1.7) + .27), (700, 210), "lm"), ("Stropila 5×20", (-1.2, f0(-1.2) + .1), (330, 230), "rm"), ("Progon", (.02, f0(0) - .1), (590, 440), "lm"),
             ("Ustun", (.0, .3), (590, 480), "lm"), ("Mauerlat 15×15", (-3.85, .07), (240, 500), "lm")]
    else:
        dim(P(W2, 0), P(W2, s.usti), sm(s.usti), (92 if tur != "mansard" else 72, 0))
        d.line([P(0, s.usti), P(xr, s.usti)], fill="#9aa4ae", width=2)
        if tur == "mansard":
            q65, q28 = .187 / math.cos(math.radians(65)), .187 / math.cos(math.radians(28))
            n = (-math.sin(math.radians(65)), math.cos(math.radians(65)))
            dim(P(y0, f0(y0) + q65), P(-s.yk, s.zk), sm((W2 + .3 - s.yk) / math.cos(math.radians(65))), (n[0] * 34, -n[1] * 34))
            n = (-math.sin(math.radians(28)), math.cos(math.radians(28)))
            dim(P(-s.yk, s.zk), P(0, s.usti), sm(s.yk / math.cos(math.radians(28))), (n[0] * 34, -n[1] * 34))
            dim(P(-s.yk + .18, .95), P(s.yk - .18, .95), sm(2 * (s.yk - .18)), (0, 0), GRAY)
            dim(P(.35, .33), P(.35, s.zt), sm(s.zt - .33), (0, 0), GRAY)
            txt(ox - 3.42 * k, oy - .62 * k, "65°", 20, True, a="mm"), txt(ox - 1.55 * k, oy - (s.zt + .32) * k, "28°", 20, True, a="mm")
            L = [("Zatyajka", (-1.0, s.zt + .07), (400, 330), "lm"), ("Pol", (-1.2, .32), (430, 478), "lm"), ("Ustun", (s.yk - .12, 1.9), (575, 392), "lm")]
        else:
            n = (-.5, math.cos(math.radians(30)))
            dim(P(y0, f0(y0) + .215), P(0, s.usti), "520", (n[0] * 40, -n[1] * 40))
            txt(ox - 2.75 * k, oy - .55 * k, "30°", 21, True, a="mm")
            L = [("Progon", (0, s.top - .14), (640, 215), "lm"), ("Stropila 5×15", (2.3, f0(2.3) + .08), (740, 275), "lm"), ("Podkos", (-1.0, .30 + (f0(1.9) - .36) * .51), (330, 548), "lm"),
                 ("Balka", (1.9, .22), (640, 548), "lm"), ("Ustun", (0, .7), (530, 548), "lm")]
    for t, e, p, a in L:
        izoh(p[0], p[1], t, P(*e), a)

    # Karniz tuguni
    txt(1010, 122, "Karniz tuguni", 26, True)
    kk, bw, bh = (300, 330, 420) if tur == "mansard" else (330, 352, 400)
    box = Image.new("RGB", (bw * Z, bh * Z), "#f3f6f7")
    yl = y0 - .22
    zl = {"mansard": -1.0, "bir": -.42, "ikki": -.62, "tort": -.62}[tur]
    Q = lambda y, z: ((y - yl) * kk * Z, (bh - (z - zl) * kk) * Z)
    chiz_kesim(ImageDraw.Draw(box), Q, kk * Z, s, True)
    bx, by = 1010, 166
    im.paste(box, (bx * Z, by * Z))
    R = lambda y, z: (bx * Z + Q(y, z)[0], by * Z + Q(y, z)[1])
    q = 1 / math.cos(math.radians(s.nish[0][3]))
    ym = {"mansard": -W2 - .10, "bir": -W2 + .22, "ikki": -W2 + .2, "tort": -W2 + .2}[tur]
    g = lambda y, h: R(y, f0(y) + h * q)
    st = .30 if tur == "bir" else .35
    yo = y0 + ((1 if tur == "mansard" else 2) * st + .05) / q
    lab = [("Profnastil" if tur == "bir" else "Metallocherepitsa", g(ym + .04, s.h + BT + .014)), ("Obreshyotka 2,5×10", g(yo, s.h + .012)),
           (f"Stropila 5×{round(s.h * 100)}", g(ym - .0, s.h / 2)), ("Mauerlat 15×15", R(-W2 + .15, .06)), ("Lob taxta", R(y0 - .012, f0(y0) + .06 * q)),
           ("Jelob", R(y0 - .1, f0(y0) + s.h * q - .085)), ("Sofit", R(-W2 - s.ov * .45, f0(y0) - .01))]
    lab.sort(key=lambda a: a[1][1])
    for i, (t, e) in enumerate(lab):
        izoh(bx + bw + 28, by + 22 + i * (bh - 44) / (len(lab) - 1), t, e)

    # Tepadan ko'rinishi
    txt(34, 690, "Tepadan ko'rinishi", 26, True)
    m, cx, cy = 37, 350, 912
    G = lambda x, y: ((cx + x * m) * Z, (cy + y * m) * Z)
    X, Y = 6.5, W2 + s.ov
    d.rectangle((*G(-X, -Y), *G(X, Y)), fill="#e4e9ec", outline=INK, width=5)
    if tur == "tort":
        d.polygon([G(-X, -Y), G(-2, 0), G(-X, Y)], fill="#ccd6db"), d.polygon([G(X, -Y), G(2, 0), G(X, Y)], fill="#ccd6db")
        d.rectangle((*G(-X, -Y), *G(X, Y)), outline=INK, width=5)
        for a in (-1, 1):
            for b in (-1, 1):
                d.line([G(a * X, b * Y), G(a * 2, 0)], fill=INK, width=5)
        d.line([G(-2, 0), G(2, 0)], fill=INK, width=9)
    elif tur != "bir":
        d.line([G(-X, 0), G(X, 0)], fill=INK, width=9)
        if tur == "mansard":
            for b in (-1, 1):
                d.line([G(-X, b * s.yk), G(X, b * s.yk)], fill=INK, width=5)
    for (a, b), (e, f) in (((-6, -4), (6, -4)), ((6, -4), (6, 4)), ((6, 4), (-6, 4)), ((-6, 4), (-6, -4))):
        n = math.dist((a, b), (e, f)) / .3
        for i in range(round(n)):
            if i % 2 == 0:
                d.line([G(a + (e - a) * i / n, b + (f - b) * i / n), G(a + (e - a) * (i + 1) / n, b + (f - b) * (i + 1) / n)], fill="#7a8791", width=3)

    def oq(x0, y0_, x1, y1, t):
        a, b = G(x0, y0_), G(x1, y1)
        d.line([a, b], fill=TEAL, width=5)
        n = math.dist(a, b)
        u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
        d.polygon([b, (b[0] - u[0] * 26 - u[1] * 11, b[1] - u[1] * 26 + u[0] * 11), (b[0] - u[0] * 26 + u[1] * 11, b[1] - u[1] * 26 - u[0] * 11)], fill=TEAL)
        d.text((a[0] + (16 if abs(u[1]) > .5 else 0), (a[1] + b[1]) / 2 - (0 if abs(u[1]) > .5 else 24)), t, font=font(18 * Z, True), fill=TEAL, anchor="lm" if abs(u[1]) > .5 else "mm")
    if tur == "bir":
        oq(0, -2.8, 0, 2.8, "12°")
    elif tur == "mansard":
        oq(-3, -.4, -3, -2.0, "28°"), oq(3, -2.6, 3, -3.8, "65°"), oq(-3, .4, -3, 2.0, "28°"), oq(3, 2.6, 3, 3.8, "65°")
    else:
        oq(0 if tur == "tort" else -3, -.7, 0 if tur == "tort" else -3, -3.2, "30°"), oq(0 if tur == "tort" else -3, .7, 0 if tur == "tort" else -3, 3.2, "30°")
        if tur == "tort":
            oq(-3.6, 0, -5.7, 0, "30°"), oq(3.6, 0, 5.7, 0, "30°")
    dim(G(-X, Y), G(X, Y), "1300", (0, 22)), dim(G(X, -Y), G(X, Y), str(round(2 * Y * 100)), (32, 0))
    if tur == "tort":
        dim(G(-2, -Y), G(2, -Y), "400", (0, -16))
        for a in (-2, 2):
            d.line([G(a, -Y), G(a, 0)], fill="#9aa4ae", width=2)
    txt(cx + X * m + 78, cy - 60, "Qalin chiziq: konyok" if tur != "bir" else "Suv faqat bir", 17, c=GRAY)
    txt(cx + X * m + 78, cy - 34, "Uzuq chiziq: devor" if tur != "bir" else "tomonga oqadi", 17, c=GRAY)
    txt(cx + X * m + 78, cy - 8, "Yashil: suv oqishi" if tur != "bir" else "Uzuq chiziq: devor", 17, c=GRAY)

    # Miqdor
    c = lambda g_: math.cos(math.radians(g_))
    yuza = {"bir": 13 * 9 / c(12), "ikki": 13 * 9 / c(30), "tort": 13 * 9 / c(30), "mansard": 2 * 13 * ((W2 + .3 - 2.4) / c(65) + 2.4 / c(28))}[tur]
    assert abs(yuza - float(hisob[8])) < .1 and abs(s.usti - float(hisob[3])) < .02 or tur == "bir", (yuza, s.usti, hisob)
    n = int(hisob[4])
    son = lambda v, b=0: f"{v:.{b}f}".replace(".", ",")
    qirra = 4 * math.sqrt(4.5 ** 2 * 2 + (4.5 * T(30)) ** 2)
    yon = {"bir": 2 * 9 / c(12), "ikki": 4 * 4.5 / c(30), "mansard": 4 * (1.9 / c(65) + 2.4 / c(28))}.get(tur)
    sof = {"bir": 13 + 8 / c(12), "ikki": 13 + 8 / c(30), "tort": 13 * 9 - 96, "mansard": 7.8 + 2 * (1.6 / c(65) + 2.4 / c(28))}[tur]
    rows = [("Qoplama yuzasi", son(yuza) + " m²"), ("Tunuka, 10% zaxira bilan", son(yuza * 1.1) + " m²")]
    rows += [("Yuqori planka", "13 m")] if tur == "bir" else [("Konyok planka", ("4" if tur == "tort" else "13") + " m")]
    if tur == "tort":
        rows.append(("Qirra planka", son(qirra, 1) + " m"))
    if tur == "mansard":
        rows.append(("Sinish plankasi", "26 m"))
    if yon:
        rows.append(("Torets planka", son(yon, 1) + " m"))
    rows += [("Jelob", {"bir": "13", "ikki": "26", "tort": "44", "mansard": "26"}[tur] + " m"), ("Svess sofiti", son(sof) + " m²")]
    a, b = float(hisob[5]), float(hisob[6])
    rows.append(("Stropila", {"bir": f"{n} ta, {son(b, 1)} m", "ikki": f"{n} ta, {son(b, 1)} m", "tort": f"{n} ta, {son(a, 1)}–{son(b, 1)} m", "mansard": f"{n} ta, {son(a, 1)} va {son(b, 1)} m"}[tur]))
    if tur == "tort":
        rows.append(("Diagonal stropila", "4 ta, " + son(qirra / 4, 1) + " m"))
    x = 1010
    txt(x, 632, "12 × 8 m uy uchun", 24, True)
    for i, (p, v) in enumerate(rows):
        y = 684 + i * 41
        d.line([(x * Z, (y - 8) * Z), (1566 * Z, (y - 8) * Z)], fill="#cfd6de", width=2)
        txt(x, y, p, 19, c=GRAY), txt(1566, y, v, 20, True, a="ra")
    es = {"bir": ["12° juda yotiq: metallocherepitsaga odatda kamida 14° kerak,", "shuning uchun profnastil yoki falts qo'yiladi."],
          "ikki": ["Eng oddiy va tejamli tom: kesish kam, chiqindi oz.", "Oddiy hisob. Mo'ri va fortichka qo'shilmagan."],
          "tort": ["Burchaklarda tunuka qiya kesiladi, amalda chiqindi", "10% dan ko'proq bo'lishi mumkin."],
          "mansard": ["Ichida yashash uchun xona chiqadi. Issiqlik saqlagich", "va ichki pardoz bu hisobga kirmagan."]}[tur]
    y = 684 + len(rows) * 41 + 12
    for i, t in enumerate(es):
        txt(x, y + i * 26, t, 17, c=GRAY)
    im.save(f"{D}/{tur}_3_olcham.png")
    print(tur, rows)


for tur in sys.argv[2:] or NOM:
    log = [x.strip().split("|") for x in open(f"{D}/{tur}_karkas.log")]
    hisob = next(x for x in log if x[0] == "HISOB")
    olcham(tur, hisob)
    if os.environ.get("FAQAT_OLCHAM"):
        continue
    raqamli(tur, "tashqi", NOM[tur] + " nimalardan iborat", TASHQI[tur], f"{tur}_1_qismlar")
    it = []
    for x in log:
        if x[0] == "NUQTA":
            t = KARKAS[x[4]]
            if tur == "bir":
                t = {"Obreshyotka": "30 sm qadam", "Qoplama": "Profnastil|butun uzunlikda bitta list", "Jelob": "faqat past tomonda"}.get(x[4], t)
            a, b = t.split("|") if "|" in t else ({"Podkos": "Podkos", "Ustki": "Ustki stropila"}.get(x[4], x[4]), t)
            it.append((a[0].upper() + a[1:], b))
    raqamli(tur, "karkas", NOM[tur] + "ning ichi: karkasdan qoplamagacha", it, f"{tur}_2_karkas")
