# PHOENIX Converter - Estrutura do Projeto

Árvore real do repositório. Detalhes de cada camada: [docs/arquitetura.md](docs/arquitetura.md);
comentários sobre arquivos não usados: [docs/estrutura.md](docs/estrutura.md).

## Arquivos

```
phoenix-converter/
├── main.py                       # Ponto de entrada (QApplication, splash, init de serviços)
├── phoenix.db                     # Banco SQLite (gerado em runtime)
├── requirements.txt
├── pyinstaller.spec
├── LICENSE                        # MIT (existe; PROJECT_STRUCTURE.md também cita, ok)
├── .gitignore
├── CLAUDE.md                      # Este índice (novo)
├── README.md, BUILD.md, INSTALLATION.md, QUICK_START.md, PROJECT_STRUCTURE.md, CHANGELOG.md
│                                  # Documentação de usuário/dev (alinhada ao código)
├── REFACTORING_PLAN.md            # Plano antigo (já parcialmente implementado)
│
├── app/
│   ├── __init__.py
│   ├── assets/
│   │   ├── __init__.py
│   │   └── icons/                 # Pasta existe mas está VAZIA (nenhum ícone versionado)
│   │
│   ├── controllers/
│   │   ├── conversion_controller.py
│   │   ├── dashboard_controller.py
│   │   ├── queue_controller.py    # Não usado por nenhuma tela (ver arquitetura.md)
│   │   └── settings_controller.py
│   │
│   ├── models/
│   │   ├── conversion_model.py    # ConversionTask, ConversionHistory
│   │   ├── queue_model.py         # QueueItem
│   │   └── settings_model.py      # Settings, ConversionPreset
│   │
│   ├── services/
│   │   ├── conversion_service.py
│   │   ├── ffmpeg_service.py
│   │   ├── gpu_service.py
│   │   ├── logging_service.py
│   │   ├── notification_service.py
│   │   ├── queue_service.py       # Não usado (duplica state_manager.py)
│   │   └── state_manager.py       # ConversionStateManager — fila ativa real
│   │
│   ├── repositories/
│   │   ├── conversion_repository.py
│   │   ├── queue_repository.py    # Não usado
│   │   └── settings_repository.py # Também guarda presets (ConversionPreset)
│   │
│   ├── workers/
│   │   ├── conversion_worker.py   # QRunnable — executa 1 conversão
│   │   ├── progress_worker.py     # QThread — não referenciado por nenhum outro módulo
│   │   └── queue_worker.py        # Scheduler reativo (thread Python + QThreadPool)
│   │
│   ├── utils/
│   │   ├── constants.py
│   │   ├── exceptions.py
│   │   ├── file_utils.py
│   │   ├── system_utils.py
│   │   └── validators.py
│   │
│   ├── database/
│   │   ├── database_manager.py
│   │   └── migrations.py
│   │
│   └── ui/
│       ├── main_window.py
│       ├── pages/
│       │   ├── home_page.py
│       │   ├── conversion_page.py
│       │   ├── dashboard_page.py   # Faz o papel de "Histórico" na sidebar
│       │   └── settings_page.py
│       ├── components/
│       │   ├── custom_button.py
│       │   ├── custom_input.py
│       │   ├── file_list_item.py
│       │   ├── file_selector.py
│       │   ├── preset_card.py
│       │   ├── progress_card.py    # Exportado em components/__init__.py, mas não importado por nenhuma page
│       │   ├── queue_list_item.py
│       │   ├── status_badge.py     # Exportado em components/__init__.py, mas não importado por nenhuma page
│       │   ├── system_monitor.py
│       │   └── toast_notification.py
│       └── themes/
│           └── theme_manager.py    # ThemeManager + PremiumColors (sem arquivos .qss separados)
│
└── tests/
    ├── conftest.py                 # fixtures: qapp, fresh_state_manager, controller (SQLite temporário)
    ├── data/                       # (ignorado pelo git) DAV real para test_real_dav.py
    ├── test_file_selector.py
    ├── test_conversion_controller.py
    ├── test_conversion_history.py
    ├── test_pause_resume.py
    ├── test_pause_ui.py
    ├── test_dav_fast_path.py
    ├── test_real_dav.py
    └── test_project_consistency.py  # versão única, disco mínimo, deps vs imports
```

## Camadas

`MainWindow` (UI) → `ConversionController` → `ConversionStateManager` (fila em memória, fonte da
verdade) → `QueueWorker` (scheduler) → `ConversionWorker` → `ConversionService` →
`FFmpegService`. O histórico em SQLite é atualizado pelo `ConversionController` a partir dos sinais
do `ConversionStateManager`.

## Configuração

Não há arquivo de configuração externo. Valores fixos estão em `app/utils/constants.py` (por
exemplo `MAX_CONCURRENT_CONVERSIONS = 2`, `MIN_DISK_SPACE_GB = 2`, `TEMP_FILE_RETENTION_DAYS = 1`);
opções do usuário ficam na página **Configurações** e no banco SQLite. O aplicativo não lê
variáveis de ambiente `PHOENIX_*`.

## Build

`pyinstaller pyinstaller.spec` → `dist/PHOENIX_Converter/`. Ver [BUILD.md](BUILD.md).
