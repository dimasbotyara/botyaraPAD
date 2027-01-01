"""
botyaraPAD - UI Widgets
Кастомные виджеты: список звуков, карточка звука, верхняя панель,
сайдбар мониторинга уровней звука и диалоги редактирования.
"""

import os
import math
from PyQt5.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QSlider, QListWidget, QAbstractItemView, QTabBar,
    QSizePolicy, QFrame, QLineEdit, QDialog, QScrollArea,
    QStackedWidget, QProgressBar, QInputDialog, QButtonGroup, QRadioButton
)
from PyQt5.QtCore import (
    Qt, pyqtSignal, QSize, QEvent, QRectF
)
from PyQt5.QtGui import (
    QDragEnterEvent, QDropEvent, QKeyEvent, QKeySequence,
    QPainter, QFontMetrics, QFont, QColor, QBrush, QLinearGradient
)

from sound_manager import SoundInfo, SUPPORTED_FORMATS, format_duration
from ui_icons import make_icon, get_palette
from ui_themes import get_theme_stylesheet, get_theme_palette  # noqa: F401


def _repolish(widget: QWidget):
    """Переприменить QSS после смены dynamic property."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


class CleanTabBar(QTabBar):
    """QTabBar с точным расчётом ширины под QSS-шрифт (13px, Bold) и переключением колёсиком мыши."""

    wheel_scrolled = pyqtSignal(int, bool)  # (delta, shift_held)

    def _calc_tab_size(self, index: int) -> QSize:
        sz = super().tabSizeHint(index)
        text = self.tabText(index)
        app = QApplication.instance()
        base_font = app.font() if app is not None else self.font()
        font = QFont(base_font)
        font.setPixelSize(13)
        font.setWeight(QFont.Bold)
        fm = QFontMetrics(font)
        text_w = fm.horizontalAdvance(text) if hasattr(fm, "horizontalAdvance") else fm.width(text)
        # 14px + 14px padding + 16px запаса на межбуквенный сдвиг и рамки
        wanted_w = min(260, max(76, text_w + 44))
        return QSize(max(sz.width(), wanted_w), max(sz.height(), 32))

    def tabSizeHint(self, index: int) -> QSize:
        return self._calc_tab_size(index)

    def minimumTabSizeHint(self, index: int) -> QSize:
        return self._calc_tab_size(index)

    def wheelEvent(self, event):
        delta = event.angleDelta().y() or event.angleDelta().x()
        if delta != 0:
            shift = bool(event.modifiers() & Qt.ShiftModifier)
            self.wheel_scrolled.emit(delta, shift)
            event.accept()
            return
        super().wheelEvent(event)


class _TabScrollArea(QScrollArea):
    """Область горизонтальной прокрутки вкладок с поддержкой колёсика мыши."""

    wheel_scrolled = pyqtSignal(int, bool)
    resized = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.viewport().installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.viewport() and event.type() == QEvent.Wheel:
            delta = event.angleDelta().y() or event.angleDelta().x()
            if delta != 0:
                shift = bool(event.modifiers() & Qt.ShiftModifier)
                self.wheel_scrolled.emit(delta, shift)
                return True
        return super().eventFilter(obj, event)

    def wheelEvent(self, event):
        delta = event.angleDelta().y() or event.angleDelta().x()
        if delta != 0:
            shift = bool(event.modifiers() & Qt.ShiftModifier)
            self.wheel_scrolled.emit(delta, shift)
            event.accept()
            return
        super().wheelEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit()


class SoundTabWidget(QWidget):
    """Панель вкладок без глючных Qt-стрелок: чистая прокрутка, колесо мыши и рамка."""

    currentChanged = pyqtSignal(int)
    tabBarDoubleClicked = pyqtSignal(int)
    tabMoved = pyqtSignal(int, int)
    addTabClicked = pyqtSignal()

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent)
        self._theme = theme

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        # ── Верхняя полоса вкладок ──
        strip = QHBoxLayout()
        strip.setContentsMargins(0, 0, 0, 0)
        strip.setSpacing(6)

        self.scroll_area = _TabScrollArea()
        self.scroll_area.setObjectName("tabScrollArea")
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setWidgetResizable(False)
        self.scroll_area.setFixedHeight(34)

        self._tab_bar = CleanTabBar()
        self._tab_bar.setUsesScrollButtons(False)
        self._tab_bar.setExpanding(False)
        self._tab_bar.setDrawBase(False)
        self._tab_bar.setMovable(True)
        self._tab_bar.setElideMode(Qt.ElideRight)
        self._tab_bar.setFixedHeight(34)

        self.scroll_area.setWidget(self._tab_bar)
        strip.addWidget(self.scroll_area, stretch=1)

        # ── Чистые кнопки навигации (скрыты, пока вкладки влезают) ──
        nav_box = QHBoxLayout()
        nav_box.setContentsMargins(0, 0, 0, 0)
        nav_box.setSpacing(4)

        self.scroll_left_btn = QPushButton()
        self.scroll_left_btn.setObjectName("tabNavBtn")
        self.scroll_left_btn.setFixedSize(26, 28)
        self.scroll_left_btn.setIconSize(QSize(13, 13))
        self.scroll_left_btn.setCursor(Qt.PointingHandCursor)
        self.scroll_left_btn.setToolTip("Прокрутить вкладки влево")
        self.scroll_left_btn.clicked.connect(lambda: self._scroll_tabs(-160))
        self.scroll_left_btn.hide()
        nav_box.addWidget(self.scroll_left_btn)

        self.scroll_right_btn = QPushButton()
        self.scroll_right_btn.setObjectName("tabNavBtn")
        self.scroll_right_btn.setFixedSize(26, 28)
        self.scroll_right_btn.setIconSize(QSize(13, 13))
        self.scroll_right_btn.setCursor(Qt.PointingHandCursor)
        self.scroll_right_btn.setToolTip("Прокрутить вкладки вправо")
        self.scroll_right_btn.clicked.connect(lambda: self._scroll_tabs(160))
        self.scroll_right_btn.hide()
        nav_box.addWidget(self.scroll_right_btn)

        strip.addLayout(nav_box)

        # ── Кнопка "+ Вкладка" ──
        self.add_tab_btn = QPushButton(" Вкладка")
        self.add_tab_btn.setObjectName("addTabBtn")
        self.add_tab_btn.setFixedHeight(28)
        self.add_tab_btn.setMinimumWidth(94)
        self.add_tab_btn.setCursor(Qt.PointingHandCursor)
        self.add_tab_btn.setToolTip("Добавить новую вкладку")
        self.add_tab_btn.clicked.connect(self.addTabClicked.emit)
        strip.addWidget(self.add_tab_btn)

        root.addLayout(strip)

        # ── Контейнер содержимого вкладок ──
        self._pane = QFrame()
        self._pane.setObjectName("tabPane")
        pane_layout = QVBoxLayout(self._pane)
        pane_layout.setContentsMargins(0, 0, 0, 0)
        pane_layout.setSpacing(0)

        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background: transparent;")
        pane_layout.addWidget(self._stack)

        root.addWidget(self._pane, stretch=1)

        # ── Сигналы ──
        self._tab_bar.currentChanged.connect(self._on_tab_bar_current_changed)
        self._tab_bar.tabBarDoubleClicked.connect(self.tabBarDoubleClicked.emit)
        self._tab_bar.tabMoved.connect(self._on_tab_bar_moved)
        self._tab_bar.wheel_scrolled.connect(self._on_wheel)
        self.scroll_area.wheel_scrolled.connect(self._on_wheel)
        self.scroll_area.resized.connect(self._sync_tab_bar_geometry)
        self.scroll_area.horizontalScrollBar().valueChanged.connect(
            lambda _: self._update_nav_buttons()
        )
        self.scroll_area.horizontalScrollBar().rangeChanged.connect(
            lambda *_: self._update_nav_buttons()
        )

        self._apply_icons()

    def set_theme(self, theme: str):
        self._theme = theme
        self._apply_icons()

    def _apply_icons(self):
        pal = get_palette(self._theme)
        self.add_tab_btn.setIcon(make_icon("plus", pal["text"], 13))
        left_col = pal["text"] if self.scroll_left_btn.isEnabled() else pal["muted"]
        right_col = pal["text"] if self.scroll_right_btn.isEnabled() else pal["muted"]
        self.scroll_left_btn.setIcon(make_icon("chevron_left", left_col, 13))
        self.scroll_right_btn.setIcon(make_icon("chevron_right", right_col, 13))

    def tabBar(self) -> CleanTabBar:
        return self._tab_bar

    def count(self) -> int:
        return self._tab_bar.count()

    def currentIndex(self) -> int:
        return self._tab_bar.currentIndex()

    def setCurrentIndex(self, index: int):
        if 0 <= index < self._tab_bar.count():
            self._tab_bar.setCurrentIndex(index)
            self._stack.setCurrentIndex(index)
            self._ensure_tab_visible(index)

    def widget(self, index: int):
        return self._stack.widget(index)

    def setTabText(self, index: int, text: str):
        self._tab_bar.setTabText(index, text)
        self._sync_tab_bar_geometry()

    def addTab(self, widget: QWidget, label: str) -> int:
        self._stack.addWidget(widget)
        idx = self._tab_bar.addTab(label)
        self._sync_tab_bar_geometry()
        return idx

    def removeTab(self, index: int):
        if not (0 <= index < self._tab_bar.count()):
            return
        w = self._stack.widget(index)
        if w is not None:
            self._stack.removeWidget(w)
        self._tab_bar.removeTab(index)
        self._sync_tab_bar_geometry()

    def _sync_tab_bar_geometry(self):
        hint_w = self._tab_bar.sizeHint().width()
        vp_w = self.scroll_area.viewport().width()
        self._tab_bar.setFixedWidth(max(hint_w, vp_w))
        self._tab_bar.updateGeometry()
        self._update_nav_buttons()

    def _update_nav_buttons(self):
        hbar = self.scroll_area.horizontalScrollBar()
        hint_w = self._tab_bar.sizeHint().width()
        vp_w = self.scroll_area.viewport().width()
        overflow = hint_w > vp_w + 2 and hbar.maximum() > 0

        self.scroll_left_btn.setVisible(overflow)
        self.scroll_right_btn.setVisible(overflow)

        if overflow:
            self.scroll_left_btn.setEnabled(hbar.value() > 0)
            self.scroll_right_btn.setEnabled(hbar.value() < hbar.maximum())
        self._apply_icons()

    def _scroll_tabs(self, dx: int):
        hbar = self.scroll_area.horizontalScrollBar()
        hbar.setValue(max(0, min(hbar.maximum(), hbar.value() + dx)))

    def _ensure_tab_visible(self, index: int):
        if not (0 <= index < self._tab_bar.count()):
            return
        rect = self._tab_bar.tabRect(index)
        hbar = self.scroll_area.horizontalScrollBar()
        vp_w = self.scroll_area.viewport().width()
        if vp_w <= 0:
            return
        if rect.left() < hbar.value():
            hbar.setValue(max(0, rect.left() - 6))
        elif rect.right() > hbar.value() + vp_w:
            hbar.setValue(max(0, rect.right() - vp_w + 6))

    def _on_tab_bar_current_changed(self, index: int):
        if 0 <= index < self._stack.count():
            self._stack.setCurrentIndex(index)
        self._ensure_tab_visible(index)
        self.currentChanged.emit(index)

    def _on_tab_bar_moved(self, from_index: int, to_index: int):
        w = self._stack.widget(from_index)
        if w is not None:
            self._stack.removeWidget(w)
            self._stack.insertWidget(to_index, w)
            self._stack.setCurrentIndex(self._tab_bar.currentIndex())
        self._ensure_tab_visible(self._tab_bar.currentIndex())
        self.tabMoved.emit(from_index, to_index)

    def _on_wheel(self, delta: int, shift: bool):
        if self._tab_bar.count() <= 1:
            return
        if shift:
            self._scroll_tabs(-120 if delta > 0 else 120)
            return
        cur = self._tab_bar.currentIndex()
        step = -1 if delta > 0 else 1
        new_idx = max(0, min(self._tab_bar.count() - 1, cur + step))
        if new_idx != cur:
            self.setCurrentIndex(new_idx)


# ─── Вспомогательный ElidedLabel ─────────────────────────────────

class ElidedLabel(QLabel):
    """QLabel с аккуратным обрезанием длинного текста многоточием справа."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._full_text = text
        self.setMinimumWidth(40)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def setText(self, text: str):
        self._full_text = text
        super().setText(text)
        self.update()

    def fullText(self) -> str:
        return self._full_text

    def paintEvent(self, event):
        painter = QPainter(self)
        metrics = QFontMetrics(self.font())
        painter.setPen(self.palette().color(self.foregroundRole()))
        # Небольшой отступ справа, чтобы текст не прилипал к краю карточки
        rect = self.rect().adjusted(0, 0, -2, 0)
        elided = metrics.elidedText(self._full_text, Qt.ElideRight, max(10, rect.width()))
        painter.drawText(rect, self.alignment() | Qt.AlignVCenter, elided)


# ─── Индикаторы уровня звука (VU-метр и сайдбар) ──────────────────

class LevelMeterBar(QWidget):
    """Вертикальный сегментированный VU-метр с плавным спадом и пиковым маркером."""

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent)
        self._theme = theme
        self._level = 0.0
        self._display_level = 0.0
        self._peak_level = 0.0
        self._peak_hold_ticks = 0
        self.setMinimumWidth(26)
        self.setMaximumWidth(36)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

    def set_theme(self, theme: str):
        self._theme = theme
        self.update()

    def set_level(self, level: float):
        """Установить мгновенный уровень (0.0..1.0) с плавным затуханием и peak hold."""
        level = max(0.0, min(1.0, float(level)))
        self._level = level

        if level >= self._display_level:
            self._display_level = level
        else:
            # Плавное затухание (~100мс тики или чаще)
            self._display_level = max(level, self._display_level * 0.78 - 0.015)

        if self._display_level >= self._peak_level:
            self._peak_level = self._display_level
            self._peak_hold_ticks = 14
        else:
            if self._peak_hold_ticks > 0:
                self._peak_hold_ticks -= 1
            else:
                self._peak_level = max(self._display_level, self._peak_level - 0.04)

        self.update()

    def paintEvent(self, event):
        pal = get_theme_palette(self._theme)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()
        if w < 10 or h < 20:
            return

        bar_x = 4.0
        bar_w = w - 8.0
        bar_y = 4.0
        bar_h = h - 8.0

        # Фон трека
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(pal["surface_2"])))
        p.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 5.0, 5.0)

        # Сегменты внутри шкалы (ровная решётка)
        segments = max(12, int(bar_h // 7))
        gap = 2.0
        seg_h = (bar_h - gap * (segments + 1)) / segments
        active_segments = int(round(self._display_level * segments))

        c_green = QColor(pal["green"])
        c_yellow = QColor(pal["yellow"])
        c_red = QColor(pal["red"])
        c_off = QColor(pal["surface"])

        for i in range(segments):
            frac = (i + 1) / float(segments)
            sy = bar_y + bar_h - gap - (i + 1) * seg_h - i * gap
            rect = QRectF(bar_x + 3.0, sy, bar_w - 6.0, seg_h)

            if i < active_segments:
                if frac > 0.85:
                    col = c_red
                elif frac > 0.62:
                    col = c_yellow
                else:
                    col = c_green
            else:
                col = c_off

            p.setBrush(QBrush(col))
            p.drawRoundedRect(rect, 1.5, 1.5)

        # Пиковый маркер
        if self._peak_level > 0.03:
            peak_y = bar_y + bar_h - gap - self._peak_level * (bar_h - 2 * gap)
            peak_y = max(bar_y + gap, min(bar_y + bar_h - gap - 2.0, peak_y))
            peak_col = c_red if self._peak_level > 0.85 else (c_yellow if self._peak_level > 0.62 else c_green)
            p.setBrush(QBrush(peak_col))
            p.drawRoundedRect(QRectF(bar_x + 2.0, peak_y, bar_w - 4.0, 2.2), 1.0, 1.0)


class AudioMeterSidebar(QFrame):
    """Компактный правый сайдбар мониторинга уровней микрофона и звука."""

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.setObjectName("meterSidebar")
        self._theme = theme
        self.setFixedWidth(164)
        self._setup_ui()
        self._apply_icons()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        # Заголовок
        header = QHBoxLayout()
        header.setSpacing(6)
        self.title_icon = QLabel()
        self.title_icon.setFixedSize(16, 16)
        self.title_icon.setStyleSheet("background: transparent;")
        header.addWidget(self.title_icon)

        title = QLabel("Уровни звука")
        title.setObjectName("sidebarTitle")
        header.addWidget(title)
        header.addStretch()
        root.addLayout(header)

        sep1 = QFrame()
        sep1.setObjectName("hSep")
        root.addWidget(sep1)

        # Два столбца VU-метров: Микрофон | Звук
        meters_row = QHBoxLayout()
        meters_row.setSpacing(10)

        # Колонка 1: Микрофон
        mic_col = QVBoxLayout()
        mic_col.setSpacing(5)
        mic_col.setAlignment(Qt.AlignHCenter)

        self.mic_icon = QLabel()
        self.mic_icon.setFixedSize(16, 16)
        self.mic_icon.setAlignment(Qt.AlignCenter)
        self.mic_icon.setStyleSheet("background: transparent;")
        mic_col.addWidget(self.mic_icon, 0, Qt.AlignHCenter)

        self.mic_meter = LevelMeterBar(self._theme)
        self.mic_meter.setToolTip("Уровень громкости с вашего микрофона")
        mic_col.addWidget(self.mic_meter, 1, Qt.AlignHCenter)

        self.mic_pct_label = QLabel("0%")
        self.mic_pct_label.setObjectName("meterValue")
        self.mic_pct_label.setAlignment(Qt.AlignCenter)
        self.mic_pct_label.setFixedWidth(44)
        mic_col.addWidget(self.mic_pct_label, 0, Qt.AlignHCenter)

        mic_lbl = QLabel("Микро")
        mic_lbl.setObjectName("meterLabel")
        mic_lbl.setAlignment(Qt.AlignCenter)
        mic_col.addWidget(mic_lbl, 0, Qt.AlignHCenter)

        meters_row.addLayout(mic_col, 1)

        # Колонка 2: Звуки
        snd_col = QVBoxLayout()
        snd_col.setSpacing(5)
        snd_col.setAlignment(Qt.AlignHCenter)

        self.snd_icon = QLabel()
        self.snd_icon.setFixedSize(16, 16)
        self.snd_icon.setAlignment(Qt.AlignCenter)
        self.snd_icon.setStyleSheet("background: transparent;")
        snd_col.addWidget(self.snd_icon, 0, Qt.AlignHCenter)

        self.sound_meter = LevelMeterBar(self._theme)
        self.sound_meter.setToolTip("Уровень громкости проигрываемых звуков")
        snd_col.addWidget(self.sound_meter, 1, Qt.AlignHCenter)

        self.snd_pct_label = QLabel("0%")
        self.snd_pct_label.setObjectName("meterValue")
        self.snd_pct_label.setAlignment(Qt.AlignCenter)
        self.snd_pct_label.setFixedWidth(44)
        snd_col.addWidget(self.snd_pct_label, 0, Qt.AlignHCenter)

        snd_lbl = QLabel("Звук")
        snd_lbl.setObjectName("meterLabel")
        snd_lbl.setAlignment(Qt.AlignCenter)
        snd_col.addWidget(snd_lbl, 0, Qt.AlignHCenter)

        meters_row.addLayout(snd_col, 1)
        root.addLayout(meters_row, 1)

        sep2 = QFrame()
        sep2.setObjectName("hSep")
        root.addWidget(sep2)

        self.mic_info_label = QLabel("Микро: ожидание")
        self.mic_info_label.setObjectName("hintLabel")
        self.mic_info_label.setWordWrap(True)
        self.mic_info_label.setAlignment(Qt.AlignCenter)
        root.addWidget(self.mic_info_label)

    def set_theme(self, theme: str):
        self._theme = theme
        self.mic_meter.set_theme(theme)
        self.sound_meter.set_theme(theme)
        self._apply_icons()

    def _apply_icons(self):
        pal = get_palette(self._theme)
        self.title_icon.setPixmap(make_icon("speaker", pal["accent"], 15).pixmap(15, 15))
        self.mic_icon.setPixmap(make_icon("mic", pal["subtext"], 15).pixmap(15, 15))
        self.snd_icon.setPixmap(make_icon("headphones", pal["subtext"], 15).pixmap(15, 15))

    def set_levels(self, mic_level: float, sound_level: float):
        self.mic_meter.set_level(mic_level)
        self.sound_meter.set_level(sound_level)
        self.mic_pct_label.setText(f"{int(round(self.mic_meter._display_level * 100))}%")
        self.snd_pct_label.setText(f"{int(round(self.sound_meter._display_level * 100))}%")

    def set_mic_status(self, text: str):
        self.mic_info_label.setText(text)


# ─── Виджет элемента звука ───────────────────────────────────────

class SoundItemWidget(QWidget):
    """Карточка одного звука: Play/Pause, Stop, название, бинд, режим, громкость, время и прогресс."""

    play_requested = pyqtSignal(int, str)        # (sound_index, play_mode)
    pause_requested = pyqtSignal(int)            # sound_index
    stop_requested = pyqtSignal(int)             # sound_index
    context_menu_requested = pyqtSignal(int)     # sound_index
    mode_cycle_requested = pyqtSignal(int)       # sound_index
    volume_edit_requested = pyqtSignal(int)      # sound_index
    volume_step_requested = pyqtSignal(int, int) # (sound_index, delta)

    def __init__(self, sound_info: SoundInfo, index: int, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.sound_info = sound_info
        self.index = index
        self._theme = theme
        self._tab_badge = ""
        self._is_playing = False
        self._is_paused = False
        self.setAttribute(Qt.WA_StyledBackground, False)
        self._setup_ui()
        self._apply_icons()

    def _setup_ui(self):
        main_vbox = QVBoxLayout(self)
        main_vbox.setContentsMargins(10, 8, 10, 6)
        main_vbox.setSpacing(5)

        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(8)

        # Кнопка Play/Pause
        self.play_btn = QPushButton()
        self.play_btn.setObjectName("rowPlayBtn")
        self.play_btn.setFixedSize(28, 28)
        self.play_btn.setIconSize(QSize(13, 13))
        self.play_btn.setCursor(Qt.PointingHandCursor)
        self.play_btn.setToolTip("Воспроизвести / Пауза")
        self.play_btn.clicked.connect(self._on_play_btn_clicked)
        top_layout.addWidget(self.play_btn)

        # Кнопка Stop
        self.stop_btn = QPushButton()
        self.stop_btn.setObjectName("rowStopBtn")
        self.stop_btn.setFixedSize(28, 28)
        self.stop_btn.setIconSize(QSize(11, 11))
        self.stop_btn.setCursor(Qt.PointingHandCursor)
        self.stop_btn.setToolTip("Остановить звук")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._on_stop_btn_clicked)
        top_layout.addWidget(self.stop_btn)

        # Название и подзаголовок
        self.info_layout = QVBoxLayout()
        self.info_layout.setSpacing(1)
        self.info_layout.setContentsMargins(4, 0, 4, 0)

        self.name_label = ElidedLabel(self.sound_info.display_name)
        self.name_label.setObjectName("rowNameLabel")
        self.info_layout.addWidget(self.name_label)

        self.filename_label = ElidedLabel("")
        self.filename_label.setObjectName("rowSubLabel")
        self.info_layout.addWidget(self.filename_label)

        top_layout.addLayout(self.info_layout, stretch=1)

        # Горячая клавиша
        self.keybind_label = QLabel(self.sound_info.keybind)
        self.keybind_label.setObjectName("keybindLabel")
        self.keybind_label.setAlignment(Qt.AlignCenter)
        self.keybind_label.setFixedHeight(22)
        if not self.sound_info.keybind:
            self.keybind_label.hide()
        top_layout.addWidget(self.keybind_label)

        # Кнопка режима воспроизведения
        self.mode_btn = QPushButton()
        self.mode_btn.setObjectName("rowModeBtn")
        self.mode_btn.setFixedSize(36, 24)
        self.mode_btn.setIconSize(QSize(15, 15))
        self.mode_btn.setCursor(Qt.PointingHandCursor)
        self.mode_btn.clicked.connect(lambda: self.mode_cycle_requested.emit(self.index))
        top_layout.addWidget(self.mode_btn)

        # Кнопка громкости
        self.volume_btn = QPushButton(f"{self.sound_info.volume}%")
        self.volume_btn.setObjectName("rowVolBtn")
        self.volume_btn.setFixedSize(48, 24)
        self.volume_btn.setCursor(Qt.PointingHandCursor)
        self.volume_btn.setToolTip("Громкость звука (клик — изменить, колёсико — ±5%)")
        self.volume_btn.clicked.connect(lambda: self.volume_edit_requested.emit(self.index))
        self.volume_btn.installEventFilter(self)
        top_layout.addWidget(self.volume_btn)

        # Длительность / Время
        # ВАЖНО: sound_info.duration_str НЕ блокирует GUI — если длительность
        # ещё не посчитана, метка покажет «??:??», а значение придёт из
        # фонового DurationLoader (см. sign_duration_loaded).
        self.duration_label = QLabel(self.sound_info.duration_str)
        self.duration_label.setObjectName("rowDurationLabel")
        self.duration_label.setFixedWidth(88)
        self.duration_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        top_layout.addWidget(self.duration_label)

        main_vbox.addLayout(top_layout)

        # Постоянный тонкий трек прогресса
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("soundProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(3)
        main_vbox.addWidget(self.progress_bar)

        self._sync_subtitle()
        self._sync_mode_tooltip()

    def eventFilter(self, obj, event):
        if obj is self.volume_btn and event.type() == QEvent.Wheel:
            delta = 5 if event.angleDelta().y() > 0 else -5
            self.volume_step_requested.emit(self.index, delta)
            return True
        return super().eventFilter(obj, event)

    def set_theme(self, theme: str):
        self._theme = theme
        self._apply_icons()

    def set_tab_badge(self, tab_name: str):
        self._tab_badge = tab_name
        self._sync_subtitle()

    def _sync_subtitle(self):
        parts = []
        if self._tab_badge:
            parts.append(f"[{self._tab_badge}]")
        if self.sound_info.custom_name:
            parts.append(self.sound_info.filename)
        if not self.sound_info.exists:
            parts.append("Файл не найден")

        missing = not self.sound_info.exists
        self.name_label.setProperty("missing", "true" if missing else "false")
        self.filename_label.setProperty("missing", "true" if missing else "false")

        if parts:
            self.filename_label.setText(" • ".join(parts))
            self.filename_label.show()
        else:
            self.filename_label.setText("")
            self.filename_label.hide()

        self.name_label.setToolTip(self.sound_info.path if not missing else f"Файл не найден: {self.sound_info.path}")
        _repolish(self.name_label)
        _repolish(self.filename_label)

    def _sync_mode_tooltip(self):
        mode_names = {
            "both": "Динамик + Микрофон",
            "speaker": "Только динамик",
            "mic": "Только микрофон",
        }
        mode_text = mode_names.get(self.sound_info.play_mode, "Динамик + Микрофон")
        self.mode_btn.setToolTip(f"Режим: {mode_text} (нажмите для смены)")

    def _apply_icons(self):
        pal = get_palette(self._theme)

        if self._is_playing and not self._is_paused:
            self.play_btn.setIcon(make_icon("pause", pal["green"], 14))
        elif self._is_playing and self._is_paused:
            self.play_btn.setIcon(make_icon("play", pal["yellow"], 14))
        else:
            self.play_btn.setIcon(make_icon("play", pal["green"], 14))

        stop_color = pal["red"] if self._is_playing else pal["subtext"]
        self.stop_btn.setIcon(make_icon("stop", stop_color, 12))

        mode = self.sound_info.play_mode
        mode_icon_name = mode if mode in ("both", "speaker", "mic") else "both"
        mode_color = pal["accent"] if mode == "both" else pal["text"]
        self.mode_btn.setIcon(make_icon(mode_icon_name, mode_color, 15))

    def _on_play_btn_clicked(self):
        if self._is_playing and not self._is_paused:
            self.pause_requested.emit(self.index)
        else:
            self.play_requested.emit(self.index, "default")

    def _on_stop_btn_clicked(self):
        self.stop_requested.emit(self.index)

    def set_playback_progress(self, elapsed: float, duration: float, is_paused: bool = False):
        state_changed = (not self._is_playing) or (self._is_paused != is_paused)
        self._is_playing = True
        self._is_paused = is_paused

        if state_changed:
            # Тяжёлые операции (перерасчёт стилей и перерисовка иконок)
            # нужны только при смене состояния, а не 10 раз в секунду
            self.stop_btn.setEnabled(True)

            self.play_btn.setProperty("playing", "false" if is_paused else "true")
            self.play_btn.setProperty("paused", "true" if is_paused else "false")
            self.duration_label.setProperty("playing", "false" if is_paused else "true")
            self.duration_label.setProperty("paused", "true" if is_paused else "false")

            _repolish(self.play_btn)
            _repolish(self.stop_btn)
            _repolish(self.duration_label)
            self._apply_icons()

        if duration > 0:
            pct = int(min(100, max(0, (elapsed / duration) * 100)))
            if pct != self.progress_bar.value():
                self.progress_bar.setValue(pct)

        elapsed_str = format_duration(elapsed)
        dur_str = format_duration(duration) if duration > 0 else self.sound_info.duration_str
        text = f"{elapsed_str} / {dur_str}"
        if self.duration_label.text() != text:
            self.duration_label.setText(text)

    def set_stopped(self):
        self._is_playing = False
        self._is_paused = False
        self.stop_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.duration_label.setText(self.sound_info.duration_str)

        self.play_btn.setProperty("playing", "false")
        self.play_btn.setProperty("paused", "false")
        self.duration_label.setProperty("playing", "false")
        self.duration_label.setProperty("paused", "false")

        _repolish(self.play_btn)
        _repolish(self.stop_btn)
        _repolish(self.duration_label)
        self._apply_icons()

    def set_playing(self, playing: bool):
        if not playing:
            self.set_stopped()
        else:
            self._is_playing = True
            self._is_paused = False
            self.stop_btn.setEnabled(True)
            self.play_btn.setProperty("playing", "true")
            self.play_btn.setProperty("paused", "false")
            self.duration_label.setProperty("playing", "true")
            self.duration_label.setProperty("paused", "false")
            _repolish(self.play_btn)
            _repolish(self.stop_btn)
            _repolish(self.duration_label)
            self._apply_icons()

    def update_duration(self, duration=None):
        """
        Обновить отображаемую длительность.

        duration можно передать явно: в момент сигнала из фонового потока
        объект SoundInfo ещё может не успеть обновить кеш, поэтому значение
        приходит вместе с сигналом.
        """
        if not self._is_playing:
            if duration is None:
                duration = self.sound_info.duration
            self.duration_label.setText(format_duration(duration))

    def update_info(self):
        self.name_label.setText(self.sound_info.display_name)
        self.volume_btn.setText(f"{self.sound_info.volume}%")
        if not self._is_playing:
            self.duration_label.setText(self.sound_info.duration_str)

        if self.sound_info.keybind:
            self.keybind_label.setText(self.sound_info.keybind)
            self.keybind_label.show()
        else:
            self.keybind_label.hide()

        self._sync_subtitle()
        self._sync_mode_tooltip()
        self._apply_icons()


# ─── Список звуков с Drag & Drop ─────────────────────────────────

class SoundListWidget(QListWidget):
    """Список звуков с Drag & Drop, контекстным меню и пустым состоянием."""

    files_dropped = pyqtSignal(list)              # [filepath, ...]
    sound_play_requested = pyqtSignal(int, str)   # (sound_index, play_mode)
    sound_pause_requested = pyqtSignal(int)       # sound_index
    sound_stop_requested = pyqtSignal(int)        # sound_index
    sound_context_menu = pyqtSignal(int, object)  # (sound_index, QPoint)
    sounds_reordered = pyqtSignal(int, int)       # (from_index, to_index)
    selection_changed = pyqtSignal(list)          # [sound_indices]
    delete_requested = pyqtSignal()               # Delete key

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSpacing(0)
        self.setDefaultDropAction(Qt.MoveAction)

        self.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.itemSelectionChanged.connect(self._on_selection_changed)

        self._empty_overlay = QWidget(self.viewport())
        self._empty_overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_overlay.setStyleSheet("background: transparent;")
        ov_layout = QVBoxLayout(self._empty_overlay)
        ov_layout.setAlignment(Qt.AlignCenter)
        ov_layout.setSpacing(6)

        self._empty_icon = QLabel()
        self._empty_icon.setAlignment(Qt.AlignCenter)
        self._empty_icon.setStyleSheet("background: transparent;")
        ov_layout.addWidget(self._empty_icon)

        self._empty_title = QLabel("В этой вкладке пока нет звуков")
        self._empty_title.setObjectName("emptyTitle")
        self._empty_title.setAlignment(Qt.AlignCenter)
        ov_layout.addWidget(self._empty_title)

        self._empty_subtitle = QLabel("Перетащите аудиофайлы или папки сюда, либо нажмите «Добавить»")
        self._empty_subtitle.setObjectName("emptySubtitle")
        self._empty_subtitle.setAlignment(Qt.AlignCenter)
        self._empty_subtitle.setWordWrap(True)
        ov_layout.addWidget(self._empty_subtitle)

        self._theme = "dark"
        self._update_empty_icon()
        self._update_empty_overlay()

    def set_theme(self, theme: str):
        self._theme = theme
        self._update_empty_icon()

    def _update_empty_icon(self):
        pal = get_palette(self._theme)
        self._empty_icon.setPixmap(make_icon("headphones", pal["subtext"], 36).pixmap(36, 36))

    def set_empty_message(self, title: str, subtitle: str):
        self._empty_title.setText(title)
        self._empty_subtitle.setText(subtitle)

    def _update_empty_overlay(self):
        if self.count() == 0:
            self._empty_overlay.setGeometry(self.viewport().rect())
            self._empty_overlay.show()
        else:
            self._empty_overlay.hide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._empty_overlay.setGeometry(self.viewport().rect())

    def clear(self):
        super().clear()
        self._update_empty_overlay()

    def addItem(self, item):
        super().addItem(item)
        self._update_empty_overlay()

    def _on_selection_changed(self):
        indices = [self.row(item) for item in self.selectedItems()]
        self.selection_changed.emit(indices)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            current_row = self.currentRow()
            if current_row >= 0:
                self.sound_play_requested.emit(current_row, "default")
            return

        if event.key() == Qt.Key_Delete:
            if self.selectedItems():
                self.delete_requested.emit()
            return

        if event.key() == Qt.Key_A and event.modifiers() == Qt.ControlModifier:
            self.selectAll()
            return

        super().keyPressEvent(event)

    def _on_item_double_clicked(self, item):
        row = self.row(item)
        if row >= 0:
            self.sound_play_requested.emit(row, "default")

    def contextMenuEvent(self, event):
        item = self.itemAt(event.pos())
        if item is not None:
            row = self.row(item)
            self.sound_context_menu.emit(row, event.globalPos())
        else:
            self.sound_context_menu.emit(-1, event.globalPos())

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.source() == self:
            event.acceptProposedAction()
            return
        elif event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                filepath = url.toLocalFile()
                if os.path.isdir(filepath):
                    event.acceptProposedAction()
                    return
                _, ext = os.path.splitext(filepath)
                if ext.lower() in SUPPORTED_FORMATS:
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dragMoveEvent(self, event):
        if event.source() == self or event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        if event.source() == self:
            drop_row = self.indexAt(event.pos()).row()
            if drop_row < 0:
                drop_row = self.count()

            selected_rows = sorted([self.row(item) for item in self.selectedItems()])
            if not selected_rows:
                event.ignore()
                return

            for i, from_row in enumerate(selected_rows):
                actual_from = from_row
                actual_to = drop_row + i
                if actual_to >= self.count():
                    actual_to = self.count() - 1
                self.sounds_reordered.emit(actual_from, actual_to)

            event.acceptProposedAction()

        elif event.mimeData().hasUrls():
            files = []
            for url in event.mimeData().urls():
                filepath = url.toLocalFile()
                if os.path.isfile(filepath):
                    _, ext = os.path.splitext(filepath)
                    if ext.lower() in SUPPORTED_FORMATS:
                        files.append(filepath)
                elif os.path.isdir(filepath):
                    # Ограничиваем обход, чтобы перетаскивание огромной
                    # папки (например, ~/Music) не подвешивало GUI-поток
                    max_files = 2000
                    for root, _, filenames in os.walk(filepath):
                        for fname in sorted(filenames):
                            fpath = os.path.join(root, fname)
                            _, ext = os.path.splitext(fpath)
                            if ext.lower() in SUPPORTED_FORMATS:
                                files.append(fpath)
                                if len(files) >= max_files:
                                    break
                        if len(files) >= max_files:
                            print(f"[SoundListWidget] Слишком много файлов, обход папки остановлен: {filepath}")
                            break

            if files:
                self.files_dropped.emit(files)
                event.acceptProposedAction()
                return

        event.ignore()


# ─── Виджет верхней панели ────────────────────────────────────────

class TopBarWidget(QWidget):
    """Компактная двухстрочная панель управления: шапка + тулбар."""

    volume_changed = pyqtSignal(int)       # 0-100
    search_changed = pyqtSignal(str)
    stop_all_clicked = pyqtSignal()
    loop_toggled = pyqtSignal(bool)
    settings_clicked = pyqtSignal()
    add_sound_clicked = pyqtSignal()

    def __init__(self, initial_volume: int = 75, loop_enabled: bool = False,
                 theme: str = "dark", parent=None):
        super().__init__(parent)
        self._theme = theme
        self._search_action = None
        self._setup_ui(initial_volume, loop_enabled)
        self._apply_icons()

    def _setup_ui(self, initial_volume: int, loop_enabled: bool):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QFrame()
        header.setObjectName("topHeader")
        main_layout = QVBoxLayout(header)
        main_layout.setContentsMargins(14, 10, 14, 10)
        main_layout.setSpacing(10)

        # ── Строка 1: Бренд + статус | Мастер-громкость + Настройки ──
        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        self.logo_label = QLabel()
        self.logo_label.setFixedSize(22, 22)
        self.logo_label.setStyleSheet("background: transparent;")
        top_row.addWidget(self.logo_label)

        title = QLabel("botyaraPAD")
        title.setObjectName("titleLabel")
        top_row.addWidget(title)

        self.status_label = QLabel("Не активен")
        self.status_label.setObjectName("statusPill")
        self.status_label.setProperty("state", "idle")
        top_row.addWidget(self.status_label)

        top_row.addStretch()

        self.vol_icon = QLabel()
        self.vol_icon.setFixedSize(18, 18)
        self.vol_icon.setStyleSheet("background: transparent;")
        self.vol_icon.setToolTip("Мастер-громкость")
        top_row.addWidget(self.vol_icon)

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(initial_volume)
        self.volume_slider.setFixedWidth(150)
        self.volume_slider.setFixedHeight(22)
        self.volume_slider.setToolTip("Общая громкость звуков")
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        top_row.addWidget(self.volume_slider)

        self.volume_value_label = QLabel(f"{initial_volume}%")
        self.volume_value_label.setFixedWidth(38)
        self.volume_value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.volume_value_label.setObjectName("volumeLabel")
        top_row.addWidget(self.volume_value_label)

        vsep = QFrame()
        vsep.setObjectName("vSep")
        vsep.setFixedHeight(20)
        top_row.addWidget(vsep)

        self.settings_btn = QPushButton(" Настройки")
        self.settings_btn.setFixedHeight(32)
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.clicked.connect(self.settings_clicked.emit)
        top_row.addWidget(self.settings_btn)

        main_layout.addLayout(top_row)

        # ── Строка 2: Поиск + Основные действия ──
        controls_row = QHBoxLayout()
        controls_row.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск звуков... (Ctrl+F)")
        self.search_input.setFixedHeight(34)
        self.search_input.textChanged.connect(self.search_changed.emit)
        self.search_input.setClearButtonEnabled(True)
        controls_row.addWidget(self.search_input, stretch=1)

        self.add_btn = QPushButton(" Добавить")
        self.add_btn.setObjectName("primaryBtn")
        self.add_btn.setFixedHeight(34)
        self.add_btn.setCursor(Qt.PointingHandCursor)
        self.add_btn.setToolTip("Добавить аудиофайлы в текущую вкладку")
        self.add_btn.clicked.connect(self.add_sound_clicked.emit)
        controls_row.addWidget(self.add_btn)

        self.loop_btn = QPushButton(" Цикл")
        self.loop_btn.setObjectName("loopBtn")
        self.loop_btn.setCheckable(True)
        self.loop_btn.setChecked(loop_enabled)
        self.loop_btn.setFixedHeight(34)
        self.loop_btn.setCursor(Qt.PointingHandCursor)
        self.loop_btn.setToolTip("Зацикливать запускаемые звуки")
        self.loop_btn.toggled.connect(self._on_loop_toggled)
        controls_row.addWidget(self.loop_btn)

        self.stop_all_btn = QPushButton(" Стоп всё")
        self.stop_all_btn.setObjectName("stopAllBtn")
        self.stop_all_btn.setFixedHeight(34)
        self.stop_all_btn.setCursor(Qt.PointingHandCursor)
        self.stop_all_btn.setToolTip("Немедленно остановить все играющие звуки")
        self.stop_all_btn.clicked.connect(self.stop_all_clicked.emit)
        controls_row.addWidget(self.stop_all_btn)

        main_layout.addLayout(controls_row)
        outer.addWidget(header)

    def set_theme(self, theme: str):
        self._theme = theme
        self._apply_icons()

    def _apply_icons(self):
        pal = get_palette(self._theme)
        self.logo_label.setPixmap(make_icon("headphones", pal["accent"], 20).pixmap(20, 20))
        self.vol_icon.setPixmap(make_icon("speaker", pal["subtext"], 16).pixmap(16, 16))
        self.settings_btn.setIcon(make_icon("settings", pal["text"], 15))
        self.add_btn.setIcon(make_icon("plus", pal["on_accent"], 15))
        self.stop_all_btn.setIcon(make_icon("stop", pal["on_accent"], 13))

        loop_color = pal["on_accent"] if self.loop_btn.isChecked() else pal["text"]
        self.loop_btn.setIcon(make_icon("loop", loop_color, 15))

        if self._search_action is not None:
            self.search_input.removeAction(self._search_action)
        self._search_action = self.search_input.addAction(
            make_icon("search", pal["subtext"], 15),
            QLineEdit.LeadingPosition
        )

    def _on_loop_toggled(self, checked: bool):
        pal = get_palette(self._theme)
        loop_color = pal["on_accent"] if checked else pal["text"]
        self.loop_btn.setIcon(make_icon("loop", loop_color, 15))
        self.loop_toggled.emit(checked)

    def _on_volume_changed(self, value: int):
        self.volume_value_label.setText(f"{value}%")
        self.volume_changed.emit(value)

    def set_status(self, text: str):
        clean = text.lstrip("✅❌⏹⚠️▶🔍 ").strip() or text
        lower = text.lower()
        if "активен" in lower and "не " not in lower:
            state = "active"
        elif "ошибка" in lower or "❌" in text:
            state = "error"
        else:
            state = "idle"
        self.status_label.setText(clean)
        self.status_label.setProperty("state", state)
        _repolish(self.status_label)

    def set_volume(self, value: int):
        self.volume_slider.blockSignals(True)
        self.volume_slider.setValue(value)
        self.volume_value_label.setText(f"{value}%")
        self.volume_slider.blockSignals(False)

    def set_loop(self, enabled: bool):
        self.loop_btn.blockSignals(True)
        self.loop_btn.setChecked(enabled)
        self.loop_btn.blockSignals(False)
        pal = get_palette(self._theme)
        loop_color = pal["on_accent"] if enabled else pal["text"]
        self.loop_btn.setIcon(make_icon("loop", loop_color, 15))


# ─── Диалоги редактирования ──────────────────────────────────────

class KeybindDialog(QDialog):
    """Диалог для записи горячей клавиши."""

    def __init__(self, current_keybind: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Горячая клавиша")
        self.setModal(True)
        self.setFixedSize(420, 190)

        self.keybind_str = current_keybind

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        info_label = QLabel("Нажмите желаемую комбинацию клавиш (например, Ctrl+Shift+A):")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        self.display_label = QLabel(current_keybind or "Нажмите клавиши...")
        self.display_label.setObjectName("keybindPreview")
        self.display_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.display_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        clear_btn = QPushButton("Очистить")
        clear_btn.clicked.connect(self._clear)
        btn_row.addWidget(clear_btn)

        btn_row.addStretch()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        ok_btn = QPushButton("Сохранить")
        ok_btn.setObjectName("primaryBtn")
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)

        layout.addLayout(btn_row)
        self.setFocus()

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta):
            return

        modifiers = []
        if event.modifiers() & Qt.ControlModifier:
            modifiers.append("Ctrl")
        if event.modifiers() & Qt.ShiftModifier:
            modifiers.append("Shift")
        if event.modifiers() & Qt.AltModifier:
            modifiers.append("Alt")
        if event.modifiers() & Qt.MetaModifier:
            modifiers.append("Super")

        key_name = QKeySequence(key).toString()
        if key_name and key_name not in modifiers:
            self.keybind_str = "+".join(modifiers + [key_name])
            self.display_label.setText(self.keybind_str)

    def _clear(self):
        self.keybind_str = ""
        self.display_label.setText("Нажмите клавиши...")

    def get_keybind(self) -> str:
        return self.keybind_str


class VolumeDialog(QDialog):
    """Удобный диалог настройки громкости конкретного звука со слайдером и пресетами."""

    def __init__(self, current_volume: int = 100, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Громкость звука")
        self.setModal(True)
        self.setFixedSize(360, 175)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(QLabel("Уровень громкости:"))
        top.addStretch()
        self.val_label = QLabel(f"{current_volume}%")
        self.val_label.setObjectName("titleLabel")
        top.addWidget(self.val_label)
        layout.addLayout(top)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(current_volume)
        self.slider.valueChanged.connect(lambda v: self.val_label.setText(f"{v}%"))
        layout.addWidget(self.slider)

        presets_row = QHBoxLayout()
        presets_row.setSpacing(6)
        for pct in (25, 50, 75, 100):
            btn = QPushButton(f"{pct}%")
            btn.setFixedHeight(26)
            btn.clicked.connect(lambda _, v=pct: self.slider.setValue(v))
            presets_row.addWidget(btn)
        layout.addLayout(presets_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        ok_btn = QPushButton("Применить")
        ok_btn.setObjectName("primaryBtn")
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        layout.addLayout(btn_row)

    def get_volume(self) -> int:
        return self.slider.value()


class PlayModeDialog(QDialog):
    """Диалог выбора режима воспроизведения."""

    def __init__(self, current_mode: str = "both", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Режим воспроизведения")
        self.setModal(True)
        self.setFixedSize(360, 195)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Куда направлять звук при запуске:"))

        self._group = QButtonGroup(self)
        options = [
            ("both", "Динамик + Микрофон (слышите вы и собеседники)"),
            ("speaker", "Только динамик (слышите только вы)"),
            ("mic", "Только микрофон (слышат только собеседники)"),
        ]
        for idx, (code, title) in enumerate(options):
            rb = QRadioButton(title)
            rb.setProperty("mode_code", code)
            if code == current_mode:
                rb.setChecked(True)
            self._group.addButton(rb, idx)
            layout.addWidget(rb)

        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        ok_btn = QPushButton("Выбрать")
        ok_btn.setObjectName("primaryBtn")
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        layout.addLayout(btn_row)

    def get_mode(self) -> str:
        checked = self._group.checkedButton()
        if checked:
            return checked.property("mode_code")
        return ""


class SoundEditDialog:
    """Набор статических методов для редактирования параметров звука."""

    @staticmethod
    def edit_custom_name(parent, current_name: str) -> str:
        text, ok = QInputDialog.getText(
            parent,
            "Кастомное название",
            "Введите новое название (оставьте пустым для сброса):",
            QLineEdit.Normal,
            current_name
        )
        if ok:
            return text.strip()
        return current_name

    @staticmethod
    def edit_volume(parent, current_volume: int) -> int:
        dlg = VolumeDialog(current_volume, parent)
        if dlg.exec_() == QDialog.Accepted:
            return dlg.get_volume()
        return current_volume

    @staticmethod
    def choose_play_mode(parent, current_mode: str = "both") -> str:
        dlg = PlayModeDialog(current_mode, parent)
        if dlg.exec_() == QDialog.Accepted:
            return dlg.get_mode()
        return ""

    @staticmethod
    def edit_keybind(parent, current_keybind: str) -> str:
        dialog = KeybindDialog(current_keybind, parent)
        if dialog.exec_() == QDialog.Accepted:
            return dialog.get_keybind()
        return current_keybind
