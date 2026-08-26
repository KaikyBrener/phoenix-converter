# PHOENIX Converter - Guia de Instalação Completo

## Windows — Instalação para usuário final (recomendado)

A forma recomendada de instalar o PHOENIX Converter no Windows é pelo
instalador oficial (`PHOENIX_Converter_Setup_<versão>.exe`, gerado a partir
de `installer/phoenix_installer.iss`).

1. Baixe o instalador e execute-o.
2. Siga o assistente (cria atalho, item no menu Iniciar e desinstalador).
3. Abra o PHOENIX Converter pelo atalho criado.

**FFmpeg/FFprobe já vêm embarcados no instalador** — não é necessário
baixar, instalar ou adicionar nada ao PATH do sistema. Banco de dados,
logs, temporários e backups ficam em `%LOCALAPPDATA%\PHOENIX Converter\`.

As seções abaixo (pré-requisitos e "Instalação do FFmpeg") aplicam-se
apenas a quem vai **rodar ou compilar a partir do código-fonte**, não a
quem usa o instalador.

## Pré-requisitos do Sistema (desenvolvimento a partir do código-fonte)

### Windows 10/11
- Python 3.12 ou superior
- FFmpeg
- 4GB RAM mínimo (8GB recomendado)
- 2GB espaço livre em disco

### macOS 10.15+
- Python 3.12 ou superior
- Homebrew (opcional)
- FFmpeg
- 4GB RAM mínimo (8GB recomendado)
- 2GB espaço livre em disco

### Linux (Ubuntu 20.04+, Debian 11+, Fedora 35+)
- Python 3.12 ou superior
- FFmpeg
- 4GB RAM mínimo (8GB recomendado)
- 2GB espaço livre em disco

## Instalação do FFmpeg (apenas desenvolvimento/execução via código-fonte)

### Windows

1. **Baixar FFmpeg**
   - Acesse: https://ffmpeg.org/download.html
   - Selecione Windows builds
   - Baixe a versão "essentials"

2. **Extrair e Configurar**
   ```
   C:\ffmpeg\bin
   ```

3. **Adicionar ao PATH do Sistema**
   - Abrir: Configurações > Variáveis de Ambiente
   - Editar variável PATH
   - Adicionar: `C:\ffmpeg\bin`
   - Reiniciar o computador

4. **Verificar Instalação**
   ```bash
   ffmpeg -version
   ffprobe -version
   ```

### macOS

```bash
# Usando Homebrew (recomendado)
brew install ffmpeg

# Ou instalação manual
# Baixe em: https://ffmpeg.org/download.html
# Extraia e adicione ao PATH

# Verificar
ffmpeg -version
ffprobe -version
```

### Linux (Ubuntu/Debian)

```bash
# Atualizar índice de pacotes
sudo apt update

# Instalar FFmpeg
sudo apt install -y ffmpeg

# Verificar
ffmpeg -version
ffprobe -version
```

### Linux (Fedora)

```bash
# Instalar FFmpeg
sudo dnf install -y ffmpeg

# Verificar
ffmpeg -version
```

## Instalação do PHOENIX Converter

### 1. Clonar Repositório

```bash
git clone https://github.com/KaikyBrener/phoenix-converter.git
cd phoenix-converter
```

### 2. Criar Ambiente Virtual (Recomendado)

**Windows (PowerShell)**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (CMD)**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**macOS/Linux**
```bash
python3.12 -m venv venv
source venv/bin/activate
```

### 3. Instalar Dependências

```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

### 4. Verificar Instalação

```bash
# Verificar Python
python --version

# Verificar FFmpeg
ffmpeg -version

# Verificar dependências
pip list
```

## Execução

### Modo Desenvolvimento

```bash
# Com ambiente virtual ativado
python main.py
```

### Modo Produção (Executável)

#### Windows

1. **Build o executável**
   ```bash
   pyinstaller pyinstaller.spec
   ```

2. **Executar**
   ```bash
   .\dist\PHOENIX_Converter\PHOENIX_Converter.exe
   ```

#### macOS

1. **Build o aplicativo**
   ```bash
   pyinstaller pyinstaller.spec --onedir
   ```

2. **Executar**
   ```bash
   open dist/PHOENIX_Converter.app
   ```

#### Linux

1. **Build o binário**
   ```bash
   pyinstaller pyinstaller.spec
   ```

2. **Executar**
   ```bash
   ./dist/PHOENIX_Converter/PHOENIX_Converter
   ```

## Troubleshooting

### Erro: "FFmpeg not found"

**Se você usa o instalador oficial no Windows:** o FFmpeg já vem embarcado.
Esse erro indica instalação corrompida/incompleta — reinstale usando o
instalador oficial.

**Se você está rodando a partir do código-fonte (desenvolvimento):**
```bash
# Verificar instalação
ffmpeg -version

# Adicionar ao PATH (Windows)
set PATH=%PATH%;C:\ffmpeg\bin

# Adicionar ao PATH (Linux/macOS)
export PATH="/usr/local/bin:$PATH"
```

### Erro: "PySide6 ImportError"

**Solução:**
```bash
pip install --force-reinstall PySide6==6.7.0
```

### Erro: "Database locked"

**Solução:**
```bash
# Deletar arquivo de banco
rm phoenix.db

# Executar novamente
python main.py
```

### Erro: "No module named 'app'"

**Solução:**
```bash
# Verificar estrutura de pastas
ls -la

# Adicionar ao Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Executar novamente
python main.py
```

### Aplicação muito lenta

**Soluções:**
1. Fechar aplicações em background
2. Aumentar RAM disponível
3. Ativar aceleração GPU nas configurações
4. Reduzir qualidade de conversão

### GPU não detectada

**Soluções NVIDIA:**
```bash
# Verificar drivers
nvidia-smi

# Instalar NVIDIA CUDA (opcional para aceleração)
# https://developer.nvidia.com/cuda-downloads
```

**Soluções Intel:**
- Verificar drivers integrados
- Atualizar drivers de vídeo

**Soluções AMD:**
- Instalar drivers Radeon
- Verificar suporte a aceleração

## Configuração Pós-Instalação

### 1. Editar config.json

```json
{
  "conversion": {
    "gpu_enabled": true,
    "max_concurrent": 2
  }
}
```

### 2. Ajustar Diretórios

- Output padrão
- Localização de logs
- Diretório temporário

### 3. Configurar Presets

- YouTube (1080p, alta qualidade)
- Instagram (quadrado, otimizado)
- Portátil (baixa qualidade, menor arquivo)
- HQ (ultra alta qualidade)

## Próximos Passos

1. **Primeira Conversão**
   - Clique em "🎬 Converter"
   - Selecione arquivo de entrada
   - Configure saída
   - Clique em "Iniciar Conversão"

2. **Explorar Funcionalidades**
   - Dashboard: Estatísticas e histórico
   - Configurações: Ajustar comportamento
   - Presets: Usar conversões pré-configuradas

3. **Otimizar Performance**
   - Ativar GPU
   - Ajustar conversões simultâneas
   - Limpar histórico regularmente

## Desinstalação

### Windows

```powershell
# Deletar pasta do projeto
Remove-Item -Path "C:\caminho\phoenix-converter" -Recurse -Force
```

### macOS/Linux

```bash
# Deletar pasta do projeto
rm -rf ~/phoenix-converter

# Desativar ambiente virtual
deactivate
```

## Suporte

Para problemas ou dúvidas:
1. Verifique os logs em `logs/phoenix.log`
2. Consulte a documentação
3. Abra uma issue no repositório

## Referências

- [Python 3.12 Documentation](https://docs.python.org/3.12/)
- [PySide6 Documentation](https://doc.qt.io/qtforpython/)
- [FFmpeg Documentation](https://ffmpeg.org/documentation.html)
- [Qt Documentation](https://doc.qt.io/qt-6/)

## Onde ficam os dados da aplicação

Quando instalado via instalador oficial (Windows), o PHOENIX Converter
grava banco de dados, logs, temporários e backups em:

```
%LOCALAPPDATA%\PHOENIX Converter\
```

e não em `Program Files`, evitando problemas de permissão. Ao desinstalar/
atualizar pelo instalador, essa pasta **não é apagada** — seu histórico e
configurações são preservados entre versões.
