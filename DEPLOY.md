# Развертывание системы в новом проекте

##快速 start за 5 минут

### Требования

| Компонент | Минимум | Рекомендуется |
|----------|---------|----------|--------------|
| Node.js | 18.x | 20.x |
| Python | 3.10 | 3.12 |
| ОЗУ | 8 GB | 16 GB |
| Место на диске | 5 GB | 20 GB |

---

## Шаг 1: Клонирование

```bash
# Клонировать шаблон
git clone https://github.com/your-repo/agents-for-opencode.git my-project
cd my-project

# Или скопировать вручную
cp -r /путь/к/agents-for-opencode my-project
```

---

## Шаг 2: Установка зависимостей

### Python

```bash
# Создать виртуальное окружение
python -m venv venv

# Активировать
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Установить зависимости
pip install -r requirements.txt
```

### Node.js (для MCP)

```bash
npm install
```

---

## Шаг 3: Настройка LM Studio

1. Скачать модель **qwen/qwen3.6-35b-a3b** или **qwen/qwen3.5-9b**
2. Запустить сервер на порту 1234
3. Скопировать API токен

### Ports и адреса

| Сервис | Default | Изменить в |
|--------|---------|------------|
| LM Studio | 192.168.0.110:1234 | opencode.json |
| OpenCode | localhost:8080 | opencode serve --port |

---

## Шаг 4: Настройка конфигурации

### Основной конфиг

```bash
# Скопировать пример
cp .env.example .env
```

Отредактировать `.env`:

```bash
# LM Studio API ключ
AUTO_AGENT_LM_STUDIO_API_KEY=sk-lm-ваш-токен

# Опционально
LM_STUDIO_BASE_URL=http://192.168.0.110:1234/v1
AGENTS_RAG_MODEL=all-MiniLM-L6-v2
```

### Провайдер

В `opencode.json`:

```json
{
  "provider": {
    "local_ai": {
      "name": "Local AI",
      "apiKey": "sk-lm-ваш-токен",
      "options": {
        "baseURL": "http://192.168.0.110:1234/v1"
      }
    }
  }
}
```

---

## Шаг 5: Запуск

### Режим 1: CLI

```bash
# Терминал 1: LM Studio
# Запустить модель в LM Studio

# Терминал 2: OpenCode
opencode
```

### Режим 2: Server

```bash
# Запуск сервера
opencode serve --port 8080 --hostname 0.0.0.0

# Подключение
opencode attach http://localhost:8080
```

### Режим 3: Desktop

1. Скачать [OpenCode Desktop](https://opencode.ai/download)
2. Выбрать папку проекта
3. Настроить провайдер

---

## Структура проекта

```
my-project/
├── .opencode/              # OpenCode конфиги
│   └── tools/               # Пользовательские инструменты
├── agents/                 # Агенты системы
│   ├── rag/                # RAG модуль
│   ├── memory/             # Память
│   └── orchestrator/        # Оркестратор
├── .env                    # Переменные окружения
├── opencode.json           # Конфиг OpenCode
├── requirements.txt        # Python зависимости
├── USAGE.md               # Руководство
└── README.md
```

---

## Проверка работоспособности

### Тест 1: LM Studio

```bash
curl -H "Authorization: Bearer $AUTO_AGENT_LM_STUDIO_API_KEY" \
  http://192.168.0.110:1234/v1/models
```

Ожидаемый ответ: JSON с доступными моделями

### Тест 2: RAG

```bash
python -c "
from agents.rag.embeddings import EmbeddingService
from agents.rag.vector_store import ChromaVectorStore

emb = EmbeddingService()
store = ChromaVectorStore()
store.add(['Test document'])
print('RAG OK' if store.count() > 0 else 'RAG FAIL')
"
```

### Тест 3: OpenCode

```bash
opencode --version
opencode models | grep qwen
```

---

## Troubleshooting

### Ошибка 1: LM Studio не отвечает

```bash
# Проверить запущен ли сервер
netstat -an | grep 1234

# Перезапустить LM Studio
# Settings → Server → Start Server
```

### Ошибка 2: Permission denied

```bash
# Linux/Mac
sudo chown -R $USER my-project/
```

### Ошибка 3: Module not found

```bash
# Переустановить зависимости
pip install -r requirements.txt --force-reinstall
```

---

## Быстрая настройка для разных сценаев

### Solo разработка

```bash
# Минимум:
opencode.json
.env
```

### Командная работа

```bash
# Добавить:
agents/
.opencode/tools/
```

### CI/CD

```bash
# Добавить:
.github/workflows/
```

---

## Переменные окружения

| Переменная | По умолчанию | Описание |
|-----------|-------------|----------|
| `LM_STUDIO_BASE_URL` | http://192.168.0.110:1234/v1 | URL LM Studio |
| `AUTO_AGENT_LM_STUDIO_API_KEY` | (required) | API ключ |
| `AGENTS_RAG_MODEL` | all-MiniLM-L6-v2 | Модель эмбеддингов |
| `AGENTS_RAG_PERSIST_DIR` | .chroma_db | Папка RAG |
| `AGENTS_EMBEDDING_CACHE_DIR` | .embedding_cache | Кэш эмбеддингов |

---

## Обновление системы

```bash
# Обновить OpenCode
opencode upgrade

# Обновить зависимости
pip install -U -r requirements.txt

# Обновить модель в LM Studio
# Открыть → Model Search → Update
```

---

## Удаление

```bash
# Остановить серверы
# Удалить папку проекта
rm -rf my-project/

# Удалить кэш
rm -rf .chroma_db .embedding_cache
```