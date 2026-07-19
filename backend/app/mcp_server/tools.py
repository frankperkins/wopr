from __future__ import annotations

from typing import Optional

from app.weather_providers.adapter_factory import get_weather_provider
from app.weather_providers.base import WeatherProviderError

WEATHER_LOOKUP_TOOL_SCHEMA = {
    "name": "weather_lookup",
    "description": (
        "Look up structured weather data (temperature, conditions, wind, "
        "humidity, rain probability) for a location and optional date. "
        "This is the ONLY source of truth for weather data — never invent "
        "weather information."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "City name, e.g. 'Barcelona' or 'Tokyo, Japan'.",
            },
            "date": {
                "type": "string",
                "description": "ISO 8601 date (YYYY-MM-DD). Omit for the current/today forecast.",
            },
            "forecast_type": {
                "type": "string",
                "enum": ["daily", "conditions"],
                "description": "'daily' for a forecast period, 'conditions' for current conditions.",
            },
        },
        "required": ["location"],
    },
}


async def weather_lookup(
    location: str, date: Optional[str] = None, forecast_type: str = "daily"
) -> dict:
    """
    The actual tool implementation invoked by the MCP server. Delegates to
    whichever weather provider adapter is currently configured.
    """
    provider = get_weather_provider()
    try:
        result = await provider.get_forecast(location=location, date=date, forecast_type=forecast_type)
        return {"success": True, "data": result.to_dict()}
    except WeatherProviderError as exc:
        return {"success": False, "error": str(exc)}
    finally:
        aclose = getattr(provider, "aclose", None)
        if aclose:
            await aclose()
