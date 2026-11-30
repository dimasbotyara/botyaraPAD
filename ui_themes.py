"""
botyaraPAD - Themes Registry & QSS Builder
Коллекция цветовых тем и генератор стилей QSS.
"""

import os
import tempfile
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor, QBrush, QPen

from ui_icons import make_icon
from ui_fonts import resolve_font_family, DEFAULT_FONT_FAMILY


THEMES = {
    "dark": {
        "name": "Catppuccin Mocha (тёмная)",
        "is_light": False,
        "bg": "#1e1e2e",
        "bg_alt": "#181825",
        "surface": "#262738",
        "surface_2": "#313244",
        "surface_hover": "#3b3d52",
        "border": "#393b50",
        "border_strong": "#45475a",
        "text": "#cdd6f4",
        "subtext": "#a6adc8",
        "muted": "#7f849c",
        "accent": "#89b4fa",
        "accent_hover": "#a6c8ff",
        "accent_pressed": "#74a4f4",
        "on_accent": "#11111b",
        "selected_bg": "#2a2c42",
        "row_hover": "#242538",
        "tab_bg": "#252636",
        "tab_hover": "#2d2e42",
        "green": "#a6e3a1",
        "green_bg": "#1f3329",
        "green_border": "#365947",
        "red": "#f38ba8",
        "red_hover": "#f6a4bb",
        "red_pressed": "#e07291",
        "red_bg": "#3b232d",
        "red_border": "#6b3549",
        "yellow": "#f9e2af",
        "yellow_bg": "#3c3527",
        "yellow_border": "#6b5c3b",
        "keybind_bg": "#313244",
        "keybind_border": "#45475a",
        "keybind_text": "#f9e2af",
    },
    "light": {
        "name": "Catppuccin Latte (светлая)",
        "is_light": True,
        "bg": "#eff1f5",
        "bg_alt": "#e6e9ef",
        "surface": "#ffffff",
        "surface_2": "#dce0e8",
        "surface_hover": "#ccd0da",
        "border": "#ccd0da",
        "border_strong": "#bcc0cc",
        "text": "#4c4f69",
        "subtext": "#5c5f77",
        "muted": "#7c7f93",
        "accent": "#1e66f5",
        "accent_hover": "#3577f7",
        "accent_pressed": "#1656d6",
        "on_accent": "#ffffff",
        "selected_bg": "#eef3fe",
        "row_hover": "#f8f9fc",
        "tab_bg": "#dce0e8",
        "tab_hover": "#e2e5ed",
        "green": "#2e851b",
        "green_bg": "#e4f3e1",
        "green_border": "#a9d6a0",
        "red": "#d20f39",
        "red_hover": "#e2254e",
        "red_pressed": "#b50c30",
        "red_bg": "#fbe3e8",
        "red_border": "#eba0ac",
        "yellow": "#b5650d",
        "yellow_bg": "#f9eed9",
        "yellow_border": "#ebd1a4",
        "keybind_bg": "#f9eed9",
        "keybind_border": "#ebd1a4",
        "keybind_text": "#b5650d",
    },
    "catppuccin_frappe": {
        "name": "Catppuccin Frappé",
        "is_light": False,
        "bg": "#303446",
        "bg_alt": "#292c3c",
        "surface": "#363a4f",
        "surface_2": "#414559",
        "surface_hover": "#51576d",
        "border": "#494d64",
        "border_strong": "#5b6078",
        "text": "#c6d0f5",
        "subtext": "#b5bfe2",
        "muted": "#838ba7",
        "accent": "#8caaee",
        "accent_hover": "#a5bdf4",
        "accent_pressed": "#7496e4",
        "on_accent": "#232634",
        "selected_bg": "#3b4059",
        "row_hover": "#35394c",
        "tab_bg": "#363a4f",
        "tab_hover": "#414559",
        "green": "#a6d189",
        "green_bg": "#2f4135",
        "green_border": "#4b6953",
        "red": "#e78284",
        "red_hover": "#ee9b9d",
        "red_pressed": "#d66b6d",
        "red_bg": "#483039",
        "red_border": "#784856",
        "yellow": "#e5c890",
        "yellow_bg": "#474134",
        "yellow_border": "#75694e",
        "keybind_bg": "#414559",
        "keybind_border": "#5b6078",
        "keybind_text": "#e5c890",
    },
    "gruvbox_dark": {
        "name": "Gruvbox Dark",
        "is_light": False,
        "bg": "#282828",
        "bg_alt": "#1d2021",
        "surface": "#32302f",
        "surface_2": "#3c3836",
        "surface_hover": "#504945",
        "border": "#3c3836",
        "border_strong": "#504945",
        "text": "#ebdbb2",
        "subtext": "#d5c4a1",
        "muted": "#928374",
        "accent": "#fabd2f",
        "accent_hover": "#fccb56",
        "accent_pressed": "#d79921",
        "on_accent": "#1d2021",
        "selected_bg": "#3c3528",
        "row_hover": "#32302f",
        "tab_bg": "#32302f",
        "tab_hover": "#3c3836",
        "green": "#b8bb26",
        "green_bg": "#2d331d",
        "green_border": "#545d2a",
        "red": "#fb4934",
        "red_hover": "#fc6b5a",
        "red_pressed": "#cc241d",
        "red_bg": "#3f221f",
        "red_border": "#6e332d",
        "yellow": "#fabd2f",
        "yellow_bg": "#3d331e",
        "yellow_border": "#6d582b",
        "keybind_bg": "#3c3836",
        "keybind_border": "#504945",
        "keybind_text": "#fe8019",
    },
    "gruvbox_light": {
        "name": "Gruvbox Light",
        "is_light": True,
        "bg": "#fbf1c7",
        "bg_alt": "#f2e5bc",
        "surface": "#fff8dc",
        "surface_2": "#ebdbb2",
        "surface_hover": "#d5c4a1",
        "border": "#d5c4a1",
        "border_strong": "#bdae93",
        "text": "#3c3836",
        "subtext": "#504945",
        "muted": "#7c6f64",
        "accent": "#c44d07",
        "accent_hover": "#d96116",
        "accent_pressed": "#a33c02",
        "on_accent": "#fbf1c7",
        "selected_bg": "#f5e3ba",
        "row_hover": "#fdf5d7",
        "tab_bg": "#ebdbb2",
        "tab_hover": "#f2e5bc",
        "green": "#635f09",
        "green_bg": "#e7e5bd",
        "green_border": "#b5b158",
        "red": "#cc241d",
        "red_hover": "#dd3b34",
        "red_pressed": "#9d0006",
        "red_bg": "#f7d9d4",
        "red_border": "#de9e96",
        "yellow": "#945c09",
        "yellow_bg": "#f5e6bf",
        "yellow_border": "#d6b874",
        "keybind_bg": "#f2e5bc",
        "keybind_border": "#d5c4a1",
        "keybind_text": "#af3a03",
    },
    "ayu_dark": {
        "name": "Ayu Dark",
        "is_light": False,
        "bg": "#0d1017",
        "bg_alt": "#0a0d13",
        "surface": "#131721",
        "surface_2": "#1c2230",
        "surface_hover": "#252d3f",
        "border": "#1e2433",
        "border_strong": "#2d364b",
        "text": "#bfbdb6",
        "subtext": "#9da2ad",
        "muted": "#6c7380",
        "accent": "#ffb454",
        "accent_hover": "#ffc478",
        "accent_pressed": "#e69a38",
        "on_accent": "#0d1017",
        "selected_bg": "#1e2433",
        "row_hover": "#151a26",
        "tab_bg": "#131721",
        "tab_hover": "#1a202e",
        "green": "#aad94c",
        "green_bg": "#1c2919",
        "green_border": "#3d5932",
        "red": "#f07178",
        "red_hover": "#f48c92",
        "red_pressed": "#d9555d",
        "red_bg": "#2e1a20",
        "red_border": "#5e303b",
        "yellow": "#ffb454",
        "yellow_bg": "#2d2418",
        "yellow_border": "#5c4729",
        "keybind_bg": "#1c2230",
        "keybind_border": "#2d364b",
        "keybind_text": "#ffb454",
    },
    "ayu_mirage": {
        "name": "Ayu Mirage",
        "is_light": False,
        "bg": "#1f2430",
        "bg_alt": "#171b24",
        "surface": "#242936",
        "surface_2": "#2d3343",
        "surface_hover": "#384054",
        "border": "#303647",
        "border_strong": "#414960",
        "text": "#cccac2",
        "subtext": "#a6aab5",
        "muted": "#707a8c",
        "accent": "#ffcc66",
        "accent_hover": "#ffd98c",
        "accent_pressed": "#ebb244",
        "on_accent": "#171b24",
        "selected_bg": "#2f3647",
        "row_hover": "#272d3b",
        "tab_bg": "#242936",
        "tab_hover": "#2d3343",
        "green": "#bae67e",
        "green_bg": "#263626",
        "green_border": "#486942",
        "red": "#f28779",
        "red_hover": "#f6a195",
        "red_pressed": "#db695b",
        "red_bg": "#3b2629",
        "red_border": "#6b3f44",
        "yellow": "#ffd173",
        "yellow_bg": "#383123",
        "yellow_border": "#695a3c",
        "keybind_bg": "#2d3343",
        "keybind_border": "#414960",
        "keybind_text": "#ffd173",
    },
    "ayu_light": {
        "name": "Ayu Light",
        "is_light": True,
        "bg": "#f8f9fa",
        "bg_alt": "#eff1f3",
        "surface": "#ffffff",
        "surface_2": "#e4e7eb",
        "surface_hover": "#d7dce2",
        "border": "#dce0e5",
        "border_strong": "#c6ccd4",
        "text": "#5c6166",
        "subtext": "#6c737c",
        "muted": "#8a9199",
        "accent": "#d96312",
        "accent_hover": "#eb7726",
        "accent_pressed": "#b84e07",
        "on_accent": "#ffffff",
        "selected_bg": "#fff3e8",
        "row_hover": "#fbfcfd",
        "tab_bg": "#e9ecef",
        "tab_hover": "#f1f3f5",
        "green": "#458f22",
        "green_bg": "#eaf6e4",
        "green_border": "#b5df9f",
        "red": "#d43535",
        "red_hover": "#e34f4f",
        "red_pressed": "#b52424",
        "red_bg": "#fceaea",
        "red_border": "#f0b0b0",
        "yellow": "#a65d00",
        "yellow_bg": "#fdf3df",
        "yellow_border": "#edd09b",
        "keybind_bg": "#fff3e8",
        "keybind_border": "#f5cca6",
        "keybind_text": "#c96418",
    },
    "dracula": {
        "name": "Dracula",
        "is_light": False,
        "bg": "#282a36",
        "bg_alt": "#21222c",
        "surface": "#2f3241",
        "surface_2": "#383b4d",
        "surface_hover": "#44475a",
        "border": "#3c3f52",
        "border_strong": "#4d5168",
        "text": "#f8f8f2",
        "subtext": "#c4c7d9",
        "muted": "#6272a4",
        "accent": "#bd93f9",
        "accent_hover": "#cca8fc",
        "accent_pressed": "#a475eb",
        "on_accent": "#1e1f29",
        "selected_bg": "#3c3654",
        "row_hover": "#313445",
        "tab_bg": "#2f3241",
        "tab_hover": "#383b4d",
        "green": "#50fa7b",
        "green_bg": "#203b2c",
        "green_border": "#376e4f",
        "red": "#ff5555",
        "red_hover": "#ff7777",
        "red_pressed": "#e03e3e",
        "red_bg": "#42232a",
        "red_border": "#753844",
        "yellow": "#f1fa8c",
        "yellow_bg": "#3c3d26",
        "yellow_border": "#6b6e3e",
        "keybind_bg": "#383b4d",
        "keybind_border": "#4d5168",
        "keybind_text": "#ff79c6",
    },
    "nord": {
        "name": "Nord",
        "is_light": False,
        "bg": "#2e3440",
        "bg_alt": "#242933",
        "surface": "#3b4252",
        "surface_2": "#434c5e",
        "surface_hover": "#4c566a",
        "border": "#3f4758",
        "border_strong": "#4c566a",
        "text": "#eceff4",
        "subtext": "#d8dee9",
        "muted": "#8894ab",
        "accent": "#88c0d0",
        "accent_hover": "#9fd0de",
        "accent_pressed": "#70adc0",
        "on_accent": "#242933",
        "selected_bg": "#3b4859",
        "row_hover": "#353c4a",
        "tab_bg": "#353b49",
        "tab_hover": "#3e4656",
        "green": "#a3be8c",
        "green_bg": "#2d3b32",
        "green_border": "#4c6655",
        "red": "#d4747d",
        "red_hover": "#e08991",
        "red_pressed": "#b85963",
        "red_bg": "#36232a",
        "red_border": "#6b434f",
        "yellow": "#ebcb8b",
        "yellow_bg": "#3f3a2e",
        "yellow_border": "#6e634b",
        "keybind_bg": "#434c5e",
        "keybind_border": "#586379",
        "keybind_text": "#ebcb8b",
    },
    "tokyo_night": {
        "name": "Tokyo Night",
        "is_light": False,
        "bg": "#1a1b26",
        "bg_alt": "#16161e",
        "surface": "#222434",
        "surface_2": "#292e42",
        "surface_hover": "#343b55",
        "border": "#2a2e42",
        "border_strong": "#3b4261",
        "text": "#c0caf5",
        "subtext": "#a9b1d6",
        "muted": "#565f89",
        "accent": "#7aa2f7",
        "accent_hover": "#93b4f9",
        "accent_pressed": "#618be6",
        "on_accent": "#15161e",
        "selected_bg": "#28304a",
        "row_hover": "#202333",
        "tab_bg": "#202230",
        "tab_hover": "#282b3d",
        "green": "#9ece6a",
        "green_bg": "#1f2e26",
        "green_border": "#3c5947",
        "red": "#f7768e",
        "red_hover": "#f993a6",
        "red_pressed": "#e05c75",
        "red_bg": "#331e28",
        "red_border": "#613247",
        "yellow": "#e0af68",
        "yellow_bg": "#302920",
        "yellow_border": "#5c4c36",
        "keybind_bg": "#292e42",
        "keybind_border": "#3b4261",
        "keybind_text": "#bb9af7",
    },
    "one_dark": {
        "name": "One Dark Pro",
        "is_light": False,
        "bg": "#282c34",
        "bg_alt": "#21252b",
        "surface": "#2c313c",
        "surface_2": "#353b45",
        "surface_hover": "#414855",
        "border": "#353b45",
        "border_strong": "#464e5c",
        "text": "#abb2bf",
        "subtext": "#9da5b4",
        "muted": "#6c7484",
        "accent": "#61afef",
        "accent_hover": "#7dc0f4",
        "accent_pressed": "#479ae0",
        "on_accent": "#1e2227",
        "selected_bg": "#2e394a",
        "row_hover": "#2e333d",
        "tab_bg": "#2c313a",
        "tab_hover": "#353b45",
        "green": "#98c379",
        "green_bg": "#263628",
        "green_border": "#446348",
        "red": "#e06c75",
        "red_hover": "#e8888f",
        "red_pressed": "#ca535c",
        "red_bg": "#3a252a",
        "red_border": "#663c46",
        "yellow": "#e5c07b",
        "yellow_bg": "#383226",
        "yellow_border": "#63573f",
        "keybind_bg": "#353b45",
        "keybind_border": "#464e5c",
        "keybind_text": "#e5c07b",
    },
    "rose_pine": {
        "name": "Rosé Pine",
        "is_light": False,
        "bg": "#191724",
        "bg_alt": "#13111c",
        "surface": "#1f1d2e",
        "surface_2": "#26233a",
        "surface_hover": "#312d4a",
        "border": "#2a273f",
        "border_strong": "#403d52",
        "text": "#e0def4",
        "subtext": "#c4c1dc",
        "muted": "#6e6a86",
        "accent": "#ebbcba",
        "accent_hover": "#f2cecc",
        "accent_pressed": "#d9a2a0",
        "on_accent": "#191724",
        "selected_bg": "#2d263b",
        "row_hover": "#211e30",
        "tab_bg": "#1f1d2e",
        "tab_hover": "#26233a",
        "green": "#9ccfd8",
        "green_bg": "#1e2e36",
        "green_border": "#3b5c69",
        "red": "#eb6f92",
        "red_hover": "#f08ca8",
        "red_pressed": "#d65277",
        "red_bg": "#361e2a",
        "red_border": "#66344d",
        "yellow": "#f6c177",
        "yellow_bg": "#332a22",
        "yellow_border": "#614e3a",
        "keybind_bg": "#26233a",
        "keybind_border": "#403d52",
        "keybind_text": "#f6c177",
    },
    "solarized_dark": {
        "name": "Solarized Dark",
        "is_light": False,
        "bg": "#002b36",
        "bg_alt": "#00212b",
        "surface": "#073642",
        "surface_2": "#0d4452",
        "surface_hover": "#155464",
        "border": "#0e4350",
        "border_strong": "#205a68",
        "text": "#eee8d5",
        "subtext": "#93a1a1",
        "muted": "#657b83",
        "accent": "#268bd2",
        "accent_hover": "#429ee0",
        "accent_pressed": "#1a71ad",
        "on_accent": "#001b22",
        "selected_bg": "#0b4658",
        "row_hover": "#06333f",
        "tab_bg": "#073642",
        "tab_hover": "#0c4250",
        "green": "#9eb314",
        "green_bg": "#193518",
        "green_border": "#3b611d",
        "red": "#eb524f",
        "red_hover": "#f2726f",
        "red_pressed": "#c93532",
        "red_bg": "#351e22",
        "red_border": "#693237",
        "yellow": "#cfa00a",
        "yellow_bg": "#2f2e16",
        "yellow_border": "#5e571f",
        "keybind_bg": "#0d4452",
        "keybind_border": "#205a68",
        "keybind_text": "#f07a48",
    },
    "solarized_light": {
        "name": "Solarized Light",
        "is_light": True,
        "bg": "#fdf6e3",
        "bg_alt": "#eee8d5",
        "surface": "#fffdf5",
        "surface_2": "#e6dfcc",
        "surface_hover": "#d9d1bc",
        "border": "#dcd4bf",
        "border_strong": "#c8bfa8",
        "text": "#586e75",
        "subtext": "#657b83",
        "muted": "#93a1a1",
        "accent": "#1b74b5",
        "accent_hover": "#2d89cc",
        "accent_pressed": "#135a8f",
        "on_accent": "#fdf6e3",
        "selected_bg": "#eaf3f8",
        "row_hover": "#faf4e4",
        "tab_bg": "#eee8d5",
        "tab_hover": "#f5efe0",
        "green": "#5d6e00",
        "green_bg": "#ecf1d8",
        "green_border": "#bcc787",
        "red": "#cc2926",
        "red_hover": "#de4340",
        "red_pressed": "#a81b18",
        "red_bg": "#fae3e2",
        "red_border": "#e5a3a1",
        "yellow": "#8f6700",
        "yellow_bg": "#f5ecd3",
        "yellow_border": "#d6c084",
        "keybind_bg": "#eee8d5",
        "keybind_border": "#d6ceb8",
        "keybind_text": "#cb4b16",
    },
    "amoled": {
        "name": "AMOLED Black",
        "is_light": False,
        "bg": "#000000",
        "bg_alt": "#070709",
        "surface": "#101116",
        "surface_2": "#181a22",
        "surface_hover": "#232632",
        "border": "#1e2029",
        "border_strong": "#2d303d",
        "text": "#f1f3f9",
        "subtext": "#a1a7b8",
        "muted": "#646978",
        "accent": "#5e9eff",
        "accent_hover": "#7db1ff",
        "accent_pressed": "#4285eb",
        "on_accent": "#000000",
        "selected_bg": "#152136",
        "row_hover": "#12141c",
        "tab_bg": "#0e0f14",
        "tab_hover": "#171922",
        "green": "#4ade80",
        "green_bg": "#0e2618",
        "green_border": "#1f5434",
        "red": "#fb7185",
        "red_hover": "#fc8fa0",
        "red_pressed": "#e15067",
        "red_bg": "#2b1218",
        "red_border": "#59222f",
        "yellow": "#facc15",
        "yellow_bg": "#29230d",
        "yellow_border": "#544717",
        "keybind_bg": "#181a22",
        "keybind_border": "#2d303d",
        "keybind_text": "#facc15",
    },
}

THEME_ORDER = list(THEMES.keys())


def resolve_theme_id(theme_id: str) -> str:
    """Вернуть валидный ID темы (с фоллбэком на dark)."""
    if theme_id in THEMES:
        return theme_id
    return "dark"


def get_theme_palette(theme_id: str = "dark") -> dict:
    """Получить полную палитру темы."""
    return THEMES[resolve_theme_id(theme_id)]


def _get_qss_icon_paths(theme_id: str) -> dict:
    """Создать и закешировать мини-PNG иконки для чекбокса и стрелки комбобокса."""
    tid = resolve_theme_id(theme_id)
    pal = THEMES[tid]
    out_dir = os.path.join(tempfile.gettempdir(), "botyarapad_icons")
    os.makedirs(out_dir, exist_ok=True)

    specs = {
        "check": ("check", pal["on_accent"], 12),
        "arrow": ("chevron_down", pal["subtext"], 12),
    }

    paths = {}
    for key, (icon_name, color, sz) in specs.items():
        path = os.path.join(out_dir, f"{tid}_{key}.png").replace("\\", "/")
        if not os.path.exists(path):
            pm = make_icon(icon_name, color, sz).pixmap(sz, sz)
            pm.save(path, "PNG")
        paths[key] = path
    return paths


def make_theme_swatch_icon(theme_id: str, size: int = 16) -> QIcon:
    """Нарисовать мини-превью темы (кружок фона с акцентным сектором) для списка тем."""
    pal = get_theme_palette(theme_id)
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(dpr)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)

    rect = QRectF(1.5, 1.5, size - 3.0, size - 3.0)
    p.setPen(QPen(QColor(pal["border_strong"]), 1.2))
    p.setBrush(QBrush(QColor(pal["bg"])))
    p.drawEllipse(rect)

    inner = QRectF(4.0, 4.0, size - 8.0, size - 8.0)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(QColor(pal["accent"])))
    p.drawEllipse(inner)
    p.end()
    return QIcon(pm)


def get_theme_stylesheet(theme_id: str = "dark", font_family: str = DEFAULT_FONT_FAMILY) -> str:
    """Сгенерировать полный QSS-стиль для указанной темы и встроенного шрифта."""
    tid = resolve_theme_id(theme_id)
    p = THEMES[tid]
    icons = _get_qss_icon_paths(tid)
    font_name = resolve_font_family(font_family).replace('"', "")

    input_bg = p["surface"] if p["is_light"] else p["bg_alt"]

    return f"""
    QWidget {{
        background-color: {p["bg"]};
        color: {p["text"]};
        font-family: "{font_name}", "Golos Text", "Ubuntu", sans-serif;
        font-size: 13px;
    }}
    QMainWindow, QDialog {{
        background-color: {p["bg"]};
    }}
    QToolTip {{
        background-color: {p["surface_2"]};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 6px;
        padding: 5px 8px;
        font-size: 12px;
    }}
    QPushButton {{
        background-color: {p["surface_2"]};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 7px;
        padding: 5px 12px;
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background-color: {p["surface_hover"]};
        border-color: {p["accent"]};
    }}
    QPushButton:pressed {{
        background-color: {p["border_strong"]};
    }}
    QPushButton:disabled {{
        background-color: {p["bg"]};
        color: {p["muted"]};
        border-color: {p["border"]};
    }}
    QPushButton#primaryBtn {{
        background-color: {p["accent"]};
        color: {p["on_accent"]};
        border: none;
        font-weight: 600;
    }}
    QPushButton#primaryBtn:hover {{
        background-color: {p["accent_hover"]};
    }}
    QPushButton#primaryBtn:pressed {{
        background-color: {p["accent_pressed"]};
    }}
    QPushButton#stopAllBtn {{
        background-color: {p["red"]};
        color: {p["on_accent"]};
        font-weight: 600;
        border: none;
    }}
    QPushButton#stopAllBtn:hover {{
        background-color: {p["red_hover"]};
    }}
    QPushButton#stopAllBtn:pressed {{
        background-color: {p["red_pressed"]};
    }}
    QPushButton#loopBtn {{
        background-color: {p["surface_2"]};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
    }}
    QPushButton#loopBtn:hover {{
        border-color: {p["green"]};
    }}
    QPushButton#loopBtn:checked {{
        background-color: {p["green"]};
        color: {p["on_accent"]};
        border: none;
        font-weight: 600;
    }}
    QPushButton#addTabBtn {{
        background-color: {p["surface_2"]};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 6px;
        padding: 3px 10px;
        font-size: 12px;
    }}
    QPushButton#addTabBtn:hover {{
        background-color: {p["surface_hover"]};
        border-color: {p["accent"]};
        color: {p["accent"]};
    }}

    /* ── Элементы карточки звука ── */
    QPushButton#rowPlayBtn {{
        background-color: {p["surface"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 14px;
        padding: 0px;
    }}
    QPushButton#rowPlayBtn:hover {{
        background-color: {p["surface_2"]};
        border-color: {p["green"]};
    }}
    QPushButton#rowPlayBtn[playing="true"] {{
        background-color: {p["green_bg"]};
        border-color: {p["green"]};
    }}
    QPushButton#rowPlayBtn[paused="true"] {{
        background-color: {p["yellow_bg"]};
        border-color: {p["yellow"]};
    }}

    QPushButton#rowStopBtn {{
        background-color: {p["surface"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 14px;
        padding: 0px;
    }}
    QPushButton#rowStopBtn:hover:enabled {{
        background-color: {p["red_bg"]};
        border-color: {p["red"]};
    }}
    QPushButton#rowStopBtn:disabled {{
        background-color: transparent;
        border-color: {p["border"]};
    }}

    QPushButton#rowModeBtn, QPushButton#rowVolBtn {{
        background-color: {p["surface"]};
        color: {p["subtext"]};
        border: 1px solid {p["border"]};
        border-radius: 6px;
        padding: 2px 7px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton#rowModeBtn:hover, QPushButton#rowVolBtn:hover {{
        background-color: {p["surface_2"]};
        border-color: {p["accent"]};
        color: {p["text"]};
    }}

    QLabel#rowNameLabel {{
        background: transparent;
        color: {p["text"]};
        font-size: 13px;
        font-weight: 600;
    }}
    QLabel#rowNameLabel[missing="true"] {{
        color: {p["red"]};
    }}
    QLabel#rowSubLabel {{
        background: transparent;
        color: {p["muted"]};
        font-size: 11px;
    }}
    QLabel#rowSubLabel[missing="true"] {{
        color: {p["red"]};
    }}
    QLabel#rowDurationLabel {{
        background: transparent;
        color: {p["subtext"]};
        font-size: 12px;
        font-weight: 600;
    }}
    QLabel#rowDurationLabel[playing="true"] {{
        color: {p["green"]};
    }}
    QLabel#rowDurationLabel[paused="true"] {{
        color: {p["yellow"]};
    }}

    /* ── Слайдеры ── */
    QSlider::groove:horizontal {{
        border: none;
        height: 6px;
        background: {p["surface_2"]};
        border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        background: {p["accent"]};
        border: none;
        width: 16px;
        height: 16px;
        margin: -5px 0;
        border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{
        background: {p["accent_hover"]};
    }}
    QSlider::sub-page:horizontal {{
        background: {p["accent"]};
        border-radius: 3px;
    }}

    /* ── Поля ввода и выпадающие списки ── */
    QLineEdit, QSpinBox {{
        background-color: {input_bg};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 7px;
        padding: 5px 10px;
        font-size: 13px;
        min-height: 20px;
    }}
    QLineEdit:focus, QSpinBox:focus {{
        border-color: {p["accent"]};
    }}

    QComboBox {{
        background-color: {input_bg};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 7px;
        padding: 5px 28px 5px 10px;
        font-size: 13px;
        min-height: 22px;
    }}
    QComboBox:hover {{
        border-color: {p["accent"]};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 26px;
    }}
    QComboBox::down-arrow {{
        width: 12px;
        height: 12px;
        image: url({icons["arrow"]});
    }}
    QComboBox QAbstractItemView {{
        background-color: {p["surface"]};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        selection-background-color: {p["surface_hover"]};
        selection-color: {p["accent"]};
        outline: none;
        padding: 4px;
    }}

    /* ── Группы и чекбоксы (Настройки) ── */
    QGroupBox {{
        background-color: {p["surface"]};
        border: 1px solid {p["border"]};
        border-radius: 8px;
        margin-top: 24px;
        padding: 16px 14px 12px 14px;
        font-weight: 600;
    }}
    QGroupBox QLabel {{
        background-color: transparent;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 10px;
        top: 2px;
        padding: 2px 8px;
        color: {p["accent"]};
        background-color: {p["bg"]};
        border-radius: 4px;
    }}
    QCheckBox, QRadioButton {{
        background: transparent;
        spacing: 8px;
        color: {p["text"]};
    }}
    QCheckBox::indicator {{
        width: 17px;
        height: 17px;
        border-radius: 4px;
        border: 1px solid {p["border_strong"]};
        background-color: {input_bg};
    }}
    QCheckBox::indicator:hover {{
        border-color: {p["accent"]};
    }}
    QCheckBox::indicator:checked {{
        background-color: {p["accent"]};
        border-color: {p["accent"]};
        image: url({icons["check"]});
    }}

    /* ── Вкладки ── */
    QScrollArea#tabScrollArea {{
        background: transparent;
        border: none;
    }}
    QTabBar {{
        background: transparent;
    }}
    QTabBar::tab {{
        background-color: {p["tab_bg"]};
        color: {p["subtext"]};
        border: 1px solid {p["border"]};
        border-radius: 7px;
        padding: 5px 14px;
        margin-right: 5px;
        font-size: 13px;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{
        background-color: {p["selected_bg"]};
        color: {p["accent"]};
        border: 1px solid {p["accent"]};
    }}
    QTabBar::tab:hover:!selected {{
        background-color: {p["tab_hover"]};
        color: {p["text"]};
        border-color: {p["border_strong"]};
    }}
    QPushButton#tabNavBtn {{
        background-color: {p["surface_2"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 6px;
        padding: 0px;
    }}
    QPushButton#tabNavBtn:hover:enabled {{
        background-color: {p["surface_hover"]};
        border-color: {p["accent"]};
    }}
    QPushButton#tabNavBtn:disabled {{
        background-color: {p["bg"]};
        border-color: {p["border"]};
    }}
    QFrame#tabPane {{
        border: 1px solid {p["border"]};
        border-radius: 8px;
        background-color: {p["bg_alt"]};
    }}

    /* ── Список звуков ── */
    QListWidget {{
        background-color: {p["bg_alt"]};
        border: none;
        border-radius: 8px;
        outline: none;
        padding: 6px;
    }}
    QListWidget::item {{
        background-color: {p["bg"]};
        border: 1px solid {p["border"]};
        border-radius: 8px;
        margin: 3px 2px;
        padding: 0px;
    }}
    QListWidget::item:selected {{
        background-color: {p["selected_bg"]};
        border-color: {p["accent"]};
    }}
    QListWidget::item:hover:!selected {{
        background-color: {p["row_hover"]};
        border-color: {p["border_strong"]};
    }}

    QProgressBar#soundProgress {{
        background-color: transparent;
        border: none;
        border-radius: 1px;
        max-height: 3px;
        min-height: 3px;
    }}
    QProgressBar#soundProgress::chunk {{
        background-color: {p["accent"]};
        border-radius: 1px;
    }}

    /* ── Сайдбар уровней звука ── */
    QFrame#meterSidebar {{
        background-color: {p["bg_alt"]};
        border: 1px solid {p["border"]};
        border-radius: 8px;
    }}
    QLabel#sidebarTitle {{
        background: transparent;
        color: {p["text"]};
        font-size: 12px;
        font-weight: 700;
    }}
    QLabel#meterLabel {{
        background: transparent;
        color: {p["subtext"]};
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#meterValue {{
        background: transparent;
        color: {p["muted"]};
        font-size: 11px;
        font-weight: 600;
    }}

    /* ── Скроллбары ── */
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p["border_strong"]};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {p["muted"]};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: none;
    }}

    /* ── Меню ── */
    QMenu {{
        background-color: {p["surface"]};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 8px;
        padding: 5px;
    }}
    QMenu::item {{
        padding: 6px 22px 6px 12px;
        border-radius: 5px;
    }}
    QMenu::item:selected {{
        background-color: {p["surface_hover"]};
        color: {p["accent"]};
    }}
    QMenu::separator {{
        height: 1px;
        background: {p["border"]};
        margin: 4px 8px;
    }}

    /* ── Бейджи, статус и футер ── */
    QLabel#titleLabel {{
        background: transparent;
        color: {p["accent"]};
        font-size: 16px;
        font-weight: 700;
    }}
    QLabel#statusPill {{
        background-color: {p["surface"]};
        color: {p["subtext"]};
        border: 1px solid {p["border"]};
        border-radius: 11px;
        padding: 3px 10px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#statusPill[state="active"] {{
        background-color: {p["green_bg"]};
        color: {p["green"]};
        border-color: {p["green_border"]};
    }}
    QLabel#statusPill[state="error"] {{
        background-color: {p["red_bg"]};
        color: {p["red"]};
        border-color: {p["red_border"]};
    }}
    QLabel#statusLabel {{
        background: transparent;
        color: {p["subtext"]};
        font-size: 12px;
    }}
    QLabel#volumeLabel {{
        background: transparent;
        color: {p["subtext"]};
        font-size: 12px;
        font-weight: 600;
    }}
    QLabel#keybindLabel {{
        color: {p["keybind_text"]};
        font-size: 11px;
        font-weight: 600;
        background-color: {p["keybind_bg"]};
        border: 1px solid {p["keybind_border"]};
        border-radius: 5px;
        padding: 1px 7px;
    }}
    QLabel#keybindPreview {{
        background-color: {input_bg};
        color: {p["text"]};
        border: 1px solid {p["border_strong"]};
        border-radius: 8px;
        padding: 12px;
        font-size: 15px;
        font-weight: 700;
    }}
    QLabel#hintLabel {{
        background: transparent;
        color: {p["muted"]};
        font-size: 11px;
    }}
    QFrame#topHeader {{
        background-color: {p["bg"]};
        border-bottom: 1px solid {p["border"]};
    }}
    QFrame#bottomBar {{
        background-color: {p["bg_alt"]};
        border-top: 1px solid {p["border"]};
    }}
    QLabel#playingBadge {{
        background-color: {p["green_bg"]};
        color: {p["green"]};
        border: 1px solid {p["green_border"]};
        border-radius: 9px;
        padding: 1px 8px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#emptyTitle {{
        background: transparent;
        color: {p["subtext"]};
        font-size: 15px;
        font-weight: 600;
    }}
    QLabel#emptySubtitle {{
        background: transparent;
        color: {p["muted"]};
        font-size: 12px;
    }}
    QFrame#vSep {{
        background-color: {p["border"]};
        max-width: 1px;
        min-width: 1px;
    }}
    QFrame#hSep {{
        background-color: {p["border"]};
        max-height: 1px;
        min-height: 1px;
    }}
"""
