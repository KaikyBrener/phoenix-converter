# Build e Execução

## Requisitos confirmados

- Python 3.12+ (só para rodar do código-fonte/gerar o build; o `.exe` gerado não precisa de Python).
  Windows: instale do python.org marcando "Add python.exe to PATH" e use `py -m pip` (o `pip` solto
  costuma não estar no PATH). Não há checagem de versão em runtime.
- FFmpeg + FFprobe — **checados em runtime** em `main.py` (`check_ffmpeg_available`); se ausentes,
  a aplicação recusa abrir. Ordem de busca (`app/utils/paths.py`): pasta `ffmpeg/` do bundle, pasta
  `ffmpeg/` ao lado do executável, `vendor/ffmpeg/` do projeto e por fim o PATH do sistema.
- Dependências de execução em `requirements.txt` (`PySide6`, `psutil`, `loguru`); ferramentas de
  teste/build/qualidade em `requirements-dev.txt` (`pytest`, `pytest-cov`, `PyInstaller`, `black`,
  `flake8`, `mypy`, `pylint`). Versões com faixa (`>=`), testadas com PySide6 6.12, PyInstaller 6.22.

## Rodar em desenvolvimento

```bash
python -m pip install -r requirements.txt     # Windows: py -m pip ...
python main.py                                # Windows: py main.py
```

Confirmado em `main.py`: a aplicação adiciona a raiz do projeto ao `sys.path` automaticamente,
então não é necessário configurar `PYTHONPATH` manualmente (apesar de `INSTALLATION.md` antigo
sugerir isso como solução de troubleshooting).

## Empacotar (PyInstaller)

Windows (recomendado): um script faz tudo (venv, dependências, FFmpeg, testes, build, autoteste).

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1 -SampleDav C:\caminho\arquivo.dav
```

Manual (qualquer SO): coloque `ffmpeg` e `ffprobe` em `vendor/ffmpeg/` (pasta ignorada pelo git;
o script baixa o build "essentials" do gyan.dev) e rode `pyinstaller pyinstaller.spec --noconfirm --clean`.

Conteúdo do `pyinstaller.spec` (validado com um build real em Linux):
- Build **one-folder** (`dist/PHOENIX_Converter/`): o `.spec` antigo misturava one-file e one-folder e
  o PyInstaller falhava com `Resource ... is not a valid file`. Sem UPX (corrompe DLLs do Qt e
  dispara falsos positivos de antivírus).
- `datas`: `app/ui/themes`, `app/assets`. `binaries`: `vendor/ffmpeg/ffmpeg(.exe)` e `ffprobe(.exe)`
  vão para `ffmpeg/` dentro do bundle (`_internal/ffmpeg/`), de onde `app/utils/paths.py` os usa
  **antes** do PATH. O app empacotado não precisa de FFmpeg instalado.
- `hiddenimports` coleta só submódulos de `loguru`.
- Ícone: `app/assets/icons/app.ico` **se existir**; senão o executável sai sem ícone.
- Nome do executável/pasta de saída: `PHOENIX_Converter`.

### Onde o app grava dados

| Execução | Banco, logs e temporários |
|---|---|
| Código-fonte (`python main.py`) | pasta do projeto (`phoenix.db`, `logs/`, `temp/`) |
| Empacotado, Windows | `%LOCALAPPDATA%\PHOENIX Converter\` |
| Empacotado, macOS / Linux | `~/Library/Application Support/PHOENIX Converter/` / `~/.local/share/phoenix-converter/` |

Nada é gravado dentro da pasta de instalação (que pode ser somente leitura, como `Program Files`).

### Autoteste (`--selftest`)

```powershell
dist\PHOENIX_Converter\PHOENIX_Converter.exe --selftest [arquivo.dav]
```

Sem abrir a interface, verifica ambiente, pastas graváveis, FFmpeg embutido, GPU (testa de fato
cada encoder `h264/hevc_nvenc/qsv/amf`), banco e **conversões reais** (DAV com áudio G.711 e nome com
acento por remux e por re-encode, e na GPU se houver). Com um arquivo, converte-o e mostra modo e
tempo. O relatório é gravado em `selftest.txt` na pasta de dados (o exe não tem console) e o
código de saída é 0 só se tudo passou.

### Roteiro de teste manual no Windows

1. Rodar `scripts\build_windows.ps1 -SampleDav <seu.dav>` e conferir `RESULTADO: TUDO OK`.
2. Copiar `dist\PHOENIX_Converter` para um caminho sem permissão de escrita (ex.: `C:\Program Files\`)
   e abrir o app: deve abrir normalmente e gravar em `%LOCALAPPDATA%\PHOENIX Converter\`.
3. Abrir em um PC **sem FFmpeg instalado**: deve abrir (usa o embutido).
4. Converter um `.dav` pela interface: nenhuma janela de console deve piscar; abrir o MP4 no player.
5. Pausar e retomar uma conversão longa (no Gerenciador de Tarefas o `ffmpeg.exe` fica com CPU 0
   enquanto pausado); cancelar durante a pausa.
6. Conferir a aba Histórico: estados `completed`/`failed`/`cancelled` corretos.
7. Máquina com GPU: o `selftest.txt` lista os encoders funcionais; o log (`logs\phoenix.log`)
   mostra `Encoder de GPU em uso`.
8. Pasta/arquivo com acento e espaço (ex.: `Gravações câmera\vídeo ação.dav`).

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
