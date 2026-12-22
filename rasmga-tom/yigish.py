"""Hammasini bitta faylga yig'adi (Telegramdan yuborish uchun): python3 yigish.py -> master-tom-rasmda.html"""
import base64
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
s = open("index.html", encoding="utf-8").read()
lib = open("three.min.js", encoding="utf-8").read().replace("</script", "<\\/script")
a, b = '<script src="three.min.js"></script>', '"namuna.jpg"'
assert s.count(a) == 1 and s.count(b) == 1
s = s.replace(b, '"data:image/jpeg;base64,' + base64.b64encode(open("namuna.jpg", "rb").read()).decode() + '"').replace(a, "<script>" + lib + "</script>")
open("master-tom-rasmda.html", "w", encoding="utf-8").write(s)
print(len(s) // 1024, "KB")
