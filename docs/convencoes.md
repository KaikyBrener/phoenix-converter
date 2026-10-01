# Convenções Observadas no Código

Estas são convenções **observadas por inspeção do código real**, não extraídas dos documentos
antigos (que descrevem convenções aspiracionais nem sempre seguidas).

## Nomenclatura

- Classes: `PascalCase` (`ConversionTask`, `QueueWorker`, `FFmpegService`) — seguido de forma
  consistente.
- Funções/métodos: `snake_case` — seguido de forma consistente.
- Constantes: `UPPER_SNAKE_CASE` em `app/utils/constants.py` — seguido.
- Métodos/atributos "privados" por convenção: prefixo `_` (não há enforcement de verdade, é
  Python comum). Ex.: `_queue_dict`, `_create_table`.

## Estrutura de classes de serviço/singleton

Padrão repetido em `DatabaseManager`, `ConversionStateManager`, `NotificationService`,
`LoggingService`, `ConversionService`, `FFmpegService`, `GPUService`:

```python
class Foo:
    _instance: Optional['Foo'] = None

    def __new__(cls) -> 'Foo':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._already_initialized_flag:
            return
        ...
```

Nem todas as implementações guardam o "flag de já inicializado" (`QueueService`, por exemplo,
reatribui estado em todo `__init__`, então na prática não é um singleton funcional mesmo
reusando a mesma instância de objeto).

## Modelos de dados

`@dataclass` para todos os modelos de domínio (`app/models/`), com métodos `to_dict()`/
`to_json()` manuais (não há serialização automática via Pydantic, apesar de `pydantic` estar
nas dependências — ver `docs/backlog.md`).

## Tratamento de erros

- Hierarquia de exceções customizadas em `app/utils/exceptions.py`, todas derivando de
  `PhoenixException`, cada uma com um `error_code` textual.
- Funções de validação (`app/utils/validators.py`) retornam `Tuple[bool, str]`
  (`is_valid, message`) em vez de levantar exceção na maioria dos casos — exceto
  `validate_file_extension` e `validate_output_format`, que levantam `FileValidationException`
  quando `strict=True`.
- Repositories levantam `DatabaseException` encapsulando `sqlite3.Error`.
- Services/Controllers tendem a capturar exceções amplamente (`except Exception as e`) e
  logar + retornar um valor de fallback (`{}`, `[]`, `False`) em vez de propagar. Exceção:
  `ConversionController.create_and_queue_conversion` propaga `ConversionException`.

## Logging

- `LoggingService.get_logger()` (um `loguru.logger` compartilhado) é injetado como atributo de
  classe (`_logger = LoggingService.get_logger()`) na maioria dos services/controllers —
  avaliado uma vez na definição da classe, não por instância.
- Mensagens de log estão predominantemente em português.

## Qt / threading

- Comunicação entre threads de trabalho e a UI é feita exclusivamente via `Signal`/`Slot` do
  Qt — não há acesso direto a widgets fora da thread principal.
- Mistura de dois mecanismos de concorrência: `QThreadPool` + `QRunnable` (conversões
  individuais) e uma `threading.Thread` Python simples com `threading.Condition` (o scheduler
  `QueueWorker._scheduler_loop`). Não é usado `QThread` para o scheduler, apesar de existir uma
  classe `QThread` não utilizada (`ProgressWorker`) no mesmo pacote.

## Internacionalização

Não há camada de i18n (nem `gettext`, nem arquivos `.ts/.qm`, nem dicionário de strings). Textos
em português estão hardcoded diretamente nos widgets e mensagens de log.
