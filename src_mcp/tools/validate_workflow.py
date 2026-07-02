"""validate_workflow: валидация n8n workflow JSON."""

from typing import List


async def run(workflow: dict) -> dict:
    """Валидирует структуру n8n workflow.

    Args:
        workflow: n8n workflow JSON.

    Returns:
        Словарь с ok, issues, suggestions.
    """
    issues = []
    suggestions = []

    # 1. Обязательные поля
    if "name" not in workflow:
        issues.append({"severity": "high", "field": "name", "message": "Нет поля 'name'"})
    if "nodes" not in workflow or not isinstance(workflow["nodes"], list):
        issues.append({"severity": "high", "field": "nodes", "message": "Нет или неправильный формат 'nodes'"})
        return {"ok": False, "issues": issues, "suggestions": []}

    if "connections" not in workflow:
        issues.append({"severity": "high", "field": "connections", "message": "Нет поля 'connections'"})
        workflow["connections"] = {}

    # 2. Проверка нод
    node_names = set()
    for i, node in enumerate(workflow["nodes"]):
        if "name" not in node:
            issues.append({"severity": "high", "field": f"nodes[{i}]", "message": "Нода без имени"})
            continue
        if node["name"] in node_names:
            issues.append({"severity": "high", "field": node["name"], "message": f"Дубликат имени ноды: {node['name']}"})
        node_names.add(node["name"])

        if "type" not in node:
            issues.append({"severity": "high", "field": node["name"], "message": "Нода без типа"}})
        if "position" not in node:
            issues.append({"severity": "low", "field": node["name"], "message": "Нода без position"})
            suggestions.append(f"Добавь position для {node['name']}")

    # 3. Проверка connections — все ссылки на существующие ноды
    for source, conn_data in workflow["connections"].items():
        if source not in node_names:
            issues.append({"severity": "high", "field": "connections", "message": f"Source нода не существует: {source}"})

        for output_type, outputs in conn_data.items():
            for output in outputs:
                for conn in output:
                    target = conn.get("node")
                    if target and target not in node_names:
                        issues.append({"severity": "high", "field": "connections", "message": f"Target нода не существует: {target}"})

    # 4. Проверка credentials в нодах
    for node in workflow["nodes"]:
        if node.get("type") == "n8n-nodes-base.httpRequest":
            if "url" in node.get("parameters", {}):
                url = node["parameters"]["url"]
                if "openrouter.ai" in url and "OPENROUTER" not in str(node.get("parameters", {})):
                    suggestions.append(f"Проверь что {node['name']} использует OPENROUTER_API_KEY из env")

    return {
        "ok": len([i for i in issues if i["severity"] == "high"]) == 0,
        "issues": issues,
        "suggestions": suggestions,
        "node_count": len(workflow["nodes"]),
        "connection_count": sum(
            len(outputs) for conn in workflow["connections"].values() for outputs in conn.values()
        ),
    }
