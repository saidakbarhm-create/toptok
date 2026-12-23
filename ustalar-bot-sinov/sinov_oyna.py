"""Ustalar botini brauzerda sinash oynasi. Bot papkasiga qo'ying va ishga tushiring: python sinov_oyna.py

Botning haqiqiy kodi ishlaydi, lekin Telegram soxta: .env dagi token, amoCRM va bot.db ga tegilmaydi.
Hamma odam, telefon va lid o'ylab topilgan, baza xotirada turadi va oyna yopilganda o'chadi.
"""
import asyncio
import itertools
import logging
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import config

config.BOT_TOKEN = config.AMO_TOKEN = config.AMO_SUBDOMAIN = ""  # haqiqiy kalitlar ishlatilmaydi
config.TEST_MODE = True

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Chat, ForumTopic, InlineKeyboardMarkup, Message, ReplyKeyboardMarkup, Update, User

import db
import texts as t
import worker
from handlers import flow, usta
from main import build_dispatcher

PORT = 8765
ADMIN, ALI, VALI, SOLI, YANGI, SOTUV, MENEJ = 1, 11, 12, 13, 14, -100500, -100600
NAMES = {ADMIN: "Menejer", ALI: "Ali usta", VALI: "Vali usta", SOLI: "Soli usta", YANGI: "Yangi odam",
         SOTUV: "Sotuvchilar guruhi", MENEJ: "Menejerlar guruhi"}
USTALAR = [(ALI, "Ali usta", "900000011", "Namangan; komanda 4"), (VALI, "Vali usta", "900000012", "Toshkent; komanda 6"),
           (SOLI, "Soli usta", "900000013", "Samarqand, Buxoro; komanda 3"), (None, "Yangi odam", "900000014", "Andijon; komanda 2")]
PHONES = {uid or YANGI: "+998" + phone for uid, _, phone, _ in USTALAR}
usta.ALBUM_WAIT = 0.2
ids = itertools.count(1000)
TAG = re.compile(r"<(/?)([a-z]+)[^<>]*>")


def check(method, text: str) -> None:
    """Haqiqiy Telegram qaytaradigan xatolar."""
    stack = []
    for m in TAG.finditer(text):
        if not m[1]:
            stack.append(m[2])
        elif not stack or stack.pop() != m[2]:
            raise TelegramBadRequest(method=method, message="can't parse entities")
    if stack or "<" in TAG.sub("", text):
        raise TelegramBadRequest(method=method, message="can't parse entities")
    if not text.strip() or len(TAG.sub("", text)) > 4096:
        raise TelegramBadRequest(method=method, message="message text is empty or too long")


class SoxtaTelegram(BaseSession):
    """Bot yuborgan hamma narsani chatlarga yozadi."""
    def __init__(self):
        super().__init__()
        self.chats = {c: [] for c in NAMES}
        self.menus, self.topics, self.toast = {}, {}, None

    def add(self, chat: int, mine: bool = False, **kw) -> dict:
        m = {"id": next(ids), "mine": mine, "at": config.now().strftime("%H:%M"), "text": "", "media": [], "kb": [], **kw}
        self.chats[chat].append(m)
        return m

    def find(self, method) -> dict:
        for m in self.chats[method.chat_id]:
            if m["id"] == method.message_id:
                return m
        raise TelegramBadRequest(method=method, message="message not found")

    @staticmethod
    def inline(markup) -> list:
        return [[{"text": b.text, "data": b.callback_data} for b in row] for row in markup.inline_keyboard] \
            if isinstance(markup, InlineKeyboardMarkup) else []

    async def make_request(self, bot, method, timeout=None):
        name, chat = type(method).__name__, getattr(method, "chat_id", None)
        if name == "GetMe":
            return User(id=777, is_bot=True, first_name="Bot", username="sinov_bot")
        if name == "AnswerCallbackQuery":
            self.toast = method.text or self.toast
            return True
        if name == "CreateForumTopic":
            self.topics[topic := next(ids)] = method.name
            return ForumTopic(message_thread_id=topic, name=method.name, icon_color=0)
        if name == "DeleteMessage":
            self.chats[chat].remove(self.find(method))
            return True
        if name in ("EditMessageText", "EditMessageReplyMarkup"):
            m, new = self.find(method), {"kb": self.inline(method.reply_markup)}
            if name == "EditMessageText":
                check(method, method.text)
                new["text"] = method.text
            if all(m[k] == v for k, v in new.items()):
                raise TelegramBadRequest(method=method, message="message is not modified")
            m.update(new)
            return True
        if name == "SendMediaGroup":
            text = method.media[0].caption or ""
            self.add(chat, text=text, media=[x.type for x in method.media])
            return True
        if name.startswith("Send"):
            kind = {"SendMessage": "", "SendVideoNote": "video"}.get(name, name[4:].lower())
            text = getattr(method, "text", None) or getattr(method, "caption", None) or ""
            if text or not kind:
                check(method, text)
            markup = method.reply_markup
            if isinstance(markup, ReplyKeyboardMarkup):
                self.menus[chat] = [[{"text": b.text, "ask": "location" if b.request_location else "contact" if
                                      b.request_contact else "text"} for b in row] for row in markup.keyboard]
            m = self.add(chat, text=text, media=[kind] if kind else [], kb=self.inline(markup))
            return Message(message_id=m["id"], date=datetime.now(), chat=Chat(id=chat, type="private"), text=text or None)
        return True

    async def stream_content(self, url, *args, **kw):
        yield b""

    async def close(self):
        pass


class Xatolar(logging.Handler):
    rows: list[str] = []

    def emit(self, record):
        self.rows.append(record.getMessage())


class Sinov:
    def __init__(self):
        self.dp, self.lock, self.started = build_dispatcher(), asyncio.Lock(), False

    async def reset(self) -> None:
        if self.started:
            await self.settle()
            await db.close_db()
        self.started = True
        self.clock = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        config.now, config.ADMIN_IDS = lambda: self.clock, {ADMIN}
        flow._locks.clear()
        usta.albums.clear()
        usta.unsorted.clear()
        self.dp.storage.storage.clear()
        Xatolar.rows.clear()
        await db.init(":memory:")
        self.tg = SoxtaTelegram()
        self.bot = Bot("42:SINOV", session=self.tg, default=DefaultBotProperties(parse_mode="HTML"))
        await db.add_roster([u[1:] for u in USTALAR], ADMIN)
        for uid, _, phone, _ in USTALAR[:3]:
            r = await db.roster_by_phone(phone)
            await db.register(r["id"], uid)
            await db.set_rank(r["id"], "add", ADMIN)
        await db.set_group("sellers", SOTUV, False, ADMIN)
        await db.set_group("managers", MENEJ, False, ADMIN)
        for uid in (ADMIN, ALI, VALI, SOLI):
            await self.say(uid, text="/start")

    async def settle(self) -> None:
        while flow.background:
            await asyncio.gather(*flow.background)
            await asyncio.sleep(0)

    async def feed(self, **kw) -> None:
        await self.dp.feed_update(self.bot, Update(update_id=next(ids), **kw))

    async def say(self, uid: int, shown: dict | None = None, **kw) -> None:
        text = kw.get("text") or ""
        if text.startswith("/"):
            kw["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]
        m = self.tg.add(uid, mine=True, **(shown or {"text": text}))
        await self.feed(message=Message(message_id=m["id"], date=datetime.now(), chat=Chat(id=uid, type="private"),
                                        from_user=User(id=uid, is_bot=False, first_name=NAMES[uid]), **kw))

    async def send_media(self, uid: int, kinds: list[str]) -> None:
        album = str(next(ids)) if len(kinds) > 1 else None
        for kind in kinds:
            f = {"file_id": f"f{next(ids)}", "file_unique_id": "u"}
            body = {"photo": [{**f, "width": 1, "height": 1}], "video": {**f, "width": 1, "height": 1, "duration": 9},
                    "voice": {**f, "duration": 5}, "document": {**f, "file_name": "smeta.xlsx"}}[kind]
            await self.say(uid, {"media": [kind]}, media_group_id=album, **{kind: body})

    async def tap(self, uid: int, chat: int, message_id: int, data: str) -> None:
        self.tg.toast = None
        await self.feed(callback_query=CallbackQuery(
            id="1", chat_instance="1", data=data, from_user=User(id=uid, is_bot=False, first_name=NAMES[uid]),
            message=Message(message_id=message_id, date=datetime.now(), text="x",
                            chat=Chat(id=chat, type="private" if chat > 0 else "supergroup"))))

    async def next_event(self):
        """Eng yaqin taymer: (vaqti, buyurtma, turi)."""
        rows = await db._all("SELECT * FROM tasks WHERE status='waiting' ORDER BY run_at, id LIMIT 1")
        if not rows:
            return None
        at = max(datetime.fromisoformat(rows[0]["run_at"]), self.clock)
        if at.hour >= 21:
            at = config.at(at.date() + timedelta(days=1), 8)
        return max(at, config.at(at.date(), 8)), rows[0]["order_id"], t.task(rows[0]["kind"])

    async def advance(self, until: datetime) -> None:
        """Vaqtni yarim soatdan suradi, taymerlar o'z navbati bilan ishlaydi."""
        while self.clock < until:
            self.clock = min(self.clock + timedelta(minutes=30), until)
            await worker.tick(self.bot)
            await self.settle()

    async def act(self, a: dict) -> None:
        uid, kind = a.get("who"), a["do"]
        self.tg.toast = None
        if kind == "reset":
            await self.reset()
        elif kind == "text":
            await self.say(uid, text=str(a["text"])[:4096])
        elif kind == "tap":
            await self.tap(uid if uid > 0 else ADMIN, uid, a["message"], a["data"])
        elif kind == "location":
            await self.say(uid, {"media": ["location"]}, location={"latitude": 41.0, "longitude": 71.6})
        elif kind == "contact":
            await self.say(uid, {"text": PHONES.get(uid, "")}, contact={
                "phone_number": PHONES.get(uid, "+998900000000"), "first_name": NAMES[uid], "user_id": uid})
        elif kind == "media":
            await self.send_media(uid, a["kinds"])
        elif kind == "time":
            await self.advance(self.clock + timedelta(minutes=a["minutes"]))
        elif kind == "next" and (event := await self.next_event()):
            await self.advance(event[0])
        await self.settle()
        await worker.tick(self.bot)
        await self.settle()

    async def state(self) -> dict:
        event = await self.next_event()
        return {
            "clock": f"{t.day(self.clock)}, {self.clock:%H:%M}", "night": not config.daytime(), "names": NAMES,
            "next": event and f"№{event[1]}, {t.day(event[0])} {event[0]:%H:%M}: {event[2]}",
            "chats": self.tg.chats, "menus": self.tg.menus, "toast": self.tg.toast, "errors": Xatolar.rows[-5:],
            "orders": [{"id": o["id"], "where": t.where(o), "usta": o["usta"] or "", "step": o["step"],
                        "text": t.STEPS[o["step"]]} for o in await db.orders()]}


async def tayyorla() -> Sinov:
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger().addHandler(Xatolar(logging.ERROR))
    s = Sinov()
    await s.reset()
    return s


async def main() -> None:
    import webbrowser

    from aiohttp import web

    s, page = await tayyorla(), Path(__file__).with_name("sinov_oyna.html")

    async def index(_):
        return web.Response(text=page.read_text(encoding="utf-8"), content_type="text/html")

    async def act(request):
        async with s.lock:
            try:
                await s.act(await request.json())
            except Exception:
                logging.exception("Sinov oynasida xato")
            return web.json_response(await s.state())

    async def state(_):
        async with s.lock:
            return web.json_response(await s.state())

    app = web.Application()
    app.add_routes([web.get("/", index), web.get("/state", state), web.post("/act", act)])
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", PORT).start()  # faqat shu kompyuterdan ochiladi
    except OSError:
        sys.exit(f"Sinov oynasi allaqachon ochiq: http://127.0.0.1:{PORT}")
    print(f"Sinov oynasi: http://127.0.0.1:{PORT}\nYopish uchun shu oynani yoping yoki Ctrl+C bosing.")
    if "--ochma" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    await asyncio.Event().wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
