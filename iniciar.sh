#!/bin/bash
# ────────────────────────────────────────────────────────
#  Nexo Imágenes — Script de arranque (macOS / Linux)
# ────────────────────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  NEXO IMÁGENES — Optimizador WebP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Comprobar Python 3
if ! command -v python3 &>/dev/null; then
    echo "ERROR: Python 3 no encontrado."
    echo "Instálalo desde https://www.python.org/downloads/"
    read -p "Pulsa Enter para salir..."
    exit 1
fi

PYTHON=$(command -v python3)
echo "Python: $($PYTHON --version)"

# Instalar dependencias si faltan
echo ""
echo "Comprobando dependencias..."

$PYTHON -c "import PIL" 2>/dev/null || {
    echo "  Instalando Pillow..."
    $PYTHON -m pip install Pillow --quiet
}

$PYTHON -c "import pillow_heif" 2>/dev/null || {
    echo "  Instalando pillow-heif (soporte HEIC)..."
    $PYTHON -m pip install pillow-heif --quiet
}

$PYTHON -c "import tkinterdnd2" 2>/dev/null || {
    echo "  Instalando tkinterdnd2 (arrastrar y soltar)..."
    $PYTHON -m pip install tkinterdnd2 --quiet
}

echo "  ✓ Dependencias listas"
echo ""
echo "Iniciando aplicación..."
$PYTHON nexo_imagenes.py
