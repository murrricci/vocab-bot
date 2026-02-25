import json
import logging

import httpx

from src.config import settings

logger = logging.getLogger(__name__)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


async def generate_quiz_options(
    word: str, correct_translation: str
) -> dict | None:
    if not settings.OPENROUTER_API_KEY:
        return None

    prompt = (
        f"Слово на английском: {word}\n"
        f"Правильный перевод: {correct_translation}\n\n"
        "Задача:\n"
        "1. Придумай 3 неправильных, но правдоподобных варианта перевода этого слова на русский.\n"
        "2. Придумай короткое предложение на английском с этим словом.\n\n"
        "Ответь СТРОГО в формате JSON:\n"
        '{"wrong_options": ["вариант1", "вариант2", "вариант3"], '
        '"example_sentence": "предложение на английском"}'
    )

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            start = content.find("{")
            end = content.rfind("}") + 1
            if start == -1 or end == 0:
                logger.warning("LLM response has no JSON: %s", content)
                return None
            parsed = json.loads(content[start:end])
            if "wrong_options" not in parsed or len(parsed["wrong_options"]) < 3:
                logger.warning("LLM returned incomplete data: %s", parsed)
                return None
            return parsed
    except Exception:
        logger.exception("LLM request failed")
        return None


async def generate_fill_sentence(word: str, translation: str) -> dict | None:
    if not settings.OPENROUTER_API_KEY:
        return None

    prompt = (
        f"Слово на английском: {word}\n"
        f"Перевод на русский: {translation}\n\n"
        "Задача: придумай простое предложение на английском (уровень A2-B1) с этим словом.\n"
        "Затем замени это слово на ___ (три подчёркивания).\n\n"
        "Ответь СТРОГО в формате JSON, без другого текста:\n"
        '{"sentence": "предложение с ___ вместо слова", '
        '"full_sentence": "полное предложение со словом"}'
    )

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            start = content.find("{")
            end = content.rfind("}") + 1
            if start == -1 or end == 0:
                logger.warning("LLM fill response has no JSON: %s", content)
                return None
            parsed = json.loads(content[start:end])
            if "sentence" not in parsed or "full_sentence" not in parsed:
                logger.warning("LLM fill returned incomplete data: %s", parsed)
                return None
            if "___" not in parsed["sentence"]:
                logger.warning("LLM fill sentence has no blank: %s", parsed)
                return None
            return parsed
    except Exception:
        logger.exception("LLM fill request failed")
        return None
