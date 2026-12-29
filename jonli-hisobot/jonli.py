"""Hisobotlarim sahifasini jonli qiladi: python jonli.py

Yonidagi sozlama.json da "manba" (hisobot HTML fayli yoki u tushadigan papka) va "buyruq" (hisobotni qayta yasaydigan
buyruq) turadi. Server buyruqni har necha daqiqada ishlatadi, yangi faylni o'qiydi, ochiq turgan sahifa o'zi yangilanadi.
Faqat Python kerak. Sahifa kalitli havola bilan ochiladi. Ma'lumot shu kompyuterdagi arxiv/ papkasida oyma-oy saqlanadi.
"""
import base64
import hashlib
import hmac
import json
import re
import secrets
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote_to_bytes, urlsplit

ROOT = Path(__file__).resolve().parent
ARXIV, KALIT = ROOT / "arxiv", ROOT / "kalit.txt"
SOZLAMA = {"manba": "", "buyruq": [], "buyruq_papkasi": "", "har_daqiqa": 10, "port": 8770}
OY = re.compile(r"\d{4}-\d\d")

# Sahifadagi "muzlatilgan" joylar: (nima, nimaga). Topilmasa, fayl borligicha beriladi va yangilanganda qayta ochiladi.
OL = """const ol=async u=>{const r=await fetch(u?'.'+u:'./api/oy?oy=',{cache:'no-store'});if(!r.ok)throw r.status;
const d=await r.json();if(d.doska)B={doska:d.doska};return{json:async()=>d}};"""
MAJBURIY = [
    (re.compile(r"const FY=JSON\.parse\(document\.getElementById\('fy'\)\.textContent\);"),
     "const fUrl=n=>'./fayl?n='+encodeURIComponent(n);"),
    (re.compile(r"const ol=async u=>\{.*?\}\};", re.S), OL),
    (re.compile(r"g\.src=FY\[g\.dataset\.f\]"), "g.src=fUrl(g.dataset.f)"),
    (re.compile(r"\.srcdoc=FY\[d\.html\]"), ".srcdoc=await(await fetch(fUrl(d.html))).text()"),
]
JONLI = """
const jn=document.createElement('div');jn.setAttribute('role','status');jn.style.cssText='position:fixed;right:12px;bottom:12px;z-index:8;padding:7px 13px;border-radius:20px;font-size:13px;font-weight:600;box-shadow:0 2px 10px #0003';document.body.append(jn);
let jv=null,jb=false;const jh=(c,x)=>{jn.style.background=`var(--${c}2)`;jn.style.color=`var(--${c})`;jn.textContent=x};
const jonli=async()=>{if(jb)return;jb=true;try{const r=await fetch('./api/holat',{cache:'no-store'});if(!r.ok)throw r.status;const h=await r.json();
  if(jv!==null&&jv!==h.v){const y=scrollY,oc=[...document.querySelectorAll('details')].map(x=>x.open);
    if($('td').className==='on'){await doska();document.querySelectorAll('details').forEach((x,i)=>x.open=oc[i])}else if(K)await kunOch(K.kun,true);else await oyOch(M?M.oy:'',true);scrollTo(0,y)}
  jv=h.v;const v=soat(h.t),n=new Date(h.t*1e3),s=n.toDateString()===new Date().toDateString()?v:s2(n.getDate())+'.'+s2(n.getMonth()+1)+' '+v;
  h.xato?jh('bad','Yangilanmadi, oxirgisi '+s):h.eski?jh('w','Eskirgan: '+s):jh('ok','● Jonli · '+s)}
  catch(c){jh('bad',c===403?'Kalit eskirgan':'Aloqa yo\\'q')}finally{jb=false}};
setInterval(jonli,30000);document.addEventListener('visibilitychange',()=>document.hidden||jonli());jonli();
"""
QAYTA = """<script>{let v=null;setInterval(async()=>{try{const h=await(await fetch('./api/holat',{cache:'no-store'})).json();
if(v!==null&&v!==h.v)location.reload();v=h.v}catch{}},30000)}</script>"""


def blok(html: str, nom: str) -> tuple[int, int]:
    """<script id="nom"> ichidagi matnning boshi va oxiri."""
    m = re.search(rf'<script[^>]*\bid="{nom}"[^>]*>', html)
    if not m:
        raise ValueError(f"faylda {nom} ma'lumoti yo'q")
    return m.end(), html.index("</script>", m.end())


def sahifa(html: str) -> tuple[str, bool]:
    """Ma'lumoti olib tashlangan va serverdan o'qiydigan sahifa. False: o'zgartirib bo'lmadi, asl holi."""
    yangi = html
    for nom in ("fy", "dt"):
        a, b = blok(yangi, nom)
        yangi = yangi[:a] + "null" + yangi[b:]
    for andoza, matn in MAJBURIY:
        yangi, n = andoza.subn(lambda _: matn, yangi)
        if n != 1:
            return html.replace("</body>", QAYTA + "</body>"), False
    oy = "OY[+d.sana.split('.')[1]-1]"
    yangi = yangi.replace("'Dekabr doskasi'", oy + "+' doskasi'").replace("ta dekabr sotuvi", "ta ${" + oy + ".toLowerCase()} sotuvi")
    i = yangi.rindex("doska().catch(xato);")
    return yangi[:i] + JONLI + yangi[i:], True


def yoz(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def fayl_yoli(nom: str) -> Path:
    return ARXIV / "fayl" / (hashlib.sha256(nom.encode()).hexdigest()[:32] + Path(nom).suffix.lower()[:6])


class Hisobot:
    def __init__(self, soz: dict):
        self.soz, self.lock, self.belgi = soz, threading.RLock(), None
        self.html, self.v, self.t, self.xato = "", 0, 0.0, "hisobot hali o'qilmadi"
        self.oylar = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in ARXIV.glob("*.json") if OY.fullmatch(p.stem)}

    def manba(self) -> Path | None:
        """Fayl yoki papkadagi eng yangi Hisobotlarim*.html."""
        p = Path(self.soz["manba"] or ROOT)
        if p.is_dir():
            return max(p.glob("Hisobotlarim*.html"), key=lambda f: f.stat().st_mtime, default=None)
        return p if p.is_file() else None

    def oqi(self) -> bool:
        """Manba o'zgargan bo'lsa, qayta o'qiydi."""
        f = self.manba()
        if not f:
            self.xato = "hisobot fayli topilmadi"
            return False
        st = f.stat()
        belgi = str(f), st.st_mtime_ns, st.st_size
        if belgi == self.belgi:
            return False
        html = f.read_text(encoding="utf-8")
        a, b = blok(html, "dt")
        d = json.loads(html[a:b])[0]
        oy = d["oy"]["oy"]
        if not OY.fullmatch(oy) or not d["kun"]:
            raise ValueError("oy yoki kunlar noto'g'ri")
        a, b = blok(html, "fy")
        for nom, qiymat in json.loads(html[a:b]).items():
            m = re.match(r"data:[^,]*?(;base64)?,", qiymat)
            yoz(fayl_yoli(nom), (base64.b64decode(qiymat[m.end():]) if m[1] else unquote_to_bytes(qiymat[m.end():]))
                if m else qiymat.encode())
        yangi, jonli = sahifa(html)
        yoz(ARXIV / f"{oy}.json", json.dumps(d, ensure_ascii=False).encode())
        with self.lock:
            self.oylar[oy], self.html, self.belgi = d, yangi, belgi
            self.v, self.xato = st.st_mtime_ns, ""
            self.t = max((k.get("yangilandi") or 0 for k in d["kun"].values()), default=0) or st.st_mtime
        print(time.strftime("%H:%M"), "yangilandi:", f.name, "" if jonli else "(sahifa tuzilishi boshqacha, to'liq qayta yuklanadi)")
        return True

    def yasa(self) -> None:
        """Hisobotni qayta yasaydigan buyruq."""
        if not self.soz["buyruq"]:
            return
        r = subprocess.run(self.soz["buyruq"], cwd=self.soz["buyruq_papkasi"] or ROOT, capture_output=True,
                           timeout=max(300, self.soz["har_daqiqa"] * 60))
        if r.returncode:
            print(r.stderr.decode("utf-8", "replace")[-800:])
            raise RuntimeError(f"buyruq xato bilan tugadi ({r.returncode})")

    def sikl(self) -> None:
        keyingi = 0.0
        while True:
            try:
                if time.time() >= keyingi:
                    keyingi = time.time() + self.soz["har_daqiqa"] * 60
                    self.yasa()
                    self.xato = ""
                self.oqi()
            except Exception as err:
                self.xato = str(err) or type(err).__name__
                print(time.strftime("%H:%M"), "XATO:", self.xato)
            time.sleep(5)

    def holat(self) -> dict:
        return {"v": str(self.v), "t": self.t, "xato": bool(self.xato),
                "eski": time.time() - self.t > max(30, 3 * self.soz["har_daqiqa"]) * 60}

    def oy(self, nom: str) -> dict | None:
        with self.lock:
            oxirgi = max(self.oylar, default=None)
            d = self.oylar.get(nom or oxirgi)
            return d and {**d["oy"], "oylar": sorted(self.oylar), "doska": self.oylar[oxirgi].get("doska")}

    def kun(self, nom: str) -> dict | None:
        with self.lock:
            return self.oylar.get(nom[:7], {}).get("kun", {}).get(nom)


def kalit_ol() -> str:
    if not KALIT.exists():
        KALIT.write_text(secrets.token_urlsafe(24), encoding="utf-8")
    return KALIT.read_text(encoding="utf-8").strip()


def server(h: Hisobot, kalit: str) -> ThreadingHTTPServer:
    class Javob(BaseHTTPRequestHandler):
        def log_message(self, *a):  # kalit jurnalga tushmasin
            pass

        def ber(self, kod: int, body: bytes = b"", tur: str = "text/html; charset=utf-8", **bosh) -> None:
            self.send_response(kod)
            for k, v in {"Content-Type": tur, "Content-Length": len(body), "Cache-Control": "no-store", "Referrer-Policy":
                         "no-referrer", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", **bosh}.items():
                self.send_header(k.replace("_", "-"), str(v))
            self.end_headers()
            self.wfile.write(body)

        def js(self, d) -> None:
            self.ber(200, json.dumps(d, ensure_ascii=False).encode(), "application/json") if d is not None else self.ber(404)

        def do_GET(self) -> None:
            u = urlsplit(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            togri = lambda x: hmac.compare_digest(x.encode(), kalit.encode())
            if "kalit" in q and togri(q["kalit"]):
                return self.ber(303, Location="./", Set_Cookie=f"kalit={kalit}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax")
            m = re.search(r"(?:^|;\s*)kalit=([^;]+)", self.headers.get("Cookie", ""))
            if not (m and togri(m[1])):
                return self.ber(403, "<meta charset=utf-8><p style='font:18px sans-serif;padding:30px'>Kirish yopiq. "
                                     "Kalitli havola bilan oching.</p>".encode())
            if u.path == "/":
                return self.ber(200, h.html.encode()) if h.html else self.ber(503, "<meta charset=utf-8>Hisobot tayyorlanmoqda, "
                                                                            "bir daqiqadan keyin yangilang.".encode())
            if u.path == "/api/holat":
                return self.js(h.holat())
            if u.path == "/api/oy":
                return self.js(h.oy(q.get("oy", "")))
            if u.path == "/api/kun":
                return self.js(h.kun(q.get("kun", "")))
            if u.path == "/fayl" and (f := fayl_yoli(q.get("n", ""))).is_file():
                # hisobot ichidagi HTML faqat sandbox oynada ko'rsatiladi, to'g'ridan-to'g'ri ochilsa matn bo'ladi
                return self.ber(200, f.read_bytes(), {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(
                    f.suffix, "text/plain; charset=utf-8"))
            self.ber(404)

    return ThreadingHTTPServer(("127.0.0.1", h.soz["port"]), Javob)


def main() -> None:
    yol = ROOT / "sozlama.json"
    if not yol.exists():
        yol.write_text(json.dumps(SOZLAMA, indent=2, ensure_ascii=False), encoding="utf-8")
    soz = {**SOZLAMA, **json.loads(yol.read_text(encoding="utf-8-sig"))}
    h = Hisobot(soz)
    if "--tekshir" in sys.argv:
        h.yasa()
        h.oqi()
        sys.exit(f"XATO: {h.xato}" if h.xato else print("Tayyor. Oylar:", ", ".join(sorted(h.oylar))))
    kalit = kalit_ol()
    s = server(h, kalit)
    threading.Thread(target=h.sikl, daemon=True).start()
    print(f"Jonli hisobot: http://127.0.0.1:{soz['port']}/?kalit={kalit}\nYopish: Ctrl+C")
    s.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
