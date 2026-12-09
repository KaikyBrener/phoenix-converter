# Banco de Dados

SQLite, arquivo `phoenix.db` na pasta de dados (`DATABASE_DIR = DATA_DIR` em
`app/utils/constants.py`: a pasta do projeto ao rodar do código-fonte,
`%LOCALAPPDATA%\PHOENIX Converter\` no app empacotado). Conexão singleton (`DatabaseManager`),
modo `WAL`, `synchronous=NORMAL`, `cache_size=10000` (`app/database/database_manager.py`).

## Inicialização, backup e restauração

Ordem em `DatabaseManager._initialize_connection()` e `main.py`:

1. **Backup** (`app/database/backup.py::startup_backup`): se o banco já tem dados, uma cópia
   consistente vai para `backups/phoenix-<data>.db` com a API de backup do SQLite (correta mesmo
   com o `-wal` aberto, ao contrário de copiar o arquivo). Mantém os 5 mais recentes
   (`DATABASE_BACKUPS_KEPT`). Falha de backup só gera aviso no log.
2. **Migrações** (`run_migrations`): cada migração roda numa transação junto com o registro em
   `migrations`; se falhar, é desfeita e o app não abre. Um banco com migrações que esta versão
   não conhece (criado por uma versão mais nova) é recusado.
3. **Recuperação** (`app/database/recovery.py`, chamada por `main.py`): linhas `queued`/
   `processing`/`paused` deixadas por uma queda viram `failed` com
   `error_message = "Interrompida: ..."`, e o arquivo de saída das que estavam em andamento é
   apagado (seguro porque a conversão nunca começa sobre arquivo existente).

Restauração: `PHOENIX_Converter.exe --restore-db <backup.db>` (com o app fechado) valida o
arquivo (`integrity_check` e tabela `migrations`), guarda o banco atual em
`backups/antes-de-restaurar-<data>.db` e copia o backup pela API do SQLite.

**Evolução do schema**: o schema não mudou desde a 1.0.0. Para mudar, acrescente ao fim de
`MIGRATIONS` (em `migrations.py`) uma função nova (ex.: `006_...` com `ALTER TABLE`), nunca
renomeie nem remova as existentes, e escreva um teste que abre um banco antigo (veja
`tests/test_database_backup_migrations.py`).

Existem **duas rotinas de criação de schema independentes** que podem divergir:

1. `app/database/migrations.py::run_migrations()` — aplica a lista `MIGRATIONS` pendente, via
   tabela `migrations`, chamada por `DatabaseManager._initialize_connection()`.
2. Cada Repository também chama `CREATE TABLE IF NOT EXISTS` no seu próprio `__init__`
   (`ConversionRepository._create_table`, `QueueRepository._create_table`,
   `SettingsRepository._create_tables`). Isso é redundante com as migrations, mas não é
   necessariamente incorreto porque `CREATE TABLE IF NOT EXISTS` é idempotente — exceto que as
   definições de coluna **não são idênticas** entre os dois lugares (ver abaixo).

## Tabelas confirmadas

### `conversions` (histórico de conversões)

Definida em `migrations.py::create_conversions_table` e novamente (com texto levemente
diferente, mas colunas equivalentes) em `ConversionRepository._create_table`.

| Coluna | Tipo |
|---|---|
| id | INTEGER PK AUTOINCREMENT |
| input_path | TEXT NOT NULL |
| output_path | TEXT NOT NULL |
| output_format | TEXT NOT NULL |
| video_codec | TEXT |
| audio_codec | TEXT |
| bitrate_video | TEXT |
| bitrate_audio | TEXT |
| fps | INTEGER |
| resolution | TEXT |
| state | TEXT |
| progress | REAL |
| duration_seconds | REAL |
| file_size_input | INTEGER |
| file_size_output | INTEGER |
| start_time | TIMESTAMP |
| end_time | TIMESTAMP |
| error_message | TEXT |
| created_at | TIMESTAMP DEFAULT CURRENT_TIMESTAMP |
| updated_at | TIMESTAMP DEFAULT CURRENT_TIMESTAMP |

Uso real: `ConversionController.create_and_queue_conversion()` insere uma linha com
`state="queued"` ao enfileirar e `ConversionRepository.update()` a atualiza a cada mudança de
estado (`processing`, `completed`, `failed`, `cancelled`) a partir dos sinais do
`ConversionStateManager` (ver `docs/fluxos.md`).

### `settings` (configurações da aplicação)

Definida em `migrations.py::create_settings_table` (com `DEFAULT`s) e novamente em
`SettingsRepository._create_tables` (sem `DEFAULT`s — apenas tipos). Lida/escrita por
`SettingsRepository.get_settings()` / `save_settings()`, usada por `SettingsController` e
`SettingsPage`. Linha única (lógica de "update WHERE id = 1" em `save_settings`).

### `queue` (fila persistida)

Definida em `migrations.py::create_queue_table` e em `QueueRepository._create_table`. A tabela
existe no banco, mas **`QueueRepository` nunca é instanciado** em nenhum ponto do código além do
próprio módulo e do `__init__.py` de export — ou seja, a tabela é criada mas fica sempre vazia
em runtime normal. A fila real de conversão vive em memória, em
`ConversionStateManager._queue_dict` (processo), e não é persistida.

### `presets` (predefinições de conversão)

Definida em `migrations.py::create_presets_table` (com 4 presets padrão inseridos via
`INSERT OR IGNORE`: YouTube, Instagram, Portátil, Alta Qualidade) e novamente, com colunas
ligeiramente diferentes, em `SettingsRepository._create_tables` (sem os `INSERT`s padrão).
**Usada de fato** via `SettingsRepository.get_preset/get_all_presets/save_preset` e
`SettingsController`. Importante: a UI de conversão (`ConversionPage`) usa uma lista de presets
**hardcoded no próprio widget** (`presets_data` em `conversion_page.py`, com ids
`medium/high/low/cctv/custom`) — não lê a tabela `presets` do banco. Ou seja, existem dois
conjuntos de "presets" não conectados entre si: os salvos no banco (editáveis via
`SettingsController.save_preset`) e os exibidos como cards na tela de conversão.

### `favorites`

Definida apenas em `migrations.py::create_favorites_table` (FK para `conversions.id`).
**Nenhum model, repository ou controller lê/escreve essa tabela.** É schema morto.

### `migrations` (controle interno)

Tabela de controle criada por `run_migrations()` para registrar quais migrations já rodaram
(`id`, `name` UNIQUE, `applied_at`).

## Divergência com documentação antiga

`PROJECT_STRUCTURE.md` documenta um schema simplificado (`conversions.input_file`,
`output_file`, `status`, sem as demais colunas) que não corresponde às colunas reais
(`input_path`, `output_path`, `state`, mais ~15 colunas adicionais). Ver `docs/decisoes.md`.
