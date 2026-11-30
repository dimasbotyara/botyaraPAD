"""
botyaraPAD - Vector Icon Renderer
Чёткие векторные иконки на QPainter (не зависят от системных emoji-шрифтов и QtSvg).
"""

from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QPen, QBrush, QColor, QPainterPath


def get_palette(theme: str = "dark") -> dict:
    """Цветовая палитра текущей темы для иконок."""
    from ui_themes import get_theme_palette
    return get_theme_palette(theme)


def _make_pixmap(size: int, draw_fn) -> QPixmap:
    """Создать HiDPI QPixmap (2x scale) и нарисовать на нём сглаженную графику."""
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(dpr)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    draw_fn(p, size)
    p.end()
    return pm


def make_icon(name: str, color: str = "#cdd6f4", size: int = 16) -> QIcon:
    """Создать QIcon по имени и цвету."""
    c = QColor(color)

    def draw(p: QPainter, s: int):
        u = s / 16.0  # базовая сетка 16x16

        if name == "play":
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(c))
            path = QPainterPath()
            path.moveTo(5.2 * u, 3.2 * u)
            path.lineTo(12.8 * u, 8.0 * u)
            path.lineTo(5.2 * u, 12.8 * u)
            path.closeSubpath()
            p.drawPath(path)

        elif name == "pause":
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(c))
            p.drawRoundedRect(QRectF(4.2 * u, 3.5 * u, 2.7 * u, 9.0 * u), 0.9 * u, 0.9 * u)
            p.drawRoundedRect(QRectF(9.1 * u, 3.5 * u, 2.7 * u, 9.0 * u), 0.9 * u, 0.9 * u)

        elif name == "stop":
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(c))
            p.drawRoundedRect(QRectF(4.0 * u, 4.0 * u, 8.0 * u, 8.0 * u), 1.5 * u, 1.5 * u)

        elif name == "plus":
            pen = QPen(c, 1.9 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(8.0 * u, 3.3 * u), QPointF(8.0 * u, 12.7 * u))
            p.drawLine(QPointF(3.3 * u, 8.0 * u), QPointF(12.7 * u, 8.0 * u))

        elif name == "search":
            pen = QPen(c, 1.7 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QRectF(2.5 * u, 2.5 * u, 8.2 * u, 8.2 * u))
            p.drawLine(QPointF(9.6 * u, 9.6 * u), QPointF(13.3 * u, 13.3 * u))

        elif name == "loop":
            pen = QPen(c, 1.6 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            # Верхняя дуга -> вправо
            p.drawArc(QRectF(2.6 * u, 3.2 * u, 10.8 * u, 9.6 * u), 35 * 16, 130 * 16)
            p.drawLine(QPointF(11.4 * u, 2.4 * u), QPointF(13.2 * u, 4.3 * u))
            p.drawLine(QPointF(10.8 * u, 5.2 * u), QPointF(13.2 * u, 4.3 * u))
            # Нижняя дуга <- влево
            p.drawArc(QRectF(2.6 * u, 3.2 * u, 10.8 * u, 9.6 * u), 215 * 16, 130 * 16)
            p.drawLine(QPointF(4.6 * u, 13.6 * u), QPointF(2.8 * u, 11.7 * u))
            p.drawLine(QPointF(5.2 * u, 10.8 * u), QPointF(2.8 * u, 11.7 * u))

        elif name == "settings":
            pen = QPen(c, 1.5 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QRectF(5.4 * u, 5.4 * u, 5.2 * u, 5.2 * u))
            import math
            for i in range(8):
                ang = i * math.pi / 4.0
                x1 = 8.0 * u + math.cos(ang) * 4.4 * u
                y1 = 8.0 * u + math.sin(ang) * 4.4 * u
                x2 = 8.0 * u + math.cos(ang) * 6.3 * u
                y2 = 8.0 * u + math.sin(ang) * 6.3 * u
                p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        elif name == "speaker":
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(c))
            path = QPainterPath()
            path.moveTo(2.4 * u, 6.2 * u)
            path.lineTo(5.0 * u, 6.2 * u)
            path.lineTo(8.5 * u, 3.2 * u)
            path.lineTo(8.5 * u, 12.8 * u)
            path.lineTo(5.0 * u, 9.8 * u)
            path.lineTo(2.4 * u, 9.8 * u)
            path.closeSubpath()
            p.drawPath(path)

            pen = QPen(c, 1.45 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(8.0 * u, 5.2 * u, 3.8 * u, 5.6 * u), -50 * 16, 100 * 16)
            p.drawArc(QRectF(8.8 * u, 3.5 * u, 5.4 * u, 9.0 * u), -55 * 16, 110 * 16)

        elif name == "mic":
            pen = QPen(c, 1.45 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(QBrush(c))
            p.drawRoundedRect(QRectF(6.1 * u, 2.3 * u, 3.8 * u, 6.5 * u), 1.9 * u, 1.9 * u)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(4.1 * u, 5.0 * u, 7.8 * u, 6.0 * u), 180 * 16, 180 * 16)
            p.drawLine(QPointF(8.0 * u, 11.0 * u), QPointF(8.0 * u, 13.5 * u))
            p.drawLine(QPointF(5.5 * u, 13.5 * u), QPointF(10.5 * u, 13.5 * u))

        elif name == "both":
            # Компактные динамик слева + микрофон справа
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(c))
            path = QPainterPath()
            path.moveTo(1.5 * u, 6.4 * u)
            path.lineTo(3.4 * u, 6.4 * u)
            path.lineTo(6.2 * u, 3.8 * u)
            path.lineTo(6.2 * u, 12.2 * u)
            path.lineTo(3.4 * u, 9.6 * u)
            path.lineTo(1.5 * u, 9.6 * u)
            path.closeSubpath()
            p.drawPath(path)

            pen = QPen(c, 1.3 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(QBrush(c))
            p.drawRoundedRect(QRectF(9.6 * u, 2.8 * u, 3.1 * u, 5.3 * u), 1.55 * u, 1.55 * u)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(8.1 * u, 4.9 * u, 6.1 * u, 4.8 * u), 180 * 16, 180 * 16)
            p.drawLine(QPointF(11.15 * u, 9.7 * u), QPointF(11.15 * u, 12.6 * u))
            p.drawLine(QPointF(9.2 * u, 12.6 * u), QPointF(13.1 * u, 12.6 * u))

        elif name == "headphones":
            pen = QPen(c, 1.8 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(2.6 * u, 2.4 * u, 10.8 * u, 10.8 * u), 0, 180 * 16)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(c))
            p.drawRoundedRect(QRectF(2.0 * u, 7.6 * u, 2.8 * u, 5.2 * u), 1.2 * u, 1.2 * u)
            p.drawRoundedRect(QRectF(11.2 * u, 7.6 * u, 2.8 * u, 5.2 * u), 1.2 * u, 1.2 * u)

        elif name == "refresh":
            pen = QPen(c, 1.6 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(3.0 * u, 3.0 * u, 10.0 * u, 10.0 * u), 35 * 16, 285 * 16)
            p.drawLine(QPointF(10.8 * u, 2.5 * u), QPointF(12.8 * u, 4.4 * u))
            p.drawLine(QPointF(9.9 * u, 5.2 * u), QPointF(12.8 * u, 4.4 * u))

        elif name == "moon":
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(c))
            outer = QPainterPath()
            outer.addEllipse(QRectF(2.4 * u, 2.4 * u, 11.2 * u, 11.2 * u))
            cut = QPainterPath()
            cut.addEllipse(QRectF(5.8 * u, 1.6 * u, 9.2 * u, 9.2 * u))
            p.drawPath(outer.subtracted(cut))

        elif name == "sun":
            pen = QPen(c, 1.5 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(QBrush(c))
            p.drawEllipse(QRectF(5.2 * u, 5.2 * u, 5.6 * u, 5.6 * u))
            import math
            for i in range(8):
                ang = i * math.pi / 4.0
                p.drawLine(
                    QPointF(8.0 * u + math.cos(ang) * 4.5 * u, 8.0 * u + math.sin(ang) * 4.5 * u),
                    QPointF(8.0 * u + math.cos(ang) * 6.3 * u, 8.0 * u + math.sin(ang) * 6.3 * u),
                )

        elif name == "edit":
            pen = QPen(c, 1.5 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            path = QPainterPath()
            path.moveTo(3.0 * u, 13.0 * u)
            path.lineTo(3.6 * u, 10.0 * u)
            path.lineTo(10.8 * u, 2.8 * u)
            path.lineTo(13.2 * u, 5.2 * u)
            path.lineTo(6.0 * u, 12.4 * u)
            path.closeSubpath()
            p.drawPath(path)

        elif name == "trash":
            pen = QPen(c, 1.5 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawLine(QPointF(3.0 * u, 4.4 * u), QPointF(13.0 * u, 4.4 * u))
            p.drawLine(QPointF(6.2 * u, 2.6 * u), QPointF(9.8 * u, 2.6 * u))
            p.drawRoundedRect(QRectF(4.2 * u, 4.4 * u, 7.6 * u, 8.8 * u), 1.2 * u, 1.2 * u)
            p.drawLine(QPointF(6.6 * u, 6.8 * u), QPointF(6.6 * u, 11.0 * u))
            p.drawLine(QPointF(9.4 * u, 6.8 * u), QPointF(9.4 * u, 11.0 * u))

        elif name == "keyboard":
            pen = QPen(c, 1.4 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(2.0 * u, 4.2 * u, 12.0 * u, 7.6 * u), 1.5 * u, 1.5 * u)
            p.drawLine(QPointF(4.2 * u, 6.8 * u), QPointF(5.2 * u, 6.8 * u))
            p.drawLine(QPointF(7.2 * u, 6.8 * u), QPointF(8.2 * u, 6.8 * u))
            p.drawLine(QPointF(10.2 * u, 6.8 * u), QPointF(11.8 * u, 6.8 * u))
            p.drawLine(QPointF(4.8 * u, 9.3 * u), QPointF(11.2 * u, 9.3 * u))

        elif name == "folder":
            pen = QPen(c, 1.5 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            path = QPainterPath()
            path.moveTo(2.2 * u, 4.0 * u)
            path.lineTo(6.4 * u, 4.0 * u)
            path.lineTo(7.8 * u, 5.4 * u)
            path.lineTo(13.8 * u, 5.4 * u)
            path.lineTo(13.8 * u, 12.5 * u)
            path.lineTo(2.2 * u, 12.5 * u)
            path.closeSubpath()
            p.drawPath(path)

        elif name == "warning":
            pen = QPen(c, 1.5 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            path = QPainterPath()
            path.moveTo(8.0 * u, 2.5 * u)
            path.lineTo(13.8 * u, 13.0 * u)
            path.lineTo(2.2 * u, 13.0 * u)
            path.closeSubpath()
            p.drawPath(path)
            p.drawLine(QPointF(8.0 * u, 6.3 * u), QPointF(8.0 * u, 9.2 * u))
            p.drawPoint(QPointF(8.0 * u, 11.1 * u))

        elif name == "check":
            pen = QPen(c, 1.9 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawLine(QPointF(3.2 * u, 8.2 * u), QPointF(6.6 * u, 11.6 * u))
            p.drawLine(QPointF(6.6 * u, 11.6 * u), QPointF(12.8 * u, 4.6 * u))

        elif name == "close":
            pen = QPen(c, 1.8 * u, Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(4.0 * u, 4.0 * u), QPointF(12.0 * u, 12.0 * u))
            p.drawLine(QPointF(12.0 * u, 4.0 * u), QPointF(4.0 * u, 12.0 * u))

        elif name == "chevron_down":
            pen = QPen(c, 1.8 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawLine(QPointF(3.5 * u, 5.8 * u), QPointF(8.0 * u, 10.4 * u))
            p.drawLine(QPointF(8.0 * u, 10.4 * u), QPointF(12.5 * u, 5.8 * u))

        elif name == "chevron_left":
            pen = QPen(c, 1.9 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawLine(QPointF(10.2 * u, 3.5 * u), QPointF(5.5 * u, 8.0 * u))
            p.drawLine(QPointF(5.5 * u, 8.0 * u), QPointF(10.2 * u, 12.5 * u))

        elif name == "chevron_right":
            pen = QPen(c, 1.9 * u, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawLine(QPointF(5.8 * u, 3.5 * u), QPointF(10.5 * u, 8.0 * u))
            p.drawLine(QPointF(10.5 * u, 8.0 * u), QPointF(5.8 * u, 12.5 * u))

    return QIcon(_make_pixmap(size, draw))


def get_qss_icon_paths(theme: str = "dark") -> dict:
    """Сохранить мини-иконки для QSS (чекбоксы и стрелки комбобоксов) и вернуть их пути."""
    import os
    import tempfile

    out_dir = os.path.join(tempfile.gettempdir(), "botyarapad_icons")
    os.makedirs(out_dir, exist_ok=True)
    pal = get_palette(theme)

    specs = {
        "check": ("check", pal["on_accent"], 12),
        "arrow": ("chevron_down", pal["subtext"], 12),
    }

    paths = {}
    for key, (icon_name, color, sz) in specs.items():
        path = os.path.join(out_dir, f"{theme}_{key}.png").replace("\\", "/")
        if not os.path.exists(path):
            pm = make_icon(icon_name, color, sz).pixmap(sz, sz)
            pm.save(path, "PNG")
        paths[key] = path
    return paths
