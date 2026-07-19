from __future__ import annotations

from app.config import Settings, get_settings
from app.weather_providers.base import WeatherProvider
from app.weather_providers.xweather import XWeatherProvider

# Registry of available adapters. Add a new module + entry here to support
# another provider (Open-Meteo, NWS, WeatherAPI, Tomorrow.io, OpenWeather...)
# without touching any other part of the app (spec section 5).
_PROVIDER_REGISTRY = {
    "xweather": XWeatherProvider,
}


def get_weather_provider(settings: Settings | None = None) -> WeatherProvider:
    settings = settings or get_settings()
    # Only xweather is configured for this deployment today. When you add
    # more providers, read a `WEATHER_PROVIDER_ORDER` env var here and try
    # each one in order, falling back on failure (see app/agent.py retry
    # logic for the runtime fallback behavior described in spec section 15).
    provider_cls = _PROVIDER_REGISTRY["xweather"]
    return provider_cls(settings)
