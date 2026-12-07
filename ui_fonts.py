"""
botyaraPAD - Bundled Offline Fonts
Загрузка и управление встроенными офлайн-шрифтами из assets/fonts/.
"""

import os
import glob
import sys
from PyQt5.QtGui import QFontDatabase, QFont
from PyQt5.QtWidgets import QApplication


# PyInstaller extracts bundled data under _MEIPASS; in a source checkout use
# the directory containing this module. This keeps resource lookup independent
# of the current working directory.
RESOURCE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
FONTS_DIR = os.path.join(RESOURCE_DIR, "assets", "fonts")
DEFAULT_FONT_FAMILY = "Golos Text"

# Упорядоченный список встроенных шрифтов (все поддерживают кириллицу и латиницу)
BUNDLED_FONTS = [
    ("Golos Text", "Golos Text (современный UI)"),
    ("IBM Plex Sans", "IBM Plex Sans (чёткий UI)"),
    ("Fira Sans", "Fira Sans (классический)"),
    ("Ubuntu", "Ubuntu (мягкий Linux UI)"),
    ("Roboto", "Roboto (нейтральный)"),
    ("Source Sans 3", "Source Sans 3 (чистый)"),
    ("Montserrat", "Montserrat (геометрический)"),
    ("PT Sans", "PT Sans (универсальный)"),
    ("Play", "Play (игровой техно)"),
    ("Philosopher", "Philosopher (выразительный)"),
    ("JetBrains Mono", "JetBrains Mono (моноширинный)"),
    ("IBM Plex Mono", "IBM Plex Mono (моноширинный)"),
]

BUNDLED_FONT_IDS = [fid for fid, _ in BUNDLED_FONTS]

_fonts_loaded = False
_loaded_families: list[str] = []


def load_bundled_fonts() -> list[str]:
    """Загрузить все TTF/OTF шрифты из assets/fonts/ в QFontDatabase (однократно)."""
    global _fonts_loaded, _loaded_families
    if _fonts_loaded:
        return list(_loaded_families)

    families_set = set()
    if os.path.isdir(FONTS_DIR):
        pattern_ttf = os.path.join(FONTS_DIR, "**", "*.ttf")
        pattern_otf = os.path.join(FONTS_DIR, "**", "*.otf")
        font_files = sorted(glob.glob(pattern_ttf, recursive=True) + glob.glob(pattern_otf, recursive=True))
        for path in font_files:
            fid = QFontDatabase.addApplicationFont(path)
            if fid >= 0:
                families_set.update(QFontDatabase.applicationFontFamilies(fid))

    _loaded_families = sorted(families_set)
    _fonts_loaded = True
    return list(_loaded_families)


def resolve_font_family(font_family: str) -> str:
    """Вернуть валидное семейство встроенного шрифта (с фоллбэком на DEFAULT_FONT_FAMILY)."""
    load_bundled_fonts()
    if font_family in BUNDLED_FONT_IDS:
        return font_family
    if DEFAULT_FONT_FAMILY in _loaded_families:
        return DEFAULT_FONT_FAMILY
    if _loaded_families:
        return _loaded_families[0]
    return DEFAULT_FONT_FAMILY


def apply_app_font(font_family: str = DEFAULT_FONT_FAMILY, pixel_size: int = 13) -> str:
    """Применить выбранный встроенный шрифт к QApplication."""
    resolved = resolve_font_family(font_family)
    app = QApplication.instance()
    if app is not None:
        font = QFont(resolved)
        font.setPixelSize(pixel_size)
        app.setFont(font)
    return resolved
