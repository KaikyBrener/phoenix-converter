# Testes

## Estado atual

Rodar com `QT_QPA_PLATFORM=offscreen python -m pytest` (precisa de PySide6, loguru e psutil; no
Linux também de `libegl1`). Arquivos:

| Arquivo | Cobre |
|---|---|
| `test_file_selector.py` | modo diretório do `FileSelector` |
| `test_conversion_controller.py` | `get_queue_status()` |
| `test_conversion_history.py` | ciclo de vida do histórico no SQLite (queued → processing → completed/failed/cancelled), cancelamento sem retry, estatísticas do dashboard |
| `test_pause_resume.py` | pausa/retomada no `StateManager` → `QueueWorker`; suspensão real do processo; cancelar durante a pausa; **conversão real com `ffmpeg`** pausada e retomada (pulado se não houver `ffmpeg`) |
| `test_dav_fast_path.py` | DAV→MP4 por remux (sem timestamp, áudio G.711, HEVC), fallback para re-encode, regra dos demais contêineres (arquivos gerados via ffmpeg) |
| `test_real_dav.py` | DAV **real** de DVR (`dhav`, H.264 720p, 9 min): remux, início em 0, quadros bit a bit idênticos ao original. Arquivo **não versionado**: `tests/data/camera_real.dav` (ignorado pelo git) ou `PHOENIX_TEST_DAV=/caminho`; pulado se ausente |
| `test_production_support.py` | pasta de dados, FFmpeg embutido, subprocessos sem console, detecção/seleção de GPU, fallback para CPU, `--selftest` |
| `test_pause_ui.py` | botão Pausar/Retomar do `QueueListItem` na `ConversionPage` |
| `test_output_collision.py` | reserva de nomes de saída no lote, destino já reservado na fila, `path_key` |
| `test_shutdown.py` | `closeEvent` com/sem tarefas, `StateManager.shutdown`, `QueueWorker.stop` |
| `test_ffmpeg_timeout.py` | FFmpeg sem saída é morto após o timeout; pausa não conta como travamento |
| `test_queue_capacity.py` | fila cheia remove finalizados antes de recusar |
| `test_settings_effect.py` | GPU da configuração chega à conversão; opções sem efeito desabilitadas |
| `test_conversion_status.py` | `get_conversion_status` com progresso real |
| `test_recovery.py` | conversões `pending/queued/processing/paused` viram `failed` na inicialização; parcial apagado |
| `test_database_backup_migrations.py` | runner de migrações (atômico, pendentes, versão desconhecida), backup, rotação, restauração (inclusive caminho com espaço/`%`/`#`) |
| `test_permanent_failures.py` | falhas permanentes sem retry nem fallback, disco cheio, saída parcial apagada, espaço exigido pela entrada |
| `test_project_consistency.py` | versão única, disco mínimo, dependências × imports, afirmações do README, lock com hashes, script do instalador, workflows |

`tests/conftest.py` fornece `temp_dir`, `sample_video`, `qapp`, e as fixtures `fresh_state_manager`
(singleton limpo) e `controller` (`ConversionController` com SQLite temporário). A fixture autouse
`isolated_database` aponta `DATABASE_DIR` e `DATABASE_BACKUP_DIR` para uma pasta temporária em
todos os testes, então nenhum teste toca o `phoenix.db` real.

No CI (`.github/workflows/ci.yml`, Windows) a suíte roda dentro de `scripts/build_windows.ps1`,
com o FFmpeg fixado no PATH, antes do PyInstaller.

## Ainda sem cobertura

- `GPUService`, agendamento concorrente do `QueueWorker` sob carga, Repositories além do de
  conversões e `main.py` (exceto `--selftest`).
- Instalador e desinstalador (só a estrutura do `.iss` é conferida) e aceleração de GPU em
  hardware real: roteiro manual em `docs/build.md`.
