# PHOENIX Converter - Changelog

## [1.0.0-RC1] - 2026-08-14
### Alterado
- Caminhos de dados (banco, logs, temp, backups) migrados para `%LOCALAPPDATA%\PHOENIX Converter` em builds empacotados.
- FFmpeg/FFprobe agora embarcados no instalador; mensagens de erro atualizadas para refletir isso.
- Detecção de GPU Intel/AMD corrigida (fallback PowerShell/CIM, `wmic` como fallback secundário).
- `config.json` anotado para deixar claro que `database.path`/`system.temp_directory` são apenas nomes de arquivo, não caminhos relativos.
### Adicionado
- Backup/restore real do SQLite via API nativa de backup do `sqlite3` (`DatabaseManager.backup_database`/`restore_database`).
- Testes automatizados para fila, cancelamento, recuperação e backup/restore.
- Script de instalador Inno Setup (`installer/phoenix_installer.iss`).

## [1.0.0] - 2026-05-17

### Added
- ✨ Initial release of PHOENIX Converter
- 🎬 DAV to MP4 conversion support
- 🎨 Professional dark theme UI
- 📊 Dashboard with statistics
- 📜 Conversion history tracking
- 🎯 Preset system (YouTube, Instagram, Portable, HQ)
- ⚡ GPU acceleration support (NVIDIA, Intel, AMD)
- 🔄 Batch conversion with queue management
- 🛡️ LGPD compliance (100% local, no cloud)
- 📝 Comprehensive logging system
- 🔧 SQLite database integration
- 🎪 Multi-threaded conversion processing
- 🎯 Real-time progress tracking
- 💾 Automatic temporary file cleanup
- 🔐 File integrity validation
- 📱 Modern, responsive UI with components
- 🎨 QSS styling for premium appearance
- 🔄 Queue recovery after failures
- ⚙️ Comprehensive settings panel
- 📈 Detailed statistics and analytics

### Features
- Core Conversion Engine
  - FFmpeg integration with subprocess
  - Real-time progress capture
  - Error handling and recovery
  - Retry logic with exponential backoff
  
- GPU Support
  - NVIDIA CUDA acceleration
  - Intel QuickSync (QSV)
  - AMD VCE/H.265
  - CPU fallback
  
- User Interface
  - Responsive PySide6 UI
  - Dark theme with orange accents
  - Sidebar navigation
  - Dashboard with statistics
  - Converter page
  - History view
  - Queue management
  - Settings panel
  
- Database
  - SQLite with automatic schema
  - Conversion tracking
  - Settings persistence
  - Queue management
  - Preset storage
  - Favorite tracking
  
- Performance
  - Multi-threaded workers
  - QThread for UI responsiveness
  - Resource monitoring
  - Memory optimization
  - CPU throttling awareness
  
- Security
  - File format validation
  - Disk space checking
  - File integrity verification
  - No external API calls
  - No telemetry

### Technical Stack
- Python 3.12+
- PySide6 (Qt6 Python bindings)
- FFmpeg
- OpenCV
- SQLite3
- Loguru
- Psutil

### Platform Support
- Windows 10+
- macOS 10.15+
- Linux (Ubuntu 20.04+, Debian 11+, Fedora 35+)

### Known Limitations
- Maximum file size depends on available disk space
- GPU acceleration quality may vary by driver version
- Some exotic video codecs may not be supported

### Future Roadmap
- [ ] Web UI version
- [ ] Cloud storage integration (optional)
- [ ] Advanced filter support
- [ ] Subtitle handling
- [ ] Batch scheduling
- [ ] Email notifications
- [ ] REST API
- [ ] Plugin system
- [ ] Multi-language UI
- [ ] Mobile companion app

---

For detailed information, see [README.md](README.md)
