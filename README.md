# ai-agent-factory

> MCP-сервер: конструктор AI-агентов. Описание задачи → n8n workflow → деплой → мониторинг.

[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org)
[![MCP](https://img.shields.io/badge/MCP-compatible-purple.svg)](https://modelcontextprotocol.io)

## 🎯 Что это

MCP-сервер с 5 инструментами для создания и запуска AI-агентов через n8n:

- 🧠 **parse_task** — описание задачи → структурированное ТЗ
- 🔧 **generate_workflow** — генерация n8n workflow JSON (3 шаблона)
- ✅ **validate_workflow** — валидация структуры, нод, connections
- 🚀 **deploy_workflow** — деплой через n8n API
- 📊 **monitor_agent** — мониторинг executions, ошибок, uptime

## 📦 Установка

```bash
git clone https://github.com/shekelstrong/ai-agent-factory.git
cd ai-agent-factory
pip install -r requirements.txt
```

## 🛠 MCP Tools

### parse_task
```python
result = await parse_task.run("Квалифицировать входящие лиды из Telegram и слать горячие менеджеру")
# → {task_type: "lead-qualifier", sources: ["telegram"], outputs: ["telegram", "crm"]}
```

### generate_workflow
3 готовых шаблона:
- `lead-qualifier` — webhook → LLM qualify → branch → CRM + Telegram
- `email-classifier` — IMAP → LLM classify → branch → auto-reply
- `rag-chatbot` — Telegram → pgvector → LLM → respond

```python
workflow = await generate_workflow.run(spec, template="lead-qualifier")
# → {workflow: {...полный n8n JSON...}, instructions: [...]}
```

### validate_workflow
Проверяет:
- Обязательные поля (name, nodes, connections)
- Дубликаты имён нод
- Ссылки на несуществующие ноды
- Credentials в HTTP Request нодах

### deploy_workflow
```python
result = await deploy_workflow.run(workflow, "https://n8n.example.com", "your-api-key")
# → {status: "deployed", workflow_id: "...", url: "..."}
```

### monitor_agent
```python
result = await monitor_agent.run("wf_123", "https://n8n.example.com", "key", hours=24)
# → {executions_total, success, error, uptime_pct, last_execution}
```

## 📁 Структура

```
ai-agent-factory/
├── README.md
├── LICENSE
├── SKILL.md
├── requirements.txt
├── src_mcp/
│   ├── server.py
│   └── tools/
│       ├── parse_task.py
│       ├── generate_workflow.py
│       ├── validate_workflow.py
│       ├── deploy_workflow.py
│       └── monitor_agent.py
└── .github/workflows/ci.yml
```

## 🎨 Шаблоны workflow

### Lead Qualifier
```
Webhook → Code (подготовка prompt) → LLM (OpenRouter/Claude) → Branch (hot/warm)
                                                         → CRM (POST)
                                                         → Telegram (notify manager) → Respond
```

### RAG Chatbot
```
Telegram Trigger → pgvector Search → Build Prompt → LLM → Send Reply
```

## 📄 License

MIT © Vasiliy Nedopekin (shekelstrong)
