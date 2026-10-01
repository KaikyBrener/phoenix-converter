# Estrutura Real de Arquivos

> `PROJECT_STRUCTURE.md` (raiz, documento antigo) descreve uma árvore muito mais rica do que a
> que existe hoje (ex.: `base_controller.py`, `home_controller.py`, `preset_model.py`,
> `favorite_model.py`, `statistics_model.py`, `base_service.py`, `file_service.py`,
> `statistics_service.py`, `base_repository.py`, `preset_repository.py`, `favorite_repository.py`,
> `statistics_repository.py`, `base_worker.py`, `cleanup_worker.py`, `connection_pool.py`,
> `formatters.py`, `decorators.py`, `helpers.py`, `base_page.py`, `queue_page.py`,
> `history_page.py`, `about_page.py`, `help_page.py`, `sidebar.py`, `navbar.py`, `file_picker.py`,
> `conversion_card.py`, `progress_bar.py`, `stat_widget.py`, `setting_group.py`,
> `preset_selector.py`, `quality_slider.py`, `button.py`, `input_field.py`, `dropdown.py`,
> `dialog.py`, `loading_spinner.py`, `tooltip.py`, `dark_theme.qss`, `light_theme.qss`,
> `colors.py`, `fonts.py`, e uma pasta `docs/` com `API.md`, `ARCHITECTURE.md`,
> `CONTRIBUTING.md`, `FAQ.md`, `PERFORMANCE.md`, `TROUBLESHOOTING.md`).
> **Nenhum desses arquivos existe no repositório.** A árvore abaixo é a real, obtida por
> listagem direta do disco.

```
phoenix-converter/
├── main.py                       # Ponto de entrada (QApplication, splash, init de serviços)
├── main                          # Arquivo vazio (0 bytes) na raiz — provável resíduo acidental
├── config.json                   # Configuração (mais rica que o exemplo do README.md)
├── phoenix.db                     # Banco SQLite (gerado em runtime)
├── requirements.txt
├── pyinstaller.spec
├── LICENSE                        # MIT (existe; PROJECT_STRUCTURE.md também cita, ok)
├── .gitignore
├── CLAUDE.md                      # Este índice (novo)
├── README.md                      # Documento antigo — ver docs/decisoes.md
├── BUILD.md                       # Documento antigo
├── INSTALLATION.md                # Documento antigo
├── PROJECT_STRUCTURE.md           # Documento antigo, bastante desatualizado
├── QUICK_START.md                 # Documento antigo
├── CHANGELOG.md                   # Documento antigo
├── REFACTORING_PLAN.md            # Documento antigo (plano já parcialmente implementado)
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
    ├── conftest.py
    └── test_file_selector.py       # Único teste do projeto
```

## Diretórios que existem mas não têm arquivos versionados

- `logs/` — criado em runtime por `LoggingService`/`constants.py` (`LOGS_DIR.mkdir(...)`).
- `temp/` — criado em runtime (`TEMP_DIR`).
- `app/assets/icons/` — existe mas vazio; `pyinstaller.spec` referencia
  `app/assets/icons/app.ico`, que **não existe no repositório** (ver `docs/backlog.md`).

## Pasta `docs/` nova (gerada por esta auditoria)

Esta pasta (`docs/`) é a introduzida agora. Não confundir com a pasta `docs/` mencionada no
antigo `PROJECT_STRUCTURE.md` — aquela nunca existiu.
