"""MASTER Tom Markazi: ustalar uchun Telegram agent.

Sotuvchi lid beradi -> usta qabul qiladi -> boradi -> hisobot va dagavor -> ish -> tunuka zakazi sotuvchiga.
Faqat Python (3.9+) kerak, qo'shimcha kutubxona yo'q. Sozlama: .env fayl (namuna: .env.namuna).
"""
import csv
import html
import io
import json
import os
import random
import re
import sqlite3
import sys
import time
import traceback
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

BU = os.path.dirname(os.path.abspath(__file__))
TZ = timezone(timedelta(hours=5))               # Toshkent
QABUL_SOAT, ERTA, KECH, YAKUN = 2, 9, 19, 20    # eslatma sozlamalari (soat)


def env():
    p = os.path.join(BU, ".env")
    if os.path.exists(p):
        for q in open(p, encoding="utf-8-sig"):
            if "=" in q and not q.lstrip().startswith("#"):
                k, v = q.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


hozir = lambda: datetime.now(TZ).replace(tzinfo=None)
bugun = lambda: hozir().date()
e = lambda s: html.escape(str(s if s is not None else ""), quote=False)

# ---------- Baza ----------
db = None
JADVAL = """
create table if not exists odam(id integer primary key, ism text, rol text, forma text);
create table if not exists lid(id integer primary key autoincrement, mijoz text, tel text, manzil text, lat real, lon real,
  izoh text, sotuvchi integer, usta integer, holat text, borish text, hisobot text, keyin text, shartnoma text, summa text,
  avans text, avans_sana text, boshlash text, zakaz_sana text, sabab text, yaratildi text);
create table if not exists zakaz(id integer primary key autoincrement, lid integer, mahsulot text, olcham text, rasm text,
  muddat text, izoh text, holat text, vaqt text);
create table if not exists tarix(lid integer, usta integer, kim integer, kod text, matn text, vaqt text);
create table if not exists eslatma(kalit text primary key);
"""


def baza(yol):
    global db
    db = sqlite3.connect(yol)
    db.row_factory = sqlite3.Row
    db.executescript(JADVAL)


def q(sql, *a):
    r = db.execute(sql, a)
    rows = r.fetchall()
    db.commit()
    return rows


bir = lambda sql, *a: next(iter(q(sql, *a)), None)
odam = lambda i: bir("select * from odam where id=?", i)
lidi = lambda i: bir("select * from lid where id=?", i)
ism = lambda i: (odam(i) or {"ism": "?"})["ism"] if i else "?"
rollar = lambda r: q("select * from odam where rol=? order by ism", r)


def yoz(i, **k):
    q(f"update lid set {','.join(x + '=?' for x in k)} where id=?", *k.values(), i)


def tarix(L, kim, kod, matn=""):
    q("insert into tarix values(?,?,?,?,?,?)", L["id"], L["usta"], kim, kod, matn, hozir().isoformat(" ", "seconds"))


def bir_marta(kalit):
    try:
        q("insert into eslatma values(?)", kalit)
        return True
    except sqlite3.IntegrityError:
        return False


# ---------- Telegram ----------
def tg(usul, fayl=None, **k):
    url = f"{os.environ.get('TG_API', 'https://api.telegram.org')}/bot{os.environ['BOT_TOKEN']}/{usul}"
    if fayl:
        b = "----master" + str(random.random())[2:]
        d = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode() for n, v in k.items())
        d += f'--{b}\r\nContent-Disposition: form-data; name="document"; filename="{fayl[0]}"\r\n\r\n'.encode() + fayl[1] + f"\r\n--{b}--\r\n".encode()
        h = {"Content-Type": f"multipart/form-data; boundary={b}"}
    else:
        d, h = json.dumps(k).encode(), {"Content-Type": "application/json"}
    for urinish in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, d, h), timeout=70) as r:
                return json.load(r)["result"]
        except urllib.error.HTTPError as x:
            j = json.loads(x.read() or b"{}")
            if x.code == 429:
                time.sleep(j.get("parameters", {}).get("retry_after", 3))
                continue
            print(hozir(), usul, x.code, j.get("description"), flush=True)
            if usul == "getUpdates":
                raise
            return None
        except OSError:
            if usul == "getUpdates":
                raise
            time.sleep(2)
    print(hozir(), usul, "yuborilmadi", flush=True)


def tugma(qatorlar):
    return {"inline_keyboard": [[{"text": t, "callback_data": c} for t, c in r] for r in qatorlar]}


MENYU = {"rahbar": [["➕ Yangi lid", "📋 Lidlar"], ["📊 Hisobot", "👥 Xodimlar"]],
         "sotuvchi": [["➕ Yangi lid", "📋 Lidlar"], ["🧾 Zakazlar"]],
         "usta": [["📋 Ishlarim", "📅 Bugun"]]}


def ayt(kimga, matn, tugmalar=None, menyu=None):
    k = {"chat_id": kimga, "text": matn[:4000], "parse_mode": "HTML", "link_preview_options": {"is_disabled": True}}
    if tugmalar:
        k["reply_markup"] = tugma(tugmalar)
    elif menyu:
        k["reply_markup"] = {"keyboard": [[{"text": t} for t in r] for r in MENYU[menyu]], "resize_keyboard": True}
    return tg("sendMessage", **k) is not None


def rasmlar(kimga, royxat):
    for f in json.loads(royxat or "[]"):
        tg("sendPhoto", chat_id=kimga, photo=f)


def rahbarlarga(matn, tugmalar=None, bundan=None):
    for r in rollar("rahbar"):
        if r["id"] != bundan:
            ayt(r["id"], matn, tugmalar)


# ---------- Sana, pul, telefon ----------
KUN = ["du", "se", "chor", "pay", "ju", "shan", "yak"]


def sana(s):
    return f"{s[8:10]}.{s[5:7]}.{s[:4]}" if s else "—"


def sana_oqi(m, otgan=False):
    m = m.strip().lower()
    t = bugun()
    if m in ("bugun", "ertaga", "indin"):
        return (t + timedelta(days=["bugun", "ertaga", "indin"].index(m))).isoformat()
    x = re.fullmatch(r"(\d{1,2})[./\- ](\d{1,2})(?:[./\- ](\d{4}|\d{2}))?", m)
    if not x:
        return None
    k, o, y = int(x[1]), int(x[2]), x[3]
    try:
        d = date(int(y) + (2000 if len(y) == 2 else 0) if y else t.year, o, k)
        if not y and not otgan and d < t:
            d = date(t.year + 1, o, k)
    except ValueError:
        return None
    if (d < t and not otgan) or abs((d - t).days) > 400:
        return None
    return d.isoformat()


def pul_oqi(m):
    """'12 mln', '12 500 000', '1200$' -> '12 000 000 so'm' yoki '1 200 $'."""
    m = m.lower().replace("\xa0", " ")
    v = "$" if re.search(r"\$|dollar|usd|y\.?e\.?\b", m) else "so'm"
    x = re.search(r"\d[\d .,]*", m)
    if not x:
        return None
    s, dav = x[0].strip(" .,"), m[x.end():]
    mln, ming = re.search(r"mln|million|млн", dav), re.search(r"ming|тыс", dav)
    if mln or ming:
        try:
            n = float(s.replace(" ", "").replace(",", ".")) * (1e6 if mln else 1e3)
        except ValueError:
            return None
    else:
        n = float(re.sub(r"\D", "", s))
    n = round(n)
    return f"{n:,}".replace(",", " ") + " " + v if n > 0 else None


def tel_oqi(m):
    r = re.sub(r"\D", "", m)
    if len(r) == 9:
        r = "998" + r
    return "+" + r if 11 <= len(r) <= 15 else None


# ---------- Formalar (savollar ketma-ketligi) ----------
# (maydon, savol, tur, qo'shimcha). tur: matn | tel | pul | sana | tanlov | rasm | manzil
odamlar = lambda r: lambda d: [(x["ism"], str(x["id"])) for x in rollar(r)]
DAGAVOR = [
    ("dagavor", "Dagavor qildingizmi?", "tanlov", {"v": [("✅ Ha, qildik", "ha"), ("🤔 Hali yo'q, o'ylayapti", "keyin"), ("❌ Rad etdi", "rad")]}),
    ("shartnoma", "Dagavor qaysi sanaga qilindi?", "sana", {"agar": ("dagavor", "ha"), "otgan": True}),
    ("summa", "Dagavor summasi qancha? Masalan: <b>45 mln</b> yoki <b>3500$</b>", "pul", {"agar": ("dagavor", "ha")}),
    ("avans_bor", "Avans oldingizmi?", "tanlov", {"agar": ("dagavor", "ha"), "v": [("✅ Oldim", "ha"), ("❌ Olmadim", "yoq")]}),
    ("avans", "Qancha avans oldingiz?", "pul", {"agar": ("avans_bor", "ha")}),
    ("avans_sana", "Mijoz avansni qachon beradi?", "sana", {"agar": ("avans_bor", "yoq")}),
    ("boshlash", "Ishni qaysi kuni boshlaysiz?", "sana", {"agar": ("dagavor", "ha")}),
    ("keyin", "Mijoz bilan qachon qayta gaplashasiz?", "sana", {"agar": ("dagavor", "keyin")}),
    ("sabab", "Mijoz nega rad etdi?", "matn", {"agar": ("dagavor", "rad")}),
]
FORMA = {
    "lid": [("mijoz", "Mijozning ismi?", "matn", {}), ("tel", "Telefon raqami? Masalan: 90 123 45 67", "tel", {}),
            ("manzil", "Manzili? Yozing yoki lokatsiya yuboring.", "manzil", {}),
            ("izoh", "Usta bilishi kerak bo'lgan izoh bormi?", "matn", {"ixtiyoriy": True}),
            ("sotuvchi", "Qaysi sotuvchining lidi? Tunuka zakazi shunga boradi.", "tanlov", {"v": odamlar("sotuvchi"), "agar": ("rahbar", "ha")}),
            ("usta", "Qaysi ustaga beramiz?", "tanlov", {"v": odamlar("usta")})],
    "ustaga": [("usta", "Qaysi ustaga beramiz?", "tanlov", {"v": odamlar("usta")})],
    "ololmayman": [("sabab", "Nega ololmaysiz? Qisqa yozing.", "matn", {})],
    "borish": [("borish", "Mijozga telefon qilib kelishing. Uyiga qaysi kuni borasiz?", "sana", {})],
    "hisobot": [("hisobot", "Mijoz bilan nima gaplashdingiz? Tom turi, o'lchami, mijoz nima xohlashini yozing.", "matn", {}),
                ("rasm", "Uy yoki o'lcham suratini yuboring (bir nechta bo'lsa ham mayli), keyin «Tayyor»ni bosing.", "rasm", {})] + DAGAVOR,
    "dagavor": DAGAVOR,
    "bormadim": [("sabab", "Nega bormadingiz?", "matn", {}),
                 ("yana", "Endi nima qilamiz?", "tanlov", {"v": [("📅 Boshqa kuni boraman", "ha"), ("❌ Mijoz rad etdi", "rad")]}),
                 ("borish", "Qaysi kuni borasiz?", "sana", {"agar": ("yana", "ha")})],
    "avans": [("avans", "Qancha avans oldingiz?", "pul", {})],
    "boshladim": [("zakaz_sana", "Yaxshi! Tunukaga qaysi kuni zakaz berasiz? Shu kuni eslataman.", "sana", {})],
    "zakaz": [("mahsulot", "Nima kerak? Tunuka turi, rangi va qo'shimchalari. Masalan: <i>metallocherepitsa, antratsit, konyok 14 m</i>", "matn", {}),
              ("olcham", "O'lchami? Necha m² yoki listlar uzunligi va soni.", "matn", {}),
              ("rasm", "Chizma yoki daftar suratini yuboring, keyin «Tayyor»ni bosing.", "rasm", {}),
              ("muddat", "Obyektga qaysi kunga kerak?", "sana", {}),
              ("izoh", "Sotuvchiga izoh bormi?", "matn", {"ixtiyoriy": True})],
    "savol": [("savol", "Savolingizni yozing, ustaga yuboraman.", "matn", {})],
    "javob": [("javob", "Javobingizni yozing, sotuvchiga yuboraman.", "matn", {})],
}


def forma_och(u, nom, bog=None, **d):
    f = {"f": nom, "bog": bog, "i": -1, "n": random.randint(1000, 9999), "d": d}
    keyingi(u, f)


def saqla(u, f):
    q("update odam set forma=? where id=?", json.dumps(f) if f else None, u)


def keyingi(u, f):
    S = FORMA[f["f"]]
    f["i"] += 1
    while f["i"] < len(S):
        shart = S[f["i"]][3].get("agar")
        if not shart or f["d"].get(shart[0]) == shart[1]:
            break
        f["i"] += 1
    if f["i"] == len(S):
        saqla(u, None)
        if f["f"] in RUXSAT:                    # yozayotganda lid o'zgarib qolmaganmi
            L = lidi(f["bog"])
            if L["holat"] not in RUXSAT[f["f"]] or (f["f"] != "ustaga" and L["usta"] != u):
                return ayt(u, "Bu orada lid o'zgardi yoki boshqa ustaga berildi, yozuv saqlanmadi.")
        return TUGADI[f["f"]](u, f["bog"], f["d"])
    saqla(u, f)
    sora(u, f)


def sora(u, f):
    nom, savol, tur, x = FORMA[f["f"]][f["i"]]
    p = f"s:{f['n']}:{f['i']}:"
    T = []
    if tur == "sana":
        t = bugun()
        k = [t - timedelta(days=i) for i in range(3)] if x.get("otgan") else [t + timedelta(days=i) for i in range(9)]
        nomi = lambda d: {0: "Bugun", 1: "Ertaga", -1: "Kecha"}.get((d - t).days, f"{d:%d.%m} {KUN[d.weekday()]}")
        T = [[(nomi(d), p + d.isoformat()) for d in k[i:i + 3]] for i in range(0, len(k), 3)]
        savol += "\nTugmani bosing yoki yozing: <b>25.12</b>"
    elif tur == "tanlov":
        v = x["v"](f["d"]) if callable(x["v"]) else x["v"]
        if not v:
            saqla(u, None)
            return ayt(u, "Ro'yxatda hali odam yo'q. Avval rahbar usta va sotuvchini tasdiqlashi kerak.")
        T = [[(a, p + b)] for a, b in v]
    elif tur == "rasm":
        T = [[("Tayyor / surat yo'q", p + "-")]]
    elif x.get("ixtiyoriy"):
        T = [[("Izoh yo'q", p + "-")]]
    ayt(u, savol, T + [[("✖️ Bekor qilish", p + "x")]])


def forma_qabul(u, f, m=None, tugma_v=None):
    """Matnli xabar (m) yoki tugma (tugma_v) javobini tekshirib, keyingi savolga o'tadi."""
    nom, _, tur, x = FORMA[f["f"]][f["i"]]
    d, matn = f["d"], ((m or {}).get("text") or (m or {}).get("caption") or "").strip()
    if tugma_v == "x":
        saqla(u, None)
        return ayt(u, "Bekor qilindi. Hech narsa saqlanmadi.")
    if tur == "rasm":
        if m and m.get("photo"):
            d.setdefault("rasm", []).append(m["photo"][-1]["file_id"])
            d["rasm"] = d["rasm"][:10]
            return saqla(u, f)
        if tugma_v != "-":
            return ayt(u, "Surat yuboring yoki yuqoridagi «Tayyor» tugmasini bosing.")
        return keyingi(u, f)
    v = None
    if tugma_v == "-" and x.get("ixtiyoriy"):
        v = ""
    elif tur == "tanlov":
        joiz = x["v"](d) if callable(x["v"]) else x["v"]
        v = tugma_v if tugma_v in [b for _, b in joiz] else None
        xato = "Yuqoridagi tugmalardan birini bosing."
    elif tur == "sana":
        v = tugma_v or sana_oqi(matn, x.get("otgan"))
        xato = "Sanani tushunmadim yoki u o'tib ketgan. Shunday yozing: <b>25.12</b>"
    elif tur == "pul":
        v = pul_oqi(matn)
        xato = "Summani tushunmadim. Shunday yozing: <b>45 mln</b> yoki <b>3500$</b>"
    elif tur == "tel":
        v = tel_oqi((m or {}).get("contact", {}).get("phone_number") or matn)
        xato = "Raqam to'liq emas. Shunday yozing: <b>90 123 45 67</b>"
    else:
        lok = (m or {}).get("location")
        if tur == "manzil" and lok:
            d["lat"], d["lon"], v = lok["latitude"], lok["longitude"], matn or "Lokatsiya"
        else:
            v = matn[:900] or None
        xato = "Matn bilan yozib yuboring."
    if v is None:
        return ayt(u, xato)
    d[nom] = v
    keyingi(u, f)


# ---------- Lid kartasi ----------
HOLAT = {"yangi": "🆕 Usta hali qabul qilmadi", "qaytdi": "↩️ Usta ololmadi", "qabul": "👍 Qabul qilindi, borish kuni yo'q",
         "reja": "📅 Borishi rejada", "oylayapti": "🤔 Mijoz o'ylayapti", "dagavor": "📝 Dagavor qilingan", "ishda": "🔨 Ish ketyapti",
         "zakaz": "🧾 Tunuka zakaz qilingan", "tugadi": "✅ Ish tugadi", "rad": "❌ Rad etilgan"}
FAOL = "holat not in ('tugadi','rad')"


def karta(L):
    m = [f"<b>Lid №{L['id']}: {e(L['mijoz'])}</b>", HOLAT[L["holat"]], "", f"📞 {e(L['tel'])}", f"📍 {e(L['manzil'])}"]
    if L["lat"]:
        m.append(f"https://maps.google.com/?q={L['lat']},{L['lon']}")
    if L["izoh"]:
        m.append(f"💬 {e(L['izoh'])}")
    m += ["", f"Usta: {e(ism(L['usta']))}", f"Sotuvchi: {e(ism(L['sotuvchi']))}"]
    for k, n in (("borish", "Borish kuni"), ("keyin", "Qayta gaplashish"), ("shartnoma", "Dagavor"), ("avans_sana", "Avans beradigan kuni"),
                 ("boshlash", "Ish boshlanadi"), ("zakaz_sana", "Tunukaga zakaz kuni")):
        if L[k]:
            m.append(f"{n}: {sana(L[k])}")
    for k, n in (("summa", "Summa"), ("avans", "Avans"), ("hisobot", "Hisobot"), ("sabab", "Sabab")):
        if L[k]:
            m.append(f"{n}: {e(L[k])}")
    if L["summa"] and not L["avans"]:
        m.append("Avans: olinmagan")
    return "\n".join(m)


def amallar(L, u):
    i, h, r = L["id"], L["holat"], odam(u)["rol"]
    b = lambda t, k: [(t, f"l:{k}:{i}")]
    if L["usta"] == u and r == "usta":
        T = {"yangi": [[*b("✅ Qabul qildim", "qabul"), *b("❌ Ololmayman", "ololmayman")]], "qabul": [b("📅 Borish kunini belgilash", "borish")],
             "reja": [[*b("✅ Bordim", "hisobot"), *b("❌ Bormadim", "bormadim")], b("📅 Kunni o'zgartirish", "borish")],
             "oylayapti": [b("📝 Natijani yozish", "dagavor"), b("📅 Yana boraman", "borish")],
             "dagavor": [b("🔨 Ishni boshladim", "boshladim")], "ishda": [b("🧾 Tunukaga zakaz berish", "zakaz"), b("✅ Ish tugadi", "tugadi")],
             "zakaz": [b("🧾 Yana zakaz berish", "zakaz"), b("✅ Ish tugadi", "tugadi")]}.get(h, [])
        if h in ("dagavor", "ishda", "zakaz") and not L["avans"]:
            T.append(b("💵 Avans oldim", "avans"))
        return T
    if h in ("yangi", "qaytdi", "qabul", "reja", "oylayapti") and (r == "rahbar" or L["sotuvchi"] == u):
        return [b("🔁 Boshqa ustaga berish", "ustaga")]
    return []


def xabar(L, matn, bundan=None):
    """Lid bo'yicha yangilik: sotuvchi va rahbarlarga."""
    kim = {L["sotuvchi"]} | {r["id"] for r in rollar("rahbar")}
    for k in kim - {bundan, None}:
        ayt(k, f"{matn}\n\n<b>№{L['id']} {e(L['mijoz'])}</b>, usta {e(ism(L['usta']))}", [[("Lidni ochish", f"k:{L['id']}")]])


def ustaga_ber(u, L):
    if ayt(L["usta"], "🔔 <b>Sizga yangi lid!</b>\n\n" + karta(L), amallar(L, L["usta"])):
        if L["lat"]:
            tg("sendLocation", chat_id=L["usta"], latitude=L["lat"], longitude=L["lon"])
        ayt(u, f"Lid №{L['id']} ustaga yuborildi: {e(ism(L['usta']))}. {QABUL_SOAT} soatda qabul qilmasa, xabar beraman.")
    else:
        ayt(u, f"⚠️ Lid №{L['id']} saqlandi, lekin ustaga yetib bormadi (botni bloklagan bo'lishi mumkin).", amallar(L, u))


# ---------- Forma tugagach ----------
def t_lid(u, _, d):
    bor = bir("select id from lid where tel=? and " + FAOL, d["tel"])
    r = db.execute("insert into lid(mijoz,tel,manzil,lat,lon,izoh,sotuvchi,usta,holat,yaratildi) values(?,?,?,?,?,?,?,?,'yangi',?)",
                   (d["mijoz"], d["tel"], d["manzil"], d.get("lat"), d.get("lon"), d["izoh"], int(d.get("sotuvchi") or u), int(d["usta"]), hozir().isoformat(" ", "seconds")))
    db.commit()
    L = lidi(r.lastrowid)
    tarix(L, u, "berildi")
    if bor:
        ayt(u, f"⚠️ Bu raqam bilan ochiq lid bor edi: №{bor['id']}. Ikkalasini tekshiring.", [[("Eskisini ochish", f"k:{bor['id']}")]])
    ustaga_ber(u, L)


def t_ustaga(u, i, d):
    eski = lidi(i)
    yoz(i, usta=int(d["usta"]), holat="yangi", borish=None, keyin=None, sabab=None, yaratildi=hozir().isoformat(" ", "seconds"))
    L = lidi(i)
    tarix(L, u, "berildi")
    q("delete from eslatma where kalit like ?", f"qabul:{i}:%")
    if eski["usta"] != L["usta"]:
        ayt(eski["usta"], f"Lid №{i} ({e(L['mijoz'])}) boshqa ustaga berildi.")
    ustaga_ber(u, L)


def t_ololmayman(u, i, d):
    yoz(i, holat="qaytdi", sabab=d["sabab"])
    L = lidi(i)
    tarix(L, u, "qaytardi", d["sabab"])
    ayt(u, "Tushunarli, sotuvchiga aytdim.")
    for k in {L["sotuvchi"]} | {r["id"] for r in rollar("rahbar")}:
        ayt(k, f"↩️ {e(ism(u))} lidni ololmadi: {e(d['sabab'])}\n\n" + karta(L), amallar(L, k))


def t_borish(u, i, d):
    yoz(i, holat="reja", borish=d["borish"], keyin=None)
    L = lidi(i)
    tarix(L, u, "reja", d["borish"])
    ayt(u, f"Belgilandi: {sana(d['borish'])}. O'sha kuni ertalab eslataman. Borib kelgach, shu yerda belgilang.", amallar(L, u))
    xabar(L, f"📅 Usta mijozga {sana(d['borish'])} kuni boradi.", u)


def dagavor_yoz(u, i, d, bosh):
    x = d["dagavor"]
    if x == "ha":
        yoz(i, holat="dagavor", keyin=None, sabab=None, **{k: d.get(k) for k in ("shartnoma", "summa", "avans", "avans_sana", "boshlash")})
        L = lidi(i)
        tarix(L, u, "dagavor", d["summa"])
        if d.get("avans"):
            tarix(L, u, "avans", d["avans"])
        m = (f"📝 <b>Dagavor qilindi!</b>\nSana: {sana(d['shartnoma'])}\nSumma: {e(d['summa'])}\n"
             + (f"Avans: {e(d['avans'])}" if d.get("avans") else f"Avans olinmadi, {sana(d['avans_sana'])} kuni beradi") + f"\nIsh boshlanadi: {sana(d['boshlash'])}")
        javob = f"Zo'r! Ish boshlanadigan kuni ({sana(d['boshlash'])}) eslataman."
    elif x == "keyin":
        yoz(i, holat="oylayapti", keyin=d["keyin"])
        L = lidi(i)
        tarix(L, u, "oylayapti", d["keyin"])
        m, javob = f"🤔 Mijoz o'ylayapti. Usta {sana(d['keyin'])} kuni qayta gaplashadi.", f"Yozib qo'ydim. {sana(d['keyin'])} kuni eslataman."
    else:
        yoz(i, holat="rad", sabab=d["sabab"], keyin=None)
        L = lidi(i)
        tarix(L, u, "rad", d["sabab"])
        m, javob = f"❌ Mijoz rad etdi: {e(d['sabab'])}", "Yozib qo'ydim, lid yopildi."
    ayt(u, javob, amallar(L, u))
    xabar(L, bosh + m, u)
    return L


def t_hisobot(u, i, d):
    yoz(i, hisobot=d["hisobot"])
    tarix(lidi(i), u, "bordi", d["hisobot"])
    L = dagavor_yoz(u, i, d, f"✅ <b>Usta mijozga bordi</b>\n{e(d['hisobot'])}\n\n")
    if d.get("rasm"):
        rasmlar(L["sotuvchi"], json.dumps(d["rasm"]))


def t_dagavor(u, i, d):
    dagavor_yoz(u, i, d, "")


def t_bormadim(u, i, d):
    L = lidi(i)
    tarix(L, u, "bormadi", d["sabab"])
    if d["yana"] == "ha":
        yoz(i, borish=d["borish"])
        ayt(u, f"Yangi kun: {sana(d['borish'])}. Eslataman.", amallar(lidi(i), u))
        m = f"⚠️ Usta bormadi: {e(d['sabab'])}\nYangi kun: {sana(d['borish'])}"
    else:
        yoz(i, holat="rad", sabab=d["sabab"])
        tarix(L, u, "rad", d["sabab"])
        ayt(u, "Yozib qo'ydim, lid yopildi.")
        m = f"❌ Usta bormadi, mijoz rad etdi: {e(d['sabab'])}"
    xabar(lidi(i), m, u)


def t_avans(u, i, d):
    yoz(i, avans=d["avans"], avans_sana=None)
    L = lidi(i)
    tarix(L, u, "avans", d["avans"])
    ayt(u, "Yozib qo'ydim.", amallar(L, u))
    xabar(L, f"💵 Avans olindi: {e(d['avans'])}", u)


def t_boshladim(u, i, d):
    yoz(i, holat="ishda", zakaz_sana=d["zakaz_sana"])
    L = lidi(i)
    tarix(L, u, "boshladi")
    ayt(u, f"Omad! {sana(d['zakaz_sana'])} kuni tunuka zakazini eslataman. Oldinroq tayyor bo'lsa, tugmani bosing.", amallar(L, u))
    xabar(L, f"🔨 Ish boshlandi. Tunukaga zakaz taxminan {sana(d['zakaz_sana'])} kuni keladi.", u)


def zakaz_matn(Z, L):
    return (f"🧾 <b>Zakaz №{Z['id']}</b>, muddati <b>{sana(Z['muddat'])}</b>\n\n{e(Z['mahsulot'])}\nO'lcham: {e(Z['olcham'])}"
            + (f"\nIzoh: {e(Z['izoh'])}" if Z["izoh"] else "") + f"\n\nMijoz: {e(L['mijoz'])}, {e(L['tel'])}\nManzil: {e(L['manzil'])}\nUsta: {e(ism(L['usta']))}"
            + {"yangi": "\n\n🆕 Sotuvchi hali qabul qilmadi", "qabul": "\n\n👍 Sotuvchi qabul qildi", "yetkazildi": "\n\n🚚 Yetkazildi"}[Z["holat"]])


def zakaz_tugma(Z):
    i, sv = Z["id"], [("❓ Ustaga savol", f"z:savol:{Z['id']}")]
    return {"yangi": [[("✅ Qabul qildim", f"z:qabul:{i}")], sv], "qabul": [[("🚚 Yetkazildi", f"z:yetkazildi:{i}")], sv]}.get(Z["holat"], [])


def t_zakaz(u, i, d):
    r = db.execute("insert into zakaz(lid,mahsulot,olcham,rasm,muddat,izoh,holat,vaqt) values(?,?,?,?,?,?,'yangi',?)",
                   (i, d["mahsulot"], d["olcham"], json.dumps(d.get("rasm", [])), d["muddat"], d["izoh"], hozir().isoformat(" ", "seconds")))
    yoz(i, holat="zakaz")
    L, Z = lidi(i), bir("select * from zakaz where id=?", r.lastrowid)
    tarix(L, u, "zakaz", d["mahsulot"])
    if ayt(L["sotuvchi"], zakaz_matn(Z, L), zakaz_tugma(Z)):
        rasmlar(L["sotuvchi"], Z["rasm"])
        ayt(u, f"Zakaz №{Z['id']} sotuvchiga ketdi: {e(ism(L['sotuvchi']))}. Qabul qilsa, xabar beraman.", amallar(L, u))
    else:
        ayt(u, f"⚠️ Zakaz №{Z['id']} saqlandi, lekin sotuvchiga yetib bormadi. O'zingiz ham qo'ng'iroq qiling.")
    rahbarlarga(zakaz_matn(Z, L), None, L["sotuvchi"])


def t_savol(u, zi, d):
    Z = bir("select * from zakaz where id=?", zi)
    ayt(lidi(Z["lid"])["usta"], f"❓ Zakaz №{zi} bo'yicha sotuvchi so'rayapti:\n\n{e(d['savol'])}", [[("✍️ Javob berish", f"z:javob:{zi}")]])
    ayt(u, "Savol ustaga yuborildi.")


def t_javob(u, zi, d):
    Z = bir("select * from zakaz where id=?", zi)
    ayt(lidi(Z["lid"])["sotuvchi"], f"✍️ Zakaz №{zi}, usta javobi:\n\n{e(d['javob'])}", zakaz_tugma(Z))
    ayt(u, "Javob sotuvchiga yuborildi.")


TUGADI = {k: globals()["t_" + k] for k in FORMA}
RUXSAT = {"ololmayman": ("yangi",), "borish": ("qabul", "reja", "oylayapti"), "hisobot": ("reja",), "bormadim": ("reja",), "dagavor": ("oylayapti",),
          "avans": ("dagavor", "ishda", "zakaz"), "boshladim": ("dagavor",), "zakaz": ("ishda", "zakaz"), "qabul": ("yangi",), "tugadi": ("ishda", "zakaz"),
          "ustaga": ("yangi", "qaytdi", "qabul", "reja", "oylayapti")}


# ---------- Ro'yxat va hisobot ----------
def royxat(u, faqat_bugun=False):
    r = odam(u)["rol"]
    shart, a = {"rahbar": ("1", ()), "sotuvchi": ("sotuvchi=?", (u,)), "usta": ("usta=? and holat!='qaytdi'", (u,))}[r]
    X = q(f"select * from lid where {FAOL} and {shart} order by id desc limit 60", *a)
    if faqat_bugun:
        X = [L for L in X if ish_bugun(L)]
        if not X:
            return ayt(u, "Bugunga ish yo'q.")
        return ayt(u, "📅 <b>Bugungi ishlar</b>\n\n" + "\n".join(f"№{L['id']} {e(L['mijoz'])}: {ish_bugun(L)}" for L in X), [[(f"№{L['id']} {L['mijoz']}"[:40], f"k:{L['id']}")] for L in X])
    if not X:
        return ayt(u, "Ochiq lid yo'q.")
    ayt(u, f"<b>Ochiq lidlar: {len(X)} ta</b>", [[(f"{HOLAT[L['holat']].split()[0]} №{L['id']} {L['mijoz']}"[:44], f"k:{L['id']}")] for L in X])


def ish_bugun(L):
    t, h = bugun().isoformat(), L["holat"]
    kech = lambda s: "" if s == t else f" (muddati {sana(s)} edi)"
    if h == "yangi":
        return "lidni qabul qiling"
    if h == "qabul":
        return "borish kunini belgilang"
    if h == "reja" and L["borish"] <= t:
        return "mijozga borish" + kech(L["borish"])
    if h == "oylayapti" and L["keyin"] <= t:
        return "mijoz bilan qayta gaplashish" + kech(L["keyin"])
    if h == "dagavor" and L["boshlash"] <= t:
        return "ishni boshlash" + kech(L["boshlash"])
    if h == "ishda" and L["zakaz_sana"] <= t:
        return "tunukaga zakaz berish" + kech(L["zakaz_sana"])
    if h in ("dagavor", "ishda", "zakaz") and not L["avans"] and L["avans_sana"] and L["avans_sana"] <= t:
        return "avansni olish" + kech(L["avans_sana"])


def jami_pul(royx):
    s = {}
    for p in royx:
        n, v = p.rsplit(" ", 1)
        s[v] = s.get(v, 0) + int(n.replace(" ", ""))
    return " + ".join(f"{n:,}".replace(",", " ") + " " + v for v, n in s.items())


def hisobot(kun):
    dan = (bugun() - timedelta(days=kun - 1)).isoformat()
    m = [f"📊 <b>Ustalar hisoboti</b>, {sana(dan)} – {sana(bugun().isoformat())}"]
    for o in rollar("usta"):
        T = q("select * from tarix where usta=? and vaqt>=?", o["id"], dan)
        n = lambda k: len({x["lid"] for x in T if x["kod"] == k})
        pul = lambda k: jami_pul([x["matn"] for x in T if x["kod"] == k])
        och = bir(f"select count(*) c from lid where usta=? and {FAOL} and holat!='qaytdi'", o["id"])["c"]
        kech = sum("muddati" in (ish_bugun(L) or "") for L in q(f"select * from lid where usta=? and {FAOL}", o["id"]))
        m.append(f"\n<b>{e(o['ism'])}</b>\nLid berildi: {n('berildi')}, qaytardi: {n('qaytardi')}\nBordi: {n('bordi')}, bormadi: {n('bormadi')}\n"
                 f"Dagavor: {n('dagavor')}" + (f" ({pul('dagavor')})" if n("dagavor") else "") + f", rad: {n('rad')}\n"
                 + (f"Avans: {pul('avans')}\n" if n("avans") else "") + f"Ish boshladi: {n('boshladi')}, zakaz: {n('zakaz')}, tugatdi: {n('tugadi')}\nHozir ochiq: {och}" + (f", ⚠️ kechikkan: {kech}" if kech else ""))
    return "\n".join(m) if len(m) > 1 else "Hali tasdiqlangan usta yo'q."


def csv_fayl():
    f = io.StringIO()
    w = csv.writer(f, delimiter=";")
    k = ["id", "mijoz", "tel", "manzil", "usta", "sotuvchi", "holat", "borish", "hisobot", "shartnoma", "summa", "avans", "avans_sana", "boshlash", "zakaz_sana", "sabab", "yaratildi"]
    w.writerow(k)
    toza = lambda s: "'" + s if s[:1] in "=+-@" and s else s
    for L in q("select * from lid order by id"):
        d = dict(L, usta=ism(L["usta"]), sotuvchi=ism(L["sotuvchi"]), tel=L["tel"].lstrip("+"), holat=HOLAT[L["holat"]].split(" ", 1)[1])
        w.writerow([toza(str(d[x] if d[x] is not None else "")) for x in k])
    return f"lidlar_{bugun()}.csv", f.getvalue().encode("utf-8-sig")


# ---------- Kelgan xabarlar ----------
def xabar_keldi(m):
    if m["chat"]["type"] != "private":
        return
    u, matn = m["from"]["id"], (m.get("text") or "").strip()
    o = odam(u)
    if matn.startswith("/rahbar"):
        kod = os.environ.get("RAHBAR_KODI", "")
        if len(kod) >= 8 and matn[7:].strip() == kod:
            q("insert into odam values(?,?, 'rahbar',null) on conflict(id) do update set rol='rahbar',forma=null", u, m["from"].get("first_name", "Rahbar"))
            return ayt(u, "Siz rahbar sifatida ulandingiz. Endi usta va sotuvchilarga bot havolasini yuboring, ular /start bosadi, siz tasdiqlaysiz.", menyu="rahbar")
        return ayt(u, "Kod noto'g'ri.")
    if not o:
        q("insert into odam values(?,?,?,null)", u, "", "ism")
        return ayt(u, "Assalomu alaykum! Bu MASTER Tom Markazi ish boti.\n\nIsm va familiyangizni yozing.")
    if o["rol"] == "ism":
        if not matn or matn.startswith("/"):
            return ayt(u, "Ism va familiyangizni yozing.")
        q("update odam set ism=?, rol='kutmoqda' where id=?", matn[:60], u)
        ayt(u, "Rahmat. Rahbar tasdiqlashini kuting, o'zim xabar beraman.")
        return rahbarlarga(f"👤 Yangi odam: <b>{e(matn[:60])}</b>\nKim bo'lib ishlaydi?", [[("🔨 Usta", f"o:usta:{u}"), ("💼 Sotuvchi", f"o:sotuvchi:{u}")], [("❌ Rad etish", f"o:yoq:{u}")]])
    if o["rol"] not in MENYU:
        return ayt(u, "Rahbar hali tasdiqlamagan." if o["rol"] == "kutmoqda" else "Sizga ruxsat berilmagan.")
    menyu = {t for r in MENYU[o["rol"]] for t in r}
    if matn in menyu or matn.startswith("/"):
        if o["forma"]:
            saqla(u, None)
            ayt(u, "Tugallanmagan yozuv bekor qilindi.")
        if matn == "➕ Yangi lid":
            return forma_och(u, "lid", rahbar="ha" if o["rol"] == "rahbar" else "yoq")
        if matn in ("📋 Lidlar", "📋 Ishlarim"):
            return royxat(u)
        if matn == "📅 Bugun":
            return royxat(u, True)
        if matn == "📊 Hisobot":
            return ayt(u, "Qaysi davr?", [[("Bugun", "h:1"), ("7 kun", "h:7"), ("30 kun", "h:30")], [("📄 Hamma lidlar Excelga", "h:csv")]])
        if matn == "👥 Xodimlar":
            X = q("select * from odam where rol in ('usta','sotuvchi','kutmoqda') order by rol, ism")
            return ayt(u, "<b>Xodimlar</b>\nO'zgartirish uchun ismini bosing." if X else "Hali hech kim yo'q.", [[(f"{x['ism']} ({x['rol']})", f"x:{x['id']}")] for x in X])
        if matn == "🧾 Zakazlar":
            X = q("select z.* from zakaz z join lid l on l.id=z.lid where l.sotuvchi=? and z.holat!='yetkazildi' order by z.muddat limit 15", u)
            for Z in X:
                ayt(u, zakaz_matn(Z, lidi(Z["lid"])), zakaz_tugma(Z))
            return X or ayt(u, "Ochiq zakaz yo'q.")
        return ayt(u, "Pastdagi menyudan tanlang.", menyu=o["rol"])
    if o["forma"]:
        return forma_qabul(u, json.loads(o["forma"]), m)
    ayt(u, "Pastdagi menyudan tanlang.", menyu=o["rol"])


def tugma_bosildi(c):
    u, v = c["from"]["id"], c.get("data", "").split(":")
    tg("answerCallbackQuery", callback_query_id=c["id"])
    o = odam(u)
    if not o or o["rol"] not in MENYU:
        return
    eski = lambda: ayt(u, "Bu tugma eskirgan. Lidni ro'yxatdan qayta oching.")
    if v[0] == "s":
        f = json.loads(o["forma"] or "null")
        if not f or [str(f["n"]), str(f["i"])] != v[1:3]:
            return eski()
        return forma_qabul(u, f, None, v[3])
    if v[0] in "ohx":
        if o["rol"] != "rahbar":
            return
        if v[0] == "h":
            if v[1] == "csv":
                return tg("sendDocument", fayl=csv_fayl(), chat_id=u)
            return ayt(u, hisobot(int(v[1])))
        x = odam(int(v[-1]))
        if not x or x["rol"] == "rahbar":
            return eski()
        if v[0] == "x":
            return ayt(u, f"<b>{e(x['ism'])}</b> ({x['rol']})", [[("🔨 Usta", f"o:usta:{x['id']}"), ("💼 Sotuvchi", f"o:sotuvchi:{x['id']}")], [("🚫 Ruxsatni olish", f"o:yoq:{x['id']}")]])
        ochiq = bir(f"select count(*) c from lid where {FAOL} and ((usta=? and holat!='qaytdi') or sotuvchi=?)", x["id"], x["id"])["c"]
        q("update odam set rol=?, forma=null where id=?", v[1], x["id"])
        if v[1] == "yoq":
            return ayt(u, f"{e(x['ism'])}: ruxsat olindi." + (f"\n⚠️ Unda {ochiq} ta ochiq lid bor, «📋 Lidlar»dan boshqaga bering." if ochiq else ""))
        ayt(x["id"], f"Tasdiqlandi! Siz: {v[1]}. Pastdagi menyudan foydalaning." + (" Yangi lid kelsa, o'zim xabar beraman." if v[1] == "usta" else ""), menyu=v[1])
        return ayt(u, f"{e(x['ism'])} endi {v[1]}.")
    if v[0] == "z":
        Z = bir("select * from zakaz where id=?", int(v[2]))
        L = Z and lidi(Z["lid"])
        if not Z or u != (L["usta"] if v[1] == "javob" else L["sotuvchi"]):
            return eski()
        if v[1] in ("savol", "javob"):
            return forma_och(u, v[1], Z["id"])
        if (Z["holat"], v[1]) not in (("yangi", "qabul"), ("qabul", "yetkazildi")):
            return eski()
        q("update zakaz set holat=? where id=?", v[1], Z["id"])
        Z = bir("select * from zakaz where id=?", Z["id"])
        ayt(u, zakaz_matn(Z, L), zakaz_tugma(Z))
        return ayt(L["usta"], f"Zakaz №{Z['id']} ({e(L['mijoz'])}): " + ("sotuvchi qabul qildi, muddati " + sana(Z["muddat"]) if v[1] == "qabul" else "yetkazildi deb belgilandi. Kelmagan bo'lsa, sotuvchiga ayting."))
    L = lidi(int(v[-1]))
    if not L or not (o["rol"] == "rahbar" or u in (L["usta"], L["sotuvchi"])) or (o["rol"] == "usta" and L["usta"] != u):
        return eski()
    if v[0] == "k":
        return ayt(u, karta(L), amallar(L, u))
    if v[0] == "l":
        k = v[1]
        egasi = L["usta"] == u and o["rol"] == "usta" if k != "ustaga" else o["rol"] == "rahbar" or L["sotuvchi"] == u
        if not egasi or L["holat"] not in RUXSAT.get(k, ()):
            return eski()
        if k == "qabul":
            yoz(L["id"], holat="qabul")
            tarix(L, u, "qabul")
            xabar(L, "👍 Usta lidni qabul qildi.", u)
            return forma_och(u, "borish", L["id"])
        if k == "tugadi":
            yoz(L["id"], holat="tugadi")
            tarix(L, u, "tugadi")
            ayt(u, "Barakalla! Ish yopildi." + ("" if L["avans"] else "\n⚠️ Avans olingani yozilmagan edi, sotuvchi bilan gaplashing."))
            return xabar(L, "✅ Ish tugadi.", u)
        return forma_och(u, k, L["id"])


# ---------- Eslatmalar ----------
def eslat():
    t, h = hozir(), bugun().isoformat()
    if 8 <= t.hour < 21:
        chegara = (t - timedelta(hours=QABUL_SOAT)).isoformat(" ", "seconds")
        for L in q("select * from lid where holat='yangi' and yaratildi<?", chegara):
            if bir_marta(f"qabul:{L['id']}:{L['usta']}"):
                ayt(L["usta"], f"⏰ Lid №{L['id']} hali qabul qilinmadi.", amallar(L, L["usta"]))
                xabar(L, f"⏰ Usta {QABUL_SOAT} soatdan beri lidni qabul qilmadi.")
    if ERTA <= t.hour < 12:
        for o in rollar("usta"):
            if bir_marta(f"erta:{o['id']}:{h}") and any(ish_bugun(L) for L in q(f"select * from lid where usta=? and {FAOL}", o["id"])):
                royxat(o["id"], True)
    if KECH <= t.hour < 23:
        for L in q("select * from lid where holat='reja' and borish<=?", h):
            if bir_marta(f"kech:{L['id']}:{h}"):
                ayt(L["usta"], f"Bugun {e(L['mijoz'])}ga bordingizmi? (№{L['id']})", amallar(L, L["usta"]))
    if YAKUN <= t.hour < 23 and bir_marta(f"yakun:{h}"):
        rahbarlarga(hisobot(1))


def ishla(up):
    try:
        if "message" in up:
            xabar_keldi(up["message"])
        elif "callback_query" in up:
            tugma_bosildi(up["callback_query"])
    except Exception:
        db.rollback()
        traceback.print_exc()
        k = (up.get("message") or up.get("callback_query", {})).get("from", {}).get("id")
        if k:
            ayt(k, "Xatolik bo'ldi, yozuv saqlanmagan bo'lishi mumkin. Lidni ochib tekshiring.")


def main():
    env()
    if not os.environ.get("BOT_TOKEN") or len(os.environ.get("RAHBAR_KODI", "")) < 8:
        sys.exit(".env faylida BOT_TOKEN va kamida 8 belgili RAHBAR_KODI bo'lishi kerak. ORNATISH.md ni o'qing.")
    baza(os.environ.get("BAZA", os.path.join(BU, "baza.db")))
    men = tg("getMe")
    if not men:
        sys.exit("Telegramga ulanib bo'lmadi: token yoki internetni tekshiring.")
    print(f"Bot ishlayapti: @{men['username']}. To'xtatish: Ctrl+C", flush=True)
    off = 0
    while True:
        try:
            for up in tg("getUpdates", offset=off, timeout=25, allowed_updates=["message", "callback_query"]) or []:
                off = up["update_id"] + 1
                ishla(up)
            eslat()
        except KeyboardInterrupt:
            break
        except Exception as x:
            print(hozir(), "Aloqa xatosi:", type(x).__name__, flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
