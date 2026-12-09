# Componentes de terceiros

O PHOENIX Converter é distribuído sob a licença MIT (veja `LICENSE`). O executável e o instalador
para Windows incluem os componentes abaixo, cada um sob a sua própria licença.

## FFmpeg 9.1 (build "essentials" de www.gyan.dev)

- Arquivos: `ffmpeg\ffmpeg.exe`, `ffmpeg\ffprobe.exe`, na pasta do programa.
- Licença: **GPL v3**. O texto completo está em `ffmpeg\LICENSE`; a configuração do build e as
  bibliotecas incluídas estão em `ffmpeg\README.txt`.
- Código-fonte correspondente: FFmpeg no commit
  [74e4393595](https://github.com/FFmpeg/FFmpeg/commit/74e4393595), com as bibliotecas e a
  configuração listadas em `ffmpeg\README.txt`. O pacote binário usado é
  `https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.1-essentials_build.zip`
  (SHA-256 `b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd`).
- O FFmpeg roda como um programa separado, chamado pelo PHOENIX Converter na linha de comando; ele
  não é ligado ao código do aplicativo.

## Qt for Python (PySide6) e Qt 6

- Licença: **LGPL v3**. As bibliotecas do Qt ficam como DLLs separadas na pasta do programa
  (build "one-folder") e podem ser substituídas por outras versões compatíveis.
- Código-fonte: https://code.qt.io e https://download.qt.io/official_releases/QtForPython/

## Python

- Licença: Python Software Foundation License. https://www.python.org/

## Bibliotecas Python

| Pacote | Licença |
|---|---|
| psutil | BSD 3-Clause |
| loguru | MIT |
| colorama | BSD 3-Clause |
| win32-setctime | MIT |

## PyInstaller (carregador do executável)

- Licença: GPL v2 com exceção para o bootloader, que permite distribuir programas gerados com ele
  sob qualquer licença. https://pyinstaller.org/en/stable/license.html
