# Contexto do Projeto

## O que é

PHOENIX Converter é uma aplicação desktop PySide6 (Qt6) para conversão de arquivos de
vídeo/áudio usando FFmpeg como motor de conversão, com suporte a aceleração de GPU
(NVIDIA/Intel/AMD) e processamento 100% local (sem rede, sem telemetria).

Confirmado no código:
- Caso de uso principal mencionado nos comentários do código: conversão de arquivos `.dav`
  (câmeras CFTV/vigilância) para `MP4`, com fallback de re-encode seguro quando o arquivo de
  origem tem timestamps inválidos (`app/services/ffmpeg_service.py`).
- Suporta também outros formatos de vídeo/áudio (lista em `app/utils/constants.py`).

## Stack confirmada

| Camada | Tecnologia | Evidência |
|---|---|---|
| UI | PySide6 (Qt6) | `app/ui/**`, `requirements.txt` |
| Conversão | FFmpeg / FFprobe via `subprocess` | `app/services/ffmpeg_service.py` |
| Banco | SQLite3 (stdlib, WAL mode) | `app/database/database_manager.py` |
| Logging | loguru | `app/services/logging_service.py` |
| Monitoramento de sistema | psutil | `app/utils/system_utils.py`, `SystemMonitor` |
| Empacotamento | PyInstaller | `pyinstaller.spec` |
| Testes | pytest + pytest-cov | `tests/`, `requirements.txt` |

### Dependências

`requirements.txt` declara só o que o código importa (PySide6, psutil, loguru + ferramentas de
desenvolvimento/empacotamento). `opencv-python`, `pydantic` e `numpy` foram removidos por nunca
terem sido importados; `tests/test_project_consistency.py` impede a divergência de voltar.

## Versão

Fonte única: `app/__init__.py` (`__version__ = "2.0.0"`). A sidebar (`v{__version__} Pro`) e o log
de inicialização leem dela; `main.py`, o `CHANGELOG.md` e `tests/test_project_consistency.py`
conferem que concordam.

## Público/idioma

- Strings de interface e mensagens de log estão em **português (pt-BR)**, embora docstrings e
  nomes de identificadores estejam em inglês.
- Não há mecanismo de i18n/troca de idioma — os textos em pt-BR estão hardcoded nos widgets.

## Estado geral observado

- Existe uma trilha de refatoração em andamento (ver `REFACTORING_PLAN.md`, documento antigo na
  raiz) que buscava introduzir fila multi-conversão. O resultado dessa refatoração **já está
  implementado**: `ConversionStateManager` (`app/services/state_manager.py`) + `QueueWorker`
  (`app/workers/queue_worker.py`) usando `QThreadPool`. O plano em si está desatualizado como
  documento (descreve passos já concluídos como futuros), mas o código que ele propôs existe.
- Há uma segunda implementação paralela de fila (`QueueService` + `QueueController` +
  `QueueRepository`) que não está conectada a nenhuma tela. Ver `docs/decisoes.md` e
  `docs/backlog.md`.
- Há alterações não commitadas no momento desta auditoria (git status): correções pontuais em
  `file_selector.py` (modo diretório), `toast_notification.py` (timer single-shot),
  `conversion_page.py` (correção de um bug de sintaxe `QFileDialog, QSplitter.getOpenFileNames`
  → `QFileDialog.getOpenFileNames`), `notification_service.py` (clamp de posição do toast) e
  `tests/conftest.py` (fixture `qapp`), além de um novo arquivo `tests/test_file_selector.py`.
