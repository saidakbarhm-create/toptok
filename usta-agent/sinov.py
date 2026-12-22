"""Botni Telegramsiz sinash: python3 sinov.py. Soxta Telegram serveri bilan haqiqiy so'rovlar ham tekshiriladi."""
import json
import os
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer

import bot

OUT, SOAT, BLOK = [], [datetime(2026, 12, 22, 10, 0)], set()
bot.hozir = lambda: SOAT[0]
asl_tg = bot.tg


def soxta(usul, fayl=None, **k):
    if k.get("chat_id") in BLOK:
        return None
    OUT.append((usul, k, fayl))
    return {}


bot.tg = soxta
os.environ["RAHBAR_KODI"] = "maxfiy-kod-1"
bot.baza(":memory:")
R, S, S2, U, U2, X = 1, 2, 3, 4, 5, 6
n = [0]


def yoz(u, matn=None, **k):
    OUT.clear()
    bot.ishla({"message": {"chat": {"type": "private"}, "from": {"id": u, "first_name": "Ali"}, **({"text": matn} if matn else {}), **k}})


def tugmalar(u):
    return [b for m, k, _ in OUT if k.get("chat_id") == u for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r]


def bos(u, nom):
    """u ga oxirgi kelgan tugmalardan nomi mosini bosadi."""
    t = [b["callback_data"] for b in tugmalar(u) if nom in b["text"]]
    assert t, (nom, [b["text"] for b in tugmalar(u)], [k.get("text") for _, k, _ in OUT])
    bosdata(u, t[0])


def bosdata(u, d):
    OUT.clear()
    bot.ishla({"callback_query": {"id": "1", "from": {"id": u}, "data": d}})


def keldi(u, qism):
    t = [k.get("text", "") for m, k, _ in OUT if k.get("chat_id") == u]
    assert any(qism in x for x in t), (u, qism, t)


def yoq(u):
    assert not [1 for m, k, _ in OUT if k.get("chat_id") == u], u


# Ro'yxatdan o'tish
yoz(X, "/rahbar noto'g'ri"); keldi(X, "noto'g'ri")
yoz(R, "/rahbar maxfiy-kod-1"); keldi(R, "rahbar sifatida")
for i, ism, rol in ((S, "Sotuvchi Bir", "Sotuvchi"), (S2, "Sotuvchi Ikki", "Sotuvchi"), (U, "Usta <Karim>", "Usta"), (U2, "Usta Vali", "Usta")):
    yoz(i, "/start"); yoz(i, ism); keldi(R, "Yangi odam"); bos(R, rol); keldi(i, "Tasdiqlandi")
yoz(X, "/start"); yoz(X, "Begona"); bosdata(X, "h:30"); assert len(OUT) == 1      # tasdiqlanmagan odam
print("ro'yxat OK")

# Lid
yoz(S, "➕ Yangi lid"); yoz(S, "Anvar aka"); yoz(S, "123"); keldi(S, "to'liq emas"); yoz(S, "90 123 45 67")
yoz(S, location={"latitude": 41.3, "longitude": 69.2}); bos(S, "Izoh yo'q"); bos(S, "Karim")
keldi(U, "yangi lid"); keldi(U, "+998901234567"); keldi(U, "Usta &lt;Karim&gt;"); keldi(S, "ustaga yuborildi")
qabul = [b["callback_data"] for b in tugmalar(U) if "Qabul" in b["text"]][0]
bosdata(U2, qabul); keldi(U2, "eskirgan")                                          # boshqa usta
bosdata(S2, "k:1"); keldi(S2, "eskirgan")                                          # boshqa sotuvchi
SOAT[0] += timedelta(hours=3); OUT.clear(); bot.eslat(); keldi(U, "qabul qilinmadi"); keldi(S, "qabul qilmadi")
OUT.clear(); bot.eslat(); assert not OUT                                           # takror eslatmaydi
bosdata(U, qabul); keldi(S, "qabul qildi"); bos(U, "Ertaga"); keldi(S, "23.12.2026")
bosdata(U, qabul); keldi(U, "eskirgan")
# Ertasi kuni
SOAT[0] = datetime(2026, 12, 23, 9, 5); OUT.clear(); bot.eslat(); keldi(U, "mijozga borish")
SOAT[0] = datetime(2026, 12, 23, 19, 5); OUT.clear(); bot.eslat(); keldi(U, "bordingizmi")
bos(U, "Bormadim"); yoz(U, "Mashina buzildi"); bos(U, "Boshqa kuni"); yoz(U, "20.13"); keldi(U, "tushunmadim"); yoz(U, "24.12")
keldi(S, "Usta bormadi"); keldi(R, "Mashina buzildi")
SOAT[0] = datetime(2026, 12, 24, 15, 0)
bos(U, "Bordim"); yoz(U, "Dupi tom, 180 m2"); yoz(U, photo=[{"file_id": "kichik"}, {"file_id": "katta"}]); yoz(U, photo=[{"file_id": "ikki"}])
f = json.loads(bot.odam(U)["forma"]); assert f["d"]["rasm"] == ["katta", "ikki"]
bosdata(U, f"s:{f['n']}:{f['i']}:-"); eski = [b["callback_data"] for b in tugmalar(U)]
bos(U, "Ha, qildik"); bosdata(U, eski[0]); keldi(U, "eskirgan")
f = json.loads(bot.odam(U)["forma"]); assert bot.FORMA[f["f"]][f["i"]][0] == "shartnoma"
yoz(U, "bugun"); yoz(U, "45 mln"); bos(U, "Olmadim"); yoz(U, "26.12"); yoz(U, "28.12")
for x in ("Dagavor qilindi", "45 000 000 so'm", "26.12.2026", "28.12.2026", "180 m2"):
    keldi(S, x)
assert [k["photo"] for m, k, _ in OUT if m == "sendPhoto"] == ["katta", "ikki"]
bos(U, "Avans oldim"); yoz(U, "1200$"); keldi(S, "1 200 $")
SOAT[0] = datetime(2026, 12, 28, 9, 1); OUT.clear(); bot.eslat(); keldi(U, "ishni boshlash")
bos(U, "Anvar"); bos(U, "Ishni boshladim"); yoz(U, "5.01"); keldi(S, "05.01.2027")
SOAT[0] = datetime(2027, 1, 5, 9, 1); OUT.clear(); bot.eslat(); keldi(U, "tunukaga zakaz")
bos(U, "Anvar"); bos(U, "zakaz berish"); yoz(U, "Metallocherepitsa, antratsit"); yoz(U, "180 m2"); bos(U, "Tayyor"); yoz(U, "9.01"); bos(U, "Izoh yo'q")
keldi(S, "Zakaz №1"); keldi(S, "09.01.2027"); keldi(U, "sotuvchiga ketdi: Sotuvchi Bir"); keldi(R, "Zakaz №1"); yoq(S2)
bosdata(S2, "z:qabul:1"); keldi(S2, "eskirgan")
bosdata(S, "z:savol:1"); yoz(S, "RAL nechchi?"); keldi(U, "RAL nechchi?"); bos(U, "Javob"); yoz(U, "7016"); keldi(S, "7016")
bos(S, "Qabul qildim"); keldi(U, "qabul qildi"); bosdata(S, "z:yetkazildi:1"); keldi(U, "yetkazildi")
bosdata(U, "l:tugadi:1"); keldi(S, "Ish tugadi"); assert bot.lidi(1)["holat"] == "tugadi"
print("to'liq yo'l OK")

# Rahbar bergan lid, dublikat, ololmayman, boshqa usta, rad, o'ylayapti
def lid(mijoz, tel):
    yoz(R, "➕ Yangi lid"); yoz(R, mijoz); yoz(R, tel); yoz(R, "Chilonzor"); yoz(R, "=1+1"); bos(R, "Ikki"); bos(R, "Vali")
lid("Bobur", "901112233"); assert bot.lidi(2)["sotuvchi"] == S2
bos(U2, "Ololmayman"); yoz(U2, "Bandman"); keldi(S2, "Bandman"); bos(S2, "Boshqa ustaga"); bos(S2, "Karim"); keldi(U, "yangi lid"); keldi(U2, "boshqa ustaga berildi")
lid("Bobur 2", "+998 90 111 22 33"); keldi(R, "ochiq lid bor edi: №2")
bos(U2, "Qabul qildim"); bos(U2, "Bugun"); bos(U2, "Bordim"); yoz(U2, "Gaplashdik"); bos(U2, "Tayyor"); bos(U2, "Hali yo'q"); bos(U2, "Ertaga"); keldi(S2, "o'ylayapti")
bos(U2, "Natijani"); bos(U2, "Rad etdi"); yoz(U2, "Qimmat"); keldi(S2, "Qimmat"); assert bot.lidi(3)["holat"] == "rad"
yoz(S, "➕ Yangi lid"); yoz(S, "📋 Lidlar"); keldi(S, "bekor qilindi"); assert bot.odam(S)["forma"] is None
BLOK.add(U); yoz(S, "➕ Yangi lid"); yoz(S, "Test"); yoz(S, "935556677"); yoz(S, "Uy"); bos(S, "Izoh"); bos(S, "Karim"); keldi(S, "yetib bormadi"); BLOK.clear()
lid("Poyga", "977778899"); i = bot.bir("select max(id) m from lid")["m"]
bos(U2, "Ololmayman"); bosdata(R, f"l:ustaga:{i}"); bos(R, "Karim"); yoz(U2, "Kech qoldim"); keldi(U2, "saqlanmadi"); assert bot.lidi(i)["holat"] == "yangi"
print("boshqa yo'llar OK")

yoz(R, "📊 Hisobot"); bos(R, "30 kun"); h = OUT[-1][1]["text"]
for x in ("Dagavor: 1 (45 000 000 so'm)", "Avans: 1 200 $", "bormadi: 1", "tugatdi: 1"):
    assert x in h, h
bosdata(R, "h:csv"); assert "'=1+1" not in OUT[-1][2][1].decode() and b"Anvar" in OUT[-1][2][1]
bosdata(U, "h:30"); assert len(OUT) == 1
yoz(R, "👥 Xodimlar"); bos(R, "Vali"); bos(R, "Ruxsatni"); keldi(R, "ruxsat olindi"); yoz(U2, "📋 Ishlarim"); keldi(U2, "ruxsat berilmagan")
for a, b in (("12,5 mln", "12 500 000 so'm"), ("3 500 $", "3 500 $"), ("12.500.000", "12 500 000 so'm"), ("500 ming", "500 000 so'm"), ("yo'q", None), ("0", None)):
    assert bot.pul_oqi(a) == b, (a, bot.pul_oqi(a))
assert bot.sana_oqi("3.1.27") is None and bot.sana_oqi("31.02") is None and bot.sana_oqi("10.02") == "2027-02-10"
print("hisobot va kiritish OK")

# Haqiqiy HTTP: getUpdates -> javob, hujjat yuborish, 403
KELDI = []


class H(BaseHTTPRequestHandler):
    def do_POST(s):
        b = s.rfile.read(int(s.headers["Content-Length"]))
        KELDI.append((s.path, b))
        kod = 403 if b"999" in b else 200
        s.send_response(kod); s.end_headers()
        s.wfile.write(json.dumps({"ok": kod == 200, "description": "blocked", "result": {"username": "sinov"}}).encode())

    def log_message(s, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(TG_API=f"http://127.0.0.1:{srv.server_port}", BOT_TOKEN="1:sinov", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
bot.tg = asl_tg
assert bot.tg("getMe")["username"] == "sinov" and bot.ayt(5, "salom") and not bot.ayt(999, "salom")
bot.tg("sendDocument", fayl=bot.csv_fayl(), chat_id=5); assert b'filename="lidlar_' in KELDI[-1][1] and b"Anvar" in KELDI[-1][1]
print("HTTP OK\nHammasi o'tdi")
