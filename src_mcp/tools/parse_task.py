"""parse_task: парсинг описания задачи в структурированное ТЗ."""

import re


async def run(description: str) -> dict:
    """Парсит описание задачи.

    Args:
        description: Текстовое описание задачи.

    Returns:
        Структурированный spec для генерации workflow.
    """
    text = description.lower()

    # Детект типа задачи
    task_type = "custom"
    if any(kw in text for kw in ["лид", "lead", "квалифик"]):
        task_type = "lead-qualifier"
    elif any(kw in text for kw in ["email", "письм", "классифик"]):
        task_type = "email-classifier"
    elif any(kw in text for kw in ["rag", "чат-бот", "chatbot", "knowledge base"]):
        task_type = "rag-chatbot"
    elif any(kw in text for kw in ["звонок", "call", "голос", "voice"]):
        task_type = "voice-ivr"
    elif any(kw in text for kw in ["документ", "summariz", "саммари"]):
        task_type = "doc-summarizer"

    # Детект LLM-провайдера
    provider = "openrouter"
    model = "anthropic/claude-3.5-sonnet"
    if "openai" in text or "gpt" in text:
        model = "openai/gpt-4o"
    elif "claude" in text:
        model = "anthropic/claude-3.5-sonnet"
    elif "gemini" in text or "google" in text:
        model = "google/gemini-2.5-pro"

    # Детект источника данных
    sources = []
    if "telegram" in text:
        sources.append("telegram")
    if "email" in text or "почт" in text:
        sources.append("email")
    if "whatsapp" in text:
        sources.append("whatsapp")
    if "site" in text or "webhook" in text or "форма" in text:
        sources.append("webhook")
    if "crm" in text:
        sources.append("crm")
    if not sources:
        sources.append("webhook")

    # Детект выходов
    outputs = []
    if "crm" in text:
        outputs.append("crm")
    if "telegram" in text:
        outputs.append("telegram")
    if "email" in text:
        outputs.append("email")
    if "google sheets" in text or "таблиц" in text:
        outputs.append("google-sheets")
    if not outputs:
        outputs.append("webhook-response")

    return {
        "task_type": task_type,
        "description": description,
        "provider": provider,
        "model": model,
        "sources": sources,
        "outputs": outputs,
        "fallback_chain": [
            "anthropic/claude-3.5-sonnet",
            "openai/gpt-4o",
            "google/gemini-2.5-pro",
        ],
    }
