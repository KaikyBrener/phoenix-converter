# Backlog — Débitos Técnicos e Pendências

Todos os itens abaixo foram confirmados por leitura do código-fonte real (não são hipóteses).

## Resolvidos na auditoria de produção (2026-12-09)

Cada item tem testes; detalhes e justificativas em `docs/decisoes.md`.

- **Colisão de nomes de saída** — o lote reserva os destinos (disco + tarefas ativas da fila,
  `reserve_output_path`), o controller recusa destino já reservado e o `FFmpegService` nunca
  começa sobre arquivo existente. `tests/test_output_collision.py`.
- **Testes abriam o `phoenix.db` real** — fixture `autouse` `isolated_database` em `conftest.py`.
- **Fechar a janela durante conversões** — `MainWindow.closeEvent` pergunta, cancela pelo caminho
  normal, aguarda workers/pool (10 s) e mata FFmpeg filho remanescente. Corrigido também o notify
  perdido em `QueueWorker.stop()`. `tests/test_shutdown.py`.
- **Timeout inefetivo** — o watchdog encerra o FFmpeg após `FFMPEG_STALL_TIMEOUT` (300 s) sem
  saída (pausa não conta). Saídas parciais de falha/cancelamento/timeout são apagadas.
  `tests/test_ffmpeg_timeout.py`.
- **Retentativas inúteis** — timeout, disco cheio, destino existente e entrada ausente não passam
  pelos fallbacks nem pelos retries (`is_permanent_failure`). `tests/test_permanent_failures.py`.
- **Espaço em disco** — exige 2 GB ou o tamanho da entrada + 10 %; "No space left on device"
  vira erro claro de disco cheio.
- **Fila enchia com itens finalizados** — `clear_completed()` remove todos os estados terminais e
  roda quando a fila atinge 1.000 itens. `tests/test_queue_capacity.py`.
- **Progresso** — `QueueItem.progress` guarda o valor real; `get_conversion_status()` o devolve.
- **Configurações sem efeito** — GPU passou a valer; as demais ficam desabilitadas ("ainda não
  disponível"). `tests/test_settings_effect.py`.
- **Conversões interrompidas por queda** — na inicialização viram `failed` ("Interrompida") e o
  parcial é apagado (`app/database/recovery.py`). `tests/test_recovery.py`.
- **Banco** — migrações atômicas, banco de versão mais nova recusado, backup consistente a cada
  início (`backups/`, 5 mais recentes) e `--restore-db`. `tests/test_database_backup_migrations.py`.
- **Build** — dependências travadas com hash (`requirements-lock.txt`), PySide6 ≥ 6.9.3 (CVEs do
  Qt SVG), FFmpeg 8.1 com SHA-256 conferido, licenças de terceiros no pacote, instalador Inno
  Setup, versão no `.exe`, CI e release no GitHub Actions.

## Resolvidos em 2026-12-03

- **`ConversionController.get_queue_status()`** — `ConversionStateManager.get_queue_status()`
  passou a existir (teste em `tests/test_conversion_controller.py`).
- **Histórico de conversões** — `ConversionController` agora atualiza a linha de `conversions`
  a cada sinal do `StateManager` (`processing` → `completed`/`failed`/`cancelled`, com
  `start_time`, `end_time`, `progress`, `error_message` e `file_size_output`). Dashboard e
  relatório de falhas passam a refletir o resultado real. Testes: `tests/test_conversion_history.py`.
- **Pausa/retomada** — botão do `QueueListItem` alterna Pausar/Retomar. O `FFmpegService`
  agora suspende o processo de verdade (`psutil`), em vez de só parar de ler o stderr, e
  `job_resumed` chega ao `ConversionWorker`. Só tarefas em `processing` podem ser pausadas.
  Testes: `tests/test_pause_resume.py`, `tests/test_pause_ui.py`.
- **Cancelar → fila de novo** — o worker reporta cancelamento como falha e `mark_failed`
  recolocava a tarefa na fila (retry). Agora `mark_failed` ignora tarefas `cancelled`.
- **Cancelar na fila não cancelava** — a tarefa continuava no `PriorityQueue` e rodava.
  `get_next_task` agora pula itens que não estão `queued`.
- **Cancelar durante pausa travava** o loop de leitura do FFmpeg para sempre (busy-wait sem
  checar cancelamento). O loop foi removido; o watchdog acorda o processo antes de encerrá-lo.

## Divergências resolvidas (2026-12-03)

- Versão única `2.0.0` (`app.__version__`); espaço mínimo em disco 2 GB; `config.json` removido;
  dependências `opencv-python`/`pydantic`/`numpy` removidas; arquivo vazio `main` removido; docs
  antigos (`README`, `BUILD`, `INSTALLATION`, `QUICK_START`, `PROJECT_STRUCTURE`) alinhados ao
  código. Detalhes em `docs/decisoes.md`.

## Produção / Windows

Build, testes, `--selftest` e instalador rodam em `windows-latest` no CI a cada push. **Ainda não
validado em hardware real**: GPU NVIDIA/Intel/AMD, telas com escala alta (DPI), instalação e
desinstalação em um Windows limpo, arquivos muito grandes. Use o roteiro de `docs/build.md`.

- **Assinatura de código**: o workflow assina se os secrets do certificado existirem; sem
  certificado, o instalador sai sem assinatura e o SmartScreen avisa.
- **Atualização automática**: não existe; versões novas saem na página de Releases e o instalador
  novo atualiza o anterior mantendo o histórico.
- **Código-fonte do FFmpeg (GPL v3)**: `THIRD_PARTY_NOTICES.md` aponta o commit-fonte; para a
  conformidade mais segura, publicar também o código-fonte correspondente junto da release.
- **Fechar a janela** com conversões ativas bloqueia a interface por até 10 s enquanto os workers
  terminam.
- **Duas instâncias do app** abertas ao mesmo tempo compartilham o banco: a segunda marcaria como
  "Interrompida" as conversões em andamento da primeira (a primeira corrige o estado ao terminar).

## Bugs latentes

4. **Sem ícone do aplicativo.** O `.spec` usa `app/assets/icons/app.ico` se existir; hoje não existe,
   então o executável sai sem ícone (basta adicionar o `.ico` e refazer o build).

## Código morto (definido mas nunca instanciado em runtime)

5. `app/services/queue_service.py` (`QueueService`) — duplica lógica de
   `ConversionStateManager`, sem sinais Qt, nunca instanciado fora do próprio módulo.
6. `app/controllers/queue_controller.py` (`QueueController`) — só aparece em
   `app/controllers/__init__.py`.
7. `app/repositories/queue_repository.py` (`QueueRepository`) — cria e mantém a tabela `queue`
   no banco, mas não é instanciado; a tabela fica sempre vazia.
8. `app/ui/components/progress_card.py` (`ProgressCard`) e
   `app/ui/components/status_badge.py` (`StatusBadge`) — exportados em
   `components/__init__.py`, não importados por nenhuma `page`.
9. `app/workers/progress_worker.py` (`ProgressWorker`, `QThread`) — não referenciado fora do
   próprio pacote.
10. Tabela `favorites` no banco — sem model, repository ou controller associado.

## Duplicação de criação de schema

14. Tabelas `conversions`, `queue` e `settings`/`presets` são criadas tanto por
    `app/database/migrations.py` quanto pelo `__init__` de cada Repository
    correspondente, com definições de coluna não totalmente idênticas entre os dois lugares
    (ex.: `migrations.py` define `DEFAULT`s para `settings`, os Repositories não). Não causa
    erro hoje (ambos usam `CREATE TABLE IF NOT EXISTS`), mas é uma fonte de confusão/futuro bug
    se alguém alterar um lado sem alterar o outro.

## Configurações salvas mas não aplicadas

17. `ConversionPage` envia `fps=30` fixo para toda conversão (nenhum campo da tela define isso).
    O `FFmpegService` passou a ignorar esse valor quando ele é maior que a taxa da origem, mas o
    ideal é a tela não forçar taxa nenhuma a menos que o usuário peça.


16. Configurações sem efeito estão desabilitadas na tela (concorrência, limpeza automática,
    metadados, tema, idioma, atualizações, nível de log). Ligar cada uma ao app quando a função
    existir.

## Dois sistemas de presets não conectados

15. Presets salvos no banco (`SettingsRepository`/`SettingsController`, editáveis) não são os
    mesmos presets exibidos como cartões clicáveis em `ConversionPage` (lista hardcoded no
    próprio widget). Avaliar se a intenção é unificar os dois.

## Dúvidas que não podem ser confirmadas por leitura estática

- Se o build PyInstaller real falha ou não por causa do ícone ausente.
- Se a detecção/aceleração de GPU funciona corretamente em hardware NVIDIA/Intel/AMD real.
- Se existe algum motivo deliberado (ex.: migração em andamento, decisão de produto) para manter
  `QueueService`/`QueueController`/`QueueRepository` no código mesmo sem uso — não há
  comentário, commit message ou documento que explique a intenção.
