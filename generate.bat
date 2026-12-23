@echo off
chcp 65001 >nul
cd /d "%~dp0"
if "%GEMINI_API_KEY%"=="" set /p GEMINI_API_KEY=請貼上你的 Gemini API Key 後按 Enter：
python generate.py
echo.
echo 完成！可以雙擊 preview.bat 預覽網站。
pause
