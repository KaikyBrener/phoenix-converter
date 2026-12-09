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
   - Inicializa `DatabaseManager()` (conecta ao SQLite, faz o backup e roda as migrações; ver
     `docs/banco.md`) e recupera conversões interrompidas por uma queda
     (`recover_interrupted_conversions`).
   - Limpa arquivos temporários antigos (`cleanup_temp_files`, retenção de
     `TEMP_FILE_RETENTION_DAYS` = 1 dia, constante em `app/utils/constants.py`).
3. Mostra splash screen simples.
4. Cria `MainWindow` (que por sua vez cria `ConversionStateManager`, inicia `QueueWorker`, cria
   as 4 páginas e `NotificationService`).
5. `app.exec()` — loop de eventos Qt.

Argumentos que não abrem a janela: `--selftest [arquivo]` (autoteste) e `--restore-db <backup>`
(restaura o banco; resultado numa caixa de mensagem).

## Fluxo de conversão (do clique até o arquivo final)

1. Usuário está em `ConversionPage`, adiciona arquivos (drag&drop ou diálogo), escolhe
   formato/pasta de saída e um preset visual (`PresetCard` — ids fixos no próprio widget, não
   persistidos).
2. Clica **"Iniciar Conversão"** → `_start_conversion_batch()`:
   - Valida pasta de saída.
   - Reserva o destino de cada arquivo (`reserve_output_path`): sufixo `(1)`, `(2)`, ... livre no
     disco **e** entre os destinos já prometidos a tarefas ativas da fila e aos arquivos anteriores
     do mesmo lote (`ConversionController.get_active_output_paths`).
   - Lê a opção de GPU das Configurações (`SettingsController`, padrão ligada).
   - Chama `ConversionController.create_and_queue_conversion(input_path, output_path,
     output_format, preset=..., fps=30, resolution="original", gpu_enabled=<configuração>)`.
3. Dentro do controller:
   - `ConversionService.create_conversion_task()` valida o arquivo de entrada
     (`validate_input_file`), o caminho de saída (`validate_output_path`, sem permitir
     sobrescrita), o formato de saída (`validate_output_format`) e espaço em disco
     (`validate_disk_space` com `required_disk_gb`: 2 GB (`MIN_DISK_SPACE_GB`) ou o tamanho da
     entrada + 10 %, o que for maior).
   - Recusa um destino já reservado por outra tarefa ativa.
   - Gera um `ConversionTask` com `task_id = uuid4()`.
   - `ConversionRepository.insert()` grava uma linha em `conversions` com `state="queued"` (antes
     de enfileirar, para que os sinais seguintes sempre encontrem a linha).
   - `ConversionStateManager.add_to_queue(task)` — adiciona numa `PriorityQueue` em memória,
     emite sinal `job_queued` e `state_changed`.
4. `QueueWorker` (rodando em thread própria desde que `MainWindow` foi criada) está esperando em
   `ConversionStateManager.condition`. É notificado por `add_to_queue`, acorda, confere se há
   vaga no `QThreadPool` (limite `MAX_CONCURRENT_CONVERSIONS` = 2, constante em `app/utils/constants.py`) e chama `state_manager.get_next_task()`.
5. Cria um `ConversionWorker` (QRunnable) para a tarefa e despacha no `QThreadPool`.
6. `ConversionWorker.run()` chama `ConversionService.start_conversion()`:
   - Se GPU habilitada e disponível, pega parâmetros de aceleração (`GPUService`).
   - `FFmpegService.convert()` recusa começar se o arquivo de saída já existe (os comandos usam
     `-y` só para os fallbacks substituírem a saída da tentativa anterior), monta o comando
     `ffmpeg` e executa via `subprocess.Popen`.
     - Tenta "Smart Stream Copy" (evita reencode se codec de origem já é compatível e não há
       mudança de resolução).
     - Lê `stderr` linha a linha para extrair progresso (regex `time=HH:MM:SS.ms`), emite
       callback de progresso com throttle (máx. ~10 updates/s, só se progresso avançou ≥0.5%).
     - Um watchdog thread (sempre ativo) mata o processo (`terminate` → `kill`) se
       `cancel_event` for sinalizado, suspende/retoma na pausa e mata o FFmpeg que fica
       `FFMPEG_STALL_TIMEOUT` (300 s) sem nenhuma saída fora de uma pausa.
     - Se a conversão falhar e o arquivo for `.dav`, tenta um comando de fallback mais tolerante
       (`-err_detect ignore_err`, `libx264` `ultrafast`, `crf 28`). Nenhum fallback roda após
       cancelamento ou falha permanente (`is_permanent_failure`: timeout, disco cheio — "No space
       left on device" —, destino existente, entrada ausente).
     - Em qualquer falha, a saída parcial criada pela conversão é apagada.
7. Progresso é emitido via sinal Qt `progress_updated(task_id, progress)` do worker →
   `QueueWorker._start_task` conecta esse sinal a `state_manager.update_progress` →
   `ConversionStateManager` reemite `progress_updated` → `MainWindow._on_task_progress` →
   `ConversionPage.update_task_progress` atualiza o widget `QueueListItem` correspondente.
8. Ao concluir (`conversion_completed(task_id, success, message)`):
   - Sucesso → `QueueWorker._on_worker_completed` → `state_manager.mark_completed()` → emite
     `job_completed` → `NotificationService` mostra toast + notificação de bandeja.
   - Falha → `mark_failed()`, que tem **retry automático** (até `max_retries`, padrão 3,
     reenfileirando a tarefa) antes de desistir e emitir `job_failed`. Falhas permanentes usam
     `force_fail` e não são repetidas.
   - O progresso fica em `QueueItem.progress` (100 ao concluir), lido por
     `ConversionController.get_conversion_status()`.
   - Quando a fila atinge `MAX_QUEUE_CAPACITY` (1.000), `clear_completed()` remove os itens
     finalizados (`completed`/`failed`/`cancelled`) antes de recusar tarefas novas.
9. **Histórico**: `ConversionController` escuta `job_started`, `job_completed`, `job_failed` e
   `job_canceled` do `ConversionStateManager` e atualiza a linha em `conversions`
   (`processing`/`completed`/`failed`/`cancelled`, `start_time`, `end_time`, `progress`,
   `error_message`, `file_size_output`). O Dashboard (`DashboardController`) lê esse banco.
   Retries reenfileirados e pausas não geram linha nova nem estado próprio no banco.

## Fluxo de cancelamento

`ConversionPage._on_cancel_requested(task_id)` → `ConversionController.cancel_conversion(task_id)`
→ `ConversionStateManager.mark_cancelled(task_id)` → emite `job_canceled` → `QueueWorker`
(conectado a esse sinal desde `__init__`) chama `cancel_task(task_id)` → seta
`ConversionWorker.cancel_event` → o watchdog do `FFmpegService` detecta e mata o processo FFmpeg.
Uma tarefa cancelada **não** é reenfileirada (`mark_failed` ignora itens `cancelled`) e uma tarefa
cancelada enquanto espera na fila é descartada por `get_next_task()`.

## Fluxo de encerramento (fechar a janela)

`MainWindow.closeEvent`: se houver tarefas não finalizadas, pergunta "cancelar e sair?" (padrão
"Não"). Ao confirmar, `MainWindow.shutdown()`:
1. `ConversionStateManager.shutdown()` deixa de aceitar tarefas e cancela todas as pendentes pelo
   mesmo caminho do botão Cancelar (o histórico vira `cancelled`, os workers matam o FFmpeg e
   apagam o parcial);
2. `QueueWorker.stop(10 s)` encerra o scheduler e espera o `QThreadPool`;
3. `kill_child_ffmpeg_processes()` mata qualquer FFmpeg filho que ainda reste.

Se o processo morrer sem passar por aqui (queda de energia, travamento), a recuperação da
inicialização marca as conversões como interrompidas.

## Fluxo de pausa

`QueueListItem.pause_requested` → `ConversionPage._on_pause_requested` (alterna) →
`ConversionController.pause_conversion/resume_conversion` → `ConversionStateManager.mark_paused`
(só aceita tarefas `processing`) / `resume_task` → sinais `job_paused` / `job_resumed` →
`QueueWorker.pause_task/resume_task` → `ConversionWorker.pause/resume` (`pause_event`). O watchdog
do `FFmpegService` suspende/retoma o processo do FFmpeg de verdade (`psutil`) e acorda o processo
antes de encerrá-lo se a tarefa for cancelada durante a pausa.

## Fluxo de configurações

`SettingsPage` → `SettingsController.get_settings()/save_settings()` →
`SettingsRepository` (tabela `settings`, linha única). Só `gpu_enabled` tem efeito: é lida por
`ConversionPage` a cada lote. As demais opções ficam desabilitadas na tela ("ainda não
disponível"): `MAX_CONCURRENT_CONVERSIONS` continua sendo a constante, e não há tema, idioma,
verificação de atualizações ou nível de log configuráveis. Presets persistidos via
`SettingsController.get_all_presets()/save_preset()` → tabela `presets` não realimentam
`ConversionPage` (que usa seus próprios presets hardcoded).
