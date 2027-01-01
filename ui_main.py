"""
botyaraPAD - Main Window
Главное окно приложения.
"""

import os
import threading
import time

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidgetItem, QMenu, QFrame,
    QFileDialog, QInputDialog, QMessageBox,
    QLineEdit, QLabel, QPushButton, QShortcut
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QTimer, QObject
from PyQt5.QtGui import QKeySequence

from config_manager import ConfigManager
from sound_manager import SoundLibrary, SUPPORTED_FORMATS, is_supported_format
from audio_engine import AudioEngine
from ui_widgets import (
    SoundListWidget, SoundItemWidget, TopBarWidget,
    AudioMeterSidebar, SoundTabWidget, SoundEditDialog, get_theme_stylesheet
)
from ui_settings import SettingsWindow
from ui_icons import make_icon, get_palette
from ui_fonts import load_bundled_fonts, apply_app_font, resolve_font_family, DEFAULT_FONT_FAMILY


DEFAULT_FOOTER_HINT = "Перетащите файлы или папки • ПКМ — меню • Ctrl+F — поиск"


class SignalBridge(QObject):
    """Мост для сигналов из фоновых потоков в GUI."""
    duration_loaded = pyqtSignal(object, object)  # (SoundInfo, duration|None)
    sound_started = pyqtSignal(int, int, int)     # (tab_index, sound_index, channel_id)
    sound_finished = pyqtSignal(int)              # channel_id
    engine_status = pyqtSignal(str)               # статус движка в top_bar
    footer_status = pyqtSignal(str)               # статус действий в футере
    keybind_triggered = pyqtSignal(int, int)      # tab_index, sound_index


class MainWindow(QMainWindow):
    """Главное окно botyaraPAD."""

    def __init__(self, config: ConfigManager, sound_library: SoundLibrary,
                 audio_engine: AudioEngine):
        super().__init__()
        self.config = config
        self.library = sound_library
        self.engine = audio_engine

        self.signals = SignalBridge()
        self.signals.duration_loaded.connect(self._on_duration_loaded)
        self.signals.sound_started.connect(self._on_sound_started)
        self.signals.sound_finished.connect(self._on_sound_finished)
        self.signals.engine_status.connect(self._on_engine_status_update)
        self.signals.footer_status.connect(self._set_footer_status)
        self.signals.keybind_triggered.connect(self._on_keybind_play)

        # Маппинг channel_id -> (tab_index, sound_index)
        self._playing_channels: dict[int, tuple[int, int]] = {}
        self._playing_lock = threading.Lock()

        # Поиск
        self._search_results = []
        self._is_searching = False
        self._search_query = ""

        # Выделенные элементы
        self._selected_sounds: list[tuple[int, int]] = []

        self._footer_reset_timer = QTimer(self)
        self._footer_reset_timer.setSingleShot(True)
        self._footer_reset_timer.timeout.connect(
            lambda: self.footer_status_label.setText(DEFAULT_FOOTER_HINT)
        )

        self._setup_window()
        load_bundled_fonts()
        self._setup_ui()
        self._apply_theme()
        self._setup_callbacks()
        self._start_engine()
        self._load_all_tabs()
        self._start_keybinds()

    def _setup_window(self):
        """Настройка окна."""
        self.setWindowTitle("botyaraPAD")
        width = max(920, self.config.get("window_width", 1020))
        height = self.config.get("window_height", 640)
        self.resize(width, height)
        self.setMinimumSize(820, 520)

    def _setup_ui(self):
        """Создание интерфейса."""
        theme = self.config.get("theme", "dark")

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Верхняя панель ──
        self.top_bar = TopBarWidget(
            initial_volume=self.config.get("master_volume", 75),
            loop_enabled=self.config.get("loop_enabled", False),
            theme=theme,
        )
        self.top_bar.volume_changed.connect(self._on_master_volume_changed)
        self.top_bar.search_changed.connect(self._on_search_changed)
        self.top_bar.stop_all_clicked.connect(self._on_stop_all)
        self.top_bar.loop_toggled.connect(self._on_loop_toggled)
        self.top_bar.settings_clicked.connect(self._open_settings)
        self.top_bar.add_sound_clicked.connect(self._on_add_sound)
        main_layout.addWidget(self.top_bar)

        # ── Центральная область: вкладки слева + сайдбар уровней справа ──
        workspace = QWidget()
        ws_layout = QHBoxLayout(workspace)
        ws_layout.setContentsMargins(14, 10, 14, 10)
        ws_layout.setSpacing(12)

        self.tab_widget = SoundTabWidget(theme=theme)
        self.tab_widget.tabBarDoubleClicked.connect(self._on_tab_double_clicked)
        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        self.tab_widget.tabMoved.connect(self._on_tab_moved)
        self.tab_widget.addTabClicked.connect(self._on_add_tab)
        self.tab_widget.tabBar().setContextMenuPolicy(Qt.CustomContextMenu)
        self.tab_widget.tabBar().customContextMenuRequested.connect(self._on_tab_context_menu)
        ws_layout.addWidget(self.tab_widget, stretch=1)

        # ── Сайдбар мониторинга уровней звука ──
        self.meter_sidebar = AudioMeterSidebar(theme=theme)
        ws_layout.addWidget(self.meter_sidebar)

        main_layout.addWidget(workspace, stretch=1)

        # ── Нижняя строка состояния (футер) ──
        bottom_bar = QFrame()
        bottom_bar.setObjectName("bottomBar")
        bottom_bar.setFixedHeight(32)
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setContentsMargins(14, 0, 14, 0)
        bottom_layout.setSpacing(10)

        self.footer_status_label = QLabel(DEFAULT_FOOTER_HINT)
        self.footer_status_label.setObjectName("hintLabel")
        bottom_layout.addWidget(self.footer_status_label, stretch=1)

        self.playing_count_label = QLabel("")
        self.playing_count_label.setObjectName("playingBadge")
        self.playing_count_label.hide()
        bottom_layout.addWidget(self.playing_count_label)

        self.tab_count_label = QLabel("0 звуков")
        self.tab_count_label.setObjectName("hintLabel")
        bottom_layout.addWidget(self.tab_count_label)

        main_layout.addWidget(bottom_bar)

        # ── Словарь: tab_index -> SoundListWidget ──
        self.sound_lists: dict[int, SoundListWidget] = {}

        # Таймер обновления играющих звуков и шкал прогресса
        self.playing_timer = QTimer(self)
        self.playing_timer.timeout.connect(self._update_playing_count)
        self.playing_timer.start(100)

        # Быстрый таймер обновления VU-метров в сайдбаре (20 FPS)
        self.meter_timer = QTimer(self)
        self.meter_timer.timeout.connect(self._update_audio_meters)
        self.meter_timer.start(50)

        self._setup_shortcuts()

    def _setup_shortcuts(self):
        """Настройка горячих клавиш приложения."""
        self.search_shortcut = QShortcut(QKeySequence("Ctrl+F"), self)
        self.search_shortcut.activated.connect(self._focus_search)

    def _focus_search(self):
        self.top_bar.search_input.setFocus()
        self.top_bar.search_input.selectAll()

    def _apply_theme(self):
        """Применить текущую тему и шрифт ко всем окнам, виджетам и иконкам."""
        theme = self.config.get("theme", "dark")
        font_family = resolve_font_family(self.config.get("font_family", DEFAULT_FONT_FAMILY))

        apply_app_font(font_family)
        self.setStyleSheet(get_theme_stylesheet(theme, font_family))
        self.top_bar.set_theme(theme)
        self.tab_widget.set_theme(theme)
        self.tab_widget._sync_tab_bar_geometry()
        self.meter_sidebar.set_theme(theme)

        for sound_list in self.sound_lists.values():
            sound_list.set_theme(theme)
            for row in range(sound_list.count()):
                widget = sound_list.itemWidget(sound_list.item(row))
                if isinstance(widget, SoundItemWidget):
                    widget.set_theme(theme)

    def _set_footer_status(self, text: str, timeout_ms: int = 4000):
        """Показать временное сообщение в футере."""
        clean = text.lstrip("✅❌⏹⚠️▶🔍 ").strip() or text
        self.footer_status_label.setText(clean)
        if timeout_ms > 0:
            self._footer_reset_timer.start(timeout_ms)

    def _update_tab_count_label(self):
        """Обновить счётчик звуков в текущей вкладке."""
        if self._is_searching:
            self.tab_count_label.setText(f"Найдено: {len(self._search_results)}")
            return
        idx = self.tab_widget.currentIndex()
        if idx >= 0:
            n = len(self.library.get_sounds(idx))
            word = "звук" if n % 10 == 1 and n % 100 != 11 else (
                "звука" if 2 <= n % 10 <= 4 and not (12 <= n % 100 <= 14) else "звуков"
            )
            self.tab_count_label.setText(f"{n} {word}")
        else:
            self.tab_count_label.setText("")

    def _setup_callbacks(self):
        self.engine.player.on_sound_finished = self._thread_safe_sound_finished

    def _thread_safe_sound_finished(self, channel_id: int):
        self.signals.sound_finished.emit(channel_id)

    # ═══ Запуск движка и биндов ═════════════════════════════════

    def _start_engine(self):
        """Запустить аудио-движок в фоне."""
        self.top_bar.set_status("Запуск...")

        def _start():
            success = self.engine.start()
            if success:
                self.signals.engine_status.emit("Активен")
            else:
                self.signals.engine_status.emit("Ошибка запуска")

        threading.Thread(target=_start, daemon=True).start()

    def _start_keybinds(self):
        def play_callback(tab_idx: int, sound_idx: int):
            self.signals.keybind_triggered.emit(tab_idx, sound_idx)

        self.library.start_keybinds(play_callback)

    def _on_keybind_play(self, tab_index: int, sound_index: int):
        self._on_sound_play(tab_index, sound_index, "default")

    # ═══ Загрузка вкладок ════════════════════════════════════════

    def _load_all_tabs(self):
        """
        Создать вкладки из библиотеки. Наполняется только первая (текущая)
        вкладка — остальные подгружаются лениво при первом показе, иначе
        запуск с большой библиотекой снова блокировал бы GUI.
        """
        self._rebuild_tab_indices(0)

    def _connect_sound_list(self, sound_list: SoundListWidget, tab_index: int):
        """Подключить сигналы списка звуков с фиксацией актуального индекса вкладки."""
        sound_list.files_dropped.connect(lambda files, idx=tab_index: self._on_files_dropped(idx, files))
        sound_list.sound_play_requested.connect(
            lambda si, mode, idx=tab_index: self._on_sound_play(idx, si, mode)
        )
        sound_list.sound_pause_requested.connect(
            lambda si, idx=tab_index: self._on_sound_pause(idx, si)
        )
        sound_list.sound_stop_requested.connect(
            lambda si, idx=tab_index: self._on_sound_stop(idx, si)
        )
        sound_list.sound_context_menu.connect(
            lambda si, pos, idx=tab_index: self._on_sound_context_menu(idx, si, pos)
        )
        sound_list.sounds_reordered.connect(
            lambda from_i, to_i, idx=tab_index: self._on_sounds_reordered(idx, from_i, to_i)
        )
        sound_list.selection_changed.connect(
            lambda indices, idx=tab_index: self._on_selection_changed(idx, indices)
        )
        sound_list.delete_requested.connect(self._delete_selected_sounds)

    def _disconnect_sound_list(self, sound_list: SoundListWidget):
        """Отключить все сигналы списка (перед переподключением)."""
        for signal in (
            sound_list.files_dropped,
            sound_list.sound_play_requested,
            sound_list.sound_pause_requested,
            sound_list.sound_stop_requested,
            sound_list.sound_context_menu,
            sound_list.sounds_reordered,
            sound_list.selection_changed,
            sound_list.delete_requested,
        ):
            try:
                signal.disconnect()
            except TypeError:
                pass

    def _rebind_tab_signal_indices(self):
        """
        Переподключить сигналы списков вкладок после их перетаскивания:
        лямбды хранят индекс вкладки, который после перемещения изменился.
        """
        for idx, sound_list in list(self.sound_lists.items()):
            self._disconnect_sound_list(sound_list)
            self._connect_sound_list(sound_list, idx)
            # у карточек внутри списка лямбды тоже держат старый индекс
            for row in range(sound_list.count()):
                widget = sound_list.itemWidget(sound_list.item(row))
                if isinstance(widget, SoundItemWidget):
                    self._rebind_widget_signals(widget, idx, row)

    def _rebind_widget_signals(self, widget: SoundItemWidget, tab_index: int, row: int):
        """Перепривязать сигналы карточки к актуальным (вкладка, индекс)."""
        for signal in (
            widget.play_requested,
            widget.pause_requested,
            widget.stop_requested,
            widget.mode_cycle_requested,
            widget.volume_edit_requested,
            widget.volume_step_requested,
        ):
            try:
                signal.disconnect()
            except TypeError:
                pass
        self._bind_widget_signals(widget, tab_index, is_search=self._is_searching)

    def _make_sound_list(self, tab_index: int) -> SoundListWidget:
        """Создать (без наполнения) список звуков для вкладки и подключить его сигналы."""
        theme = self.config.get("theme", "dark")

        sound_list = SoundListWidget()
        sound_list.set_theme(theme)
        sound_list.setDragEnabled(True)
        sound_list.set_empty_message(
            "В этой вкладке пока нет звуков",
            "Перетащите аудиофайлы или папки сюда, либо нажмите «Добавить»"
        )
        self._connect_sound_list(sound_list, tab_index)
        return sound_list

    def _create_tab_ui(self, tab_index: int):
        """Создать UI вкладки."""
        sound_list = self._make_sound_list(tab_index)
        self.sound_lists[tab_index] = sound_list
        self.tab_widget.addTab(sound_list, self.library.get_tab_name(tab_index))
        return sound_list

    def _bind_widget_signals(self, widget: SoundItemWidget, tab_index: int, is_search: bool = False):
        """Подключить сигналы карточки звука."""
        widget.play_requested.connect(
            lambda si, mode, ti=tab_index: self._on_sound_play(ti, si, mode)
        )
        widget.pause_requested.connect(
            lambda si, ti=tab_index: self._on_sound_pause(ti, si)
        )
        widget.stop_requested.connect(
            lambda si, ti=tab_index: self._on_sound_stop(ti, si)
        )
        if is_search:
            widget.mode_cycle_requested.connect(self._on_search_cycle_mode)
            widget.volume_edit_requested.connect(self._on_search_edit_volume)
            widget.volume_step_requested.connect(self._on_search_step_volume)
        else:
            widget.mode_cycle_requested.connect(
                lambda si, ti=tab_index: self._on_cycle_sound_mode(ti, si)
            )
            widget.volume_edit_requested.connect(
                lambda si, ti=tab_index: self._edit_sound_volume(ti, si)
            )
            widget.volume_step_requested.connect(
                lambda si, delta, ti=tab_index: self._step_sound_volume(ti, si, delta)
            )

    def _refresh_sound_list(self, tab_index: int):
        """Полностью перестроить список звуков во вкладке."""
        if tab_index not in self.sound_lists:
            return

        sound_list = self.sound_lists[tab_index]
        sound_list.setDragEnabled(True)
        sound_list.set_empty_message(
            "В этой вкладке пока нет звуков",
            "Перетащите аудиофайлы или папки сюда, либо нажмите «Добавить»"
        )
        sound_list.clear()

        theme = self.config.get("theme", "dark")
        sounds = self.library.get_sounds(tab_index)

        for i, sound in enumerate(sounds):
            item = QListWidgetItem()
            # Конструктор карточки НЕ запускает ffprobe: длительность берётся
            # из кеша, а если её ещё нет — считается в фоновом DurationLoader.
            widget = SoundItemWidget(sound, i, theme=theme)
            self._bind_widget_signals(widget, tab_index, is_search=False)
            item.setSizeHint(QSize(0, 62))
            sound_list.addItem(item)
            sound_list.setItemWidget(item, widget)

        if tab_index == self.tab_widget.currentIndex():
            self._update_tab_count_label()

        self._preload_durations(tab_index)

    def _preload_durations(self, tab_index: int):
        """Попросить фоновый загрузчик посчитать длительности звуков вкладки."""
        self.library.preload_durations_async(
            tab_index,
            callback=lambda si, ti=tab_index: self._push_duration_update(ti, si)
        )

    def _push_duration_update(self, tab_index: int, sound_index: int):
        """Потокобезопасно уведомить GUI, что длительность звука загружена."""
        sounds = self.library.get_sounds(tab_index)
        if 0 <= sound_index < len(sounds):
            sound = sounds[sound_index]
            self.signals.duration_loaded.emit(sound, sound.duration)

    def _rebuild_tab_indices(self, new_current: int | None = None, rebuild_all: bool = False):
        """
        Пересоздать вкладки после добавления/удаления вкладки.

        Раньше здесь на каждую вкладку заново строились карточки ВСЕХ звуков
        (и на каждую карточку синхронно вызывался ffprobe) — на 6 вкладках по
        25 звуков это давало 8+ секунд «не отвечает».

        Теперь: пустые списки-контейнеры создаются заново (это дёшево, зато
        лямбды получают актуальные индексы вкладок), а наполняется только
        целевая вкладка (или все — при первичной загрузке).
        """
        tab_count = self.library.get_tab_count()
        previous_index = self.tab_widget.currentIndex()

        self.sound_lists.clear()
        while self.tab_widget.count() > 0:
            self.tab_widget.removeTab(0)

        for tab_idx in range(tab_count):
            self._create_tab_ui(tab_idx)

        target = new_current if new_current is not None else previous_index
        target = max(0, min(tab_count - 1, target)) if tab_count > 0 else -1

        if tab_count > 0:
            # Переключаем вкладку без побочных эффектов _on_tab_changed:
            # список целевой вкладки всё равно будет построен ниже.
            self.tab_widget.tabBar().blockSignals(True)
            try:
                self.tab_widget.setCurrentIndex(target)
            finally:
                self.tab_widget.tabBar().blockSignals(False)

        if self._is_searching and self._search_query:
            if target >= 0:
                self._populate_search_results(target)
        elif rebuild_all:
            for tab_idx in range(tab_count):
                self._refresh_sound_list(tab_idx)
        elif target >= 0:
            self._refresh_sound_list(target)

        self._update_tab_count_label()

    def _refresh_all_tabs_ui(self):
        self._load_all_tabs()

    # ═══ Обработчики вкладок ═════════════════════════════════════

    def _on_add_tab(self):
        name, ok = QInputDialog.getText(
            self, "Новая вкладка", "Название вкладки:",
            QLineEdit.Normal, ""
        )
        if ok and name.strip():
            self.library.add_tab(name.strip())
            # перестраиваем только новую вкладку, остальные списки не трогаем
            self._rebuild_tab_indices(new_current=self.library.get_tab_count() - 1)

    def _on_tab_double_clicked(self, index: int):
        if index < 0:
            return
        current_name = self.library.get_tab_name(index)
        name, ok = QInputDialog.getText(
            self, "Переименовать вкладку",
            "Новое название:",
            QLineEdit.Normal, current_name
        )
        if ok and name.strip():
            self.library.rename_tab(index, name.strip())
            self.tab_widget.setTabText(index, name.strip())

    def _on_tab_moved(self, from_index: int, to_index: int):
        """Синхронизация порядка вкладок при перетаскивании пользователем."""
        self.library.move_tab(from_index, to_index)

        # Виджет вкладки уже переставлен Qt'ом — восстанавливаем маппинг
        # индекс -> список по фактическому порядку вкладок
        new_sound_lists = {}
        for idx in range(self.tab_widget.count()):
            w = self.tab_widget.widget(idx)
            if isinstance(w, SoundListWidget):
                new_sound_lists[idx] = w
        self.sound_lists = new_sound_lists

        # Перепривязываем сигналы к новым индексам (без пересборки карточек!)
        self._rebind_tab_signal_indices()

        # Обновляем индексы активных каналов
        with self._playing_lock:
            for ch_id, (ti, si) in list(self._playing_channels.items()):
                if ti == from_index:
                    new_ti = to_index
                elif from_index < ti <= to_index:
                    new_ti = ti - 1
                elif to_index <= ti < from_index:
                    new_ti = ti + 1
                else:
                    new_ti = ti
                self._playing_channels[ch_id] = (new_ti, si)

        # Восстанавливаем режим поиска, если активен
        if self._is_searching and self._search_query:
            self._on_search_changed(self._search_query)
        else:
            self._update_tab_count_label()

    def _on_tab_context_menu(self, pos):
        index = self.tab_widget.tabBar().tabAt(pos)
        if index < 0:
            return

        pal = get_palette(self.config.get("theme", "dark"))
        menu = QMenu(self)

        rename_action = menu.addAction(make_icon("edit", pal["text"], 14), "Переименовать")
        rename_action.triggered.connect(lambda: self._on_tab_double_clicked(index))

        if self.library.get_tab_count() > 1:
            delete_action = menu.addAction(make_icon("trash", pal["red"], 14), "Удалить вкладку")
            delete_action.triggered.connect(lambda: self._on_delete_tab(index))

        menu.exec_(self.tab_widget.tabBar().mapToGlobal(pos))

    def _on_delete_tab(self, index: int):
        tab_name = self.library.get_tab_name(index)
        sounds_count = len(self.library.get_sounds(index))

        msg = f"Удалить вкладку «{tab_name}»?"
        if sounds_count > 0:
            msg += f"\nВ ней {sounds_count} звук(ов), они будут удалены из списка."

        reply = QMessageBox.question(
            self, "Удаление вкладки", msg,
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.library.remove_tab(index)
            self._rebuild_tab_indices(new_current=min(index, self.library.get_tab_count() - 1))

    def _on_tab_changed(self, index: int):
        if index < 0 or index not in self.sound_lists:
            return

        if self._is_searching and self._search_query:
            self._populate_search_results(index)
        else:
            sound_list = self.sound_lists[index]
            # Ленивая загрузка: список вкладки наполняется только при первом
            # её показе. Раньше при добавлении вкладки наполнялись ВСЕ списки,
            # что и подвешивало интерфейс.
            if sound_list.count() == 0 and self.library.get_sounds(index):
                self._refresh_sound_list(index)
        self._update_tab_count_label()

    # ═══ Обработчики звуков ══════════════════════════════════════

    def _on_add_sound(self):
        current_tab = self.tab_widget.currentIndex()
        if current_tab < 0:
            return

        extensions = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_FORMATS))
        file_filter = f"Аудиофайлы ({extensions});;Все файлы (*.*)"

        files, _ = QFileDialog.getOpenFileNames(
            self, "Добавить звуки", "", file_filter
        )

        if files:
            self._add_files_to_tab(current_tab, files)

    def _on_files_dropped(self, tab_index: int, files: list):
        self._add_files_to_tab(tab_index, files)

    def _add_files_to_tab(self, tab_index: int, files: list):
        added = 0
        for filepath in files:
            if is_supported_format(filepath) and os.path.exists(filepath):
                sound = self.library.add_sound(tab_index, filepath)
                if sound is not None:
                    added += 1

        if added > 0:
            if self._is_searching:
                self.top_bar.search_input.clear()
            else:
                self._refresh_sound_list(tab_index)
            self._set_footer_status(f"Добавлено звуков: {added}")
        else:
            self._set_footer_status("Не удалось добавить выбранные файлы")

    def _on_sounds_reordered(self, tab_index: int, from_index: int, to_index: int):
        if self._is_searching:
            return
        self.library.move_sound(tab_index, from_index, to_index)
        self._refresh_sound_list(tab_index)
        self._set_footer_status("Порядок звуков обновлён")

    def _on_selection_changed(self, tab_index: int, indices: list):
        if self._is_searching and self._search_results:
            resolved = []
            for idx in indices:
                if 0 <= idx < len(self._search_results):
                    ti, si, _ = self._search_results[idx]
                    resolved.append((ti, si))
            self._selected_sounds = resolved
        else:
            self._selected_sounds = [(tab_index, idx) for idx in indices]

    def _resolve_sound_indices(self, tab_index: int, sound_index: int) -> tuple[int, int]:
        if self._is_searching and self._search_results:
            if 0 <= sound_index < len(self._search_results):
                real_tab, real_sound, _ = self._search_results[sound_index]
                return real_tab, real_sound
        return tab_index, sound_index

    def _on_sound_play(self, tab_index: int, sound_index: int, play_mode: str):
        tab_index, sound_index = self._resolve_sound_indices(tab_index, sound_index)

        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return

        sound = sounds[sound_index]
        if not sound.exists:
            QMessageBox.warning(self, "Файл не найден", f"Файл не найден:\n{sound.path}")
            return

        with self._playing_lock:
            for ch_id, (ti, si) in list(self._playing_channels.items()):
                if ti == tab_index and si == sound_index:
                    self.engine.stop_sound(ch_id)
                    self._playing_channels.pop(ch_id, None)
                    self._update_sound_widget_playing(tab_index, sound_index, False)
                    return

        if play_mode == "default":
            play_mode = sound.play_mode or self.config.get("default_play_mode", "both")

        def _play_thread():
            wav_path = sound.get_wav_path()
            if wav_path is None:
                self.signals.footer_status.emit(f"Не удалось подготовить: {sound.display_name}")
                return

            volume = sound.volume / 100.0
            loop = self.config.get("loop_enabled", False)

            channel_id = self.engine.play_sound(
                wav_path=wav_path,
                volume=volume,
                play_mode=play_mode,
                loop=loop
            )

            if channel_id >= 0:
                with self._playing_lock:
                    self._playing_channels[channel_id] = (tab_index, sound_index)
                # ВАЖНО: QTimer.singleShot создаёт таймер в ТЕКУЩЕМ потоке,
                # а из рабочего потока без собственного event loop он никогда
                # не сработает. Поэтому уведомляем GUI через сигнал.
                self.signals.sound_started.emit(tab_index, sound_index, channel_id)
                self.signals.footer_status.emit(f"Воспроизведение: {sound.display_name}")
            else:
                self.signals.footer_status.emit(f"Ошибка воспроизведения: {sound.display_name}")

        threading.Thread(target=_play_thread, daemon=True).start()

    def _on_sound_pause(self, tab_index: int, sound_index: int):
        tab_index, sound_index = self._resolve_sound_indices(tab_index, sound_index)
        with self._playing_lock:
            for ch_id, (ti, si) in list(self._playing_channels.items()):
                if ti == tab_index and si == sound_index:
                    self.engine.toggle_pause(ch_id)
                    return

    def _on_sound_stop(self, tab_index: int, sound_index: int):
        tab_index, sound_index = self._resolve_sound_indices(tab_index, sound_index)
        with self._playing_lock:
            to_remove = [
                ch_id for ch_id, (ti, si) in self._playing_channels.items()
                if ti == tab_index and si == sound_index
            ]
            for ch_id in to_remove:
                self.engine.stop_sound(ch_id)
                self._playing_channels.pop(ch_id, None)

        self._update_sound_widget_playing(tab_index, sound_index, False)

    def _on_cycle_sound_mode(self, tab_index: int, sound_index: int):
        """Циклическое переключение режима звука (both -> speaker -> mic)."""
        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return
        order = ["both", "speaker", "mic"]
        cur = sounds[sound_index].play_mode
        next_mode = order[(order.index(cur) + 1) % len(order)] if cur in order else "both"
        self.library.update_sound(tab_index, sound_index, play_mode=next_mode)
        self._update_single_widget_info(tab_index, sound_index)

        names = {"both": "Динамик + Микрофон", "speaker": "Только динамик", "mic": "Только микрофон"}
        self._set_footer_status(f"Режим «{sounds[sound_index].display_name}»: {names[next_mode]}")

    def _step_sound_volume(self, tab_index: int, sound_index: int, delta: int):
        """Изменить громкость звука на шаг (колёсико мыши)."""
        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return
        new_vol = max(0, min(100, sounds[sound_index].volume + delta))
        if new_vol != sounds[sound_index].volume:
            self.library.update_sound(tab_index, sound_index, volume=new_vol)
            self._update_single_widget_info(tab_index, sound_index)
            self._set_footer_status(f"Громкость «{sounds[sound_index].display_name}»: {new_vol}%")

    def _on_search_cycle_mode(self, search_row: int):
        if 0 <= search_row < len(self._search_results):
            ti, si, _ = self._search_results[search_row]
            self._on_cycle_sound_mode(ti, si)

    def _on_search_edit_volume(self, search_row: int):
        if 0 <= search_row < len(self._search_results):
            ti, si, _ = self._search_results[search_row]
            self._edit_sound_volume(ti, si)

    def _on_search_step_volume(self, search_row: int, delta: int):
        if 0 <= search_row < len(self._search_results):
            ti, si, _ = self._search_results[search_row]
            self._step_sound_volume(ti, si, delta)

    def _update_single_widget_info(self, tab_index: int, sound_index: int):
        """Обновить отображение конкретного виджета без перезагрузки списка."""
        if self._is_searching:
            current = self.tab_widget.currentIndex()
            sound_list = self.sound_lists.get(current)
            if sound_list:
                for row, (ti, si, _) in enumerate(self._search_results):
                    if ti == tab_index and si == sound_index and row < sound_list.count():
                        w = sound_list.itemWidget(sound_list.item(row))
                        if isinstance(w, SoundItemWidget):
                            w.update_info()
            return

        sound_list = self.sound_lists.get(tab_index)
        if sound_list and 0 <= sound_index < sound_list.count():
            w = sound_list.itemWidget(sound_list.item(sound_index))
            if isinstance(w, SoundItemWidget):
                w.update_info()

    def _on_sound_context_menu(self, tab_index: int, sound_index: int, pos):
        """Контекстное меню звука."""
        pal = get_palette(self.config.get("theme", "dark"))
        menu = QMenu(self)

        if sound_index < 0:
            add_action = menu.addAction(make_icon("plus", pal["accent"], 14), "Добавить звуки...")
            add_action.triggered.connect(self._on_add_sound)
            menu.exec_(pos)
            return

        real_tab, real_sound = self._resolve_sound_indices(tab_index, sound_index)
        sounds = self.library.get_sounds(real_tab)
        if not (0 <= real_sound < len(sounds)):
            return

        if len(self._selected_sounds) > 1:
            self._show_multi_selection_menu(menu, pos)
            return

        # ── Режимы воспроизведения ──
        play_both = menu.addAction(make_icon("both", pal["accent"], 14), "Играть: Динамик + Микрофон")
        play_both.triggered.connect(lambda: self._on_sound_play(real_tab, real_sound, "both"))

        play_speaker = menu.addAction(make_icon("speaker", pal["text"], 14), "Играть: Только динамик")
        play_speaker.triggered.connect(lambda: self._on_sound_play(real_tab, real_sound, "speaker"))

        play_mic = menu.addAction(make_icon("mic", pal["text"], 14), "Играть: Только микрофон")
        play_mic.triggered.connect(lambda: self._on_sound_play(real_tab, real_sound, "mic"))

        menu.addSeparator()

        # ── Настройки звука ──
        set_name = menu.addAction(make_icon("edit", pal["text"], 14), "Кастомное название")
        set_name.triggered.connect(lambda: self._edit_sound_name(real_tab, real_sound))

        set_volume = menu.addAction(make_icon("speaker", pal["text"], 14), "Громкость")
        set_volume.triggered.connect(lambda: self._edit_sound_volume(real_tab, real_sound))

        set_mode = menu.addAction(make_icon("settings", pal["text"], 14), "Режим по умолчанию")
        set_mode.triggered.connect(lambda: self._edit_sound_mode(real_tab, real_sound))

        set_keybind = menu.addAction(make_icon("keyboard", pal["yellow"], 14), "Горячая клавиша")
        set_keybind.triggered.connect(lambda: self._edit_sound_keybind(real_tab, real_sound))

        if self.library.get_tab_count() > 1:
            menu.addSeparator()
            move_menu = menu.addMenu(make_icon("folder", pal["text"], 14), "Переместить в...")
            for i in range(self.library.get_tab_count()):
                if i != real_tab:
                    tab_name = self.library.get_tab_name(i)
                    move_action = move_menu.addAction(tab_name)
                    move_action.triggered.connect(
                        lambda checked, from_t=real_tab, si=real_sound, to_t=i:
                        self._move_sound_to_tab(from_t, si, to_t)
                    )

        menu.addSeparator()

        delete_action = menu.addAction(make_icon("trash", pal["red"], 14), "Удалить")
        delete_action.triggered.connect(lambda: self._delete_sound(real_tab, real_sound))

        menu.exec_(pos)

    def _show_multi_selection_menu(self, menu: QMenu, pos):
        pal = get_palette(self.config.get("theme", "dark"))
        selected_count = len(self._selected_sounds)

        info_action = menu.addAction(f"Выбрано: {selected_count} звук(ов)")
        info_action.setEnabled(False)

        menu.addSeparator()

        if self.library.get_tab_count() > 1:
            tabs = set(tab_idx for tab_idx, _ in self._selected_sounds)
            if len(tabs) == 1:
                current_tab = list(tabs)[0]
                move_menu = menu.addMenu(make_icon("folder", pal["text"], 14), "Переместить в...")
                for i in range(self.library.get_tab_count()):
                    if i != current_tab:
                        tab_name = self.library.get_tab_name(i)
                        move_action = move_menu.addAction(tab_name)
                        move_action.triggered.connect(
                            lambda checked, to_t=i: self._move_selected_to_tab(to_t)
                        )

        delete_action = menu.addAction(make_icon("trash", pal["red"], 14), "Удалить выбранные")
        delete_action.triggered.connect(self._delete_selected_sounds)

        menu.exec_(pos)

    def _delete_selected_sounds(self):
        if not self._selected_sounds:
            return

        count = len(self._selected_sounds)
        reply = QMessageBox.question(
            self, "Удаление звуков",
            f"Удалить {count} выбранных звук(ов)?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            sorted_sounds = sorted(self._selected_sounds, key=lambda x: (x[0], x[1]), reverse=True)
            for tab_idx, sound_idx in sorted_sounds:
                self.library.remove_sound(tab_idx, sound_idx)

            affected_tabs = set(tab_idx for tab_idx, _ in sorted_sounds)
            for tab_idx in affected_tabs:
                self._refresh_sound_list(tab_idx)

            self._selected_sounds.clear()
            if self._is_searching and self._search_query:
                self._on_search_changed(self._search_query)
            self._set_footer_status(f"Удалено звуков: {count}")

    def _move_selected_to_tab(self, to_tab: int):
        if not self._selected_sounds:
            return

        tabs = set(tab_idx for tab_idx, _ in self._selected_sounds)
        if len(tabs) != 1:
            return

        from_tab = list(tabs)[0]
        sorted_sounds = sorted(self._selected_sounds, key=lambda x: x[1], reverse=True)

        for _, sound_idx in sorted_sounds:
            self.library.move_sound_to_tab(from_tab, sound_idx, to_tab)

        self._refresh_sound_list(from_tab)
        self._refresh_sound_list(to_tab)

        self._selected_sounds.clear()
        self._set_footer_status(f"Перемещено звуков: {len(sorted_sounds)}")

    # ═══ Редактирование звуков ════════════════════════════════════

    def _edit_sound_name(self, tab_index: int, sound_index: int):
        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return
        sound = sounds[sound_index]
        new_name = SoundEditDialog.edit_custom_name(self, sound.custom_name)
        if new_name != sound.custom_name:
            self.library.update_sound(tab_index, sound_index, custom_name=new_name)
            self._update_single_widget_info(tab_index, sound_index)

    def _edit_sound_volume(self, tab_index: int, sound_index: int):
        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return
        sound = sounds[sound_index]
        new_vol = SoundEditDialog.edit_volume(self, sound.volume)
        if new_vol != sound.volume:
            self.library.update_sound(tab_index, sound_index, volume=new_vol)
            self._update_single_widget_info(tab_index, sound_index)
            self._set_footer_status(f"Громкость «{sound.display_name}»: {new_vol}%")

    def _edit_sound_mode(self, tab_index: int, sound_index: int):
        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return
        sound = sounds[sound_index]
        mode = SoundEditDialog.choose_play_mode(self, sound.play_mode)
        if mode and mode != sound.play_mode:
            self.library.update_sound(tab_index, sound_index, play_mode=mode)
            self._update_single_widget_info(tab_index, sound_index)

    def _edit_sound_keybind(self, tab_index: int, sound_index: int):
        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return

        sound = sounds[sound_index]
        new_keybind = SoundEditDialog.edit_keybind(self, sound.keybind)

        if new_keybind != sound.keybind:
            if new_keybind:
                conflict = self._check_keybind_conflict(tab_index, sound_index, new_keybind)
                if conflict:
                    tab_name, sound_name = conflict
                    reply = QMessageBox.question(
                        self,
                        "Конфликт горячей клавиши",
                        f"Комбинация «{new_keybind}» уже назначена:\n"
                        f"Вкладка: {tab_name}\n"
                        f"Звук: {sound_name}\n\n"
                        f"Переназначить?",
                        QMessageBox.Yes | QMessageBox.No
                    )
                    if reply == QMessageBox.No:
                        return
                    self._remove_conflicting_keybind(new_keybind)

            self.library.update_sound(tab_index, sound_index, keybind=new_keybind)
            self._update_single_widget_info(tab_index, sound_index)

            if new_keybind:
                self._set_footer_status(f"Назначена клавиша: {new_keybind}")
            else:
                self._set_footer_status("Горячая клавиша удалена")

    def _check_keybind_conflict(self, exclude_tab: int, exclude_sound: int,
                                 keybind: str) -> tuple[str, str] | None:
        for tab_idx in range(self.library.get_tab_count()):
            sounds = self.library.get_sounds(tab_idx)
            for sound_idx, sound in enumerate(sounds):
                if tab_idx == exclude_tab and sound_idx == exclude_sound:
                    continue
                if sound.keybind == keybind:
                    return (self.library.get_tab_name(tab_idx), sound.display_name)
        return None

    def _remove_conflicting_keybind(self, keybind: str):
        for tab_idx in range(self.library.get_tab_count()):
            sounds = self.library.get_sounds(tab_idx)
            for sound_idx, sound in enumerate(sounds):
                if sound.keybind == keybind:
                    self.library.update_sound(tab_idx, sound_idx, keybind="")
                    self._update_single_widget_info(tab_idx, sound_idx)
                    return

    def _move_sound_to_tab(self, from_tab: int, sound_index: int, to_tab: int):
        self.library.move_sound_to_tab(from_tab, sound_index, to_tab)
        self._refresh_sound_list(from_tab)
        self._refresh_sound_list(to_tab)
        if self._is_searching and self._search_query:
            self._on_search_changed(self._search_query)
        self._set_footer_status("Звук перемещён")

    def _delete_sound(self, tab_index: int, sound_index: int):
        sounds = self.library.get_sounds(tab_index)
        if not (0 <= sound_index < len(sounds)):
            return

        sound = sounds[sound_index]
        reply = QMessageBox.question(
            self, "Удаление звука",
            f"Удалить «{sound.display_name}» из списка?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.library.remove_sound(tab_index, sound_index)
            self._refresh_sound_list(tab_index)
            if self._is_searching and self._search_query:
                self._on_search_changed(self._search_query)

    # ═══ Поиск ═══════════════════════════════════════════════════

    def _on_search_changed(self, query: str):
        query = query.strip()
        self._search_query = query

        if not query:
            self._is_searching = False
            self._search_results = []
            for tab_idx in list(self.sound_lists.keys()):
                self._refresh_sound_list(tab_idx)
            self._update_tab_count_label()
            return

        self._is_searching = True
        self._search_results = self.library.search_sounds(query)

        current = self.tab_widget.currentIndex()
        if current >= 0:
            self._populate_search_results(current)
        self._update_tab_count_label()

    def _populate_search_results(self, target_tab_index: int):
        """Отрисовать результаты поиска в заданном списке вкладки."""
        sound_list = self.sound_lists.get(target_tab_index)
        if sound_list is None:
            return

        sound_list.setDragEnabled(False)
        sound_list.set_empty_message(
            "Ничего не найдено",
            f"По запросу «{self._search_query}» звуки не найдены"
        )
        sound_list.clear()

        if not self._search_results:
            return

        theme = self.config.get("theme", "dark")
        for i, (tab_idx, sound_idx, sound) in enumerate(self._search_results):
            tab_name = self.library.get_tab_name(tab_idx)
            item = QListWidgetItem()
            widget = SoundItemWidget(sound, i, theme=theme)
            widget.set_tab_badge(tab_name)
            self._bind_widget_signals(widget, target_tab_index, is_search=True)
            item.setSizeHint(QSize(0, 62))
            sound_list.addItem(item)
            sound_list.setItemWidget(item, widget)

    # ═══ Управление воспроизведением ═════════════════════════════

    def _on_master_volume_changed(self, value: int):
        self.engine.set_master_volume(value)

    def _on_stop_all(self):
        self.engine.stop_all_sounds()
        with self._playing_lock:
            self._playing_channels.clear()
        self._reset_all_playing_indicators()
        self._set_footer_status("Все звуки остановлены")

    def _on_loop_toggled(self, enabled: bool):
        self.config.set("loop_enabled", enabled)

    def _on_sound_started(self, tab_index: int, sound_index: int, channel_id: int):
        """Звук реально начал играть (сигнал из потока воспроизведения)."""
        self._update_sound_widget_playing(tab_index, sound_index, True)

    def _on_sound_finished(self, channel_id: int):
        with self._playing_lock:
            location = self._playing_channels.pop(channel_id, None)

        if location:
            tab_idx, sound_idx = location
            self._update_sound_widget_playing(tab_idx, sound_idx, False)

    def _update_sound_widget_playing(self, tab_index: int, sound_index: int, playing: bool):
        if self._is_searching:
            current = self.tab_widget.currentIndex()
            sound_list = self.sound_lists.get(current)
            if sound_list:
                for i, (t_idx, s_idx, _) in enumerate(self._search_results):
                    if t_idx == tab_index and s_idx == sound_index and 0 <= i < sound_list.count():
                        widget = sound_list.itemWidget(sound_list.item(i))
                        if isinstance(widget, SoundItemWidget):
                            widget.set_playing(playing)
            return

        sound_list = self.sound_lists.get(tab_index)
        if sound_list and 0 <= sound_index < sound_list.count():
            widget = sound_list.itemWidget(sound_list.item(sound_index))
            if isinstance(widget, SoundItemWidget):
                widget.set_playing(playing)

    def _reset_all_playing_indicators(self):
        for sound_list in self.sound_lists.values():
            for i in range(sound_list.count()):
                widget = sound_list.itemWidget(sound_list.item(i))
                if isinstance(widget, SoundItemWidget):
                    widget.set_playing(False)

    def _update_playing_count(self):
        """
        Обновить счётчик играющих звуков и прогресс-бары карточек.
        Работает только с ВИДИМОЙ (текущей) вкладкой: раньше каждые 100 мс
        перебирались все виджеты всех вкладок, что давало заметные лаги.
        """
        count = self.engine.playing_count
        if count > 0:
            text = f"Играет: {count}"
            if self.playing_count_label.text() != text:
                self.playing_count_label.setText(text)
            if not self.playing_count_label.isVisible():
                self.playing_count_label.show()
        else:
            if self.playing_count_label.isVisible() or self.playing_count_label.text():
                self.playing_count_label.setText("")
                self.playing_count_label.hide()

        active_playbacks = self.engine.get_active_playbacks()

        active_sound_map = {}
        with self._playing_lock:
            for ch_id, pinfo in active_playbacks.items():
                loc = self._playing_channels.get(ch_id)
                if loc is not None:
                    active_sound_map[loc] = pinfo

        current_index = self.tab_widget.currentIndex()
        sound_list = self.sound_lists.get(current_index)
        if sound_list is None:
            return

        for row in range(sound_list.count()):
            widget = sound_list.itemWidget(sound_list.item(row))
            if not isinstance(widget, SoundItemWidget):
                continue

            if self._is_searching and self._search_results and row < len(self._search_results):
                real_t, real_s, _ = self._search_results[row]
                key = (real_t, real_s)
            else:
                key = (current_index, widget.index)

            pinfo = active_sound_map.get(key)
            if pinfo is not None:
                widget.set_playback_progress(
                    pinfo["elapsed"],
                    pinfo["duration"],
                    pinfo["is_paused"]
                )
            elif widget._is_playing:
                widget.set_stopped()

    # ═══ Callbacks из потоков ════════════════════════════════════

    def _on_duration_loaded(self, sound, duration=None):
        """
        Длительность звука посчитана в фоне — обновить все его карточки
        (в текущей вкладке, в других вкладках и в результатах поиска).
        """
        if sound is None:
            return
        if duration is None:
            duration = sound.duration
        for sound_list in self.sound_lists.values():
            for row in range(sound_list.count()):
                widget = sound_list.itemWidget(sound_list.item(row))
                if isinstance(widget, SoundItemWidget) and widget.sound_info is sound:
                    widget.update_duration(duration)

    def _on_engine_status_update(self, text: str):
        self.top_bar.set_status(text)
        self._update_mic_sidebar_status()

    def _update_audio_meters(self):
        """Обновить индикаторы уровня микрофона и звуков в сайдбаре."""
        mic_lvl, snd_lvl = self.engine.get_audio_levels()
        self.meter_sidebar.set_levels(mic_lvl, snd_lvl)

    def _update_mic_sidebar_status(self):
        """Обновить подпись источника микрофона в сайдбаре."""
        source_mic = self.config.get("source_mic", "")
        pass_through = self.config.get("pass_through_mic", True)
        if not self.engine.is_mic_monitored():
            self.meter_sidebar.set_mic_status("Микро: не подключён")
        elif source_mic:
            if pass_through:
                self.meter_sidebar.set_mic_status("Микро: активен (прокинут)")
            else:
                self.meter_sidebar.set_mic_status("Микро: без прокидывания")
        else:
            self.meter_sidebar.set_mic_status("Микро: системный")

    # ═══ Настройки ══════════════════════════════════════════════

    def _open_settings(self):
        dialog = SettingsWindow(self.config, self)
        dialog.settings_applied.connect(self._on_settings_applied)
        dialog.theme_changed.connect(self._on_theme_changed)
        dialog.exec_()

    def _on_settings_applied(self):
        self.top_bar.set_volume(self.config.get("master_volume", 75))
        new_sink = self.config.get("speaker_sink", "")
        self.top_bar.set_status("Перезапуск...")

        def _restart():
            self.engine.stop()
            time.sleep(0.5)
            if new_sink:
                self.engine.set_speaker_sink(new_sink)
            success = self.engine.start()
            if success:
                self.signals.engine_status.emit("Активен")
                self.signals.footer_status.emit("Настройки аудио применены")
            else:
                self.signals.engine_status.emit("Ошибка запуска")
                self.signals.footer_status.emit("Не удалось перезапустить аудио-движок")

        threading.Thread(target=_restart, daemon=True).start()

    def _on_theme_changed(self, theme: str):
        self._apply_theme()

    # ═══ Закрытие ═══════════════════════════════════════════════

    def closeEvent(self, event):
        self.config.update_settings({
            "window_width": self.width(),
            "window_height": self.height()
        })

        self.library.stop_keybinds()
        self.playing_timer.stop()
        self.meter_timer.stop()
        try:
            self.engine.stop()
        except Exception:
            pass

        event.accept()
