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

`tests/conftest.py` fornece `temp_dir`, `sample_video`, `qapp`, e as fixtures `fresh_state_manager`
(singleton limpo) e `controller` (`ConversionController` com SQLite temporário, sem tocar o banco real).

## Ainda sem cobertura

- `ConversionService`/`GPUService`, `QueueWorker` (agendamento concorrente), Repositories além do de
  conversões, migrations e `main.py`.
- Resultado do build PyInstaller e aceleração de GPU em hardware real.
