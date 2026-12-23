"""Botni bitta HTML sahifaga joylaydi: python html_qil.py BOT_PAPKASI SITE_PACKAGES PYODIDE_PAPKASI WASM_PAPKASI NATIJA

SITE_PACKAGES: bot kutubxonalari o'rnatilgan papka. PYODIDE_PAPKASI: npm "pyodide" paketi.
WASM_PAPKASI: aiohttp (none-any) va pydantic_core (pyemscripten) wheel fayllari.
NATIJA/sinov.html internetsiz ochiladi, NATIJA/sahifa esa havola uchun. .env, bot.db va testlar olinmaydi.
"""
import base64
import gzip
import io
import shutil
import sys
import zipfile
from pathlib import Path

bot, site, pyodide, wasm, out = map(Path, sys.argv[1:6])
here = Path(__file__).parent
KUTUBXONA = ("aiofiles aiogram aiohappyeyeballs aiosignal annotated_types anyio attr attrs certifi dotenv frozenlist h11 "
             "httpcore httpx idna magic_filter multidict propcache pydantic typing_extensions.py typing_inspection yarl").split()
SQLITE = '''"""aiosqlite o'rniga: brauzerda oqimlar (threads) yo'q, shuning uchun sqlite3 to'g'ridan-to'g'ri ishlaydi."""
import sqlite3


class Cursor:
    def __init__(self, cur): self._c = cur
    def __getattr__(self, name): return getattr(self._c, name)
    async def fetchall(self): return self._c.fetchall()
    async def fetchone(self): return self._c.fetchone()


class Ish:
    def __init__(self, f): self._f = f
    async def _run(self): return Cursor(self._f())
    def __await__(self): return self._run().__await__()
    async def __aenter__(self): return await self._run()
    async def __aexit__(self, *a): pass


class Connection:
    def __init__(self, path): object.__setattr__(self, "_db", sqlite3.connect(path))
    def __setattr__(self, name, value): setattr(self._db, name, value)
    def execute(self, sql, args=()): return Ish(lambda: self._db.execute(sql, args))
    def executemany(self, sql, args): return Ish(lambda: self._db.executemany(sql, args))
    def executescript(self, sql): return Ish(lambda: self._db.executescript(sql))
    async def commit(self): self._db.commit()
    async def rollback(self): self._db.rollback()
    async def close(self): self._db.close()


async def connect(path): return Connection(path)
'''


def paket() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in KUTUBXONA:
            root = site / name
            for f in [root] if root.is_file() else sorted(root.rglob("*")):
                if f.is_file() and f.suffix not in (".so", ".pyc", ".pyi", ".pyx", ".c", ".h") and "tests" not in f.parts:
                    z.write(f, f"kutubxona/{f.relative_to(site)}")
        for meta in site.glob("*.dist-info"):  # versiyasini so'raydiganlar uchun
            z.write(meta / "METADATA", f"kutubxona/{meta.name}/METADATA")
        for whl in wasm.glob("*.whl"):
            with zipfile.ZipFile(whl) as w:
                for n in w.namelist():
                    if not n.endswith((".pyi", ".pyx", ".c", ".h")) and ".dist-info" not in n:
                        z.writestr(f"kutubxona/{n}", w.read(n))
        z.writestr("kutubxona/aiosqlite.py", SQLITE)
        z.writestr("kutubxona/tzdata/__init__.py", "")
        z.writestr("kutubxona/tzdata/zoneinfo/__init__.py", "")
        z.writestr("kutubxona/tzdata/zoneinfo/Asia/__init__.py", "")
        z.write(site / "tzdata/zoneinfo/Asia/Tashkent", "kutubxona/tzdata/zoneinfo/Asia/Tashkent")
        for f in [*bot.glob("*.py"), *bot.glob("handlers/*.py")]:
            if f.name not in ("sinov_oyna.py", "setup_crm.py"):
                z.write(f, f"bot/{f.relative_to(bot)}")
        z.write(here / "sinov_oyna.py", "bot/sinov_oyna.py")
    return buf.getvalue()


YUKLASH = '''<div id="load"><b>Bot tayyorlanmoqda</b><i></i><span>Yuklanmoqda</span><p>Birinchi ochilishda bir oz vaqt oladi.</p></div>
<style>#load{position:fixed;inset:0;z-index:9;background:#0e1621;display:grid;place-content:center;justify-items:center;gap:12px;text-align:center;padding:20px}
#load b{font-size:22px}#load i{width:220px;height:6px;border-radius:3px;background:#22303d;overflow:hidden}#load i::after{content:"";display:block;height:100%;background:#6fc35b;width:var(--p,3%);transition:width .4s}
#load p{margin:0;color:#9fb3c4}</style>'''
ISHGA = '''
const qadam=(p,x)=>{const l=document.querySelector('#load');l.querySelector('i').style.setProperty('--p',p+'%');l.querySelector('span').textContent=x;return new Promise(r=>setTimeout(r,30))};
const bot=(async()=>{
  await qadam(10,'Fayllar olinmoqda');const {modul,wasm,kutub,paket}=await fayllar();
  await qadam(45,'Python ishga tushmoqda');
  const asl=window.fetch;window.fetch=(u,...a)=>String(u).endsWith('pyodide.asm.wasm')?Promise.resolve(new Response(wasm,{headers:{'Content-Type':'application/wasm'}})):asl(u,...a);
  const {default:createPyodideModule}=await import(modul);
  const py=await loadPyodide({createPyodideModule,indexURL:location.protocol==='file:'?'https://ichki.invalid/':new URL('.',document.baseURI).href,stdLibURL:URL.createObjectURL(new Blob([kutub])),lockFileContents:JSON.stringify({info:{abi_version:'2026_0',arch:'wasm32',platform:'emscripten_5_0_3',python:'3.14.2',version:'314.0.8'},packages:{}})});
  window.fetch=asl;await qadam(65,'Bot kodi joylanmoqda');py.unpackArchive(paket,'zip',{extractDir:'/sinov'});
  await qadam(75,'Bot ishga tushmoqda');
  const act=await py.runPythonAsync(`
import sys, json
sys.path[:0] = ['/sinov/bot', '/sinov/kutubxona']
import sinov_oyna
_s = await sinov_oyna.tayyorla()
async def _act(a):
    if a:
        try:
            await _s.act(json.loads(a))
        except Exception:
            sinov_oyna.logging.exception("Sinov oynasida xato")
    return json.dumps(await _s.state())
_act`);
  await qadam(100,'Tayyor');document.querySelector('#load').remove();return act;
})();
bot.catch(e=>{console.error(e);document.querySelector('#load span').textContent='Ochilmadi. Chrome yoki Safari ning yangi versiyasida oching. '+String(e.message||e).trim().split('\\n').pop().slice(0,200)});
window.sinovApi=async a=>JSON.parse(await (await bot)(a?JSON.stringify(a):''));
'''
BITTA = '''
const och=async(id,gz)=>{const e=document.getElementById(id),b=Uint8Array.from(atob(e.textContent),c=>c.charCodeAt(0));e.remove();
  return gz?new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()):b};
const fayllar=async()=>({modul:URL.createObjectURL(new Blob([await och('f-modul',1)],{type:'text/javascript'})),wasm:await och('f-wasm',1),kutub:await och('f-kutub'),paket:await och('f-paket')});'''
KOP = '''
const ol=async(n,p)=>{const r=await fetch(n);if(!r.ok)throw Error(n+' olinmadi: '+r.status);const b=new Uint8Array(await r.arrayBuffer());await qadam(p,'Fayllar olinmoqda');return b};
const fayllar=async()=>{const wasm=await ol('pyodide.asm.wasm',25),kutub=await ol('python_stdlib.zip',35),paket=await ol('bot.zip',42);return{modul:new URL('pyodide.asm.mjs',document.baseURI).href,wasm,kutub,paket}};'''

html = (here / "sinov_oyna.html").read_text(encoding="utf-8")
html = html.replace("</title>", '</title>\n<meta name="claude:search" content="Ustalar Telegram botini brauzerda sinash oynasi: menejer, '
                    "usta va guruh chatlari yonma-yon, vaqtni surish tugmalari va to'liq namoyish. Hamma ma'lumot o'ylab topilgan.\">", 1)
loader = (pyodide / "pyodide.js").read_text(encoding="utf-8").replace("//# sourceMappingURL=pyodide.js.map", "").replace("</script", "<\\/script")
data = paket()
if any(x in data for x in (b"bot/.env", b"bot.db")):
    sys.exit("Maxfiy fayl aralashib qoldi")


def yoz(path: Path, boshi: str, manba: str) -> None:
    path.write_text(html.replace("<script>\n{", f"{YUKLASH}\n{boshi}<script>{manba}{ISHGA}</script>\n<script>\n{{", 1), encoding="utf-8")


b64 = lambda b: base64.b64encode(b).decode()
gz = lambda n: b64(gzip.compress((pyodide / n).read_bytes(), 9))
out.mkdir(parents=True, exist_ok=True)
tag = lambda i, x: f'<script type="text/plain" id="f-{i}">{x}</script>\n'
yoz(out / "sinov.html", tag("modul", gz("pyodide.asm.mjs")) + tag("wasm", gz("pyodide.asm.wasm")) + tag("kutub", b64((pyodide / "python_stdlib.zip").read_bytes()))
    + tag("paket", b64(data)) + f"<script>{loader}</script>\n", BITTA)
sahifa = out / "sahifa"
sahifa.mkdir(exist_ok=True)
for n in ("pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide.js"):
    shutil.copy(pyodide / n, sahifa / n)
(sahifa / "bot.zip").write_bytes(data)
yoz(sahifa / "index.html", '<script src="pyodide.js"></script>\n', KOP)
print("sinov.html", (out / "sinov.html").stat().st_size >> 20, "MB; bot.zip", len(data) >> 10, "KB")
