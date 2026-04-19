# AI Agents Multi-Agent System

Автономная мульти-агентная система разработки на Python с OpenCode/LM Studio интеграцией.

## Описание

Система реализует строгий пайплайн агентов:
- **Architect** — проектирование архитектуры
- **Planner** — планирование задач
- **Developer** — реализация кода
- **Reviewer** — проверка и ревью
- **Writer** — генерация документации
- **DevOps** — инфраструктура и деплой

## Требования

- Python 3.10+
- LM Studio (опционально, для локальных LLM)
- OpenCode API ключ (опционально)

## Установка

### pip

```bash
pip install -r requirements.txt
```

### Docker

```bash
docker build -t agents .
docker run -it agents
```

## Конфигурация

Создайте `.env` файл:

```bash
OPENCODE_API_KEY=your_api_key
AUTO_AGENT_LM_STUDIO_API_KEY=sk-local
LM_STUDIO_BASE_URL=http://192.168.0.110:1234/v1
```

## Быстрый старт

### CLI

```bash
# Запуск задачи
agents run "создай веб-приложение"

# Проверить статус
agents status

# Восстановить из checkpoint
agents resume

# Запустить API сервер
agents api
```

### Python

```python
from agents import pipeline_executor

result = pipeline_executor.execute("создай бота")
print(result)
```

## Архитектура

```
┌─────────────────────────────────────┐
│         Orchestrator                  │
│   (pipeline, loop-back, checkpoint)   │
└─────────────────────────────────────┘
        ↓
┌──────────┬──────────┬───────────┐
│ Architect│ Planner  │ Developer │
│  Writer  │ Reviewer │ DevOps    │
└──────────┴──────────┴───────────┘
        ↓
┌──────────┬──────────┬───────────┐
│   RAG    │  Memory  │  Search   │
└──────────┴──────────┴───────────┘
```

## API

FastAPI сервер на `http://localhost:8000`

| Endpoint | Метод | Описание |
|----------|-------|----------|
| `/run` | POST | Запустить задачу |
| `/status/{run_id}` | GET | Статус выполнения |
| `/resume` | POST | Восстановить из checkpoint |
| `/agents` | GET | Список агентов |

## Тестирование

```bash
pytest -v
```

## License

MIT