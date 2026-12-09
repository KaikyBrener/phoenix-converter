# Estrutura Real de Arquivos

> `PROJECT_STRUCTURE.md` (raiz) agora resume esta mesma árvore. Uma versão anterior dele
> descrevia ~40 arquivos que nunca existiram (`base_controller.py`, `preset_model.py`,
> `queue_page.py`, `history_page.py`, `dark_theme.qss`, uma pasta `docs/` com `API.md`, etc.);
> foi corrigido. A árvore abaixo é a real.

```
phoenix-converter/
├── main.py                       # Ponto de entrada (QApplication, splash, init de serviços)
├── phoenix.db                     # Banco SQLite (gerado em runtime)
├── requirements.txt               # dependências de execução
├── requirements-dev.txt           # testes, PyInstaller, qualidade de código
├── requirements-build.in          # entrada do lock (execução + pytest + PyInstaller)
├── requirements-lock.txt          # versões exatas + hashes (Windows, Python 3.12) usados no build
├── pyinstaller.spec               # inclui version resource lido de app/__init__.py
├── scripts/
│   ├── build_windows.ps1          # venv + lock + FFmpeg (versão/hash) + testes + PyInstaller + autoteste + instalador
│   └── build_windows.bat          # atalho (duplo clique) para o .ps1
├── installer/
│   └── phoenix_converter.iss      # Inno Setup 6 (UTF-8 com BOM, CRLF)
├── .github/workflows/
│   ├── ci.yml                     # build Windows a cada push/PR
│   └── release.yml                # tag v* → build + GitHub Release
├── vendor/ffmpeg/                 # (ignorado pelo git) ffmpeg/ffprobe/LICENSE/VERSION embutidos no build
├── LICENSE                        # MIT (existe; PROJECT_STRUCTURE.md também cita, ok)
├── THIRD_PARTY_NOTICES.md         # licenças de FFmpeg (GPL v3), Qt (LGPL v3) e demais
├── .gitattributes                 # *.iss com CRLF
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
│   ├── selftest.py                # `main.py --selftest`: diagnóstico da instalação
│   │
│   ├── utils/
│   │   ├── constants.py
│   │   ├── exceptions.py
│   │   ├── file_utils.py
│   │   ├── paths.py               # pasta de dados do usuário, busca do FFmpeg embutido
│   │   ├── process_utils.py       # subprocess sem janela de console, UTF-8
│   │   ├── system_utils.py
│   │   └── validators.py
│   │
│   ├── database/
│   │   ├── database_manager.py
│   │   ├── migrations.py          # runner versionado e atômico (lista MIGRATIONS)
│   │   ├── backup.py              # backup na inicialização, rotação, restauração (--restore-db)
│   │   └── recovery.py            # marca conversões interrompidas por queda como failed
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
    ├── test_production_support.py   # caminhos, FFmpeg embutido, GPU, fallback, selftest
    ├── test_dav_fast_path.py
    ├── test_real_dav.py
    ├── test_output_collision.py     # reserva de destino no lote e na fila
    ├── test_shutdown.py             # fechar a janela com tarefas ativas
    ├── test_ffmpeg_timeout.py       # watchdog de FFmpeg travado
    ├── test_queue_capacity.py       # limpeza de finalizados com a fila cheia
    ├── test_settings_effect.py      # opção de GPU e opções desabilitadas
    ├── test_conversion_status.py    # progresso em get_conversion_status
    ├── test_recovery.py             # recuperação de conversões interrompidas
    ├── test_database_backup_migrations.py  # migrações, backup, rotação, restauração
    ├── test_permanent_failures.py   # falhas sem retry, disco cheio, saída parcial
    └── test_project_consistency.py  # versão, disco, deps, README, lock, instalador, workflows
```

## Diretórios que existem mas não têm arquivos versionados

- `backups/` — backups do banco, criados em runtime (`DATABASE_BACKUP_DIR`).
- `logs/` — criado em runtime por `LoggingService`/`constants.py` (`LOGS_DIR.mkdir(...)`).
- `temp/` — criado em runtime (`TEMP_DIR`).
- `app/assets/icons/` — existe mas vazio; `pyinstaller.spec` referencia
  `app/assets/icons/app.ico`, que **não existe no repositório** (ver `docs/backlog.md`).

## Pasta `docs/`

Gerada pela auditoria de 2026-09-30; é a única pasta `docs/` do projeto. Não existem `API.md`,
`ARCHITECTURE.md`, `FAQ.md` etc.
