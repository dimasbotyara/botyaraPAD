"""
botyaraPAD - Settings Window
Окно настроек приложения.
"""

import re
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QCheckBox, QLineEdit, QGroupBox, QFormLayout,
    QSizePolicy, QMessageBox, QScrollArea, QWidget, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QFont

from config_manager import ConfigManager
from audio_engine import PipeWireVirtualMic
from ui_icons import make_icon, get_palette
from ui_themes import THEMES, THEME_ORDER, resolve_theme_id, make_theme_swatch_icon, get_theme_stylesheet
from ui_fonts import BUNDLED_FONTS, DEFAULT_FONT_FAMILY, load_bundled_fonts, resolve_font_family


class SettingsWindow(QDialog):
    """Окно настроек botyaraPAD."""

    settings_applied = pyqtSignal()  # Сигнал о применении настроек (перезапуск аудио)
    theme_changed = pyqtSignal(str)  # Сигнал о смене темы

    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        load_bundled_fonts()
        self.setWindowTitle("botyaraPAD — Настройки")
        self.resize(620, 860)
        self.setMinimumSize(520, 480)
        self.setModal(True)

        self._sources_cache = []
        self._sinks_cache = []
        self._setup_ui()
        self._load_current_settings()
        self._apply_appearance_preview(
            resolve_theme_id(self.config.get("theme", "dark")),
            resolve_font_family(self.config.get("font_family", DEFAULT_FONT_FAMILY)),
        )
        self.theme_combo.currentIndexChanged.connect(self._on_appearance_combo_changed)
        self.font_combo.currentIndexChanged.connect(self._on_appearance_combo_changed)

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setSpacing(12)
        root_layout.setContentsMargins(16, 16, 16, 16)

        # Прокручиваемая область, чтобы поля никогда не сжимались
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(4, 6, 8, 4)
        layout.setSpacing(6)

        # ── Группа: Виртуальный микрофон ──
        mic_group = QGroupBox("Виртуальный микрофон")
        mic_form = QFormLayout(mic_group)
        mic_form.setSpacing(10)
        mic_form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        mic_form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.device_name_input = QLineEdit()
        self.device_name_input.setPlaceholderText("botyaraPAD")
        self.device_name_input.setMaxLength(50)
        self.device_name_input.setMinimumHeight(34)
        mic_form.addRow("Имя устройства:", self.device_name_input)

        source_layout = QHBoxLayout()
        source_layout.setSpacing(6)
        self.source_combo = QComboBox()
        self.source_combo.setMinimumHeight(34)
        self.source_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        source_layout.addWidget(self.source_combo)

        self.refresh_sources_btn = QPushButton()
        self.refresh_sources_btn.setFixedSize(34, 34)
        self.refresh_sources_btn.setIconSize(QSize(16, 16))
        self.refresh_sources_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_sources_btn.setToolTip("Обновить список микрофонов")
        self.refresh_sources_btn.clicked.connect(self._refresh_sources)
        source_layout.addWidget(self.refresh_sources_btn)

        mic_form.addRow("Реальный микрофон:", source_layout)

        self.pass_through_check = QCheckBox("Прокидывать реальный микрофон в виртуальный")
        self.pass_through_check.setToolTip(
            "Если включено, ваш голос из реального микрофона\n"
            "будет слышен собеседникам вместе со звуками\n"
            "(без эха в ваших наушниках)"
        )
        mic_form.addRow("", self.pass_through_check)

        layout.addWidget(mic_group)

        # ── Группа: Устройства вывода ──
        output_group = QGroupBox("Устройства вывода")
        output_form = QFormLayout(output_group)
        output_form.setSpacing(10)
        output_form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        output_form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        sink_layout = QHBoxLayout()
        sink_layout.setSpacing(6)
        self.sink_combo = QComboBox()
        self.sink_combo.setMinimumHeight(34)
        self.sink_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        sink_layout.addWidget(self.sink_combo)

        self.refresh_sinks_btn = QPushButton()
        self.refresh_sinks_btn.setFixedSize(34, 34)
        self.refresh_sinks_btn.setIconSize(QSize(16, 16))
        self.refresh_sinks_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_sinks_btn.setToolTip("Обновить список устройств вывода")
        self.refresh_sinks_btn.clicked.connect(self._refresh_sinks)
        sink_layout.addWidget(self.refresh_sinks_btn)

        output_form.addRow("Устройство для звуков:", sink_layout)

        hint_label = QLabel("Выберите устройство вывода или оставьте «Системное по умолчанию»")
        hint_label.setObjectName("hintLabel")
        hint_label.setWordWrap(True)
        output_form.addRow("", hint_label)

        layout.addWidget(output_group)

        # ── Группа: Воспроизведение ──
        play_group = QGroupBox("Воспроизведение")
        play_form = QFormLayout(play_group)
        play_form.setSpacing(10)
        play_form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        play_form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.default_mode_combo = QComboBox()
        self.default_mode_combo.setMinimumHeight(34)
        self.default_mode_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.default_mode_combo.addItem("Динамик + Микрофон", "both")
        self.default_mode_combo.addItem("Только динамик", "speaker")
        self.default_mode_combo.addItem("Только микрофон", "mic")
        play_form.addRow("Режим по умолчанию:", self.default_mode_combo)

        self.overlap_check = QCheckBox("Разрешить одновременное наложение звуков")
        self.overlap_check.setToolTip(
            "Если выключено, запуск нового звука остановит предыдущий"
        )
        play_form.addRow("", self.overlap_check)

        layout.addWidget(play_group)

        # ── Группа: Интерфейс ──
        ui_group = QGroupBox("Интерфейс")
        ui_form = QFormLayout(ui_group)
        ui_form.setSpacing(10)
        ui_form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        ui_form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.theme_combo = QComboBox()
        self.theme_combo.setMinimumHeight(34)
        self.theme_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.theme_combo.setMaxVisibleItems(12)
        for tid in THEME_ORDER:
            self.theme_combo.addItem(
                make_theme_swatch_icon(tid, 14),
                THEMES[tid]["name"],
                tid
            )
        ui_form.addRow("Тема оформления:", self.theme_combo)

        self.font_combo = QComboBox()
        self.font_combo.setMinimumHeight(34)
        self.font_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.font_combo.setMaxVisibleItems(12)
        for idx, (fid, label) in enumerate(BUNDLED_FONTS):
            self.font_combo.addItem(label, fid)
            self.font_combo.setItemData(idx, QFont(fid, 10), Qt.FontRole)
        ui_form.addRow("Шрифт интерфейса:", self.font_combo)

        layout.addWidget(ui_group)

        # ── Группа: О программе ──
        info_group = QGroupBox("О программе")
        info_layout = QVBoxLayout(info_group)
        info_layout.setSpacing(4)

        info_text = QLabel(
            "botyaraPAD — звуковая панель для Linux (PipeWire / PulseAudio).\n"
            "Звуки направляются в виртуальный микрофон для Discord, OBS и игр, "
            "а ваш реальный микрофон прокидывается без эха в наушниках.\n"
            "Стек: PyQt5, pygame, ffmpeg, pactl, pynput (Wayland и X11)."
        )
        info_text.setObjectName("hintLabel")
        info_text.setWordWrap(True)
        info_layout.addWidget(info_text)

        layout.addWidget(info_group)
        layout.addStretch()

        # Выравниваем левую колонку всех форм по единой ширине
        for form in (mic_form, output_form, play_form, ui_form):
            for row in range(form.rowCount()):
                item = form.itemAt(row, QFormLayout.LabelRole)
                if item and item.widget():
                    item.widget().setMinimumWidth(165)

        scroll.setWidget(content)
        root_layout.addWidget(scroll, stretch=1)

        # ── Нижняя панель кнопок ──
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        buttons_layout.addStretch()

        self.cancel_btn = QPushButton(" Отмена")
        self.cancel_btn.setFixedHeight(36)
        self.cancel_btn.setMinimumWidth(120)
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_btn)

        self.apply_btn = QPushButton(" Применить")
        self.apply_btn.setObjectName("primaryBtn")
        self.apply_btn.setFixedHeight(36)
        self.apply_btn.setMinimumWidth(135)
        self.apply_btn.setCursor(Qt.PointingHandCursor)
        self.apply_btn.clicked.connect(self._apply_settings)
        buttons_layout.addWidget(self.apply_btn)

        root_layout.addLayout(buttons_layout)

    def _on_appearance_combo_changed(self):
        tid = self.theme_combo.currentData() or self.config.get("theme", "dark")
        fid = self.font_combo.currentData() or self.config.get("font_family", DEFAULT_FONT_FAMILY)
        self._apply_appearance_preview(tid, fid)

    def _apply_appearance_preview(self, theme_id: str, font_family: str):
        tid = resolve_theme_id(theme_id)
        fid = resolve_font_family(font_family)
        self.setFont(QFont(fid))
        self.setStyleSheet(get_theme_stylesheet(tid, fid))
        self._apply_icons(tid)

    def _apply_icons(self, theme_id: str = None):
        theme = resolve_theme_id(theme_id or self.config.get("theme", "dark"))
        pal = get_palette(theme)
        self.refresh_sources_btn.setIcon(make_icon("refresh", pal["text"], 15))
        self.refresh_sinks_btn.setIcon(make_icon("refresh", pal["text"], 15))
        self.cancel_btn.setIcon(make_icon("close", pal["text"], 13))
        self.apply_btn.setIcon(make_icon("check", pal["on_accent"], 14))

        self.default_mode_combo.setItemIcon(0, make_icon("both", pal["accent"], 14))
        self.default_mode_combo.setItemIcon(1, make_icon("speaker", pal["text"], 14))
        self.default_mode_combo.setItemIcon(2, make_icon("mic", pal["text"], 14))

    def _load_current_settings(self):
        """Загрузить текущие настройки в UI."""
        self.device_name_input.setText(self.config.get("device_name", "botyaraPAD"))
        self.pass_through_check.setChecked(self.config.get("pass_through_mic", True))

        default_mode = self.config.get("default_play_mode", "both")
        index = self.default_mode_combo.findData(default_mode)
        if index >= 0:
            self.default_mode_combo.setCurrentIndex(index)

        self.overlap_check.setChecked(self.config.get("allow_overlap", True))

        theme = resolve_theme_id(self.config.get("theme", "dark"))
        theme_index = self.theme_combo.findData(theme)
        if theme_index >= 0:
            self.theme_combo.setCurrentIndex(theme_index)

        font_family = resolve_font_family(self.config.get("font_family", DEFAULT_FONT_FAMILY))
        font_index = self.font_combo.findData(font_family)
        if font_index >= 0:
            self.font_combo.setCurrentIndex(font_index)

        self._refresh_sources()
        self._refresh_sinks()

        saved_source = self.config.get("source_mic", "")
        if saved_source:
            idx = self.source_combo.findData(saved_source)
            if idx >= 0:
                self.source_combo.setCurrentIndex(idx)

        saved_sink = self.config.get("speaker_sink", "")
        if saved_sink:
            idx = self.sink_combo.findData(saved_sink)
            if idx >= 0:
                self.sink_combo.setCurrentIndex(idx)

    def _refresh_sources(self):
        """Обновить список доступных микрофонов."""
        current_val = self.source_combo.currentData()
        self.source_combo.clear()
        self.source_combo.addItem("(не выбрано)", "")

        sources = PipeWireVirtualMic.get_available_sources()
        self._sources_cache = sources

        device_name = self.config.get("device_name", "botyaraPAD")
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', device_name).lower()
        pal = get_palette(self.config.get("theme", "dark"))
        mic_icon = make_icon("mic", pal["subtext"], 14)

        for src in sources:
            name = src.get("name", "")
            desc = src.get("description", name)
            if name.lower() == f"{sanitized}_mic" or desc.lower() == device_name.lower():
                continue
            self.source_combo.addItem(mic_icon, desc, name)

        if current_val:
            idx = self.source_combo.findData(current_val)
            if idx >= 0:
                self.source_combo.setCurrentIndex(idx)

    def _refresh_sinks(self):
        """Обновить список доступных устройств вывода."""
        current_val = self.sink_combo.currentData()
        self.sink_combo.clear()
        self.sink_combo.addItem("(системное по умолчанию)", "")

        sinks = PipeWireVirtualMic.get_available_sinks()
        self._sinks_cache = sinks

        device_name = self.config.get("device_name", "botyaraPAD")
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', device_name).lower()
        pal = get_palette(self.config.get("theme", "dark"))
        spk_icon = make_icon("speaker", pal["subtext"], 14)

        for sink in sinks:
            name = sink.get("name", "")
            desc = sink.get("description", name)
            if name.lower() == f"{sanitized}_sink" or desc.lower() == f"{device_name}_sink".lower():
                continue
            self.sink_combo.addItem(spk_icon, desc, name)

        if current_val:
            idx = self.sink_combo.findData(current_val)
            if idx >= 0:
                self.sink_combo.setCurrentIndex(idx)

    def _apply_settings(self):
        """Применить настройки."""
        old_theme = self.config.get("theme", "dark")
        old_font = self.config.get("font_family", DEFAULT_FONT_FAMILY)
        old_device = self.config.get("device_name", "botyaraPAD")
        old_source = self.config.get("source_mic", "")
        old_sink = self.config.get("speaker_sink", "")
        old_pass = self.config.get("pass_through_mic", True)

        new_settings = {
            "device_name": self.device_name_input.text().strip() or "botyaraPAD",
            "source_mic": self.source_combo.currentData() or "",
            "speaker_sink": self.sink_combo.currentData() or "",
            "pass_through_mic": self.pass_through_check.isChecked(),
            "default_play_mode": self.default_mode_combo.currentData(),
            "allow_overlap": self.overlap_check.isChecked(),
            "theme": self.theme_combo.currentData(),
            "font_family": self.font_combo.currentData() or DEFAULT_FONT_FAMILY,
        }

        self.config.update_settings(new_settings)

        new_theme = new_settings["theme"]
        new_font = new_settings["font_family"]
        if new_theme != old_theme or new_font != old_font:
            self.theme_changed.emit(new_theme)

        audio_changed = (
            old_device != new_settings["device_name"]
            or old_source != new_settings["source_mic"]
            or old_sink != new_settings["speaker_sink"]
            or old_pass != new_settings["pass_through_mic"]
        )

        if audio_changed:
            self.settings_applied.emit()
            if old_device != new_settings["device_name"] or old_sink != new_settings["speaker_sink"]:
                QMessageBox.information(
                    self,
                    "Перезапуск аудио",
                    "Настройки аудиоустройств изменены.\n"
                    "Аудио-движок будет перезапущен."
                )

        self.accept()
