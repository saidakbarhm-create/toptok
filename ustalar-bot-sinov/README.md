# Ustalar boti uchun sinov oynasi

1. Uchta faylni (`sinov_oyna.py`, `sinov_oyna.html`, `sinov_oyna.bat`) bot papkasiga, `main.py` yoniga qo'ying.
2. `sinov_oyna.bat` ni ikki marta bosing. Brauzerda http://127.0.0.1:8765 ochiladi.
3. "To'liq namoyish" ni bosing yoki "➕ Test lid" bilan o'zingiz sinang.

Botning haqiqiy kodi ishlaydi, Telegram esa soxta: token, amoCRM va `bot.db` ishlatilmaydi. Hamma odam va lid o'ylab topilgan.
Vaqtni tugmalar bilan surish mumkin. "Keyingi voqea" botning navbatdagi eslatmasiga o'tkazadi.

`html_qil.py` shu oynani bot kodi bilan birga bitta HTML faylga joylaydi, uni ochish uchun Python kerak emas. Tayyor HTML ichida bot kodi bor, shuning uchun u bu yerga qo'yilmaydi. Bot kodi o'zgarsa, HTML ni qayta yig'ish kerak.
