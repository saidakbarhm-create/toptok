"""Fortichka katalogi va o'lchamli chizmalar: python3 fortichka_chizma.py PAPKA (3D rasmlar shu papkada)"""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

from fortichka_shakl import OV, QIYALIK, T, TURLAR, olcham

D = sys.argv[1]
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
font = lambda s, b=False: ImageFont.truetype(F + ("-Bold" if b else "") + ".ttf", s)
INK, GRAY, RED, FILL, LINE = "#1c2430", "#4a5563", "#a8322a", "#f6e3df", "#cfd6de"
cm = lambda v: f"{v * 100:.0f}"


class View:
    """Metrdagi ko'rinishni berilgan to'rtburchakka joylaydi (y yuqoriga)."""

    def __init__(self, d, pts, x, y, w, h, pad=62, scale=None):
        self.d = d
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.k = scale or min((w - 2 * pad) / (max(xs) - min(xs)), (h - 2 * pad) / (max(ys) - min(ys)))
        self.ox = x + w / 2 - self.k * (max(xs) + min(xs)) / 2
        self.oy = y + h / 2 + self.k * (max(ys) + min(ys)) / 2
        self.c = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)

    def p(self, q):
        return self.ox + self.k * q[0], self.oy - self.k * q[1]

    def poly(self, pts, fill=None, w=4, col=INK):
        q = [self.p(p) for p in pts]
        if fill:
            self.d.polygon(q, fill=fill)
        self.d.line(q + q[:2], fill=col, width=w, joint="curve")

    def line(self, a, b, col=INK, w=3, dash=False):
        a, b = self.p(a), self.p(b)
        if not dash:
            self.d.line([a, b], fill=col, width=w)
            return
        n = max(int(math.dist(a, b) / 9), 1)
        for i in range(0, n, 2):
            f = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            self.d.line([f(i / n), f(min((i + 1) / n, 1))], fill=col, width=w)

    def text(self, q, s, dx=0, dy=0, col=INK, size=22):
        x, y = self.p(q)
        f = font(size, True)
        b = self.d.textbbox((x + dx, y + dy), s, font=f, anchor="mm")
        self.d.rectangle((b[0] - 3, b[1] - 2, b[2] + 3, b[3] + 2), fill="white")
        self.d.text((x + dx, y + dy), s, font=f, fill=col, anchor="mm")

    def dim(self, a, b, off, s):
        """a-b o'lcham chizig'i; off: ekrandagi (dx, dy) siljish."""
        (x0, y0), (x1, y1) = self.p(a), self.p(b)
        dx, dy = off
        for x, y in ((x0, y0), (x1, y1)):
            self.d.line([(x, y), (x + dx * 1.15, y + dy * 1.15)], fill=GRAY, width=1)
        x0, y0, x1, y1 = x0 + dx, y0 + dy, x1 + dx, y1 + dy
        self.d.line([(x0, y0), (x1, y1)], fill=RED, width=2)
        n = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        for x, y, g in ((x0, y0, 1), (x1, y1, -1)):
            self.d.polygon([(x, y), (x + g * ux * 11 - uy * 4, y + g * uy * 11 + ux * 4),
                            (x + g * ux * 11 + uy * 4, y + g * uy * 11 - ux * 4)], fill=RED)
        f = font(22, True)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        bb = self.d.textbbox((mx, my), s, font=f, anchor="mm")
        self.d.rectangle((bb[0] - 4, bb[1] - 2, bb[2] + 4, bb[3] + 2), fill="white")
        self.d.text((mx, my), s, font=f, fill=RED, anchor="mm")

    def edges(self, pts):
        """Har qirra uzunligini tashqi tomoniga yozadi."""
        s = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            ln = math.dist(a, b)
            nx, ny = (b[1] - a[1]) / ln, -(b[0] - a[0]) / ln
            if s < 0:
                nx, ny = -nx, -ny
            self.text(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), cm(ln), nx * 32, -ny * 20, RED)


# ---------- 1. Katalog ----------
W, CW, CH = 1500, 500, 520
cat = Image.new("RGB", (W, 110 + 3 * CH + 10), "white")
d = ImageDraw.Draw(cat)
d.text((28, 26), "Fortichka turlari", font=font(44, True), fill=INK)
for i, k in enumerate(TURLAR):
    t, o = TURLAR[k], olcham(k)
    x, y = (i % 3) * CW + 10, 110 + (i // 3) * CH
    cat.paste(Image.open(f"{D}/{k}.png").convert("RGB").resize((480, 375), Image.LANCZOS), (x, y))
    d.text((x + 8, y + 386), f"{i + 1}. {t['nom']}", font=font(26, True), fill=INK)
    d.text((x + 8, y + 422), t["izoh"], font=font(19), fill=GRAY)
    s = "78 × 118 sm" if k == "oyna" else f"eni {cm(o['eni'])}, balandligi {cm(t['yon'] if t['tur'] == 'bir' else o['bal'])} sm"
    d.text((x + 8, y + 450), s, font=font(19), fill=GRAY)
cat.save(f"{D}/fortichka_turlari.png")

# ---------- 2. Chizmalar ----------
RH, SW = 540, 2100
keys = [k for k in TURLAR if k != "oyna"]
sheets = [cat]
for part in range(2):
    im = Image.new("RGB", (SW, 120 + 4 * RH), "white")
    d = ImageDraw.Draw(im)
    d.text((30, 22), f"Fortichka o'lchamlari va kesish andozalari ({part + 1}/2)", font=font(38, True), fill=INK)
    d.text((30, 74), f"O'lchamlar sm da. Tom qiyaligi {QIYALIK}°. Bukish va falsga qo'shimcha kiritilmagan. "
                     "Uzuq chiziq: bukish joyi.", font=font(22), fill=GRAY)
    for r, k in enumerate(keys[part * 4:part * 4 + 4]):
        t, o = TURLAR[k], olcham(k)
        y = 120 + r * RH
        d.line([(0, y), (SW, y)], fill=LINE, width=3)
        im.paste(Image.open(f"{D}/{k}.png").convert("RGB").resize((400, 312), Image.LANCZOS), (30, y + 66))
        d.text((30, y + 18), f"{keys.index(k) + 1}. {t['nom']}", font=font(30, True), fill=INK)
        for j, (a, b) in enumerate([("Qoplama tunukasi", f"{o['tunuka']:.1f} m²"),
                                    ("Yon devorlar", f"{o['yon']:.1f} m²" if o["yon"] else "yo'q"),
                                    ("Tom bilan tutashuv", f"{o['endova']:.1f} m")]):
            d.text((30, y + 396 + j * 34), a, font=font(21), fill=GRAY)
            d.text((430, y + 396 + j * 34), b, font=font(21, True), fill=INK, anchor="ra")
        for x, s in ((460, "Oldidan"), (850, "Yonidan"), (1290, "Kesish andozasi")):
            d.text((x + 10, y + 20), s, font=font(22, True), fill=GRAY)
        # Oldidan
        w, h, H = t["w"], t["yon"], o["bal"]
        old = t["devor"]
        front = {"ext": t.get("prof"), "bir": None, "tort": None}[t["tur"]]
        zf = max(z for _, z in old)
        if t["tur"] == "bir":
            m = w + OV
            zf = h
            extra = [(-m, h - OV * t["t2"]), (m, h - OV * t["t2"]), (m, h), (-m, h)]
        elif t["tur"] == "tort":
            m = w + OV
            extra = [(-m, h - OV * t["t2"]), (m, h - OV * t["t2"]), (0, H)]
            zf = H
        else:
            extra = front
        allp = old + extra
        v = View(d, allp, 460, y + 50, 390, RH - 60, pad=70)
        v.poly(old, "#f1ede4")
        if t["tur"] == "ext":
            q = [v.p(p) for p in extra]
            d.line(q, fill=RED, width=8, joint="curve")
        else:
            v.poly(extra, FILL, col=RED)
        v.dim((-w, 0), (w, 0), (0, 38), cm(2 * w))
        xm = min(p[0] for p in allp)
        if h:
            v.dim((-w, 0), (-w, h), (-44 - (-w - xm) * v.k, 0), cm(h))
        xr = max(p[0] for p in allp)
        if zf > h + .01:
            x1 = v.p((xr, 0))[0] - v.p((0, 0))[0]
            v.dim((0, 0), (0, zf), (x1 + 36, 0), cm(zf))
        # Yonidan
        c = o["chuq"]
        lo = -.35
        roof = [(lo, T * lo), (c + .3, T * (c + .3))]
        if t["tur"] == "bir":
            body = [(0, 0), (c, T * c), (0, h)]
            cap = [(-OV, h - OV * t["t2"]), (c, H)]
        elif t["tur"] == "tort":
            ze = h - OV * t["t2"]
            body = [(0, 0), (h / T, h), (0, h)]
            cap = [(-OV, ze), (w, H), (c, H), (ze / T, ze), (-OV, ze)]
        else:
            ze = max(t["prof"][0][1], 0)
            body = [(0, 0), (h / T, h), (0, h)] if h else None
            cap = [(-OV, ze), (-OV, H), (c, H), (ze / T, ze), (-OV, ze)]
        v = View(d, roof + cap + [(0, H)], 850, y + 50, 440, RH - 60, pad=64)
        if t["tur"] != "bir":
            v.poly(cap[:-1], FILL, col=RED)
        if body:
            v.poly(body, "#f1ede4")
        if t["tur"] == "bir":
            v.line(*cap, col=RED, w=8)
        v.line(*roof, w=6)
        v.dim((0, H), (c, H), (0, -36), cm(c))
        v.text((c * .62, T * c * .62), f"{QIYALIK}°", 26, 34, INK, 20)
        # Andoza
        n = len(o["andoza"])
        aw = 790 / n
        spans = [(max(p[0] for p in q) - min(p[0] for p in q), max(p[1] for p in q) - min(p[1] for p in q))
                 for _, q, _ in o["andoza"]]
        k0 = min(min((aw - 116) / a, (RH - 190) / b) for a, b in spans)
        for j, (nom, q, fold) in enumerate(o["andoza"]):
            x = 1290 + j * aw
            v = View(d, q, x, y + 40, aw, RH - 90, scale=k0)
            v.poly(q, FILL)
            if len(q) <= 8:
                v.edges(q)
                for a in fold:
                    v.line((a[0], 0), a, w=2, dash=True)
                    v.text((a[0], a[1] * .5), cm(a[1]), size=20)
            else:                                  # egri chiziq: ordinatalar
                top = q[2:][::-1]
                v.dim((0, 0), (q[1][0], 0), (0, 38), cm(q[1][0]))
                step = 4 if k == "arka" else 3
                for a in top[::step]:
                    v.line((a[0], 0), a, w=2, dash=True, col=GRAY)
                    v.text(a, cm(a[1]), 0, -20, RED, 20)
                    if 0 < a[0] < q[1][0] - .01:
                        v.text((a[0], .06), cm(a[0]), 0, 0, GRAY, 16)
            d.text((x + aw / 2, y + RH - 26), nom, font=font(21, True), fill=INK, anchor="mm")
    im.save(f"{D}/fortichka_chizma_{part + 1}.png")
    sheets.append(im)
sheets[0].save(f"{D}/fortichka_andoza.pdf", save_all=True, append_images=sheets[1:], resolution=180)
