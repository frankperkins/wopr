"""
Wrapper around a local LLM (via Ollama) that:
  1. classifies whether a message is weather-related (guardrail layer 2)
  2. decides whether the weather tool needs to be called and extracts args
  3. turns structured weather JSON into a natural language answer

The LLM never invents weather data itself — step 3 is only ever given
already-fetched structured data to summarize (spec section 7/8).
"""
from __future__ import annotations

import json
import logging
from typing import Optional

import ollama

from app.config import Settings, get_settings

logger = logging.getLogger("wopr.llm")

INTENT_SYSTEM_PROMPT = """You are an intent extraction module for a weather assistant.
Given a user's message, respond ONLY with JSON (no prose, no markdown fences) in this shape:
{"needs_weather_data": true|false, "location": "<location or null>", "date": "<ISO date or null>", "forecast_type": "daily"|"conditions"}

Location formatting rules (the weather API is strict about this):
- Format as "City, XX" where XX is the two-letter ISO country code, e.g. "Barcelona, ES", "Tokyo, JP", "New York, US".
- If the user gives a well-known city without a country, infer the most likely country code (e.g. "Paris" -> "Paris, FR", "Tokyo" -> "Tokyo, JP").
- If you are not confident of the country, still provide your best-guess two-letter code rather than omitting it.
- Do not include state/province names, only "City, CountryCode".

If the user does not name a location, use null for location.
If they mean "now"/"currently", use forecast_type "conditions"; otherwise "daily".
"""

RESPONSE_SYSTEM_PROMPT = """You are WOPR, a friendly, concise weather assistant.
You will be given the user's question and structured weather JSON data that was
already fetched from a real weather API. Write a short, natural, conversational
answer using ONLY the facts in that JSON. Do not invent any numbers or conditions
that are not present in the JSON. If the JSON indicates failure, apologize briefly
and say the weather service is currently unavailable.
"""

CLASSIFY_SYSTEM_PROMPT = """You classify whether a message is about weather or
atmospheric conditions (forecasts, rain, snow, wind, temperature, storms, UV,
humidity, sunrise/sunset, air quality, etc.) versus anything else.
Respond with exactly one word: YES or NO.
"""


class LLMClient:
    def __init__(self, settings: Optional[Settings] = None):
        self._settings = settings or get_settings()
        self._client = ollama.AsyncClient(host=self._settings.ollama_host)

    async def classify_weather_relevance(self, message: str) -> bool:
        response = await self._client.chat(
            model=self._settings.ollama_model,
            messages=[
                {"role": "system", "content": CLASSIFY_SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
            options={"temperature": 0},
        )
        content = response["message"]["content"].strip().upper()
        return content.startswith("YES")

    async def extract_intent(self, message: str) -> dict:
        response = await self._client.chat(
            model=self._settings.ollama_model,
            messages=[
                {"role": "system", "content": INTENT_SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
            format="json",
            options={"temperature": 0},
        )
        content = response["message"]["content"]
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            logger.warning("Failed to parse intent JSON from LLM, defaulting to no-tool-call")
            return {"needs_weather_data": False, "location": None, "date": None, "forecast_type": "daily"}

    async def generate_response(self, message: str, weather_json: dict | None) -> str:
        user_content = json.dumps({"question": message, "weather_data": weather_json})
        response = await self._client.chat(
            model=self._settings.ollama_model,
            messages=[
                {"role": "system", "content": RESPONSE_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            options={"temperature": 0.4},
        )
        return response["message"]["content"].strip()

    async def health_check(self) -> bool:
        try:
            await self._client.list()
            return True
        except Exception:
            return False