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
   `h264` **e** `hevc` para MP4 independentemente do codec de destino pedido (`hvc1` tag no
   HEVC); áudio é copiado se compatível com MP4, senão só o áudio é recodificado para AAC
   (G.711 de DVR). Se o remux falhar ou gerar duração divergente do original (>10%), cai
   automaticamente para re-encode. Para outros containers vale a regra antiga (mesmo codec
   de origem e destino). Antes, `.dav` sem timestamps abortava a cópia e sempre recodificava
   (51,6 s contra 0,25 s num arquivo de teste de 2 min, 4 núcleos, sem GPU).
   Num DAV real Dahua (`dhav`, H.264, `start_time` = timestamp Unix, não `N/A`) o código antigo
   já fazia cópia; remux de 9 min leva ~0,4 s contra ~100 s de re-encode.

> Casos em que não há evidência de intenção deliberada (ex.: dois sistemas de presets não
> conectados, classes de fila nunca instanciadas) não entram aqui como "decisão" — estão
> registrados como pendência em `docs/backlog.md`, que também reúne as dúvidas que esta
> auditoria não pôde confirmar por leitura estática.

## Divergências registradas

| Tema | Documentação antiga diz | Código real |
|---|---|---|
| Versão | `1.0.0` (config.json, CHANGELOG.md, main.py) | Sidebar da UI mostra `v2.0.0 Pro` hardcoded |
| Estrutura de pastas | `PROJECT_STRUCTURE.md` lista ~40 arquivos que não existem (`base_controller.py`, `preset_model.py`, `favorite_repository.py`, `queue_page.py`, `history_page.py`, `dark_theme.qss`, pasta `docs/` com API.md etc.) | Ver `docs/estrutura.md` para a árvore real |
| Schema do banco | `conversions` com colunas `input_file`, `output_file`, `status` | Colunas reais: `input_path`, `output_path`, `state`, + ~15 colunas adicionais (ver `docs/banco.md`) |
| Espaço mínimo em disco | `config.json`/docs antigos citam 2 GB | Constante Python `MIN_DISK_SPACE_GB = 10` é o valor realmente aplicado (`config.json` não é lido) |
| Retenção de temporários | `config.json`/`PROJECT_STRUCTURE.md` citam 7 dias | Constante Python `TEMP_FILE_RETENTION_DAYS = 1` é o valor realmente aplicado |
| Variáveis de ambiente | `PROJECT_STRUCTURE.md` lista `PHOENIX_DEBUG`, `PHOENIX_CONFIG`, `PHOENIX_LOG_LEVEL`, `PHOENIX_TEMP_DIR` | Nenhuma é lida pelo código |
| `config.json` | Documentado como arquivo de configuração central, editável pelo usuário | Nunca é carregado/lido por nenhum módulo em `app/` ou `main.py` — é só um arquivo incluído no bundle do PyInstaller (`datas`) |
| Sidebar / navegação | `PROJECT_STRUCTURE.md` lista páginas `queue_page.py`, `history_page.py`, `about_page.py`, `help_page.py` | Só existem 4 páginas: `home_page`, `conversion_page`, `dashboard_page` (faz o papel de histórico), `settings_page` |
| Dependências | `requirements.txt` lista `opencv-python`, `pydantic`, `numpy` como parte do stack | Nenhum import dessas bibliotecas foi encontrado em `app/` |
| Testes | `README.md`/`BUILD.md` sugerem `pytest --cov=app tests/` como fluxo normal | Existe 1 arquivo de teste com 1 caso, cobrindo um único componente de UI |
| Build | `BUILD.md`/`INSTALLATION.md` citam nomes de spec diferentes (`pyinstaller.spec` vs `phoenix.spec`) | Arquivo real: `pyinstaller.spec`, e referencia um ícone (`app/assets/icons/app.ico`) que não existe |

Pendências derivadas dessas divergências (avaliar, corrigir ou confirmar) estão em
`docs/backlog.md`, não repetidas aqui.
