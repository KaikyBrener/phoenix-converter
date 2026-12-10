# PHOENIX Converter - Changelog

## [2.0.0] - Release candidate 2 (2026-12-10)

### Added
- Conversão de `.dav` (DVR) para MP4 por **remux** (sem recodificar o vídeo) quando a gravação já
  está no codec pedido; áudio G.711 é recodificado para AAC, o resultado é validado pela duração e
  cai para re-encode se algo falhar. Gravações em H.265 são recodificadas para H.264, para o MP4
  abrir no Windows sem o codec HEVC pago.
- A taxa de quadros nunca é aumentada: a tela pede 30 fps e gravações de CFTV a 10 fps deixaram de
  ganhar quadros duplicados (mesmo vídeo, 3x menos quadros para codificar).
- Pausar/Retomar conversões pela UI (suspende o processo do FFmpeg de verdade).
- Histórico de conversões reflete o resultado real (`processing`, `completed`, `failed`, `cancelled`).
- Testes automatizados (histórico, pausa/retomada, remux de DAV, DAV real de DVR, consistência do projeto).
- Conversões interrompidas por queda ou encerramento forçado aparecem como falha ("interrompida")
  ao reabrir o app, e o arquivo parcial é apagado.
- Backup automático do banco a cada inicialização (últimos 5, em `backups\`) e restauração com
  `PHOENIX_Converter.exe --restore-db <backup>`.
- Fechar a janela com conversões ativas pede confirmação, cancela-as e encerra o FFmpeg.

### Packaging
- Build do PyInstaller corrigido (one-folder), FFmpeg embutido, dados do usuário em
  `%LOCALAPPDATA%\PHOENIX Converter\`, sem janelas de console piscando, `--selftest`, script
  `scripts/build_windows.ps1`.
- `requirements.txt` só com as dependências de execução; ferramentas de teste/build em
  `requirements-dev.txt`. `scripts/build_windows.bat` e detecção do Python (launcher `py`) no script.
- Aceleração de GPU: o encoder (`h264/hevc_nvenc|qsv|amf`) é escolhido testando-o de fato e a
  conversão cai para CPU se ele falhar; detecção de GPU no Windows sem `wmic`.
- Instalador para Windows (Inno Setup, sem precisar de administrador, em português); o
  desinstalador pergunta se deve apagar os dados. Executável com informações de versão.
- Build com dependências travadas por hash (`requirements-lock.txt`) e FFmpeg 8.1 fixado por versão
  e SHA-256 (a série 9 não usa a GPU das GTX 900/1000, presas ao driver 580); licenças de terceiros (`THIRD_PARTY_NOTICES.md`) incluídas no pacote.
- CI no Windows a cada push e release automática por tag, com o SHA-256 do instalador.

### Fixed
- Cancelar uma conversão não a recoloca mais na fila, e cancelar uma tarefa que ainda espera na
  fila impede que ela rode. Cancelar durante uma pausa não trava mais.
- `ConversionController.get_queue_status()` passou a funcionar.
- Arquivos do mesmo lote (ou já na fila) com o mesmo nome não se sobrescrevem mais: cada um recebe
  um destino próprio (`nome (1).mp4`, ...), e uma conversão nunca grava sobre um arquivo existente.
- FFmpeg travado (5 minutos sem nenhuma saída) é encerrado em vez de prender a vaga da fila.
- A fila não recusa mais tarefas depois de 1.000 conversões numa sessão: os itens finalizados são
  liberados.
- A opção de GPU das Configurações passou a valer; opções que não tinham efeito (conversões
  simultâneas, limpeza automática, metadados, tema, idioma, atualizações, nível de log) aparecem
  desabilitadas.
- Progresso real em `get_conversion_status()`.
- Falhas sem chance de sucesso (disco cheio, FFmpeg travado, destino existente, entrada ausente)
  não são mais repetidas 3 vezes; saídas parciais de conversões que falharam são apagadas.
- O espaço livre exigido considera o tamanho da entrada (o maior entre 2 GB e entrada + 10 %).
- Migrações do banco são atômicas e um banco de versão mais nova é recusado em vez de corrompido.
- Os testes não tocam mais o banco real.
- A aba Histórico voltou a listar as conversões: as datas lidas do banco quebravam a consulta e o
  desenho da tabela falhava em silêncio. Mostra só o nome do arquivo, também com caminhos do Windows.

### Changed
- Versão única em `app.__version__` (sidebar e log de inicialização leem dela).
- Espaço livre mínimo em disco: **2 GB** (antes 10 GB no código, 2 GB na documentação), ou o tamanho
  da entrada + 10 % se for maior.
- Versões mínimas: PySide6 ≥ 6.9.3 e PyInstaller ≥ 6.22 (o build usa as versões exatas do lock).
- `config.json` removido: nunca foi lido pelo código; a configuração vive em `app/utils/constants.py`.
- Dependências `opencv-python`, `pydantic` e `numpy` removidas (nunca foram importadas).
- Documentação (`README`, `BUILD`, `INSTALLATION`, `QUICK_START`, `PROJECT_STRUCTURE`) alinhada ao código.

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
