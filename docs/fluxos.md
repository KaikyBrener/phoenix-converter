# Fluxos

## Fluxo de inicialização (`main.py`)

1. Cria `QApplication`.
2. `PhoenixApp._initialize_services()`:
   - Inicia `LoggingService` (loguru → `logs/phoenix.log` + console).
   - Loga informações de sistema (`get_system_info`).
   - Verifica `ffmpeg` e `ffprobe` no PATH (`check_ffmpeg_available`/`check_ffprobe_available`).
     Se FFmpeg não estiver disponível, levanta `PhoenixException` e a aplicação **não abre**
     (mostra `QMessageBox` crítico e sai com código 1).
   - Detecta GPU (`get_gpu_info`) apenas para log — não bloqueia a inicialização.
   - Inicializa `DatabaseManager()` (conecta ao SQLite e roda migrations).
   - Limpa arquivos temporários antigos (`cleanup_temp_files`, retenção de
     `TEMP_FILE_RETENTION_DAYS` = 1 dia, constante em `app/utils/constants.py` — diverge de
     `config.json`, ver tabela em `docs/decisoes.md`).
3. Mostra splash screen simples.
4. Cria `MainWindow` (que por sua vez cria `ConversionStateManager`, inicia `QueueWorker`, cria
   as 4 páginas e `NotificationService`).
5. `app.exec()` — loop de eventos Qt.

## Fluxo de conversão (do clique até o arquivo final)

1. Usuário está em `ConversionPage`, adiciona arquivos (drag&drop ou diálogo), escolhe
   formato/pasta de saída e um preset visual (`PresetCard` — ids fixos no próprio widget, não
   persistidos).
2. Clica **"Iniciar Conversão"** → `_start_conversion_batch()`:
   - Valida pasta de saída.
   - Para cada arquivo selecionado, resolve colisão de nome (sufixo `(1)`, `(2)`, ...).
   - Chama `ConversionController.create_and_queue_conversion(input_path, output_path,
     output_format, preset=..., fps=30, resolution="original", gpu_enabled=True)`.
3. Dentro do controller:
   - `ConversionService.create_conversion_task()` valida o arquivo de entrada
     (`validate_input_file`), o caminho de saída (`validate_output_path`, sem permitir
     sobrescrita), o formato de saída (`validate_output_format`) e espaço em disco
     (`validate_disk_space`, mínimo `MIN_DISK_SPACE_GB` = 10 GB — diverge de `config.json`,
     ver `docs/decisoes.md`).
   - Gera um `ConversionTask` com `task_id = uuid4()`.
   - `ConversionStateManager.add_to_queue(task)` — adiciona numa `PriorityQueue` em memória,
     emite sinal `job_queued` e `state_changed`.
   - `ConversionRepository.insert()` grava uma linha em `conversions` com `state="queued"`
     (este registro **não é mais atualizado depois** — ver `docs/backlog.md`).
4. `QueueWorker` (rodando em thread própria desde que `MainWindow` foi criada) está esperando em
   `ConversionStateManager.condition`. É notificado por `add_to_queue`, acorda, confere se há
   vaga no `QThreadPool` (limite `MAX_CONCURRENT_CONVERSIONS` = 2, constante Python — não lê
   `config.json`, ver `docs/decisoes.md`) e chama `state_manager.get_next_task()`.
5. Cria um `ConversionWorker` (QRunnable) para a tarefa e despacha no `QThreadPool`.
6. `ConversionWorker.run()` chama `ConversionService.start_conversion()`:
   - Se GPU habilitada e disponível, pega parâmetros de aceleração (`GPUService`).
   - `FFmpegService.convert()` monta o comando `ffmpeg` e executa via `subprocess.Popen`.
     - Tenta "Smart Stream Copy" (evita reencode se codec de origem já é compatível e não há
       mudança de resolução).
     - Lê `stderr` linha a linha para extrair progresso (regex `time=HH:MM:SS.ms`), emite
       callback de progresso com throttle (máx. ~10 updates/s, só se progresso avançou ≥0.5%).
     - Um watchdog thread mata o processo (`terminate` → `kill` se necessário) e apaga o arquivo
       de saída parcial se `cancel_event` for sinalizado.
     - Se a conversão falhar e o arquivo for `.dav`, tenta um comando de fallback mais tolerante
       (`-err_detect ignore_err`, `libx264` `ultrafast`, `crf 28`).
7. Progresso é emitido via sinal Qt `progress_updated(task_id, progress)` do worker →
   `QueueWorker._start_task` conecta esse sinal a `state_manager.update_progress` →
   `ConversionStateManager` reemite `progress_updated` → `MainWindow._on_task_progress` →
   `ConversionPage.update_task_progress` atualiza o widget `QueueListItem` correspondente.
8. Ao concluir (`conversion_completed(task_id, success, message)`):
   - Sucesso → `QueueWorker._on_worker_completed` → `state_manager.mark_completed()` → emite
     `job_completed` → `NotificationService` mostra toast + notificação de bandeja.
   - Falha → `mark_failed()`, que tem **retry automático** (até `max_retries`, padrão 3,
     reenfileirando a tarefa) antes de desistir e emitir `job_failed`.
9. **Gap confirmado**: o registro de histórico em `conversions` nunca reflete `completed`/
   `failed`/`progress` final — fica congelado em `state="queued"`. A UI mostra o estado correto
   porque lê do `ConversionStateManager` em memória, não do banco; mas o Dashboard/Histórico
   (`DashboardController` → `ConversionRepository.get_all/get_by_state`) lê do banco, então
   mostra dados incorretos. Ver `docs/backlog.md`.

## Fluxo de cancelamento

`ConversionPage._on_cancel_requested(task_id)` → `ConversionController.cancel_conversion(task_id)`
→ `ConversionStateManager.mark_cancelled(task_id)` → emite `job_canceled` → `QueueWorker`
(conectado a esse sinal desde `__init__`) chama `cancel_task(task_id)` → seta
`ConversionWorker.cancel_event` → o watchdog do `FFmpegService` detecta e mata o processo FFmpeg.

## Fluxo de pausa

`QueueListItem` emite `pause_requested`, mas `ConversionPage._on_pause_requested` é um método
vazio (`pass`) — **a pausa não está conectada na UI**, apesar de toda a infraestrutura de
pausa existir (`ConversionStateManager.mark_paused/resume_task`, `QueueWorker.pause_task`,
`ConversionWorker.pause/resume`, `FFmpegService` respeitando `pause_event` com busy-wait). Ver
`docs/backlog.md`.

## Fluxo de configurações

`SettingsPage` → `SettingsController.get_settings()/save_settings()` →
`SettingsRepository` (tabela `settings`, linha única). Separadamente, presets persistidos via
`SettingsController.get_all_presets()/save_preset()` → tabela `presets`. Nenhum desses dados
realimenta `ConversionPage` (que usa seus próprios presets hardcoded) nem
`MAX_CONCURRENT_CONVERSIONS` do `QueueWorker` (que usa a constante Python, não o valor salvo em
`settings.max_concurrent_conversions`).
