# Build e Execução

## Requisitos confirmados

- Python 3.12+ (declarado em `requirements.txt` e `main.py`; não há checagem de versão em
  runtime).
- FFmpeg + FFprobe no PATH — **checado em runtime** em `main.py` (`check_ffmpeg_available`);
  se ausente, a aplicação recusa abrir.
- Dependências em `requirements.txt`: `PySide6==6.7.0`, `opencv-python==4.9.0.80`,
  `psutil==5.9.8`, `loguru==0.7.2`, `pydantic==2.6.4`, `numpy==1.26.4`, mais ferramentas de
  dev/build (`pytest`, `pytest-cov`, `black`, `flake8`, `mypy`, `pylint`, `PyInstaller`, `wheel`,
  `setuptools`).
  - `opencv-python`, `pydantic` e `numpy` **não têm nenhum import correspondente em `app/`**
    (confirmado por busca). Ver `docs/backlog.md`.

## Rodar em desenvolvimento

```bash
pip install -r requirements.txt
python main.py
```

Confirmado em `main.py`: a aplicação adiciona a raiz do projeto ao `sys.path` automaticamente,
então não é necessário configurar `PYTHONPATH` manualmente (apesar de `INSTALLATION.md` antigo
sugerir isso como solução de troubleshooting).

## Empacotar (PyInstaller)

Arquivo real: `pyinstaller.spec` (confirmado existir na raiz).

```bash
pyinstaller pyinstaller.spec
```

Conteúdo confirmado do spec:
- Ponto de entrada: `main.py`.
- `datas` inclui `app/ui/themes` e `app/assets`.
- `hiddenimports` coleta só submódulos de `loguru` (PySide6 é resolvido pelos hooks do PyInstaller).
- Ícone do executável: `app/assets/icons/app.ico` — **este arquivo não existe no repositório**
  (`app/assets/icons/` está vazio). O build do PyInstaller provavelmente falha ou gera o
  executável sem ícone, dependendo da versão do PyInstaller. Não testado nesta auditoria.
- Nome do executável/pasta de saída: `PHOENIX_Converter`.

Todos os documentos usam o nome real do arquivo: `pyinstaller.spec`.

## Variáveis de ambiente

O código não lê nenhuma variável de ambiente `PHOENIX_*` (nem `os.environ`/`os.getenv` para
configuração). Não há arquivo de configuração externo: valores fixos estão em
`app/utils/constants.py`.

## Linha de comando / testes / lint

Comandos documentados em `README.md`/`BUILD.md` e consistentes com o que está em
`requirements.txt` (ferramentas presentes como dependências de dev):

```bash
QT_QPA_PLATFORM=offscreen pytest tests/
QT_QPA_PLATFORM=offscreen pytest --cov=app tests/
flake8 app/
mypy app/
pylint app/
black app/ main.py
```

Não há arquivo de configuração (`pytest.ini`, `setup.cfg`, `pyproject.toml`, `.flake8`) no
repositório — essas ferramentas rodariam com configuração padrão.
