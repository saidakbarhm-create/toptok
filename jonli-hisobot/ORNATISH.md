# Jonli hisobot

`jonli.py` hisobot faylini (`Hisobotlarim*.html`) kuzatadi va uni doim yangilanib turadigan sahifa qilib beradi.

1. `jonli.py` va `jonli.bat` ni alohida papkaga qo'ying, `python jonli.py` ni bir marta ishga tushiring: `sozlama.json` paydo bo'ladi.
2. `sozlama.json`:
   - `manba`: hisobot fayli yoki u tushadigan papka. Windows yo'lida `/` ishlating.
   - `buyruq`: hisobotni qayta yasaydigan buyruq, ro'yxat ko'rinishida. Masalan `["python", "C:/hisobot/yasa.py"]`. Telegramga xabar yuboradigan buyruqni qo'ymang.
   - `buyruq_papkasi`: buyruq ishlaydigan papka.
   - `har_daqiqa`: necha daqiqada bir yangilash.
3. `python jonli.py --tekshir` hammasini bir marta sinaydi. Keyin `jonli.bat`.
4. Telefondan ochish uchun: `cloudflared tunnel --url http://127.0.0.1:8770`. Havola oxiriga `/?kalit=...` qo'shiladi (kalit `kalit.txt` da).

Sahifaning past o'ng burchagida holat turadi: yashil "Jonli", sariq "Eskirgan", qizil "Yangilanmadi" yoki "Aloqa yo'q".
Oy almashsa, eski oylar `arxiv/` da qoladi. `buyruq` bo'sh bo'lsa, sahifa faqat hisobot fayli yangilanganda o'zgaradi.
Kalitni almashtirish: `kalit.txt` ni o'chirib, dasturni qayta yoqing.
