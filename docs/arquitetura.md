# Arquitetura

## Camadas (como documentado nos arquivos antigos, e confirmadas no código)

```
UI (pages/components) → Controllers → Services → Repositories → Database (SQLite)
```

Essa divisão existe na organização de pastas (`app/controllers`, `app/services`,
`app/repositories`, `app/database`), mas **nem todo controller/service/repository está
efetivamente conectado** ao restante da aplicação — ver seção "Componentes mortos" abaixo.

## Caminho ativo real de uma conversão

Confirmado seguindo as instanciações em `app/ui/main_window.py` e as conexões de sinal:

```
MainWindow
 └─ instancia ConversionStateManager (singleton)
 └─ instancia e inicia QueueWorker (thread Python, não QThread)
      └─ QueueWorker roda um _scheduler_loop() que espera em
         ConversionStateManager.condition (threading.Condition)
      └─ quando há vaga no QThreadPool (limite = MAX_CONCURRENT_CONVERSIONS),
         pega a próxima tarefa com state_manager.get_next_task()
      └─ cria um ConversionWorker (QRunnable) e despacha no QThreadPool global
           └─ ConversionWorker.run() chama ConversionService.start_conversion()
                └─ ConversionService usa FFmpegService.convert() (subprocess ffmpeg)
                └─ GPUService fornece parâmetros de aceleração se disponível
           └─ emite progress_updated / conversion_completed / conversion_failed
      └─ QueueWorker conecta esses sinais de volta ao ConversionStateManager
         (mark_completed / mark_failed)
 └─ ConversionPage.add_to_queue chama
    ConversionController.create_and_queue_conversion()
      └─ ConversionController usa ConversionService (cria o ConversionTask) +
         ConversionStateManager.add_to_queue() (entra na fila ativa) +
         ConversionRepository.insert() (grava um registro de histórico no SQLite)
 └─ ConversionStateManager emite sinais Qt (state_changed, job_completed, ...)
    que MainWindow e NotificationService escutam para atualizar UI e notificar o usuário
```

### Componentes confirmados como "vivos" (instanciados e conectados)

- `app/ui/main_window.py` — orquestra tudo.
- `app/services/state_manager.py` (`ConversionStateManager`) — fonte única de verdade da fila
  ativa em memória. Singleton real (`__new__` + `_initialized`).
- `app/workers/queue_worker.py` (`QueueWorker`) — scheduler reativo baseado em
  `threading.Condition`, não QThread. Usa `QThreadPool.globalInstance()` com
  `setMaxThreadCount(MAX_CONCURRENT_CONVERSIONS)`.
- `app/workers/conversion_worker.py` (`ConversionWorker`, `QRunnable`) — executa uma conversão.
- `app/services/conversion_service.py`, `app/services/ffmpeg_service.py`,
  `app/services/gpu_service.py` — motor de conversão.
- `app/controllers/conversion_controller.py` — ponte entre `ConversionPage` e o motor/fila.
- `app/controllers/dashboard_controller.py` + `app/repositories/conversion_repository.py` —
  leitura de estatísticas/histórico (somente leitura — ver `docs/backlog.md` sobre o `insert`
  sem `update`).
- `app/controllers/settings_controller.py` + `app/repositories/settings_repository.py` —
  configurações e presets de conversão persistidos (CRUD completo, incluindo presets).
- `app/services/notification_service.py` — toasts in-app + bandeja do sistema, escuta sinais do
  `ConversionStateManager`.

### Componentes definidos no código mas não usados em runtime ("código morto")

Confirmado por busca: nenhuma instanciação encontrada fora do próprio módulo/`__init__.py`.

- `app/services/queue_service.py` (`QueueService`) — duplica a lógica de fila do
  `ConversionStateManager`, mas de forma mais simples (sem `Signal` Qt, sem `PriorityQueue`
  compartilhada com UI). Nunca instanciado.
- `app/controllers/queue_controller.py` (`QueueController`) — só exportado em
  `app/controllers/__init__.py`, nunca instanciado por nenhuma página.
- `app/repositories/queue_repository.py` (`QueueRepository`) — cria a tabela `queue` e tem CRUD
  completo, mas nunca é instanciado; a fila em memória (`ConversionStateManager`) não é
  persistida em disco, então a fila **não sobrevive a um reinício** da aplicação (as linhas do
  histórico que ficaram ativas são marcadas como interrompidas por `app/database/recovery.py`).

Essas três classes parecem ser uma geração mais antiga da fila de conversão, substituída pelo
trio `ConversionStateManager` + `QueueWorker` + `ConversionWorker` sem remoção do código antigo.

## Padrões usados (confirmados no código)

- **Singleton via `__new__`**: `DatabaseManager`, `ConversionStateManager`, `NotificationService`,
  `LoggingService`, `ConversionService`, `FFmpegService`, `GPUService`, `QueueService` (este
  último não é realmente singleton efetivo — reinicializa estado em `__init__` toda vez).
- **Qt Signals/Slots** para comunicação entre threads de trabalho e UI (nunca acesso direto a
  widgets de outra thread).
- **Dataclasses** para modelos de domínio (`ConversionTask`, `ConversionHistory`, `QueueItem`,
  `Settings`, `ConversionPreset`) em `app/models/`.
- **Repository pattern** simples (uma classe por tabela, SQL cru via `sqlite3`, sem ORM).
