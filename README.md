# 🖼️ Nexo Imágenes — Optimizador WebP

Aplicación de escritorio para optimizar imágenes y convertirlas a formato **WebP**,
ideal para acelerar páginas web.

---

## 🚀 Inicio rápido

### macOS / Linux
```bash
chmod +x iniciar.sh
./iniciar.sh
```

### Windows
```
Doble clic en iniciar.bat
```

### Crear .exe en Windows
```
Doble clic en crear_exe.bat
```

El ejecutable queda en:
```
dist\NexoImagenes.exe
```

### Manual
```bash
pip install Pillow pillow-heif
python nexo_imagenes.py
```

---

## 📋 Requisitos

- **Python 3.8+**  →  https://www.python.org/downloads/
- **Pillow** (instalación automática con el script)
- **pillow-heif** *(opcional, para HEIC/iPhone)* — instalación automática

---

## ✨ Características

| Función | Detalle |
|---|---|
| Formatos de entrada | PNG, JPG/JPEG, BMP, GIF, TIFF, WebP, HEIC, HEIF |
| Formato de salida | WebP |
| Procesamiento múltiple | Añade cientos de imágenes a la vez |
| Drag & drop | Arrastra imágenes o carpetas directamente a la app |
| Presets de calidad | Máxima (90) · Alta (80) · Equilibrada (70) · Web (60) · Ligera (50) |
| Calidad recomendada | Alta (80), marcada en la interfaz como mejor equilibrio calidad/rendimiento |
| Modo sin pérdida | Lossless WebP |
| Redimensionado | Limitar ancho/alto máximo con Lanczos |
| Recorte 2:1 | Recorte centrado opcional para banners, cards anchas y cabeceras |
| Directorio de salida | Configurable o junto al original |
| Metadatos EXIF | Conservación opcional |
| Sufijo personalizado | Añade texto al nombre del archivo |
| Estadísticas | Tamaño original vs WebP + % de ahorro |
| Logo Nexo | Usa `logo_nexo_b.webp` en la interfaz y como recurso del ejecutable |

---

## 🎨 Interfaz

- **Zona de añadir** — Haz clic para abrir el selector de archivos
- **Arrastrar y soltar** — Suelta imágenes o carpetas sobre la ventana
- **Tabla de imágenes** — Muestra nombre, formato, tamaños y estado de cada imagen
- **Panel lateral** — Todas las opciones de conversión
- **Barra de progreso** — Progreso global durante la conversión

---

## 💡 Consejos

- **Calidad 80** es el mejor equilibrio para la mayoría de webs
- **Lossless** es útil para imágenes con texto o gráficos nítidos
- **Redimensionado**: usa 1920×1080 para cabeceras, 800×600 para miniaturas
- **Recorte 2:1** encaja bien para banners horizontales y tarjetas panorámicas
- Puedes cambiar el **directorio de salida** para no mezclar con los originales
- Usa el **sufijo** `_opt` para identificar las versiones optimizadas

---

## 📦 Estructura

```
nexo_imagenes/
├── nexo_imagenes.py   ← Aplicación principal
├── iniciar.sh         ← Lanzador macOS/Linux
├── iniciar.bat        ← Lanzador Windows
├── crear_exe.bat      ← Generador de dist\NexoImagenes.exe
├── logo_nexo_b.webp   ← Logo usado en la app
├── logo_nexo.ico      ← Icono usado al crear el .exe
├── requirements.txt   ← Dependencias
└── README.md          ← Este archivo
```
