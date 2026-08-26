# PHOENIX Converter - Quick Start Guide

## 🚀 Início Rápido

### Usuário final (Windows)
Baixe e execute o instalador oficial (`PHOENIX_Converter_Setup_<versão>.exe`).
FFmpeg já vem embarcado — não instale nada separadamente, apenas abra o
atalho criado. Pule direto para "3️⃣ Primeira Conversão" abaixo.

### Desenvolvimento (a partir do código-fonte)

### Pré-requisitos
- Python 3.12+
- FFmpeg instalado e no PATH (necessário só para rodar via `python main.py`;
  builds empacotados via instalador já trazem o FFmpeg embarcado)

### 1️⃣ Clonar e Instalar

```bash
git clone https://github.com/KaikyBrener/phoenix-converter.git
cd phoenix-converter
pip install -r requirements.txt
```

### 2️⃣ Executar

```bash
python main.py
```

### 3️⃣ Primeira Conversão

1. Clique em **🎬 Converter** no sidebar
2. Clique em **Selecionar Arquivo**
3. Escolha seu vídeo (DAV, MP4, etc)
4. Configure a saída:
   - Local de saída
   - Formato (MP4, MKV, etc)
   - Qualidade
5. Clique em **Iniciar Conversão**
6. Acompanhe o progresso em tempo real

## ⚙️ Instalação do FFmpeg (apenas para rodar a partir do código-fonte)

### Windows
```bash
# Baixe em https://ffmpeg.org/download.html
# Extraia para C:\ffmpeg
# Adicione C:\ffmpeg\bin ao PATH do Windows
# Reinicie o computador
```

### macOS
```bash
brew install ffmpeg
```

### Linux
```bash
sudo apt install ffmpeg
```

## 📊 Interface Principal

```
┌─────────────────────────────────────────┐
│  PHOENIX Converter v1.0.0               │
├──────┬──────────────────────────────────┤
│      │                                  │
│ Home │  DASHBOARD                       │
│      │  • Arquivos processados: 42      │
│🎬Con-│  • Tempo total: 15h 32m          │
│vertedor│ • Espaço economizado: 2.5GB    │
│      │  • Taxa média: 45 Mbps           │
│📊Fila│                                  │
│      │  Conversões Recentes:            │
│📜Histórico│  ✓ video_01.dav → MP4      │
│      │  ✓ video_02.dav → MP4           │
│⚙️Config│  ⧗ video_03.dav (50%)         │
│      │                                  │
└──────┴──────────────────────────────────┘
```

## 🎯 Tarefas Comuns

### Converter Arquivo DAV para MP4
1. **Converter** → **Selecionar Arquivo** → DAV
2. **Saída**: MP4
3. **Qualidade**: Medium
4. **Iniciar**

### Converter em Lote
1. **Converter** → **Adicionar Múltiplos**
2. Selecione vários arquivos
3. Configure saída comum
4. **Processar Fila**

### Usar Presets
1. **Converter**
2. Clique em **Preset** no topo
3. Escolha: YouTube, Instagram, Portátil, HQ
4. Ajuste se necessário
5. **Iniciar**

### Ativar GPU
1. ⚙️ **Configurações**
2. Seção "Conversão"
3. Marque "Usar Aceleração GPU"
4. Selecione GPU disponível
5. **Salvar**

### Ver Histórico
1. 📜 **Histórico** no sidebar
2. Veja todas as conversões realizadas
3. Clique para detalhes
4. Exporte logs se necessário

### Ajustar Configurações
1. ⚙️ **Configurações**
2. Abas:
   - **Conversão**: Quality, presets, concurrent
   - **Tema**: Dark/Light, cores
   - **Avançado**: Logging, cleanup, GPU
3. **Salvar**

## 🎨 Tema Dark Premium

O aplicativo já vem com tema dark moderno:
- 🎨 Laranja neon (#FF6B35)
- ⚫ Preto fosco (#121212)
- ⚪ Texto branco puro
- 🎭 Transições suaves
- 🔲 Bordas arredondadas

## 📈 Dashboard

**Estatísticas Principais:**
- Total de conversões
- Tempo total processado
- Espaço economizado
- Taxa média de processamento
- Arquivos em fila

**Conversões Recentes:**
- Status (✓ Completo, ⧗ Em andamento, ✗ Erro)
- Arquivo origem
- Arquivo saída
- Tempo decorrido
- Taxa de processamento

## ⚡ Dicas de Performance

1. **GPU Enabled** - 2-5x mais rápido
2. **Conversões Simultâneas** - 2-4 recomendado
3. **Preset HQ** - Melhor qualidade, mais lento
4. **Preset Portátil** - Menor arquivo, mais rápido
5. **Cleanup Auto** - Libera espaço automaticamente

## 🔧 Troubleshooting Rápido

| Problema | Solução |
|----------|----------|
| FFmpeg not found | Se usa o instalador: reinstale (FFmpeg é embarcado). Se roda do código-fonte: instale FFmpeg, adicione ao PATH, reinicie |
| GPU not detected | Atualize drivers de vídeo |
| Muito lento | Ative GPU, reduza qualidade, feche apps |
| Database error | Delete phoenix.db, reinicie |
| Sem áudio | Verifique codec de áudio (AAC recomendado) |

## 📚 Próximos Passos

- Leia [INSTALLATION.md](INSTALLATION.md) para instalação detalhada
- Leia [README.md](README.md) para documentação completa
- Leia [BUILD.md](BUILD.md) para criar executável
- Leia [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) para arquitetura

## 🆘 Suporte

**Logs:** Veja `logs/phoenix.log`
**Erro?** Abra issue no GitHub com:
- Erro exato
- Arquivo de log
- Sistema operacional
- Versão Python

## 📝 Licença

MIT - Uso livre para projetos pessoais e comerciais

---

**Aproveite o PHOENIX Converter!** 🔥
