<div align="center">

![botyaraPAD](assets/banner-en.svg)

**🇬🇧 English** &nbsp;|&nbsp; [🇷🇺 Русский](README.ru.md)

</div>

# 🎧 botyaraPAD

> **A Soundpad alternative for Linux — built for PipeWire, made for gamers, streamers, and memers.**

Play sounds directly into your microphone so everyone in Discord, OBS, or your game can hear them. Your voice and the sound effects mix into one virtual mic — no one hears a difference.

**⚠️ Linux-only. Requires PipeWire (with pipewire-pulse) or PulseAudio.**

---

## ✨ Features

### 🎤 Virtual Microphone (PipeWire-native)
- Creates a real **virtual mic + sink** via `pactl` (pipewire-pulse / PulseAudio compatible)
- Auto-appears in Discord, OBS, Zoom, Teams, browsers, and any app with a device list
- Properly cleaned up on exit — no orphaned modules left behind
- Aggressive deduplication: if a stale `botyaraPAD_sink` is found on startup, it's unloaded first
- Watchdog thread keeps the virtual nodes alive — if PipeWire drops them, they're recreated automatically

### 🔊 Three Play Modes per Sound
- 🎧 **Mic only** — only your voice channel hears it (you don't)
- 🔊 **Speaker only** — only you hear it
- 🔊🎤 **Both** — you and your listeners hear it simultaneously

Set a default mode globally or override it per sound.

### 🎛️ Real Microphone Passthrough
- Your real mic is piped into the virtual sink via `parec` + `pacat`
- **Isolated routing** — the loopback goes *only* to the virtual sink, so your own voice never plays back in your headphones (huge QoL, no echo hell)
- **Real-time mic level monitoring** — live VU-meter in the sidebar tracks your mic input via `parec` alongside sound playback levels

### 🎼 17+ Supported Audio Formats
MP3, WAV, OGG, FLAC, M4A, AAC, WMA, OPUS, AIFF, AIF, MP2, AC3, AMR, APE, WEBM, MKA, SPX — all auto-converted to WAV on the fly via `ffmpeg`, cached for instant replay.

### ⌨️ Global Hotkeys
- Bind any sound to any key combo (`Ctrl+Shift+A`, `F1`, `Super+M` — anything)
- Works on **Wayland and X11** (uses `pynput`)
- Conflict detection: warns you if the combo is already taken, offers to replace
- Keybind labels shown right in the sound row

### 📑 Tabs & Organization
- Unlimited tabs with custom names
- Rename via double-click, delete via right-click, reorder tabs by dragging
- **Scroll-wheel tab switching** — scroll over the tab bar to switch tabs; overflow navigation buttons (`‹` / `›`) appear automatically when many tabs are open
- Drag sounds between tabs or reorder sounds within a tab
- Multi-select (`Ctrl+A`, `Ctrl+Click`, `Shift+Click`) for bulk delete/move
- **Search** across all tabs — instant filter by name or filename

### 🎚️ Per-Sound & Master Volume
- Master volume slider (top bar)
- Per-sound volume dialog with quick presets (`25%`, `50%`, `75%`, `100%`)
- **Scroll-wheel on a sound's volume button** to nudge its volume ±5%
- **Live Audio Level Sidebar** — real-time LED VU-meters showing both your microphone input level (`parec`) and sound playback level (`SoundPlayer` RMS envelope)

### 🎨 UI Features
- **16 built-in themes** (dark and light) with color swatches and live preview in Settings:
  - Catppuccin Mocha, Catppuccin Frappé, Catppuccin Latte
  - Gruvbox Dark, Gruvbox Light
  - Ayu Dark, Ayu Mirage, Ayu Light
  - Dracula, Nord, Tokyo Night, One Dark Pro, Rosé Pine, Solarized Dark, Solarized Light, AMOLED Black
- **12 bundled offline fonts** (`assets/fonts/`, 39 static `.ttf` files — no system font dependency) selectable with live preview in Settings:
  - `Golos Text` (default), `IBM Plex Sans`, `Fira Sans`, `Ubuntu`, `Roboto`, `Source Sans 3`, `Montserrat`, `PT Sans`, `Play`, `Philosopher`, `JetBrains Mono`, `IBM Plex Mono`
- Crisp HiDPI vector icons rendered via `QPainter` (adapts automatically to any theme)
- Playback progress bar per sound, with elapsed / total time
- Pause / resume individual sounds (`SIGSTOP` / `SIGCONT` on ffmpeg+pacat, `Channel.pause/unpause` on pygame)
- Stop-all button to kill every playing sound instantly
- Loop mode toggle for launched sounds
- Native `.desktop` file auto-installed on first run (Wayland icon integration)
- `Ctrl+F` to focus search

### 🖱️ Drag & Drop
- Drop audio files **or whole folders** onto the list — folders are scanned recursively
- Only supported formats are accepted (others silently ignored)

### 🔄 Robust Playback Engine
- Multi-channel mixer via `pygame.mixer` (up to 32 simultaneous sounds)
- Auto-recovery: if SDL context dies (rare but real), the mixer is reinitialized transparently
- All external processes (`ffmpeg`, `pacat`, `parec`) are force-killed with `SIGKILL` on stop — no delay, no zombies

### 🧠 Persistence
- `settings.json` — all global preferences
- `tabs.json` — your tabs, sounds, hotkeys, and per-sound settings
- Window size remembered between launches
- Duration of every sound cached — instant load on next start

### 🛡️ Zero Cloud, Zero Telemetry
- Everything runs locally
- No network calls, no accounts, no analytics
- Your sounds stay on your machine

---

## 🚀 Quick Start

### Prerequisites

You need these system packages:

```bash
# Arch / CachyOS
sudo pacman -S pipewire pipewire-pulse ffmpeg python-pyqt5

# Debian / Ubuntu
sudo apt install pipewire pipewire-pulse ffmpeg python3-pyqt5

# Fedora
sudo dnf install pipewire pipewire-pulseaudio ffmpeg python3-qt5
```

You also need `pactl`, `parec`, and `pacat` — they ship with `pipewire-pulse` / `pulseaudio-utils`.

### Install

```bash
git clone https://github.com/dimasbotyara/botyaraPAD.git
cd botyaraPAD

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### Run

```bash
python main.py
```

Settings and tabs are stored in the user's OS configuration directory: `~/.config/botyaraPAD/` (Linux), `%APPDATA%\\botyaraPAD\\` (Windows), or `~/Library/Application Support/botyaraPAD/` (macOS). Existing `settings.json` and `tabs.json` files in the project root are copied there automatically.

On first run, the app creates:
- A virtual microphone named **botyaraPAD**
- A `.desktop` entry in `~/.local/share/applications/`

Then in Discord / OBS / your game:
1. Open audio settings
2. Set **input device** to **botyaraPAD**
3. Done — play sounds in the app, everyone hears them 🎉

---

## 🎮 How to Use

1. **Add sounds** — drag & drop files or folders onto the list, or click **➕ Добавить**
2. **Set up your real mic** — in Settings, pick your physical microphone and enable passthrough
3. **Bind hotkeys** — right-click a sound → ⌨️ Горячая клавиша → press your combo
4. **Play** — click a row, press Enter, double-click, or hit your hotkey
5. **Pick play mode** — 🔊🎤 both / 🔊 speaker only / 🎤 mic only

---

## ⚙️ Settings Overview

### 🎤 Virtual Microphone
| Setting | Description |
|---|---|
| **Device name** | Name of the virtual device (default: `botyaraPAD`) |
| **Real microphone** | Physical mic to pipe into the virtual one |
| **Pass through real mic** | Enable/disable voice passthrough |

### 🔊 Output
| Setting | Description |
|---|---|
| **Speaker sink** | Where the "speaker" side of playback goes (default: system default) |

### 🔊 Playback
| Setting | Description |
|---|---|
| **Default mode** | Both / Speaker / Mic |
| **Allow overlap** | Multiple sounds at once (or stop previous on new) |

### 🎨 Interface
| Setting | Description |
|---|---|
| **Theme** | 16 dark & light color themes (Catppuccin, Gruvbox, Ayu, Dracula, Nord, Tokyo Night, One Dark, Rosé Pine, Solarized, AMOLED) with live preview |
| **Font** | 12 bundled offline fonts (`Golos Text`, `IBM Plex Sans`, `Fira Sans`, `Ubuntu`, `Roboto`, `Source Sans 3`, `Montserrat`, `PT Sans`, `Play`, `Philosopher`, `JetBrains Mono`, `IBM Plex Mono`) with live preview |

---

## 🏗️ Architecture

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Your mic    │────▶│  MicPassthrough  │────▶│  Virtual Sink   │
│  (parec)     │     │  (parec → pacat) │     │  botyaraPAD_sink│
└──────────────┘     └──────────────────┘     └────────┬────────┘
                                                       │
┌──────────────┐     ┌──────────────────┐              │
│  Sound file  │────▶│  ffmpeg → pacat  │──────────────┤
└──────────────┘     └──────────────────┘              │
                                                       ▼
                        ┌──────────────────────────────────────┐
                        │  Virtual Mic "botyaraPAD"            │
                        │  (module-remap-source)               │
                        └──────────────────┬───────────────────┘
                                           │
                                           ▼
                        ┌──────────────────────────────────────┐
                        │  Discord / OBS / Game / Browser      │
                        └──────────────────────────────────────┘
```

**Key insight:** the mic passthrough routes *strictly to the virtual sink*, never to your speakers. That's what makes it listenable in Discord but silent in your own headphones.

---

## 📁 Project Structure

```
botyaraPAD/
├── main.py              # 🎯 Entry point, desktop integration, signal handling
├── audio_engine.py      # 🔊 PipeWire virtual mic, passthrough, sound player, live audio meters
├── sound_manager.py     # 📚 Sound library, ffmpeg conversion, keybind manager
├── config_manager.py    # 💾 settings.json + tabs.json persistence
├── ui_main.py           # 🖼️ Main window, tabs, audio meter sidebar, playback orchestration
├── ui_settings.py       # ⚙️ Settings dialog with 16-theme & 12-font live preview
├── ui_widgets.py        # 🎨 Custom widgets: sound rows, SoundTabWidget, VU-meter sidebar, dialogs
├── ui_themes.py         # 🎨 16 color palettes, theme swatches & dynamic QSS builder
├── ui_fonts.py          # 🔤 Bundled offline TTF font loader & selector
├── ui_icons.py          # ✏️ HiDPI QPainter vector icon renderer
├── requirements.txt
├── assets/
│   ├── banner-en.svg    # English SVG banner for README.md
│   ├── banner-ru.svg    # Russian SVG banner for README.ru.md
│   └── fonts/           # 12 bundled offline font families (39 .ttf files)
├── settings.json        # (auto-created) Global settings
└── tabs.json            # (auto-created) Tabs + sounds + hotkeys
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **GUI** | PyQt5 |
| **Playback** | pygame.mixer (SDL) + ffmpeg + pacat |
| **Mic routing** | parec + pacat (isolated) |
| **Virtual devices** | pactl (PipeWire-Pulse / PulseAudio) |
| **Audio probing** | ffprobe |
| **Hotkeys** | pynput (Wayland & X11) |
| **Persistence** | JSON |

---

## 🔧 Advanced

### Custom virtual device name
Change it in Settings — the old device is fully cleaned up and a new one is created.

### Playing from a script
Not exposed as a CLI yet — but you can `pynput`-style trigger via the keybind system, or call `AudioEngine.play_sound()` if you fork it.

### Bundled sounds
`botyaraPAD` doesn't ship any sounds. You bring your own (mp3/wav/ogg/flac/…). Drop them in, done.

### Auto-start on login
Create `~/.config/autostart/botyaraPAD.desktop`:
```ini
[Desktop Entry]
Type=Application
Name=botyaraPAD
Exec=/path/to/botyaraPAD/.venv/bin/python /path/to/botyaraPAD/main.py
X-GNOME-Autostart-enabled=true
```

---

## 🐛 Troubleshooting

**Virtual mic doesn't appear in Discord**
- Make sure `pipewire-pulse` is running: `systemctl --user status pipewire-pulse`
- Check `pactl list sources short | grep botyaraPAD` — if it's missing, restart the app
- Discord sometimes needs to be restarted after a new device appears

**No sound in Discord, but I hear it locally**
- Set play mode to **both** or **mic only**
- Check Discord's input device is set to **botyaraPAD**

**My voice echoes back into my headphones**
- Make sure you're not using a `module-loopback` manually — `botyaraPAD` routes audio only to its own sink, no echo

**Mic passthrough stops after a while**
- The watchdog recreates it — check the console for `[AudioEngine Watchdog]` lines
- If it happens constantly, your `parec` is dying; check `dmesg` or your mic's stability

**ffmpeg missing**
- `sudo pacman -S ffmpeg` (or your distro's equivalent)
- `botyaraPAD` needs both `ffmpeg` and `ffprobe`

---

## ⚠️ Disclaimer

`botyaraPAD` is for **legal and ethical use only**. Don't use it to grief, harass, or spam. Also don't use it to play copyrighted audio in public streams without permission. You are responsible for how you use it.

---

## 📜 License

MIT — see [LICENSE](LICENSE) for details.

---

## 👤 Author

**dimasbotyara** — [@dimasbotyara](https://github.com/dimasbotyara)

Made with 🎧, ☕, and a deep hatred for the Linux audio stack… which I then proceeded to master anyway.

---

<div align="center">

**If you used this to blast All Star into a Discord call, drop a ⭐**

</div>
