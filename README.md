# RAG-система: поиск по базе знаний

Техническое задание №3. Кандидат: [Тати Каризска](https://github.com/CodeDuck07).

Мини-сервис на FastAPI: загружает текстовый документ, считает эмбеддинги и сохраняет их в **ChromaDB**. На вопрос находит релевантный фрагмент и генерирует ответ только по найденному контексту.

Демо-документ: регламент вымышленной компании ООО «МониторЗакуп» (сроки, требования к исполнителю, штрафы, статусы тендера).

## Как запустить

Python 3.11+. Первый запуск скачает модель эмбеддингов (~130 МБ).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Интерфейс: [http://127.0.0.1:8000](http://127.0.0.1:8000). Swagger: `/docs`.

Без ключа LLM сервис отвечает цитатами из базы. Чтобы включить генерацию, раскомментируйте блок LLM в `.env`:

```bash
# Ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=llama3.2

# или OpenAI-совместимый API (ProxyAPI / OpenAI)
LLM_BASE_URL=https://api.proxyapi.ru/openai/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

Docker:

```bash
docker compose up --build
```

## Логика решения

Ответ должен опираться на документ, а не на общие знания модели.

1. Документ режется на чанки с учётом заголовков разделов.
2. Чанки превращаются в векторы и пишутся в ChromaDB вместе с `source` и `section`.
3. Вопрос эмбеддится тем же энкодером; поиск — cosine kNN.
4. В LLM уходят только top-k фрагментов. Если ответа в них нет, модель должна это сказать.
5. Клиенту всегда возвращаются источники со score.

## Алгоритм

```mermaid
flowchart TD
  A[TXT / MD / PDF] --> B[Нарезка по разделам]
  B --> C[FastEmbed]
  C --> D[(ChromaDB cosine)]
  Q[Вопрос] --> C2[FastEmbed query]
  C2 --> D
  D --> E[top-k фрагменты]
  E --> F{LLM настроена?}
  F -->|да| G[chat.completions]
  F -->|нет| H[цитаты из базы]
  G --> I[ответ + sources]
  H --> I
```

Нарезка: сначала по `## заголовкам`, длинные секции — скользящее окно 900 символов с overlap 150 и отсечением по границе предложения.

Энкодер: `paraphrase-multilingual-MiniLM-L12-v2` через FastEmbed (русский текст, без GPU). Для запроса вызывается `query_embed`.

## API

| Метод | Путь | Назначение |
|-------|------|------------|
| `GET` | `/` | веб-форма |
| `GET` | `/health` | liveness |
| `GET` | `/stats` | чанки, документы, флаг LLM |
| `POST` | `/documents` | файл `.txt` / `.md` / `.pdf` |
| `POST` | `/ask` | `{"question": "...", "top_k": 4}` |
| `GET` | `/docs` | OpenAPI |

```bash
curl -s http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Какие штрафы за ненадлежащее качество работ?"}'
```

Ответ: `answer`, `mode` (`llm` / `extractive` / `empty`), `sources[]`.

Примеры к демо-регламенту:

- Какие требования к исполнителю при НМЦК от 10 млн?
- Какие штрафы за ненадлежащее качество работ?
- За сколько часов нужно разобрать новое извещение?
- Можно ли передавать ФИО в облачную LLM?

## Стек

| Слой | Выбор |
|------|--------|
| API | FastAPI |
| Эмбеддинги | FastEmbed, multilingual MiniLM |
| Векторная БД | ChromaDB (persistent) |
| LLM | OpenAI-совместимый клиент: Ollama / ProxyAPI / OpenAI |
| PDF | pdfplumber |

## Тесты

```bash
pytest -q
black --check app tests
flake8 app tests
```

Эмбеддинги в CI подменяются `FakeEmbedder`, модель не скачивается. GitHub Actions гоняет black, flake8 и pytest на каждый push.

## Структура

```
app/main.py                 эндпоинты и UI
app/config.py               .env
app/rag/loader.py           txt / md / pdf
app/rag/chunking.py         секции и окно
app/rag/embeddings.py       FastEmbed
app/rag/store.py            ChromaDB
app/rag/qa.py               LLM или цитаты
app/rag/service.py          ingest + ask
data/sample_reglament.txt   демо-регламент
```

Повторная загрузка того же файла заменяет старые чанки, а не дублирует их. Секреты только в `.env`, в git их нет.

## Лицензия

[MIT](LICENSE) © 2026 Tati Karizska (CodeDuck07).
