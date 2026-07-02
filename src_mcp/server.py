"""AI Agent Factory MCP Server."""

import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from src_mcp.tools import parse_task, generate_workflow, validate_workflow, deploy_workflow, monitor_agent


app = Server("ai-agent-factory")


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="parse_task",
            description="Парсинг описания задачи → структурированное ТЗ для AI-агента.",
            inputSchema={
                "type": "object",
                "properties": {
                    "description": {"type": "string", "description": "Текст задачи"},
                },
                "required": ["description"],
            },
        ),
        Tool(
            name="generate_workflow",
            description="Генерация n8n workflow JSON из структурированного ТЗ.",
            inputSchema={
                "type": "object",
                "properties": {
                    "spec": {"type": "object", "description": "Результат parse_task"},
                    "template": {"type": "string", "enum": ["lead-qualifier", "email-classifier", "rag-chatbot", "custom"]},
                },
                "required": ["spec"],
            },
        ),
        Tool(
            name="validate_workflow",
            description="Валидация n8n workflow JSON: структура, ноды, connections, expressions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "workflow": {"type": "object", "description": "n8n workflow JSON"},
                },
                "required": ["workflow"],
            },
        ),
        Tool(
            name="deploy_workflow",
            description="Деплой n8n workflow через n8n API.",
            inputSchema={
                "type": "object",
                "properties": {
                    "workflow": {"type": "object"},
                    "n8n_url": {"type": "string", "description": "https://n8n.example.com"},
                    "n8n_api_key": {"type": "string"},
                },
                "required": ["workflow", "n8n_url"],
            },
        ),
        Tool(
            name="monitor_agent",
            description="Мониторинг выполнения: логи, execution count, ошибки, last execution time.",
            inputSchema={
                "type": "object",
                "properties": {
                    "workflow_id": {"type": "string"},
                    "n8n_url": {"type": "string"},
                    "n8n_api_key": {"type": "string"},
                    "hours": {"type": "integer", "default": 24},
                },
                "required": ["workflow_id", "n8n_url"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    import json
    try:
        tools_map = {
            "parse_task": parse_task,
            "generate_workflow": generate_workflow,
            "validate_workflow": validate_workflow,
            "deploy_workflow": deploy_workflow,
            "monitor_agent": monitor_agent,
        }
        result = await tools_map[name].run(**arguments)
        return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {type(e).__name__}: {e}")]


async def main():
    async with stdio_server() as (rs, ws):
        await app.run(rs, ws, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
