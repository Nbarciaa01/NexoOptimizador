@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

title Crear EXE - Nexo Imagenes

echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo   NEXO IMÁGENES - Crear ejecutable .exe
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo ERROR: Python no encontrado.
    echo Instálalo desde https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Instalando dependencias de la app...
python -m pip install -r requirements.txt --quiet
IF ERRORLEVEL 1 (
    echo.
    echo ERROR: No se pudieron instalar las dependencias.
    pause
    exit /b 1
)

echo Instalando PyInstaller...
python -m pip install pyinstaller --quiet
IF ERRORLEVEL 1 (
    echo.
    echo ERROR: No se pudo instalar PyInstaller.
    pause
    exit /b 1
)

echo.
echo Creando dist\NexoImagenes.exe...
python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "NexoImagenes" ^
    --icon "logo_nexo.ico" ^
    --add-data "logo_nexo_b.webp;." ^
    --collect-all pillow_heif ^
    --collect-all tkinterdnd2 ^
    nexo_imagenes.py

IF ERRORLEVEL 1 (
    echo.
    echo ERROR: La creación del .exe falló.
    pause
    exit /b 1
)

echo.
echo Listo. Ejecutable creado en:
echo %CD%\dist\NexoImagenes.exe
echo.
pause
