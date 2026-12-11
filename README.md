# Модуль простых отчётов для ИИ-агента (Metagraph Simple Reports)

Прикладной модуль построения табличных и агрегированных отчётов поверх **Metagraph Central Storage API (OpenAPI 3.1.0)** с набором инструментов (`Tools`) для ИИ-агентов и контуром контролируемой записи `AgentProposal`.

## Архитектура (конвейер `Query → Report Model → Renderer`)
- `src/schemas.py` — Pydantic-модели контрактов API (`StructuredQueryRequest`, `TypedLiteralDto`, `CreateProposalRequest`).
- `src/storage_client.py` — HTTP-клиент (`httpx`) к хранилищу с поддержкой автономного `mock`-режима.
- `src/report_engine.py` — конструктор отчётов (`Builder` + `Strategy` рендеринга: `pretty`, `markdown`, `csv`, `json`).
- `src/agent_tools.py` — набор инструментов ИИ-агента (`ReportAgentToolkit`) с сохранением снимков через `AgentProposal`.
- `examples/demo_task_tracker.py` — сквозной демонстрационный сценарий.
- `tests/test_reports.py` — модульные тесты (`pytest`).

## Быстрый старт
```bash
pip install -r requirements.txt
python -m examples.demo_task_tracker
```

## Запуск модульных тестов
```bash
pip install pytest
pytest
```