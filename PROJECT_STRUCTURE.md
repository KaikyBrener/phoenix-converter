# PHOENIX Converter - Estrutura Completa do Projeto

```
phoenix-converter/
├── main.py                           # Ponto de entrada principal
├── config.json                       # Configurações da aplicação
├── phoenix.db                        # Banco de dados SQLite (criado automaticamente)
├── requirements.txt                  # Dependências Python
├── pyinstaller.spec                  # Configuração PyInstaller
├── .gitignore                        # Git ignore rules
├── README.md                         # Documentação principal
├── BUILD.md                          # Instruções de build
├── INSTALLATION.md                   # Guia de instalação
├── PROJECT_STRUCTURE.md              # Este arquivo
├── LICENSE                           # Licença MIT
│
├── app/                              # Módulo principal da aplicação
│   ├── __init__.py
│   │
│   ├── controllers/                  # Controllers (Lógica de negócio)
│   │   ├── __init__.py
│   │   ├── base_controller.py        # Controlador base
│   │   ├── conversion_controller.py  # Controlador de conversões
│   │   ├── dashboard_controller.py   # Controlador de dashboard
│   │   ├── queue_controller.py       # Controlador de fila
│   │   ├── settings_controller.py    # Controlador de configurações
│   │   └── home_controller.py        # Controlador de home page
│   │
│   ├── models/                       # Models (Estruturas de dados)
│   │   ├── __init__.py
│   │   ├── base_model.py             # Model base com timestamps
│   │   ├── conversion_model.py       # Modelo de conversão
│   │   ├── queue_model.py            # Modelo de fila
│   │   ├── preset_model.py           # Modelo de preset
│   │   ├── setting_model.py          # Modelo de configuração
│   │   ├── favorite_model.py         # Modelo de favoritos
│   │   └── statistics_model.py       # Modelo de estatísticas
│   │
│   ├── services/                     # Services (Serviços de negócio)
│   │   ├── __init__.py
│   │   ├── base_service.py           # Serviço base
│   │   ├── conversion_service.py     # Serviço de conversão
│   │   ├── ffmpeg_service.py         # Serviço de integração FFmpeg
│   │   ├── gpu_service.py            # Serviço de detecção GPU
│   │   ├── queue_service.py          # Serviço de gerenciamento de fila
│   │   ├── logging_service.py        # Serviço de logging
│   │   ├── settings_service.py       # Serviço de configurações
│   │   ├── notification_service.py   # Serviço de notificações
│   │   ├── file_service.py           # Serviço de operações com arquivos
│   │   └── statistics_service.py     # Serviço de estatísticas
│   │
│   ├── repositories/                 # Repositories (Acesso a dados)
│   │   ├── __init__.py
│   │   ├── base_repository.py        # Repositório base
│   │   ├── conversion_repository.py  # Repositório de conversões
│   │   ├── queue_repository.py       # Repositório de fila
│   │   ├── preset_repository.py      # Repositório de presets
│   │   ├── setting_repository.py     # Repositório de configurações
│   │   ├── favorite_repository.py    # Repositório de favoritos
│   │   └── statistics_repository.py  # Repositório de estatísticas
│   │
│   ├── workers/                      # Workers (Threads de background)
│   │   ├── __init__.py
│   │   ├── base_worker.py            # Worker base
│   │   ├── conversion_worker.py      # Worker de conversão
│   │   ├── queue_worker.py           # Worker de fila
│   │   ├── progress_worker.py        # Worker de progresso
│   │   └── cleanup_worker.py         # Worker de limpeza
│   │
│   ├── utils/                        # Utilidades
│   │   ├── __init__.py
│   │   ├── constants.py              # Constantes da aplicação
│   │   ├── exceptions.py             # Exceções customizadas
│   │   ├── system_utils.py           # Utilitários de sistema
│   │   ├── file_utils.py             # Utilitários de arquivo
│   │   ├── validators.py             # Validadores
│   │   ├── formatters.py             # Formatadores
│   │   ├── decorators.py             # Decoradores úteis
│   │   └── helpers.py                # Funções helper
│   │
│   ├── database/                     # Camada de banco de dados
│   │   ├── __init__.py
│   │   ├── database_manager.py       # Gerenciador principal de BD
│   │   ├── migrations.py             # Migrações de schema
│   │   └── connection_pool.py        # Pool de conexões
│   │
│   └── ui/                           # Interface de usuário
│       ├── __init__.py
│       ├── main_window.py            # Janela principal
│       ├── base_page.py              # Página base
│       │
│       ├── pages/                    # Páginas da aplicação
│       │   ├── __init__.py
│       │   ├── home_page.py          # Página inicial/Dashboard
│       │   ├── converter_page.py     # Página de conversão
│       │   ├── queue_page.py         # Página de fila
│       │   ├── history_page.py       # Página de histórico
│       │   ├── settings_page.py      # Página de configurações
│       │   ├── about_page.py         # Página sobre
│       │   └── help_page.py          # Página de ajuda
│       │
│       ├── components/               # Componentes reutilizáveis
│       │   ├── __init__.py
│       │   ├── sidebar.py            # Barra lateral
│       │   ├── navbar.py             # Barra de navegação
│       │   ├── file_picker.py        # Seletor de arquivos
│       │   ├── conversion_card.py    # Card de conversão
│       │   ├── progress_bar.py       # Barra de progresso moderna
│       │   ├── stat_widget.py        # Widget de estatísticas
│       │   ├── setting_group.py      # Grupo de configurações
│       │   ├── preset_selector.py    # Seletor de presets
│       │   ├── quality_slider.py     # Slider de qualidade
│       │   ├── button.py             # Botão customizado
│       │   ├── input_field.py        # Campo de entrada customizado
│       │   ├── dropdown.py           # Dropdown customizado
│       │   ├── dialog.py             # Diálogo customizado
│       │   ├── loading_spinner.py    # Spinner de carregamento
│       │   └── tooltip.py            # Tooltip customizado
│       │
│       └── themes/                   # Temas e estilos
│           ├── __init__.py
│           ├── theme_manager.py      # Gerenciador de temas
│           ├── dark_theme.qss        # Tema dark (QSS)
│           ├── light_theme.qss       # Tema light (QSS)
│           ├── colors.py             # Paleta de cores
│           └── fonts.py              # Configurações de fontes
│
├── logs/                             # Diretório de logs
│   └── phoenix.log                   # Arquivo de log principal
│
├── temp/                             # Diretório temporário
│   └── .gitkeep                      # Placeholder
│
├── assets/                           # Recursos da aplicação
│   ├── __init__.py
│   ├── icons/                        # Ícones
│   │   ├── logo.png                  # Logo da aplicação
│   │   ├── home.svg                  # Ícone home
│   │   ├── convert.svg               # Ícone conversão
│   │   ├── settings.svg              # Ícone configurações
│   │   ├── history.svg               # Ícone histórico
│   │   ├── queue.svg                 # Ícone fila
│   │   └── more.svg                  # Mais ícones
│   │
│   └── images/                       # Imagens
│       ├── splash.png                # Tela de splash
│       └── placeholder.png           # Imagem placeholder
│
└── docs/                             # Documentação
    ├── API.md                        # Documentação de API
    ├── ARCHITECTURE.md               # Arquitetura detalhada
    ├── CONTRIBUTING.md               # Guia de contribuição
    ├── FAQ.md                        # Perguntas frequentes
    ├── PERFORMANCE.md                # Guia de performance
    └── TROUBLESHOOTING.md            # Troubleshooting
```

## Descrição por Camada

### Controllers (app/controllers/)
Responsáveis pela lógica de negócio e orquestração das operações.
- Recebem input da UI
- Coordenam services
- Retornam dados para views

### Models (app/models/)
Estrutura de dados e entidades de domínio.
- Representam conceitos do negócio
- Contêm validações básicas
- Herdam de BaseModel

### Services (app/services/)
Lógica de negócio e operações específicas.
- Isolam funcionalidade complexa
- Reutilizáveis entre controllers
- Testáveis independentemente

### Repositories (app/repositories/)
Acesso a dados persistidos.
- CRUD operations
- Queries complexas
- Abstração do banco

### Workers (app/workers/)
Operações assíncronas em background.
- QThread subclasses
- Signal/slot communication
- Não bloqueiam UI

### Utils (app/utils/)
Funções auxiliares e utilitários.
- Sem estado
- Reutilizáveis
- Independentes do framework

### Database (app/database/)
Gerenciamento de banco de dados.
- Conexões
- Migrações
- Pool management

### UI (app/ui/)
Interface visual e componentes.
- Pages: Telas inteiras
- Components: Widgets reutilizáveis
- Themes: Estilos e temas

## Fluxo de Dados

```
UI (Pages) → Controllers → Services → Repositories → Database
   ↓
Workers (QThread) → FFmpeg/System Operations
   ↓
Signals/Slots → Update UI
```

## Convenções de Código

### Imports
```python
from typing import Optional, List
from pathlib import Path
from PySide6.QtCore import Qt, Signal
from app.models import ConversionModel
```

### Docstrings
```python
def process_file(self, path: str) -> bool:
    """
    Process a single file.
    
    Args:
        path: File path to process
        
    Returns:
        True if successful, False otherwise
        
    Raises:
        FileNotFoundError: If file doesn't exist
    """
```

### Type Hints
Todas as funções devem ter type hints completos.

### Naming
- Classes: `PascalCase`
- Funções: `snake_case`
- Constantes: `UPPER_SNAKE_CASE`
- Private: `_leading_underscore`

## Database Schema

### conversions
- id (PRIMARY KEY)
- input_file (TEXT)
- output_file (TEXT)
- status (ENUM)
- progress (FLOAT)
- created_at (TIMESTAMP)
- completed_at (TIMESTAMP)

### settings
- key (TEXT PRIMARY KEY)
- value (TEXT)
- type (TEXT)

### queue
- id (PRIMARY KEY)
- conversion_id (FOREIGN KEY)
- position (INTEGER)
- status (ENUM)
- priority (INTEGER)

### presets
- id (PRIMARY KEY)
- name (TEXT)
- codec (TEXT)
- quality (TEXT)
- config (JSON)

### favorites
- id (PRIMARY KEY)
- preset_id (FOREIGN KEY)
- user_created (BOOLEAN)

## Build & Distribution

### PyInstaller
- spec file: `pyinstaller.spec`
- Output: `dist/PHOENIX_Converter/`
- Suporta: Windows EXE, macOS App, Linux Binary

## Variáveis de Ambiente Suportadas

```bash
PHOENIX_DEBUG=1              # Modo debug
PHOENIX_CONFIG=config.json   # Arquivo de config customizado
PHOENIX_LOG_LEVEL=DEBUG      # Nível de logging
PHOENIX_TEMP_DIR=/custom/tmp # Diretório temporário
```

## Performance Targets

- **UI Response**: < 100ms
- **File Open**: < 500ms
- **Conversion Start**: < 1s
- **Memory**: < 500MB base
- **GPU Utilization**: 70-90% quando ativo
