# API Overview

FastAPI сервер для запуска агентов.

**Base URL**: `http://localhost:8000`

## Аутентификация

Bearer token в заголовке:
```
Authorization: Bearer <token>
```

## Endpoints

### POST /run

Запустить задачу.

**Request**:
```json
{
  "task": "создай веб-приложение",
  "config": {
    "max_steps": 25,
    "budget": 25000,
    "auto_apply": true
  }
}
```

**Response**:
```json
{
  "run_id": "abc123",
  "status": "running"
}
```

### GET /status/{run_id}

Получить статус выполнения.

**Response**:
```json
{
  "run_id": "abc123",
  "status": "completed",
  "progress": 100,
  "artifacts": [
    {"path": "main.py", "content": "..."}
  ]
}
```

### POST /resume

Восстановить из checkpoint.

**Request**:
```json
{
  "run_id": "abc123"
}
```

**Response**:
```json
{
  "run_id": "abc123",
  "status": "running"
}
```

### GET /agents

Список доступных агентов.

**Response**:
```json
{
  "agents": [
    {
      "name": "architect",
      "description": "Проектирование архитектуры",
      "tools": ["execute", "save_architecture"]
    }
  ]
}
```

## Ошибки

| Код | Описание |
|-----|----------|
| 401 | Не авторизован |
| 404 | Run not found |
| 422 | Validation error |
| 500 | Internal error |