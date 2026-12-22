@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .env (
  copy .env.namuna .env >nul
  echo .env fayli ochildi. BOT_TOKEN va RAHBAR_KODI ni yozib saqlang, keyin shu oynaga qayting.
  notepad .env
)
:qayta
python bot.py
echo Bot toxtadi. 10 soniyadan keyin qayta ishga tushadi. Yopish uchun oynani yoping.
timeout /t 10 >nul
goto qayta
