# PHOENIX Converter - Professional Multimedia Conversion

Desktop application (PySide6) for video and audio conversion on top of FFmpeg. Built for CCTV/DVR
recordings: `.dav` files are converted to MP4 **without re-encoding the video** whenever possible,
which takes seconds instead of minutes.

## Features

- **DAV to MP4 by remux**: H.264 video is copied as-is (bit-identical picture, seconds instead of
  minutes); DVR audio (G.711) is converted to AAC; the result is checked and the app falls back to
  a full re-encode if the remux looks wrong. **H.265/HEVC recordings are re-encoded to H.264** so
  the MP4 plays on Windows without the paid HEVC codec — that is slower, but the file opens
  anywhere. Other formats are converted with FFmpeg.
- Conversion queue with up to 2 simultaneous conversions, retry logic, pause/resume and cancel
- GPU acceleration (NVIDIA NVENC, Intel QSV, AMD AMF): the encoder is chosen by test-encoding it,
  and the app falls back to the CPU if it fails
- Quality presets: Medium, High, Low, CCTV (for `.dav`) and Custom
- Conversion history and statistics (SQLite)
- Dark theme interface
- 100% local: the app makes no network calls and has no telemetry

## System Requirements

| | To use the app (built `.exe`) | To run from source / build it |
|---|---|---|
| OS | Windows 10+ (Linux and macOS: from source, less tested) | same |
| Python | not needed | **3.12 or newer** |
| FFmpeg | **included** in the build | included by the build script, or install it yourself |
| RAM / disk | 4 GB RAM, 2 GB free disk on the output drive | same |

## Quick Start (Windows)

### Option A - use a built version

1. Copy the `PHOENIX_Converter` folder anywhere (Python and FFmpeg are not needed).
2. Run `PHOENIX_Converter.exe`.
3. To check that everything works on that PC, run `PHOENIX_Converter.exe --selftest`
   (see [Self-test](#self-test)).

### Option B - build it yourself (recommended)

1. **Install Python 3.12** from https://www.python.org/downloads/windows/
   and **tick "Add python.exe to PATH"** in the first screen of the installer.
2. **Close and reopen PowerShell**, then check:
   ```powershell
   py --version
   ```
   It must print `Python 3.12.x` (or newer).
3. In the project folder, run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
   ```
   or double-click `scripts\build_windows.bat`. The script creates a virtual environment, installs
   the dependencies, downloads FFmpeg, runs the tests, builds `dist\PHOENIX_Converter\` and runs the
   self-test. To also test a real DAV file, add `-SampleDav C:\path\file.dav`.

### Option C - run from source

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

FFmpeg is needed on your `PATH` (or in `vendor\ffmpeg\`) when running from source:
download a build from https://www.gyan.dev/ffmpeg/builds/ , or run `winget install Gyan.FFmpeg`.
Use `py -m pip` instead of `pip`: it works even when `pip` is not on the `PATH`.

## Quick Start (Linux / macOS)

```bash
# FFmpeg: sudo apt install ffmpeg   |   brew install ffmpeg
git clone https://github.com/KaikyBrener/phoenix-converter.git
cd phoenix-converter
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Building the executable

The Windows script above does everything. Manually, on any system:

```bash
python -m pip install -r requirements-dev.txt
mkdir -p vendor/ffmpeg && cp "$(which ffmpeg)" "$(which ffprobe)" vendor/ffmpeg/   # Windows: copy ffmpeg.exe and ffprobe.exe
python -m PyInstaller pyinstaller.spec --noconfirm --clean
```

Output: `dist/PHOENIX_Converter/` (one-folder build, FFmpeg inside). See [BUILD.md](BUILD.md) and
[docs/build.md](docs/build.md) for details and a manual test checklist.

> FFmpeg builds with x264 are GPL: keep the FFmpeg `LICENSE` next to the binaries when you
> distribute the build (the build script copies it).

## Self-test

```powershell
dist\PHOENIX_Converter\PHOENIX_Converter.exe --selftest [file.dav]
```

Without opening the window, it checks the folders, the bundled FFmpeg, the GPU encoders (really
test-encoding each one), the database and real conversions (including a `.dav` with G.711 audio
and an accented file name). With a file argument, it converts your file and shows the mode
(remux or re-encode) and the time. The report is saved to `selftest.txt` in the data folder and the
exit code is 0 only if everything passed.

## Where the app stores its data

| How it runs | Database, logs and temporary files |
|---|---|
| Built `.exe` on Windows | `%LOCALAPPDATA%\PHOENIX Converter\` (`phoenix.db`, `logs\`, `temp\`, `selftest.txt`) |
| Built, Linux / macOS | `~/.local/share/phoenix-converter/` / `~/Library/Application Support/PHOENIX Converter/` |
| From source | the project folder |

Nothing is written inside the installation folder, so it can live in a read-only location such as
`C:\Program Files`.

## Usage

### Convert files

1. Click "🎬 Converter" in the sidebar.
2. Select one or more input files (or drag and drop them).
3. Choose the output folder and format (default: MP4).
4. Pick a quality card (use "CFTV/Vigilância" for `.dav`).
5. Click "Iniciar Conversão". Each queue item can be paused ("⏸ Pausar" / "▶ Retomar") or cancelled.

### History

"📊 Histórico" shows the statistics and the real result of each conversion (completed, failed or
cancelled).

### Settings

"⚙️ Configurações" edits the user settings stored in the database. What each one does today:

- *Habilitar Aceleração GPU*: applied to the conversions added to the queue after saving. When it is
  on, the app tries a GPU encoder first and falls back to the CPU.
- All the others are greyed out, marked "ainda não disponível":
  - *Máximo de Conversões Simultâneas*: the queue always runs 2 conversions.
  - *Limpeza Automática de Temporários*: temporary files older than 1 day are always cleaned at
    startup.
  - *Preservar Metadados*: FFmpeg's default metadata handling is used.
  - *Tema* and *Idioma*: the app has one dark theme, in Portuguese.
  - *Verificar Atualizações*: the app never checks for updates (it makes no network calls); new
    versions are published on the GitHub Releases page.
  - *Nível de Log*: fixed at INFO in `app/utils/constants.py`.

## Configuration

There is no external configuration file. Fixed values live in `app/utils/constants.py`:

- Simultaneous conversions: 2 (`MAX_CONCURRENT_CONVERSIONS`)
- Minimum free disk space on the output drive: 2 GB (`MIN_DISK_SPACE_GB`)
- Temporary files retention: 1 day (`TEMP_FILE_RETENTION_DAYS`)
- Logs: rotation 500 MB, retention 7 days, in `logs/phoenix.log` (see the data folder above)
- FFmpeg with no output for 300 s (time paused does not count) is stopped (`FFMPEG_STALL_TIMEOUT`)

## Architecture

Layered: UI (PySide6) → controllers → services → repositories → SQLite.

The active conversion path is:
`MainWindow` → `ConversionController` → `ConversionStateManager` (in-memory queue, single source
of truth) → `QueueWorker` (scheduler) → `ConversionWorker` → `ConversionService` → `FFmpegService`.
The controller also keeps the history in SQLite in sync with the task lifecycle.

Main pieces:

- **Services**: `ConversionService`, `FFmpegService` (remux, encode, pause/resume, cancel),
  `GPUService` (encoder selection), `ConversionStateManager`, `LoggingService`, `NotificationService`
- **Controllers**: `ConversionController`, `DashboardController`, `SettingsController`
- **Workers**: `QueueWorker`, `ConversionWorker`
- **UI**: `MainWindow`, `HomePage`, `ConversionPage`, `DashboardPage` (history), `SettingsPage`

`QueueService`, `QueueController`, `QueueRepository` and `ProgressWorker` exist in the code but are
not used by the UI. Full documentation: [docs/](docs/) (start at [CLAUDE.md](CLAUDE.md) for the
index).

## Database

SQLite (`phoenix.db`), managed automatically:

- `conversions`: conversion history, updated as each conversion starts, completes, fails or is cancelled
- `settings`: user settings
- `presets`: conversion presets
- `queue`, `favorites`: created but not used (the active queue lives in memory)

## Development

```powershell
py -m pip install -r requirements-dev.txt
py -m pytest -q
```

On Linux/CI without a display: `QT_QPA_PLATFORM=offscreen python -m pytest -q`.
Tests that need FFmpeg are skipped if it is missing. `tests/test_real_dav.py` needs a real DVR file at
`tests/data/camera_real.dav` (not versioned) or in the `PHOENIX_TEST_DAV` environment variable.
Coverage and what is still untested: [docs/testes.md](docs/testes.md).

Project layout:

```
app/
├── controllers/   # orchestration between UI and services
├── models/        # data structures
├── services/      # conversion, FFmpeg, GPU, state manager, logging
├── repositories/  # SQLite access
├── workers/       # background threads
├── utils/         # constants, paths, validators, system helpers
├── database/      # connection and migrations
└── ui/            # pages, components, themes
scripts/           # build_windows.ps1 / .bat
tests/             # pytest suite
docs/              # detailed documentation
```

## Troubleshooting

### `pip` / `python` / `pyinstaller` "is not recognized" (Windows)

Python is not installed or not on the `PATH`. Install Python 3.12 from python.org with
**"Add python.exe to PATH"** ticked, open a **new** PowerShell and use:

```powershell
py --version
py -m pip install -r requirements.txt
```

If `python` opens the Microsoft Store, disable *Settings → Apps → Advanced app settings → App
execution aliases → python.exe*, or just use `py`. Run PyInstaller with `py -m PyInstaller
pyinstaller.spec` (running `.\pyinstaller.spec` only opens the file).

### FFmpeg not found

The built app includes FFmpeg. From source, check:

```powershell
ffmpeg -version
```

and install it (`winget install Gyan.FFmpeg`) or put `ffmpeg.exe` and `ffprobe.exe` in `vendor\ffmpeg\`.

### Conversion is slow

`.dav` files recorded in H.264 convert in seconds (remux). Files recorded in **H.265/HEVC are
re-encoded** to H.264 so they play on Windows, which takes real time. Run the self-test with the
file to see which path it took; `ffprobe seu.dav` also shows the codec. Re-encoding is CPU-bound
unless a GPU encoder works.

### GPU not used

Run `--selftest`: it lists which hardware encoders work. Update the graphics driver if none does.
The log (`logs\phoenix.log`) says `Encoder de GPU em uso` when a GPU encoder is selected.

### Reset the database

Close the app and delete `phoenix.db` from the data folder (see [Where the app stores its
data](#where-the-app-stores-its-data)); it is recreated on the next start.

## License

MIT License - see [LICENSE](LICENSE).

## Author

Phoenix Development Team
