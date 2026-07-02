"""deploy_workflow: деплой n8n workflow через n8n API."""

import httpx
from typing import Optional


async def run(workflow: dict, n8n_url: str, n8n_api_key: str) -> dict:
    """Деплоит workflow на n8n сервер.

    Args:
        workflow: n8n workflow JSON.
        n8n_url: Базовый URL n8n (https://n8n.example.com).
        n8n_api_key: API ключ n8n.

    Returns:
        Словарь с workflow_id и статусом.
    """
    headers = {
        "X-N8N-API-KEY": n8n_api_key,
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=30) as client:
        # POST /api/v1/workflows
        resp = await client.post(
            f"{n8n_url.rstrip('/')}/api/v1/workflows",
            json=workflow,
            headers=headers,
        )

    if resp.status_code in (200, 201):
        data = resp.json()
        return {
            "status": "deployed",
            "workflow_id": data.get("id"),
            "url": f"{n8n_url}/workflow/{data.get('id')}",
            "active": data.get("active", False),
        }

    return {
        "status": "failed",
        "http_status": resp.status_code,
        "error": resp.text[:500],
    }
