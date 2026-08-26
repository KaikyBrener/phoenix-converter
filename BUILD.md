# PHOENIX Converter - Build and Distribution Instructions

## Installation

> **Nota:** as instruções abaixo (instalar FFmpeg no PATH) são apenas para
> **desenvolvimento** — rodando `python main.py` a partir do código-fonte.
> O instalador Windows oficial (`installer/phoenix_installer.iss`) já
> embarca `ffmpeg.exe`/`ffprobe.exe`, então usuários finais do instalador
> **não precisam instalar FFmpeg nem mexer no PATH**.

### Prerequisites (development only)
- Python 3.12 or higher
- FFmpeg (must be in system PATH) — only for running from source
- FFprobe (included with FFmpeg)

### Windows (development)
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

### Windows EXE
```bash
pyinstaller pyinstaller.spec
```

Output: `dist/PHOENIX_Converter/PHOENIX_Converter.exe`

### macOS App
```bash
pyinstaller pyinstaller.spec --onedir
```

Output: `dist/PHOENIX_Converter.app`

### Linux Binary
```bash
pyinstaller pyinstaller.spec
```

Output: `dist/PHOENIX_Converter/PHOENIX_Converter`

## Project Structure

```
PHOENIX/
├── main.py                 # Entry point
├── config.json            # Configuration file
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

Edit `config.json` to customize:
- FFmpeg settings
- Conversion quality presets
- UI colors and dimensions
- Logging configuration
- GPU acceleration settings

## Database

The application automatically creates and manages:
- `conversions` - Conversion history
- `settings` - User settings
- `queue` - Conversion queue
- `presets` - Conversion presets
- `favorites` - Favorite conversions

## Performance Tips

1. **GPU Acceleration**: Enable GPU in settings for faster conversions
2. **Concurrent Conversions**: Increase max concurrent conversions based on system resources
3. **Quality Presets**: Use lower quality for faster conversions
4. **Cleanup**: Enable automatic cleanup of temporary files

## Troubleshooting

### FFmpeg not found
- FFmpeg embarcado ausente ou instalação corrompida (a versão instalada via instalador não depende do PATH). Reinstale usando o instalador oficial.
- Apenas para build a partir do código-fonte: garanta que a pasta `ffmpeg/` (com `ffmpeg.exe` e `ffprobe.exe`) exista ao lado de `pyinstaller.spec` antes de rodar o build, ou verifique o FFmpeg de desenvolvimento com: `ffmpeg -version`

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
pytest tests/
pytest --cov=app tests/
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

## Dados da aplicação (produção)

Quando empacotado (build via PyInstaller/instalador), o PHOENIX Converter
grava banco de dados, logs, temporários e backups em:

```
%LOCALAPPDATA%\PHOENIX Converter\
├── phoenix.db
├── logs\
├── temp\
└── backups\
```

Isso evita depender de permissão de escrita em `Program Files`. Rodando a
partir do código-fonte (`python main.py`, não empacotado), o comportamento
antigo é mantido: os dados ficam dentro da pasta do projeto.
