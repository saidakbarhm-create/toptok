"""Kalkulyatorga yangi 3D tomlarni o'rnatadi.

  python ornatish.py KALKULYATOR.html            o'rnatadi yoki yangilaydi
  python ornatish.py KALKULYATOR.html --olib     olib tashlaydi, eski 3D qaytadi
Birinchi o'rnatishda yoniga asl nusxa (.eski) saqlanadi.
Narxlardan faqat podklyuch o'zgaradi: 1 m² uchun 220 000 - 320 000 so'm (oldin 270 000 gacha edi).
"""
import re
import shutil
import sys
from pathlib import Path

PODK = "const PODK0={orta:270000,min:220000,max:320000};"
BOSH, OXIR = "<!-- TOM3D BOSHI -->", "<!-- TOM3D OXIRI -->"


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    f = Path(sys.argv[1])
    asl = f.read_bytes().decode("utf-8")
    s = re.sub(r"\r?\n?" + re.escape(BOSH) + ".*?" + re.escape(OXIR), "", asl, flags=re.S)
    if "--olib" in sys.argv:
        f.write_bytes(s.encode("utf-8"))
        print("Olib tashlandi, eski 3D qaytdi.")
        return
    if "function wing3D(" not in s or "</body>" not in s:
        sys.exit("Bu kalkulyator fayli emas: ichida wing3D yoki </body> topilmadi. Hech narsa o'zgarmadi.")
    s, n = re.subn(r"const PODK0=\{[^}]*\};", PODK, s)
    if n != 1:
        print("Diqqat: podklyuch narxi topilmadi, uni admin bo'limida qo'lda yozing.")
    nusxa = f.with_name(f.name + ".eski")
    if not nusxa.exists():
        shutil.copy2(f, nusxa)
    js = Path(__file__).with_name("tom3d.js").read_text(encoding="utf-8")
    i = s.rindex("</body>")
    f.write_bytes((s[:i].rstrip("\r\n") + f"\n{BOSH}<script>\n{js}</script>{OXIR}\n" + s[i:]).encode("utf-8"))
    print(f"Tayyor. Asl nusxa: {nusxa.name}. Endi kalkulyator sahifasini yangilang.")


if __name__ == "__main__":
    main()
