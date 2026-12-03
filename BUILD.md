# PHOENIX Converter - Build and Distribution Instructions

## Installation

### Prerequisites
- Python 3.12 or higher
- FFmpeg (must be in system PATH)
- FFprobe (included with FFmpeg)

### Windows
1. Download FFmpeg from https://ffmpeg.org/download.html
2. Extract and add bin folder to system PATH
3. Install Python 3.12+
4. Clone the repository
5. Install dependencies: `pip install -r requirements.txt`
6. Run: `python main.py`

### macOS
```bash
brew install ffmpeg
brew install python@3.12
git clone <repository-url>
cd phoenix-converter
pip install -r requirements.txt
python main.py
```

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install ffmpeg python3.12 python3.12-venv
git clone <repository-url>
cd phoenix-converter
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Building Executable

### Windows (recommended)
```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```
Creates the venv, installs dependencies, downloads FFmpeg into `vendor\ffmpeg`, runs the tests,
builds `dist\PHOENIX_Converter\PHOENIX_Converter.exe` (FFmpeg bundled, no installation needed) and
runs `PHOENIX_Converter.exe --selftest`. Details and a manual test checklist: `docs/build.md`.

### Manual / Linux
```bash
mkdir -p vendor/ffmpeg && cp "$(which ffmpeg)" "$(which ffprobe)" vendor/ffmpeg/
pyinstaller pyinstaller.spec --noconfirm --clean
```

Output: `dist/PHOENIX_Converter/PHOENIX_Converter` (one-folder build).

> macOS: the spec does not build a `.app` bundle and macOS is not validated.

> FFmpeg builds with x264 are GPL: when you distribute the bundle, keep the FFmpeg `LICENSE`
> (the build script copies it next to the binaries) and comply with the GPL.

## Project Structure

```
PHOENIX/
├── main.py                 # Entry point
├── phoenix.db             # SQLite database
├── requirements.txt       # Python dependencies
├── pyinstaller.spec       # PyInstaller configuration
├── README.md              # Project documentation
├── BUILD.md              # This file
│
├── app/
│   ├── __init__.py
│   ├── controllers/       # Business logic controllers
│   ├── models/            # Data models
│   ├── services/          # Business services
│   ├── repositories/      # Data access layer
│   ├── workers/           # Background worker threads
│   ├── utils/             # Utility functions
│   ├── database/          # Database management
│   └── ui/                # User interface
│       ├── themes/        # Theme management
│       ├── components/    # Reusable UI components
│       ├── pages/         # Application pages
│       └── main_window.py # Main application window
│
├── logs/                  # Application logs
├── temp/                  # Temporary files
└── docs/                  # Documentation
```

## Configuration

Settings are code constants in `app/utils/constants.py` (FFmpeg, GPU acceleration, concurrency,
minimum free disk space, logging). There is no `config.json`; user options are edited in the
**Configurações** page of the app.

## Database

The application automatically creates and manages:
- `conversions` - Conversion history
- `settings` - User settings
- `queue` - (unused; the active queue is in memory)
- `presets` - Conversion presets
- `favorites` - Favorite conversions

## Performance Tips

1. **GPU Acceleration**: Enable GPU in settings for faster conversions
2. **Concurrent Conversions**: Increase max concurrent conversions based on system resources
3. **Quality Presets**: Use lower quality for faster conversions
4. **Cleanup**: Enable automatic cleanup of temporary files

## Troubleshooting

### FFmpeg not found
- Ensure FFmpeg is installed and in system PATH
- Test with: `ffmpeg -version`

### GPU not detected
- Verify GPU drivers are installed
- Check NVIDIA/Intel/AMD driver versions
- Try restarting the application

### Database errors
- Delete `phoenix.db` to reset database
- Check disk space availability
- Check file permissions on database directory

### Slow conversions
- Check system resources (CPU, memory)
- Reduce resolution or quality preset
- Close other applications
- Enable GPU acceleration

## Development

### Code Style
- Follow PEP8
- Use type hints
- Write comprehensive docstrings

### Testing
```bash
QT_QPA_PLATFORM=offscreen pytest tests/        # offscreen: no display needed (Linux/CI)
QT_QPA_PLATFORM=offscreen pytest --cov=app tests/   # coverage (see docs/testes.md for what is covered)
```

### Linting
```bash
flake8 app/
mypy app/
pylint app/
```

### Formatting
```bash
black app/ main.py
```

## Distribution

### Creating Installer
```bash
# Windows
PyInstaller pyinstaller.spec
cd dist
PHOENIX_Converter/PHOENIX_Converter.exe
```

### Creating Portable Version
```bash
pyinstaller pyinstaller.spec --onefile
```

## License

MIT License - See LICENSE file for details

## Support

For issues and feature requests, please visit the project repository.
