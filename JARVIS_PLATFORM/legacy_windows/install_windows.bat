@echo off
chcp 65001 >nul
title JARVIS Kurulum
cd /d "%~dp0"
echo ========================================
echo          JARVIS KURULUM
echo ========================================
where py >nul 2>nul
if errorlevel 1 (
    echo Python bulunamadi. Python 3.10 veya ustunu python.org adresinden kur.
    echo Kurulumda "Add Python to PATH" secenegini isaretle.
    pause
    exit /b 1
)
py -3 -m venv .venv
if errorlevel 1 (
    echo Sanal ortam olusturulamadi.
    pause
    exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 (
    echo pip guncellenemedi. Internet baglantisini kontrol et.
    pause
    exit /b 1
)
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Paket kurulumu basarisiz. Ekrandaki hatayi kontrol et.
    pause
    exit /b 1
)
if not exist .env copy .env.example .env >nul
echo.
echo Kurulum tamamlandi.
echo Simdi .env dosyasina Gemini API anahtarini ekle.
echo Ardindan start_windows.bat dosyasini calistir.
pause
