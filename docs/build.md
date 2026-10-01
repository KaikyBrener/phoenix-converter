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
- `datas` inclui `app/ui/themes`, `app/assets`, `config.json`.
- `hiddenimports` coleta submódulos de `PySide6`, `cv2`, `loguru`, `pydantic`.
- Ícone do executável: `app/assets/icons/app.ico` — **este arquivo não existe no repositório**
  (`app/assets/icons/` está vazio). O build do PyInstaller provavelmente falha ou gera o
  executável sem ícone, dependendo da versão do PyInstaller. Não testado nesta auditoria.
- Nome do executável/pasta de saída: `PHOENIX_Converter`.

Os documentos antigos (`README.md`, `BUILD.md`, `INSTALLATION.md`) mencionam variações
divergentes entre si para o nome do arquivo spec (`pyinstaller.spec` vs `phoenix.spec`) — o
arquivo real no repositório se chama `pyinstaller.spec`.

## Variáveis de ambiente

`PROJECT_STRUCTURE.md` (documento antigo) lista `PHOENIX_DEBUG`, `PHOENIX_CONFIG`,
`PHOENIX_LOG_LEVEL`, `PHOENIX_TEMP_DIR` como suportadas. **Nenhuma dessas variáveis é lida em
nenhum lugar do código** (`app/`, `main.py`) — busca por `os.environ`/`os.getenv` não encontrou
uso delas. Tratar como não implementado.

## Linha de comando / testes / lint

Comandos documentados em `README.md`/`BUILD.md` e consistentes com o que está em
`requirements.txt` (ferramentas presentes como dependências de dev):

```bash
pytest tests/
pytest --cov=app tests/
flake8 app/
mypy app/
pylint app/
black app/ main.py
```

Não há arquivo de configuração (`pytest.ini`, `setup.cfg`, `pyproject.toml`, `.flake8`) no
repositório — essas ferramentas rodariam com configuração padrão.
