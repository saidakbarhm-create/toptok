"""tom_aksesuar.py rasmlariga raqam va nomlarni yozadi: python3 yorliq_aksesuar.py PAPKA"""
import sys

from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1]
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
font = lambda s, bold=False: ImageFont.truetype(F + ("-Bold" if bold else "") + ".ttf", s)
INK, GRAY = "#1c2430", "#4a5563"
NOM = {
    1: ("Konyok planka", "tom cho'qqisini yopadi"), 2: ("Karniz planka", "suvni jelobga tushiradi"),
    3: ("Torets planka", "yon chetni shamoldan yopadi"), 4: ("Endova", "ikki nishab tutashgan ariq"),
    5: ("Jelob", "suv yig'uvchi tarnov"), 6: ("Suv trubasi", "suvni pastga tushiradi"),
    7: ("Qor tutgich", "qorni birdan tushirmaydi"), 8: ("Aerator", "tom ostini shamollatadi"),
    9: ("Mo'ri fartugi", "mo'ri atrofini suvdan yopadi"), 10: ("Mo'ri qalpog'i", "yomg'ir va qushdan himoya"),
    11: ("Mansard oyna", "tom ostiga yorug'lik"), 12: ("Tom narvoni", "xavfsiz chiqish uchun"),
    13: ("Yashin qaytargich", "tokni yerga o'tkazadi"), 14: ("Quyosh paneli", "elektr ishlab chiqaradi"),
}


def points(v):
    return [(int(a[1]), float(a[2]), float(a[3])) for a in
            (x.strip().split("|") for x in open(f"{D}/{v}.log")) if a[0] == "NUQTA"]


def dot(d, x, y, n, r=19):
    d.ellipse((x - r, y - r, x + r, y + r), fill=INK, outline="white", width=3)
    d.text((x, y), str(n), font=font(int(r * 1.05), True), fill="white", anchor="mm")


im = Image.open(f"{D}/umumiy.png").convert("RGB")
w, h = im.size
out = Image.new("RGB", (w, h + 330), "white")
out.paste(im, (0, 0))
d = ImageDraw.Draw(out)
d.text((34, 26), "Tom aksesuarlari", font=font(46, True), fill=INK)
for n, u, v in points("umumiy"):
    dot(d, u * w, v * h, n)
for i, n in enumerate(NOM):
    x, y = 34 + (i // 5) * 525, h + 26 + (i % 5) * 60
    dot(d, x + 18, y + 20, n, 18)
    d.text((x + 50, y - 2), NOM[n][0], font=font(22, True), fill=INK)
    d.text((x + 50, y + 26), NOM[n][1], font=font(18), fill=GRAY)
out.save(f"{D}/aksesuarlar.png")

T = [("konyok", "Konyok va mo'ri"), ("karniz", "Karniz va suv yo'li"), ("endova", "Endova")]
out = Image.new("RGB", (900, len(T) * 740), "white")
d = ImageDraw.Draw(out)
for k, (v, t) in enumerate(T):
    y0 = k * 740
    im = Image.open(f"{D}/{v}.png").convert("RGB")
    out.paste(im, (0, y0))
    d.text((22, y0 + 16), t, font=font(32, True), fill=INK)
    x = 22
    for n, a, b in points(v):
        dot(d, a * 900, y0 + b * 640, n)
    pts = points(v)
    for i, (n, *_) in enumerate(pts):
        x, y = 22 + (i % 3) * 292, y0 + 652 + (i // 3) * 40
        dot(d, x + 15, y + 15, n, 14)
        d.text((x + 38, y + 3), NOM[n][0], font=font(20, True), fill=INK)
out.save(f"{D}/aksesuarlar_yaqindan.png")
