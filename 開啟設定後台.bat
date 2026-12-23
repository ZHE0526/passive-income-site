@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在啟動「免寫程式設定後台」...（關閉此視窗即停止）
python admin.py
pause
