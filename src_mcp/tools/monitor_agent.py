"""monitor_agent: мониторинг выполнения n8n workflow."""

import httpx


async def run(workflow_id: str, n8n_url: str, n8n_api_key: str, hours: int = 24) -> dict:
    """Получает статистику выполнений workflow.

    Args:
        workflow_id: ID workflow в n8n.
        n8n_url: Базовый URL n8n.
        n8n_api_key: API ключ.
        hours: За какой период (часы).

    Returns:
        Словарь с executions, errors, last_run.
    """
    headers = {"X-N8N-API-KEY": n8n_api_key}
    base = n8n_url.rstrip("/")

    async with httpx.AsyncClient(timeout=30) as client:
        # 1. Информация о workflow
        wf_resp = await client.get(f"{base}/api/v1/workflows/{workflow_id}", headers=headers)
        if wf_resp.status_code != 200:
            return {"error": f"Workflow not found: {wf_resp.status_code}"}
        wf = wf_resp.json()

        # 2. Последние executions
        exec_resp = await client.get(
            f"{base}/api/v1/executions",
            params={"workflowId": workflow_id, "limit": 50, "includeData": False},
            headers=headers,
        )
        executions = exec_resp.json().get("data", []) if exec_resp.status_code == 200 else []

    # Считаем статистику
    success = sum(1 for e in executions if e.get("finished") and not e.get("stoppedAt"))
    errors = sum(1 for e in executions if e.get("stoppedAt") and "error" in str(e.get("mode", "")))
    running = sum(1 for e in executions if not e.get("finished"))

    return {
        "workflow_id": workflow_id,
        "name": wf.get("name"),
        "active": wf.get("active"),
        "executions_total": len(executions),
        "executions_success": success,
        "executions_error": errors,
        "executions_running": running,
        "last_execution": executions[0] if executions else None,
        "uptime_pct": (success / len(executions) * 100) if executions else None,
    }
