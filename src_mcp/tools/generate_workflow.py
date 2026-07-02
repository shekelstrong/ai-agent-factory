"""generate_workflow: генерация n8n workflow JSON."""

import json
import uuid
from typing import Optional


# Базовый шаблон n8n workflow
BASE_NODES = {
    "webhook": {
        "parameters": {
            "httpMethod": "POST",
            "path": "agent-trigger",
            "responseMode": "responseNode",
        },
        "name": "Webhook",
        "type": "n8n-nodes-base.webhook",
        "typeVersion": 1,
        "position": [240, 300],
    },
    "respond": {
        "parameters": {
            "respondWith": "json",
            "responseBody": "={{ JSON.stringify($json) }}",
        },
        "name": "Respond",
        "type": "n8n-nodes-base.respondToWebhook",
        "typeVersion": 1,
        "position": [1100, 300],
    },
}


async def run(spec: dict, template: str = "custom") -> dict:
    """Генерирует n8n workflow JSON.

    Args:
        spec: Результат parse_task.
        template: Тип шаблона.

    Returns:
        Словарь с workflow JSON и инструкцией.
    """
    if template == "lead-qualifier" or spec.get("task_type") == "lead-qualifier":
        workflow = _lead_qualifier_template(spec)
    elif template == "email-classifier" or spec.get("task_type") == "email-classifier":
        workflow = _email_classifier_template(spec)
    elif template == "rag-chatbot" or spec.get("task_type") == "rag-chatbot":
        workflow = _rag_chatbot_template(spec)
    else:
        workflow = _custom_template(spec)

    return {
        "workflow": workflow,
        "valid_for_n8n_version": "1.0+",
        "instructions": [
            "1. Открой n8n → Workflows → Import from File",
            "2. Выбери этот JSON",
            "3. Заполни credentials: OpenAI/Anthropic API key",
            "4. Нажми Save и активируй",
        ],
    }


def _node_id():
    return str(uuid.uuid4())[:8]


def _lead_qualifier_template(spec: dict) -> dict:
    """Lead qualifier: webhook → LLM (qualify) → branch → CRM + Telegram."""
    webhook_id = _node_id()
    code_id = _node_id()
    branch_id = _node_id()
    crm_id = _node_id()
    notify_id = _node_id()
    respond_id = _node_id()

    return {
        "name": "Lead Qualifier",
        "nodes": [
            BASE_NODES["webhook"],
            {
                "parameters": {
                    "mode": "runOnceForEachItem",
                    "jsCode": f"""
// Готовим входные данные для LLM
const lead = {{
    name: $json.body.name || 'unknown',
    message: $json.body.message || '',
    source: $json.body.source || '{spec['sources'][0] if spec['sources'] else 'webhook'}',
    timestamp: new Date().toISOString(),
}};

return {{ json: {{ lead, prompt: `Квалифицируй лида для продукта.\\n\\nИмя: ${{lead.name}}\\nСообщение: ${{lead.message}}\\n\\nВерни JSON: {{"score": 0-100, "category": "hot/warm/cold", "summary": "краткое резюме", "next_action": "call/send_info/ignore"}}` }} }};
""".strip(),
                },
                "name": "Code",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [460, 300],
                "id": code_id,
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
                            {"name": "model", "value": spec.get("model", "anthropic/claude-3.5-sonnet")},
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
                    "rules": {
                        "values": [
                            {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"}, "conditions": [{"leftValue": "={{$json.category}}", "rightValue": "hot", "operator": {"type": "string", "operation": "equals"}}], "renameOutput": True, "outputKey": "hot"},
                            {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"}, "conditions": [{"leftValue": "={{$json.category}}", "rightValue": "warm", "rightValue": "warm", "operator": {"type": "string", "operation": "equals"}}], "renameOutput": True, "outputKey": "warm"},
                        ]
                    },
                },
                "name": "Branch",
                "type": "n8n-nodes-base.switch",
                "typeVersion": 3,
                "position": [900, 300],
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "https://your-crm.com/api/leads",
                    "sendHeaders": True,
                    "sendBody": True,
                },
                "name": "Add to CRM",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.1,
                "position": [1120, 100],
            },
            {
                "parameters": {
                    "chatId": "={{$env.MANAGER_TELEGRAM_ID}}",
                    "text": "🔥 HOT LEAD\\n\\n{{$json.summary}}\\n\\nScore: {{$json.score}}",
                },
                "name": "Notify Manager",
                "type": "n8n-nodes-base.telegram",
                "typeVersion": 1,
                "position": [1120, 500],
            },
            BASE_NODES["respond"],
        ],
        "connections": {
            webhook_id: {"main": [[{"node": "Code", "type": "main", "index": 0}]]},
            "Code": {"main": [[{"node": "LLM Qualify", "type": "main", "index": 0}]]},
            "LLM Qualify": {"main": [[{"node": "Branch", "type": "main", "index": 0}]]},
            "Branch": {
                "main": [
                    [{"node": "Add to CRM", "type": "main", "index": 0}],
                    [{"node": "Notify Manager", "type": "main", "index": 0}],
                ]
            },
        },
        "active": False,
        "settings": {"executionOrder": "v1"},
        "versionId": _node_id(),
    }


def _email_classifier_template(spec: dict) -> dict:
    """Email classifier: IMAP trigger → LLM classify → branch → auto-reply/archive."""
    return {
        "name": "Email Classifier",
        "nodes": [
            {
                "parameters": {
                    "mailbox": "INBOX",
                    "postProcessAction": "read",
                    "filters": {},
                },
                "name": "Email Trigger",
                "type": "n8n-nodes-base.emailReadImap",
                "typeVersion": 1,
                "position": [240, 300],
            },
            {
                "parameters": {
                    "jsCode": "return { json: { prompt: `Классифицируй email:\\n\\nОт: ${$json.from}\\nТема: ${$json.subject}\\nТекст: ${$json.text}\\n\\nВерни JSON: {\\"category\\": \\"support/sales/spam/important\\", \\"priority\\": \\"high/medium/low\\", \\"action\\": \\"reply/forward/archive\\"}` } };",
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
        "connections": {},
        "active": False,
    }


def _rag_chatbot_template(spec: dict) -> dict:
    """RAG chatbot: Telegram → LLM with context from pgvector → respond."""
    return {
        "name": "RAG Chatbot",
        "nodes": [
            {
                "parameters": {
                    "updates": ["message"],
                    "additionalFields": {},
                },
                "name": "Telegram Trigger",
                "type": "n8n-nodes-base.telegramTrigger",
                "typeVersion": 1,
                "position": [240, 300],
            },
            {
                "parameters": {
                    "query": "={{$json.message.text}}",
                    "topK": 5,
                },
                "name": "pgvector Search",
                "type": "n8n-nodes-base.postgres",
                "typeVersion": 2.3,
                "position": [460, 300],
            },
            {
                "parameters": {
                    "jsCode": "return { json: { prompt: `Ответь на вопрос пользователя используя контекст:\\n\\nКонтекст: ${JSON.stringify($json.results)}\\n\\nВопрос: ${$json.query}` } };",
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


def _custom_template(spec: dict) -> dict:
    """Generic webhook → LLM → response."""
    return {
        "name": "Custom AI Agent",
        "nodes": [
            BASE_NODES["webhook"],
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
            BASE_NODES["respond"],
        ],
        "connections": {},
        "active": False,
    }
