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
- O build de produção **não** usa as faixas: instala `requirements-lock.txt` (versões exatas e
  hashes, gerado de `requirements-build.in`) com `pip install --require-hashes`. Para atualizar:

  ```bash
  uv pip compile requirements-build.in --python-platform windows --python-version 3.12 \
      --generate-hashes -o requirements-lock.txt
  pip-audit -r requirements-lock.txt
  ```

## Rodar em desenvolvimento

```bash
python -m pip install -r requirements.txt     # Windows: py -m pip ...
python main.py                                # Windows: py main.py
```

Confirmado em `main.py`: a aplicação adiciona a raiz do projeto ao `sys.path` automaticamente,
então não é necessário configurar `PYTHONPATH` manualmente (apesar de `INSTALLATION.md` antigo
sugerir isso como solução de troubleshooting).

## Empacotar (PyInstaller)

Windows (recomendado): um script faz tudo, em 6 etapas: venv e dependências do lock; FFmpeg;
testes; PyInstaller; autoteste; instalador (se o Inno Setup 6 estiver instalado).

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1 -SampleDav C:\caminho\arquivo.dav
```

Parâmetros: `-SkipTests`, `-RequireInstaller` (falha se o ISCC não existir), `-ReleaseLabel`
(rótulo do instalador, ex. `2.0.0-rc.1`), `-CertificatePath` (assina exe e instalador com
`signtool`; senão saem sem assinatura), `-FfmpegVersion`/`-FfmpegSha256`.

Python: o script usa o Python 3.12 (`py -3.12` ou o `python` do PATH, se for 3.12), a versão para
a qual o lock foi gerado; outra versão 3.12+ só entra, com aviso, se não houver 3.12.

FFmpeg: o script baixa a versão **fixada** (`8.1`, build "essentials" do gyan.dev, URL
versionada, primeiro do espelho oficial no GitHub, `GyanD/codexffmpeg`, depois do site, que já
respondeu 503 por horas; tenta de novo com espera), confere o SHA-256 e falha se não bater; copia `ffmpeg.exe`, `ffprobe.exe`, `LICENSE`
e grava `VERSION` em `vendor/ffmpeg/`. **Não suba para o FFmpeg 9.x** sem rever a GPU: ele usa a
API 13.1 do NVENC, que exige driver NVIDIA 610+, e as GTX 900/1000 ficaram no driver 580 — nelas o
app cairia sempre para a CPU (confirmado numa GTX 960 com driver 582.66: 9.1 falha, 8.1 funciona). Para trocar de versão, atualize os dois parâmetros e
`THIRD_PARTY_NOTICES.md` (o FFmpeg embutido é GPL v3: quem distribui deve oferecer o código-fonte
correspondente).

Manual (qualquer SO): coloque `ffmpeg` e `ffprobe` em `vendor/ffmpeg/` (pasta ignorada pelo git)
e rode `pyinstaller pyinstaller.spec --noconfirm --clean`.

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
- `LICENSE` e `THIRD_PARTY_NOTICES.md` vão junto; no Windows o `.exe` recebe version resource
  (versão de `app/__init__.py`).

### Instalador (Inno Setup)

`installer/phoenix_converter.iss` (precisa do Inno Setup 6; o script o chama na etapa 6) gera
`dist\installer\PHOENIX_Converter_Setup_<versão>.exe` e um `.sha256` ao lado. Instalação por
usuário (sem admin) em `%LOCALAPPDATA%\Programs\PHOENIX Converter`, atalho no Menu Iniciar
(opcional na área de trabalho), em português. O `AppId` é fixo: **não mude**, senão as
atualizações deixam de substituir a instalação anterior. O desinstalador pergunta se deve apagar
os dados (`%LOCALAPPDATA%\PHOENIX Converter`: banco, backups, logs); em desinstalação silenciosa
os dados são mantidos. O `.iss` precisa ficar em UTF-8 com BOM e CRLF (`.gitattributes`).

### CI e releases

- `.github/workflows/ci.yml`: a cada push/PR roda `build_windows.ps1 -RequireInstaller` em
  `windows-latest` e publica o instalador como artefato. Se falhar, as últimas linhas do log viram
  uma anotação "Falha no build" no check-run.
- `.github/workflows/release.yml`: um push de tag `v*` confere que a tag bate com `__version__`,
  gera o instalador e cria a GitHub Release com o `.exe`, o `.sha256` e as notas (primeira seção
  do `CHANGELOG.md`). Tags com sufixo (`v2.0.0-rc.1`) saem como **pré-release**.
- Assinatura: se os secrets `WINDOWS_CERT_PFX_BASE64` (PFX em base64) e `WINDOWS_CERT_PASSWORD`
  existirem, exe e instalador são assinados; senão a release avisa que não há assinatura (o
  Windows SmartScreen mostra "Editor desconhecido").

Publicar uma versão: atualizar `__version__` e o `CHANGELOG.md`, fazer merge na `main` e

```bash
git tag v2.0.0-rc.1 && git push origin v2.0.0-rc.1
```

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
9. Instalador: instalar sem admin, abrir pelo Menu Iniciar, instalar a mesma versão de novo por
   cima (deve substituir), desinstalar respondendo "Não" (dados ficam) e depois "Sim" (pasta de
   dados some).
10. Fechar a janela com uma conversão em andamento: confirma, cancela e nenhum `ffmpeg.exe` fica
    no Gerenciador de Tarefas. Matar o app pelo Gerenciador no meio de uma conversão e reabrir: o
    histórico mostra a conversão como falha ("interrompida") e o arquivo parcial foi apagado.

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
