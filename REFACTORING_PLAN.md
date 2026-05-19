# PHOENIX Converter - Plano de Refatoração Incremental

## 📋 FASES DE IMPLEMENTAÇÃO

### ✅ FASE 1: Infraestrutura Core (THIS PHASE)
**Objetivo**: Criar base sólida para multi-conversão sem quebrar existente

#### 1.1 - Conversion Task Model
- `app/models/conversion_task.py` - DataClass para representar uma conversão
- Status, progresso, timers, metadados
- **Risco baixo**: apenas novo modelo

#### 1.2 - Conversion Queue Manager
- `app/services/conversion_queue_manager.py` - Orquestrador de fila
- Gerenciar múltiplas conversões simultâneas
- Controlar concorrência com limite configurável
- **Risco baixo**: não toca em código existente

#### 1.3 - Cancelable Conversion Worker
- `app/workers/cancelable_conversion_worker.py` - QRunnable com cancel real
- Suportar pause/resume/cancel
- Limpar recursos FFmpeg adequadamente
- **Risco baixo**: worker isolado, não quebra existente

#### 1.4 - Enhanced Conversion Service
- Estender `conversion_service.py` com suporte à queue
- Manter métodos antigos funcionando
- Adicionar novos métodos para multi-conversão
- **Risco baixo**: backward compatible

---

### FASE 2: Interface Moderna
- Refatorar `main_window.py` com novo layout
- Nova `conversion_page.py` com drag & drop
- Task queue visual component
- Status real-time

### FASE 3: UX e Animações
- Componentes interativos
- Feedback visual
- Notificações

### FASE 4: Otimizações
- GPU aceleração
- Lazy loading
- Memory optimization

---

## 🏗️ ARQUITETURA DA FILA

```
User Input
    ↓
Conversion Page (UI)
    ↓
Queue Manager
    ├─ Task Pool (QThreadPool)
    ├─ Active Tasks (max 4 simultâneas)
    └─ Waiting Queue
    ↓
Cancelable Worker
    ├─ Pre-processing
    ├─ FFmpeg subprocess
    ├─ Progress tracking
    └─ Cleanup on cancel
    ↓
Result → UI Update
```

---

## 📁 ESTRUTURA DE ARQUIVOS (FASE 1)

```
app/
├── models/
│   └── conversion_task.py          (NEW)
├── services/
│   ├── conversion_queue_manager.py (NEW)
│   └── conversion_service.py       (EXTEND)
├── workers/
│   └── cancelable_conversion_worker.py (NEW)
└── ui/
    └── pages/
        └── conversion_page.py      (TODO: PHASE 2)
```

---

## 🔄 COMPATIBILIDADE

### Manter:
- Todos os controllers existentes
- Todos os services existentes (estender, não reescrever)
- Todos os workers existentes
- Callbacks e signals Qt
- Lógica FFmpeg principal

### Não quebrar:
- APIs de `ConversionService`
- APIs de `ConversionController`
- Métodos de `conversion_page.py`
- Estrutura de eventos

---

## ⚠️ RISCOS E MITIGAÇÕES

| Risco | Mitigação |
|-------|-----------|
| FFmpeg orphan processes | Proper cleanup, signal handlers |
| UI freezing on multi-conversion | QThreadPool + signals |
| Memory leaks | Resource cleanup, weak refs |
| Corrupted output files | Atomic writes, temp files |
| Task loss on crash | Persistent queue (future) |

---

## 🎯 SUCCESSCRITERIA FASE 1

- ✅ 4 conversões simultâneas sem UI lag
- ✅ Cancel real sem deixar processos órfãos
- ✅ Sem quebra de compatibilidade
- ✅ Código testável e modular
- ✅ Performance melhorada vs atual

---

## 📅 ROADMAP

```
[PHASE 1] ← YOU ARE HERE
  ↓
[PHASE 2] → Modern UI (week 2)
  ↓
[PHASE 3] → Animations & UX (week 3)
  ↓
[PHASE 4] → Performance (week 4)
```

