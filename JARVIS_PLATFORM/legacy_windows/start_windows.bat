@echo off
chcp 65001 >nul
title JARVIS Baslat
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Once install_windows.bat dosyasini calistir.
    pause
    exit /b 1
)
if not exist ".env" (
    copy .env.example .env >nul
    echo .env dosyasi olusturuldu. API anahtarini ekleyip tekrar baslat.
    notepad .env
    pause
    exit /b 1
)
".venv\Scripts\python.exe" app.py
if errorlevel 1 (
    echo JARVIS hata ile kapandi. Yukaridaki hata mesajini kontrol et.
    pause
)
