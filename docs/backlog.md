# Backlog — Débitos Técnicos e Pendências

Todos os itens abaixo foram confirmados por leitura do código-fonte real (não são hipóteses).

## Resolvidos nesta rodada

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

Validado em Linux com build real do PyInstaller (FFmpeg embutido, PATH zerado, dados na pasta do
usuário, `--selftest` OK). **Ainda não executado no Windows**: usar o roteiro de `docs/build.md`.

- Corrigido: `.spec` misturava one-file e one-folder (o build falhava); dados iam para a pasta de
  instalação; FFmpeg só no PATH; janela de console piscando em cada chamada do FFmpeg;
  decodificação de saída pela code page ANSI (quebra com acentos); detecção de GPU via `wmic`
  (ausente no Windows 11 recente) classificando placa AMD como Intel; encoder de GPU sempre HEVC
  e sem verificação (agora testa de fato `h264/hevc_nvenc|qsv|amf` e cai para CPU se falhar);
  opções `-async`/`-vsync` obsoletas; UPX.
- Não validado: FFmpeg 7.x/8.x (builds recentes do Windows) — só testei com o 6.1 do container;
  aceleração de GPU em hardware real; assinatura de código (sem assinatura, o SmartScreen avisa);
  instalador (hoje é uma pasta `.zip`-ável); atualização automática.
- Licença: builds do FFmpeg com x264 são GPL; ao distribuir, manter o `LICENSE` junto.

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


16. A tela **Configurações** grava `max_concurrent_conversions` e `gpu_enabled` no banco, mas nada
    os lê: `QueueWorker` usa a constante `MAX_CONCURRENT_CONVERSIONS` (2) e `ConversionPage` passa
    `gpu_enabled=True` fixo. Ligar os campos à fila/conversão, ou removê-los da tela.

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
