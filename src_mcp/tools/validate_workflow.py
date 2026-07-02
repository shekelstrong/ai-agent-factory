"""validate_workflow: валидация n8n workflow JSON."""


async def run(workflow: dict) -> dict:
    """Валидирует структуру n8n workflow.

    Args:
        workflow: n8n workflow JSON.

    Returns:
        Словарь с ok, issues, suggestions.
    """
    issues = []
    suggestions = []

    if "name" not in workflow:
        issues.append({"severity": "high", "field": "name", "message": "Нет поля name"})

    if "nodes" not in workflow or not isinstance(workflow["nodes"], list):
        issues.append({"severity": "high", "field": "nodes", "message": "Нет или неправильный формат nodes"})
        return {"ok": False, "issues": issues, "suggestions": []}

    if "connections" not in workflow:
        issues.append({"severity": "high", "field": "connections", "message": "Нет поля connections"})
        workflow["connections"] = {}

    node_names = set()
    for i, node in enumerate(workflow["nodes"]):
        if "name" not in node:
            issues.append({"severity": "high", "field": f"nodes[{i}]", "message": "Нода без имени"})
            continue
        if node["name"] in node_names:
            issues.append({"severity": "high", "field": node["name"], "message": f"Дубликат имени: {node['name']}"})
        node_names.add(node["name"])

        if "type" not in node:
            issues.append({"severity": "high", "field": node["name"], "message": "Нода без type"})
        if "position" not in node:
            suggestions.append(f"Добавь position для {node['name']}")

    for source, conn_data in workflow["connections"].items():
        if source not in node_names:
            issues.append({"severity": "high", "field": "connections", "message": f"Source не существует: {source}"})

        for outputs in conn_data.values():
            for output in outputs:
                # output может быть dict или list
                if isinstance(output, dict):
                    target = output.get("node")
                    if target and target not in node_names:
                        issues.append({"severity": "high", "field": "connections", "message": f"Target не существует: {target}"})
                elif isinstance(output, list):
                    for item in output:
                        if isinstance(item, dict):
                            target = item.get("node")
                            if target and target not in node_names:
                                issues.append({"severity": "high", "field": "connections", "message": f"Target не существует: {target}"})

    for node in workflow["nodes"]:
        if node.get("type") == "n8n-nodes-base.httpRequest":
            url = node.get("parameters", {}).get("url", "")
            if "openrouter.ai" in url:
                suggestions.append(f"Проверь credentials для {node['name']} (OPENROUTER_API_KEY)")

    return {
        "ok": len([i for i in issues if i["severity"] == "high"]) == 0,
        "issues": issues,
        "suggestions": suggestions,
        "node_count": len(workflow["nodes"]),
        "connection_count": sum(
            len(outputs) for conn in workflow["connections"].values() for outputs in conn.values()
        ),
    }
