"""tom_turlari.py rasmlariga sarlavha, raqamlar va hisob-kitobni yozadi: python3 yorliq.py PAPKA"""
import sys

from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1]
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
font = lambda s, bold=False: ImageFont.truetype(F + ("-Bold" if bold else "") + ".ttf", s)
NOM = {"bir": "Bir nishabli tom", "ikki": "Ikki nishabli tom",
       "tort": "To'rt nishabli tom", "mansard": "Mansard tom"}
IZOH = {
    "Mauerlat": "devor ustidagi to'sin", "Stropila": "qiya yuk ko'taruvchi yog'och",
    "Progon": "stropilani ushlaydigan to'sin", "Stoyka": "tik ustun", "Podkos": "qiya tirgak",
    "Diagonal": "burchak stropilasi", "Narojnik": "kalta stropila", "Zatyajka": "ustki bog'lovchi to'sin",
    "Pol": "mansard xona poli", "Obreshyotka": "tunuka osti taxtasi", "Tunuka": "qoplama",
}
for tur, nom in NOM.items():
    log = [x.strip().split("|") for x in open(f"{D}/{tur}.log") if "|" in x]
    hs = next(x for x in log if x[0] == "HISOB")
    pts = [(x[1], float(x[2]), float(x[3])) for x in log if x[0] == "NUQTA"]
    im = Image.open(f"{D}/{tur}.png").convert("RGB")
    w, h = im.size
    out = Image.new("RGB", (w, h + 250), "white")
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((28, 20), nom, font=font(40, True), fill="#1c2430")
    for i, (_, u, v) in enumerate(pts, 1):
        x, y = u * w, v * h
        d.ellipse((x - 17, y - 17, x + 17, y + 17), fill="#1c2430", outline="white", width=3)
        d.text((x, y), str(i), font=font(18, True), fill="white", anchor="mm")
    for i, (n, *_ ) in enumerate(pts):
        x, y = 28 + (i // 4) * 420, h + 22 + (i % 4) * 54
        d.ellipse((x, y, x + 32, y + 32), fill="#1c2430")
        d.text((x + 16, y + 16), str(i + 1), font=font(17, True), fill="white", anchor="mm")
        d.text((x + 44, y - 4), n, font=font(19, True), fill="#1c2430")
        d.text((x + 44, y + 20), IZOH[n], font=font(16), fill="#4a5563")
    _, _, deg, height, cnt, lo, hi, _, area, sheet, wood = hs
    ln = f"{hi} m" if lo == hi else f"{lo} – {hi} m"
    for i, (a, b) in enumerate([("Qiyalik", deg), ("Tom balandligi", f"{height} m"), ("Stropila", f"{cnt} ta"),
                                ("Stropila uzunligi", ln), ("Tom yuzasi", f"{area} m²"),
                                ("Tunuka (+10%)", f"{sheet} m²"), ("Yog'och", f"{wood} m³")]):
        y = h + 18 + i * 31
        d.text((872, y), a, font=font(18), fill="#4a5563")
        d.text((w - 28, y), b, font=font(18, True), fill="#1c2430", anchor="ra")
    out.save(f"{D}/{tur}_yorliq.png")
