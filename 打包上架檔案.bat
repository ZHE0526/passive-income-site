@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在重建網站並產生上架用 ZIP 檔...
python package.py
echo.
echo 完成！即將打開 release 資料夾...
explorer "%~dp0release"
pause
