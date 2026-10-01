# Backlog — Débitos Técnicos e Pendências

Todos os itens abaixo foram confirmados por leitura do código-fonte real (não são hipóteses).

## Bugs latentes

1. **`ConversionController.get_queue_status()` chama um método que não existe.**
   `app/controllers/conversion_controller.py:100` chama
   `self._state_manager.get_queue_status()`, mas `ConversionStateManager`
   (`app/services/state_manager.py`) não define esse método (só tem `broadcast_state()`,
   `get_all_items()`, etc.). `QueueController` (classe diferente, não usada pela UI) tem um
   comentário reconhecendo exatamente esse gap ("StateManager doesn't have a direct return
   get_queue_status method now"). Chamar `ConversionController.get_queue_status()` hoje
   resultaria em `AttributeError`. **Não é chamado por nenhuma tela atualmente**, então o bug é
   latente, não ativo — mas vai estourar se alguém conectar essa chamada.

2. **Histórico de conversões nunca é atualizado após a inserção inicial.**
   `ConversionController.create_and_queue_conversion()` insere uma linha em `conversions` com
   `state="queued"`. Não há nenhuma chamada a `ConversionRepository.update()` em todo o
   código-fonte. Resultado: `DashboardController.get_statistics()`,
   `get_recent_conversions()`, `get_failure_report()` sempre leem registros congelados em
   `"queued"`, nunca refletindo sucesso/falha real. A tela de Dashboard/Histórico está, na
   prática, mostrando dados incorretos para qualquer conversão que já tenha sido concluída.

3. **Pausa de conversão não está conectada na UI.** `ConversionPage._on_pause_requested` é
   `pass`. Toda a infraestrutura de pausa (`ConversionStateManager.mark_paused/resume_task`,
   `QueueWorker.pause_task`, `ConversionWorker.pause/resume`, `FFmpegService` respeitando
   `pause_event`) existe e funciona, mas o botão de pausa na UI (`QueueListItem`,
   `pause_requested`) não dispara nada.

4. **Ícone referenciado no build não existe.** `pyinstaller.spec` referencia
   `app/assets/icons/app.ico`; a pasta `app/assets/icons/` está vazia no repositório.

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
11. Arquivo vazio `main` (0 bytes) na raiz do repositório — parece resíduo acidental (talvez de
    um redirecionamento de saída `python main.py > main`). Não referenciado por nada.

## Dependências declaradas e não usadas

12. `pydantic`, `numpy`, `opencv-python` em `requirements.txt` sem nenhum import correspondente
    em `app/`. Avaliar se são necessárias ou se podem ser removidas (reduz superfície de
    instalação e tamanho do build PyInstaller).

## Configuração órfã

13. `config.json` não é lido por nenhum código em `app/` nem em `main.py`. Os valores que
    "parecem" vir dele (ex.: `max_concurrent`, `gpu_enabled`, formatos permitidos) são na
    verdade hardcoded como constantes Python em `app/utils/constants.py`, que em alguns casos
    têm valores diferentes dos do JSON (ex.: espaço mínimo em disco: JSON diz 2 GB, constante
    Python aplica 10 GB; retenção de temporários: JSON diz implícito em dias diferentes do que a
    constante usa). Avaliar se a intenção é algum dia ler `config.json` em runtime, ou se o
    arquivo deveria ser removido/for apenas um artefato de empacotamento.

## Duplicação de criação de schema

14. Tabelas `conversions`, `queue` e `settings`/`presets` são criadas tanto por
    `app/database/migrations.py` quanto pelo `__init__` de cada Repository
    correspondente, com definições de coluna não totalmente idênticas entre os dois lugares
    (ex.: `migrations.py` define `DEFAULT`s para `settings`, os Repositories não). Não causa
    erro hoje (ambos usam `CREATE TABLE IF NOT EXISTS`), mas é uma fonte de confusão/futuro bug
    se alguém alterar um lado sem alterar o outro.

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
- Qual das duas fontes de "versão" (`1.0.0` vs `v2.0.0 Pro`) é a correta para fins de release.
