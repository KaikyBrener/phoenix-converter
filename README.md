# PHOENIX Converter - Professional Multimedia Conversion

A high-performance desktop application for video and audio conversion with GPU acceleration support.

## Features

✨ **Professional Features**
- DAV to MP4 conversion (and many other formats)
- High-quality multimedia processing
- Batch conversion with intelligent queue management
- 100% local processing - no cloud, no data upload
- GPU acceleration (NVIDIA, Intel, AMD)
- Conversion presets (YouTube, Instagram, Portable, HQ)
- Detailed conversion history and statistics
- Modern dark theme interface

⚡ **Performance**
- Multi-threaded conversion processing
- Real-time progress tracking
- Optimal resource utilization
- Support for files up to 40GB+
- Queue management with retry logic

🔒 **Security & Privacy**
- Processa tudo localmente (não envia arquivos a servidores externos), o que ajuda no atendimento à LGPD, mas isso não substitui uma avaliação formal de conformidade — não afirmamos certificação ou conformidade 100% comprovada
- No telemetry or tracking
- All processing happens locally
- No internet connection required
- Automatic cleanup of temporary files

## System Requirements

- **Python**: 3.12 or higher
- **OS**: Windows 10+, macOS 10.15+, Linux (Ubuntu 20.04+)
- **RAM**: Minimum 4GB (8GB+ recommended)
- **Disk**: 2GB free space
- **FFmpeg**: Required for all conversions (bundled automatically in the Windows installer; must be installed separately only when running from source)

## Quick Start

### Windows end users (recommended)
Download and run the official installer
(`PHOENIX_Converter_Setup_<version>.exe`). FFmpeg is bundled with the
installer — no separate install or PATH configuration needed.

### Installation (from source, for development)

1. **Install FFmpeg** (only required when running from source via `python main.py`; packaged/installer builds bundle FFmpeg)
   - Windows: https://ffmpeg.org/download.html
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`

2. **Install PHOENIX Converter**
   ```bash
   git clone https://github.com/KaikyBrener/phoenix-converter.git
   cd phoenix-converter
   pip install -r requirements.txt
   ```

3. **Run Application**
   ```bash
   python main.py
   ```

### Building Executable

```bash
# Windows EXE
pyinstaller pyinstaller.spec

# macOS App
pyinstaller pyinstaller.spec --onedir

# Linux Binary
pyinstaller pyinstaller.spec
```

For detailed build instructions, see [BUILD.md](BUILD.md)

## Architecture

### MVC Pattern
- **Models**: Data structures and business entities
- **Views**: UI components and pages
- **Controllers**: Business logic and orchestration

### Layered Architecture
- **UI Layer**: PySide6 components and pages
- **Controller Layer**: Business logic controllers
- **Service Layer**: Core business services
- **Repository Layer**: Data access
- **Database Layer**: SQLite with migrations

### Key Components

**Services**
- `ConversionService`: High-level conversion management
- `FFmpegService`: FFmpeg wrapper and execution
- `GPUService`: GPU detection and acceleration
- `QueueService`: Conversion queue management
- `LoggingService`: Centralized logging

**Controllers**
- `ConversionController`: Conversion operations
- `DashboardController`: Statistics and history
- `SettingsController`: Configuration management
- `QueueController`: Queue operations

**Workers**
- `ConversionWorker`: Background conversion thread
- `QueueWorker`: Queue management thread
- `ProgressWorker`: Progress tracking thread

**UI Components**
- `MainWindow`: Main application window
- `HomePage`: Dashboard and statistics
- `ConversionPage`: New conversion interface
- `DashboardPage`: History and analytics
- `SettingsPage`: Application settings

## Configuration

### config.json

Customize application behavior:

```json
{
  "app": {
    "name": "PHOENIX Converter",
    "version": "1.0.0-RC1",
    "theme": "dark",
    "language": "pt-BR"
  },
  "conversion": {
    "max_concurrent": 2,
    "output_format": "mp4",
    "gpu_enabled": true
  },
  "ffmpeg": {
    "preset": "medium",
    "gpu_acceleration": {
      "nvidia": "cuda",
      "intel": "qsv",
      "amd": "amf"
    }
  }
}
```

## Database

Automatically managed SQLite database with tables:
- `conversions` - Conversion history
- `settings` - User settings
- `queue` - Active conversion queue
- `presets` - Conversion presets
- `favorites` - Favorite conversions

## Logging

Logs are saved to `logs/phoenix.log` with:
- Rotation: 500 MB
- Retention: 7 days
- Compression: ZIP
- Format: ISO timestamp, level, location, message

## Usage

### Basic Conversion

1. Click "🎬 Converter" in sidebar
2. Select input video file
3. Choose output location and format
4. Configure quality settings
5. Click "Iniciar Conversão"

### Batch Conversion

1. Add multiple conversions to queue
2. Adjust max concurrent conversions in settings
3. Queue processes automatically
4. View progress in dashboard

### Settings

1. Click "⚙️ Configurações" in sidebar
2. Adjust conversion, UI, and logging settings
3. Click "Salvar" to apply changes

## Development

### Project Structure

```
app/
├── controllers/        # Business logic
├── models/             # Data structures
├── services/           # Core services
├── repositories/       # Data access
├── workers/            # Background threads
├── utils/              # Utilities
├── database/           # Database management
└── ui/                 # User interface
```

### Code Standards

- Python 3.12+ syntax
- PEP 8 style guide
- Type hints for all functions
- Comprehensive docstrings
- No external API calls

### Testing

```bash
pytest tests/
flake8 app/
mypy app/
```

## Performance

### Optimization Tips

1. **Enable GPU Acceleration**
   - Speeds up conversions 2-5x
   - Requires compatible GPU

2. **Adjust Concurrent Conversions**
   - Increase for parallel processing
   - Monitor system resources

3. **Use Presets**
   - Pre-optimized settings
   - Faster configuration

4. **Cleanup Temporary Files**
   - Enable auto-cleanup
   - Free up disk space

## Troubleshooting

### FFmpeg Not Found
If you're using the official Windows installer, FFmpeg is bundled — this
error means the install is corrupted/incomplete; reinstall using the
official installer.

If you're running from source (development):
```bash
# Verify installation
ffmpeg -version

# Windows: Add to PATH
# macOS: brew install ffmpeg
# Linux: sudo apt install ffmpeg
```

### GPU Not Detected
```bash
# Check driver installation
# NVIDIA: nvidia-smi
# Intel: Integrated Graphics Control Panel
# AMD: AMD Radeon Settings
```

### Database Corruption
```bash
# Delete and recreate
rm phoenix.db
python main.py
```

## License

MIT License

## Author

Phoenix Development Team

## Support

For issues, questions, or suggestions, please visit the project repository.
