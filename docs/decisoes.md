# Decisões Arquiteturais e Divergências Documentação×Código

Regra aplicada: quando a documentação antiga (`README.md`, `PROJECT_STRUCTURE.md`, `BUILD.md`,
`INSTALLATION.md`, `QUICK_START.md`, `CHANGELOG.md`, `REFACTORING_PLAN.md`) diverge do código,
**o código é o estado atual**. Esta página registra essas divergências para rastreabilidade —
os documentos antigos **não foram apagados**.

## Decisões arquiteturais confirmadas (pelo código)

1. **Fila ativa em memória, não persistida.** `ConversionStateManager` guarda a fila numa
   `PriorityQueue`/`dict` em processo. Existe uma tabela `queue` no banco e um
   `QueueRepository` completo, mas não são usados — a decisão efetiva (ainda que não
   documentada explicitamente em nenhum lugar) foi não persistir a fila entre reinícios.
2. **Scheduler reativo por `threading.Condition`, não por polling.** `QueueWorker` espera em
   `ConversionStateManager.condition` e só processa quando notificado por
   `add_to_queue`/`mark_completed`/etc. Isso substitui o polling citado em
   `app/utils/constants.py` (`QUEUE_CHECK_INTERVAL`), que não é mais usado dessa forma.
3. **Retry automático com classificação de erro.** `FFmpegService` prefixa mensagens de erro de
   corrupção com `"CORRUPTION_DETECTED|"`; `ConversionStateManager.mark_failed` detecta esse
   prefixo e troca o codec/preset da tarefa para um fallback mais tolerante antes de tentar de
   novo (até `max_retries`).
4. **Smart Stream Copy (remux).** `FFmpegService.convert()` evita reencode do vídeo quando o
   codec de origem já é compatível e não há mudança de resolução. Para `.dav` (DVR), copia
   o vídeo **somente quando o codec de origem é o pedido** (`hvc1` tag quando a saída é HEVC);
   áudio é copiado se compatível com MP4, senão só o áudio é recodificado para AAC (G.711 de DVR).
   Um `.dav` em H.265 chegou a ser copiado mesmo com H.264 pedido: gerava um MP4 que o Windows
   recusa sem o codec HEVC pago (R$ 3,45 na Store). Playback venceu velocidade — esses arquivos
   agora são recodificados. Se o remux falhar ou gerar duração divergente do original (>10%), cai
   automaticamente para re-encode. Para outros containers vale a regra antiga (mesmo codec
   de origem e destino). Antes, `.dav` sem timestamps abortava a cópia e sempre recodificava
   (51,6 s contra 0,25 s num arquivo de teste de 2 min, 4 núcleos, sem GPU).
   Num DAV real Dahua (`dhav`, H.264, `start_time` = timestamp Unix, não `N/A`) o código antigo
   já fazia cópia; remux de 9 min leva ~0,4 s contra ~100 s de re-encode.
5. **Fila não persistida, mas sem linhas órfãs** (auditoria de produção, 2026-12-09). Em vez de
   reativar `QueueRepository`, a inicialização marca como `failed` ("interrompida") o que ficou
   ativo no histórico após uma queda e apaga a saída parcial. O usuário reenfileira; nenhuma
   conversão é retomada sozinha.
6. **Falhas permanentes não são repetidas.** Timeout de FFmpeg sem saída, disco cheio, destino já
   existente e entrada ausente usam `force_fail` (`is_permanent_failure`); os demais erros seguem
   com o retry de até 3 tentativas.
7. **Opções de Configurações sem efeito ficam desabilitadas** ("ainda não disponível") em vez de
   implementadas agora; só a GPU é aplicada. Evita prometer comportamento que o código não tem.
8. **Banco: backup antes das migrações e migrações atômicas.** Até 5 backups pela API do SQLite
   em `backups/`; cada migração roda numa transação e um banco de versão mais nova é recusado.
   Restauração por `--restore-db`, sem UI dedicada.
9. **Build reprodutível sem nova ferramenta de projeto**: `requirements-lock.txt` (gerado com
   `uv pip compile`, instalado com `pip --require-hashes`) e FFmpeg por versão + SHA-256, em vez de
   Poetry/pyproject. Instalador Inno Setup por usuário (sem admin), para não exigir elevação.

> Casos em que não há evidência de intenção deliberada (ex.: dois sistemas de presets não
> conectados, classes de fila nunca instanciadas) não entram aqui como "decisão" — estão
> registrados como pendência em `docs/backlog.md`, que também reúne as dúvidas que esta
> auditoria não pôde confirmar por leitura estática.

## Divergências documentação×código — todas resolvidas

Cada divergência foi resolvida alinhando a fonte errada à decisão tomada (versão, disco mínimo e
`config.json` foram decididos pelo dono do projeto em 2026-12-03). Resolvidas com teste quando
possível (`tests/test_project_consistency.py`).

| Tema | Antes | Resolução |
|---|---|---|
| Versão | `1.0.0` em config.json/CHANGELOG/main.py/`app.__version__`; `v2.0.0 Pro` hardcoded na sidebar | **2.0.0**, fonte única `app.__version__`; sidebar, log de startup, `main.py` e CHANGELOG concordam |
| Espaço mínimo em disco | Docs/config.json: 2 GB; código: 10 GB | **2 GB** (`MIN_DISK_SPACE_GB = 2`) |
| Retenção de temporários | Docs/config.json: 7 dias; código: 1 dia | Código vence: **1 dia**; docs corrigidos |
| `config.json` | Documentado como configuração central, nunca lido | **Removido** (arquivo, `datas` do PyInstaller, docs). Configuração em `app/utils/constants.py` |
| Dependências | `opencv-python`, `pydantic`, `numpy` declaradas, nunca importadas | **Removidas** do `requirements.txt` (teste confere declaradas ⇔ importadas) |
| Variáveis de ambiente `PHOENIX_*` | Documentadas em `PROJECT_STRUCTURE.md`, nunca lidas | Removidas da documentação |
| Estrutura de pastas | `PROJECT_STRUCTURE.md` listava ~40 arquivos inexistentes e uma pasta `docs/` com `API.md` etc. | `PROJECT_STRUCTURE.md` reescrito com a árvore real |
| Sidebar / navegação | Páginas `queue_page`, `history_page`, `about_page`, `help_page` | Docs descrevem as 4 reais: Início, Converter, Histórico (`dashboard_page`), Configurações |
| Presets nas docs | YouTube, Instagram, Portátil, HQ | Docs descrevem os cartões reais: Média, Alta, Baixa, CFTV/Vigilância, Personalizado |
| Schema do banco | `input_file`/`output_file`/`status` | `docs/banco.md` descreve o schema real (`input_path`/`output_path`/`state` + demais colunas) |
| Testes | `pytest --cov=app` como fluxo normal com 1 teste | Suíte real documentada em `docs/testes.md` (`QT_QPA_PLATFORM=offscreen pytest`) |
| Build | `phoenix.spec` vs `pyinstaller.spec` | Todos os docs usam `pyinstaller.spec` (o arquivo real) |
| Arquivo vazio `main` na raiz | Resíduo acidental | Removido |

Divergências que seguem **abertas** por exigirem decisão de produto (ícone do app, unificação dos
dois sistemas de presets, código morto) estão em `docs/backlog.md`.
