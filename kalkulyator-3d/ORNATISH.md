# Kalkulyatorga yangi 3D tomlar

Kalkulyator turgan kompyuterda:

1. `tom3d.js` va `ornatish.py` ni bitta papkaga qo'ying.
2. `python ornatish.py KALKULYATOR.html` ni ishga tushiring (o'zingizdagi fayl nomi va yo'li bilan).
3. Brauzerda sahifani yangilang.

Server sahifani xotirada saqlasa, uni qayta ishga tushiring. Qaytarish: `python ornatish.py KALKULYATOR.html --olib`.

Agentga (Zarina) topshirsangiz bo'ladi: "Kalkulyator sahifasini beradigan HTML faylni top, ichida `function wing3D(` bor. Unga ornatish.py ni ishlat va sahifa ochilishini tekshir."

Podklyuch narxi ham yangilanadi: 1 m² uchun 220 000 – 320 000 so'm. Boshqa narxlar, koeffitsientlar va qolgan tomlarning smetasi o'zgarmaydi. `--olib` faqat 3D ni qaytaradi, podklyuch narxi yangiligicha qoladi.

Admin bo'limida podklyuch narxi yozib saqlangan bo'lsa, o'sha narx ustun turadi: u yerda ham 320 000 ekanini tekshiring.

3D oynadagi "Hovli devori" tugmasi uy atrofiga devor va darvoza qo'yadi. Bu faqat ko'rinish uchun, narxga qo'shilmaydi.

Do'ppi tomda ikki material: yon tomoni standart holda metallocherepitsa, usti profnastil, ikkalasini ham almashtirsa bo'ladi. Smeta va fakturada ikki guruh bo'lib chiqadi. Kartochkadagi "material" matni "Yoni metallocherepitsa, usti profnastil" ko'rinishida boradi: o'rnatgandan keyin amoCRM kartochkasi uni qabul qilishini tekshiring.
