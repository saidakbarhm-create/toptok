"""Dupi tom varaqlari: python3 yorliq_dupi.py PAPKA (tom_dupi.py rasmlari shu papkada)."""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1]
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
font = lambda s, b=False: ImageFont.truetype(F + ("-Bold" if b else "") + ".ttf", s)
INK, GRAY, RED, TEAL = "#1c2430", "#4a5563", "#b3261e", "#0b7285"
img = lambda n: Image.open(f"{D}/{n}.png").convert("RGB")


def dot(d, x, y, n, r=21):
    d.ellipse((x - r, y - r, x + r, y + r), fill=INK, outline="white", width=3)
    d.text((x, y), str(n), font=font(int(r * 1.05), True), fill="white", anchor="mm")


def labelled(name, title, items, out, cols=3):
    im = img(name)
    w, h = im.size
    rows = -(-len(items) // cols)
    o = Image.new("RGB", (w, 90 + h + 40 + rows * 78), "white")
    o.paste(im, (0, 90))
    d = ImageDraw.Draw(o)
    d.text((34, 20), title, font=font(42, True), fill=INK)
    for a in (x.strip().split("|") for x in open(f"{D}/{name}.log")):
        if a[0] == "NUQTA":
            dot(d, float(a[2]) * w, 90 + float(a[3]) * h, int(a[1]))
    for i, (t, s) in enumerate(items):
        x, y = 34 + (i // rows) * 525, 90 + h + 28 + (i % rows) * 78
        dot(d, x + 20, y + 26, i + 1, 19)
        d.text((x + 54, y), t, font=font(23, True), fill=INK)
        d.text((x + 54, y + 31), s, font=font(19), fill=GRAY)
    o.save(f"{D}/{out}.png")


labelled("yaqin", "Dupi tom nimalardan iborat", [
    ("Tepa karniz", "pog'onali, 30 sm oldinga chiqadi"), ("Tik nishab", "metallocherepitsa, 62°"),
    ("Burchak planka", "ikki nishab qirrasini yopadi"), ("Arka lob halqasi", "bukilgan oldingi planka"),
    ("Tutashuv fartugi", "arka va cherepitsa orasi"), ("Arka sofiti", "ichki egri qoplama"),
    ("Yarim doira oyna", "devor tekisligida turadi"), ("Jelob", "arka joyida uziladi"),
    ("Svess sofiti", "tagi tekis yopilgan, 60 sm")], "dupi_qismlar")
labelled("karkas", "Dupi tomning ichi: karkasdan qoplamagacha", [
    ("Mauerlat", "devor ustidagi to'sin"), ("Balka", "svess bo'lib tashqariga chiqadi"), ("Tik stropila", "62° qiya, 60 sm qadam"),
    ("Ustun", "ustki progonni ko'taradi"), ("Progon", "nishab tepasidagi to'sin"), ("Karniz kronshteyni", "tepa karnizni ushlaydi"),
    ("Arka qovurg'asi", "ikki qavat egri faner"), ("Plyonka va obreshyotka", "35 sm qadam, to'lqin bo'yicha"),
    ("Metallocherepitsa", "pastdan tepaga yotqiziladi"), ("Tepa karniz", "alohida bukilgan plankalar"),
    ("Tayyor arka", "eni 2,6 m"), ("Jelob", "arkaning ikki yonida alohida"), ("Sofit", "svess tagi"),
    ("Yassi ust stropilasi", "8° qiya, pastdan ko'rinmaydi")], "dupi_karkas")

# ---------- O'lchamli kesim ----------
W, H = 1600, 1120
im = Image.new("RGB", (W * 2, H * 2), "white")
d = ImageDraw.Draw(im)
Z = 2
fnt = lambda s, b=False: font(s * Z, b)


def view(ox, oy, k):
    return lambda x, z: ((ox + x * k) * Z, (oy - z * k) * Z)


def dim(p, q, t, off=(0, 0), col=RED):
    (x0, y0), (x1, y1) = p, q
    ox, oy = off[0] * Z, off[1] * Z
    for x, y in (p, q):
        d.line([(x, y), (x + ox * 1.12, y + oy * 1.12)], fill="#9aa4ae", width=2)
    a, b = (x0 + ox, y0 + oy), (x1 + ox, y1 + oy)
    d.line([a, b], fill=col, width=4)
    n = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    for (x, y), g in ((a, 1), (b, -1)):
        d.polygon([(x, y), (x + g * ux * 20 - uy * 7, y + g * uy * 20 + ux * 7), (x + g * ux * 20 + uy * 7, y + g * uy * 20 - ux * 7)], fill=col)
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if n < 100:
        m = (m[0] + (0 if abs(ux) > .5 else 44 * Z), m[1] + (-20 * Z if abs(ux) > .5 else 0))
    bb = d.textbbox(m, t, font=fnt(20, True), anchor="mm")
    d.rectangle((bb[0] - 8, bb[1] - 4, bb[2] + 8, bb[3] + 4), fill="white")
    d.text(m, t, font=fnt(20, True), fill=col, anchor="mm")


txt = lambda x, y, s, z=20, b=False, c=INK, a="la": d.text((x * Z, y * Z), s, font=fnt(z, b), fill=c, anchor=a)
txt(34, 24, "Dupi tom o'lchamlari", 38, True)
txt(34, 76, "O'lchamlar sm da. Suratlardan chamalab olingan namuna, aniq o'lcham zamerdan keyin belgilanadi.", 20, c=GRAY)
txt(34, 122, "Kesim", 26, True)
txt(860, 122, "Katta arka", 26, True)
txt(860, 620, "Lyukarna", 26, True)

P = view(300, 800, 190)                       # x: ichkariga musbat (x = -d)
L = lambda pts, c=INK, w=5: d.line([P(*p) for p in pts], fill=c, width=w, joint="curve")
fill = lambda pts, c: d.polygon([P(*p) for p in pts], fill=c)
fill([(0, -.95), (.38, -.95), (.38, -.15), (0, -.15)], "#d9b98a")
fill([(.12, -.15), (.27, -.15), (.27, 0), (.12, 0)], "#b07a3e")
fill([(-.57, .01), (2.35, .01), (2.35, .20), (-.57, .20)], "#e2bd86")
s, c = 1.9 / 2.147, 1.0 / 2.147               # nishab yo'nalishi
n = (-s, c)                                   # tashqi normal (x, z)
on = lambda v, h: (-.6 + v * c + h * n[0], .2 + v * s + h * n[1])
fill([on(0, -.055), on(2.147, -.055), on(2.147, -.205), on(0.0, -.205)], "#e2bd86")
fill([(.62, .2), (.74, .2), (.74, 2.08), (.62, 2.08)], "#e2bd86")
fill([(.56, 2.08), (.71, 2.08), (.71, 2.23), (.56, 2.23)], "#b07a3e")
t8 = math.tan(math.radians(8))
fill([(.2, 2.40), (2.35, 2.40 + 2.15 * t8), (2.35, 2.55 + 2.15 * t8), (.2, 2.55)], "#e2bd86")
v = 0
while v < 2.1:
    fill([on(v, -.045), on(v + .1, -.045), on(v + .1, -.015), on(v, -.015)], "#8a5a28")
    v += .35
tile = []
for k in range(7):
    a, b = k * .35, min((k + 1) * .35, 2.147)
    if a < 2.147:
        tile += [on(a, .0), on(a, .035), on(b, .0)]
L(tile, TEAL, 8)
CORN = [(.0, -.10), (.05, -.10), (.05, .05), (.11, .05), (.11, .12), (.13, .19), (.18, .24), (.23, .25), (.23, .34), (.30, .34), (.30, .45), (.05, .47)]
L([(.4 - a, 2.1 + b) for a, b in CORN] + [(2.35, 2.57 + 2.0 * t8)], TEAL, 8)
L([(0, 0), (-.6, 0), (-.6, .2)], TEAL, 8)
L([(-.675 + .075 * math.cos(math.pi * (1 + i / 12)), .155 + .075 * math.sin(math.pi * (1 + i / 12))) for i in range(13)], TEAL, 8)
dim(P(-.6, 0), P(0, 0), "60", (0, 52))
dim(P(-.6, .2), P(-.6, 2.1), "190", (-110, 0))
dim(P(-.6, 0), P(-.6, .2), "20", (-110, 0))
dim(P(.1, 2.1), P(.1, 2.55), "45", (-243, 0))
dim(P(.1, 2.55), P(.4, 2.55), "30", (0, -40))
dim(P(*on(0, -.0)), P(*on(2.147, .0)), "215", (62 * n[0], -62 * n[1]))
dim(P(-.6, .2), P(.4, .2), "100", (0, 155), GRAY)
txt(352, 712, "62°", 22, True)
for i, (a, b, q, w) in enumerate([("Yassi ust, 8°", None, (1.75, 2.82), (560, 190)), ("Tik stropila", None, on(1.25, -.13), (560, 520)), ("Ustun", None, (.68, .75), (560, 590)),
                                  ("Balka", None, (1.6, .1), (640, 850)), ("Mauerlat", None, (.2, -.07), (480, 900)), ("Devor", None, (.19, -.7), (480, 950))]):
    e = P(*q)
    d.line([(w[0] * Z - 14, w[1] * Z), e], fill=GRAY, width=3)
    d.ellipse((e[0] - 7, e[1] - 7, e[0] + 7, e[1] + 7), fill=GRAY)
    txt(w[0], w[1], a, 19, c=INK, a="lm")


def half(A, r, uc=0, zc=0, m=60):
    return [A(uc + r * math.cos(math.pi * i / m), zc + r * math.sin(math.pi * i / m)) for i in range(m + 1)]


A = view(1210, 520, 175)
d.polygon([A(1.60, -.2)] + half(A, 1.60) + [A(-1.60, -.2)], fill="#3a4048")
d.polygon([A(1.38, -.2)] + half(A, 1.38) + [A(-1.38, -.2)], fill="#e8dfcf")
d.polygon(half(A, 1.28, zc=-.12), fill="#23282e")
d.polygon(half(A, 1.18, zc=-.06), fill="#7f97a8")
for k in (-.46, .46):
    d.line([A(k, -.1), A(k, 1.06)], fill="#23282e", width=16)
d.line([A(-2.0, -.2), A(2.0, -.2)], fill=INK, width=4)
dim(A(-1.45, -.2), A(1.45, -.2), "290", (0, 44))
dim(A(1.6, -.2), A(1.6, 1.45), "165", (50, 0))
txt(860, 162, "Markazi jelob chizig'ida. Tepasi nishab balandligining uchdan ikkisidan oshadi.", 18, c=GRAY)

A = view(1010, 1010, 190)
d.polygon([A(.52, 0)] + half(A, .70, zc=.72)[0:0] + [A(.52, .72)] + half(A, .52, zc=.72) + [A(-.52, 0)], fill="#2f3b4d")
d.polygon([A(.75, .62)] + half(A, .70, zc=.72) + [A(-.75, .62)], fill="#24303f")
d.polygon([A(.49, 0)] + half(A, .49, zc=.72) + [A(-.49, 0)], fill="#c98a2b")
d.polygon([A(.33, 0)] + half(A, .33, zc=.72) + [A(-.33, 0)], fill="#7f97a8")
d.line([A(-.9, 0), A(.9, 0)], fill=INK, width=4)
dim(A(-.52, 0), A(.52, 0), "104", (0, 36))
dim(A(.75, 0), A(.75, 1.42), "142", (36, 0))
dim(A(-.33, 0), A(.33, 0), "66", (0, -60))
# Miqdor: 12 x 8 m uy, arkasiz
LL, WW = 12, 8
per = 2 * (LL + WW)
x = 1230
txt(x, 660, "12 × 8 m uy uchun", 24, True)
rows = [("Cherepitsa (tik nishab)", f"{2.147 * (per + .8):.0f} m²"), ("Yassi ust qoplamasi", f"{(LL - .7) * (WW - .7) / math.cos(math.radians(8)):.0f} m²"),
        ("Tepa karniz", f"{per - .8:.0f} m"), ("Burchak planka", f"{4 * math.sqrt(1.9 ** 2 + 2):.1f} m".replace(".", ",")), ("Svess sofiti", f"{.6 * (per + 2.4):.0f} m²"), ("Jelob", f"{per + 4.8:.0f} m")]
for i, (a, b) in enumerate(rows):
    y = 712 + i * 46
    d.line([(x * Z, (y - 8) * Z), (1566 * Z, (y - 8) * Z)], fill="#cfd6de", width=2)
    txt(x, y, a, 19, c=GRAY)
    txt(1566, y, b, 20, True, a="ra")
txt(x, 1000, "Arkasiz, zaxirasiz sof hisob.", 17, c=GRAY)
txt(x, 1026, "Har arka joyida jelob va sofit uziladi.", 17, c=GRAY)
im.save(f"{D}/dupi_olcham.png")
print(rows)
