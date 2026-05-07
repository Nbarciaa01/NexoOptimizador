#!/usr/bin/env python3
"""
Nexo Imágenes - Optimizador de imágenes para web
Convierte PNG, JPG, HEIC y otros formatos a WebP optimizado
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse
from PIL import Image, ImageOps, ImageTk

# Intentar importar pillow-heif para soporte HEIC
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC_SUPPORT = True
except ImportError:
    HEIC_SUPPORT = False

# Intentar activar drag & drop real desde el explorador de archivos.
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_SUPPORT = True
    TK_ROOT = TkinterDnD.Tk
except ImportError:
    DND_FILES = None
    DND_SUPPORT = False
    TK_ROOT = tk.Tk

# ── Paleta de colores ──────────────────────────────────────────────────────────
BG_DARK      = "#040706"
BG_PANEL     = "#07110F"
BG_CARD      = "#0B1714"
BG_CARD2     = "#10231F"
BG_CARD3     = "#14312c"
ACCENT       = "#CDB67A"
ACCENT_LIGHT = "#F3E1B0"
ACCENT_DARK  = "#8D7440"
ACCENT_TEAL  = "#69E6CF"
SUCCESS      = "#43D19E"
WARNING      = "#D9A441"
ERROR        = "#FF5C73"
TEXT_PRIMARY = "#F6F1E8"
TEXT_SEC     = "#D5DDD7"
TEXT_MUTED   = "#7C8F87"
BORDER       = "#1C3B35"
BORDER_LIGHT = "#58766E"

LOGO_FILE = "logo_nexo_b.webp"

SUPPORTED_FORMATS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif",
    ".gif", ".webp", ".ico", ".ppm", ".pgm", ".pbm",
}
if HEIC_SUPPORT:
    SUPPORTED_FORMATS.update({".heic", ".heif"})

QUALITY_PRESETS = {
    "Máxima (90)":   90,
    "Alta (80)":     80,
    "Equilibrada (70)": 70,
    "Web (60)":      60,
    "Ligera (50)":   50,
}

RECOMMENDED_QUALITY = "Alta (80)"
QUALITY_NOTES = {
    "Máxima (90)": "máximo detalle",
    "Alta (80)": "mejor equilibrio",
    "Equilibrada (70)": "más ligera",
    "Web (60)": "carga rápida",
    "Ligera (50)": "miniaturas",
}

def resource_path(relative_path):
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path

def format_bytes(n):
    if n < 1024:
        return f"{n} B"
    elif n < 1024**2:
        return f"{n/1024:.1f} KB"
    else:
        return f"{n/1024**2:.2f} MB"

def get_image_info(path):
    try:
        size = os.path.getsize(path)
        with Image.open(path) as img:
            w, h = img.size
            mode = img.mode
        return {"size": size, "width": w, "height": h, "mode": mode}
    except Exception:
        return None


# ── Widget personalizado: tabla de archivos ────────────────────────────────────
class FileRow:
    def __init__(self, path: Path):
        self.path     = path
        self.name     = path.name
        self.info     = get_image_info(path)
        self.status   = "pendiente"   # pendiente | procesando | ok | error
        self.out_path = None
        self.out_size = None
        self.error_msg = ""
        self.saving_pct = 0.0

    @property
    def orig_size(self):
        return self.info["size"] if self.info else 0

    @property
    def dims(self):
        if self.info:
            return f"{self.info['width']}×{self.info['height']}"
        return "—"


# ── Ventana principal ──────────────────────────────────────────────────────────
class NexoImagenes(TK_ROOT):
    def __init__(self):
        super().__init__()
        self.title("Nexo Imágenes")
        self.geometry("1180x760")
        self.minsize(980, 640)
        self.configure(bg=BG_DARK)

        # Fuentes
        self._load_fonts()
        self._configure_ttk_styles()
        self.logo_photo = None
        self.logo_icon = None
        self._load_logo_assets()

        self.files: list[FileRow] = []
        self.processing = False
        self.output_dir = tk.StringVar(value="")
        self.quality_label = tk.StringVar(value="Alta (80)")
        self.resize_enabled = tk.BooleanVar(value=False)
        self.crop_2_1 = tk.BooleanVar(value=False)
        self.max_width  = tk.IntVar(value=1920)
        self.max_height = tk.IntVar(value=1080)
        self.lossless   = tk.BooleanVar(value=False)
        self.keep_meta  = tk.BooleanVar(value=False)
        self.overwrite  = tk.BooleanVar(value=False)
        self.suffix     = tk.StringVar(value="")

        self._build_ui()
        self._enable_drag_and_drop()
        self._toggle_resize()
        self._render_table()

    def _load_fonts(self):
        try:
            import tkinter.font as tkfont
            families = set(tkfont.families(self))
            display_family = self._pick_font(
                families,
                ("Cormorant Garamond", "Palatino Linotype", "Georgia", "Times New Roman"),
            )
            ui_family = self._pick_font(
                families,
                ("Aptos", "Segoe UI", "Inter", "Arial"),
            )
            mono_family = self._pick_font(
                families,
                ("Cascadia Mono", "Consolas", "Courier New"),
            )
            self.font_brand  = tkfont.Font(family=display_family, size=23, weight="normal")
            self.font_display = tkfont.Font(family=display_family, size=21, weight="normal")
            self.font_drop   = tkfont.Font(family=display_family, size=20, weight="normal")
            self.font_body   = tkfont.Font(family=ui_family, size=9)
            self.font_body_bold = tkfont.Font(family=ui_family, size=9, weight="bold")
            self.font_label  = tkfont.Font(family=ui_family, size=9)
            self.font_small  = tkfont.Font(family=ui_family, size=8)
            self.font_micro  = tkfont.Font(family=ui_family, size=7, weight="bold")
            self.font_btn    = tkfont.Font(family=ui_family, size=10, weight="bold")
            self.font_head   = tkfont.Font(family=ui_family, size=9, weight="bold")
            self.font_mono   = tkfont.Font(family=mono_family, size=9)
        except Exception:
            self.font_brand = ("Georgia", 23)
            self.font_display = ("Georgia", 21)
            self.font_drop = ("Georgia", 20)
            self.font_body = ("Segoe UI", 9)
            self.font_body_bold = ("Segoe UI", 9, "bold")
            self.font_label = ("Segoe UI", 9)
            self.font_small = ("Segoe UI", 8)
            self.font_micro = ("Segoe UI", 7, "bold")
            self.font_btn = ("Segoe UI", 10, "bold")
            self.font_head = ("Segoe UI", 9, "bold")
            self.font_mono = ("Consolas", 9)

    def _pick_font(self, families, candidates):
        for family in candidates:
            if family in families:
                return family
        return candidates[-1]

    def _tracked(self, text):
        return " ".join(text.upper())

    def _load_logo_assets(self):
        logo_path = resource_path(LOGO_FILE)
        if not logo_path.exists():
            return
        try:
            with Image.open(logo_path) as logo:
                logo = logo.convert("RGBA")
                bbox = logo.getchannel("A").getbbox()
                if bbox:
                    logo = logo.crop(bbox)

                display = logo.copy()
                display.thumbnail((62, 64), Image.LANCZOS)
                self.logo_photo = ImageTk.PhotoImage(display)

                icon = logo.copy()
                icon.thumbnail((256, 256), Image.LANCZOS)
                self.logo_icon = ImageTk.PhotoImage(icon)
                self.iconphoto(True, self.logo_icon)
        except Exception:
            self.logo_photo = None
            self.logo_icon = None

    def _configure_ttk_styles(self):
        try:
            style = ttk.Style(self)
            style.theme_use("clam")
            style.configure(
                "Vertical.TScrollbar",
                background=BG_CARD2,
                troughcolor=BG_PANEL,
                bordercolor=BORDER,
                arrowcolor=TEXT_SEC,
                relief="flat",
            )
            style.map(
                "Vertical.TScrollbar",
                background=[("active", BG_CARD3)],
                arrowcolor=[("active", ACCENT_LIGHT)],
            )
        except Exception:
            pass

    # ── Layout ─────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Header
        self._build_header()
        # Main pane: left sidebar + right content
        main = tk.Frame(self, bg=BG_DARK)
        main.pack(fill="both", expand=True, padx=22, pady=(18, 18))
        main.columnconfigure(0, weight=0)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        sidebar = self._build_sidebar(main)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 16))

        right = self._build_right(main)
        right.grid(row=0, column=1, sticky="nsew")

    def _enable_drag_and_drop(self):
        if not DND_SUPPORT:
            return
        self._register_dnd_target(self)

    def _register_dnd_target(self, widget):
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)
            widget.dnd_bind("<<DragEnter>>", self._on_drag_enter)
            widget.dnd_bind("<<DragLeave>>", self._on_drag_leave)
        except Exception:
            return
        for child in widget.winfo_children():
            self._register_dnd_target(child)

    def _on_drag_enter(self, event):
        try:
            self._set_drop_zone_bg(BG_CARD3)
        except Exception:
            pass
        return event.action

    def _on_drag_leave(self, event):
        try:
            self._set_drop_zone_bg(BG_PANEL)
        except Exception:
            pass
        return event.action

    def _on_drop(self, event):
        try:
            paths = self.tk.splitlist(event.data)
        except Exception:
            paths = [event.data]
        self._set_drop_zone_bg(BG_PANEL)
        self._add_paths(paths, source="drop")
        return event.action

    def _build_header(self):
        hdr = tk.Frame(self, bg=BG_DARK, pady=0)
        hdr.pack(fill="x")

        tk.Frame(hdr, bg=BORDER_LIGHT, height=1).pack(fill="x")

        inner = tk.Frame(hdr, bg=BG_DARK, padx=26, pady=15)
        inner.pack(fill="x")
        inner.columnconfigure(1, weight=1)

        left = tk.Frame(inner, bg=BG_DARK)
        left.grid(row=0, column=0, sticky="w")

        mark = tk.Frame(left, bg=BG_DARK, padx=0, pady=0)
        mark.pack(side="left", padx=(0, 13))
        if self.logo_photo:
            tk.Label(mark, image=self.logo_photo, bg=BG_DARK).pack()
        else:
            tk.Label(mark, text="N", bg=BG_DARK, fg=TEXT_PRIMARY,
                     font=self.font_brand).pack()

        brand = tk.Frame(left, bg=BG_DARK)
        brand.pack(side="left")
        tk.Label(brand, text="NEXO IMÁGENES", bg=BG_DARK, fg=TEXT_PRIMARY,
                 font=self.font_brand).pack(anchor="w")
        tk.Label(brand, text=self._tracked("optimizador webp"),
                 bg=BG_DARK, fg=TEXT_MUTED,
                 font=self.font_micro).pack(anchor="w", pady=(2, 0))

        nav = tk.Frame(inner, bg=BG_DARK)
        nav.grid(row=0, column=1)
        for text in ("CONVERTIR", "REDIMENSIONAR", "WEBP"):
            fg = TEXT_PRIMARY if text == "CONVERTIR" else TEXT_MUTED
            tk.Label(nav, text=self._tracked(text), bg=BG_DARK, fg=fg,
                     font=self.font_micro).pack(side="left", padx=13)

        right = tk.Frame(inner, bg=BG_DARK)
        right.grid(row=0, column=2, sticky="e")

        # Badge HEIC
        heic_color = SUCCESS if HEIC_SUPPORT else TEXT_MUTED
        heic_text  = "HEIC activo" if HEIC_SUPPORT else "HEIC no instalado"
        self._badge(right, heic_text, fg=heic_color).pack(side="left", padx=(0, 8))

        dnd_color = SUCCESS if DND_SUPPORT else WARNING
        dnd_text = "Arrastrar activo" if DND_SUPPORT else "Arrastrar no instalado"
        self._badge(right, dnd_text, fg=dnd_color).pack(side="left", padx=(0, 8))

        fmts = "PNG · JPG · BMP · GIF · TIFF · WebP"
        if HEIC_SUPPORT:
            fmts += " · HEIC"
        tk.Label(right, text=fmts, bg=BG_DARK, fg=TEXT_MUTED,
                 font=self.font_small).pack(side="left")

        tk.Frame(hdr, bg=BORDER, height=1).pack(fill="x")

    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg=BG_CARD, width=330,
                           padx=18, pady=18,
                           highlightthickness=1,
                           highlightbackground=BORDER)
        sidebar.pack_propagate(False)

        def section(title):
            f = tk.Frame(sidebar, bg=BG_CARD)
            f.pack(fill="x", pady=(0, 6))
            tk.Label(f, text=self._tracked(title), bg=BG_CARD, fg=ACCENT_LIGHT,
                     font=self.font_micro).pack(anchor="w")
            tk.Frame(sidebar, bg=BORDER, height=1).pack(fill="x", pady=(0, 10))

        # ── Directorio de salida ────────────────────────────────────────────
        section("Directorio de salida")
        out_row = tk.Frame(sidebar, bg=BG_CARD)
        out_row.pack(fill="x", pady=(0, 12))
        self.out_entry = tk.Entry(out_row, textvariable=self.output_dir,
                                  bg=BG_CARD2, fg=TEXT_SEC, insertbackground=TEXT_PRIMARY,
                                  relief="flat", font=self.font_label,
                                  bd=1, highlightthickness=1,
                                  highlightbackground=BORDER,
                                  highlightcolor=ACCENT)
        self.out_entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        self._btn(out_row, "···", self._choose_output_dir,
                  bg=BG_CARD3, fg=TEXT_SEC, pad=(9, 6)).pack(side="left")

        # ── Calidad ─────────────────────────────────────────────────────────
        section("Calidad WebP")
        q_frame = tk.Frame(sidebar, bg=BG_CARD)
        q_frame.pack(fill="x", pady=(0, 8))
        for label in QUALITY_PRESETS:
            row = tk.Frame(q_frame, bg=BG_CARD)
            row.pack(fill="x", pady=2)
            rb = tk.Radiobutton(row, text=label,
                                variable=self.quality_label, value=label,
                                bg=BG_CARD, fg=TEXT_PRIMARY, selectcolor=BG_CARD3,
                                activebackground=BG_CARD, activeforeground=ACCENT,
                                font=self.font_label, cursor="hand2",
                                highlightthickness=0)
            rb.pack(side="left")

            if label == RECOMMENDED_QUALITY:
                tk.Label(row, text="RECOMENDADA", bg=BG_CARD3, fg=ACCENT_LIGHT,
                         font=self.font_micro,
                         padx=7, pady=2).pack(side="right")
            else:
                tk.Label(row, text=QUALITY_NOTES[label], bg=BG_CARD, fg=TEXT_MUTED,
                         font=self.font_small).pack(side="right")

        quality_tip = tk.Frame(sidebar, bg=BG_PANEL,
                               highlightthickness=1,
                               highlightbackground=BORDER)
        quality_tip.pack(fill="x", pady=(0, 12))
        tk.Label(quality_tip, text="Alta (80) es la opción recomendada",
                 bg=BG_PANEL, fg=TEXT_PRIMARY,
                 font=self.font_body_bold).pack(anchor="w", padx=10, pady=(8, 1))
        tk.Label(quality_tip,
                 text="Buen detalle visual con un peso competitivo para la mayoría de webs.",
                 bg=BG_PANEL, fg=TEXT_MUTED, wraplength=270, justify="left",
                 font=self.font_small).pack(anchor="w", padx=10, pady=(0, 9))

        self._check(sidebar, "Sin pérdida (lossless)", self.lossless)
        tk.Frame(sidebar, height=12, bg=BG_CARD).pack()

        # ── Redimensionar ───────────────────────────────────────────────────
        section("Redimensionar")
        self._check(sidebar, "Limitar tamaño máximo", self.resize_enabled,
                    command=self._toggle_resize)
        res_frame = tk.Frame(sidebar, bg=BG_CARD)
        res_frame.pack(fill="x", pady=(5, 8))
        self._labeled_entry(res_frame, "Ancho máx:", self.max_width, 0)
        self._labeled_entry(res_frame, "Alto máx:", self.max_height, 1)
        self.resize_entries = res_frame
        self._check(sidebar, "Recortar centro a formato 2:1", self.crop_2_1)
        tk.Label(sidebar, text="Pensado para banners, cards anchas y cabeceras.",
                 bg=BG_CARD, fg=TEXT_MUTED, wraplength=285, justify="left",
                 font=self.font_small).pack(anchor="w", pady=(0, 12))

        # ── Opciones ────────────────────────────────────────────────────────
        section("Opciones")
        self._check(sidebar, "Mantener metadatos EXIF", self.keep_meta)
        self._check(sidebar, "Sobreescribir si existe", self.overwrite)

        tk.Frame(sidebar, height=6, bg=BG_CARD).pack()
        suf_row = tk.Frame(sidebar, bg=BG_CARD)
        suf_row.pack(fill="x")
        tk.Label(suf_row, text="Sufijo al nombre:", bg=BG_CARD, fg=TEXT_SEC,
                 font=self.font_label).pack(side="left")
        tk.Entry(suf_row, textvariable=self.suffix, bg=BG_CARD2, fg=TEXT_PRIMARY,
                 insertbackground=TEXT_PRIMARY, relief="flat", width=8,
                 font=self.font_label, bd=1, highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT
                 ).pack(side="left", padx=(6, 0), ipady=4)

        # Spacer
        tk.Frame(sidebar, bg=BG_CARD).pack(fill="both", expand=True)

        # ── Botón principal ─────────────────────────────────────────────────
        self.run_btn = self._btn(sidebar, "▶  CONVERTIR TODO",
                                 self._start_conversion,
                                 bg=ACCENT, fg=BG_DARK,
                                 font=self.font_btn,
                                 pad=(12, 13))
        self.run_btn.pack(fill="x", pady=(0, 6))

        self.clear_btn = self._btn(sidebar, "✕  Limpiar lista",
                                   self._clear_list,
                                   bg=BG_CARD3, fg=TEXT_SEC,
                                   pad=(8, 9))
        self.clear_btn.pack(fill="x")

        # Stats
        self.stats_lbl = tk.Label(sidebar, text="", bg=BG_CARD, fg=TEXT_MUTED,
                                   font=self.font_small, justify="center")
        self.stats_lbl.pack(pady=(8, 0))

        return sidebar

    def _build_right(self, parent):
        right = tk.Frame(parent, bg=BG_DARK)

        # ── Zona drop / add ─────────────────────────────────────────────────
        self.drop_zone = tk.Frame(right, bg=BG_PANEL,
                                  pady=22, padx=24, cursor="hand2",
                                  highlightthickness=1,
                                  highlightbackground=BORDER_LIGHT)
        self.drop_zone.pack(fill="x")
        self.drop_zone.bind("<Button-1>", lambda e: self._add_files())
        self.drop_zone.bind("<Enter>",
                            lambda e: self._set_drop_zone_bg(BG_CARD))
        self.drop_zone.bind("<Leave>",
                            lambda e: self._set_drop_zone_bg(BG_PANEL))

        drop_left = tk.Frame(self.drop_zone, bg=BG_PANEL)
        drop_left.pack(side="left", fill="x", expand=True)

        tk.Label(drop_left, text=self._tracked("añadir imágenes"), bg=BG_PANEL, fg=ACCENT_LIGHT,
                 font=self.font_micro).pack(anchor="w")
        self.drop_hint = tk.Label(drop_left, text="", bg=BG_PANEL,
                                  fg=TEXT_PRIMARY, font=self.font_drop)
        self.drop_hint.pack(anchor="w", pady=(3, 0))
        self.drop_hint.bind("<Button-1>", lambda e: self._add_files())

        tk.Label(drop_left,
                 text="PNG · JPG · BMP · GIF · TIFF · WebP" +
                      (" · HEIC" if HEIC_SUPPORT else ""),
                 bg=BG_PANEL, fg=TEXT_MUTED,
                 font=self.font_small).pack(anchor="w", pady=(4, 0))

        add_btn = self._btn(self.drop_zone, "+  Seleccionar archivos",
                            self._add_files, bg=BG_CARD3, fg=TEXT_PRIMARY,
                            font=self.font_btn, pad=(14, 10))
        add_btn.pack(side="right")

        # ── Tabla ───────────────────────────────────────────────────────────
        tbl_frame = tk.Frame(right, bg=BG_CARD, highlightthickness=1,
                             highlightbackground=BORDER)
        tbl_frame.pack(fill="both", expand=True, pady=(14, 0))

        # Cabecera
        hdr_bg = BG_CARD
        hdr = tk.Frame(tbl_frame, bg=hdr_bg, pady=8)
        hdr.pack(fill="x")
        cols = [
            ("Archivo",          200, "w"),
            ("Formato",          60,  "center"),
            ("Tamaño original",  110, "center"),
            ("Dimensiones",      110, "center"),
            ("Tamaño WebP",      110, "center"),
            ("Ahorro",           80,  "center"),
            ("Estado",           100, "center"),
        ]
        for i, (name, width, anchor) in enumerate(cols):
            tk.Label(hdr, text=name, bg=hdr_bg, fg=TEXT_SEC,
                     font=self.font_head,
                     width=width//8, anchor=anchor
                     ).grid(row=0, column=i, padx=6, sticky="ew")
        tk.Frame(tbl_frame, bg=BORDER, height=1).pack(fill="x")

        # Canvas scrollable
        canvas_frame = tk.Frame(tbl_frame, bg=BG_PANEL)
        canvas_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg=BG_PANEL,
                                highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical",
                                  command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.table_inner = tk.Frame(self.canvas, bg=BG_PANEL)
        self.canvas_win = self.canvas.create_window(
            (0, 0), window=self.table_inner, anchor="nw")

        self.table_inner.bind("<Configure>", self._on_table_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-4>",   self._on_mousewheel)
        self.canvas.bind("<Button-5>",   self._on_mousewheel)

        # Barra de progreso global
        prog_frame = tk.Frame(right, bg=BG_CARD, padx=16, pady=11,
                              highlightthickness=1,
                              highlightbackground=BORDER)
        prog_frame.pack(fill="x")

        self.global_prog_lbl = tk.Label(prog_frame, text="Listo",
                                         bg=BG_CARD, fg=TEXT_SEC,
                                         font=self.font_label)
        self.global_prog_lbl.pack(side="left")

        self.global_prog_pct = tk.Label(prog_frame, text="",
                                         bg=BG_CARD, fg=ACCENT,
                                         font=self.font_head)
        self.global_prog_pct.pack(side="right")

        prog_bar_outer = tk.Frame(right, bg=BORDER, height=3)
        prog_bar_outer.pack(fill="x")
        prog_bar_outer.pack_propagate(False)
        self.prog_bar_inner = tk.Frame(prog_bar_outer, bg=ACCENT, height=3)
        self.prog_bar_inner.place(x=0, y=0, relheight=1, relwidth=0)
        self._prog_width = 0.0

        return right

    # ── Helpers UI ─────────────────────────────────────────────────────────────
    def _badge(self, parent, text, fg=TEXT_SEC):
        return tk.Label(parent, text=text, bg=BG_CARD2, fg=fg,
                        font=self.font_small, padx=10, pady=4,
                        highlightthickness=1, highlightbackground=BORDER)

    def _set_drop_zone_bg(self, color):
        self.drop_zone.configure(bg=color)
        for child in self.drop_zone.winfo_children():
            if isinstance(child, tk.Button):
                continue
            try:
                child.configure(bg=color)
            except Exception:
                pass
            for nested in child.winfo_children():
                if isinstance(nested, tk.Button):
                    continue
                try:
                    nested.configure(bg=color)
                except Exception:
                    pass

    def _btn(self, parent, text, command, bg=ACCENT, fg="white",
             font=None, pad=(8, 6)):
        if font is None:
            font = self.font_btn
        hover_bg = ACCENT_LIGHT if bg == ACCENT else BG_CARD2
        active_fg = BG_DARK if bg == ACCENT else TEXT_PRIMARY
        b = tk.Button(parent, text=text, command=command,
                      bg=bg, fg=fg, activebackground=hover_bg,
                      activeforeground=active_fg, relief="flat",
                      font=font, cursor="hand2",
                      padx=pad[0], pady=pad[1],
                      bd=0, highlightthickness=0)
        b.bind("<Enter>", lambda e: b.configure(bg=hover_bg))
        b.bind("<Leave>", lambda e: b.configure(bg=bg))
        return b

    def _check(self, parent, text, var, command=None):
        cb = tk.Checkbutton(parent, text=text, variable=var,
                            bg=BG_CARD, fg=TEXT_PRIMARY,
                            selectcolor=BG_CARD3,
                            activebackground=BG_CARD,
                            activeforeground=ACCENT,
                            font=self.font_label,
                            cursor="hand2",
                            command=command,
                            highlightthickness=0)
        cb.pack(anchor="w", pady=2)
        return cb

    def _labeled_entry(self, parent, label, var, row):
        tk.Label(parent, text=label, bg=BG_CARD, fg=TEXT_SEC,
                 font=self.font_label, width=12, anchor="w"
                 ).grid(row=row, column=0, sticky="w", pady=2)
        tk.Entry(parent, textvariable=var, bg=BG_CARD2, fg=TEXT_PRIMARY,
                 insertbackground=TEXT_PRIMARY, relief="flat", width=7,
                 font=self.font_label, bd=1, highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT
                 ).grid(row=row, column=1, sticky="w", padx=(6, 0), ipady=4)

    # ── Tabla rows ──────────────────────────────────────────────────────────────
    def _render_table(self):
        for w in self.table_inner.winfo_children():
            w.destroy()

        if not self.files:
            empty = tk.Frame(self.table_inner, bg=BG_PANEL, pady=46)
            empty.pack(fill="both", expand=True)
            if self.logo_photo:
                tk.Label(empty, image=self.logo_photo, bg=BG_PANEL).pack(pady=(0, 10))
            tk.Label(empty, text="Sin imágenes en la cola",
                     bg=BG_PANEL, fg=TEXT_SEC,
                     font=self.font_display).pack()
            tk.Label(empty, text="Añade archivos para ver aquí tamaño, ahorro y estado.",
                     bg=BG_PANEL, fg=TEXT_MUTED,
                     font=self.font_label).pack(pady=(5, 0))

        for i, row in enumerate(self.files):
            bg = BG_CARD if i % 2 == 0 else BG_CARD2
            self._render_row(i, row, bg)

        self._update_drop_hint()
        self._update_stats()
        if DND_SUPPORT:
            self._register_dnd_target(self.table_inner)

    def _render_row(self, i, row: FileRow, bg):
        f = tk.Frame(self.table_inner, bg=bg, pady=6)
        f.pack(fill="x")

        # Color indicador izquierdo
        status_colors = {
            "pendiente":  TEXT_MUTED,
            "procesando": ACCENT,
            "ok":         SUCCESS,
            "error":      ERROR,
        }
        indicator_color = status_colors.get(row.status, TEXT_MUTED)
        tk.Frame(f, bg=indicator_color, width=3).pack(side="left",
                                                       fill="y", padx=(0, 8))

        # Nombre
        ext = row.path.suffix.upper().lstrip(".")
        name_lbl = tk.Label(f, text=row.name, bg=bg, fg=TEXT_PRIMARY,
                            font=self.font_label, width=24,
                            anchor="w", cursor="hand2")
        name_lbl.pack(side="left", padx=4)
        name_lbl.bind("<Button-1>",
                      lambda e, p=row.path: self._reveal_file(p))

        # Formato
        tk.Label(f, text=ext, bg=bg, fg=ACCENT_LIGHT,
                 font=self.font_mono, width=6,
                 anchor="center").pack(side="left", padx=4)

        # Tamaño original
        orig = format_bytes(row.orig_size) if row.orig_size else "—"
        tk.Label(f, text=orig, bg=bg, fg=TEXT_SEC,
                 font=self.font_label, width=12,
                 anchor="center").pack(side="left", padx=4)

        # Dimensiones
        tk.Label(f, text=row.dims, bg=bg, fg=TEXT_SEC,
                 font=self.font_label, width=12,
                 anchor="center").pack(side="left", padx=4)

        # Tamaño WebP
        if row.out_size:
            out_txt = format_bytes(row.out_size)
            out_fg  = SUCCESS if row.out_size < row.orig_size else WARNING
        else:
            out_txt = "—"
            out_fg  = TEXT_MUTED
        tk.Label(f, text=out_txt, bg=bg, fg=out_fg,
                 font=self.font_label, width=12,
                 anchor="center").pack(side="left", padx=4)

        # Ahorro
        if row.out_size and row.orig_size:
            saving = (1 - row.out_size / row.orig_size) * 100
            sav_txt = f"{saving:+.1f}%"
            sav_fg  = SUCCESS if saving > 0 else ERROR
        else:
            sav_txt = "—"
            sav_fg  = TEXT_MUTED
        tk.Label(f, text=sav_txt, bg=bg, fg=sav_fg,
                 font=self.font_head, width=8,
                 anchor="center").pack(side="left", padx=4)

        # Estado
        status_txt = {
            "pendiente":  "⏳ Pendiente",
            "procesando": "⟳ Procesando",
            "ok":         "✓ Listo",
            "error":      "✗ Error",
        }.get(row.status, row.status)
        tk.Label(f, text=status_txt, bg=bg, fg=indicator_color,
                 font=self.font_label, width=12,
                 anchor="center").pack(side="left", padx=4)

        # Botón eliminar
        del_btn = tk.Button(f, text="✕", command=lambda r=row: self._remove_file(r),
                            bg=bg, fg=TEXT_MUTED,
                            relief="flat", font=self.font_small,
                            cursor="hand2", padx=4, pady=0,
                            bd=0, highlightthickness=0,
                            activebackground=ERROR,
                            activeforeground="white")
        del_btn.pack(side="right", padx=6)

        # Tooltip error
        if row.status == "error" and row.error_msg:
            err_lbl = tk.Label(f, text=f"  {row.error_msg}", bg=bg,
                               fg=ERROR, font=self.font_small)
            err_lbl.pack(side="left")

        tk.Frame(self.table_inner, bg=BORDER, height=1).pack(fill="x")

    def _update_drop_hint(self):
        n = len(self.files)
        if n == 0:
            self.drop_hint.configure(
                text="Arrastra imágenes aquí o selecciónalas")
        else:
            self.drop_hint.configure(
                text=f"{n} imagen{'es' if n != 1 else ''} en cola")

    def _update_stats(self):
        total = len(self.files)
        done  = sum(1 for r in self.files if r.status == "ok")
        err   = sum(1 for r in self.files if r.status == "error")
        if total == 0:
            self.stats_lbl.configure(text="")
            return
        saved = sum((r.orig_size - r.out_size)
                    for r in self.files
                    if r.out_size and r.orig_size)
        txt = f"{done}/{total} procesadas"
        if err:
            txt += f"  ·  {err} errores"
        if saved > 0:
            txt += f"\nAhorro total: {format_bytes(saved)}"
        self.stats_lbl.configure(text=txt)

    # ── Canvas scroll ───────────────────────────────────────────────────────────
    def _on_table_configure(self, e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, e):
        self.canvas.itemconfig(self.canvas_win, width=e.width)

    def _on_mousewheel(self, e):
        if e.num == 4:
            self.canvas.yview_scroll(-1, "units")
        elif e.num == 5:
            self.canvas.yview_scroll(1, "units")
        else:
            self.canvas.yview_scroll(-1 * (e.delta // 120), "units")

    # ── Acciones de archivos ────────────────────────────────────────────────────
    def _add_files(self):
        exts = " ".join(f"*{e}" for e in sorted(SUPPORTED_FORMATS))
        paths = filedialog.askopenfilenames(
            title="Seleccionar imágenes",
            filetypes=[
                ("Imágenes soportadas", exts),
                ("PNG",  "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("WebP", "*.webp"),
                ("BMP",  "*.bmp"),
                ("TIFF", "*.tiff *.tif"),
                ("GIF",  "*.gif"),
                ("HEIC", "*.heic *.heif"),
                ("Todos los archivos", "*.*"),
            ]
        )
        self._add_paths(paths, source="selector")

    def _normalize_path(self, raw_path):
        raw = str(raw_path).strip()
        if raw.startswith("file:"):
            parsed = urlparse(raw)
            raw = unquote(parsed.path)
            if sys.platform == "win32" and raw.startswith("/"):
                raw = raw[1:]
        return Path(raw).expanduser()

    def _iter_image_paths(self, raw_paths):
        for raw_path in raw_paths:
            path = self._normalize_path(raw_path)
            if path.is_dir():
                for child in sorted(path.rglob("*")):
                    if child.is_file() and child.suffix.lower() in SUPPORTED_FORMATS:
                        yield child
            elif path.is_file() and path.suffix.lower() in SUPPORTED_FORMATS:
                yield path

    def _add_paths(self, paths, source="selector"):
        added = 0
        skipped = 0
        existing = set()
        for row in self.files:
            try:
                existing.add(row.path.resolve())
            except Exception:
                existing.add(row.path)

        seen = set()
        candidates = list(self._iter_image_paths(paths))
        for path in candidates:
            try:
                key = path.resolve()
            except Exception:
                key = path
            if key in existing or key in seen:
                skipped += 1
                continue
            seen.add(key)
            self.files.append(FileRow(path))
            added += 1

        if added:
            self._render_table()
        if source == "drop":
            if added and skipped:
                self._toast(f"{added} imagen(es) añadida(s) · {skipped} ignorada(s)")
            elif added:
                self._toast(f"{added} imagen(es) añadida(s)")
            else:
                self._toast("No se encontraron imágenes soportadas")
        elif skipped:
            self._toast(f"{skipped} archivo(s) ignorado(s) (duplicado o formato no soportado)")

    def _remove_file(self, row: FileRow):
        self.files = [r for r in self.files if r is not row]
        self._render_table()

    def _clear_list(self):
        if not self.files:
            return
        if messagebox.askyesno("Limpiar lista",
                               f"¿Eliminar {len(self.files)} imagen(es) de la lista?",
                               parent=self):
            self.files.clear()
            self._render_table()
            self._set_progress(0, "Listo")

    def _choose_output_dir(self):
        d = filedialog.askdirectory(title="Directorio de salida")
        if d:
            self.output_dir.set(d)

    def _reveal_file(self, path: Path):
        import subprocess
        try:
            if sys.platform == "darwin":
                subprocess.run(["open", "-R", str(path)])
            elif sys.platform == "win32":
                subprocess.run(["explorer", "/select,", str(path)])
            else:
                subprocess.run(["xdg-open", str(path.parent)])
        except Exception:
            pass

    def _toggle_resize(self):
        state = "normal" if self.resize_enabled.get() else "disabled"
        for w in self.resize_entries.winfo_children():
            try:
                w.configure(state=state)
            except Exception:
                pass

    def _crop_to_aspect(self, img, aspect_w=2, aspect_h=1):
        width, height = img.size
        if width <= 0 or height <= 0:
            return img

        target_ratio = aspect_w / aspect_h
        current_ratio = width / height
        if abs(current_ratio - target_ratio) < 0.01:
            return img.copy()

        if current_ratio > target_ratio:
            new_width = int(height * target_ratio)
            left = max((width - new_width) // 2, 0)
            box = (left, 0, left + new_width, height)
        else:
            new_height = int(width / target_ratio)
            top = max((height - new_height) // 2, 0)
            box = (0, top, width, top + new_height)
        return img.crop(box)

    # ── Conversión ──────────────────────────────────────────────────────────────
    def _start_conversion(self):
        if self.processing:
            return
        pending = [r for r in self.files if r.status == "pendiente"]
        if not pending:
            # Si todos están "ok" o "error", preguntar si re-convertir
            total = len(self.files)
            if total == 0:
                self._toast("Añade imágenes primero")
                return
            if messagebox.askyesno("Reconvertir",
                                   "Todas las imágenes ya fueron procesadas.\n"
                                   "¿Volver a convertirlas?", parent=self):
                for r in self.files:
                    r.status = "pendiente"
                    r.out_path = None
                    r.out_size = None
                    r.error_msg = ""
                pending = self.files[:]
                self._render_table()
            else:
                return

        out_dir_str = self.output_dir.get().strip()
        if out_dir_str:
            out_dir = Path(out_dir_str)
            try:
                out_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo crear el directorio:\n{e}")
                return
        else:
            out_dir = None  # mismo directorio que el original

        quality   = QUALITY_PRESETS[self.quality_label.get()]
        lossless  = self.lossless.get()
        keep_meta = self.keep_meta.get()
        overwrite = self.overwrite.get()
        suffix    = self.suffix.get().strip()
        do_resize = self.resize_enabled.get()
        crop_2_1  = self.crop_2_1.get()
        try:
            max_w = max(1, self.max_width.get())
            max_h = max(1, self.max_height.get())
        except tk.TclError:
            messagebox.showerror("Error", "El ancho y el alto máximos deben ser números.")
            return

        self.processing = True
        self.run_btn.configure(state="disabled", text="⟳  Procesando…")

        def worker():
            total = len(pending)
            for idx, row in enumerate(pending):
                # Actualizar estado
                row.status = "procesando"
                self.after(0, self._render_table)
                self.after(0, lambda i=idx, t=total, n=row.name:
                           self._set_progress(i / t,
                                              f"Procesando {i+1}/{t}: {n}"))
                try:
                    # Directorio destino
                    dest_dir = out_dir if out_dir else row.path.parent
                    stem = row.path.stem + suffix
                    dest = dest_dir / (stem + ".webp")

                    if dest.exists() and not overwrite:
                        # Añadir contador
                        counter = 1
                        while dest.exists():
                            dest = dest_dir / f"{stem}_{counter}.webp"
                            counter += 1

                    with Image.open(row.path) as img:
                        img = ImageOps.exif_transpose(img)
                        exif_data = img.info.get("exif")

                        # Convertir a RGB/RGBA si hace falta
                        if img.mode in ("P", "LA", "PA"):
                            img = img.convert("RGBA")
                        elif img.mode not in ("RGB", "RGBA", "L"):
                            img = img.convert("RGB")

                        # Recorte centrado para formatos panorámicos 2:1
                        if crop_2_1:
                            img = self._crop_to_aspect(img, 2, 1)

                        # Redimensionar si está activado
                        if do_resize:
                            img.thumbnail((max_w, max_h), Image.LANCZOS)

                        # Preparar kwargs de guardado
                        save_kwargs = {
                            "format":   "WEBP",
                            "quality":  quality,
                            "lossless": lossless,
                        }
                        if keep_meta:
                            if exif_data:
                                save_kwargs["exif"] = exif_data

                        img.save(dest, **save_kwargs)

                    row.out_path = dest
                    row.out_size = dest.stat().st_size
                    row.status   = "ok"

                except Exception as e:
                    row.status    = "error"
                    row.error_msg = str(e)[:80]

                self.after(0, self._render_table)

            # Finalizar
            self.after(0, self._finish_conversion, pending)

        threading.Thread(target=worker, daemon=True).start()

    def _finish_conversion(self, processed):
        self.processing = False
        self.run_btn.configure(state="normal", text="▶  CONVERTIR TODO")

        ok    = sum(1 for r in processed if r.status == "ok")
        err   = sum(1 for r in processed if r.status == "error")
        saved = sum((r.orig_size - r.out_size)
                    for r in processed
                    if r.out_size and r.orig_size)

        self._set_progress(1.0, f"✓ Completado: {ok} convertidas, {err} errores")
        self._update_stats()

        msg = f"Conversión finalizada.\n\n"
        msg += f"✓ Convertidas: {ok}\n"
        if err:
            msg += f"✗ Errores:     {err}\n"
        if saved > 0:
            msg += f"\n💾 Espacio ahorrado: {format_bytes(saved)}"

        messagebox.showinfo("Nexo Imágenes — Resultado", msg, parent=self)

    def _set_progress(self, pct, text):
        self.global_prog_lbl.configure(text=text)
        self.global_prog_pct.configure(text=f"{int(pct*100)}%" if pct > 0 else "")
        self.prog_bar_inner.place(relwidth=min(pct, 1.0))
        self.update_idletasks()

    def _toast(self, msg, duration=3000):
        t = tk.Toplevel(self)
        t.overrideredirect(True)
        t.attributes("-topmost", True)
        t.configure(bg=BG_CARD2)
        lbl = tk.Label(t, text=msg, bg=BG_CARD2, fg=TEXT_PRIMARY,
                       font=self.font_label, padx=16, pady=10)
        lbl.pack()
        # Posicionar
        self.update_idletasks()
        x = self.winfo_x() + self.winfo_width()  // 2 - 150
        y = self.winfo_y() + self.winfo_height() - 80
        t.geometry(f"+{x}+{y}")
        self.after(duration, t.destroy)


# ── Entry point ────────────────────────────────────────────────────────────────
def main():
    # Comprobar dependencias
    missing = []
    try:
        import PIL
    except ImportError:
        missing.append("Pillow")

    if missing:
        print("ERROR: Dependencias faltantes:", ", ".join(missing))
        print("Instala con:  pip install", " ".join(missing))
        sys.exit(1)

    app = NexoImagenes()

    app.mainloop()


if __name__ == "__main__":
    main()
