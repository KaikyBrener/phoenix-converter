# Testes

## Estado atual

Existe **um único arquivo de teste**: `tests/test_file_selector.py`, com **um único caso de
teste**: `test_directory_mode_uses_directory_dialog`, que verifica que `FileSelector` em modo
diretório usa `QFileDialog.getExistingDirectory` (e não `getOpenFileName`/`getSaveFileName`).

`tests/conftest.py` fornece:
- `temp_dir` (fixture `tmp_path` do pytest, renomeada).
- `sample_video` (cria um arquivo `.mp4` falso com bytes arbitrários — não é um vídeo real).
- `qapp` (fixture de sessão que garante uma `QApplication` para testes de widget Qt).

## Cobertura real

Nenhum teste cobre:
- `ConversionService`, `FFmpegService`, `GPUService` (motor de conversão).
- `ConversionStateManager`, `QueueWorker`, `ConversionWorker` (fila/concorrência).
- Qualquer `Controller` ou `Repository`.
- Migrations / banco de dados.
- `main.py` (fluxo de inicialização).

Ou seja, a suíte de testes cobre apenas um detalhe de UI de um único componente. Isso diverge
fortemente do que `README.md`/`BUILD.md` sugerem ao listar `pytest --cov=app tests/` como parte
do fluxo de desenvolvimento — rodar isso hoje resultaria em cobertura extremamente baixa.

## Observação sobre o teste existente

O teste acessa um método "privado" (`selector._browse_file()`) diretamente e faz monkeypatch de
três métodos estáticos do `QFileDialog` no módulo `app.ui.components.file_selector`. Ele foi
adicionado (arquivo novo, `tests/test_file_selector.py`, não rastreado antes desta sessão)
junto com a correção do bug de modo diretório em `file_selector.py` (ver `docs/decisoes.md`).
