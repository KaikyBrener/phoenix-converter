# PHOENIX Converter — Índice do Projeto

Aplicação desktop (PySide6) para conversão de vídeo/áudio via FFmpeg, com fila de conversão
concorrente, histórico em SQLite e aceleração de GPU opcional.

> Esta documentação foi gerada a partir de **auditoria do código-fonte real** (2026-09-30), não
> do código-fonte idealizado. Onde a documentação antiga (`README.md`, `PROJECT_STRUCTURE.md`,
> etc.) divergia do código, o código venceu; as divergências foram então corrigidas e estão
> registradas, com a resolução de cada uma, em `docs/decisoes.md`.

## Como navegar

| Arquivo | Conteúdo |
|---|---|
| [docs/contexto.md](docs/contexto.md) | O que o projeto é, stack, estado geral |
| [docs/arquitetura.md](docs/arquitetura.md) | Camadas, fluxo de dados, componentes vivos vs. mortos |
| [docs/estrutura.md](docs/estrutura.md) | Árvore de arquivos real (não a idealizada) |
| [docs/banco.md](docs/banco.md) | Schema SQLite real, tabelas usadas e não usadas |
| [docs/fluxos.md](docs/fluxos.md) | Fluxo de conversão ponta-a-ponta, sinais Qt |
| [docs/build.md](docs/build.md) | Como instalar, rodar e empacotar (PyInstaller) |
| [docs/testes.md](docs/testes.md) | Cobertura de testes atual |
| [docs/convencoes.md](docs/convencoes.md) | Padrões de código observados no projeto |
| [docs/decisoes.md](docs/decisoes.md) | Decisões arquiteturais conhecidas + divergências doc×código |
| [docs/backlog.md](docs/backlog.md) | Débitos técnicos, bugs latentes, pendências |

## Regras para quem for editar este projeto

1. **Não existe `docs/API.md`, `ARCHITECTURE.md`, `FAQ.md` etc.** — apesar de `PROJECT_STRUCTURE.md`
   antigo mencionar essa pasta `docs/` com esse conteúdo, ela nunca existiu no repositório.
2. O **caminho ativo** de conversão é `MainWindow → QueueWorker → ConversionStateManager →
   ConversionWorker → FFmpegService`. `QueueService`, `QueueRepository` e `QueueController`
   existem no código mas **não são usados** por nenhuma tela (ver `docs/decisoes.md`).
3. A versão do produto é `2.0.0`, definida **só** em `app/__init__.py` (`__version__`); sidebar,
   log de inicialização, `main.py` e `CHANGELOG.md` devem concordar (há teste para isso). Não existe
   `config.json`: configuração fixa fica em `app/utils/constants.py` (disco livre exigido:
   2 GB ou o tamanho da entrada + 10 %, o que for maior; 2 conversões simultâneas; retenção de
   temporários 1 dia; timeout de FFmpeg sem saída 300 s; 5 backups do banco).
4. Histórico de conversões (tabela `conversions`) é inserido ao enfileirar e atualizado por
   `ConversionController` a cada sinal do `ConversionStateManager` (`processing`, `completed`,
   `failed`, `cancelled`). Estados `paused`/`queued` de retry não são gravados no banco. Na
   inicialização, `app/database/recovery.py` marca como `failed` as linhas que ficaram ativas por
   uma queda; antes das migrações, `app/database/backup.py` faz o backup do banco.
5. Antes de documentar algo como "existente", confirme no código (grep/leitura), não em
   `README.md`/`PROJECT_STRUCTURE.md` antigos — eles descrevem uma arquitetura mais completa
   (base_controller, preset_repository, docs/, favorite_model etc.) que nunca foi implementada.
6. Detalhes, exemplos de código e justificativas ficam nos arquivos de `docs/`. Este arquivo é
   só o índice.
7. O schema evolui só por migrações novas no fim de `MIGRATIONS` (`app/database/migrations.py`),
   sem `commit` dentro delas. Build de produção usa `requirements-lock.txt` e FFmpeg fixado por
   versão e hash (`scripts/build_windows.ps1`); ver `docs/build.md`.
