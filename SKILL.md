---
name: ai-agent-factory
description: Конструктор AI-агентов через n8n. Описание задачи → n8n workflow JSON → деплой → мониторинг. Шаблоны для lead-qualifier, email-classifier, rag-chatbot.
---

# AI Agent Factory

MCP-сервер для быстрого создания AI-агентов через n8n.

## Когда использовать

- Юзер говорит «сделай AI-агента», «автоматизируй через n8n», «создай бота-ассистента»
- Есть описание рутинного процесса, который можно отдать LLM
- Нужен прототип за 1 час: lead qualifier, email triage, RAG-bot

## 5 tools

```
описание → parse_task → generate_workflow → validate_workflow → deploy_workflow
                                                              ↓
                                                         monitor_agent
```

## Алгоритм

### 1. parse_task
Детектит:
- task_type: lead-qualifier / email-classifier / rag-chatbot / custom
- provider + model: openrouter (по умолчанию), openai, anthropic, google
- sources: telegram / email / webhook / crm
- outputs: crm / telegram / google-sheets
- fallback_chain: claude → gpt-4o → gemini

### 2. generate_workflow
3 готовых шаблона + 1 generic:
- **lead-qualifier** — webhook → LLM qualify → branch → CRM + Telegram notify
- **email-classifier** — IMAP → LLM classify → branch → actions
- **rag-chatbot** — Telegram → pgvector search → LLM → reply
- **custom** — webhook → LLM → response

Возвращает валидный n8n workflow JSON.

### 3. validate_workflow
- Проверка структуры (name, nodes, connections)
- Дубликаты имён нод
- Ссылки на несуществующие ноды
- Подсказки по credentials

### 4. deploy_workflow
POST на `/api/v1/workflows` n8n с X-N8N-API-KEY.

### 5. monitor_agent
GET executions за период, считает success/error/running/uptime.

## Pitfalls

| Ошибка | Последствие | Как избежать |
|---|---|---|
| Без fallback в LLM | Падение при сбое провайдера | Цепочка claude → gpt-4o → gemini |
| Жёсткий prompt | Ломается на edge cases | Включай примеры + format=json_object |
| Без rate limit | 429 от LLM | Retry с backoff в n8n |
| pgvector без индекса | Медленно | Создай ivfflat index |
| Без credentials | Деплой упадёт | `sendHeaders` + `Bearer {{$env.X}}` |
| Один workflow = один процесс | Сложно поддерживать | Разделяй на sub-workflows |

## Источники

5 скиллов по n8n + 5 по autonomous-ai-agents.
