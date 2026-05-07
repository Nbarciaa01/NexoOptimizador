@echo off
chcp 65001 >nul
cd /d "%~dp0"
:: ────────────────────────────────────────────────────────
::  Nexo Imágenes — Script de arranque (Windows)
:: ────────────────────────────────────────────────────────
title Nexo Imágenes

echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo   NEXO IMÁGENES — Optimizador WebP
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

:: Comprobar Python
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo ERROR: Python no encontrado.
    echo Instálalo desde https://www.python.org/downloads/
    pause
    exit /b 1
)

FOR /F "tokens=*" %%i IN ('python --version') DO SET PYVER=%%i
echo Python: %PYVER%
echo.
echo Comprobando dependencias...

python -c "import PIL" >nul 2>&1
IF ERRORLEVEL 1 (
    echo   Instalando Pillow...
    python -m pip install Pillow --quiet
)

python -c "import pillow_heif" >nul 2>&1
IF ERRORLEVEL 1 (
    echo   Instalando pillow-heif (soporte HEIC)...
    python -m pip install pillow-heif --quiet
)

python -c "import tkinterdnd2" >nul 2>&1
IF ERRORLEVEL 1 (
    echo   Instalando tkinterdnd2 (arrastrar y soltar)...
    python -m pip install tkinterdnd2 --quiet
)

echo   Dependencias listas
echo.
echo Iniciando aplicación...
python nexo_imagenes.py
