"""
Guardrails restrict the assistant to weather-related conversation (spec
section 8). Two layers are used, and either one can reject a message:

1. Keyword/heuristic filter (fast, no LLM call, catches obvious off-topic
   requests like "write python code" or "who won the world cup").
2. LLM validation step (semantic, catches subtler off-topic requests that
   don't hit a keyword, e.g. "what's the capital of France").

Multiple layers are preferred per the spec ("Multiple layers are preferred").
"""
from __future__ import annotations

import re
from dataclasses import dataclass

REJECTION_MESSAGE = (
    "I am a specialised weather assistant and can only answer questions "
    "related to weather and atmospheric conditions."
)

WEATHER_KEYWORDS = [
    "weather", "forecast", "rain", "raining", "snow", "snowing", "wind",
    "windy", "uv", "humidity", "storm", "storms", "thunder", "lightning",
    "sunrise", "sunset", "air quality", "temperature", "temp", "hot",
    "cold", "cloudy", "sunny", "umbrella", "jacket", "coat", "hail",
    "fog", "foggy", "drizzle", "climate", "degrees", "hurricane",
    "tornado", "flood", "flooding", "frost", "ice", "icy", "heatwave",
    "aqi", "pollen",
]

# Obvious off-topic categories called out explicitly in the spec.
OBVIOUS_OFF_TOPIC_PATTERNS = [
    r"\bwrite\s+(a\s+)?(python|javascript|java|code|script|function)\b",
    r"\bpolitic(s|al)\b",
    r"\bworld cup\b",
    r"\belection\b",
    r"\bstock (price|market)\b",
    r"\brecipe\b",
    r"\bhomework\b",
]

_off_topic_re = re.compile("|".join(OBVIOUS_OFF_TOPIC_PATTERNS), re.IGNORECASE)


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str


def keyword_check(message: str) -> GuardrailResult:
    lowered = message.lower()

    if _off_topic_re.search(lowered):
        return GuardrailResult(allowed=False, reason="matched off-topic pattern")

    if any(keyword in lowered for keyword in WEATHER_KEYWORDS):
        return GuardrailResult(allowed=True, reason="matched weather keyword")

    # Ambiguous — neither clearly off-topic nor clearly weather-related.
    # Defer to the LLM validation layer.
    return GuardrailResult(allowed=True, reason="ambiguous, deferring to LLM validation")


async def llm_validation_check(message: str, llm_client) -> GuardrailResult:
    """
    Ask the local LLM a strict yes/no classification question. This is the
    semantic layer that catches things the keyword filter misses (e.g.
    "should I bring a coat to the mountains?" has no keyword hit for
    "mountains" but is still weather-adjacent, or conversely "what's the
    capital of France" which has zero weather keywords AND is off-topic).
    """
    verdict = await llm_client.classify_weather_relevance(message)
    if verdict:
        return GuardrailResult(allowed=True, reason="LLM classified as weather-related")
    return GuardrailResult(allowed=False, reason="LLM classified as off-topic")


async def run_guardrails(message: str, llm_client) -> GuardrailResult:
    kw_result = keyword_check(message)
    if not kw_result.allowed:
        return kw_result

    if kw_result.reason == "matched weather keyword":
        return kw_result

    # Ambiguous case: consult the LLM layer.
    try:
        return await llm_validation_check(message, llm_client)
    except Exception:
        # If the LLM layer is unavailable, fail closed on ambiguous input
        # rather than silently allowing potentially off-topic content.
        return GuardrailResult(allowed=False, reason="LLM validation unavailable, failing closed")
