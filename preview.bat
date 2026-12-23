@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在建置網站並開啟本機預覽（關閉此視窗即停止）...
set SITE_URL=http://localhost:8000
python build.py
start "" http://localhost:8000/zh-TW/
python -m http.server 8000 -d dist
