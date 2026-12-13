# theme.py — Göktürk tema sistemi · Kloro
# Düz, hafif kırmızıya çalan zemin; varsayılan vurgu kırmızı; hap biçimli kontroller.

import json
from config import THEME_PATH

PALETTE = "gokturk-1"  # eski theme.json renkleri bu sürümle sıfırlanır

_raw:  dict = {}
_data: dict = {}


def load() -> dict:
    global _raw, _data
    try:
        with open(THEME_PATH, encoding="utf-8") as f:
            _raw = json.load(f)
    except Exception:
        _raw = _defaults_raw()
    if _raw.get("palette") != PALETTE:
        # Eski paletin kayıtlı renklerini at, yalnızca tema modunu koru
        _raw = {**_defaults_raw(), "mode": _raw.get("mode", "dark")}
        try:
            with open(THEME_PATH, "w", encoding="utf-8") as f:
                json.dump(_raw, f, indent=2, ensure_ascii=False)
        except Exception:
            pass
    mode  = _raw.get("mode", "dark")
    if mode not in ("dark", "light"):
        mode = "dark"
    # Varsayılanların üzerine kullanıcı değerleri — eksik anahtar asla hata vermez
    _data = dict(_defaults_raw()[mode])
    _data.update(_raw.get(mode, {}) or {})
    _data["font_family"] = _raw.get("font_family", "Inter, Segoe UI, system-ui")
    _data["font_size"]   = _raw.get("font_size", 13)
    _data["radius"]      = _raw.get("radius", 16)
    _data["mode"]        = mode
    acc = ACCENTS.get(_raw.get("accent", "kirmizi"), ACCENTS["kirmizi"])[mode]
    _data["accent"], _data["accent_dim"], _data["accent_glow"], _data["success"] = acc[0], acc[1], acc[2], acc[0]
    _data["accent_name"] = _raw.get("accent", "kirmizi")
    return _data


# Vurgu rengi seçenekleri: (koyu: renk, koyu ton, parıltı) / (açık: ...)
ACCENTS = {
    "yesil":   {"dark": ("#22c55e", "#15803d", "rgba(34,197,94,0.16)"),  "light": ("#16a34a", "#166534", "rgba(22,163,74,0.14)")},
    "mavi":    {"dark": ("#38bdf8", "#0369a1", "rgba(56,189,248,0.16)"), "light": ("#0284c7", "#075985", "rgba(2,132,199,0.14)")},
    "mor":     {"dark": ("#a78bfa", "#6d28d9", "rgba(167,139,250,0.16)"), "light": ("#7c3aed", "#5b21b6", "rgba(124,58,237,0.14)")},
    "turuncu": {"dark": ("#fb923c", "#c2410c", "rgba(251,146,60,0.16)"), "light": ("#ea580c", "#9a3412", "rgba(234,88,12,0.14)")},
    "pembe":   {"dark": ("#f472b6", "#be185d", "rgba(244,114,182,0.16)"), "light": ("#db2777", "#9d174d", "rgba(219,39,119,0.14)")},
    "kirmizi": {"dark": ("#ef4444", "#b91c1c", "rgba(239,68,68,0.16)"), "light": ("#dc2626", "#991b1b", "rgba(220,38,38,0.12)")},
}
ACCENT_NAMES = {"kirmizi": "Kırmızı", "turuncu": "Turuncu", "pembe": "Pembe", "mor": "Mor", "mavi": "Mavi", "yesil": "Yeşil"}


def set_accent(name: str):
    if name not in ACCENTS:
        return
    _raw["accent"] = name
    try:
        with open(THEME_PATH, "w", encoding="utf-8") as f:
            json.dump(_raw, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    load()


def reload() -> dict:
    return load()


def set_mode(mode: str):
    _raw["mode"] = mode
    try:
        with open(THEME_PATH, "w", encoding="utf-8") as f:
            json.dump(_raw, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    load()


def toggle_mode():
    set_mode("light" if _raw.get("mode") == "dark" else "dark")


def get(key: str, default="") -> str:
    return str(_data.get(key, default))


def logo_path() -> str:
    import os
    from config import RES_DIR
    name = _data.get("logo", "logo_dark.png")
    return os.path.join(RES_DIR, name)


def _defaults_raw() -> dict:
    return {
        "mode": "dark",
        "dark": {
            "background": "#120809",
            "surface": "#1a0d0e",
            "surface2": "#221113",
            "surface3": "#2e1618",
            "border": "#2a1517",
            "border2": "#3d2023",
            "accent": "#ef4444",
            "accent_dim": "#b91c1c",
            "accent_glow": "rgba(239,68,68,0.16)",
            "accent_text": "#1a0505",
            "text": "#f7ecec",
            "text_dim": "#d2b4b6",
            "text_muted": "#a8898c",
            "muted": "#a8898c",
            "info": "#38bdf8",
            "success": "#22c55e",
            "warning": "#fbbf24",
            "error": "#f87171",
            "logo": "logo_dark.png",
        },
        "light": {
            "background": "#f8eded",
            "surface": "#fdf7f7",
            "surface2": "#ffffff",
            "surface3": "#f3dfe0",
            "border": "#ecd6d7",
            "border2": "#dfc0c2",
            "accent": "#dc2626",
            "accent_dim": "#991b1b",
            "accent_glow": "rgba(220,38,38,0.12)",
            "accent_text": "#ffffff",
            "text": "#241012",
            "text_dim": "#5a3a3d",
            "text_muted": "#7a5a5d",
            "muted": "#7a5a5d",
            "info": "#0e7490",
            "success": "#16a34a",
            "warning": "#b45309",
            "error": "#b91c1c",
            "logo": "logo_light.png",
        },
        "font_family": "Inter, Segoe UI, system-ui",
        "font_size": 13,
        "radius": 16,
        "palette": PALETTE,
    }


def _lift(hex_color: str, k: float) -> str:
    """Vurgu rengini beyaza doğru açar (butonun üstündeki ışık; her vurgu renginde kendi tonu)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[j:j + 2], 16) for j in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(int(c + (255 - c) * k) for c in (r, g, b))


def build_qss() -> str:
    if not _data:
        load()
    defaults = _defaults_raw()["dark"]
    d = {**defaults, **_data} if _data else defaults
    ff = d.get("font_family", "Inter, Segoe UI, system-ui")
    fs = int(d.get("font_size", 13))
    r  = int(d.get("radius", 12))
    is_dark = d.get("mode", "dark") == "dark"

    return f"""
/* ── Temel ── */
* {{
    font-family: "{ff}";
    font-size: {fs}px;
    color: {d['text']};
    outline: none;
}}
QMainWindow, QWidget#main_root {{
    background: {d['background']};
}}
QWidget {{
    background: transparent;
}}

/* ── Scrollbar — ince ve zarif ── */
QScrollBar:vertical {{
    background: transparent;
    width: 5px;
    margin: 0;
    border: none;
}}
QScrollBar::handle:vertical {{
    background: {d['border2']};
    border-radius: 3px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {d['text_muted']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
    height: 0;
}}
QScrollBar:horizontal {{
    height: 5px;
    background: transparent;
    border: none;
}}
QScrollBar::handle:horizontal {{
    background: {d['border2']};
    border-radius: 3px;
}}
QScrollArea {{
    background: transparent;
    border: none;
}}

/* ── Input alanları ── */
QLineEdit, QPlainTextEdit {{
    background: {d['surface2']};
    border: 1px solid {d['border2']};
    border-radius: 18px;
    padding: 8px 14px;
    color: {d['text']};
    selection-background-color: {d['accent_dim']};
}}
QLineEdit:focus, QPlainTextEdit:focus {{
    border: 1px solid {d['accent']};
    background: {d['surface3']};
}}
QLineEdit:hover, QPlainTextEdit:hover {{
    border-color: {d['border2']};
}}
QTextEdit {{
    background: {d['surface2']};
    border: 1px solid {d['border']};
    border-radius: {r}px;
    padding: 8px 12px;
    color: {d['text']};
}}

/* ── Butonlar ── */
QPushButton {{
    background: {d['surface2']};
    border: 1px solid {d['border2']};
    border-radius: 17px;
    min-height: 20px;
    padding: 7px 18px;
    color: {d['text_dim']};
    font-weight: 500;
}}
QPushButton:hover {{
    background: {d['surface3']};
    color: {d['text']};
    border-color: {d['text_muted']};
}}
QPushButton:pressed {{
    background: {d['border2']};
}}
QPushButton:disabled {{
    color: {d['text_muted']};
    background: {d['surface']};
    border-color: {d['border']};
}}
QPushButton#primary {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {_lift(d['accent'], 0.45 if is_dark else 0.3)}, stop:0.45 {d['accent']}, stop:1 {d['accent_dim']});
    color: {d['accent_text']};
    border: none;
    font-weight: 600;
}}
QPushButton#primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {_lift(d['accent'], 0.65 if is_dark else 0.45)}, stop:0.45 {d['accent']}, stop:1 {d['accent_dim']});
}}
QPushButton#primary:pressed {{
    background: {d['accent_dim']};
}}
QPushButton#danger {{
    background: transparent;
    border: 1px solid {d['error']};
    color: {d['error']};
}}
QPushButton#danger:hover {{
    background: {d['error']};
    color: white;
}}

/* ── Tab widget ── */
QTabWidget::pane {{
    border: 1px solid {d['border']};
    background: {d['surface']};
    border-radius: {r}px;
    top: -1px;
}}
QTabBar {{
    background: transparent;
}}
QTabBar::tab {{
    background: transparent;
    color: {d['text_muted']};
    border: none;
    border-bottom: 2px solid transparent;
    padding: 7px 18px;
    margin-right: 2px;
    font-size: 12px;
    font-weight: 500;
}}
QTabBar::tab:selected {{
    color: {d['accent']};
    border-bottom: 2px solid {d['accent']};
}}
QTabBar::tab:hover:!selected {{
    color: {d['text_dim']};
}}
QTabBar::close-button {{
    image: none;
    subcontrol-position: right;
    padding: 2px;
}}

/* ── Liste widget ── */
QListWidget {{
    background: transparent;
    border: none;
    outline: none;
}}
QListWidget::item {{
    padding: 9px 14px;
    border-radius: 17px;
    color: {d['text_dim']};
    font-size: 12px;
    margin: 1px 0;
}}
QListWidget::item:hover {{
    background: {d['surface3']};
    color: {d['text']};
}}
QListWidget::item:selected {{
    background: {d['accent_glow']};
    color: {d['accent']};
}}

/* ── Progress bar ── */
QProgressBar {{
    background: {d['border']};
    border: none;
    border-radius: 3px;
    height: 4px;
}}
QProgressBar::chunk {{
    background: {d['accent']};
    border-radius: 3px;
}}

/* ── Combobox ── */
QComboBox {{
    background: {d['surface2']};
    border: 1px solid {d['border2']};
    border-radius: {r}px;
    padding: 6px 12px;
    color: {d['text']};
}}
QComboBox:hover {{
    border-color: {d['text_muted']};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background: {d['surface2']};
    border: 1px solid {d['border2']};
    border-radius: {r}px;
    color: {d['text']};
    selection-background-color: {d['surface3']};
    outline: none;
}}

/* ── Menu ── */
QMenu {{
    background: {d['surface2']};
    border: 1px solid {d['border2']};
    border-radius: {r}px;
    padding: 6px 4px;
    color: {d['text']};
}}
QMenu::item {{
    padding: 8px 20px 8px 14px;
    border-radius: 8px;
    margin: 1px 4px;
    font-size: 12px;
}}
QMenu::item:selected {{
    background: {d['surface3']};
    color: {d['text']};
}}
QMenu::separator {{
    height: 1px;
    background: {d['border']};
    margin: 4px 8px;
}}

/* ── Frame / Kart ── */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    background: transparent;
    border: none;
    border-top: 1px solid {d['border']};
}}

/* ── Tooltip ── */
QToolTip {{
    background: {d['surface3']};
    color: {d['text']};
    border: 1px solid {d['border2']};
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 11px;
}}

/* ── Splitter ── */
QSplitter::handle {{
    background: {d['border']};
}}
QSplitter::handle:horizontal {{
    width: 1px;
}}
QSplitter::handle:vertical {{
    height: 1px;
}}
"""
