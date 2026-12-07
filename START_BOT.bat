@echo off
chcp 65001 >nul
title Aqilli Hisobchi Bot
cd /d "%~dp0"
echo ========================================
echo   Aqilli Hisobchi Bot ishga tushmoqda...
echo ========================================
echo.
if not exist ".env" (
    echo [XATO] .env fayli topilmadi! .env.example dan nusxa olib to'ldiring.
    pause
    exit /b 1
)
python -c "import telegram, groq, dotenv, matplotlib, openpyxl" 2>nul || (
    echo Kerakli kutubxonalar o'rnatilmoqda...
    python -m pip install -r requirements.txt
)
set PYTHONIOENCODING=utf-8
python bot.py
pause
