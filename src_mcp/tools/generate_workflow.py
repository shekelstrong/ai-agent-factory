"""generate_workflow: генерация n8n workflow JSON (3 шаблона + custom)."""

import uuid


async def run(spec: dict, template: str = "custom") -> dict:
    """Генерирует n8n workflow JSON.

    Args:
        spec: Результат parse_task.
        template: Тип шаблона.

    Returns:
        Словарь с workflow JSON и инструкцией.
    """
    task_type = spec.get("task_type") or "custom"
    if template == "custom" and task_type != "custom":
        template = task_type

    if template == "lead-qualifier":
        workflow = _lead_qualifier(spec)
    elif template == "email-classifier":
        workflow = _email_classifier(spec)
    elif template == "rag-chatbot":
        workflow = _rag_chatbot(spec)
    else:
        workflow = _custom_webhook(spec)

    return {
        "workflow": workflow,
        "valid_for_n8n_version": "1.0+",
        "instructions": [
            "1. Открой n8n -> Workflows -> Import from File",
            "2. Выбери этот JSON",
            "3. Заполни credentials: OpenAI/Anthropic API key",
            "4. Save и активируй",
        ],
    }


def _node_id() -> str:
    return str(uuid.uuid4())[:8]


def _webhook_node(name: str = "Webhook") -> dict:
    return {
        "parameters": {
            "httpMethod": "POST",
            "path": "agent-trigger",
            "responseMode": "responseNode",
        },
        "name": name,
        "type": "n8n-nodes-base.webhook",
        "typeVersion": 1,
        "position": [240, 300],
    }


def _respond_node() -> dict:
    return {
        "parameters": {
            "respondWith": "json",
            "responseBody": "={{ JSON.stringify($json) }}",
        },
        "name": "Respond",
        "type": "n8n-nodes-base.respondToWebhook",
        "typeVersion": 1,
        "position": [1100, 300],
    }


def _lead_qualifier(spec: dict) -> dict:
    """Lead qualifier: webhook -> LLM (qualify) -> branch -> CRM + Telegram."""
    source = spec.get("sources", ["webhook"])[0] if spec.get("sources") else "webhook"
    model = spec.get("model", "anthropic/claude-3.5-sonnet")

    js_code = (
        "const lead = {\\n"
        "  name: $json.body.name || 'unknown',\\n"
        "  message: $json.body.message || '',\\n"
        f"  source: $json.body.source || '{source}',\\n"
        "  timestamp: new Date().toISOString(),\\n"
        "};\\n"
        "const prompt = 'Квалифицируй лида. Имя: ' + lead.name + ', Сообщение: ' + lead.message + '. "
        'Верни JSON: {"score": 0-100, "category": "hot/warm/cold", "summary": "...", "next_action": "call/send_info/ignore"}\';\\n'
        "return { json: { lead, prompt } };"
    )

    return {
        "name": "Lead Qualifier",
        "nodes": [
            _webhook_node(),
            {
                "parameters": {"mode": "runOnceForEachItem", "jsCode": js_code},
                "name": "Code",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [460, 300],
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "https://openrouter.ai/api/v1/chat/completions",
                    "sendHeaders": True,
                    "headerParameters": {
                        "parameters": [
                            {"name": "Authorization", "value": "Bearer {{$env.OPENROUTER_API_KEY}}"},
                            {"name": "Content-Type", "value": "application/json"},
                        ]
                    },
                    "sendBody": True,
                    "bodyParameters": {
                        "parameters": [
                            {"name": "model", "value": model},
                            {"name": "messages", "value": '[{"role": "user", "content": "{{$json.prompt}}"}]'},
                            {"name": "response_format", "value": '{"type": "json_object"}'},
                        ]
                    },
                },
                "name": "LLM Qualify",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.1,
                "position": [680, 300],
            },
            {
                "parameters": {
                    "rules": {"values": [
                        {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"}, "conditions": [{"leftValue": "={{$json.category}}", "rightValue": "hot", "operator": {"type": "string", "operation": "equals"}}]}, "renameOutput": True, "outputKey": "hot"},
                        {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"}, "conditions": [{"leftValue": "={{$json.category}}", "rightValue": "warm", "operator": {"type": "string", "operation": "equals"}}]}, "renameOutput": True, "outputKey": "warm"},
                    ]},
                },
                "name": "Branch",
                "type": "n8n-nodes-base.switch",
                "typeVersion": 3,
                "position": [900, 300],
            },
            {
                "parameters": {"method": "POST", "url": "https://your-crm.com/api/leads", "sendHeaders": True, "sendBody": True},
                "name": "Add to CRM",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.1,
                "position": [1120, 100],
            },
            {
                "parameters": {
                    "chatId": "={{$env.MANAGER_TELEGRAM_ID}}",
                    "text": "HOT LEAD\n\n{{$json.summary}}\n\nScore: {{$json.score}}",
                },
                "name": "Notify Manager",
                "type": "n8n-nodes-base.telegram",
                "typeVersion": 1,
                "position": [1120, 500],
            },
            _respond_node(),
        ],
        "connections": {
            "Webhook": {"main": [[{"node": "Code", "type": "main", "index": 0}]]},
            "Code": {"main": [[{"node": "LLM Qualify", "type": "main", "index": 0}]]},
            "LLM Qualify": {"main": [[{"node": "Branch", "type": "main", "index": 0}]]},
            "Branch": {"main": [[{"node": "Add to CRM", "type": "main", "index": 0}], [{"node": "Notify Manager", "type": "main", "index": 0}]]},
        },
        "active": False,
        "settings": {"executionOrder": "v1"},
        "versionId": _node_id(),
    }


def _email_classifier(spec: dict) -> dict:
    """Email classifier: IMAP -> LLM classify -> branch -> actions."""
    return {
        "name": "Email Classifier",
        "nodes": [
            {
                "parameters": {"mailbox": "INBOX", "postProcessAction": "read"},
                "name": "Email Trigger",
                "type": "n8n-nodes-base.emailReadImap",
                "typeVersion": 1,
                "position": [240, 300],
            },
            {
                "parameters": {
                    "jsCode": (
                        "const prompt = 'Классифицируй email. От: ' + $json.from + ', Тема: ' + $json.subject + "
                        "', Текст: ' + $json.text + '. Верни JSON: {category, priority, action}';\\n"
                        "return { json: { prompt } };"
                    ),
                },
                "name": "Code",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [460, 300],
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "https://openrouter.ai/api/v1/chat/completions",
                    "sendHeaders": True,
                    "sendBody": True,
                },
                "name": "LLM Classify",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.1,
                "position": [680, 300],
            },
            {
                "parameters": {"rules": {"values": []}},
                "name": "Branch",
                "type": "n8n-nodes-base.switch",
                "typeVersion": 3,
                "position": [900, 300],
            },
        ],
        "connections": {
            "Email Trigger": {"main": [[{"node": "Code", "type": "main", "index": 0}]]},
            "Code": {"main": [[{"node": "LLM Classify", "type": "main", "index": 0}]]},
            "LLM Classify": {"main": [[{"node": "Branch", "type": "main", "index": 0}]]},
        },
        "active": False,
    }


def _rag_chatbot(spec: dict) -> dict:
    """RAG chatbot: Telegram -> pgvector -> LLM -> respond."""
    return {
        "name": "RAG Chatbot",
        "nodes": [
            {
                "parameters": {"updates": ["message"]},
                "name": "Telegram Trigger",
                "type": "n8n-nodes-base.telegramTrigger",
                "typeVersion": 1,
                "position": [240, 300],
            },
            {
                "parameters": {"query": "={{$json.message.text}}", "topK": 5},
                "name": "pgvector Search",
                "type": "n8n-nodes-base.postgres",
                "typeVersion": 2.3,
                "position": [460, 300],
            },
            {
                "parameters": {
                    "jsCode": (
                        "const prompt = 'Ответь на вопрос пользователя используя контекст: ' + "
                        "JSON.stringify($json.results) + '. Вопрос: ' + $json.query;\\n"
                        "return { json: { prompt } };"
                    ),
                },
                "name": "Build Prompt",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [680, 300],
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "https://openrouter.ai/api/v1/chat/completions",
                    "sendHeaders": True,
                    "sendBody": True,
                },
                "name": "LLM Generate",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.1,
                "position": [900, 300],
            },
            {
                "parameters": {
                    "chatId": "={{$json.message.chat.id}}",
                    "text": "={{$json.choices[0].message.content}}",
                },
                "name": "Send Reply",
                "type": "n8n-nodes-base.telegram",
                "typeVersion": 1,
                "position": [1120, 300],
            },
        ],
        "connections": {
            "Telegram Trigger": {"main": [[{"node": "pgvector Search", "type": "main", "index": 0}]]},
            "pgvector Search": {"main": [[{"node": "Build Prompt", "type": "main", "index": 0}]]},
            "Build Prompt": {"main": [[{"node": "LLM Generate", "type": "main", "index": 0}]]},
            "LLM Generate": {"main": [[{"node": "Send Reply", "type": "main", "index": 0}]]},
        },
        "active": False,
    }


def _custom_webhook(spec: dict) -> dict:
    """Generic webhook -> LLM -> response."""
    return {
        "name": "Custom AI Agent",
        "nodes": [
            _webhook_node(),
            {
                "parameters": {
                    "method": "POST",
                    "url": "https://openrouter.ai/api/v1/chat/completions",
                    "sendHeaders": True,
                    "sendBody": True,
                },
                "name": "LLM",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.1,
                "position": [500, 300],
            },
            _respond_node(),
        ],
        "connections": {
            "Webhook": {"main": [[{"node": "LLM", "type": "main", "index": 0}]]},
            "LLM": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "active": False,
    }
